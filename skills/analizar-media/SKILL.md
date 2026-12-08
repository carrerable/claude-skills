---
name: analizar-media
description: Procesa videos y audios locales (mp4, mov, mkv, webm, mp3, wav, m4a…) con un solo comando que saca fotogramas por cambio de escena en hojas de contacto y transcribe el audio con Whisper en el propio equipo, para que Claude los analice gastando pocos tokens. Úsala cuando el usuario escriba /analizar-media o pida revisar una grabación de pantalla, un video o una nota de voz. No escribas scripts nuevos para eso.
---

# Analizar media

Herramienta fija, local y gratis. **No escribas scripts nuevos para analizar video o audio: usa `procesar-media.py`**, que viene en esta misma carpeta.

> **Privacidad:** todo se procesa en el equipo del usuario. Los videos y los audios no se envían a ningún servicio. Lo único que sale es lo que Claude lee después (el texto de la transcripción y las hojas de contacto que decida abrir), así que avisa al usuario antes de analizar material sensible.

## 0. Comprobar que todo está instalado

Antes del primer uso, comprueba:

```bash
ffmpeg -version
ffprobe -version
python -c "import PIL, faster_whisper"
```

- Si falta `ffmpeg` o `ffprobe`: instálalos y añádelos al `PATH` (Windows: `winget install ffmpeg`; macOS: `brew install ffmpeg`; Linux: `sudo apt install ffmpeg`).
- Si falla el `import`: `pip install -r requirements.txt`, con el `requirements.txt` que viene junto a esta skill.
- La primera vez que se transcribe, Whisper descarga su modelo. El modelo `small` (244 millones de parámetros) descarga unos 490 MB y `medium` (769 millones), unos 1,5 GB; necesita conexión una sola vez.

## 1. Procesar

```bash
python procesar-media.py "<archivo o carpeta>"
```

(Usa la ruta donde esté instalada la skill, por ejemplo `~/.claude/skills/analizar-media/procesar-media.py`.)

Opciones: `--salida DIR` (por defecto `<carpeta>/_procesado`) · `--modelo small|medium` · `--idioma es` ·
`--umbral 0.3` (más bajo = más fotos) · `--max-fotos 48` · `--forzar` (rehacer aunque esté en caché).

- En un equipo sin GPU es lento: cuenta aproximadamente 1 min de proceso por cada minuto de audio con `small`. Si hay muchos archivos o pasan de 5 min en total, córrelo en segundo plano.
- Lo ya procesado se salta solo (caché por tamaño y fecha).
- Es un comando, no programación: basta con ejecutarlo.

## 2. Leer, en este orden y sin pasarse

1. `<salida>/INDICE.md`: qué hay y cuánto dura.
2. `resumen.md` de cada archivo: **la transcripción primero**. Suele decir qué importa y en qué segundo.
3. Solo después, las `hojas/hoja_NN.jpg` que cubren los tramos que importan (cada hoja = 16 fotos con su tiempo). No abras las fotos sueltas de `fotos/` salvo que haga falta ver un detalle en grande.

### Ejemplo de la salida

```
_procesado/
├── INDICE.md
└── grabacion/
    ├── resumen.md
    ├── transcripcion.md
    ├── hojas/hoja_01.jpg
    └── fotos/f_001_t00m00s.jpg …
```

`INDICE.md`:

```
| Archivo | Duración | Fotos | Hojas | Voz | Resumen |
|---|---|---|---|---|---|
| grabacion.mp4 | 12:03 | 31 | 2 | sí | [grabacion](grabacion/resumen.md) |
```

`resumen.md` (fragmento de la transcripción):

```
[03:30–03:41] Ahora hago clic en pagar y sale este error de que la tarjeta no es válida.
```

Con eso Claude puede responder citando la fuente: `grabacion.mp4 @ 03:34`.

## 3. Volcar conclusiones

Las conclusiones van al documento del proyecto que corresponda, citando `archivo @ mm:ss`. La carpeta `_procesado` es material de trabajo, no documentación.

## 4. Al terminar

Si el usuario pidió borrar los originales, bórralos solo **después** de volcar las conclusiones, y di cuáles se borraron. `_procesado` se conserva salvo que pida borrarlo también.
