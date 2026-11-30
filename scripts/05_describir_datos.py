"""Paso 5: descripción de los datos y figuras deterministas del artículo.

No mide tiempos: describe lo que se almacenó y calcula, a partir de los
metadatos del pie de Parquet, cuántos grupos de filas puede descartar el
empuje de predicados en cada ventana (ecuación de la fracción de grupos leídos).

Salidas:

* resultados/tabla_datos.csv            (Tabla 3: filas, tamaño, grupos y páginas)
* resultados/fraccion_grupos.csv        (ρ(W) por ventana, archivo ordenado y desordenado)
* resultados/figuras/f1_area_estudio.png (Figura 1: Bogotá, grilla y ventanas de E1)
* resultados/figuras/f4_fraccion_grupos.png

Uso:

    python scripts/05_describir_datos.py
"""

from __future__ import annotations

import csv

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import psycopg  # noqa: E402
import shapely  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from comun import (  # noqa: E402
    EDIFICIOS, EDIFICIOS_SIN_ORDEN, FIGURAS, GRILLA, RESULTADOS, X0, X1, Y0, Y1,
    conectar_duckdb, pg_dsn, ventana,
)

FRACCIONES = (0.01, 0.10, 0.50)
MUESTRA_MAPA = 200_000


def describir_parquet(con) -> list[dict]:
    filas = []
    for ruta in (EDIFICIOS, EDIFICIOS_SIN_ORDEN, GRILLA):
        n = con.execute(f"SELECT count(*) FROM read_parquet('{ruta}')").fetchone()[0]
        grupos = con.execute(
            f"SELECT count(DISTINCT row_group_id) FROM parquet_metadata('{ruta}')"
        ).fetchone()[0]
        filas.append({"objeto": ruta.name, "motor": "GeoParquet (ZSTD)", "filas": n,
                      "tamano_mb": round(ruta.stat().st_size / 1e6, 1),
                      "unidades": f"{grupos} grupos de filas"})
    return filas


def describir_postgis() -> list[dict]:
    consultas = {
        "t01.edificios (heap)": "pg_relation_size('t01.edificios')",
        "edificios_geom_gist": "pg_relation_size('t01.edificios_geom_gist')",
        "t01.edificios_brin (heap)": "pg_relation_size('t01.edificios_brin')",
        "edificios_brin_geom": "pg_relation_size('t01.edificios_brin_geom')",
        "t01.edificios (total con TOAST e índices)": "pg_total_relation_size('t01.edificios')",
        "t01.grilla (total)": "pg_total_relation_size('t01.grilla')",
    }
    filas = []
    with psycopg.connect(pg_dsn()) as con:
        n = con.execute("SELECT count(*) FROM t01.edificios").fetchone()[0]
        for objeto, expr in consultas.items():
            bytes_ = con.execute(f"SELECT {expr}").fetchone()[0]
            filas.append({"objeto": objeto, "motor": "PostgreSQL/PostGIS", "filas": n,
                          "tamano_mb": round(bytes_ / 1e6, 1),
                          "unidades": f"{bytes_ // 8192} páginas de 8 KB"})
    return filas


def estadisticas_grupos(con, ruta) -> list[tuple]:
    """(row_group, min xmin, max xmax, min ymin, max ymax) desde el pie del archivo."""
    return con.execute(f"""
        WITH m AS (
            SELECT row_group_id AS g, path_in_schema AS p,
                   TRY_CAST(stats_min_value AS DOUBLE) AS lo,
                   TRY_CAST(stats_max_value AS DOUBLE) AS hi
            FROM parquet_metadata('{ruta}')
        )
        SELECT g,
               min(lo) FILTER (WHERE p LIKE '%xmin'),
               max(hi) FILTER (WHERE p LIKE '%xmax'),
               min(lo) FILTER (WHERE p LIKE '%ymin'),
               max(hi) FILTER (WHERE p LIKE '%ymax')
        FROM m GROUP BY g ORDER BY g
    """).fetchall()


def fraccion_grupos(con) -> list[dict]:
    salida = []
    for etiqueta, ruta in (("ordenado (Hilbert)", EDIFICIOS), ("desordenado", EDIFICIOS_SIN_ORDEN)):
        stats = estadisticas_grupos(con, ruta)
        for fr in FRACCIONES:
            x0, y0, x1, y1 = ventana(fr)
            leidos = sum(1 for (_, xa, xb, ya, yb) in stats
                         if xa <= x1 and xb >= x0 and ya <= y1 and yb >= y0)
            salida.append({"archivo": etiqueta, "ventana": f"{fr:.0%}", "grupos": len(stats),
                           "grupos_leidos": leidos, "rho": round(leidos / len(stats), 3)})
    return salida


def figura_area_estudio(con) -> None:
    wkb = con.execute(
        f"SELECT ST_AsWKB(geom) FROM read_parquet('{EDIFICIOS}') USING SAMPLE {MUESTRA_MAPA} ROWS"
    ).fetchall()
    edificios = shapely.from_wkb([bytes(w[0]) for w in wkb])
    fig, ax = plt.subplots(figsize=(6.5, 9))
    gpd.GeoSeries(edificios, crs=4326).plot(ax=ax, color="#555555", linewidth=0)
    grilla = con.execute(f"SELECT ST_XMin(geom), ST_YMin(geom), ST_XMax(geom) - ST_XMin(geom) "
                         f"FROM read_parquet('{GRILLA}')").fetchall()
    for x, y, d in grilla:
        ax.add_patch(Rectangle((x, y), d, d, fill=False, lw=0.15, ec="#0072B2", alpha=0.5))
    for fr, color in zip(FRACCIONES, ("#D55E00", "#CC79A7", "#009E73")):
        x0, y0, x1, y1 = ventana(fr)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=2, ec=color, label=f"Ventana {fr:.0%}"))
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y0, Y1)
    ax.set_aspect("equal")
    ax.set_xlabel("Longitud (°, EPSG:4326)")
    ax.set_ylabel("Latitud (°, EPSG:4326)")
    ax.set_title(f"Bogotá D. C.: muestra de {len(edificios):,} edificaciones y grilla de ~500 m")
    ax.legend(loc="lower left", frameon=True, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURAS / "f1_area_estudio.png", dpi=300)
    plt.close(fig)


def figura_fraccion(filas: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ventanas = [f"{fr:.0%}" for fr in FRACCIONES]
    for k, (archivo, color) in enumerate((("ordenado (Hilbert)", "#D55E00"), ("desordenado", "#CC79A7"))):
        valores = [next(f["rho"] for f in filas if f["archivo"] == archivo and f["ventana"] == v) for v in ventanas]
        ax.bar([i + k * 0.38 for i in range(3)], valores, width=0.38, color=color, label=archivo)
    ax.plot([i + 0.19 for i in range(3)], list(FRACCIONES), "k--", marker="o", label="Fracción del área (ideal)")
    ax.set_xticks([i + 0.19 for i in range(3)], ventanas)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Ventana de consulta (fracción del área de estudio)")
    ax.set_ylabel("Fracción de grupos de filas leídos ρ(W)")
    ax.set_title("Grupos de filas que el empuje de predicados no puede descartar")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURAS / "f4_fraccion_grupos.png", dpi=300)
    plt.close(fig)


def escribir_csv(ruta, filas: list[dict]) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    print(f"[export] {ruta}")


def main() -> None:
    FIGURAS.mkdir(parents=True, exist_ok=True)
    con = conectar_duckdb(memoria="3GB")
    escribir_csv(RESULTADOS / "tabla_datos.csv", describir_parquet(con) + describir_postgis())
    fracciones = fraccion_grupos(con)
    escribir_csv(RESULTADOS / "fraccion_grupos.csv", fracciones)
    for f in fracciones:
        print(f"[audit] {f['archivo']:20} ventana {f['ventana']:>4}: {f['grupos_leidos']}/{f['grupos']} grupos (ρ = {f['rho']})")
    figura_fraccion(fracciones)
    figura_area_estudio(con)
    print(f"[export] figuras en {FIGURAS}")


if __name__ == "__main__":
    main()
