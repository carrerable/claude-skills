# Prueba de disparo: segunda-opinion

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 6/7 (86%) · Fallos: 1 · Falsos positivos: 0/6 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: segunda-opinion, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | Quiero una segunda opinión sobre este plan antes de ejecutarlo |
| ACIERTO | 1/1 | Revisa esto con otros ojos, siento que se me escapa algo |
| ACIERTO | 1/1 | ¿Este plan tiene fallos? Léelo como si no supieras nada de mí |
| ACIERTO | 1/1 | Necesito una revisión independiente de mi diff antes del commit |
| ACIERTO | 1/1 | Can you give me a second opinion on this migration plan? |
| ACIERTO | 1/1 | Review my diff with fresh eyes, I might have missed a bug |
| FALLO | 0/1 | Pídele a otro agente que critique este documento y dime qué opina |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | Revisa el diseño de esta página en celular y escritorio, ¿se ve bien? |
| CORRECTO | 0/1 | Pule este prompt, tiene faltas de ortografía y le falta detalle |
| CORRECTO | 0/1 | Arregla el bug donde el botón de guardar no hace nada |
| CORRECTO | 0/1 | Explícame qué hace la función calcular_total |
| CORRECTO | 0/1 | Escribe un plan de trabajo con opciones para migrar la base de datos |
| CORRECTO | 0/1 | Revisa la seguridad de este zip que me mandó un cliente antes de abrirlo |
