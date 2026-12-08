# Perfil «landing de negocio local» (`--perfil landing`)

Se activa con `node capturar.mjs <pieza> --perfil landing`. Añade a las mediciones del núcleo las reglas G01-G14 y la revisión visual de abajo. Está pensado para la página de un negocio local (clínica, restaurante, tienda, salón…) con contacto por WhatsApp. Sin el flag, estas reglas no se miden.

Contrato: cada sección lleva `data-sec="hero|servicios|galeria|resenas|ubicacion|faq|cta|pie"`. Sin el atributo, `capturar.mjs` la busca por id, clase o encabezado y avisa con G12. Las tarjetas apiladas o con reveal cuentan aunque no estén a la vista.

- G01 hero con imagen, video, canvas 3D o fondo con imagen de ≥ 160x120 px (O)
- G02 servicios: ≥ 3 tarjetas con título, descripción de ≥ 20 caracteres y foto o ícono (O)
- G03 galería con ≥ 4 imágenes de ≥ 80x80 px (O)
- G04 reseñas de Google: nombra Google, trae la calificación y ≥ 1 cita o tarjeta de ≥ 20 caracteres (O)
- G05 ubicación: iframe de Google Maps ≥ 240x160 px con `loading="lazy"` y `title`, dirección en texto, enlace «Cómo llegar» a Google Maps y horario rotulado «de ejemplo» (O)
- G06 FAQ con ≥ 4 preguntas (`details` o `aria-expanded`) (O)
- G07 CTA final con encabezado y enlace de WhatsApp de ≥ 48 px de alto (O)
- G08 pie con ≥ 20 caracteres de texto y ≥ 1 enlace (O)
- G09 ≥ 6 imágenes visibles de ≥ 80x80 px en total (O)
- G10 Lenis no está activo en la vista táctil de 390 px (O)
- G11 scroll ligero: sin `background-attachment: fixed`, ≤ 3 elementos con `backdrop-filter` o `filter: blur`, Lenis con lerp ≥ 0.15 (O)
- G12 sección detectada por heurística, sin `data-sec` (C)
- G13 imagen deformada o mal recortada: cada `img` visible de ≥ 80 px de ancho no es una tira (alto/ancho > 2 o < 0.33) ni, con `object-fit: cover/fill`, se aleja > 2.5x de su proporción natural (O)
- G14 recorte fuerte: con `object-fit: cover/fill`, entre 1.8x y 2.5x de su proporción natural; mira la captura de la sección y confirma que el sujeto se ve (C)

## Revisión visual del perfil (lo que no se mide)

- D07 primer viewport de 390x844: nombre, giro y zona, calificación con reseñas y CTA de WhatsApp sin hacer scroll.
- E01-E03 calificación real con enlace a Google; reseñas con nombre y fecha (nunca inventadas); CTA de WhatsApp repetido (hero, tras servicios y cierre) con mensaje prellenado.
- E05 servicios en una columna a 390 px, 4-6 tarjetas. E06 ubicación: dirección copiable, «Cómo llegar» ≥ 48 px, horario por día, «abierto ahora» con respaldo sin JS. E07 mapa lazy. E08 FAQ 4-6 y pie completo. E09 encabezado con ≤ 5 elementos.
