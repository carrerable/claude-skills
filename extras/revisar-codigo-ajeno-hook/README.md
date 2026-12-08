# Hook opcional: revisar-codigo-ajeno (solo Windows)

Bloquea que Claude Code clone, instale, abra o corra código de carpetas no revisadas, y le indica que use primero la skill `revisar-proyecto`. Con él, la revisión se vuelve automática. La skill funciona sin el hook.

> **Solo Windows.** Pensado para PowerShell y rutas de Windows. El semáforo VERDE no garantiza que el código sea seguro.

## Qué bloquea

- `git clone` y `gh repo clone` de repos cuyo dueño no esté en `REVISAR_DUENOS_GITHUB`.
- `npm`, `pip`, `node`, `python`, `code`, `Start-Process`, descomprimir, etc. dentro de tu carpeta de usuario y fuera de las carpetas de `carpetas-propias.txt`.

## Qué deja pasar sin revisión

- Solo los dos scripts de la skill, por ruta exacta: `%USERPROFILE%\.claude\skills\revisar-proyecto\revisar-proyecto.ps1` y `abrir-sandbox.ps1`, con las opciones `-Origen`, `-Carpeta`, `-ConRed` y `-Sandbox`.
- Solo el `MpCmdRun.exe` de Windows Defender (en `Program Files` o en `ProgramData\...\Platform\<versión>`), con `-Scan`, `-ScanType`, `-File` y `-DisableRemediation`.
- Repos de GitHub cuyo dueño esté en `REVISAR_DUENOS_GITHUB`, solo con URL `https://github.com/dueño/repo`, `git@github.com:dueño/repo` o `gh repo clone dueño/repo`. Se bloquean las opciones `-c`/`--config`, las URL con usuario y contraseña, con `%`, `..` o puerto, y cualquier otro host.
- Cualquier otra forma (rutas distintas, argumentos con `$(`, `;`, `&`, `|`, comillas invertidas, etc.) se bloquea.

## Instalación

1. Instala antes la skill `revisar-proyecto` (su carpeta en `~/.claude/skills/revisar-proyecto/`).
2. Copia `revisar-codigo-ajeno.py` a `%USERPROFILE%\.claude\hooks\`.
3. Copia `carpetas-propias.ejemplo.txt` como `%USERPROFILE%\.claude\hooks\carpetas-propias.txt` y escribe tus carpetas de proyectos propios (una por línea).
4. Añade este bloque a `~/.claude/settings.json` (si ya tienes `hooks` o `env`, combínalos). Cambia `tu-usuario-de-github` por tu usuario, o varios separados por comas:

```json
{
  "env": { "REVISAR_DUENOS_GITHUB": "tu-usuario-de-github" },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "python -I \"%USERPROFILE%\\.claude\\hooks\\revisar-codigo-ajeno.py\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

5. Reinicia Claude Code.

Cuando `revisar-proyecto` da VERDE, agrega la carpeta de cuarentena a `carpetas-propias.txt` y el hook deja trabajar ahí.

## Desinstalación

Quita el bloque de `settings.json` y borra `revisar-codigo-ajeno.py` y `carpetas-propias.txt`.
