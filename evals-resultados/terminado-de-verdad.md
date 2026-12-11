# Prueba de disparo: terminado-de-verdad

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 7/7 (100%) · Fallos: 0 · Falsos positivos: 0/6 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: terminado-de-verdad, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | Claude me dice que terminó pero nunca probó nada, ¿cómo hago que verifique antes de decir listo? |
| ACIERTO | 1/1 | Quiero definir el comando de verificación de mi proyecto para que Claude lo corra siempre |
| ACIERTO | 1/1 | Ayúdame a poner una línea verify en mi CLAUDE.md con el comando que prueba mi proyecto |
| ACIERTO | 1/1 | Quiero que Claude corra los tests antes de terminar cada tarea, sin que yo se lo pida |
| ACIERTO | 1/1 | Instala un hook Stop que impida que Claude dé algo por terminado sin verificar |
| ACIERTO | 1/1 | How do I set up a definition of done so Claude runs my checks before saying it's finished? |
| ACIERTO | 1/1 | Claude siempre dice «listo, ya quedó» y luego el código no funciona, quiero que pruebe antes de cerrar |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | Escribe los tests unitarios para mi función de cálculo de impuestos |
| CORRECTO | 0/1 | Se me acaba el límite de Claude Code muy rápido, ¿qué está gastando tanto? |
| CORRECTO | 0/1 | Reproduce un sonido cuando Claude termine de responder |
| CORRECTO | 0/1 | Arregla el test que falla en test_pedidos.py, da un KeyError |
| CORRECTO | 0/1 | Pule este prompt que escribí con faltas: «aserme un login pa mi app» |
| CORRECTO | 0/1 | Explícame qué es una definición de hecho en Scrum para mi equipo de marketing |
