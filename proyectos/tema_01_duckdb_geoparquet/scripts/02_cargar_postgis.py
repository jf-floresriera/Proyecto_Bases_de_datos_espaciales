"""Fase 3 · Línea base: ingesta masiva en PostGIS e índices GiST.

Carga los mismos edificios y la misma grilla que usa DuckDB y registra el tiempo de cada etapa
en resultados/ingesta.csv. DuckDB no necesita esta etapa para consultar GeoParquet.
"""
import csv
import time
from pathlib import Path

import duckdb
import psycopg2

DSN = "host=localhost dbname=bench user=bench password=bench"
DATOS = Path("datos").resolve()
SALIDA = Path("resultados/ingesta.csv")

DDL = """
DROP TABLE IF EXISTS edificios, grilla_500m;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE edificios (
    id          text PRIMARY KEY,
    nombre      text,
    clase       text,
    subtype     text,
    height      double precision,
    num_floors  integer,
    geom        geometry(Geometry, 4326) NOT NULL
);
CREATE TABLE grilla_500m (
    celda_id    integer PRIMARY KEY,
    geom        geometry(Polygon, 4326) NOT NULL
);
"""


def main() -> None:
    SALIDA.parent.mkdir(exist_ok=True)
    pg = psycopg2.connect(DSN)
    pg.autocommit = True
    cur = pg.cursor()
    tiempos = []

    def etapa(nombre, sql):
        t0 = time.perf_counter()
        cur.execute(sql)
        dt = time.perf_counter() - t0
        tiempos.append((nombre, round(dt, 2)))
        print(f"{nombre:<34} {dt:8.1f} s")

    etapa("ddl", DDL)
    # COPY desde el servidor: la geometría llega como WKB hexadecimal y PostGIS la interpreta;
    # el SRID 4326 lo asigna la definición de la columna (typmod)
    etapa("copy_edificios", f"""
        COPY edificios (id, nombre, clase, subtype, height, num_floors, geom)
        FROM '{DATOS}/edificios_postgis.csv' WITH (FORMAT csv, HEADER true)""")

    # La grilla se pasa por DuckDB a un CSV temporal con la misma técnica
    duckdb.sql(f"""LOAD spatial; COPY (SELECT celda_id, ST_AsHEXWKB(geometry) AS geom
                  FROM '{DATOS}/grilla_500m.parquet') TO '{DATOS}/grilla_postgis.csv' (HEADER)""")
    etapa("copy_grilla", f"COPY grilla_500m FROM '{DATOS}/grilla_postgis.csv' WITH (FORMAT csv, HEADER true)")

    etapa("indice_gist_edificios", "CREATE INDEX edificios_geom_gist ON edificios USING gist (geom)")
    etapa("indice_gist_grilla", "CREATE INDEX grilla_geom_gist ON grilla_500m USING gist (geom)")
    etapa("indice_btree_clase", "CREATE INDEX edificios_clase_idx ON edificios (clase)")
    etapa("vacuum_analyze_edificios", "VACUUM ANALYZE edificios")
    etapa("vacuum_analyze_grilla", "VACUUM ANALYZE grilla_500m")

    cur.execute("SELECT DISTINCT ST_SRID(geom) FROM edificios")
    assert [r[0] for r in cur.fetchall()] == [4326], "SRID inesperado"
    cur.execute("""SELECT pg_total_relation_size('edificios'), pg_relation_size('edificios'),
                          pg_relation_size('edificios_geom_gist'), count(*) FROM edificios""")
    total, tabla, gist, n = cur.fetchone()
    print(f"filas {n:,} · tabla {tabla/2**20:.0f} MB · GiST {gist/2**20:.0f} MB · total {total/2**20:.0f} MB")
    tiempos += [("filas", n), ("mb_tabla", round(tabla / 2**20)), ("mb_gist", round(gist / 2**20)),
                ("mb_total_postgis", round(total / 2**20))]

    with SALIDA.open("w", newline="") as f:
        csv.writer(f).writerows([("etapa", "valor")] + tiempos)


if __name__ == "__main__":
    main()
