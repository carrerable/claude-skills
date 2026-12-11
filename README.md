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
| [revisar-ui](skills/revisar-ui/SKILL.md) | Revisa tu interfaz en celular y escritorio con capturas y mediciones (axe, objetivos táctiles, CLS/LCP) y da un veredicto APROBADA o CORREGIR en bucle. | [revisar-ui.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/revisar-ui.zip) |
| [revisar-proyecto](skills/revisar-proyecto/SKILL.md) | Revisa un proyecto o zip de un cliente sin ejecutarlo y da un semáforo ROJO, AMARILLO o VERDE (solo Windows). | [revisar-proyecto.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/revisar-proyecto.zip) |
| [investigar](skills/investigar/SKILL.md) | Investiga un tema en Reddit, Hacker News, Stack Exchange y YouTube con un script y responde con resumen y enlaces (`--solo reddit` para solo Reddit). | [investigar.md](https://github.com/Carrerable/claude-skills/releases/latest/download/investigar.md) |
| [taller-de-skills](skills/taller-de-skills/SKILL.md) | Crea, revisa y prueba skills de Claude Code: valida la estructura y comprueba si Claude la activa con tus frases. | [taller-de-skills.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/taller-de-skills.zip) |
| [dieta-de-contexto](skills/dieta-de-contexto/SKILL.md) | Mide cuánto contexto carga Claude Code al arrancar (CLAUDE.md, skills, agentes, hooks) y propone qué recortar. | [dieta-de-contexto.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/dieta-de-contexto.zip) |
| [humanizar-es](skills/humanizar-es/SKILL.md) | Quita el tono de IA a un texto en español ya escrito, conservando los datos; incluye un detector de patrones. | [humanizar-es.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/humanizar-es.zip) |
| [terminado-de-verdad](skills/terminado-de-verdad/SKILL.md) | Evita que Claude diga «terminado» sin probar: define tu comando `verify` y un hook que lo exige al cerrar. | [terminado-de-verdad.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/terminado-de-verdad.zip) |
| [aviso-al-esperar](skills/aviso-al-esperar/SKILL.md) | Instala un aviso con sonido y notificación cuando Claude Code termina o te está esperando. | [aviso-al-esperar.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/aviso-al-esperar.zip) |
| [revisar-skill-ajena](skills/revisar-skill-ajena/SKILL.md) | Revisa una skill o plugin de otra persona sin ejecutarlo y da un semáforo ROJO, AMARILLO o VERDE. | [revisar-skill-ajena.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/revisar-skill-ajena.zip) |
| [segunda-opinion](skills/segunda-opinion/SKILL.md) | Revisión independiente de un plan, diff o texto con un subagente que no vio tu razonamiento. | [segunda-opinion.zip](https://github.com/Carrerable/claude-skills/releases/latest/download/segunda-opinion.zip) |

## Cómo instalar

Una skill es una carpeta dentro de `~/.claude/skills/` (en Windows, `%USERPROFILE%\.claude\skills\`).

1. Descarga el `.md` de la skill (tabla de arriba) o copia su `SKILL.md` desde `skills/<nombre>/`.
2. Guárdalo como `~/.claude/skills/<nombre>/SKILL.md`. Por ejemplo: `~/.claude/skills/pulir-prompt/SKILL.md`.
3. Abre Claude Code. Escribe `/<nombre>` para usarla, o deja que Claude la active sola cuando la petición encaje.

Instalación extra de algunas skills:

- `analizar-media`: sigue su [README](skills/analizar-media/README.md) (`pip install -r requirements.txt` y ffmpeg).
- `revisar-ui`: en su carpeta, `npm install` (Node.js 22.12 o superior) y, si falta el navegador, `npx playwright install chromium`.
- `revisar-proyecto`: solo Windows; los pasos opcionales (gitleaks, Windows Sandbox) están en su `SKILL.md`.
- `taller-de-skills`, `dieta-de-contexto`, `humanizar-es`: traen scripts de Python (3.10 o superior, solo biblioteca estándar). Descarga el `.zip` y descomprímelo dentro de `~/.claude/skills/`; los comandos exactos están en el README de cada una.
- `terminado-de-verdad` y `aviso-al-esperar`: llevan un hook (`verificar_al_terminar.py` y `avisar.py`). Descomprime el `.zip` en `~/.claude/skills/` y sigue la sección «Instalación» de su README para añadir el hook a `settings.json` sin pisar los tuyos.
- `revisar-skill-ajena` y `segunda-opinion`: descomprime el `.zip` en `~/.claude/skills/`. La primera usa `revisar_skill.py` (Python 3.10 o superior, no ejecuta lo que revisa).
- `investigar`: necesita el repositorio [investigar-scraper](https://github.com/carrerable/investigar-scraper) (Python 3.11 o superior); sus pasos están en el `SKILL.md`.

## Qué skills se usan juntas

- `pulir-prompt` → `plan-de-trabajo` → `buscar-codigo-github`: primero se aclara la petición, luego se decide cómo resolverla y, antes de programar, se comprueba si ya existe algo hecho.
- `plan-de-trabajo` usa `investigar` (opiniones y comparativas en foros) como apoyo opcional; funciona sin ella.
- `plan-de-trabajo` v2 (2026-12): añade «Fase 0: spec primero» y el corte de contexto entre fases; lo anterior no cambia.
- `taller-de-skills` + `revisar-skill-ajena`: creas o editas una skill con la primera y, antes de instalar skills de otras personas, pasas la carpeta por la segunda.
- `terminado-de-verdad` + `plan-de-trabajo`: el plan fija cómo se comprueba el resultado y el hook de la primera exige correr ese `verify` antes de dar el trabajo por terminado.
- `humanizar-es` después de redactar: escribe el texto (post, correo, ficha) y pásalo por `humanizar-es` antes de publicarlo. `segunda-opinion` sirve para que otro agente critique el plan o el diff antes de ejecutarlo.
- `dieta-de-contexto` y `aviso-al-esperar` son independientes: una recorta lo que Claude carga al arrancar, la otra te avisa cuando termina.
- `revisar-ui` y `revisar-proyecto` son independientes: la primera revisa interfaces, la segunda revisa código ajeno antes de abrirlo.

## Extras

- [`extras/pulir-prompt-hook`](extras/pulir-prompt-hook/README.md): hook opcional, solo Windows, que pasa cada mensaje por `pulir-prompt` automáticamente.
- [`extras/revisar-codigo-ajeno-hook`](extras/revisar-codigo-ajeno-hook/README.md): hook opcional, solo Windows, que bloquea instalar o correr código no revisado y te lleva a `revisar-proyecto`.

## Créditos

- `humanizar-es` se inspira en [Humanizer-zh](https://github.com/op7418/Humanizer-zh) (© 2026 歸藏, MIT) y en [blader/humanizer](https://github.com/blader/humanizer) (© 2025 Siqi Chen, MIT). Los avisos completos están en `skills/humanizar-es/THIRD-PARTY-NOTICES.md`.
- `terminado-de-verdad` toma la idea de exigir evidencia de [obra/superpowers](https://github.com/obra/superpowers) (MIT); la implementación es propia.
- `segunda-opinion` se inspira en la idea de `llm-council` (sin licencia: solo la idea, nada de código) y de `claudex-loop` (MIT: solo la idea).

## Licencia

[MIT](LICENSE) © 2026 Carrerable
