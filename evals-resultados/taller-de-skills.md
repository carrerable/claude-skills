# Prueba de disparo: taller-de-skills

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 7/7 (100%) · Fallos: 0 · Falsos positivos: 0/6 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: taller-de-skills, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | quiero crear una skill para que Claude me resuma mis correos cada mañana |
| ACIERTO | 1/1 | mi skill no se activa, escribo la frase y Claude ni la usa, que pasa? |
| ACIERTO | 1/1 | revisa mi skill a ver si esta bien escrita antes de subirla |
| ACIERTO | 1/1 | can you help me create a skill for Claude Code that writes commit messages? |
| ACIERTO | 1/1 | my skill is not triggering even though the description looks right |
| ACIERTO | 1/1 | como pruebo si mi skill se activa con las frases que le puse |
| ACIERTO | 1/1 | hice una skill en Windows y Claude no la detecta, sera por el BOM o algo del nombre? |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | arreglame el login de mi app que a veces truena |
| CORRECTO | 0/1 | escribe un correo para mi jefe pidiendo vacaciones |
| CORRECTO | 0/1 | pule este prompt: haz una pagina bonita pa mi negocio |
| CORRECTO | 0/1 | explicame que es un hook de Claude Code |
| CORRECTO | 0/1 | revisa la seguridad de este zip que me mando un cliente |
| CORRECTO | 0/1 | como hago un grafico de barras en Python con matplotlib |

## Evidencia de aislamiento (corrida manual, 2026-12-11)

Misma frase («hola») con las mismas banderas, cambiando solo `--setting-sources`:

| Configuración | Eventos `hook_started` | Skills visibles | ¿Aparece `revisar-ui` (skill de usuario)? |
|---|---|---|---|
| `--setting-sources project` (la que usa el probador) | 0 | 25 (la probada + integradas de Claude Code) | No |
| `--setting-sources user,project` | 3 | 62 | Sí |

Conclusión: con `project` no se colaron ni los hooks ni las skills del usuario; plugins cargados: solo los integrados (`builtin`). Banderas confirmadas: `--setting-sources project`, `--strict-mcp-config`, `--no-session-persistence`, `--max-turns 1`, `--tools Skill,Read`, `--model sonnet`. `--bare` descartado: exige `ANTHROPIC_API_KEY` y no lee el inicio de sesión OAuth.

Ajustes a la descripción: 0 (cumplió a la primera). Tasa: 7/7 en `debe`, 0/6 falsos positivos.
