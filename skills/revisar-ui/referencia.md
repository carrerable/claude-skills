# Revisar UI — referencia (criterios visuales y formato del veredicto)

Se carga desde `SKILL.md` en los pasos 3 y 4. Las reglas obligatorias (D03/B11 fallo automático, 390/1440, bucle
máx. 5) viven en `SKILL.md`.

## Criterios visuales (paso 3)

Abre con Read las PNG de `movil-390` y `escritorio-1440` (primero `pagina-completa`, luego las secciones y `scroll-*`) y
revisa lo que no se mide, contra `checklist.md` (bloque «Revisión visual»): jerarquía, ritmo de espaciado, tarjetas
vacías o desiguales, alineación, tarjetas sueltas, barra fija que tapa el hero, nombre cortado, coherencia, y la calidad
del 3D y la animación. Compara también `reducido-*` (todo debe verse, nada en blanco).

Detalle de D03 y B11 (ambos fallo automático):

- **D03**: texto visible cortado.
- **B11**: fijo que tapa texto, encabezado o CTA en la primera pantalla (solo si tapa el h1 o un enlace o botón del
  hero), al final de la página, con fijos de ancho completo >25 % del alto o sobre el elemento con foco; a media página
  un fijo de borde no cuenta.

**Una advertencia confirmada a ojo cuenta como fallo** (p. ej. nombre truncado, tarjeta vacía, barra que tapa el CTA).

## Formato del veredicto (paso 4)

- **APROBADA**: 0 fallos tras la revisión visual; las advertencias restantes quedan listadas con motivo.
- **CORREGIR**: 1 o más fallos. Escribe la corrección exacta (CSS/HTML), no un consejo.

```text
Veredicto: APROBADA | CORREGIR
Pieza: <proyecto · ruta · fecha>
Salida: <ruta de la carpeta de capturas>
Resumen: <N fallos · M advertencias> (automáticos) + <K visuales confirmados>
Hallazgos:
| Falla (id) | Viewport | Captura | Corrección concreta |
|---|---|---|---|
| D03 nombre truncado «Clínica Ejemplo 24 h…» | movil-390 | movil-390/seccion-01.png | `.marca{white-space:normal;overflow:visible}` y `.pill{flex-wrap:wrap}` |
Advertencias aceptadas: <id · motivo>
3D/animación: <estado: póster, DPR, pausa, reduced-motion> o «no hay»
Riesgos abiertos: <o «ninguno»>
```
