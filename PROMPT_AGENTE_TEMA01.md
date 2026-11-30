
## 7. Tareas adicionales (presentación y taller)

12. **Datos para el taller**: los datos no están en el repositorio; se generan con `scripts/01_preparar_datos.py`. Genera con anticipación tanto la versión de Overture como la sintética de 2 millones, comprueba el tamaño de `datos/*.parquet` y prepara una forma de compartirlos con la cohorte el día de la sesión (por ejemplo, un enlace de Drive o una memoria USB) por si la red del aula falla. Documenta esa alternativa en la sección "Preparación previa" del taller.
13. **Imágenes reales con licencia abierta** para `proyectos/tema_01_duckdb_geoparquet/presentacion/index.html`: busca en Wikimedia Commons u otras fuentes con licencia CC0, CC BY o CC BY-SA imágenes que aporten (por ejemplo, una curva de Hilbert, un diagrama de árbol R, una foto aérea de Bogotá). Descárgalas a `presentacion/img/`, insértalas en las diapositivas que correspondan y agrega antes de las referencias una diapositiva "Créditos de imágenes" con título, autor, fuente (URL) y licencia de cada una. No uses imágenes sin licencia clara.
14. **Resultados en la presentación HTML**: cuando exista `resultados/resumen.csv`, reemplaza la diapositiva "Resultados" del `index.html` con las cifras reales (barras y contadores) y actualiza también el `.qmd` de diapositivas.

## 8. Plan del artículo científico (actualización)

Lee `docs/plan_del_articulo.md`: describe los datos (Bogotá, Overture Maps), el esquema del benchmark, los experimentos E0 a E4, las 8 tablas, las 8 figuras y la relación con las semanas del curso.

15. Sigue el **orden de ejecución** de ese documento: datos de Overture → `02_cargar_postgis.py` → `05_describir_datos.py` → `03_benchmark.py --volumen overture` → barrido sintético de 1, 5 y 10 M (cada uno con su `--volumen` y su `--salida`) → `04_graficas.py`.
16. Verifica en la salida de `02_cargar_postgis.py` que EPSG:9377 quedó registrado y que el índice BRIN existe; en `04_graficas.py`, que la auditoría diga `OK` también para E4 (misma área en ambos motores).
17. Completa en el informe las tablas `@tbl-datos`, `@tbl-resultados-e1` (incluidas las columnas ρ), `@tbl-resultados-e2`, `@tbl-resultados-e3`, `@tbl-resultados-volumen` y `@tbl-resultados-e4`, y activa las figuras comentadas. Redacta resultados y discusión contrastando H1 a H4 con énfasis en los conceptos del curso (GiST, BRIN, `EXPLAIN (ANALYZE, BUFFERS)`, TOAST, WKB, DE-9IM, EPSG:9377).
