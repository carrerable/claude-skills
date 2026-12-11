# terminado-de-verdad

Skill y hook para Claude Code que evitan que Claude dé una tarea por terminada sin haber corrido la verificación de tu proyecto.

## Qué hace

- **La skill** te ayuda a definir el comando de verificación (detecta `package.json`, pytest/unittest, cargo, go, Makefile) y lo escribe en tu `CLAUDE.md` como una línea `verify: <comando>`, tras confirmar y con copia `.bak`.
- **El hook Stop** (`verificar_al_terminar.py`) revisa el turno al cerrar. Si Claude editó archivos de código (no solo `.md` o `.txt`) y después de la última edición no corrió un comando de Bash o PowerShell que contenga tu comando `verify`, lo bloquea **una vez** con este mensaje: «Antes de terminar corre la verificación del proyecto: <comando>. Si falla, arréglalo; no digas terminado sin verla en verde.»
- Nunca hay bucle: si Claude vuelve a intentar cerrar, el hook lo deja pasar. Si no hay línea `verify:` o ocurre cualquier error, no hace nada.

## Requisitos

- Python 3.10 o superior (solo biblioteca estándar).
- Windows, macOS o Linux.

## Instalación

Como skill: copia la carpeta a `~/.claude/skills/terminado-de-verdad/` y di «quiero que Claude corra los tests antes de terminar». La skill te guía y te muestra el diff antes de tocar nada.

### Instalación manual del hook

1. Escribe en el `CLAUDE.md` de tu proyecto una línea con tu comando, por ejemplo: `verify: npm test`
2. Añade el hook a `.claude/settings.json` del proyecto (o a `~/.claude/settings.json` para todos). Si ya tienes un arreglo `hooks.Stop`, agrega este elemento al arreglo; no lo reemplaces.

Windows:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"$HOME/.claude/skills/terminado-de-verdad/verificar_al_terminar.py\"",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

macOS / Linux:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$HOME/.claude/skills/terminado-de-verdad/verificar_al_terminar.py\"",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

Para apagarlo, quita ese elemento de `hooks.Stop`.

### Formatos de la línea `verify`

El hook reconoce `verify: npm test`, `- verify: \`npm test\`` y `- **verify**: \`npm test\` (comentario)`. Busca en `CLAUDE.md` y `.claude/CLAUDE.md` de la carpeta de trabajo.

## Pruebas

`python -B -m unittest test_verificar_al_terminar` (desde esta carpeta).

## Límites

- Comprueba que el comando **se ejecutó**, no que **pasó**; eso lo tiene que leer Claude en la salida.
- Reconoce el comando por texto. Si Claude lo corre de otra forma (`npx jest` cuando tu `verify` dice `npm test`), no lo ve y bloqueará.
- No ve ediciones hechas con comandos de shell (`sed`, redirecciones), solo Edit, Write, MultiEdit y NotebookEdit.
- El transcript se escribe con un pequeño retraso; en casos raros puede faltar la última acción.
- Un `verify` lento se exigirá en cada cierre de turno con ediciones de código.

## Créditos

La idea de exigir evidencia antes de declarar algo terminado está inspirada en la skill `verification-before-completion` de [obra/superpowers](https://github.com/obra/superpowers) (licencia MIT). Esta skill y su hook son una implementación propia en español; no copian su código.
