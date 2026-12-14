"""Fase 5 · Análisis: resume las mediciones y genera las figuras del informe y las diapositivas.

Entradas:  resultados/benchmark.csv, resultados/ingesta.csv, resultados/planes/*.txt,
            datos/* (opcional: sin esa carpeta se usa resultados/almacenamiento.csv)
Salidas:   resultados/resumen.csv, resultados/almacenamiento.csv, resultados/figuras/*.png
"""
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RES = Path("resultados")
FIG = RES / "figuras"
DATOS = Path("datos")

# Identidad fija por motor (paleta validada; el color sigue a la entidad, nunca al rango)
AZUL, NARANJA = "#257de0", "#f47230"
TEXTO, TEXTO_2, REJILLA = "#191919", "#666666", "#e6e6e6"

NOMBRES = {
    "duckdb_hilbert_bbox": "DuckDB · GeoParquet ordenado + bbox",
    "duckdb_aleatorio_bbox": "DuckDB · GeoParquet desordenado + bbox",
    "duckdb_hilbert_sin_bbox": "DuckDB · GeoParquet ordenado sin bbox",
    "duckdb_tabla_rtree": "DuckDB · tabla con R-tree",
    "postgis_gist": "PostGIS · tabla con GiST",
    "duckdb_geoparquet": "DuckDB · GeoParquet",
    "duckdb_tabla": "DuckDB · tabla",
    "postgis": "PostGIS · tabla",
    "duckdb_en_proceso": "DuckDB · en proceso",
    "postgis_cliente_servidor": "PostGIS · cliente-servidor",
    "duckdb_ordenar_escribir": "DuckDB · ordenar y escribir",
}


def estilo():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": REJILLA,
        "axes.labelcolor": TEXTO_2, "xtick.color": TEXTO_2, "ytick.color": TEXTO,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.grid": True, "axes.grid.axis": "x", "axes.axisbelow": True, "grid.color": REJILLA, "grid.linewidth": 0.8,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEXTO,
        "axes.titlelocation": "left", "figure.dpi": 150, "savefig.bbox": "tight",
    })


def color(escenario):
    return NARANJA if escenario.startswith("postgis") else AZUL


def metricas_plan(nombre):
    """Grupos de filas leídos y datos leídos según EXPLAIN ANALYZE de DuckDB."""
    ruta = RES / "planes" / nombre
    if not ruta.exists():
        return None, None
    txt = ruta.read_text()
    g = re.findall(r"Row Groups Scanned: (\d+) / (\d+)", txt)
    d = re.search(r"Data Read:\s+([\d.]+) (KB|MB|GB|B)", txt)
    grupos = f"{g[-1][0]} / {g[-1][1]}" if g else None
    mb = None
    if d:
        mb = float(d.group(1)) * {"B": 1 / 2**20, "KB": 1 / 1024, "MB": 1, "GB": 1024}[d.group(2)]
    return grupos, mb


def resumen(df):
    ok = df[df["error"].isna() | (df["error"] == "")]
    g = ok.groupby(["experimento", "escenario", "motor", "parametro"], dropna=False, sort=False)
    r = g.agg(latencia_med=("latencia_s", "median"),
              q1=("latencia_s", lambda s: s.quantile(0.25)),
              q3=("latencia_s", lambda s: s.quantile(0.75)),
              cpu_med=("cpu_s", "median"),
              mem_pico_mb=("mem_pico_mb", "max"),
              temp_pico_mb=("temp_pico_mb", "max"),
              bytes_leidos_mb=("bytes_leidos", lambda s: s.median() / 2**20),
              firma=("firma", "first"), reps=("rep", "count")).reset_index()
    r["iqr"] = r["q3"] - r["q1"]
    grupos, leidos = [], []
    for _, f in r.iterrows():
        param = "" if pd.isna(f["parametro"]) else str(f["parametro"])
        nombre = f"{f['experimento']}_{f['escenario']}_{param}.txt".replace("%", "pct").replace(" ", "_")
        a, b = metricas_plan(nombre) if f["motor"] == "duckdb" else (None, None)
        grupos.append(a)
        leidos.append(b)
    r["grupos_leidos"] = grupos
    r["datos_leidos_plan_mb"] = leidos
    errores = df[df["error"].notna() & (df["error"] != "")]
    for _, e in errores.iterrows():
        r = pd.concat([r, pd.DataFrame([dict(experimento=e["experimento"], escenario=e["escenario"],
                                             motor=e["motor"], parametro=e["parametro"],
                                             firma="error: " + str(e["error"]).split(":")[0])])])
    return r


def barras(ax, etiquetas, valores, colores, fmt, errores=None):
    y = range(len(etiquetas))
    ax.barh(y, valores, color=colores, height=0.62, xerr=errores,
            error_kw=dict(ecolor=TEXTO_2, lw=1, capsize=2))
    ax.set_yticks(list(y), etiquetas)
    ax.invert_yaxis()
    tope = max(valores) * 1.28
    ax.set_xlim(0, tope)
    for i, v in enumerate(valores):
        extra = errores[1][i] if errores else 0
        ax.text(v + extra + tope * 0.02, i, fmt(v), va="center", color=TEXTO, fontsize=9)
    ax.tick_params(axis="y", length=0)


def fig_e1(r):
    e1 = r[r["experimento"] == "E1"]
    orden = ["duckdb_hilbert_bbox", "duckdb_aleatorio_bbox", "duckdb_hilbert_sin_bbox",
             "duckdb_tabla_rtree", "postgis_gist"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, p in zip(axes, ["1%", "10%", "50%"]):
        d = e1[e1["parametro"] == p].set_index("escenario").loc[orden]
        barras(ax, [NOMBRES[e] for e in orden], list(d["latencia_med"] * 1000),
               [color(e) for e in orden], lambda v: f"{v:.0f} ms",
               errores=[list((d["latencia_med"] - d["q1"]) * 1000), list((d["q3"] - d["latencia_med"]) * 1000)])
        ax.set_title(f"Ventana del {p} del área")
        ax.set_xlabel("Latencia mediana (ms)")
    fig.suptitle("E1 · Filtro por ventana sobre 2,28 millones de edificios", x=0.01, ha="left",
                 fontweight="bold", color=TEXTO)
    fig.tight_layout()
    fig.savefig(FIG / "e1_ventanas.png")
    plt.close(fig)


def fig_pushdown(r):
    d = r[(r["experimento"] == "E1") & (r["parametro"] == "1%") & r["datos_leidos_plan_mb"].notna()]
    orden = ["duckdb_hilbert_bbox", "duckdb_hilbert_sin_bbox", "duckdb_aleatorio_bbox"]
    d = d.set_index("escenario").loc[orden]
    fig, ax = plt.subplots(figsize=(7.5, 2.4))
    etiquetas = [f"{NOMBRES[e]}\n(grupos leídos: {d.loc[e, 'grupos_leidos']})" for e in orden]
    barras(ax, etiquetas, list(d["datos_leidos_plan_mb"]), [AZUL] * 3, lambda v: f"{v:.0f} MB")
    ax.set_xlabel("Datos leídos según EXPLAIN ANALYZE (MB)")
    ax.set_title("Empuje de predicados en la ventana del 1 %")
    fig.savefig(FIG / "e1_pushdown.png")
    plt.close(fig)


def fig_simple(r, exp, orden, titulo, archivo, xlab="Latencia mediana (ms)", escala=1000, fmt=None):
    d = r[r["experimento"] == exp].copy()
    d["clave"] = d["escenario"] + d["parametro"].fillna("").astype(str)
    d = d.set_index("clave").loc[[o[0] for o in orden]]
    fig, ax = plt.subplots(figsize=(7.5, 0.55 * len(orden) + 0.9))
    barras(ax, [o[1] for o in orden], list(d["latencia_med"] * escala),
           [color(o[0]) for o in orden], fmt or (lambda v: f"{v:.0f} ms"),
           errores=[list((d["latencia_med"] - d["q1"]) * escala), list((d["q3"] - d["latencia_med"]) * escala)])
    ax.set_xlabel(xlab)
    ax.set_title(titulo)
    fig.savefig(FIG / archivo)
    plt.close(fig)


def fig_e4(r, df):
    d = r[(r["experimento"] == "E4") & r["latencia_med"].notna()]
    orden = ["128MB", "256MB", "512MB", "1GB", "2GB"]
    fig, ax = plt.subplots(figsize=(7.5, 3.0))
    etiquetas, valores, colores = [], [], []
    for m in orden:
        f = d[d["parametro"] == m]
        etiquetas.append(f"memory_limit {m}")
        if len(f):
            valores.append(float(f["latencia_med"].iloc[0]))
            colores.append(AZUL)
        else:
            valores.append(0.0)
            colores.append(AZUL)
    temp = {m: float(d[d["parametro"] == m]["temp_pico_mb"].iloc[0]) for m in orden if (d["parametro"] == m).any()}

    def etiqueta(v):
        m = next(k for k, x in zip(orden, valores) if x == v)
        t = temp.get(m, 0)
        return f"{v:.2f} s · {t:.0f} MB a disco" if t > 1 else (f"{v:.2f} s · sin desborde" if v else "")

    barras(ax, etiquetas, valores, colores, etiqueta)
    ax.set_xlim(0, max(valores) * 1.6)
    for i, m in enumerate(orden):
        if valores[i] == 0:
            ax.text(ax.get_xlim()[1] * 0.015, i, "falla: memoria insuficiente", va="center",
                    color=TEXTO, fontsize=9, fontweight="bold")
    ax.set_xlabel("Latencia mediana (s)")
    ax.set_title("E4 · Ordenar por Hilbert y escribir 2,28 M de geometrías")
    fig.savefig(FIG / "e4_memoria.png")
    plt.close(fig)


def almacenamiento():
    archivos = [DATOS / "edificios_hilbert.parquet", DATOS / "edificios_aleatorio.parquet", DATOS / "edificios.duckdb"]
    if all(f.exists() for f in archivos):
        ing = dict(pd.read_csv(RES / "ingesta.csv").values)
        filas = [
            ("GeoParquet ordenado (Hilbert)", archivos[0].stat().st_size / 2**20, "duckdb"),
            ("GeoParquet desordenado", archivos[1].stat().st_size / 2**20, "duckdb"),
            ("Base DuckDB con R-tree", archivos[2].stat().st_size / 2**20, "duckdb"),
            ("PostGIS: tabla + GiST + PK + B-tree", float(ing["mb_total_postgis"]), "postgis"),
        ]
        a = pd.DataFrame(filas, columns=["almacenamiento", "mb", "motor"])
        a.to_csv(RES / "almacenamiento.csv", index=False)
    else:
        # Sin la carpeta datos/ (no versionada, ~2 GB) se usan los tamaños ya medidos
        print("datos/ no está: la figura de almacenamiento se dibuja desde resultados/almacenamiento.csv")
        a = pd.read_csv(RES / "almacenamiento.csv")
    fig, ax = plt.subplots(figsize=(7.5, 2.6))
    barras(ax, list(a["almacenamiento"]), list(a["mb"]), [color(m) for m in a["motor"]], lambda v: f"{v:.0f} MB")
    ax.set_xlabel("Tamaño en disco (MB)")
    ax.set_title("Mismos 2.279.533 edificios, cuatro formas de guardarlos")
    fig.savefig(FIG / "almacenamiento.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    estilo()
    df = pd.read_csv(RES / "benchmark.csv")
    r = resumen(df)
    r.to_csv(RES / "resumen.csv", index=False)
    fig_e1(r)
    fig_pushdown(r)
    fig_simple(r, "E2", [("duckdb_geoparquet", NOMBRES["duckdb_geoparquet"]),
                         ("duckdb_tabla", NOMBRES["duckdb_tabla"]), ("postgis", NOMBRES["postgis"])],
               "E2 · Conteo y altura media por clase (agregación)", "e2_agregacion.png")
    fig_simple(r, "E3", [("duckdb_geoparquet2GB", "DuckDB · GeoParquet (2 GB)"),
                         ("duckdb_geoparquet256MB", "DuckDB · GeoParquet (256 MB)"),
                         ("postgis_gistwork_mem 64MB", "PostGIS · GiST (work_mem 64 MB)")],
               "E3 · Cruce espacial con la grilla de 500 m (4320 celdas)", "e3_cruce.png",
               xlab="Latencia mediana (s)", escala=1, fmt=lambda v: f"{v:.2f} s")
    fig_e4(r, df)
    almacenamiento()
    print(r[["experimento", "escenario", "parametro", "latencia_med", "iqr", "cpu_med", "mem_pico_mb",
             "temp_pico_mb", "bytes_leidos_mb", "grupos_leidos", "datos_leidos_plan_mb", "firma"]]
          .round(4).to_string())


if __name__ == "__main__":
    main()
