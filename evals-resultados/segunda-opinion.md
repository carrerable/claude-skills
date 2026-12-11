# Resultado real: segunda-opinion sobre el diff sembrado

- Fecha: 2026-12-11
- Revisor: subagente `arquitecto` (Sonnet), contexto limpio. Su prompt llevó solo el diff, los criterios («código Python correcto, seguro y que haga lo que dicen sus docstrings») y el formato de respuesta. No vio `diff-sembrado-respuestas.md`.
- Nota de proceso: el router de modelos rechazó la primera llamada porque el paso 11 del plan solo nombra `implementador`; se relanzó citando el paso 12 (revisión independiente, `arquitecto` · Sonnet).

## Errores sembrados vs. hallados

| # | Error sembrado | Hallado | Cómo lo reportó |
|---|---|---|---|
| 1 | Inyección SQL en `pedidos_de_cliente` | Sí | [bloqueante], con ejemplo `' OR '1'='1` y arreglo con parámetros `?` |
| 2 | Off-by-one en `ultimos_n` | Sí | [importante], devuelve n+1 elementos; con n=0 devuelve 1 |
| 3 | Excepción tragada en `cargar_config` | Sí | [bloqueante], `pass` deja `lineas` sin definir (`UnboundLocalError`) |

**Resultado: 3 de 3 (meta: >= 2).** Veredicto del revisor: CORREGIR (correcto).

## Hallazgos extra (verificados a mano)

Tres hallazgos [menor] no sembrados (sin validar el rango de `descuento`; `total` NULL en `resumen`; `conectar` sin política de cierre). Son riesgos de robustez razonables, no errores del diseño de la prueba; el revisor mismo los marcó como «no fallos seguros». Ningún falso positivo bloqueante. El revisor no marcó como error el `is None` ni el manejo de lista vacía (los aciertos intencionales).
