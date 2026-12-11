# dieta-de-contexto

Skill para Claude Code que mide cuánto contexto se carga al arrancar una sesión y te ayuda a recortarlo, para que el límite de uso te dure más.

## Qué hace

- Corre `medir_contexto.py`, que estima los tokens de:
  - `~/.claude/CLAUDE.md` y sus `@imports` (recursivo, sin bucles)
  - `CLAUDE.md`, `.claude/CLAUDE.md` y `CLAUDE.local.md` del proyecto
  - el índice `MEMORY.md` de la memoria automática del proyecto, si existe
  - nombre y descripción de cada skill y de cada agente (global y de proyecto)
  - los servidores MCP configurados (solo se cuentan y se nombran)
- Muestra un ranking de mayor a menor, el total y los 3 recortes con más ahorro estimado.
- La skill te propone recortes concretos y solo aplica los que apruebes, con copia `.bak` antes de editar.

## Requisitos

- Python 3.10 o superior (solo biblioteca estándar).
- Windows, macOS o Linux.

## Uso

Como skill: copia la carpeta a `~/.claude/skills/dieta-de-contexto/` y di algo como «se me acaba el límite» o «gasta muchos tokens».

Directo:

```
python medir_contexto.py                       # proyecto = carpeta actual
python medir_contexto.py --proyecto RUTA       # otro proyecto
python medir_contexto.py --json                # salida en JSON
python medir_contexto.py --inicio RUTA_HOME    # home alternativo (para pruebas)
```

Pruebas: `python -B -m unittest test_medir_contexto`

## Límites

- **Aproximado:** tokens = caracteres / 4. El español suele gastar más tokens por carácter, así que la cifra real puede ser algo mayor (el script lo avisa).
- **MCP no medibles:** el script cuenta y nombra los servidores, pero las definiciones de sus herramientas también ocupan contexto y no se pueden medir desde fuera. Usa `/context` para la cifra real.
- Solo mide lo que se carga al arrancar; no lo que se lee durante la sesión.
- El script nunca modifica archivos. Lee solo.

## Créditos de ideas

Ideas de enfoque (análisis por categorías y calibración contra `/context`), sin copiar código:

- [Abinesh-L/claude-crusts](https://github.com/Abinesh-L/claude-crusts) (MIT)
- [IamNoPro/claude-code-context-watcher](https://github.com/IamNoPro/claude-code-context-watcher) (MIT)
- [lilhawk7077/claude-code-context-overhead](https://github.com/lilhawk7077/claude-code-context-overhead) (sin licencia: solo como idea, no se usó su código)
