# Hook opcional de pulir-prompt (solo Windows)

Este hook hace que Claude Code pase **cada mensaje** del usuario por la skill `pulir-prompt` sin que tengas que escribir `/pulir-prompt`.

> **Solo Windows.** El hook está escrito en PowerShell. En macOS o Linux no funciona tal cual; la skill sí funciona, invocándola a mano con `/pulir-prompt`.

## Qué hace

Se ejecuta en el evento `UserPromptSubmit`. Si el mensaje es un saludo, una confirmación corta («sí», «dale», «ok», «la 2»…), un comando que empieza con `/` o un mensaje que empieza con `*`, no hace nada. En cualquier otro caso añade una instrucción para que Claude invoque primero la skill `pulir-prompt`.

Para saltarte el hook en un mensaje concreto, empieza ese mensaje con `*`.

## Instalación

1. Instala antes la skill: copia `skills/pulir-prompt/SKILL.md` a `~/.claude/skills/pulir-prompt/SKILL.md`.
2. Copia `pulir-prompt.ps1` a `$HOME\.claude\hooks\pulir-prompt.ps1`.
3. Añade este bloque a `~/.claude/settings.json` (si ya tienes una clave `hooks`, combínalo con ella):

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "powershell -NoProfile -ExecutionPolicy Bypass -File \"%USERPROFILE%\\.claude\\hooks\\pulir-prompt.ps1\""
          }
        ]
      }
    ]
  }
}
```

4. Reinicia Claude Code.

## Desinstalación

Quita el bloque `UserPromptSubmit` de `settings.json` y borra `pulir-prompt.ps1`.
