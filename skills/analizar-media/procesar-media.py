#!/usr/bin/env python
"""Procesa videos y audios: fotogramas por escena + hojas de contacto + transcripción local (faster-whisper)."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".3gp"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".opus", ".aac"}


def slugify(nombre):
    s = re.sub(r"[^a-z0-9]", "-", nombre.lower())
    return re.sub(r"-+", "-", s).strip("-") or "archivo"


def mmss(seg):
    seg = int(round(seg))
    return f"{seg // 60:02d}:{seg % 60:02d}"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def metadatos(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe falló: {r.stderr.strip()}")
    d = json.loads(r.stdout)
    dur = float(d.get("format", {}).get("duration") or 0)
    ancho = alto = 0
    hay_audio = False
    vid_visto = False
    for s in d.get("streams", []):
        if s.get("codec_type") == "video" and not vid_visto:
            vid_visto = True
            ancho, alto = s.get("width", 0), s.get("height", 0)
        elif s.get("codec_type") == "audio":
            hay_audio = True
    return dur, ancho, alto, hay_audio


def extraer_fotos(src, fotos_dir, dur, umbral, max_fotos):
    fotos_dir.mkdir(parents=True, exist_ok=True)
    vf = f"select='eq(n\\,0)+gt(scene\\,{umbral})',showinfo,scale=480:-2"
    r = run(["ffmpeg", "-hide_banner", "-i", str(src), "-vf", vf, "-fps_mode", "vfr", "-q:v", "3",
             str(fotos_dir / "tmp_%04d.jpg")])
    tiempos = [float(m.group(1)) for m in re.finditer(r"pts_time:\s*([0-9.]+)", r.stderr)]
    archivos = sorted(fotos_dir.glob("tmp_*.jpg"))
    pares = list(zip(archivos, tiempos))
    if len(archivos) != len(tiempos):
        # desajuste: usar el mínimo común
        for extra in archivos[len(pares):]:
            extra.unlink()
    if len(pares) < 6:
        for a in fotos_dir.glob("tmp_*.jpg"):
            a.unlink()
        pares = []
        for i in range(12):
            t = dur * (i + 0.5) / 12
            out = fotos_dir / f"tmp_{i + 1:04d}.jpg"
            rr = run(["ffmpeg", "-hide_banner", "-y", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1",
                      "-vf", "scale=480:-2", "-q:v", "3", str(out)])
            if out.exists():
                pares.append((out, t))
            elif rr.returncode != 0:
                raise RuntimeError(f"ffmpeg falló extrayendo foto: {rr.stderr.strip()[-300:]}")
    if len(pares) > max_fotos:
        n = len(pares)
        idx = sorted({round(i * (n - 1) / (max_fotos - 1)) for i in range(max_fotos)}) if max_fotos > 1 else [0]
        mantener = set(idx)
        nuevos = []
        for i, (a, t) in enumerate(pares):
            if i in mantener:
                nuevos.append((a, t))
            else:
                a.unlink()
        pares = nuevos
    finales = []
    for i, (a, t) in enumerate(pares, 1):
        ts = int(round(t))
        nuevo = fotos_dir / f"f_{i:03d}_t{ts // 60:02d}m{ts % 60:02d}s.jpg"
        a.rename(nuevo)
        finales.append((nuevo, t))
    return finales


def hojas_contacto(fotos, hojas_dir):
    from PIL import Image, ImageDraw, ImageFont
    hojas_dir.mkdir(parents=True, exist_ok=True)
    try:
        fuente = ImageFont.truetype("arial.ttf", 22)
    except Exception:
        fuente = ImageFont.load_default()
    cols, filas, cw, ch = 4, 4, 360, 400
    por_hoja = cols * filas
    rangos = []
    for h, ini in enumerate(range(0, len(fotos), por_hoja), 1):
        grupo = fotos[ini:ini + por_hoja]
        hoja = Image.new("RGB", (cols * cw, filas * ch), "#202020")
        d = ImageDraw.Draw(hoja)
        for k, (ruta, t) in enumerate(grupo):
            x, y = (k % cols) * cw, (k // cols) * ch
            im = Image.open(ruta).convert("RGB")
            im.thumbnail((360, 360))
            hoja.paste(im, (x + (360 - im.width) // 2, y + (360 - im.height) // 2))
            d.text((x + 8, y + 366), f"#{ini + k + 1} · {mmss(t)}", fill="white", font=fuente)
        nombre = f"hoja_{h:02d}.jpg"
        hoja.save(hojas_dir / nombre, "JPEG", quality=80)
        rangos.append((nombre, grupo[0][1], grupo[-1][1]))
    return rangos


_modelo = None


def obtener_modelo(nombre):
    global _modelo
    if _modelo is None:
        from faster_whisper import WhisperModel
        _modelo = WhisperModel(nombre, device="cpu", compute_type="int8")
    return _modelo


def transcribir(src, carpeta, args):
    wav = carpeta / "audio.wav"
    r = run(["ffmpeg", "-hide_banner", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg audio falló: {r.stderr.strip()[-300:]}")
    try:
        modelo = obtener_modelo(args.modelo)
        segs, _ = modelo.transcribe(str(wav), language=args.idioma, vad_filter=True, beam_size=5)
        lineas = [f"[{mmss(s.start)}–{mmss(s.end)}] {s.text.strip()}" for s in segs]
    finally:
        if wav.exists():
            wav.unlink()
    texto = "\n".join(lineas) if lineas else "_(sin voz detectada)_"
    (carpeta / "transcripcion.md").write_text(texto + "\n", encoding="utf-8")
    return texto, len(lineas)


def procesar(src, salida, args):
    t0 = time.time()
    slug = slugify(src.stem)
    carpeta = salida / slug
    hecho = carpeta / ".hecho.json"
    st = src.stat()
    if hecho.exists() and not args.forzar:
        try:
            h = json.loads(hecho.read_text(encoding="utf-8"))
            if h.get("tamano") == st.st_size and h.get("mtime") == st.st_mtime:
                print(f"= {src.name} (ya procesado)")
                return
        except Exception:
            pass
    if carpeta.exists():
        shutil.rmtree(carpeta)
    carpeta.mkdir(parents=True)

    dur, ancho, alto, hay_audio = metadatos(src)
    es_video = src.suffix.lower() in VIDEO_EXT and ancho > 0
    fotos, rangos = [], []
    if es_video:
        fotos = extraer_fotos(src, carpeta / "fotos", dur, args.umbral, args.max_fotos)
        rangos = hojas_contacto(fotos, carpeta / "hojas")
    texto, nseg = "_(sin audio)_", 0
    tiene_voz = False
    if hay_audio:
        texto, nseg = transcribir(src, carpeta, args)
        tiene_voz = nseg > 0

    res = [f"# {src.name}", "",
           f"- Nombre original: {src.name}",
           f"- Ruta: {src}",
           f"- Duración: {mmss(dur)}",
           f"- Resolución: {ancho}x{alto}" if es_video else "- Resolución: (solo audio)",
           f"- Fotos: {len(fotos)}", "", "## Hojas de contacto", ""]
    if rangos:
        res += [f"- hojas/{n} — {mmss(a)} a {mmss(b)}" for n, a, b in rangos]
    else:
        res.append("_(sin hojas)_")
    res += ["", "## Transcripción", "", texto, ""]
    (carpeta / "resumen.md").write_text("\n".join(res), encoding="utf-8")
    hecho.write_text(json.dumps({"tamano": st.st_size, "mtime": st.st_mtime,
                                 "procesado": datetime.now().isoformat(timespec="seconds"),
                                 "duracion": dur, "fotos": len(fotos), "hojas": len(rangos),
                                 "voz": tiene_voz, "archivo": src.name}), encoding="utf-8")
    print(f"+ {src.name}: {len(fotos)} fotos, {len(rangos)} hojas, {nseg} segmentos de voz, {time.time() - t0:.0f} s")


def indice(salida):
    filas = ["# Índice de media procesada", "",
             "| Archivo | Duración | Fotos | Hojas | Voz | Resumen |", "|---|---|---|---|---|---|"]
    for d in sorted(p for p in salida.iterdir() if p.is_dir()):
        hf = d / ".hecho.json"
        if not hf.exists():
            continue
        try:
            h = json.loads(hf.read_text(encoding="utf-8"))
        except Exception:
            continue
        filas.append(f"| {h.get('archivo', d.name)} | {mmss(h.get('duracion', 0))} | {h.get('fotos', 0)} | "
                     f"{h.get('hojas', 0)} | {'sí' if h.get('voz') else 'no'} | [{d.name}]({d.name}/resumen.md) |")
    (salida / "INDICE.md").write_text("\n".join(filas) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Fotogramas por escena + hojas de contacto + transcripción local.")
    ap.add_argument("ruta")
    ap.add_argument("--salida")
    ap.add_argument("--modelo", default="small")
    ap.add_argument("--idioma", default="es")
    ap.add_argument("--umbral", type=float, default=0.3)
    ap.add_argument("--max-fotos", type=int, default=48)
    ap.add_argument("--forzar", action="store_true")
    args = ap.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Error: ffmpeg y ffprobe deben estar en el PATH.", file=sys.stderr)
        sys.exit(2)
    ruta = Path(args.ruta)
    if ruta.is_dir():
        archivos = sorted(p for p in ruta.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT | AUDIO_EXT)
        base = ruta
    elif ruta.is_file():
        archivos, base = [ruta], ruta.parent
    else:
        print(f"Error: no existe {ruta}", file=sys.stderr)
        sys.exit(2)
    salida = Path(args.salida) if args.salida else base / "_procesado"
    salida.mkdir(parents=True, exist_ok=True)

    fallos = 0
    for f in archivos:
        try:
            procesar(f, salida, args)
        except Exception as e:
            fallos += 1
            print(f"! {f.name}: {e}")
    indice(salida)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
