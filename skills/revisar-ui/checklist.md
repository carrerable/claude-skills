# Checklist de revisar-ui

Las reglas de una landing de negocio local (G01-G14 y su revisión visual) viven en `perfil-landing.md` y solo se miden con `--perfil landing`.
Solidez: **O** oficial (fallo) · **C** convención (advertencia) · **H** heurística (advertencia). `[auto]` lo mide
`capturar.mjs`; `[visual]` se revisa mirando las capturas. Viewports: 390x844 y 1440x900.

## Medido por el script (confirmar en la captura)

- A01-A03 contraste 4.5:1 texto, 3:1 texto grande, iconos y bordes (O) [auto axe]
- A04 texto sobre glass/blur/canvas ≥ 4.5:1 en el peor punto, o panel casi opaco (O/H) [visual]
- A06 sin scroll horizontal a 320 px (O) [auto] · A07 zoom no bloqueado (O) [auto axe]
- A10 cuerpo ≥ 16 px en móvil (C) · A11 ningún texto < 12 px (C) · A12 inputs ≥ 16 px (C) · A13 interlineado ≥ 1.4 (H) · A14 H1 móvil 28-34 px (H) [auto]
- A18 `alt` en imágenes (O) [auto axe] · A20 teléfono/WhatsApp con enlace (C) [auto]
- B01 objetivo ≥ 24x24 o círculo libre (O) · B02 ≥ 44x44 recomendado (C) · B03 CTA ≥ 48 px alto (C) [auto]
- B05 un solo patrón de CTA fijo (H) · B08 header fijo ≤ 64 px (C) · B09 fijos ≤ 25 % del viewport (H) · B10 fijos sin solaparse (H) [auto]
- B11 contenido tapado por fijos (H; fallo solo si el fijo tapa texto, encabezado o CTA (>30 % de su área) en la primera pantalla (scrollY=0; solo si tapa el h1 o un enlace o botón del hero fuera de tablas y listas de datos), al final de la página (scroll máximo), si los fijos de ancho completo (≥ 90 % del ancho) suman >25 % del alto del viewport (una columna sticky lateral no cuenta), o si tapa el elemento con foco; a media página un fijo de borde (≤25 %) que pasa sobre contenido no se reporta; solapes parciales = advertencia) [auto]
- C01 LCP ≤ 2.5 s (4 s fallo) · C02 CLS ≤ 0.1 (0.25 fallo) · C03 sin long tasks > 50 ms (laboratorio, orientativo) [auto]
- C04 imagen LCP sin lazy y con `fetchpriority=high` (O) · C05 hero en el HTML (O) · C06 `width/height` en img/video (O) · C07 sin lazy sobre el pliegue (O) · C08 imagen ≤ 2.4x lo mostrado (H) · C09 AVIF/WebP (O) · C10 `font-display` ≠ auto/block (O) · C13 nada queda en `opacity:0` (H) [auto]
- D01 sin overflow horizontal del documento (O) · D02 nada fuera del viewport (C) · D03 texto truncado en títulos, precios y CTA (H; fallo si el texto cortado es visible, no `.sr` ni oculto) [auto]
- D04 espacio vacío en secciones y tarjetas: contenido/contenedor ≥ 0.5, huecos ≤ 160 px (H) · E04 tarjeta vacía (C) [auto]
- D09 titular ≤ 10 palabras y ≤ 3 líneas (H) [auto]
- D11 primera pantalla (scrollY = 0) con el h1 en el viewport y con opacidad efectiva > 0.5, tanto al cargar como al volver arriba tras recorrer la página (2026-11-30; el scroll de la captura es instantáneo y espera a que se estabilice, por el `scroll-behavior:smooth` de las maquetas) (O) [auto]
- F01 solo `transform`/`opacity` (O) · F04 `will-change` ≤ 5 (H) · F05 con reduced-motion nada infinito y todo visible (C) [auto]
- F12 canvas 3D después del LCP y con póster (C) · F13 pausa fuera de pantalla (C, best effort) · F14 DPR ≤ 2 (H) · F17 canvas sin estorbar (H) · F18 3D estático con reduced-motion (C) [auto]
- F10 p95 del intervalo entre cuadros ≤ 50 ms al recorrer la página a 1440 px (H, solo alarma en headless) [auto]
- Axe `AXE:<regla>`: serious/critical = fallo.

## Revisión visual (lo que no se mide)

- D05/D06 espaciado coherente (escala 4/8 px, mismo padding entre secciones hermanas), fondo sin repetirse.
- D08 el hero deja asomar la siguiente sección. D10 sin bloques de texto > 5 líneas fuera de FAQ y reseñas.
- Jerarquía: un solo CTA primario, título > subtítulo > cuerpo claramente distintos; alineación de bordes entre bloques.
- Tarjetas: del mismo alto por fila, sin tarjetas sueltas ni huecos grandes; contenido centrado o alineado con criterio.
- Barras fijas: ninguna tapa el hero, títulos, texto ni CTAs; al final de la página el último contenido y el footer se alcanzan.
- A05 estado no solo por color · A08 zoom 200 % sin recortes · A09 espaciado de texto tolerado · A16 foco visible al tabular · A17 foco no tapado por fijos · A19 carrusel con botones además del swipe.
- F02/F03 duraciones (micro 100-200 ms, grandes 300-400 ms) y easing (ease-out en entradas, sin `linear`).
- F06 movimiento > 5 s con pausa · F07 ≤ 3 destellos/s · F08 sin scroll-jacking ni carrusel que rota solo · F09 `animation-timeline` con `@supports` y contenido visible sin soporte.
- F15 3D: < 100 draw calls, texturas ≤ 1024 px, modelo ≤ ~2 MB (heurística) · F16 sin tareas largas al iniciar el 3D.
- F19 glass con respaldo (`@supports`, `-webkit-backdrop-filter`) · F20 ≤ 3 capas de blur y ninguna grande sobre el canvas.
- Calidad del 3D/animación: se ve fluido, no tapa contenido, no parpadea, se entiende sin él (póster) y con reduced-motion.

## Regla de oro

Nunca se corrige quitando el 3D o la animación: se arreglan.
