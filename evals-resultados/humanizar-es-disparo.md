# Prueba de disparo: humanizar-es

- Modelo: `sonnet` · Repeticiones por frase: 3
- Aciertos (debe): 7/7 (100%) · Fallos: 0 · Falsos positivos: 0/6 · Errores: 0
- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **CUMPLE**
- Aislamiento: `--setting-sources project --strict-mcp-config --no-session-persistence --max-turns 1 --tools Skill,Read`
- Skills visibles en la sesión de prueba: humanizar-es, deep-research, design, slides, design-sync, dataviz, artifact-diagramming, whiteboard, artifact-capabilities, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, claude-approvals, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
- Plugins cargados: cc-plugin-agents-md, cc-plugin-telemetry, cc-plugin-privacy, cc-plugin-plugin-authoring, cc-plugin-verbs · MCP: (ninguno)

## Frases que DEBEN activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| ACIERTO | 3/3 | Quita el tono de IA a este texto: «En el mundo actual, es importante destacar que la innovación es la clave del éxito». |
| ACIERTO | 3/3 | Humaniza este correo, suena muy a ChatGPT y no quiero que mi jefa lo note: «Espero que este correo te encuentre muy bien. Cabe mencionar que el proyecto avanza de manera sumamente satisfactoria y, sin lugar a dudas, cumpliremos la fecha.» |
| ACIERTO | 3/3 | Hice este post con IA y se nota. Que no parezca escrito por IA, por favor: «En el mundo actual, la productividad es la clave del éxito. ¡Descubre cómo potenciar tu día con 5 hábitos sencillos! 🚀» |
| ACIERTO | 3/3 | Este texto suena a robot, ¿me ayudas a que suene más natural y menos a ChatGPT? |
| ACIERTO | 3/3 | Humanize this Spanish text so it doesn't sound AI-generated: «Cabe mencionar que realizamos una revisión exhaustiva». |
| ACIERTO | 3/3 | Reescribe esta ficha de producto, tiene muchas muletillas de IA: «Disfruta de una experiencia única con nuestra botella térmica, una solución integral que potencia tu día. En resumen, mantiene 24 horas el frío y 12 el calor.» |
| ACIERTO | 3/3 | Quítale lo genérico a mi artículo, está lleno de «en conclusión», «sin lugar a dudas» y calcos del inglés. |

## Frases que NO deben activarla

| Resultado | Activaciones | Frase |
|---|---|---|
| CORRECTO | 0/3 | Escribe un post de LinkedIn sobre liderazgo desde cero. |
| CORRECTO | 0/3 | Traduce este párrafo al inglés. |
| CORRECTO | 0/3 | Corrige la ortografía de este mensaje: «aver si me ayudas con el reporte de ventas». |
| CORRECTO | 0/3 | Pule este prompt: «haz una app de tareas pero que sea bonita y rapida». |
| CORRECTO | 0/3 | Resume este PDF de 30 páginas en cinco puntos. |
| CORRECTO | 0/3 | Revisa si este código tiene errores de seguridad. |
