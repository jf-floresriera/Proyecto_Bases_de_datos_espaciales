"""Fase 6 · Taller: reconstruye las figuras y tablas del laboratorio a partir de los datos del aula.

Entradas:  datos_taller/edificios_zona.parquet (el que escribe cada participante en el Momento A)
           o, si no existe, datos_taller/edificios_zona_plan_b.parquet (Plan B, versionado);
           hoja_resultados.csv (hoja del Momento E; la columna `propio` es opcional)
Salidas:   resultados/taller/*.csv y resultados/figuras_taller/*.png

Uso (desde proyectos/tema_01_duckdb_geoparquet/, dentro o fuera del contenedor):
    python scripts/05_figuras_taller.py

Solo necesita el lector Parquet del núcleo de DuckDB (sin la extensión spatial ni red):
la geometría llega en WKB, Shapely la decodifica y pyproj la transforma a EPSG:9377.
"""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyproj  # noqa: E402
import shapely  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

DATOS = Path("datos_taller")
RES = Path("resultados") / "taller"
FIG = Path("resultados") / "figuras_taller"

# Mismos valores que el taller (01_taller_duckdb_geoparquet.qmd)
ZONA = dict(xmin=-74.10, ymin=4.60, xmax=-74.05, ymax=4.67)
CAMPUS = (-74.0925, 4.6295, -74.0775, 4.6455)  # Ciudad Universitaria (Momento C)
ROW_GROUP_SIZE = 10_000

# Identidad fija por motor, igual que en scripts/04_resumen_y_figuras.py
AZUL, NARANJA = "#257de0", "#f47230"
TEXTO, TEXTO_2, REJILLA, GRIS = "#191919", "#666666", "#e6e6e6", "#9a9a9a"
CLASES = ["(sin clase)", "commercial", "apartments", "house", "residential", "university", "retail"]
COLOR_CLASE = dict(zip(CLASES, ["#c9c9c9", "#257de0", "#7b3fb0", "#2a9d5c", "#d1495b", "#f47230", "#8c6d1f"]))


def estilo():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": REJILLA,
        "axes.labelcolor": TEXTO_2, "xtick.color": TEXTO_2, "ytick.color": TEXTO,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEXTO,
        "axes.titlelocation": "left", "figure.dpi": 150, "savefig.dpi": 200, "savefig.bbox": "tight",
    })


def guardar(fig, nombre):
    fig.savefig(FIG / nombre)
    plt.close(fig)
    print("figura:", FIG / nombre)


def archivo_ordenado():
    propio = DATOS / "edificios_zona.parquet"
    return propio if propio.exists() else DATOS / "edificios_zona_plan_b.parquet"


def leer(con, ruta):
    """Atributos y geometrías (WKB → Shapely) del GeoParquet, en el orden del archivo."""
    df = con.execute(f"""
        SELECT coalesce(clase, '(sin clase)') AS clase, height, num_floors, geometry
        FROM read_parquet('{ruta}')
    """).df()
    geoms = shapely.from_wkb(df.pop("geometry").map(bytes).to_numpy())
    return df, geoms


def a_9377(geoms):
    """EPSG:4326 → MAGNA-SIRGAS Origen Nacional (EPSG:9377), en orden longitud, latitud."""
    t = pyproj.Transformer.from_crs(4326, 9377, always_xy=True)
    return shapely.transform(geoms, lambda xy: np.column_stack(t.transform(xy[:, 0], xy[:, 1])))


def anillos(geoms):
    """Anillos exteriores como arreglos de coordenadas, para dibujar con PolyCollection."""
    partes = shapely.get_parts(geoms)
    return [np.asarray(shapely.get_coordinates(shapely.get_exterior_ring(p))) for p in partes]


def grupos_de_filas(con, ruta):
    """Caja de cada grupo de filas según las estadísticas min/max del pie del archivo."""
    return con.execute(f"""
        SELECT row_group_id AS grupo, any_value(row_group_num_rows) AS filas,
               min(TRY_CAST(stats_min AS DOUBLE)) FILTER (WHERE path_in_schema = 'bbox, xmin') AS xmin,
               max(TRY_CAST(stats_max AS DOUBLE)) FILTER (WHERE path_in_schema = 'bbox, xmax') AS xmax,
               min(TRY_CAST(stats_min AS DOUBLE)) FILTER (WHERE path_in_schema = 'bbox, ymin') AS ymin,
               max(TRY_CAST(stats_max AS DOUBLE)) FILTER (WHERE path_in_schema = 'bbox, ymax') AS ymax
        FROM parquet_metadata('{ruta}') GROUP BY row_group_id ORDER BY row_group_id
    """).df()


def toca_campus(g):
    x0, y0, x1, y1 = CAMPUS
    return (g.xmin <= x1) & (g.xmax >= x0) & (g.ymin <= y1) & (g.ymax >= y0)


def fig_mapa(geoms, df):
    fig, ax = plt.subplots(figsize=(6.4, 7.6))
    polys = anillos(geoms)
    clases = np.repeat(df["clase"].to_numpy(), shapely.get_num_geometries(geoms))
    colores = [COLOR_CLASE.get(c, GRIS) for c in clases]
    ax.add_collection(PolyCollection(polys, facecolors=colores, edgecolors="none", rasterized=True))
    x0, y0, x1, y1 = CAMPUS
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=2, ec=TEXTO, ls="--"))
    ax.text(x1 + 0.0007, y1, "Ventana del Momento C\n(Ciudad Universitaria)", va="top", fontsize=8.5, color=TEXTO,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.9))
    ax.set_xlim(ZONA["xmin"], ZONA["xmax"])
    ax.set_ylim(ZONA["ymin"], ZONA["ymax"])
    ax.set_aspect(1 / np.cos(np.radians(4.635)))
    ax.set_xlabel("Longitud (°)")
    ax.set_ylabel("Latitud (°)")
    ax.set_title(f"{len(geoms):,} edificios de la zona del taller".replace(",", " "))
    presentes = [c for c in CLASES if c in set(df["clase"])]
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COLOR_CLASE[c]) for c in presentes],
              labels=presentes, title="Clase (Overture)", loc="lower left", fontsize=8, title_fontsize=8.5,
              frameon=True, framealpha=0.9)
    guardar(fig, "t1_mapa_zona.png")


def fig_area(df, area_m2):
    d = df.assign(area_ha=area_m2 / 1e4).groupby("clase").agg(edificios=("clase", "size"), area_ha=("area_ha", "sum"))
    d = d.sort_values("area_ha", ascending=False)
    principales = d.head(6)
    otras = d.iloc[6:].sum()
    if len(d) > 6:
        principales = pd.concat([principales, pd.DataFrame([otras], index=["otras clases"])])
    d.round(1).to_csv(RES / "area_por_clase.csv")
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    y = np.arange(len(principales))[::-1]
    ax.barh(y, principales["area_ha"], color=[COLOR_CLASE.get(c, GRIS) for c in principales.index])
    ax.set_yticks(y, principales.index)
    ax.tick_params(axis="y", length=0)
    for yi, v in zip(y, principales["area_ha"]):
        ax.text(v + principales["area_ha"].max() * 0.01, yi, f"{v:,.0f} ha".replace(",", " "), va="center", fontsize=9)
    ax.set_xlabel("Área construida (ha), calculada en EPSG:9377")
    ax.set_title(f"Área construida por clase: {area_m2.sum() / 1e4:,.1f} ha en total".replace(",", " ").replace(".", ","))
    ax.grid(axis="x", color=REJILLA)
    ax.set_axisbelow(True)
    guardar(fig, "t2_area_por_clase.png")


def fig_grupos(geoms, g_ord, g_ale, mb_ord, mb_ale):
    fondo = anillos(geoms)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 5.6), sharey=True)
    for ax, g, titulo, mb in ((axes[0], g_ord, "Ordenado por la curva de Hilbert", mb_ord),
                              (axes[1], g_ale, "Orden pseudoaleatorio (control)", mb_ale)):
        ax.add_collection(PolyCollection(fondo, facecolors="#d9d9d9", edgecolors="none", rasterized=True))
        leidos = toca_campus(g)
        for _, r in g.iterrows():
            toca = toca_campus(r)
            # Solo contornos: en el archivo desordenado las 12 cajas coinciden casi por completo
            ax.add_patch(Rectangle((r.xmin, r.ymin), r.xmax - r.xmin, r.ymax - r.ymin, fill=False,
                                   lw=1.6 if toca else 0.9, ec=AZUL if toca else GRIS, ls="-" if toca else ":"))
        x0, y0, x1, y1 = CAMPUS
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=2, ec=TEXTO, ls="--"))
        ax.set_xlim(ZONA["xmin"] - 0.002, ZONA["xmax"] + 0.002)
        ax.set_ylim(ZONA["ymin"] - 0.002, ZONA["ymax"] + 0.002)
        ax.set_aspect(1 / np.cos(np.radians(4.635)))
        ax.set_title(f"{titulo}\n{int(leidos.sum())} de {len(g)} grupos tocan la ventana · {mb:.1f} MB")
        ax.set_xlabel("Longitud (°)")
    axes[0].set_ylabel("Latitud (°)")
    fig.suptitle("Caja de cada grupo de filas según el pie del archivo (azul continuo: se lee; gris punteado: se descarta)",
                 x=0.01, ha="left", fontweight="bold", color=TEXTO, fontsize=11)
    fig.tight_layout()
    guardar(fig, "t3_grupos_de_filas.png")


def fig_calidad(df):
    n = len(df)
    d = pd.Series({
        "clase": (df["clase"] != "(sin clase)").sum(),
        "número de pisos": df["num_floors"].notna().sum(),
        "altura (height)": df["height"].notna().sum(),
    })
    pd.DataFrame({"con_valor": d, "total": n, "porcentaje": (100 * d / n).round(2)}).to_csv(RES / "calidad_atributos.csv")
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    y = np.arange(len(d))[::-1]
    ax.barh(y, 100 * d / n, color=AZUL)
    ax.barh(y, 100 - 100 * d / n, left=100 * d / n, color="#ececec")
    ax.set_yticks(y, d.index)
    ax.tick_params(axis="y", length=0)
    for yi, v in zip(y, d):
        ax.text(min(100 * v / n, 80) + 1.5, yi, f"{100 * v / n:.1f} % ({v:,})".replace(",", " ").replace(".", ","),
                va="center", fontsize=9)
    ax.set_xlim(0, 100)
    ax.set_xlabel(f"Edificios con el atributo (% de {n:,})".replace(",", " "))
    ax.set_title("Calidad de datos: ¿qué atributos trae Overture en la zona?")
    guardar(fig, "t4_calidad_atributos.png")


def fig_hoja():
    ruta = Path("hoja_resultados.csv")
    if not ruta.exists():
        print("sin hoja_resultados.csv: se omite t5")
        return
    h = pd.read_csv(ruta)
    t = h[h["unidad"] == "ms"].copy()
    tiene_propio = t["propio"].notna().any()
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.0))
    for ax, consulta in zip(axes, ["Consulta 1 (ventana)", "Consulta 2 (agregación)"]):
        d = t[t["consulta"] == consulta].set_index("motor").loc[["DuckDB", "PostGIS"]]
        x = np.arange(2)
        ancho = 0.38 if tiene_propio else 0.6
        ax.bar(x - (ancho / 2 if tiene_propio else 0), d["referencia"], ancho, color=[AZUL, NARANJA],
               label="referencia del equipo")
        if tiene_propio:
            ax.bar(x + ancho / 2, d["propio"], ancho, color="white", edgecolor=[AZUL, NARANJA], hatch="///",
                   label="resultado propio")
            ax.legend(frameon=False, fontsize=8)
        for xi, v in zip(x - (ancho / 2 if tiene_propio else 0), d["referencia"]):
            ax.text(xi, v, f"{v:.1f} ms".replace(".", ","), ha="center", va="bottom", fontsize=9)
        ax.set_xticks(x, ["DuckDB\n(GeoParquet + bbox)", "PostGIS\n(tabla + GiST)"])
        ax.set_ylabel("Latencia (ms)")
        ax.set_title(consulta)
        ax.grid(axis="y", color=REJILLA)
        ax.set_axisbelow(True)
    fig.suptitle("Momento C: mismo SQL, dos motores" + ("" if tiene_propio else " (referencia del equipo)"), x=0.01, ha="left", fontweight="bold", color=TEXTO)
    fig.tight_layout()
    guardar(fig, "t5_hoja_momento_c.png")


def main():
    RES.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    estilo()
    con = duckdb.connect()
    ordenado = archivo_ordenado()
    print("archivo:", ordenado)

    # Control: el mismo contenido en orden pseudoaleatorio y el mismo tamaño de grupo
    aleatorio = DATOS / "edificios_zona_desordenado.parquet"
    con.execute(f"""
        COPY (SELECT * FROM read_parquet('{ordenado}') ORDER BY hash(id))
        TO '{aleatorio}' (FORMAT PARQUET, ROW_GROUP_SIZE {ROW_GROUP_SIZE}, COMPRESSION zstd)
    """)

    df, geoms = leer(con, ordenado)
    area_m2 = shapely.area(a_9377(geoms))
    g_ord, g_ale = grupos_de_filas(con, ordenado), grupos_de_filas(con, aleatorio)
    mb_ord, mb_ale = ordenado.stat().st_size / 1e6, aleatorio.stat().st_size / 1e6

    resumen = pd.DataFrame([
        ("edificios", len(df)),
        ("area_construida_ha", round(area_m2.sum() / 1e4, 1)),
        ("grupos_de_filas", len(g_ord)),
        ("grupos_que_tocan_la_ventana_ordenado", int(toca_campus(g_ord).sum())),
        ("grupos_que_tocan_la_ventana_desordenado", int(toca_campus(g_ale).sum())),
        ("mb_geoparquet_ordenado", round(mb_ord, 1)),
        ("mb_geoparquet_desordenado", round(mb_ale, 1)),
    ], columns=["medida", "valor"])
    resumen.to_csv(RES / "resumen_taller.csv", index=False)
    pd.concat([g_ord.assign(archivo="ordenado"), g_ale.assign(archivo="desordenado")]).to_csv(
        RES / "grupos_de_filas.csv", index=False)
    print(resumen.to_string(index=False))

    fig_mapa(geoms, df)
    fig_area(df, area_m2)
    fig_grupos(geoms, g_ord, g_ale, mb_ord, mb_ale)
    fig_calidad(df)
    fig_hoja()


if __name__ == "__main__":
    main()
