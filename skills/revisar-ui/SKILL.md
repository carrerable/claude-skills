---
name: revisar-ui
description: Revisa el UI/UX de una interfaz (página, maqueta, componente, plantilla) en celular 390 px y escritorio 1440 px con capturas y mediciones automáticas (desbordes, texto cortado, elementos fijos que tapan contenido, objetivos táctiles, tipografía, espacio vacío, axe, CLS y LCP, animación y 3D) y da un veredicto APROBADA o CORREGIR en bucle. Úsala siempre que se cree o cambie una interfaz, antes de entregarla, y cuando el usuario escriba /revisar-ui.
---

# Revisar UI (páginas, maquetas y componentes)

**Regla:** ninguna interfaz se entrega sin el veredicto **APROBADA** de esta skill. Si sale CORREGIR, se corrige y se vuelve a pasar, en bucle, hasta APROBADA.

Si el proyecto tiene su propia guía de diseño (por ejemplo, definida por un diseñador), esa guía manda sobre el checklist: anótalo en el veredicto.

**El 3D y las animaciones se conservan.** La corrección nunca es quitarlos: se arreglan (póster, carga después del LCP, pausa fuera de pantalla, solo `transform` y `opacity`, `prefers-reduced-motion`).

## 0. Comprobar la instalación

En la carpeta de esta skill (por defecto `~/.claude/skills/revisar-ui/`; en Windows, `%USERPROFILE%\.claude\skills\revisar-ui\`):

1. `node --version` debe mostrar 22.12 o superior.
2. Debe existir la carpeta `node_modules`. Si no: `npm install`.
3. Si Playwright dice que falta el navegador: `npx playwright install chromium`.

## 1. Correr el script

```bash
node <carpeta de esta skill>/capturar.mjs <carpeta | index.html | URL> [--salida <dir>] [--perfil landing]
```

- Carpeta o archivo local: lo sirve por HTTP (no `file://`, para que carguen los módulos JS).
- Sin `--salida`: `<carpeta temporal>/revisar-ui/<nombre>-<fecha>`. Imprime la ruta al final.
- Genera, por viewport (`movil-390`, `escritorio-1440`): `pagina-completa.png`, `seccion-NN.png`, `scroll-arriba|medio|abajo.png`; la pasada con `prefers-reduced-motion` en `reducido-*/pagina-completa.png`; y `mediciones.json`.
- `--perfil landing` añade las reglas de una landing de negocio local (G01-G14, ver `perfil-landing.md`). Úsalo solo si la pieza es la página de un negocio local. Sin el flag, esas reglas no se miden.

## 2. Leer `mediciones.json`

`resumen` (fallos y advertencias), `hallazgos[]` con `{id, severidad, viewport, selector, detalle, captura}` y `datos` (CLS, LCP, canvas, DPR). El `id` es el de `checklist.md` (A01-F20; G01-G14 con el perfil landing). Severidad: **fallo** = norma oficial (WCAG, Core Web Vitals…); **advertencia** = convención o heurística. Un `AXE:<regla>` es una violación de axe (serious o critical = fallo).

Los hallazgos automáticos son candidatos: abre la captura citada y confirma. Un falso positivo se descarta con su motivo escrito (por ejemplo, truncado intencional o `pointer-events: none`).

## 3. Mirar las capturas (obligatorio)

Abre con Read las PNG de `movil-390` y `escritorio-1440` (obligatorio revisar **ambos viewports**) y revisa lo que no se mide contra `checklist.md`. **Criterios visuales y formato del veredicto: ver `referencia.md` (léelo ahora).**

**D03 (texto visible cortado) y B11 (elemento fijo que tapa texto, encabezado o CTA) son fallo automático.** **Una advertencia confirmada a ojo cuenta como fallo.** (Detalle de B11 en `referencia.md`.)

## 4. Veredicto

- **APROBADA**: 0 fallos tras la revisión visual; las advertencias restantes quedan listadas con su motivo.
- **CORREGIR**: 1 o más fallos. Escribe la corrección exacta (CSS o HTML), no un consejo.

Formato de la respuesta (tabla de hallazgos, resumen, 3D, riesgos): ver `referencia.md`.

## 5. Bucle

1. Aplica las correcciones (o pídelas a quien hizo la pieza), sin quitar 3D ni animaciones.
2. Vuelve al paso 1 con la pieza corregida; revisión completa, no solo lo corregido.
3. Repite hasta APROBADA. Máximo 5 vueltas por pieza; si no converge, detente y avisa al usuario con la tabla.

## 6. Después

- Una falla nueva que el script no detectó: añádela a `capturar.mjs` y a `checklist.md` con fecha.
- Los umbrales de espacio vacío y los de 3D son heurísticos: calibra contra piezas aprobadas, no los subas a fallo.
- Dependencias: Node.js 22.12 o superior, Playwright (Apache-2.0) y axe-core (MPL-2.0), que se instalan con `npm install`.
