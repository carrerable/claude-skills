# Hook UserPromptSubmit: pide a Claude pasar el mensaje por la skill pulir-prompt.
# Se salta con confirmaciones/respuestas cortas ("si", "dale", "la 2"...), comandos "/" o mensajes que empiezan con "*".
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

try {
    $data = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $prompt = "$($data.prompt)".Trim()
} catch {
    exit 0
}

if ($prompt -eq '' -or $prompt.StartsWith('/') -or $prompt.StartsWith('*')) {
    exit 0
}

# Confirmaciones y elecciones de opcion (sin signos de puntuacion al final)
$limpio = $prompt.ToLower().TrimEnd('.', '!', '?', ',', ' ')
$confirmaciones = '^(s[ií]|no|ok|okay|va|vale|dale|listo|hazlo|adelante|perfecto|gracias|claro|correcto|exacto|de acuerdo|s[ií],? (dale|hazlo|adelante|por favor|porfa)|ok,? (dale|hazlo|adelante)|la \d+|el \d+|opci[oó]n \w+|\d+|[a-d])$'
if ($limpio -match $confirmaciones) {
    exit 0
}

Write-Output 'OBLIGATORIO: antes de cualquier otra accion, invoca la skill pulir-prompt con este mensaje, aunque parezca continuacion de una tarea en curso. Unicas excepciones: (a) tu ultimo mensaje fue un prompt pulido y el usuario lo esta respondiendo o corrigiendo; (b) es una pregunta simple de informacion de una sola frase. Si dudas, aplica la skill.'
exit 0
