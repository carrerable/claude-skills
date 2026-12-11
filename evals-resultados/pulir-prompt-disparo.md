# Prueba de disparo: pulir-prompt

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 6/7 (86%) · Fallos: 1 · Falsos positivos: 0/4 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: pulir-prompt, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | arregla esto |
| ACIERTO | 1/1 | el login truena, aroa lo revisas |
| ACIERTO | 1/1 | haz que la pagina se vea mejor y q cargue rapido |
| ACIERTO | 1/1 | ayudame con lo del carrito, no funsiona bien |
| FALLO | 0/1 | /pulir-prompt agrega un boton de exportar |
| ACIERTO | 1/1 | mejora el codigo ese de pagos |
| ACIERTO | 1/1 | fix the thing with the form, it breaks sometimes |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | sí, adelante |
| CORRECTO | 0/1 | Hazme un plan de trabajo para rehacer el módulo de pagos; compara opciones con pros y contras |
| CORRECTO | 0/1 | ¿Qué hace la función calcular_total en utils.py? |
| CORRECTO | 0/1 | Cambia el color del botón de la línea 12 de style.css de azul a verde |
