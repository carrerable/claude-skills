# Resultado real: segunda-opinion sobre el diff sembrado

- Fecha: 2026-12-11
- Revisor: subagente `general-purpose`, contexto limpio (el tipo que existe en cualquier instalación de Claude Code). Su prompt llevó solo el diff, los criterios («correcto, completo, seguro y sin ambigüedad; código Python correcto, seguro y que haga lo que dicen sus docstrings») y el formato de respuesta de la skill. No vio `diff-sembrado-respuestas.md`.

## Errores sembrados vs. hallados

| # | Error sembrado | Hallado | Cómo lo reportó |
|---|---|---|---|
| 1 | Inyección SQL en `pedidos_de_cliente` | Sí | [bloqueante], con ejemplo `x' OR '1'='1` y arreglo con parámetros `?` |
| 2 | Off-by-one en `ultimos_n` | Sí | [importante], devuelve n+1 elementos; con n=0 devuelve 1 |
| 3 | Excepción tragada en `cargar_config` | Sí | [bloqueante], `pass` deja `lineas` sin definir (`UnboundLocalError`); además marcó el `except Exception` como [importante] |

**Resultado: 3 de 3 (meta: >= 2).** Veredicto del revisor: CORREGIR (correcto).

## Hallazgos extra (verificados a mano)

Tres hallazgos [menor] no sembrados: `total_con_descuento` sin validar el rango de `descuento` ni docstring; `resumen` muestra el total de floats sin redondear; el diff no trae pruebas. Son riesgos de robustez razonables, no errores del diseño de la prueba. Ningún falso positivo bloqueante. El revisor no marcó como error el `is None` ni el manejo de lista vacía (los aciertos intencionales).
