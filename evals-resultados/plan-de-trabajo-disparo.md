# Prueba de disparo: plan-de-trabajo

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 6/7 (86%) · Fallos: 1 · Falsos positivos: 0/5 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: plan-de-trabajo, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | Tengo un bug raro en el login, ¿cómo lo arreglamos? Quiero ver opciones antes de tocar nada |
| ACIERTO | 1/1 | ¿Qué opciones hay para migrar mi app de SQLite a Postgres? |
| ACIERTO | 1/1 | Hazme un plan de trabajo para rehacer el módulo de pagos |
| ACIERTO | 1/1 | Antes de ejecutar este cambio grande, investiga la causa y dime qué hacemos |
| FALLO | 0/1 | /plan-de-trabajo reducir el tiempo de carga de la página de inicio |
| ACIERTO | 1/1 | How should we fix our slow build? Compare a few options and give me a plan |
| ACIERTO | 1/1 | Qué hacemos con la caché que se desincroniza, dame pros y contras |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | Cambia el color del botón de azul a verde |
| CORRECTO | 0/1 | ¿Qué hace la función calcular_total en utils.py? |
| CORRECTO | 0/1 | Pule este prompt, tiene faltas de ortografía |
| CORRECTO | 0/1 | Revisa mi plan con otros ojos y dime si tiene fallos |
| CORRECTO | 0/1 | Ponme un sonido cuando Claude termine de trabajar |
