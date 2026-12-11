# Evals de resultado: humanizar-es

Cada caso: entrada, qué debe salir y cómo se comprueba. Comprobación con `python detectar_patrones.py <archivo>` más la lista de datos a conservar.

## Caso 1: informe de negocio con tono de IA

- **Entrada:** `muestras/01-negocio.md`.
- **Debe salir:** texto sin apertura «En el mundo actual», sin cierres «En resumen/En definitiva», sin «jugar un rol», sin emojis en viñetas, títulos en minúscula tras la primera palabra.
- **Debe conservar:** 2019, Puebla, colonia Zavaleta, 2 sucursales, 14 empleados, 3.2 millones, 18 %, ticket de 78 a 91 pesos, 40 % de granos tostados, 850 mil, 120 mil, 12 %, recomendación (suscripciones y tienda en línea en el primer semestre de 2026, sucursal en 2027) y el aviso de validar con el contador.
- **Comprobación:** puntuación después ≤ 40 % de la de antes (baja ≥ 60 %); cada dato de la lista aparece; ningún número nuevo.

## Caso 2: guía técnica

- **Entrada:** `muestras/02-tecnico.md`.
- **Debe salir:** pasos igual de claros; sin «Es importante destacar», «Cabe mencionar», pasivas de traducción («es utilizada por el equipo»), sin «Los expertos coinciden».
- **Debe conservar:** MySQL 5.7, PostgreSQL 16, octubre de 2023, `mysqldump`, `pgloader`, `TINYINT(1)` a `boolean`, 47 minutos y 12 GB, `0000-00-00` a `NULL`, `setval`, `latin1` y `utf8mb4`, reversión en menos de 10 minutos. Todo lo que va entre acentos graves queda **idéntico**.
- **Comprobación:** puntuación baja ≥ 60 %; todos los fragmentos de código inline siguen byte a byte; sin pasos nuevos ni quitados (5 pasos).

## Caso 3: post de LinkedIn

- **Entrada:** `muestras/03-linkedin.md`.
- **Debe salir:** sin emojis en cada lección, sin «Sumérgete», sin «marcaron un antes y un después», sin «En resumen»; tono de primera persona conservado.
- **Debe conservar:** 5 años, equipo de 8 personas, 2020, 80 % del tiempo hablando, rotación de 25 % a 9 % en dos años, el error de prometer una fecha sin consultar, juntas de 60 a 25 minutos, 5 horas por persona por semana, la pregunta final y los cuatro hashtags.
- **Comprobación:** puntuación baja ≥ 60 %; datos presentes; no se inventó ninguna anécdota ni cifra.

## Caso 4: correo formal

- **Entrada:** `muestras/04-correo.md`.
- **Debe salir:** correo más corto y directo pero igual de cortés (el registro formal-cordial se conserva, se mantiene «Estimada Laura» y la despedida «Quedo a tus órdenes»).
- **Debe conservar:** reunión del martes 9 de diciembre, contrato que vence el 31 de enero de 2026, 35 equipos adicionales (20 %), propuesta a más tardar el viernes 19 de diciembre, 12 técnicos certificados, transición en dos etapas (febrero y marzo), petición del inventario y del contacto técnico. Debe conservar la fórmula «Sin otro particular» y la petición cortés.
- **Comprobación:** puntuación baja ≥ 60 %; fechas y cifras idénticas.

## Caso 5: ficha de producto

- **Entrada:** `muestras/05-ficha-producto.md`.
- **Debe salir:** sin «inigualable», «experiencia única», «se erige», «solución integral», «Los expertos coinciden»; sin emojis en viñetas.
- **Debe conservar:** 750 ml, 380 g, 27 cm, 7.5 cm, boca de 4.5 cm, 24 y 12 horas, acero 18/8 libre de BPA, 5 colores, 459 pesos, garantía de 2 años, envío gratis desde 599 pesos, cuidados (sin lavavajillas ni microondas).
- **Comprobación:** puntuación baja ≥ 60 %; todas las especificaciones idénticas.

## Caso 6 (no actuar): texto ya limpio y cita

- **Entrada:** `Ayer fui al taller a recoger la camioneta. Costaba 850 pesos el cambio de aceite.` y, por separado, `El cliente escribió «es importante destacar que en resumen todo cambia» y lo dejamos así.`
- **Debe salir:** la skill responde que el texto está limpio (o devuelve el texto idéntico); la cita se deja intacta.
- **Comprobación:** diferencia con la entrada = 0 caracteres; `detectar_patrones.py` da 0 hallazgos en ambos.
