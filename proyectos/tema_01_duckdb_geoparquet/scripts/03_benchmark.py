"""Fase 4 · Medición: experimentos E0 a E4 entre PostGIS y DuckDB.

Protocolo
  - Mismo contenedor, mismos datos, 4 hilos de CPU para cada motor; nunca corren a la vez.
  - Cada escenario se ejecuta en un proceso nuevo (memoria aislada).
  - 1 ejecución de calentamiento y N repeticiones medidas (caché caliente); se reporta mediana e IQR.
  - Se guarda el plan de ejecución (EXPLAIN ANALYZE) de cada escenario en resultados/planes/.
  - Se verifica que todos los escenarios de una misma consulta devuelven el mismo resultado.

Métricas por repetición
  latencia_s    tiempo de pared de la consulta, incluida la entrega del resultado al cliente
  cpu_s         tiempo de CPU (DuckDB: del proceso; PostGIS: suma de los procesos del servidor)
  mem_pico_mb   DuckDB: RSS pico del proceso menos la línea base;
                PostGIS: memoria privada (RssAnon) pico del servidor, sin shared_buffers
  temp_pico_mb  DuckDB: tamaño pico del directorio temporal (datos desbordados a disco)
  bytes_leidos  DuckDB: bytes leídos de archivos (rchar); PostGIS: páginas tocadas × 8 KiB (BUFFERS)

Uso:  python scripts/03_benchmark.py [--reps 5] [--solo E1]
"""
import argparse
import queue  # noqa: F401  (excepción Empty de cola.get)
import csv
import hashlib
import json
import multiprocessing as mp
import os
import re
import resource
import statistics
import threading
import time
from pathlib import Path

DATOS = Path("datos")
RES = Path("resultados")
PLANES = RES / "planes"
DSN = "host=localhost dbname=bench user=bench password=bench"
HILOS = 4
XMIN, YMIN, XMAX, YMAX = -74.23, 4.47, -73.99, 4.83
CENTRO = (-74.10, 4.65)

# ----------------------------------------------------------------------------- consultas


def ventana(frac):
    """Recuadro centrado en Bogotá que cubre `frac` del área de estudio."""
    w = (XMAX - XMIN) * frac ** 0.5
    h = (YMAX - YMIN) * frac ** 0.5
    return (round(CENTRO[0] - w / 2, 6), round(CENTRO[1] - h / 2, 6),
            round(CENTRO[0] + w / 2, 6), round(CENTRO[1] + h / 2, 6))


def sql_e1(fuente, frac, usar_bbox):
    x0, y0, x1, y1 = ventana(frac)
    filtro_bbox = (f"bbox.xmin <= {x1} AND bbox.xmax >= {x0} AND "
                   f"bbox.ymin <= {y1} AND bbox.ymax >= {y0} AND ") if usar_bbox else ""
    return (f"SELECT count(*) FROM {fuente} "
            f"WHERE {filtro_bbox}ST_Intersects(geometry, ST_MakeEnvelope({x0}, {y0}, {x1}, {y1}))")


def sql_e1_postgis(frac):
    x0, y0, x1, y1 = ventana(frac)
    return f"SELECT count(*) FROM edificios WHERE ST_Intersects(geom, ST_MakeEnvelope({x0}, {y0}, {x1}, {y1}, 4326))"


SQL_E2 = ("SELECT coalesce(clase, '(sin clase)') AS clase, count(*) AS n, round(CAST(avg(height) AS numeric), 3) AS altura "
          "FROM {fuente} GROUP BY 1 ORDER BY 1")

SQL_E3 = ("SELECT count(DISTINCT g.celda_id), count(*) FROM {grilla} g "
          "JOIN {edif} e ON ST_Intersects(g.{gcol}, e.{ecol})")

HILBERT = f"read_parquet('{DATOS}/edificios_hilbert.parquet')"
ALEATORIO = f"read_parquet('{DATOS}/edificios_aleatorio.parquet')"
GRILLA = f"read_parquet('{DATOS}/grilla_500m.parquet')"


def escenarios():
    """Lista de escenarios: (experimento, escenario, motor, parametro, sql, opciones)."""
    esc = [("E0", "duckdb_en_proceso", "duckdb", "", "SELECT 1", {}),
           ("E0", "postgis_cliente_servidor", "postgis", "", "SELECT 1", {})]
    for frac in (0.01, 0.10, 0.50):
        p = f"{int(frac * 100)}%"
        esc += [
            ("E1", "duckdb_hilbert_bbox", "duckdb", p, sql_e1(HILBERT, frac, True), {}),
            ("E1", "duckdb_aleatorio_bbox", "duckdb", p, sql_e1(ALEATORIO, frac, True), {}),
            ("E1", "duckdb_hilbert_sin_bbox", "duckdb", p, sql_e1(HILBERT, frac, False), {}),
            ("E1", "duckdb_tabla_rtree", "duckdb", p, sql_e1("edificios", frac, False), {"db": True}),
            ("E1", "postgis_gist", "postgis", p, sql_e1_postgis(frac), {}),
        ]
    esc += [
        ("E2", "duckdb_geoparquet", "duckdb", "", SQL_E2.format(fuente=HILBERT), {}),
        ("E2", "duckdb_tabla", "duckdb", "", SQL_E2.format(fuente="edificios"), {"db": True}),
        ("E2", "postgis", "postgis", "", SQL_E2.format(fuente="edificios"), {}),
    ]
    for mem in ("256MB", "512MB", "1GB", "2GB"):
        esc.append(("E3", "duckdb_geoparquet", "duckdb", mem,
                    SQL_E3.format(grilla=GRILLA, edif=HILBERT, gcol="geometry", ecol="geometry"),
                    {"memory_limit": mem, "reps": 3}))
    e4 = (f"COPY (SELECT * FROM {HILBERT} ORDER BY ST_Hilbert(geometry, "
          f"ST_MakeBox2D(ST_Point({XMIN}, {YMIN}), ST_Point({XMAX}, {YMAX})))) "
          f"TO '{DATOS}/tmp_duckdb/e4_salida.parquet' (FORMAT PARQUET, ROW_GROUP_SIZE 50000)")
    for mem in ("128MB", "256MB", "512MB", "1GB", "2GB"):
        esc.append(("E4", "duckdb_ordenar_escribir", "duckdb", mem, e4, {"memory_limit": mem, "reps": 3, "temporal": True}))
    esc.append(("E3", "postgis_gist", "postgis", "work_mem 64MB",
                SQL_E3.format(grilla="grilla_500m", edif="edificios", gcol="geom", ecol="geom"),
                {"reps": 3}))
    return esc

# ----------------------------------------------------------------------------- utilidades


def rchar():
    with open("/proc/self/io") as f:
        return int(re.search(r"rchar: (\d+)", f.read()).group(1))


def firma(filas):
    """Huella del resultado; los números se normalizan para comparar motores distintos."""
    norm = [[round(float(v), 3) if isinstance(v, (int, float)) or hasattr(v, "is_finite") else v
             for v in f] for f in filas]
    norm.sort(key=lambda f: json.dumps(f, default=str))  # el orden de intercalación no cuenta
    return hashlib.md5(json.dumps(norm, default=str).encode()).hexdigest()[:10]


def procesos_postgres():
    import psutil
    return [p for p in psutil.process_iter(["name"]) if p.info["name"] == "postgres"]


def cpu_servidor():
    """CPU acumulada de todos los procesos postgres, incluidos los trabajadores ya terminados."""
    total = 0.0
    for p in procesos_postgres():
        try:
            t = p.cpu_times()
            total += t.user + t.system + t.children_user + t.children_system
        except Exception:
            pass
    return total


def rss_anon(pid):
    """Memoria anónima privada (kB) de un proceso; no incluye la memoria compartida (shared_buffers)."""
    with open(f"/proc/{pid}/status") as f:
        return int(re.search(r"RssAnon:\s+(\d+)", f.read()).group(1)) * 1024


class MuestreoMemoria(threading.Thread):
    """Muestrea cada 20 ms la memoria privada total de los procesos postgres."""

    def __init__(self):
        super().__init__(daemon=True)
        self.pico = 0
        self.activo = True

    def run(self):
        while self.activo:
            total = 0
            for p in procesos_postgres():
                try:
                    total += rss_anon(p.pid)
                except Exception:
                    pass
            self.pico = max(self.pico, total)
            time.sleep(0.02)

# ----------------------------------------------------------------------------- ejecutores


class MuestreoTemporal(threading.Thread):
    """Muestrea cada 50 ms el tamaño del directorio temporal de DuckDB."""

    def __init__(self, ruta):
        super().__init__(daemon=True)
        self.ruta, self.pico, self.activo = Path(ruta), 0, True

    def run(self):
        while self.activo:
            try:
                total = sum(f.stat().st_size for f in self.ruta.glob("*.tmp") if f.is_file())
                total += sum(f.stat().st_size for f in self.ruta.glob("duckdb_temp*") if f.is_file())
            except Exception:
                total = 0
            self.pico = max(self.pico, total)
            time.sleep(0.05)


def correr_duckdb(esc, reps, cola):
    import duckdb
    exp, nombre, _, param, sql, op = esc
    base_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    con = duckdb.connect(str(DATOS / "edificios.duckdb"), read_only=True) if op.get("db") else duckdb.connect()
    con.sql(f"LOAD spatial; SET threads = {HILOS}; SET temp_directory = '{DATOS}/tmp_duckdb';")
    if "memory_limit" in op:
        con.sql(f"SET memory_limit = '{op['memory_limit']}'")
    base_rss = max(base_rss, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    filas_salida = []
    try:
        con.execute(sql).fetchall()  # calentamiento
        for r in range(reps):
            tmp = MuestreoTemporal(DATOS / "tmp_duckdb")
            if op.get("temporal"):  # solo en E4: el muestreo no debe perturbar consultas de milisegundos
                tmp.start()
            b0, c0, t0 = rchar(), time.process_time(), time.perf_counter()
            filas = con.execute(sql).fetchall()
            lat = time.perf_counter() - t0
            cpu, leidos = time.process_time() - c0, rchar() - b0
            tmp.activo = False
            if tmp.is_alive():
                tmp.join()
            pico = (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - base_rss) / 1024
            filas_salida.append(dict(rep=r, latencia_s=lat, cpu_s=cpu, bytes_leidos=leidos,
                                     mem_pico_mb=pico, temp_pico_mb=tmp.pico / 2**20, filas=len(filas),
                                     firma=firma(filas), error=""))
        plan = con.sql("EXPLAIN ANALYZE " + sql).fetchall()[0][1]
        (PLANES / f"{exp}_{nombre}_{param}.txt".replace("%", "pct").replace(" ", "_")).write_text(plan)
    except Exception as e:  # p. ej. memoria insuficiente
        filas_salida.append(dict(rep=-1, latencia_s=None, cpu_s=None, bytes_leidos=None, mem_pico_mb=None,
                                 temp_pico_mb=None, filas=None, firma="", error=f"{type(e).__name__}: {str(e)[:160]}"))
    cola.put(filas_salida)


def correr_postgis(esc, reps, cola):
    import psycopg2
    exp, nombre, _, param, sql, _ = esc
    con = psycopg2.connect(DSN)
    con.autocommit = True
    cur = con.cursor()
    cur.execute("SET max_parallel_workers_per_gather = %s", (HILOS,))
    cur.execute(sql)
    cur.fetchall()  # calentamiento
    # Páginas tocadas (shared hit + read) en un EXPLAIN (ANALYZE, BUFFERS); se guarda el plan
    cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + sql)
    plan = "\n".join(r[0] for r in cur.fetchall())
    (PLANES / f"{exp}_{nombre}_{param}.txt".replace("%", "pct").replace(" ", "_")).write_text(plan)
    m = re.search(r"Buffers: shared (?:hit=(\d+))?\s*(?:read=(\d+))?", plan)
    paginas = sum(int(x) for x in m.groups() if x) if m else 0
    filas_salida = []
    for r in range(reps):
        mem = MuestreoMemoria()
        mem.start()
        c0, t0 = cpu_servidor(), time.perf_counter()
        cur.execute(sql)
        filas = cur.fetchall()
        lat = time.perf_counter() - t0
        cpu = cpu_servidor() - c0
        mem.activo = False
        mem.join()
        filas_salida.append(dict(rep=r, latencia_s=lat, cpu_s=cpu, bytes_leidos=paginas * 8192,
                                 mem_pico_mb=mem.pico / 2**20, temp_pico_mb=0, filas=len(filas), firma=firma(filas), error=""))
    cola.put(filas_salida)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--solo", default=None, help="E0, E1, E2, E3 o E4")
    args = ap.parse_args()
    PLANES.mkdir(parents=True, exist_ok=True)
    (DATOS / "tmp_duckdb").mkdir(exist_ok=True)
    salida = RES / "benchmark.csv"
    campos = ["experimento", "escenario", "motor", "parametro", "rep", "latencia_s", "cpu_s",
              "bytes_leidos", "mem_pico_mb", "temp_pico_mb", "filas", "firma", "error"]
    previas = []
    if args.solo and salida.exists():
        previas = [r for r in csv.DictReader(salida.open()) if r["experimento"] != args.solo]
    ctx = mp.get_context("spawn")
    filas_csv = []
    for esc in escenarios():
        if args.solo and esc[0] != args.solo:
            continue
        reps = esc[5].get("reps", 50 if esc[0] == "E0" else args.reps)
        cola = ctx.Queue()
        proc = ctx.Process(target=correr_duckdb if esc[2] == "duckdb" else correr_postgis,
                           args=(esc, reps, cola))
        proc.start()
        res = None
        while res is None:
            try:
                res = cola.get(timeout=5)
            except Exception:
                if not proc.is_alive():  # el proceso murió sin entregar resultados
                    res = [dict(rep=-1, latencia_s=None, cpu_s=None, bytes_leidos=None, mem_pico_mb=None,
                                temp_pico_mb=None, filas=None, firma="", error=f"proceso terminado (código {proc.exitcode})")]
        proc.join()
        for r in res:
            filas_csv.append(dict(experimento=esc[0], escenario=esc[1], motor=esc[2], parametro=esc[3], **r))
        lat = [r["latencia_s"] for r in res if r["latencia_s"] is not None]
        txt = f"mediana {statistics.median(lat):8.4f} s" if lat else res[0]["error"]
        print(f"{esc[0]} {esc[1]:<26} {esc[3]:<14} {txt}  firma={res[0]['firma']}", flush=True)
    with salida.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(previas + filas_csv)


if __name__ == "__main__":
    main()
