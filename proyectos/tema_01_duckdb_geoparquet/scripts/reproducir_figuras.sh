#!/usr/bin/env bash
# Reconstruye todas las figuras del Tema 01 y, si Quarto está instalado, las diapositivas.
#
# Uso (desde proyectos/tema_01_duckdb_geoparquet):
#   docker compose up -d --build
#   docker exec tema01_bench bash scripts/reproducir_figuras.sh
#
# Requisitos de cada paso:
#   04  resultados/benchmark.csv, ingesta.csv y almacenamiento.csv (salida de 03_benchmark.py)
#   05  datos_taller/edificios_zona.parquet o el Plan B versionado; hoja_resultados.csv
#   06  ninguno (figura conceptual de la curva de Hilbert)
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 04: resumen del benchmark y figuras del informe (resultados/figuras/) =="
python scripts/04_resumen_y_figuras.py

echo "== 05: figuras del taller (resultados/figuras_taller/) =="
python scripts/05_figuras_taller.py

echo "== 06: figura conceptual de la presentación (resultados/figuras/p1_curva_hilbert.png) =="
python scripts/06_figuras_presentacion.py

if command -v quarto >/dev/null 2>&1; then
  echo "== Quarto: diapositivas y taller =="
  quarto render 01_slides_duckdb_geoparquet.qmd
  quarto render 01_taller_duckdb_geoparquet.qmd --to html
else
  echo "Quarto no está en este entorno: renderice los .qmd desde el equipo anfitrión con 'quarto render'."
fi
