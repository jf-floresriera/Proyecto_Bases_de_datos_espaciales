"""Fase 2 · Preparación: genera las variantes de datos del experimento.

A partir de datos/edificios_bogota_raw.parquet produce:
  - edificios_hilbert.parquet    GeoParquet ordenado por la curva de Hilbert
  - edificios_aleatorio.parquet  mismos datos en orden pseudoaleatorio (control de H2)
  - edificios.duckdb             tabla persistente de DuckDB con índice R-tree
  - grilla_500m.parquet          malla de 500 m construida en EPSG:9377 (para E3)
  - edificios_postgis.csv        carga masiva para PostGIS (geometría en WKB hexadecimal)

Todas las variantes usan el mismo tamaño de grupo de filas, para aislar el efecto del orden.
"""
import time
from pathlib import Path

import duckdb

DATOS = Path("datos")
RAW = DATOS / "edificios_bogota_raw.parquet"
ROW_GROUP = 50_000
XMIN, YMIN, XMAX, YMAX = -74.23, 4.47, -73.99, 4.83
COLUMNAS = "id, nombre, clase, subtype, height, num_floors, geometry, bbox"


def paso(nombre, fn):
    t0 = time.perf_counter()
    fn()
    print(f"{nombre:<32} {time.perf_counter() - t0:7.1f} s")


def main() -> None:
    con = duckdb.connect()
    con.sql("LOAD spatial; SET threads = 4;")
    caja = f"ST_MakeEnvelope({XMIN}, {YMIN}, {XMAX}, {YMAX})"

    paso("GeoParquet ordenado (Hilbert)", lambda: con.sql(f"""
        COPY (SELECT {COLUMNAS} FROM '{RAW}'
              ORDER BY ST_Hilbert(geometry, ST_Extent({caja})))
        TO '{DATOS}/edificios_hilbert.parquet'
        (FORMAT PARQUET, ROW_GROUP_SIZE {ROW_GROUP}, COMPRESSION zstd)"""))

    paso("GeoParquet desordenado", lambda: con.sql(f"""
        COPY (SELECT {COLUMNAS} FROM '{RAW}' ORDER BY hash(id))
        TO '{DATOS}/edificios_aleatorio.parquet'
        (FORMAT PARQUET, ROW_GROUP_SIZE {ROW_GROUP}, COMPRESSION zstd)"""))

    def grilla():
        # Celdas de 500 m en MAGNA-SIRGAS Origen Nacional; se guardan en 4326 como los edificios
        con.sql(f"""
        COPY (
          WITH lim AS (
            SELECT ST_Transform({caja}, 'EPSG:4326', 'EPSG:9377', always_xy := true) AS g),
          ext AS (SELECT ST_XMin(g) x0, ST_YMin(g) y0, ST_XMax(g) x1, ST_YMax(g) y1 FROM lim)
          SELECT row_number() OVER () AS celda_id,
                 ST_Transform(ST_MakeEnvelope(x0 + i*500, y0 + j*500, x0 + (i+1)*500, y0 + (j+1)*500),
                              'EPSG:9377', 'EPSG:4326', always_xy := true) AS geometry
          FROM ext,
               range(0, CAST(ceil((x1 - x0) / 500) AS BIGINT)) r(i),
               range(0, CAST(ceil((y1 - y0) / 500) AS BIGINT)) s(j)
        ) TO '{DATOS}/grilla_500m.parquet' (FORMAT PARQUET)""")
    paso("Grilla de 500 m", grilla)

    def tabla_duckdb():
        db = DATOS / "edificios.duckdb"
        db.unlink(missing_ok=True)
        c = duckdb.connect(str(db))
        c.sql("LOAD spatial; SET threads = 4;")
        c.sql(f"CREATE TABLE edificios AS SELECT {COLUMNAS} FROM '{DATOS}/edificios_hilbert.parquet'")
        c.sql("CREATE INDEX edificios_rtree ON edificios USING RTREE (geometry)")
        c.close()
    paso("Tabla DuckDB + índice R-tree", tabla_duckdb)

    paso("CSV para PostGIS (WKB hex)", lambda: con.sql(f"""
        COPY (SELECT id, nombre, clase, subtype, height, num_floors,
                     ST_AsHEXWKB(geometry) AS geom
              FROM '{DATOS}/edificios_hilbert.parquet')
        TO '{DATOS}/edificios_postgis.csv' (HEADER, DELIMITER ',')"""))

    print(con.sql(f"""
        SELECT 'hilbert' AS archivo, count(DISTINCT row_group_id) AS grupos
        FROM parquet_metadata('{DATOS}/edificios_hilbert.parquet')
        UNION ALL
        SELECT 'aleatorio', count(DISTINCT row_group_id)
        FROM parquet_metadata('{DATOS}/edificios_aleatorio.parquet')
        UNION ALL
        SELECT 'grilla (celdas)', count(*) FROM '{DATOS}/grilla_500m.parquet'"""))


if __name__ == "__main__":
    main()
