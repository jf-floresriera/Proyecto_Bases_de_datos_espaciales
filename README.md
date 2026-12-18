<div align="center">

<img src="assets/readme/banner.svg" alt="Tema 01 · DuckDB espacial y GeoParquet frente a PostgreSQL/PostGIS" width="100%">

<p>
  <img src="https://img.shields.io/badge/DuckDB-2.0.1-FFD43B?style=for-the-badge&labelColor=0b1220" alt="DuckDB 2.0.1">
  <img src="https://img.shields.io/badge/PostGIS-17--3.5-336791?style=for-the-badge&labelColor=0b1220" alt="PostGIS 17-3.5">
  <img src="https://img.shields.io/badge/GeoParquet-1.1-FFD43B?style=for-the-badge&labelColor=0b1220" alt="GeoParquet 1.1">
  <img src="https://img.shields.io/badge/Docker-Compose-336791?style=for-the-badge&labelColor=0b1220" alt="Docker Compose">
  <img src="https://img.shields.io/badge/Quarto-RevealJS-FFD43B?style=for-the-badge&labelColor=0b1220" alt="Quarto RevealJS">
</p>
<p>
  <img src="https://img.shields.io/badge/Linux-soportado-334155?style=flat-square&logo=linux&logoColor=white" alt="Linux">
  <img src="https://img.shields.io/badge/macOS-soportado-334155?style=flat-square&logo=apple&logoColor=white" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-soportado-334155?style=flat-square&logo=windows&logoColor=white" alt="Windows">
</p>

**Proyecto final · Bases de datos espaciales · Universidad Nacional de Colombia · 2026-2**<br>
Profesor: Alexys Rodríguez Avellaneda · Seminario de la semana 13 · Equipo 01

[Objetivo](#objetivo) ·
[Sesión](#la-sesión-de-105-minutos) ·
[Entregables](#entregables) ·
[Instalación](#instalación-en-linux-macos-y-windows) ·
[Ejecución](#ejecución-del-experimento) ·
[Rúbrica](#cumplimiento-de-la-guía-y-la-rúbrica) ·
[Antecedentes](#antecedentes)

</div>

<img src="assets/readme/divider.svg" alt="" width="100%">

## Equipo

| Integrante | Programa | Rol en la sesión |
| :-- | :-- | :-- |
| Jesús Enrique Flores Riera | Maestría en Geomática, UNAL | Director de sesión |
| Raúl Andrés Posada Maldonado | Bases de datos espaciales, UNAL | Banco de pruebas, mediciones y resultados |

## Objetivo

Evaluar experimentalmente cuándo un motor analítico columnar embebido (**DuckDB** con su extensión `spatial`) que consulta archivos **GeoParquet** supera a un sistema gestor relacional orientado a filas (**PostgreSQL/PostGIS** con índices **GiST**) en consultas analíticas vectoriales, midiendo latencia, CPU, memoria RAM, E/S de disco y planes de ejecución.

<div align="center">
<img src="assets/readme/arquitectura.svg" alt="Cliente-servidor frente a in-process" width="100%">
</div>

### Preguntas orientadoras

1. ¿En qué magnitud reducen el formato columnar y el empuje de predicados (*predicate pushdown*) los tiempos de filtrado espacial frente a un escaneo indexado en PostGIS?
2. ¿Cuál es el límite de volumen de geometrías complejas que DuckDB procesa en memoria antes de degradarse por paginación en disco?

### Hipótesis

| | Hipótesis | Experimento |
| :-- | :-- | :-- |
| **H1** | En ventanas espaciales pequeñas, PostGIS con índice GiST compite o gana; en ventanas grandes y en agregaciones, gana DuckDB. | E1, E2, E3 |
| **H2** | El filtro sobre `bbox` solo reduce la lectura si el GeoParquet está ordenado espacialmente (curva de Hilbert). | E1 |
| **H3** | Por debajo de la memoria que necesita una operación, DuckDB desborda a disco y su latencia crece hasta fallar. | E3, E4 |

### Resultados principales

<div align="center">
<img src="assets/readme/resultados.svg" alt="Barras animadas: latencia y espacio de DuckDB frente a PostGIS" width="100%">
</div>

Medidos sobre **2 279 533 edificios de Overture Maps en Bogotá** (versión `2026-11-18.0`), con ambos motores en el mismo contenedor (4 CPU, 6 GB). Todas las consultas comparadas devolvieron la misma huella de resultado. Los valores salen de [`resultados/resumen.csv`](proyectos/tema_01_duckdb_geoparquet/resultados/resumen.csv).

| Experimento | Opción más rápida | Comparada con | Relación |
| :-- | :-- | :-- | --: |
| E1 · ventana del 1 % | DuckDB, GeoParquet ordenado + `bbox`: 24 ms | PostGIS con GiST: 37 ms | 1,6 × |
| E1 · ventana del 50 % | DuckDB, GeoParquet ordenado + `bbox`: 298 ms | PostGIS con GiST: 478 ms | 1,6 × |
| E1 · efecto del orden (ventana del 1 %) | GeoParquet ordenado: 24 ms, 6 de 45 grupos leídos | GeoParquet desordenado: 172 ms, 45 de 45 grupos | 7,3 × |
| E2 · agregación por clase | DuckDB sobre GeoParquet: 16 ms | PostGIS: 125 ms | 7,8 × |
| E3 · cruce edificios × grilla de 500 m | DuckDB (2 GB): 1,0 s | PostGIS con GiST: 6,9 s | 6,9 × |
| Almacenamiento de los mismos datos | GeoParquet ordenado: 189 MB | PostGIS, tabla + índices: 806 MB | 4,3 × |
| E4 · ordenar y escribir en DuckDB | `memory_limit` 2 GB: 0,83 s | `memory_limit` 256 MB: 3,59 s | 4,3 × (con 128 MB falla) |

<div align="center">
<img src="assets/readme/pushdown.svg" alt="Animación de grupos de filas leídos con el archivo ordenado y desordenado" width="100%">
</div>

#### Cómo fluye el experimento

```mermaid
flowchart LR
  A["Overture Maps<br/>2,28 M de edificios"] --> B["GeoParquet<br/>ordenado (Hilbert)"]
  A --> C["GeoParquet<br/>desordenado"]
  A --> D["PostGIS<br/>tabla + GiST"]
  B --> E{{"E0 a E4<br/>5 repeticiones"}}
  C --> E
  D --> E
  E --> F["Latencia · CPU · RAM · E/S<br/>EXPLAIN ANALYZE"]
  F --> G["Mismo resultado en todos<br/>(huella MD5)"]
```

#### Galería de figuras del estudio

| Almacenamiento | E1 · ventanas |
| :-: | :-: |
| <img src="proyectos/tema_01_duckdb_geoparquet/resultados/figuras/almacenamiento.png" width="100%"> | <img src="proyectos/tema_01_duckdb_geoparquet/resultados/figuras/e1_ventanas.png" width="100%"> |
| **E1 · poda de grupos** | **E2 · agregación** |
| <img src="proyectos/tema_01_duckdb_geoparquet/resultados/figuras/e1_pushdown.png" width="100%"> | <img src="proyectos/tema_01_duckdb_geoparquet/resultados/figuras/e2_agregacion.png" width="100%"> |
| **E3 · cruce espacial** | **E4 · límite de memoria** |
| <img src="proyectos/tema_01_duckdb_geoparquet/resultados/figuras/e3_cruce.png" width="100%"> | <img src="proyectos/tema_01_duckdb_geoparquet/resultados/figuras/e4_memoria.png" width="100%"> |

En las figuras, azul es DuckDB y naranja es PostGIS.

Interpretación completa en el [informe](proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.qmd).

<img src="assets/readme/divider.svg" alt="" width="100%">

## La sesión de 105 minutos

| Bloque | Duración | Contenido | Material |
| :-- | :-: | :-- | :-- |
| 1 · Presentación | 30 min | Historia, importancia, características, aplicaciones, cuándo usarlo, limitaciones y diseño experimental | [`01_slides_duckdb_geoparquet.qmd`](proyectos/tema_01_duckdb_geoparquet/01_slides_duckdb_geoparquet.qmd) |
| 2 · Taller en vivo | 60 min | La cohorte ejecuta el mismo filtro y el mismo cruce espacial en PostGIS y en DuckDB, lee GeoParquet desde la nube y compara planes de ejecución | [`01_taller_duckdb_geoparquet.qmd`](proyectos/tema_01_duckdb_geoparquet/01_taller_duckdb_geoparquet.qmd) |
| 3 · Debate | 15 min | Métricas observadas: CPU, RAM, E/S y planes de ejecución | [`01_informe_duckdb_geoparquet.qmd`](proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.qmd) |

## Entregables

**Para reproducir el trabajo paso a paso, empiece por el [README del Tema 01](proyectos/tema_01_duckdb_geoparquet/README.md)**: explica qué contenedor ejecuta cada componente y los comandos en orden.

Estructura exigida por la guía del curso (`proyectos/tema_XX_[nombre_tema]/`):

| Artefacto | Descripción |
| :-- | :-- |
| [`01_informe_duckdb_geoparquet.qmd`](proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.qmd) | Reporte científico; se compila como capítulo del libro del curso |
| [`01_slides_duckdb_geoparquet.qmd`](proyectos/tema_01_duckdb_geoparquet/01_slides_duckdb_geoparquet.qmd) | Diapositivas Quarto RevealJS del bloque 1, con el formato de las presentaciones de la asignatura (tabla de contenidos, diagramas `dot`, notas del expositor, pizarra) |
| [`presentacion/index.html`](proyectos/tema_01_duckdb_geoparquet/presentacion/index.html) | Presentación interactiva HTML5 autocontenida (28 diapositivas animadas; flechas, rueda o botones; tecla N para notas del expositor) |
| [`01_taller_duckdb_geoparquet.qmd`](proyectos/tema_01_duckdb_geoparquet/01_taller_duckdb_geoparquet.qmd) | Guía ejecutable paso a paso del bloque 2 |
| [`references.bib`](proyectos/tema_01_duckdb_geoparquet/references.bib) | Literatura técnica y científica citada |
| [`01_taller_duckdb_geoparquet.html`](proyectos/tema_01_duckdb_geoparquet/01_taller_duckdb_geoparquet.html) | Taller autocontenido con resultados esperados, figuras y preguntas reflexivas, listo para usar en el aula |
| [`presentacion/presentacion.pdf`](proyectos/tema_01_duckdb_geoparquet/presentacion/presentacion.pdf) | Presentación en PDF, 38 diapositivas en su estado final (sin animación) para enviar o imprimir |
| [`01_informe_duckdb_geoparquet.pdf`](proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.pdf) · [`01_taller_duckdb_geoparquet.pdf`](proyectos/tema_01_duckdb_geoparquet/01_taller_duckdb_geoparquet.pdf) · [`01_taller_duckdb_geoparquet_estudiantes.pdf`](proyectos/tema_01_duckdb_geoparquet/01_taller_duckdb_geoparquet_estudiantes.pdf) | Versiones PDF del artículo y del taller (la de estudiantes sin respuestas orientadoras) |
| [`resultados/`](proyectos/tema_01_duckdb_geoparquet/resultados/) | Mediciones (`benchmark.csv`, `resumen.csv`), planes de ejecución, figuras del informe (`figuras/`) y del taller (`taller/`, `figuras_taller/`) |
| [`hoja_resultados.csv`](proyectos/tema_01_duckdb_geoparquet/hoja_resultados.csv) | Hoja del Momento E: tiempos de referencia del equipo y columna `propio` para cada participante |

### Banco de pruebas validado

Las mediciones del informe se produjeron con el banco de pruebas que vive junto a los documentos, en [`proyectos/tema_01_duckdb_geoparquet/`](proyectos/tema_01_duckdb_geoparquet/): un único contenedor con PostGIS y DuckDB, que ejecutan las consultas de forma secuencial con los mismos límites de CPU y memoria.

| Archivo | Qué hace |
| :-- | :-- |
| [`Dockerfile`](proyectos/tema_01_duckdb_geoparquet/Dockerfile) · [`docker-compose.yml`](proyectos/tema_01_duckdb_geoparquet/docker-compose.yml) | Contenedor `tema01_bench` (PostGIS 17-3.5, Python 3.12, DuckDB 2.0.1) con 4 CPU y 6 GB |
| [`scripts/00_descargar_overture.py`](proyectos/tema_01_duckdb_geoparquet/scripts/00_descargar_overture.py) | Fase 1: edificios de Overture Maps (S3) para el recuadro de Bogotá |
| [`scripts/01_preparar_datos.py`](proyectos/tema_01_duckdb_geoparquet/scripts/01_preparar_datos.py) | Fase 2: GeoParquet ordenado por Hilbert, desordenado, tabla DuckDB con R-tree y grilla de 500 m |
| [`scripts/02_cargar_postgis.py`](proyectos/tema_01_duckdb_geoparquet/scripts/02_cargar_postgis.py) | Fase 3: ingesta en PostGIS con `COPY` e índices GiST |
| [`scripts/03_benchmark.py`](proyectos/tema_01_duckdb_geoparquet/scripts/03_benchmark.py) | Fase 4: experimentos E0 a E4 |
| [`scripts/04_resumen_y_figuras.py`](proyectos/tema_01_duckdb_geoparquet/scripts/04_resumen_y_figuras.py) | Fase 5: resumen, verificación de equivalencia y figuras |
| [`scripts/05_figuras_taller.py`](proyectos/tema_01_duckdb_geoparquet/scripts/05_figuras_taller.py) | Figuras del taller (mapa de la zona, área por clase, grupos de filas, calidad de atributos, hoja de resultados) a partir del GeoParquet de la zona |
| [`scripts/06_figuras_presentacion.py`](proyectos/tema_01_duckdb_geoparquet/scripts/06_figuras_presentacion.py) | Figura conceptual de la curva de Hilbert para las diapositivas |
| [`scripts/reproducir_figuras.sh`](proyectos/tema_01_duckdb_geoparquet/scripts/reproducir_figuras.sh) | Reconstruye todas las figuras (04 → 05 → 06) y, si hay Quarto, las diapositivas y el taller |

Para reproducirlo, desde la carpeta del proyecto:

```bash
cd proyectos/tema_01_duckdb_geoparquet
docker compose up -d --build
docker exec tema01_bench python scripts/00_descargar_overture.py
docker exec tema01_bench python scripts/01_preparar_datos.py
docker exec tema01_bench python scripts/02_cargar_postgis.py
docker exec tema01_bench python scripts/03_benchmark.py --reps 5
docker exec tema01_bench python scripts/04_resumen_y_figuras.py
```

Los datos derivados (`datos/`, cerca de 2 GB) no se versionan: se regeneran con los dos primeros scripts.

Para reconstruir solo las figuras del informe, del taller y de las diapositivas, sin repetir el benchmark ni descargar datos (usa los CSV de `resultados/` y el GeoParquet del Plan B versionado):

```bash
docker exec tema01_bench bash scripts/reproducir_figuras.sh
quarto render 01_slides_duckdb_geoparquet.qmd   # desde el equipo anfitrión
```

### Diseño ampliado (en el nivel superior del repositorio)

El nivel superior contiene un diseño más amplio, previsto antes de medir: servicios separados `db-postgis` y `lab`, índice BRIN, el barrido sintético de 1, 5 y 10 millones de polígonos y el monitor de `docker stats`. Ese diseño no se ejecutó para el informe y queda como trabajo futuro; sus resultados no se reportan.

| Archivo | Qué hace |
| :-- | :-- |
| [`docker-compose.yml`](docker-compose.yml) | Servicios `db-postgis` (PostGIS 17-3.5) y `lab` (Python 3.12 + DuckDB 1.5.6) con el mismo presupuesto de CPU y RAM |
| [`docker/lab/Dockerfile`](docker/lab/Dockerfile) · [`requirements.txt`](docker/lab/requirements.txt) | Imagen del laboratorio con dependencias fijadas y extensiones de DuckDB preinstaladas |
| [`sql/00_init_postgis.sql`](sql/00_init_postgis.sql) | Inicialización del esquema `t01` |
| [`scripts/comun.py`](scripts/comun.py) | Rutas, área de estudio y conexiones compartidas |
| [`scripts/01_preparar_datos.py`](scripts/01_preparar_datos.py) | Overture Maps desde S3 o datos sintéticos → GeoParquet ordenado por Hilbert, sin ordenar y grilla |
| [`scripts/02_cargar_postgis.py`](scripts/02_cargar_postgis.py) | Carga los mismos registros en PostGIS, crea GiST y audita conteos |
| [`scripts/03_benchmark.py`](scripts/03_benchmark.py) | Experimentos E0-E3 con latencia, CPU, RSS y E/S |
| [`scripts/04_graficas.py`](scripts/04_graficas.py) | Resumen, figuras y verificación de que ambos motores responden lo mismo |
| [`scripts/monitor_docker.sh`](scripts/monitor_docker.sh) · [`monitor_docker.ps1`](scripts/monitor_docker.ps1) | Muestreo de `docker stats` (Linux/macOS · Windows) |
| `resultados/` | Se crea al ejecutar este diseño. Los resultados medidos del informe están en [`proyectos/tema_01_duckdb_geoparquet/resultados/`](proyectos/tema_01_duckdb_geoparquet/resultados/) |

<img src="assets/readme/divider.svg" alt="" width="100%">

## Instalación en Linux, macOS y Windows

> Los pasos de esta sección levantan el entorno del nivel superior del repositorio. Para reproducir las mediciones del informe, véase [Ejecución del experimento](#ejecución-del-experimento).

Todo el experimento corre dentro de contenedores, de modo que el sistema anfitrión solo necesita **Git**, **Docker** y, para compilar los documentos, **Quarto**. Los comandos se escriben en la terminal integrada de Visual Studio Code.

| Requisito | Linux | macOS | Windows |
| :-- | :-- | :-- | :-- |
| Git | Gestor de paquetes (`apt`, `dnf`) | `xcode-select --install` o Homebrew | [Git for Windows](https://git-scm.com/download/win) |
| Docker | Docker Engine + plugin Compose | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Docker Desktop con backend WSL 2 |
| Quarto ≥ 1.4 | [quarto.org](https://quarto.org/docs/get-started/) | [quarto.org](https://quarto.org/docs/get-started/) | [quarto.org](https://quarto.org/docs/get-started/) |
| Memoria asignada a Docker | Toda la del equipo | ≥ 8 GB en *Settings → Resources* | ≥ 8 GB en *Settings → Resources* (o `.wslconfig`) |

<details>
<summary><b>Linux</b></summary>

```bash
git clone https://github.com/jf-floresriera/Proyecto_Bases_de_datos_espaciales.git
cd Proyecto_Bases_de_datos_espaciales
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Si `docker` exige `sudo`, agregar el usuario al grupo `docker` (`sudo usermod -aG docker $USER`) y abrir una sesión nueva.

</details>

<details>
<summary><b>macOS (Intel y Apple Silicon)</b></summary>

```bash
git clone https://github.com/jf-floresriera/Proyecto_Bases_de_datos_espaciales.git
cd Proyecto_Bases_de_datos_espaciales
cp .env.example .env
docker compose up -d --build
docker compose ps
```

* La imagen oficial `postgis/postgis` solo existe para `amd64`. En equipos con chip M1-M4, `docker-compose.yml` declara `platform: linux/amd64` y Docker Desktop la ejecuta emulada; conviene activar *Settings → General → Use Rosetta for x86_64/amd64 emulation*.
* Por la emulación, los tiempos de PostGIS en Apple Silicon **no son comparables** con los del benchmark del informe. Sirven para seguir el taller, no para reportar cifras.

</details>

<details>
<summary><b>Windows 10/11</b></summary>

En PowerShell:

```powershell
git clone https://github.com/jf-floresriera/Proyecto_Bases_de_datos_espaciales.git
cd Proyecto_Bases_de_datos_espaciales
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
```

* Docker Desktop debe usar el backend WSL 2.
* El repositorio incluye [`.gitattributes`](.gitattributes) para que los scripts conserven finales de línea LF; si se clonó antes de que existiera, lo más seguro es volver a clonarlo.
* El monitor de recursos tiene versión PowerShell: `powershell -ExecutionPolicy Bypass -File scripts/monitor_docker.ps1 resultados/docker_stats.csv`.

</details>

Antes de levantar los contenedores, cambiar `PGPASSWORD` en `.env`. El puerto de PostGIS en el sistema anfitrión es `5433` (variable `PGPORT_HOST`) para no chocar con un PostgreSQL local:

```bash
psql -h localhost -p 5433 -U bde -d bde_t01
```

## Ejecución del experimento

Las mediciones del informe se reproducen con el [banco de pruebas validado](#banco-de-pruebas-validado), que se levanta desde la carpeta del proyecto. Los comandos son los mismos en Linux, macOS y Windows, porque se ejecutan dentro del contenedor:

```bash
cd proyectos/tema_01_duckdb_geoparquet
docker compose up -d --build
docker exec tema01_bench python scripts/00_descargar_overture.py   # Overture Maps (Bogotá)
docker exec tema01_bench python scripts/01_preparar_datos.py
docker exec tema01_bench python scripts/02_cargar_postgis.py
docker exec tema01_bench python scripts/03_benchmark.py --reps 5
docker exec tema01_bench python scripts/04_resumen_y_figuras.py
```

La imagen de PostGIS solo existe para `amd64`: en equipos con Apple Silicon corre emulada, para ambos motores por igual. Por eso los tiempos absolutos son mayores que en hardware nativo y la comparación válida es la relativa.

Compilación de los documentos Quarto:

```bash
quarto render proyectos/tema_01_duckdb_geoparquet/01_slides_duckdb_geoparquet.qmd
quarto render proyectos/tema_01_duckdb_geoparquet/01_taller_duckdb_geoparquet.qmd
quarto render proyectos/tema_01_duckdb_geoparquet/01_informe_duckdb_geoparquet.qmd
```

<img src="assets/readme/divider.svg" alt="" width="100%">

## Cumplimiento de la guía y la rúbrica

| Criterio (peso) | Cómo lo atiende el proyecto |
| :-- | :-- |
| Rigor teórico (20 %) | Marco teórico del informe: almacenamiento columnar, ejecución vectorizada, GeoParquet 1.1 y `bbox`, GiST/R-tree y fracción de grupos de filas podados, con citas en [`references.bib`](proyectos/tema_01_duckdb_geoparquet/references.bib) |
| Implementación y taller (25 %) | Scripts modulares, entorno Docker idéntico para la cohorte y guía del taller cronometrada a 60 minutos |
| Perfilamiento de rendimiento (25 %) | Latencia, CPU, RSS, lecturas de E/S, `EXPLAIN (ANALYZE, BUFFERS)` y `docker stats`; mediana e IQR de cinco repeticiones; auditoría de que ambos motores devuelven el mismo resultado |
| Reproducibilidad (15 %) | Historial de commits progresivo, dependencias fijadas, versión de Overture Maps fijada (`2026-11-18.0`) y contenedor con límites de recursos declarados |
| Estándares Quarto (15 %) | Opciones `#\|` y `--\|`, etiquetas `kebab-case` con prefijos `setup-`, `docker-`, `ddl-`, `dml-`, `query-`, `audit-`, `export-`; referencias `@tbl-`, `@fig-`, `@eq-` y citas BibTeX |

### Estado

- [x] Entorno Docker, scripts y documentos Quarto redactados
- [x] Compatibilidad documentada para Linux, macOS y Windows
- [x] Benchmark E0 a E4 ejecutado sobre 2 279 533 edificios de Bogotá, con verificación de equivalencia de resultados
- [x] Informe con revisión de literatura, resultados, discusión y conclusiones con los valores medidos
- [x] Presentación interactiva con resultados, discusión y relación con los contenidos del curso
- [x] Taller con resultados esperados y guía de estudio de la exposición
- [ ] Ensayo cronometrado del taller desde un clon limpio
- [ ] Trabajo futuro: BRIN, barrido de volumen sintético y medición en frío sobre hardware `amd64` nativo

## Datos abiertos

* [Overture Maps Foundation](https://docs.overturemaps.org/getting-data/duckdb), tema `buildings`, consultado directamente en `s3://overturemaps-us-west-2/`. La versión usada es `2026-11-18.0`.
* Plan B sin red para el taller: [`datos_taller/edificios_zona_plan_b.parquet`](proyectos/tema_01_duckdb_geoparquet/datos_taller/edificios_zona_plan_b.parquet) (117 895 edificios de Teusaquillo y Chapinero).

## Antecedentes

El patrón PostGIS (transaccional) + DuckDB (analítico) con exportación a GeoParquet se implementó primero en la tesis de maestría del autor, en los commits `c45ae22` y `a0dcd30` del **7 de octubre de 2026**. La copia de `analytics.py` es idéntica byte a byte al original (misma huella SHA-1). Detalle, enlaces y comandos de verificación en [`antecedentes/README.md`](antecedentes/README.md).

<div align="center">
<img src="assets/readme/divider.svg" alt="" width="100%">
<sub>Universidad Nacional de Colombia · Bases de datos espaciales · 2026-2</sub>
</div>
