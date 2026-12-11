#!/usr/bin/env python3
"""Aviso (sonido + notificacion) cuando Claude Code termina o te espera.

Se usa como hook de Claude Code (eventos Notification y Stop). Lee el JSON del
evento por stdin. Solo biblioteca estandar. Siempre sale 0 y no espera al
proceso de sonido, para no frenar a Claude.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

TITULO = "Claude Code"
MAX_MENSAJE = 200

PS_WINDOWS = r"""
$ErrorActionPreference = 'Stop'
$t = $env:AVISO_TITULO; $m = $env:AVISO_MENSAJE; $sinNotif = $env:AVISO_SOLO_SONIDO
try {
  if ($sinNotif -ne '1') {
    [void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime]
    [void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType=WindowsRuntime]
    $x = New-Object Windows.Data.Xml.Dom.XmlDocument
    $x.LoadXml('<toast><visual><binding template="ToastText02"><text id="1">' + [Security.SecurityElement]::Escape($t) + '</text><text id="2">' + [Security.SecurityElement]::Escape($m) + '</text></binding></visual></toast>')
    $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($x))
  }
  [System.Media.SystemSounds]::Asterisk.Play()
  Start-Sleep -Milliseconds 800
} catch {
  try { [System.Media.SystemSounds]::Asterisk.Play(); Start-Sleep -Milliseconds 800 } catch { try { [console]::beep(880, 250) } catch {} }
}
"""

SONIDO_LINUX = "/usr/share/sounds/freedesktop/stereo/complete.oga"
SONIDO_MAC = "/System/Library/Sounds/Glass.aiff"


def leer_evento(texto):
    """Devuelve un dict; vacio o corrupto da {}."""
    try:
        datos = json.loads(texto) if texto and texto.strip() else {}
    except Exception:
        return {}
    return datos if isinstance(datos, dict) else {}


def mensaje_para(evento):
    nombre = str(evento.get("hook_event_name") or "")
    msg = evento.get("message")
    if isinstance(msg, str) and msg.strip():
        return " ".join(msg.split())[:MAX_MENSAJE]
    if nombre == "Stop":
        return "Terminó"
    return "Te está esperando"


def _minutos(hhmm):
    h, m = hhmm.strip().split(":")
    h, m = int(h), int(m)
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(hhmm)
    return h * 60 + m


def en_silencio(rango, ahora):
    """True si `ahora` (datetime) cae en 'HH:MM-HH:MM' (admite cruzar medianoche).
    Rango vacio o mal escrito: False."""
    if not rango:
        return False
    try:
        a, b = rango.split("-")
        ini, fin = _minutos(a), _minutos(b)
    except Exception:
        return False
    actual = ahora.hour * 60 + ahora.minute
    if ini == fin:
        return False
    if ini < fin:
        return ini <= actual < fin
    return actual >= ini or actual < fin


def construir_comandos(plataforma, which, titulo, mensaje, solo_sonido=False, existe=os.path.exists):
    """Lista de (argv, entorno_extra). Vacia si no hay forma de avisar."""
    cmds = []
    if plataforma.startswith("win"):
        cmds.append((
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
             "-ExecutionPolicy", "Bypass", "-Command", PS_WINDOWS],
            {"AVISO_TITULO": titulo, "AVISO_MENSAJE": mensaje,
             "AVISO_SOLO_SONIDO": "1" if solo_sonido else "0"},
        ))
    elif plataforma == "darwin":
        if not solo_sonido and which("osascript"):
            cmds.append((["osascript", "-e", "on run argv", "-e",
                          "display notification (item 2 of argv) with title (item 1 of argv)",
                          "-e", "end run", titulo, mensaje], {}))
        if which("afplay"):
            cmds.append((["afplay", SONIDO_MAC], {}))
    else:
        if not solo_sonido and which("notify-send"):
            cmds.append((["notify-send", titulo, mensaje], {}))
        if existe(SONIDO_LINUX) and which("paplay"):
            cmds.append((["paplay", SONIDO_LINUX], {}))
        elif existe(SONIDO_LINUX) and which("aplay"):
            cmds.append((["aplay", "-q", SONIDO_LINUX], {}))
    return cmds


def lanzar(cmds):
    """Lanza cada comando sin esperarlo y sin ventana."""
    for argv, extra in cmds:
        try:
            kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL, env={**os.environ, **extra})
            if sys.platform.startswith("win"):
                kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            else:
                kw["start_new_session"] = True
            subprocess.Popen(argv, **kw)
        except Exception:
            pass


def _leer_stdin():
    return sys.stdin.buffer.read().decode("utf-8", errors="replace")


def principal(argv=None, entrada=None, ahora=None):
    try:
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--solo-sonido", action="store_true")
        ap.add_argument("--silencio-de", default="")
        args, _ = ap.parse_known_args(argv)
        if entrada is None:
            try:
                entrada = _leer_stdin()
            except Exception:
                entrada = ""
        evento = leer_evento(entrada)
        if en_silencio(args.silencio_de, ahora or datetime.datetime.now()):
            return 0
        cmds = construir_comandos(sys.platform, shutil.which, TITULO,
                                  mensaje_para(evento), args.solo_sonido)
        lanzar(cmds)
    except BaseException:
        pass
    return 0


if __name__ == "__main__":
    principal()
    sys.exit(0)
