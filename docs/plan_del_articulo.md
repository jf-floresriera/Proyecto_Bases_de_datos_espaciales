# Plan del artículo científico · Tema 01

Artículo: *Procesamiento analítico columnar y formatos nativos de nube: DuckDB espacial y GeoParquet frente a PostgreSQL/PostGIS*.
Documento fuente: [`proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.qmd`](../proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.qmd).

## Datos

* **Lugar**: zona urbana de **Bogotá D. C., Colombia**, rectángulo $[-74.23, -73.99] \times [4.47, 4.84]$ en EPSG:4326.
* **Datos reales**: huellas de edificaciones de **Overture Maps** (tema `buildings`), leídas directamente del almacenamiento S3 público con DuckDB.
* **Grilla**: celdas cuadradas de 0.0045° (~500 m) sobre la misma extensión.
* **Datos sintéticos**: 1, 5 y 10 millones de polígonos con semilla fija dentro del mismo rectángulo (pregunta 2: límite de memoria).
* **Sistema de referencia métrico**: MAGNA-SIRGAS / Origen Nacional (EPSG:9377), registrado en `spatial_ref_sys` con `sql/01_epsg_9377.sql`.

## Esquema del benchmark

```text
Datos de Bogotá (Overture) + grilla de ~500 m + sintéticos de 1, 5 y 10 M
        │
        ├── GeoParquet ordenado por Hilbert (con bbox y columna orden) ──┐
        ├── GeoParquet desordenado (control)                            ├──► DuckDB 1.5.6
        ├── PostGIS t01.edificios con GiST                               ├──► PostGIS 17
        └── PostGIS t01.edificios_brin (mismo orden de Hilbert) con BRIN ┘
                                 │
          misma CPU y RAM en Docker · 1 calentamiento + 5 repeticiones
                                 │
  E0 línea base · E1 ventanas 1/10/50 % · E2 agregación · E3 cruce + memoria · E4 área EPSG:9377
                                 │
   latencia · CPU · RAM (RSS) · MB leídos · EXPLAIN (ANALYZE, BUFFERS) · docker stats
                                 │
        verificación: todas las variantes devuelven el mismo resultado
                                 │
              resumen.csv · tabla_datos.csv · fraccion_grupos.csv → tablas y figuras
```

## Experimentos

| Código | Consulta | Variantes |
|:-|:--|:--|
| E0 | `SELECT 1` | Línea base del proceso DuckDB |
| E1 | Conteo en ventanas del 1 %, 10 % y 50 % del área | `pg_gist`, `pg_brin`, `pg_seq`, `ddb_bbox`, `ddb_sin_bbox`, `ddb_bbox_desordenado` |
| E2 | Conteo y altura media por clase | `pg`, `ddb` |
| E3 | Edificaciones por celda (cruce espacial) | `pg_gist`; `ddb` con 256 MB, 512 MB, 1 GB y 2 GB; repetido con 1, 5 y 10 M |
| E4 | Área construida por clase en EPSG:9377 | `pg`, `ddb` |

Hipótesis: **H1** GiST gana en ventanas pequeñas y DuckDB en grandes y en agregaciones · **H2** el `bbox` solo sirve con archivo ordenado · **H3** bajar `memory_limit` degrada el cruce hasta fallar · **H4** un BRIN sobre datos ordenados reproduce la poda de Parquet con un índice mucho más pequeño que GiST.

## Tablas (8)

| N.º | Etiqueta | Contenido | Origen |
|:-:|:--|:--|:--|
| 1 | `@tbl-relacion-curso` | Correspondencia entre semanas del curso y el proyecto | Redactada |
| 2 | `@tbl-entorno` | Versiones, CPU, RAM y equipo anfitrión | Redactada (completar equipo) |
| 3 | `@tbl-matriz-experimental` | Experimentos E0 a E4 | Redactada |
| 4 | `@tbl-datos` | Filas y tamaño: GeoParquet frente a *heap*, GiST, BRIN y TOAST | `05_describir_datos.py` → `tabla_datos.csv` |
| 5 | `@tbl-resultados-e1` | ρ(W) y latencia por ventana y variante, aceleración *S* | `fraccion_grupos.csv` + `resumen.csv` |
| 6 | `@tbl-resultados-e2` | Agregación: latencia, CPU, RSS, MB accedidos | `resumen.csv` |
| 7 | `@tbl-resultados-e3` y `@tbl-resultados-volumen` | Cruce según memoria y según volumen | `resumen.csv` (varios `benchmark*.csv`) |
| 8 | `@tbl-resultados-e4` | Área por clase en EPSG:9377 en ambos motores | `resumen.csv` (columna resultado) |

## Figuras (8)

| N.º | Etiqueta | Contenido | Archivo |
|:-:|:--|:--|:--|
| 1 | `@fig-area-estudio` | Bogotá: edificaciones, grilla y ventanas de E1 | `f1_area_estudio.png` (script 05) |
| 2 | `@fig-arquitecturas` | Cliente-servidor frente a *in-process* | diagrama en las diapositivas |
| 3 | `@fig-e1-latencia` | Latencia por ventana y variante | `f3_e1_latencia.png` (script 04) |
| 4 | `@fig-fraccion-grupos` | Grupos de filas leídos: ordenado frente a desordenado | `f4_fraccion_grupos.png` (script 05) |
| 5 | `@fig-e1-lecturas` | MB accedidos por variante | `f5_e1_lecturas.png` (script 04) |
| 6 | `@fig-e2-agregacion` | Agregación por clase | `f6_e2_agregacion.png` (script 04) |
| 7 | `@fig-e3-memoria` | Latencia y RSS según `memory_limit` | `f7_e3_memoria.png` (script 04) |
| 8 | `@fig-volumen` | Latencia según volumen (1, 5, 10 M) | `f8_volumen.png` (script 04) |

Ecuaciones: `@eq-fraccion-grupos` (fracción de grupos leídos) y `@eq-aceleracion` (aceleración *S*).

## Énfasis en los contenidos de la asignatura

| Semana | Contenido | Dónde aparece |
|:-:|:--|:--|
| 1-2 | Docker Compose, `db-postgis`, volúmenes, `psql` | `docker-compose.yml`, taller paso 1 |
| 3 | Cliente-servidor, ACID, OGC Simple Features, WKB, `spatial_ref_sys`, EPSG:9377 con `ON CONFLICT` | Marco teórico, `sql/01_epsg_9377.sql`, carga vía WKB, E4 |
| 5 | Diseño lógico, claves, atomicidad de la geometría | Esquema `t01` con claves primarias |
| 6 | DDL físico, TOAST, cajas envolventes, DML masivo | Tabla 4 (tamaños), carga por lotes |
| 7 | Spatial SQL y DE-9IM | `ST_Intersects` en E1 y E3 |
| 8 | Árbol R, GiST, BRIN, `&&`, `EXPLAIN (ANALYZE, BUFFERS)`, `ST_IsValid` | Variantes `pg_gist`, `pg_brin`, `pg_seq`; perfilamiento; auditoría de validez |
| 13 | DuckDB espacial y GeoParquet | Tecnología evaluada |

## Orden de ejecución

```bash
docker compose up -d --build
# Datos reales de Bogotá
docker compose exec lab python scripts/01_preparar_datos.py
docker compose exec lab python scripts/02_cargar_postgis.py
docker compose exec lab python scripts/05_describir_datos.py
docker compose exec lab python scripts/03_benchmark.py --reps 5 --volumen overture
# Barrido de volumen (repetir con 1000000, 5000000 y 10000000)
docker compose exec lab python scripts/01_preparar_datos.py --fuente sintetico --n 1000000
docker compose exec lab python scripts/02_cargar_postgis.py
docker compose exec lab python scripts/03_benchmark.py --solo E3 --volumen sint_1M --salida resultados/benchmark_sint_1M.csv
# Tablas y figuras
docker compose exec lab python scripts/04_graficas.py
```

`05_describir_datos.py` se ejecuta con los datos de Overture cargados, antes del barrido sintético, porque este sobrescribe los archivos de `datos/`.
