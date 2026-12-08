# Hook opcional: revisar-codigo-ajeno (solo Windows)

Bloquea que Claude Code clone, instale, abra o corra código de carpetas no revisadas, y le indica que use primero la skill `revisar-proyecto`. Con él, la revisión se vuelve automática. La skill funciona sin el hook.

> **Solo Windows.** Pensado para PowerShell y rutas de Windows. El semáforo VERDE no garantiza que el código sea seguro.

## Qué bloquea

- `git clone` y `gh repo clone` de repos cuyo dueño no esté en `REVISAR_DUENOS_GITHUB`.
- `npm`, `pip`, `node`, `python`, `code`, `Start-Process`, descomprimir, etc. dentro de tu carpeta de usuario y fuera de las carpetas de `carpetas-propias.txt`.

## Qué deja pasar sin revisión

- Solo los dos scripts de la skill, por ruta exacta: `%USERPROFILE%\.claude\skills\revisar-proyecto\revisar-proyecto.ps1` y `abrir-sandbox.ps1`, con las opciones `-Origen`, `-Carpeta`, `-ConRed` y `-Sandbox`.
- Solo el `MpCmdRun.exe` de Windows Defender (en `Program Files` o en `ProgramData\...\Platform\<versión>`), con `-Scan`, `-ScanType`, `-File` y `-DisableRemediation`.
- Repos de GitHub cuyo dueño esté en `REVISAR_DUENOS_GITHUB`, solo con URL `https://github.com/dueño/repo`, `git@github.com:dueño/repo` o `gh repo clone dueño/repo`, y solo con esta lista cerrada (fallo cerrado: lo que no esté en ella se bloquea):
  - El comando debe ser `git` o `gh` directo (se admite `sudo`, `env VAR=valor` y la ruta o `.exe` de git). Si la palabra de clonado aparece en cualquier otra forma (`sh -c`, `bash -c`, `cmd /c`, `powershell -Command`, `eval`, `iex`, comillas o escapes que la disfracen), se bloquea. Por la misma razón, un comando que solo la mencione (p. ej. un mensaje de commit) también se bloquea.
  - Única opción global de git permitida antes del clonado: `-C <carpeta>`.
  - Opciones del clonado, con el nombre completo (sin abreviaturas ni opciones cortas agrupadas): `--depth <entero>` o `--depth=<entero>`, `-b <rama>`, `--branch <rama>` o `--branch=<rama>`, `--single-branch`, `--no-single-branch`, `--no-tags`, `-q`, `--quiet`, `--progress`, `--sparse` y `--filter=blob:none` o `--filter=tree:0`. Cualquier otra (`-c`, `--config`, `--upload-pack`, `--template`, `--origin`, `--recurse-submodules`, etc.) se bloquea.
  - Debe llevar 1 o 2 argumentos sin guion: el repo (validado) y, opcional, la carpeta destino.
  - En `gh repo clone` ninguna opción de `gh` antes de `--`; lo que vaya después de `--` solo puede ser de la lista anterior.
  - Se bloquean las URL con usuario y contraseña, con `%`, `..` o puerto, y cualquier otro host.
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
