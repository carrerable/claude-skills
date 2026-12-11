# Resultado de la corrida real: dieta-de-contexto

Fecha: 2026-12-11. Rutas con el usuario reemplazado por `<usuario>`.

## Pruebas unitarias

`python -B -m unittest test_medir_contexto`: 19 pruebas, OK (incluye import circular, archivos ausentes, JSON corrupto, BOM, UTF-8 con acentos, argumento inválido que debe fallar).

## Corrida real 1: `python medir_contexto.py` (sin `--inicio`, desde la carpeta de la skill)

Salió sin errores. Total medido: ~5140 tokens (sin MCP). Ranking:

| Tokens~ | Categoría | Ruta |
|---|---|---|
| 3243 | CLAUDE.md (global) | `<usuario>/.claude/CLAUDE.md` |
| 158 a 48 | 18 skills globales y 3 agentes globales | `<usuario>/.claude/skills/*/SKILL.md`, `<usuario>/.claude/agents/*.md` (la más pesada: guionista, 158) |
| 0 (no medible) | mcp | `<usuario>/.claude.json` [servidores: 1] |

Top recortes sugeridos: (1) mover detalle del CLAUDE.md global, ~1621 tokens; (2) acortar la descripción de `guionista`, ~95; (3) acortar la de `revisar-oferta`, ~82.

## Corrida real 2: con `--proyecto` apuntando a un proyecto con CLAUDE.md y memoria

Total medido: ~6202 tokens. Aparecen además la memoria (índice MEMORY.md, 660) y el CLAUDE.md de proyecto (402). Recortes: CLAUDE.md global ~1621, CLAUDE.md de proyecto ~201, índice de memoria ~198.

## Comparación contra `/context`

No se pudo obtener: `/context` es un comando interactivo de una sesión de Claude Code y un subagente no puede ejecutarlo ni leer su salida. Queda pendiente comparar a mano: abrir una sesión nueva en la misma carpeta, correr `/context` y contrastar con las categorías de arriba.

Expectativa honesta: la cifra de `/context` será mayor que la del script, porque incluye el prompt del sistema, las definiciones de herramientas (incluidas las de MCP) y otros elementos que el script no mide, y porque el español gasta más tokens que caracteres/4.
