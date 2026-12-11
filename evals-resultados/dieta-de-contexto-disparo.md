# Prueba de disparo: dieta-de-contexto

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 7/7 (100%) · Fallos: 0 · Falsos positivos: 0/6 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: dieta-de-contexto, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | Se me acaba el límite de Claude Code muy rápido, ¿qué está gastando tanto? |
| ACIERTO | 1/1 | Claude Code gasta muchos tokens apenas abro una sesión, ayúdame a ver por qué |
| ACIERTO | 1/1 | Siento que Claude Code va lento al arrancar, creo que carga demasiado contexto |
| ACIERTO | 1/1 | Quiero reducir el contexto que se carga al inicio en mis proyectos |
| ACIERTO | 1/1 | My context window fills up too fast, can you check my token usage at startup? |
| ACIERTO | 1/1 | Mi CLAUDE.md y mis skills deben estar pesando mucho, mídelos y dime qué recortar |
| ACIERTO | 1/1 | ¿Cuántos tokens consumen mis servidores MCP y mis skills antes de escribir nada? |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | Pule este prompt que escribí con faltas: «aserme un login pa mi app» |
| CORRECTO | 0/1 | Quita el tono de IA de este texto en español para que suene natural |
| CORRECTO | 0/1 | Arregla el bug donde el botón de guardar no hace nada |
| CORRECTO | 0/1 | ¿Cuánto cuesta usar la API de Claude por millón de tokens? |
| CORRECTO | 0/1 | Resume este artículo en tres líneas |
| CORRECTO | 0/1 | Escribe un CLAUDE.md nuevo para mi proyecto de tienda en línea |
