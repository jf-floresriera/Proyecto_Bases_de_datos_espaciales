<img src="../../assets/readme/banner.svg" alt="Tema 01 · DuckDB espacial y GeoParquet frente a PostgreSQL/PostGIS" width="100%">

# Tema 01 · DuckDB espacial y GeoParquet frente a PostGIS

Equipo 01: Jesús Enrique Flores Riera y Raúl Andrés Posada Maldonado · Bases de datos espaciales, 2026-2

Esta carpeta contiene dos flujos independientes. Cada uno corre en su propio entorno:

| | Flujo 1: informe y figuras | Flujo 2: taller de aula |
|:--|:--|:--|
| **Para qué** | Reproducir las mediciones, las tablas y las figuras | Ejecutar las celdas interactivas de `01_taller_duckdb_geoparquet.qmd` |
| **Contenedor** | `tema01_bench` (PostGIS y DuckDB juntos) | `contenedor_sig_unal` (servicio `analisis-geo`) y `contenedor_postgis_unal` (servicio `db-postgis`) |
| **Base de datos** | `bench` (usuario y contraseña `bench`) | `sig_db_unal` (usuario `profe_unal`) |
| **Python / DuckDB** | `/opt/venv/bin/python`, DuckDB 2.0.1 | `/usr/bin/python3`, DuckDB 1.4.4 |
| **Dónde está el `docker-compose.yml`** | En esta carpeta | En la carpeta del entorno del curso |
| **Esta carpeta dentro del contenedor** | `/tema01` | `/home/rstudio/work/bde-proyecto-final-group-1/proyectos/tema_01_duckdb_geoparquet` |

La tabla `divpol.municipios` del Momento D solo existe en `sig_db_unal`; por eso el taller no se puede ejecutar completo en `tema01_bench`.

El `docker-compose.yml` de la raíz del repositorio pertenece a un diseño ampliado que no se usó para el informe. Ninguno de los dos flujos lo necesita.

El taller oficial es `01_taller_duckdb_geoparquet.qmd`. La carpeta [`taller_final_simplificado/`](taller_final_simplificado/README.md) es una práctica corta complementaria (15 minutos, solo con DuckDB y sin Docker).

<img src="../../assets/readme/divider.svg" alt="" width="100%">

## Flujo 1: reproducir el informe y las figuras

Requisitos: Git, Docker con al menos 8 GB de memoria asignada, unos 2 GB libres para los datos e internet para la primera descarga.

Desde la raíz del repositorio:

```bash
cd proyectos/tema_01_duckdb_geoparquet
docker compose up -d --build
docker compose ps
```

Cuando `tema01_bench` figure como `healthy`, se ejecutan los scripts en orden:

```bash
docker exec tema01_bench python scripts/00_descargar_overture.py
docker exec tema01_bench python scripts/01_preparar_datos.py
docker exec tema01_bench python scripts/02_cargar_postgis.py
docker exec tema01_bench python scripts/03_benchmark.py --reps 5
docker exec tema01_bench python scripts/04_resumen_y_figuras.py
docker exec tema01_bench python scripts/05_figuras_taller.py
docker exec tema01_bench python scripts/06_figuras_presentacion.py
```

| Script | Lee | Escribe |
|:--|:--|:--|
| `00_descargar_overture.py` | Overture Maps `2026-11-18.0` en Amazon S3 | `datos/` (edificios de Bogotá) |
| `01_preparar_datos.py` | `datos/` | GeoParquet ordenado y desordenado, tabla DuckDB y grilla, en `datos/` |
| `02_cargar_postgis.py` | `datos/` | Tablas e índices GiST en la base `bench`; `resultados/ingesta.csv` |
| `03_benchmark.py` | `datos/` y la base `bench` | `resultados/benchmark.csv` y `resultados/planes/` |
| `04_resumen_y_figuras.py` | `resultados/*.csv` | `resultados/resumen.csv` y `resultados/figuras/` |
| `05_figuras_taller.py` | `datos_taller/` y `hoja_resultados.csv` | `resultados/taller/` y `resultados/figuras_taller/` |
| `06_figuras_presentacion.py` | Nada (geometría calculada) | `resultados/figuras/p1_curva_hilbert.png` |

* La descarga del script 00 tardó unos 10 minutos en nuestra prueba; depende de la red.
* `datos/` no se versiona: se regenera con los scripts 00 y 01.
* Los scripts 02 a 04 **sobrescriben** las mediciones publicadas en `resultados/`. Para recuperarlas: `git restore resultados`.
* Para reconstruir solo las figuras con las mediciones ya publicadas basta `docker exec tema01_bench bash scripts/reproducir_figuras.sh`.
* Los tiempos absolutos cambian con el equipo. Deben coincidir los conteos y las huellas de resultado.
* En equipos ARM (Apple Silicon) la imagen corre emulada; sirve para comparar los motores entre sí, no con otras máquinas.

Para terminar, `docker compose down` detiene el contenedor.

Resultados publicados que se reproducen con este flujo:

<img src="../../assets/readme/resultados.svg" alt="Barras animadas: latencia y espacio de DuckDB frente a PostGIS" width="100%">

### Usar Visual Studio Code con `tema01_bench`

Las bibliotecas están en `/opt/venv`, no en el Python del sistema. [`.vscode/settings.json`](.vscode/settings.json) ya selecciona ese intérprete:

1. Paleta de comandos → **Dev Containers: Attach to Running Container...** → `tema01_bench`.
2. **File → Open Folder...** → `/tema01`. La configuración solo se aplica si se abre esta carpeta, no una superior.
3. Si VS Code recuerda otro intérprete y aparece `No module named 'duckdb'`: **Python: Select Interpreter** → `/opt/venv/bin/python`.

<img src="../../assets/readme/divider.svg" alt="" width="100%">

## Flujo 2: taller de aula

El taller usa el entorno Docker del curso (capítulo de despliegue Docker del libro). La carpeta que contiene su `docker-compose.yml` se monta en `/home/rstudio/work`, así que este repositorio se clona **dentro** de ella:

```text
carpeta-del-entorno-del-curso/        → /home/rstudio/work
├── docker-compose.yml                  (servicios analisis-geo y db-postgis)
└── bde-proyecto-final-group-1/         (este repositorio)
    └── proyectos/tema_01_duckdb_geoparquet/
```

Desde la carpeta del entorno del curso:

```bash
git clone https://github.com/CursosGeoCorp/bde-proyecto-final-group-1.git
docker compose up -d
docker compose ps
```

### Opción A: Jupyter Lab

Jupyter Lab corre en `contenedor_sig_unal` y arranca con él, desde `/home/rstudio/work`. El puerto 8888 del contenedor se publica en el equipo como **8889**.

1. Generar el cuaderno a partir del `.qmd` (una sola vez):

   ```bash
   docker exec -w /home/rstudio/work/bde-proyecto-final-group-1/proyectos/tema_01_duckdb_geoparquet contenedor_sig_unal quarto convert 01_taller_duckdb_geoparquet.qmd
   ```

2. Abrir `http://localhost:8889` y escribir el token pedagógico del curso: `geomatica2025`.
3. Entrar a `bde-proyecto-final-group-1/proyectos/tema_01_duckdb_geoparquet/` y abrir `01_taller_duckdb_geoparquet.ipynb`.

Si la página no responde, iniciar el servicio a mano:

```bash
docker exec -d contenedor_sig_unal jupyter lab --ip=0.0.0.0 --port=8888 --no-browser --allow-root --ServerApp.token=geomatica2025
```

Si el token no es aceptado, consultar el que está en uso:

```bash
docker exec contenedor_sig_unal jupyter server list
```

### Opción B: Visual Studio Code

1. **Dev Containers: Attach to Running Container...** → `contenedor_sig_unal`.
2. Abrir la carpeta `/home/rstudio/work/bde-proyecto-final-group-1/proyectos/tema_01_duckdb_geoparquet`.
3. **Python: Select Interpreter** → `/usr/bin/python3`. La ruta `/opt/venv` de `.vscode/settings.json` es la de `tema01_bench` y no existe en este contenedor.

### Dentro del taller

* Sin acceso a Amazon S3, se usa `datos_taller/edificios_zona_plan_b.parquet` (sección *Plan B* del taller).
* Las figuras del Momento E se generan con `05_figuras_taller.py` en `tema01_bench` (Flujo 1). Los dos contenedores ven la misma carpeta, así que el script encuentra el archivo que escribió el taller.
* El resultado se revisa en QGIS Desktop o, sin instalar nada, en [GeoLibre](https://viewer.geolibre.app); el Momento D explica ambas vías.

<img src="../../assets/readme/divider.svg" alt="" width="100%">

## Documentos: fuente y compilado

Cada compilado conserva el nombre base de su fuente.

| Fuente | Datos que usa | Compilados |
|:--|:--|:--|
| `01_informe_duckdb_geoparquet.qmd` | `resultados/*.csv`, `resultados/figuras/` | `.html`, `.pdf` |
| `01_taller_duckdb_geoparquet.qmd` (clase) | `resultados/figuras/`, `resultados/figuras_taller/` | `.html`, `.pdf` |
| `01_taller_duckdb_geoparquet.qmd` (estudiantes, sin respuestas orientadoras) | Los mismos | `01_taller_duckdb_geoparquet_estudiantes.html`, `.pdf` |
| `01_slides_duckdb_geoparquet.qmd` | `resultados/figuras/`, `resultados/figuras_taller/` | `.html` y `01_slides_duckdb_geoparquet_files/` |
| `presentacion/index.html` (escrita a mano, no sale de un `.qmd`) | Figuras incrustadas | `presentacion/presentacion.pdf` |
| `taller_final_simplificado/practica_duckdb_campus_unal.qmd` | `taller_final_simplificado/datos/` | `.html` |

`references.bib` y `apa.csl` dan las citas; `filtro_quarto.lua` toma las etiquetas de los bloques `bash` y `sql` y ajusta el título de la versión para estudiantes.

### Compilar los documentos

Se ejecutan en el equipo anfitrión, en esta carpeta, con [Quarto](https://quarto.org/docs/get-started/) (probado con 1.11.9). El informe lee los CSV con Python y necesita, además:

```bash
python -m pip install jupyter pandas tabulate
```

Informe:

```bash
quarto render 01_informe_duckdb_geoparquet.qmd --to html
quarto render 01_informe_duckdb_geoparquet.qmd --to typst
```

Taller. La versión para estudiantes se compila **primero**: Quarto usa `01_taller_duckdb_geoparquet.pdf` como archivo intermedio y lo borra al terminar.

```bash
quarto render 01_taller_duckdb_geoparquet.qmd --to html -M estudiantes:true -o 01_taller_duckdb_geoparquet_estudiantes.html
quarto render 01_taller_duckdb_geoparquet.qmd --to typst -M estudiantes:true -o 01_taller_duckdb_geoparquet_estudiantes.pdf
```

Después, la versión de clase (con respuestas orientadoras):

```bash
quarto render 01_taller_duckdb_geoparquet.qmd --to html
quarto render 01_taller_duckdb_geoparquet.qmd --to typst
```

Diapositivas:

```bash
quarto render 01_slides_duckdb_geoparquet.qmd
```

El formato `typst` produce el PDF sin necesidad de LaTeX. El taller no ejecuta sus celdas al compilar (`eval: false`): las salidas que muestra son las medidas por el equipo.
