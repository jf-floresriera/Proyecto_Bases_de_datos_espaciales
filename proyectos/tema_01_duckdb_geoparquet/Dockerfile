# Banco de pruebas del Tema 01: PostgreSQL/PostGIS y DuckDB en el mismo contenedor.
# Los dos motores comparten límites de CPU y memoria, la misma arquitectura y el mismo disco,
# y se ejecutan uno después del otro, nunca a la vez.
FROM python:3.12-slim-bullseye AS py

FROM postgis/postgis:17-3.5

# Python 3.12 desde la imagen oficial (misma base Debian bullseye que PostGIS)
COPY --from=py /usr/local /usr/local

# El repositorio pgdg de bullseye fue archivado: se retira para que apt funcione
RUN rm -f /etc/apt/sources.list.d/pgdg.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends libexpat1 \
 && rm -rf /var/lib/apt/lists/*

RUN /usr/local/bin/python3.12 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir \
      duckdb==2.0.1 psycopg2-binary==2.9.10 psutil==7.1.3 pandas==2.3.3 matplotlib==3.10.7 \
      shapely==2.2.0 pyproj==3.8.0

# Extensiones de DuckDB preinstaladas: el experimento no depende de la red
RUN /opt/venv/bin/python -c "import duckdb; c=duckdb.connect(); [c.sql(f'INSTALL {e}') for e in ('spatial','httpfs','postgres')]"

ENV PATH="/opt/venv/bin:${PATH}"
