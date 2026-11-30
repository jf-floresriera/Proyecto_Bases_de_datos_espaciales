-- Registro idempotente de MAGNA-SIRGAS / Origen Nacional (EPSG:9377) en el
-- catálogo spatial_ref_sys, como en la remediación administrativa de la semana 3.
-- Si la versión de PostGIS ya lo incluye, ON CONFLICT evita el error.
INSERT INTO spatial_ref_sys (srid, auth_name, auth_srid, proj4text)
VALUES (
    9377, 'EPSG', 9377,
    '+proj=tmerc +lat_0=4 +lon_0=-73 +k=0.9992 +x_0=5000000 +y_0=2000000 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs'
)
ON CONFLICT (srid) DO NOTHING;

SELECT srid, auth_name, auth_srid FROM spatial_ref_sys WHERE srid = 9377;
