# Guía de migración de la base de datos a PostgreSQL 16

Esta guía explica cómo migrar de MySQL 5.7 a PostgreSQL 16 y qué conviene revisar en cada paso.

## Por qué migrar

MySQL 5.7 llegó al fin de su soporte en octubre de 2023 y además maneja con limitaciones los tipos JSON. PostgreSQL incluye funciones como índices parciales y consultas recursivas, que mejoran el rendimiento de las aplicaciones modernas.

## Pasos de la migración

1. **Respaldo completo.** Antes de cualquier cambio, haz un respaldo con `mysqldump` y guárdalo en un disco distinto al del servidor.
2. **Conversión del esquema.** El equipo usa `pgloader` para convertir las tablas; traduce tipos como `TINYINT(1)` a `boolean`.
3. **Carga de datos.** `pgloader` también carga los datos. En nuestras pruebas tardó 47 minutos para 12 GB.
4. **Validación.** Compara los conteos por tabla y verifica las llaves foráneas.
5. **Cambio de conexión.** Actualiza la cadena de conexión de la aplicación y vigila el registro de errores durante 24 horas.

## Problemas frecuentes

Las fechas con valor `0000-00-00` no son válidas en PostgreSQL, así que conviértelas a `NULL` antes de la carga. Las columnas con `AUTO_INCREMENT` pasan a ser secuencias y hay que ajustar su valor inicial con `setval`. Si el esquema usa `ENUM`, crea los tipos equivalentes.

Conviene ensayar la migración en un entorno de pruebas. En nuestro caso, el primer ensayo falló por una codificación incorrecta (`latin1` en lugar de `utf8mb4`) y hubo que repetir la carga completa.

## Plan de reversión

Hasta que la migración esté validada, el servidor MySQL debe seguir encendido y sin cambios. Si algo falla, se vuelve a apuntar la aplicación al servidor anterior; la reversión toma menos de 10 minutos.

Migrar a PostgreSQL 16 es manejable si se planifica con cuidado y cada paso se verifica antes de continuar.
