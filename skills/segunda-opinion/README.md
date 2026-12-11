# segunda-opinion

Skill para Claude Code que revisa un plan, diff o texto con un subagente independiente: el revisor recibe solo el entregable y los criterios, nunca tu razonamiento, y devuelve un veredicto APROBADO o CORREGIR con hallazgos priorizados. Tú verificas cada hallazgo, corriges y repites hasta APROBADO o 3 vueltas.

## Qué incluye

- `SKILL.md`: la skill (un solo archivo, sin scripts).
- `evals/`: frases de disparo, casos de resultado y un diff con 3 errores sembrados (`diff-sembrado.diff`; las respuestas están en `diff-sembrado-respuestas.md`, que el revisor no debe ver).

## Instalación

Copia `SKILL.md` a `~/.claude/skills/segunda-opinion/SKILL.md` (global) o a `.claude/skills/segunda-opinion/SKILL.md` (proyecto).

## Créditos

Idea inspirada en `llm-council` (https://github.com/aiwithremy/claude-skills-llm-council, sin licencia: solo la idea, nada de código) y `claudex-loop` (https://github.com/chaseai-yt/claudex-loop, MIT: solo la idea, sin copiar texto). Redacción propia. Licencia: la del repositorio.
