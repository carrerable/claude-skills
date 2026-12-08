# claude-skills

Skills de Claude Code listas para usar, en español. Cada una es una carpeta con un `SKILL.md` que copias a tu equipo y Claude Code empieza a usar.

Licencia MIT: úsalas, cámbialas y compártelas.

## Skills

| Skill | Qué hace | Descarga |
|---|---|---|
| [pulir-prompt](skills/pulir-prompt/SKILL.md) | Convierte un mensaje vago en un prompt pulido (objetivo, tareas, restricciones, resultado esperado) y pide aprobación antes de actuar. | [pulir-prompt.md](https://github.com/Carrerable/claude-skills/releases/latest/download/pulir-prompt.md) |
| [buscar-codigo-github](skills/buscar-codigo-github/SKILL.md) | Busca en GitHub público lo que ya existe antes de escribir código, comprueba la licencia y deja nota de origen. | [buscar-codigo-github.md](https://github.com/Carrerable/claude-skills/releases/latest/download/buscar-codigo-github.md) |
| [plan-de-trabajo](skills/plan-de-trabajo/SKILL.md) | Investiga la causa raíz, compara 2-3 opciones, recomienda una y entrega un plan paso a paso. | [plan-de-trabajo.md](https://github.com/Carrerable/claude-skills/releases/latest/download/plan-de-trabajo.md) |
| [analizar-media](skills/analizar-media/README.md) | Procesa videos y audios en local (fotogramas + transcripción con Whisper) para que Claude los analice con pocos tokens. | [analizar-media.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/analizar-media.zip) |

## Cómo instalar

Una skill es una carpeta dentro de `~/.claude/skills/` (en Windows, `%USERPROFILE%\.claude\skills\`).

1. Descarga el `.md` de la skill (tabla de arriba) o copia su `SKILL.md` desde `skills/<nombre>/`.
2. Guárdalo como `~/.claude/skills/<nombre>/SKILL.md`. Por ejemplo: `~/.claude/skills/pulir-prompt/SKILL.md`.
3. Abre Claude Code. Escribe `/<nombre>` para usarla, o deja que Claude la active sola cuando la petición encaje.

`analizar-media` necesita instalar dependencias aparte: sigue su [README](skills/analizar-media/README.md) (`pip install -r requirements.txt` y ffmpeg).

## Qué skills se usan juntas

- `pulir-prompt` → `plan-de-trabajo` → `buscar-codigo-github`: primero se aclara la petición, luego se decide cómo resolverla y, antes de programar, se comprueba si ya existe algo hecho.
- `plan-de-trabajo` menciona la skill `investigar` (búsqueda de opiniones en foros) como apoyo opcional; funciona sin ella.

## Extras

- [`extras/pulir-prompt-hook`](extras/pulir-prompt-hook/README.md): hook opcional, solo Windows, que pasa cada mensaje por `pulir-prompt` automáticamente.

## Licencia

[MIT](LICENSE) © 2026 Carrerable
