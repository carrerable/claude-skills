# analizar-media

Procesa videos y audios locales: saca fotogramas por cambio de escena en hojas de contacto y transcribe el audio con Whisper, todo en tu equipo.

## Instalar

1. Copia esta carpeta completa a `~/.claude/skills/analizar-media/`.
2. Instala las dependencias de Python:

   ```bash
   pip install -r requirements.txt
   ```

3. Instala ffmpeg (incluye `ffprobe`) y asegúrate de que está en el `PATH`:
   - Windows: `winget install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`

La primera transcripción descarga el modelo Whisper `small` (varios cientos de MB); después funciona sin conexión.

## Usar

```bash
python procesar-media.py "<archivo o carpeta>"
```

Detalles y opciones en [SKILL.md](SKILL.md).
