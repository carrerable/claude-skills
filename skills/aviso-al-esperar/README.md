# aviso-al-esperar

Skill para Claude Code que te avisa con sonido y notificación cuando Claude te está esperando (permiso o respuesta) o cuando terminó. Así no te quedas mirando la pantalla.

## Qué incluye

- `SKILL.md`: la skill; instala el hook sin pisar lo que ya tengas, mostrando el diff y pidiendo confirmación.
- `avisar.py`: el aviso. Solo biblioteca estándar, Python 3.10 o superior.
- `test_avisar.py`: pruebas (`python -B -m unittest test_avisar`).
- `evals/`: frases de disparo y casos de resultado.

## Qué hace `avisar.py`

Lee el JSON del evento por stdin (`hook_event_name`, `message`); si viene vacío o roto, avisa igual con un texto por defecto. Título «Claude Code»; mensaje: el `message` del evento, o «Te está esperando» (Notification) / «Terminó» (Stop).

- Windows: notificación toast con PowerShell sin ventana visible; si falla, sonido del sistema y, como último recurso, un pitido.
- macOS: `osascript` (notificación) y `afplay` (sonido Glass).
- Linux: `notify-send` y `paplay`/`aplay`, solo si existen.

Opciones: `--solo-sonido`, `--silencio-de HH:MM-HH:MM` (admite cruzar medianoche). Siempre sale con código 0, no espera al proceso de sonido y ante cualquier error se queda en silencio.

## Instalación manual

Copia `avisar.py` a `~/.claude/hooks/avisar.py` y añade esto a `~/.claude/settings.json` (o `.claude/settings.json` del proyecto), uniéndolo a tus hooks existentes.

Windows:

```json
{
  "hooks": {
    "Notification": [
      {"matcher": "", "hooks": [{"type": "command", "command": "python \"$HOME/.claude/hooks/avisar.py\"", "timeout": 10}]}
    ],
    "Stop": [
      {"matcher": "", "hooks": [{"type": "command", "command": "python \"$HOME/.claude/hooks/avisar.py\" --solo-sonido", "timeout": 10}]}
    ]
  }
}
```

macOS / Linux:

```json
{
  "hooks": {
    "Notification": [
      {"matcher": "", "hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/hooks/avisar.py\"", "timeout": 10}]}
    ],
    "Stop": [
      {"matcher": "", "hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/hooks/avisar.py\" --silencio-de 22:00-07:00", "timeout": 10}]}
    ]
  }
}
```

Los ejemplos mezclan opciones a propósito; usa las que quieras. Los hooks se leen al abrir la sesión: revisa con `/hooks` o abre una nueva.

## Cómo quitarlo

Borra las entradas de `avisar.py` en `settings.json` (o restaura el `settings.json.bak` que hizo la skill) y borra el script.

## Límites

- Depende del sistema (PowerShell en Windows; `notify-send` y `paplay`/`aplay` en Linux). Sin ellos no avisa, sin error.
- «No molestar» o el Asistente de concentración pueden ocultar la notificación.
- Con `Stop`, avisa en cada respuesta terminada.
- Sesiones remotas (SSH): el sonido sale donde corre Claude, no donde estás.
- En Windows 11 con PowerShell 5.1 se comprobó que la notificación se ejecuta sin error; no se pudo comprobar que se escuche el sonido.
- No se pudo comprobar el sonido en macOS ni Linux en esta versión; las pruebas verifican la elección de comandos, no el audio.
