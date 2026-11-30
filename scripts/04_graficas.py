"""Paso 4: resumen estadístico y figuras a partir de resultados/benchmark*.csv.

Lee todos los archivos ``resultados/benchmark*.csv`` (uno por volumen de
datos: overture, sint_1M, sint_5M, sint_10M) y genera:

* resultados/resumen.csv: mediana, rango intercuartílico y n por
  volumen/experimento/variante/parámetro (latencia, CPU, RSS neto, lecturas).
* resultados/figuras/f3_e1_latencia.png   (E1: latencia por ventana y variante)
* resultados/figuras/f5_e1_lecturas.png   (E1: MB accedidos por variante)
* resultados/figuras/f6_e2_agregacion.png (E2: agregación por clase)
* resultados/figuras/f7_e3_memoria.png    (E3: latencia y RSS según memory_limit)
* resultados/figuras/f8_volumen.png       (E3 según volumen de datos)
* verificación de que todas las variantes devuelven el mismo resultado.

Las figuras 1 y 4 (área de estudio y fracción de grupos leídos) las genera
scripts/05_describir_datos.py porque no dependen de tiempos medidos.

Uso:

    python scripts/04_graficas.py
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from comun import FIGURAS, RESULTADOS  # noqa: E402

COLORES = {  # paleta Okabe-Ito (apta para daltonismo)
    "pg_gist": "#0072B2", "pg_brin": "#009E73", "pg_seq": "#56B4E9", "pg": "#0072B2",
    "ddb_bbox": "#D55E00", "ddb_sin_bbox": "#E69F00",
    "ddb_bbox_desordenado": "#CC79A7", "ddb": "#D55E00",
}
ORDEN_VOLUMEN = ["sint_1M", "sint_5M", "sint_10M", "overture"]
BLOQUE_PG = 8192  # bytes por página de PostgreSQL


def iqr(s: pd.Series) -> float:
    return s.quantile(0.75) - s.quantile(0.25)


def cargar() -> pd.DataFrame:
    archivos = sorted(RESULTADOS.glob("benchmark*.csv"))
    if not archivos:
        raise SystemExit("No hay resultados/benchmark*.csv: ejecute primero scripts/03_benchmark.py")
    df = pd.concat([pd.read_csv(f) for f in archivos], ignore_index=True)
    if "volumen" not in df.columns:
        df["volumen"] = "overture"
    df["volumen"] = df["volumen"].fillna("overture")
    # MB accedidos: DuckDB lee archivos (rchar); PostgreSQL lee páginas de 8 KB
    df["mb_accedidos"] = df["rchar_mb"].where(
        df["variante"].str.startswith("ddb"),
        (df["shared_hit"].fillna(0) + df["shared_read"].fillna(0)) * BLOQUE_PG / 1e6,
    )
    return df


def resumir(df: pd.DataFrame) -> pd.DataFrame:
    ok = df[df["error"].isna() | (df["error"] == "")].copy()
    base = ok[ok["experimento"] == "E0"].groupby("volumen")["rss_mb"].median()
    ok["rss_neto_mb"] = ok["rss_mb"] - ok["volumen"].map(base).fillna(0)
    agr = ok.groupby(["volumen", "experimento", "variante", "parametro"], sort=False).agg(
        n=("t_s", "size"),
        t_mediana_s=("t_s", "median"), t_iqr_s=("t_s", iqr),
        cpu_mediana_s=("cpu_s", "median"),
        rss_neto_mb=("rss_neto_mb", "median"),
        mb_accedidos=("mb_accedidos", "median"),
        read_mb=("read_mb", "median"),
        pg_exec_ms=("pg_exec_ms", "median"),
        shared_hit=("shared_hit", "median"), shared_read=("shared_read", "median"),
        temp_written=("temp_written", "median"),
    ).reset_index()
    # Ejecuciones fallidas (por ejemplo, sin memoria en E3) quedan registradas
    fallas = df[df["error"].notna() & (df["error"] != "")]
    if not fallas.empty:
        print("[audit] ejecuciones con error:")
        print(fallas.groupby(["volumen", "experimento", "variante", "parametro"])["error"].first().to_string())
    return agr


def verificar(df: pd.DataFrame) -> None:
    """Comprueba que todas las variantes de una misma consulta den el mismo valor."""
    d = df.dropna(subset=["resultado"]).copy()
    d = d[d["experimento"] != "E0"]
    d["consulta"] = d["volumen"] + " " + d["experimento"] + " " + d["parametro"].where(d["experimento"] == "E1", "")
    d["resultado"] = d["resultado"].str.replace(r"Decimal\('([^']*)'\)", r"\1", regex=True)
    for consulta, g in d.groupby("consulta"):
        valores = g.groupby("variante")["resultado"].first()
        estado = "OK" if valores.nunique() == 1 else "DIFERENCIA"
        print(f"[audit] {consulta.strip()}: {estado} {dict(valores) if estado != 'OK' else ''}")


def guardar(fig, nombre: str) -> None:
    fig.tight_layout()
    fig.savefig(FIGURAS / nombre, dpi=300)
    plt.close(fig)


def barras(res: pd.DataFrame, exp: str, valor: str, archivo: str, titulo: str, eje_y: str) -> None:
    d = res[res["experimento"] == exp]
    if d.empty:
        return
    tabla = d.pivot(index="parametro", columns="variante", values=valor)
    err = d.pivot(index="parametro", columns="variante", values="t_iqr_s") / 2 if valor == "t_mediana_s" else None
    fig, ax = plt.subplots(figsize=(8, 4.4))
    tabla.plot.bar(ax=ax, yerr=err, capsize=3, rot=0,
                   color=[COLORES.get(c, "#999999") for c in tabla.columns])
    ax.set_ylabel(eje_y)
    ax.set_xlabel("")
    ax.set_title(titulo)
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    guardar(fig, archivo)


def memoria(res: pd.DataFrame) -> None:
    d = res[(res["experimento"] == "E3") & (res["variante"] == "ddb")]
    if d.empty:
        return
    pg = res[(res["experimento"] == "E3") & (res["variante"] == "pg_gist")]["t_mediana_s"]
    fig, ax1 = plt.subplots(figsize=(8, 4.4))
    ax1.plot(d["parametro"], d["t_mediana_s"], "o-", color=COLORES["ddb"], label="DuckDB: latencia")
    if not pg.empty:
        ax1.axhline(pg.iloc[0], ls="--", color=COLORES["pg_gist"], label="PostGIS GiST: latencia")
    ax1.set_xlabel("memory_limit de DuckDB")
    ax1.set_ylabel("Latencia mediana (s)")
    ax2 = ax1.twinx()
    ax2.bar(d["parametro"], d["rss_neto_mb"], alpha=0.25, color="#555555", label="DuckDB: RSS neto")
    ax2.set_ylabel("RSS neto (MB)")
    fig.legend(loc="upper right", frameon=False, fontsize=8)
    ax1.set_title("E3. Cruce espacial edificios x grilla según presupuesto de memoria")
    guardar(fig, "f7_e3_memoria.png")


def volumen(res: pd.DataFrame) -> None:
    d = res[res["experimento"] == "E3"].copy()
    vols = [v for v in ORDEN_VOLUMEN if v in set(d["volumen"]) and v.startswith("sint")]
    if len(vols) < 2:
        print("[aviso] f8_volumen.png requiere al menos dos volúmenes sintéticos")
        return
    d = d[d["volumen"].isin(vols)]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for (variante, parametro), g in d.groupby(["variante", "parametro"]):
        g = g.set_index("volumen").reindex(vols)
        etiqueta = "PostGIS GiST" if variante == "pg_gist" else f"DuckDB {parametro}"
        if variante == "pg_gist":
            ax.plot(vols, g["t_mediana_s"], "s--", label=etiqueta, color=COLORES["pg_gist"])
        else:
            ax.plot(vols, g["t_mediana_s"], "o-", label=etiqueta)
    ax.set_xlabel("Volumen de datos sintéticos")
    ax.set_ylabel("Latencia mediana (s)")
    ax.set_title("E3 según volumen: punto de degradación por memoria")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(alpha=0.3)
    guardar(fig, "f8_volumen.png")


def main() -> None:
    df = cargar()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    res = resumir(df)
    res.to_csv(RESULTADOS / "resumen.csv", index=False)
    print(res.to_string(index=False))
    verificar(df)
    principal = "overture" if "overture" in set(res["volumen"]) else res["volumen"].iloc[0]
    r = res[res["volumen"] == principal]
    barras(r, "E1", "t_mediana_s", "f3_e1_latencia.png",
           "E1. Filtro espacial por ventana (fracción del área)", "Latencia mediana (s)")
    barras(r, "E1", "mb_accedidos", "f5_e1_lecturas.png",
           "E1. Datos accedidos por variante", "MB accedidos (mediana)")
    barras(r, "E2", "t_mediana_s", "f6_e2_agregacion.png",
           "E2. Agregación analítica por clase", "Latencia mediana (s)")
    memoria(r)
    volumen(res)
    print(f"[export] figuras en {FIGURAS}")


if __name__ == "__main__":
    main()
