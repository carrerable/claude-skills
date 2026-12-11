# Resultado de la corrida real: dieta-de-contexto

Fecha: 2026-12-11. Rutas con el usuario reemplazado por `<usuario>`.

## Pruebas unitarias

`python -B -m unittest test_medir_contexto`: 33 pruebas, OK. Incluyen import circular, archivos ausentes, JSON corrupto, BOM, UTF-8 con acentos, argumento inválido que debe fallar, plugins habilitados y deshabilitados, rutas de skills declaradas en `.claude-plugin/plugin.json` (se cuentan una vez; las que salen de la raíz o repiten la carpeta por defecto no se cuentan) (sin `installed_plugins.json` o con `installPath` inexistente no falla), comandos, CLAUDE.md de carpetas superiores, reglas con y sin `paths:`, recortes marcados como hipotéticos o calculados y límite de 200 líneas en la memoria.

## Corrida real: `python medir_contexto.py --proyecto <proyecto con CLAUDE.md y memoria>`

Salió sin errores. Total medido: ~7136 tokens (solo lo que se puede editar; sin la carga fija de Claude Code ni herramientas MCP). Incluye plugins habilitados (con las rutas que declara su `plugin.json`), carpetas superiores y reglas (en esta corrida no había carpetas superiores con CLAUDE.md ni reglas, así que esas categorías no aparecieron). Ningún archivo contado dos veces (37 ítems, 37 rutas distintas). Resumen:

| Tokens~ | Categoría | Ruta |
|---|---|---|
| 3243 | CLAUDE.md (global) | `<usuario>/.claude/CLAUDE.md` |
| 690 | memoria (índice MEMORY.md) | `<usuario>/.claude/projects/<proyecto>/memory/MEMORY.md` |
| 402 | CLAUDE.md (proyecto) | `<proyecto>/CLAUDE.md` |
| 158 a 57 | 17 skills globales y 3 agentes globales | `<usuario>/.claude/skills/*/SKILL.md`, `<usuario>/.claude/agents/*.md` |
| 164 a 37 | 7 skills del plugin ui-ux-pro-max (design, ui-ux-pro-max, ui-styling, banner-design, design-system, brand, slides), declaradas en su `plugin.json` | `<usuario>/.claude/plugins/cache/.../` |
| 99 a 10 | agente, skill y 4 comandos del plugin hookify | `<usuario>/.claude/plugins/cache/.../` |
| 0 (no medible) | mcp | `<usuario>/.claude.json` [servidores: 1] |

Top recortes sugeridos (ahora con su tipo): (1) mover detalle del CLAUDE.md global, ~1621 tokens, hipotético; (2) mover detalle del CLAUDE.md del proyecto, ~201, hipotético; (3) acortar el índice de memoria, ~207, hipotético. Los de CLAUDE.md y memoria suponen mover el 50 % y el 30 % del archivo; solo el de descripciones de skills y agentes es calculado.

## Comparación contra `/context`

No se pudo obtener: `/context` es un comando interactivo de una sesión de Claude Code y un subagente no puede ejecutarlo ni leer su salida. Queda pendiente comparar a mano: abrir una sesión nueva en la misma carpeta, correr `/context` y contrastar con las categorías de arriba.

Expectativa honesta: la cifra de `/context` será mayor que la del script, porque incluye el prompt del sistema, las herramientas integradas, las definiciones de herramientas (incluidas las de MCP) y otros elementos que el script no mide, y porque el español gasta más tokens que caracteres/4.
