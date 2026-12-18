"""Fase 1 · Adquisición: descarga los edificios de Overture Maps para el área de Bogotá.

Lee GeoParquet directamente desde Amazon S3 con DuckDB y guarda solo el recuadro de estudio.
La versión de Overture se fija para que el experimento sea reproducible.

Uso (en el contenedor del banco de pruebas):
    python scripts/00_descargar_overture.py
"""
import time
from pathlib import Path

import duckdb

VERSION_OVERTURE = "2026-11-18.0"
# Recuadro de estudio (EPSG:4326): Bogotá urbana y municipios vecinos
XMIN, YMIN, XMAX, YMAX = -74.23, 4.47, -73.99, 4.83
SALIDA = Path("datos/edificios_bogota_raw.parquet")


def main() -> None:
    SALIDA.parent.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.sql("LOAD spatial; LOAD httpfs; SET s3_region = 'us-west-2';")
    base = f"s3://overturemaps-us-west-2/release/{VERSION_OVERTURE}"
    t0 = time.perf_counter()
    con.execute(
        f"""
        COPY (
            SELECT id, names.primary AS nombre, class AS clase, subtype,
                   height, num_floors, geometry, bbox
            FROM read_parquet('{base}/theme=buildings/type=building/*.parquet',
                              hive_partitioning = 1)
            WHERE bbox.xmin > ? AND bbox.xmax < ? AND bbox.ymin > ? AND bbox.ymax < ?
        ) TO '{SALIDA}' (FORMAT PARQUET)
        """,
        [XMIN, XMAX, YMIN, YMAX],
    )
    # DuckDB 2.0 quitó fetchone() de las relaciones, y con.execute(...).fetchone() deja la conexión ocupada
    n = con.execute(f"SELECT count(*) FROM '{SALIDA}'").fetchall()[0][0]
    print(f"{n:,} edificios descargados en {time.perf_counter() - t0:.0f} s -> {SALIDA}")


if __name__ == "__main__":
    main()
