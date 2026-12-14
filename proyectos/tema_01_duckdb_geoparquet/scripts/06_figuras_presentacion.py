"""Fase 7 · Presentación: figuras conceptuales de las diapositivas que no dependen de mediciones.

Entradas:  ninguna (geometría calculada)
Salidas:   resultados/figuras/p1_curva_hilbert.png

Uso (desde proyectos/tema_01_duckdb_geoparquet/):
    python scripts/06_figuras_presentacion.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

FIG = Path("resultados") / "figuras"
TEXTO = "#191919"


def hilbert_d2xy(n, d):
    """Celda (x, y) de la posición d sobre una curva de Hilbert de n × n celdas (n potencia de 2)."""
    x = y = 0
    s, t = 1, d
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x, y = x + s * rx, y + s * ry
        t //= 4
        s *= 2
    return x, y


def fig_hilbert(n=16, grupos=4):
    puntos = np.array([hilbert_d2xy(n, d) for d in range(n * n)]) + 0.5
    segmentos = np.stack([puntos[:-1], puntos[1:]], axis=1)
    # Cada tramo de la curva, coloreado por el "grupo de filas" al que caería al escribir el archivo
    grupo = np.arange(len(segmentos)) * grupos // len(segmentos)
    colores = np.array(["#257de0", "#2a9d5c", "#f47230", "#7b3fb0"])[grupo]
    fig, ax = plt.subplots(figsize=(5.2, 5.2))
    ax.add_collection(LineCollection(segmentos, colors=colores, linewidths=2.4, capstyle="round"))
    for g in range(grupos):
        x = puntos[g * len(puntos) // grupos:(g + 1) * len(puntos) // grupos]
        ax.text(x[:, 0].mean(), x[:, 1].mean(), f"grupo {g + 1}", ha="center", va="center", fontsize=11,
                fontweight="bold", color=TEXTO, bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(0, n)
    ax.set_ylim(0, n)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"Curva de Hilbert de {n} × {n} celdas: posiciones vecinas en el archivo\n"
                 "son vecinas en el mapa, y cada grupo de filas cubre un cuadrante compacto",
                 loc="left", fontsize=10, color=TEXTO)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "p1_curva_hilbert.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("figura:", FIG / "p1_curva_hilbert.png")


if __name__ == "__main__":
    fig_hilbert()
