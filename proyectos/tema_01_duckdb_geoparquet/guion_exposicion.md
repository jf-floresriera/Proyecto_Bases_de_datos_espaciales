# Guion de la exposición · Tema 01: DuckDB espacial y GeoParquet

**Equipo 01:** Jesús Enrique Flores Riera (J) y Raúl Andrés Posada Maldonado (R)
**Curso:** Bases de datos espaciales · Universidad Nacional de Colombia · 2026-2 · Prof. Alexys Rodríguez Avellaneda
**Material:** `presentacion/index.html` (38 diapositivas), `taller_en_clase.html`, `guia_estudio_exposicion.html` y `resultados/`

Este guion dice **quién habla, cuánto tiempo, qué decir y qué hacer en pantalla** durante los 105 minutos. Las cifras son las medidas en `resultados/resumen.csv`. El reparto de diapositivas entre J y R es una propuesta: se puede intercambiar, pero cada uno debe poder explicar todas.

> **Convenciones.** 🎤 quién habla · ⏱ tiempo · 🖱 acción en pantalla · ➡ frase de transición. Lo que va entre comillas es una sugerencia de redacción: no hay que memorizarla, sino entender la idea.

---

## 0. Antes de empezar (la víspera y 15 minutos antes)

| Cuándo | Qué | Responsable |
|:--|:--|:-:|
| Víspera | Abrir `presentacion/index.html` en el computador del aula o en el propio, probar flechas, tecla **N** (notas) y **F** (pantalla completa) | J |
| Víspera | Levantar el contenedor del taller y correr los momentos 0 y A completos una vez; anotar el tiempo de descarga de Overture | R |
| Víspera | Copiar `datos_taller/edificios_zona_plan_b.parquet` a una USB y a Drive (plan B sin red) | R |
| Víspera | Imprimir o tener a mano la *hoja de resultados* del taller y las cifras de referencia (sección 3) | J |
| 15 min antes | `docker compose ps`: contenedores en `running`; DuckDB y PostGIS responden | R |
| 15 min antes | Presentación abierta en la diapositiva 1, en pantalla completa; segunda pestaña con `taller_en_clase.html` | J |
| 15 min antes | Cronómetro visible para el compañero que no habla: avisa a los 10, 20 y 28 minutos | ambos |

**Regla de tiempo:** quien no está hablando lleva el reloj y hace una seña discreta si el bloque se pasa más de un minuto.

---

## 1. Bloque 1 · Presentación (minutos 0 a 30)

Ritmo: 38 diapositivas en 30 minutos. Las de historia y transición se dicen en 20 segundos; los minutos se reservan para el problema, el empuje de predicados y los resultados.

### Apertura · diapositivas 1 y 2 · ⏱ 0:00–1:30 · 🎤 J

**D1 · Portada.** 🖱 Esperar a que termine la animación.
"Buenos días. Somos Jesús Flores y Raúl Posada, del equipo 01. Hoy vamos a responder una pregunta práctica: cuando tengo millones de geometrías y quiero analizarlas, ¿me conviene seguir con PostGIS o pasar a DuckDB sobre archivos GeoParquet? Y, sobre todo, ¿en qué casos no conviene?"

**D2 · Hoja de ruta.** 🖱 Señalar el camino con el cursor de izquierda a derecha.
"Tenemos ocho paradas: el problema, de dónde salió la solución, cómo funciona por dentro, quién la usa, mi caso de tesis, cuándo usar cada motor, nuestro experimento con 2,28 millones de edificios de Bogotá y, al final, el taller y el debate."
➡ "Empecemos por el problema."

### El problema · diapositivas 3 a 5 · ⏱ 1:30–4:30 · 🎤 J

**D3 · Filas frente a columnas.** 🖱 Dejar que se llenen las dos cuadrículas.
"PostGIS guarda por filas: cada página tiene tuplas completas. Si yo solo quiero sumar dos columnas, igual tengo que leer las seis. Un almacén columnar guarda cada columna junta y comprimida, así que lee solo lo que la consulta usa. Esa idea viene de C-Store, de 2005."

**D4 · Tres costos.**
"En una consulta analítica PostGIS paga tres costos que no aportan nada: lee filas completas, procesa tupla por tupla —el modelo iterador que vimos al leer planes— y todo resultado se serializa y cruza un socket TCP. Raasveldt y Mühleisen midieron en 2017 que ese protocolo puede dominar el tiempo de un análisis."

**D5 · Arquitecturas.** 🖱 Señalar los puntos que viajan por el socket y luego la flecha directa.
"Arriba, la arquitectura cliente-servidor que vimos en la semana 3. Abajo, DuckDB: no hay servidor. Es una biblioteca que vive dentro del mismo proceso de Python y lee los archivos directamente, en disco o en S3."
➡ "Esta idea no salió de la nada. Raúl les cuenta la historia."

### Historia y adopción · diapositivas 6 a 8 · ⏱ 4:30–6:30 · 🎤 R

**D6 · Raíces.** "Dos décadas de investigación: almacenamiento columnar en 2005 con C-Store, ejecución vectorizada en MonetDB/X100 del CWI de Ámsterdam, Dremel de Google en 2010 y Apache Parquet en 2013."

**D7 · Línea de tiempo.** "En 2018, en ese mismo grupo del CWI, Raasveldt y Mühleisen inician DuckDB; se presenta en SIGMOD en 2019. En 2023 llegan la extensión espacial y GeoParquet 1.0; en 2024, DuckDB 1.0 y GeoParquet 1.1 con la columna `bbox`; y en octubre de 2026, DuckDB 2.0. Nosotros usamos la 2.0.1, la que el propio equipo recomienda para producción."

**D8 · Adopción.** 🖱 Esperar los contadores.
"No es un experimento de laboratorio: los paquetes de Python superan 625 millones de descargas, unos 40 millones al mes."
➡ "¿Y qué tiene por dentro para ser tan rápido?"

### Cómo funciona · diapositivas 9 a 16 · ⏱ 6:30–13:00

**D9 · DuckDB en tarjetas** · 🎤 R · ⏱ 40 s
"Seis características: vive en el proceso, es columnar, vectorizado, paralelo, cumple ACID y se extiende con `spatial`, `httpfs` para leer de S3 y `postgres` para leer bases PostgreSQL."

**D10 · Ejecución vectorizada** · 🎤 R · ⏱ 40 s · 🖱 Señalar los bloques que pasan uno a uno frente al lote.
"Arriba, una llamada por registro. Abajo, una llamada por lote de 2048 valores: menos llamadas y datos que caben en la caché del procesador."

**D11 · Anatomía de Parquet** · 🎤 R · ⏱ 50 s
"Un archivo Parquet se parte en grupos de filas. Dentro de cada grupo, cada columna va comprimida. Y en el pie hay algo clave: el mínimo y el máximo de cada columna en cada grupo. En nuestro estudio, 2 279 533 edificios quedaron en 45 grupos de 50 000 filas."

**D12 · GeoParquet 1.0 → 1.1 → 2.0** · 🎤 R · ⏱ 40 s
"GeoParquet guarda la geometría en WKB, el mismo formato binario de Simple Features que vimos en la semana 3. La versión 1.1 agrega la columna `bbox`: la caja envolvente de cada geometría como cuatro números."
➡ "Y con esas cajas pasa algo interesante. Jesús."

**D13 · Empuje de predicados** · 🎤 J · ⏱ 1:00 · 🖱 Esperar a que se marquen los grupos descartados.
"Si el mínimo y el máximo de la caja de un grupo no tocan mi ventana, ese grupo no se lee: ni se descomprime ni se descarga. Pero atención a la derecha: si el archivo está desordenado, cada grupo cubre toda la ciudad y no se puede descartar nada. Esto es una ilustración; en un momento les muestro la medición real."

**D14 · Curva de Hilbert** · 🎤 J · ⏱ 50 s · 🖱 Dejar que la curva se dibuje.
"La solución es ordenar el archivo con una curva de Hilbert, que pasa por cada celda una sola vez y mantiene juntos a los vecinos. Es una línea de SQL: `ORDER BY ST_Hilbert` antes de escribir."

**D15 · Cruces espaciales (Citi Bike)** · 🎤 J · ⏱ 40 s
"Un ejemplo publicado por el equipo de DuckDB, no nuestro: 58 millones de viajes contra 310 barrios de Nueva York pasaron de unos 30 minutos a unos 30 segundos con el operador `SPATIAL_JOIN`, que arma un árbol R temporal en memoria."

**D16 · PostGIS frente a DuckDB** · 🎤 J · ⏱ 40 s
"Ojo: esta comparación es de arquitectura, no de velocidad. PostGIS es transaccional, multiusuario y lleva más de 20 años con topología y ráster. DuckDB es analítico, embebido y lee directo de la nube, pero solo admite un proceso escritor."
➡ "¿Quién usa esto en la vida real? Raúl."

### Industria, caso propio y decisión · diapositivas 17 a 20 · ⏱ 13:00–16:30

**D17 · Industria** · 🎤 R · ⏱ 50 s
"Overture Maps —Amazon, Meta, Microsoft y TomTom— publica el mapa abierto del planeta en GeoParquet sobre S3, y su documentación oficial usa DuckDB para bajar solo lo necesario. De ahí salen nuestros edificios de Bogotá. GDAL, GeoPandas, QGIS, Sedona y CARTO ya leen el formato."

**D18 · Caso de tesis** · 🎤 J · ⏱ 1:00
"Yo llegué a este tema por mi tesis de maestría: una plataforma de monitoreo de enfermedades del maíz. La app de campo escribe en PostGIS, y el 7 de octubre agregué DuckDB para hacer los cruces analíticos y exportar GeoParquet sin cargar la base transaccional. Dejé dos errores que aquí corregimos: armaba el SQL con *f-strings*, con riesgo de inyección, y no verificaba que el archivo tuviera los metadatos `geo`."

**D19 · Cuándo sí y cuándo no** · 🎤 R · ⏱ 50 s
"No es un reemplazo, son complementarios. DuckDB y GeoParquet para millones de registros, pocas columnas, datos de solo lectura o ya en la nube. PostGIS para muchos escritores, integridad, permisos, topología, pgRouting y clientes SIG conectados en vivo."

**D20 · Limitaciones** · 🎤 R · ⏱ 50 s
"Seis límites: un solo escritor, un árbol R que solo acelera filtros con argumento constante, GeoParquet sin índice interno, memoria que se agota con geometrías complejas, un ecosistema en transición hacia tipos nativos y menos funciones que PostGIS."
➡ "Todo esto lo pusimos a prueba."

### Diseño experimental · diapositivas 21 a 23 · ⏱ 16:30–19:00 · 🎤 R

**D21 · Preguntas e hipótesis.**
"El catálogo de temas del curso nos plantea dos preguntas: cuánto acelera el empuje de predicados frente a GiST, y cuánto volumen cabe en memoria antes de degradarse. De ahí salen tres hipótesis: H1, GiST compite en ventanas pequeñas y DuckDB gana en las grandes y en agregaciones; H2, el `bbox` solo sirve con archivo ordenado; H3, con poca memoria DuckDB desborda a disco y al final falla."

**D22 · Datos y entorno.** 🖱 Esperar los contadores.
"2 279 533 edificios de Overture, versión 2026-11-18.0, una grilla de 4320 celdas de 500 metros construida en MAGNA-SIRGAS Origen Nacional, EPSG:9377, y los dos motores en el mismo contenedor, con 4 CPU y 6 GB, corriendo uno después del otro."

**D23 · Matriz experimental.**
"Cinco experimentos: E0 mide el costo del viaje cliente-servidor; E1, filtros por ventana del 1, 10 y 50 %; E2, una agregación; E3, el cruce edificios por grilla con distintos límites de memoria; y E4, ordenar y escribir con poca memoria. Calentamiento descartado, cinco repeticiones, mediana y rango intercuartílico. Y algo importante: a cada resultado le calculamos una huella MD5; solo comparamos tiempos si todas las variantes dan exactamente la misma respuesta. Todas coincidieron."
➡ "Veamos qué encontramos. Jesús."

### Resultados · diapositivas 24 a 29 · ⏱ 19:00–25:00

**D24 · Almacenamiento** · 🎤 J · ⏱ 1:00 · 🖱 Esperar las barras.
"Primer resultado, antes de consultar nada: el mismo dato ocupa la cuarta parte del disco. 189 MB en GeoParquet ordenado frente a 806 MB en PostGIS con tabla, GiST, clave primaria y B-tree: 4,3 veces menos. Además, ordenar por Hilbert bajó el archivo de 293 a 189 MB, porque geometrías parecidas comprimen mejor. Y para usar PostGIS hubo que cargar: 11,8 segundos de COPY y 2,7 de GiST; DuckDB lee el archivo tal cual."

**D25 · E1, filtro por ventana** · 🎤 J · ⏱ 1:10
"Con la ventana del 1 %, todos compiten: 24 ms DuckDB sobre el GeoParquet ordenado, 37 ms PostGIS con GiST y 11 ms una tabla DuckDB con árbol R. Al crecer la ventana, DuckDB se separa: en el 50 %, 298 ms frente a 478 ms, 1,6 veces más rápido. La razón: GiST devuelve cada vez más candidatos que hay que traer fila por fila del heap, mientras DuckDB recorre columnas comprimidas con varios hilos."

**D26 · E1, evidencia del plan** · 🎤 J · ⏱ 1:10
"Esta es la versión medida de la ilustración de hace un rato. Con el archivo ordenado, el plan de DuckDB dice *Row Groups Scanned: 6 / 45*: leyó 20 MB. Con el archivo desordenado leyó los 45 grupos, 304 MB, y fue 7,3 veces más lento. Sin el filtro `bbox`, 10,7 veces más lento. El orden espacial no es un detalle: es parte del diseño."
➡ "Raúl les muestra qué pasa cuando no hay filtro espacial."

**D27 · E2, agregación** · 🎤 R · ⏱ 50 s
"Contar y promediar la altura por clase sobre los 2,28 millones de edificios: 16 ms en DuckDB frente a 125 ms en PostGIS, 7,8 veces. DuckDB leyó 0,6 MB, solo las dos columnas que necesitaba. PostGIS recorrió 533 MB de páginas, geometrías incluidas, aunque la consulta no las usa. Es la ventaja columnar en estado puro."

**D28 · E3, cruce espacial** · 🎤 R · ⏱ 50 s
"Contar edificios por cada una de las 4320 celdas: alrededor de 1 segundo en DuckDB frente a 6,9 segundos en PostGIS con GiST y cuatro trabajadores, que además gastó 26,8 segundos de CPU frente a 3,7. Y fíjense: DuckDB tarda lo mismo con 256 MB que con 2 GB, porque el árbol R que arma es de las celdas, el lado pequeño, y cabe de sobra."

**D29 · E4, límite de memoria** · 🎤 R · ⏱ 1:00
"Para encontrar el límite medimos algo que sí necesita mucha memoria: ordenar por Hilbert y escribir las 2,28 millones de geometrías. Con 2 GB, 0,83 segundos sin tocar el disco. Con 256 MB, 3,6 segundos y 1,2 GB escritos a disco: 4,3 veces más lento, pero termina. Con 128 MB, falla con *OutOfMemoryException*. La degradación es gradual, no un precipicio. Esa es la respuesta a la segunda pregunta."
➡ "¿Qué significa todo esto? Jesús."

### Discusión · diapositivas 30 a 32 · ⏱ 25:00–27:30 · 🎤 J

**D30 · Contraste de hipótesis.**
"H1 se confirma solo en parte: esperábamos que GiST pudiera ganar en la ventana pequeña y no ganó; compitió, pero 37 ms frente a 24. H2 se confirma con el plan: 6 de 45 grupos frente a 45 de 45. H3 se confirma para operaciones que materializan todo, como E4, pero no en el cruce de E3."

**D31 · ¿Formato o arquitectura?**
"El viaje por el socket costó menos de un milisegundo: 0,36 frente a 0,17 ms. Así que en nuestras consultas, que devuelven agregados pequeños, la ganancia no viene del socket sino de qué se lee, cuánto se lee y cómo se procesa. Y aun cuando los dos usan índice —árbol R en DuckDB, GiST en PostGIS— DuckDB mantiene la ventaja."

**D32 · Validez y límites.**
"Seamos honestos con lo que no demostramos: PostGIS solo existe para amd64 y corrió emulado en un equipo ARM, aunque eso afecta por igual a los dos; medimos con caché caliente; y usamos un solo conjunto de polígonos sencillos. Tampoco medimos escritura concurrente, integridad ni permisos, que es justamente donde PostGIS es fuerte."
➡ "Para cerrar el marco, conectemos con lo que vimos en clase. Raúl."

### Relación con el curso · diapositivas 33 y 34 · ⏱ 27:30–29:00 · 🎤 R

**D33.** "Docker de las semanas 1 y 2: los dos motores en el mismo contenedor. Semana 3: cliente-servidor, ACID y WKB, que es como viaja la geometría de un motor al otro. Semana 6: COPY frente a INSERT, que es por qué la carga de 2,28 millones tomó 11,8 segundos."

**D34.** "Semana 7: `ST_Intersects` es un predicado de la matriz DE-9IM, y lo usamos con la geometría exacta en los dos motores; el `bbox` solo prefiltra. GiST y los planes con `EXPLAIN (ANALYZE, BUFFERS)`: 4,7 MB de páginas en PostGIS frente a 6 de 45 grupos en DuckDB. Y EPSG:9377 para construir celdas de 500 metros de verdad, porque en grados no son uniformes."

### Transición al taller · diapositiva 35 · ⏱ 29:00–30:00 · 🎤 J

"Ahora les toca a ustedes. Sesenta minutos con las manos en el teclado: vamos a trabajar con los 117 895 edificios de Teusaquillo y Chapinero. Abran la guía del taller y levanten la mano si su contenedor no está en marcha."
🖱 Cambiar a la pestaña de `taller_en_clase.html`.

---

## 2. Bloque 2 · Taller en vivo (minutos 30 a 90)

**Roles:** J proyecta y escribe el código en vivo, despacio y explicando cada línea. R recorre el aula, resuelve bloqueos y avisa si más de tres personas van atrasadas. Cada 15 minutos se intercambian si conviene.

**Regla de oro:** si en el minuto 5 de la descarga la red no responde, se pasa de inmediato al plan B (`datos_taller/edificios_zona_plan_b.parquet`, los mismos 117 895 edificios ya filtrados y ordenados). No se intenta arreglar la red frente a la cohorte.

| Min | Momento | Qué decir | Qué comprobar en pantalla |
|:-:|:--|:--|:--|
| 0–5 | **0 · Entorno** | "Verifiquemos que todos tienen el mismo punto de partida." | `docker compose ps`, versión de DuckDB, extensiones `spatial` y `httpfs` cargadas |
| 5–20 | **A · GeoParquet en la nube** | "Vamos a leer Overture directamente desde S3 sin descargar el mundo: solo los grupos cuyo `bbox` toca nuestra zona." Luego: "Calculemos el área construida en metros reales con EPSG:9377." Luego: "Escribamos nuestro propio GeoParquet ordenado por Hilbert y miremos su pie." | **117 895 edificios**; unas **1331 ha**; archivo de unos **12 MB**; clave `geo` presente; número de grupos |
| 20–32 | **B · Ingesta en PostGIS** | "Ahora el camino clásico de la semana 6: COPY y después el índice GiST. Tomen el tiempo." | Conteo **117 895** en PostGIS; tamaño de tabla e índice frente al GeoParquet |
| 32–47 | **C · Mismo SQL, dos motores** | "La misma ventana y la misma agregación en los dos motores. No nos importa solo quién gana, sino por qué: leamos los dos planes." | Ventana con **7033 edificios** en ambos; en PostGIS `Bitmap Index Scan` y `shared hit/read`; en DuckDB `Row Groups Scanned` |
| 47–55 | **D · PostGIS registra, DuckDB analiza** | "Así se ve la arquitectura que proponemos: DuckDB adjunta PostGIS en solo lectura, cruza y exporta GeoParquet." | Cruce con la división político-administrativa: **1 municipio**; archivo exportado |
| 55–60 | **E · Hoja de resultados** | "Llenen su hoja y compárenla con la referencia del equipo. Si su número no coincide, ese es un buen tema para el debate." | Hoja completa; comparación con la referencia |

**Preguntas para lanzar mientras corre el código** (una por momento, sin esperar respuesta larga):

* Momento A: "¿Por qué la descarga no tarda lo que pesaría el planeta entero?" → empuje de predicados sobre `bbox`.
* Momento B: "¿Qué pasaría con este tiempo si usáramos INSERT fila por fila?" → COPY es la carga masiva.
* Momento C: "¿Por qué PostGIS visita páginas con geometría si la agregación no la usa?" → almacenamiento por filas.
* Momento D: "¿Quién escribe y quién lee en esta arquitectura?" → PostGIS escribe, DuckDB solo lee.

**Si algo falla:**

| Problema | Respuesta inmediata |
|:--|:--|
| Sin red o S3 lento | Plan B con el archivo local; continuar desde la escritura ordenada |
| Un participante sin contenedor | Que siga en pareja con un compañero; R lo ayuda en el receso |
| PostGIS no levanta | Mostrar los planes guardados en `resultados/planes/` y seguir con DuckDB |
| Se acaba el tiempo | Saltar el momento D y mostrar su resultado esperado en la guía |

---

## 3. Bloque 3 · Debate (minutos 90 a 105) · 🎤 J modera, R responde con cifras

🖱 Volver a la presentación, diapositiva 36. Abrir las tarjetas **una por una** después de escuchar a la cohorte, no antes.

| Pregunta | Lanzarla así | Respuesta orientadora |
|:--|:--|:--|
| 1. ¿Formato o socket? | "¿De dónde viene la ganancia?" | De lo que se lee y cómo se procesa. E0: el socket cuesta menos de 1 ms. Se separa comparando el tiempo de servidor de `EXPLAIN ANALYZE` con la latencia en el cliente. |
| 2. ¿Caché caliente? | "¿Es justo medir con caché caliente?" | Solo si se declara. Medimos en caliente; falta el arranque en frío. `shared hit` frente a `read` muestra el estado. |
| 3. ¿Edición diaria? | "¿Y si los datos cambian todos los días?" | Parquet es inmutable: se reescribe. Se edita en PostGIS y se exportan instantáneas por lotes, particionadas por fecha o zona. |
| 4. ¿Geodatabase corporativa? | "¿Cómo lo meterían en una entidad pública?" | Como capa analítica y de datos abiertos; dominios, reglas, topología y versionamiento siguen en la geodatabase. |
| 5. ¿Geometrías complejas? | "¿Valdría lo mismo con límites o hidrografía?" | Cambiaría el balance entre E/S y CPU: más vértices, más WKB que decodificar y más memoria al materializar. Es trabajo futuro. |
| 6. ¿Misma respuesta? | "¿Cómo sabemos que los dos motores responden lo mismo?" | Huella MD5 del resultado: solo se comparan tiempos con huellas idénticas, y todas coincidieron. |

**Cierre · diapositiva 37 · ⏱ 103:00–105:00 · 🎤 J y R (una frase cada uno)**

J: "PostGIS registra, DuckDB analiza y GeoParquet distribuye. Lo medido respalda las dos últimas: entre 1,6 y 7,8 veces más rápido, sin ingesta y con la cuarta parte del disco."
R: "Y dos lecciones de diseño: el orden espacial decide cuánto se lee, y la memoria se dimensiona, porque con 128 MB la operación falla. Lo que no medimos, la escritura concurrente, sigue siendo terreno de PostGIS. Gracias."
🖱 Dejar en pantalla la diapositiva 38 (referencias) mientras se responden preguntas.

---

## 4. Cifras que ambos deben saber de memoria

| Concepto | Cifra |
|:--|:--|
| Datos | 2 279 533 edificios · Overture 2026-11-18.0 · 45 grupos de 50 000 filas · 4320 celdas de 500 m (EPSG:9377) |
| Entorno | Un contenedor, 4 CPU, 6 GB · PostGIS 17-3.5 · DuckDB 2.0.1 · emulado en ARM para ambos |
| Almacenamiento | 189 MB GeoParquet ordenado · 293 MB desordenado · 806 MB PostGIS · 4,3 veces |
| Ingesta PostGIS | COPY 11,8 s · GiST 2,7 s |
| E0 | 0,17 ms DuckDB · 0,36 ms PostGIS |
| E1 1 % | 24 ms GeoParquet ordenado · 37 ms GiST · 11 ms R-tree |
| E1 50 % | 298 ms frente a 478 ms · 1,6 veces |
| E1 plan | 6 / 45 grupos (20 MB) · desordenado 45 / 45 (304 MB, 7,3 veces) · sin `bbox` 10,7 veces |
| E2 | 16 ms frente a 125 ms · 7,8 veces · 0,6 MB frente a 533 MB |
| E3 | ≈1,0 s frente a 6,9 s · CPU 3,7 s frente a 26,8 s · igual con 256 MB que con 2 GB |
| E4 | 2 GB 0,83 s · 256 MB 3,59 s y 1,2 GB a disco (4,3 veces) · 128 MB falla |
| Taller | 117 895 edificios · ~1331 ha · ~12 MB · ventana 7033 · 1 municipio |

## 5. Preguntas difíciles que puede hacer el profesor

* **"¿Por qué no usaron PostGIS con CLUSTER?"** Porque CLUSTER ordena físicamente la tabla por el índice y sería la comparación más justa frente al archivo ordenado por Hilbert; quedó como trabajo futuro y lo decimos en la diapositiva 32.
* **"Si el socket cuesta menos de 1 ms, ¿no se cae el argumento de la arquitectura?"** No se cae: se acota. Nuestras consultas devuelven agregados de pocas filas; el costo del socket crece cuando el resultado es grande (Raasveldt y Mühleisen, 2017). En este estudio la ganancia viene del formato y del motor.
* **"¿La emulación no invalida los tiempos?"** Invalida los tiempos absolutos, no la comparación relativa: los dos motores corrieron en el mismo contenedor emulado, uno tras otro, con los mismos recursos.
* **"¿Por qué H1 se confirma solo en parte?"** Porque esperábamos que GiST pudiera ganar en la ventana pequeña y no ocurrió: compitió (37 ms) pero el GeoParquet ordenado tardó 24 ms y el árbol R 11 ms.
* **"¿Qué es exactamente la huella MD5?"** Un resumen del resultado normalizado de cada consulta; si dos escenarios no tienen la misma huella, sus tiempos no se comparan porque no respondieron lo mismo.
* **"¿Dónde está DE-9IM en todo esto?"** En `ST_Intersects`, que se evalúa con la geometría exacta en los dos motores; la caja (`&&` o `bbox`) solo prefiltra.

## 6. Errores que hay que evitar

* Decir que DuckDB "reemplaza" a PostGIS: son complementarios.
* Presentar las cifras de Citi Bike (diapositiva 15) como propias.
* Afirmar que se midió la escritura concurrente o la integridad: no se midieron.
* Leer las diapositivas: cada una tiene una idea; la explicación está en la voz y en las notas (tecla **N**).
* Quedarse sin tiempo en el bloque 1: si a los 20 minutos no se ha llegado a la diapositiva 24, acortar la historia y las limitaciones.
