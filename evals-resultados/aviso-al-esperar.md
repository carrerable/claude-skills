# Prueba de disparo: aviso-al-esperar

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 7/7 (100%) · Fallos: 0 · Falsos positivos: 0/5 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: aviso-al-esperar, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | Avísame cuando termine Claude Code, me voy a hacer otra cosa mientras trabaja |
| ACIERTO | 1/1 | Quiero un sonido cuando Claude espera que le apruebe un permiso |
| ACIERTO | 1/1 | Me quedo esperando sin saber si Claude ya terminó, ¿puedes ponerme una notificación? |
| ACIERTO | 1/1 | Configura una notificación de escritorio cada vez que Claude Code se detenga |
| ACIERTO | 1/1 | I want to be notified when Claude Code is done or waiting for me |
| ACIERTO | 1/1 | Ponme un hook que suene cuando Claude me pida una respuesta |
| ACIERTO | 1/1 | Notify when done: play a sound when the task finishes |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | Verifica que lo que hiciste de verdad quedó terminado, corre las pruebas antes de decir que listo |
| CORRECTO | 0/1 | Ponme una alarma a las 7 am para mi junta |
| CORRECTO | 0/1 | Arregla el bug donde el botón de guardar no hace nada |
| CORRECTO | 0/1 | Se me acaba el límite de Claude Code muy rápido, ¿qué gasta tantos tokens? |
| CORRECTO | 0/1 | Quita el tono de IA de este texto en español para que suene natural |
