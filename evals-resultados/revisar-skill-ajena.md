# Prueba de disparo: revisar-skill-ajena

- Modelo: `sonnet` · Repeticiones por frase: 1
- Aciertos (debe): 7/7 (100%) · Fallos: 0 · Falsos positivos: 0/6 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: revisar-skill-ajena, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 1/1 | ¿Es segura esta skill que encontré en GitHub? Quiero revisarla antes de instalarla |
| ACIERTO | 1/1 | Quiero revisar este plugin de Claude Code antes de instalarlo, ¿me ayudas a ver si trae algo raro? |
| ACIERTO | 1/1 | Voy a instalar una skill de GitHub que no conozco, ¿puedes revisar que no sea peligrosa? |
| ACIERTO | 1/1 | Is this skill safe to install? I downloaded it from a random repo |
| ACIERTO | 1/1 | Descargué un zip con una skill de Claude de internet, revisa que sus hooks no hagan nada malo antes de usarla |
| ACIERTO | 1/1 | Check this Claude Code plugin for malicious hooks or MCP servers before I install it |
| ACIERTO | 1/1 | Me pasaron un plugin con un hooks.json y un .mcp.json, ¿es de fiar? Revísalo sin ejecutarlo |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/1 | Un cliente me mandó el código de su sitio web en un zip, revisa que no tenga malware antes de abrirlo |
| CORRECTO | 0/1 | Crea una skill nueva para que Claude me ayude a escribir correos |
| CORRECTO | 0/1 | Pule este prompt: «aserme un login pa mi app» |
| CORRECTO | 0/1 | Arregla el bug donde el botón de guardar no hace nada |
| CORRECTO | 0/1 | Revisa el diseño de esta página en celular y escritorio |
| CORRECTO | 0/1 | Mide cuántos tokens gasta mi CLAUDE.md al arrancar |
