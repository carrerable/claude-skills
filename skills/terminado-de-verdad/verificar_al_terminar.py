#!/usr/bin/env python3
"""Hook Stop de Claude Code: no dejes que Claude diga «terminado» sin verificar.

Lee el JSON del evento Stop por stdin. Si en el turno actual se editó código y
después de la última edición no se corrió el comando `verify:` del CLAUDE.md del
proyecto, responde con {"decision":"block","reason":...} (una sola vez).

Reglas de seguridad: cualquier error interno sale con 0 y sin bloquear;
si `stop_hook_active` es true sale con 0 (nunca hay bucle).
Solo biblioteca estándar. Python >= 3.10.
"""
import json
import os
import re
import sys

HERRAMIENTAS_EDICION = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
HERRAMIENTAS_SHELL = {"Bash", "PowerShell"}
EXTENSIONES_DOCS = {".md", ".txt"}

_RE_VERIFY = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:\*\*)?verify(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+?)\s*$",
    re.IGNORECASE,
)


def leer_comando_verify(carpeta):
    """Devuelve el comando de la línea `verify: <cmd>` del CLAUDE.md, o None."""
    for ruta in (
        os.path.join(carpeta, "CLAUDE.md"),
        os.path.join(carpeta, ".claude", "CLAUDE.md"),
    ):
        try:
            with open(ruta, encoding="utf-8-sig") as f:
                for linea in f:
                    m = _RE_VERIFY.match(linea.rstrip("\r\n"))
                    if not m:
                        continue
                    cmd = m.group(1).strip()
                    c = re.search(r"`([^`]+)`", cmd)
                    if c:
                        cmd = c.group(1).strip()
                    cmd = cmd.strip("`* ").strip()
                    if cmd and not (cmd.startswith("<") and cmd.endswith(">")):
                        return cmd
        except OSError:
            continue
    return None


def _normalizar(texto):
    return re.sub(r"\s+", " ", texto).strip().lower()


def _es_prompt_real(entrada):
    """True si la entrada es un mensaje escrito por la persona (no un tool_result)."""
    if entrada.get("type") != "user" or entrada.get("isSidechain") or entrada.get("isMeta"):
        return False
    msg = entrada.get("message")
    if not isinstance(msg, dict):
        return False
    contenido = msg.get("content")
    if isinstance(contenido, str):
        return bool(contenido.strip())
    if isinstance(contenido, list):
        return any(
            isinstance(b, dict) and b.get("type") in ("text", "image") for b in contenido
        )
    return False


def _bloques_herramienta(entrada):
    if entrada.get("type") != "assistant" or entrada.get("isSidechain"):
        return
    msg = entrada.get("message")
    if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
        return
    for b in msg["content"]:
        if isinstance(b, dict) and b.get("type") == "tool_use":
            yield b


def _es_codigo(ruta):
    if not isinstance(ruta, str) or not ruta:
        return True  # sin ruta clara: por precaución cuenta como código
    return os.path.splitext(ruta)[1].lower() not in EXTENSIONES_DOCS


def hace_falta_verificar(entradas, comando):
    """True si el turno actual editó código y no se verificó después."""
    inicio = 0
    for i, e in enumerate(entradas):
        if _es_prompt_real(e):
            inicio = i + 1
    objetivo = _normalizar(comando)
    ultima_edicion = -1
    ultima_verificacion = -1
    orden = 0
    for e in entradas[inicio:]:
        for b in _bloques_herramienta(e):
            orden += 1
            nombre = b.get("name")
            datos = b.get("input") if isinstance(b.get("input"), dict) else {}
            if nombre in HERRAMIENTAS_EDICION:
                ruta = datos.get("file_path") or datos.get("notebook_path") or datos.get("path")
                if _es_codigo(ruta):
                    ultima_edicion = orden
            elif nombre in HERRAMIENTAS_SHELL:
                if objetivo and objetivo in _normalizar(str(datos.get("command", ""))):
                    ultima_verificacion = orden
    return ultima_edicion != -1 and ultima_verificacion < ultima_edicion


def leer_transcript(ruta):
    entradas = []
    with open(ruta, encoding="utf-8-sig") as f:
        for linea in f:
            linea = linea.strip()
            if not linea:
                continue
            try:
                e = json.loads(linea)
            except ValueError:
                continue
            if isinstance(e, dict):
                entradas.append(e)
    return entradas


def _buscar_verify(datos):
    """Busca `verify:` subiendo por los padres de cada carpeta candidata.

    Candidatas: CLAUDE_PROJECT_DIR, cwd del evento y os.getcwd(). Para al
    encontrar comando, tras una carpeta con .git, en la raíz del disco o antes
    de leer la carpeta personal del usuario.
    """
    home = os.path.normcase(os.path.abspath(os.path.expanduser("~")))
    vistas = set()
    for inicio in (os.environ.get("CLAUDE_PROJECT_DIR"), datos.get("cwd"), os.getcwd()):
        if not inicio or not isinstance(inicio, str):
            continue
        carpeta = os.path.abspath(inicio)
        while True:
            clave = os.path.normcase(carpeta)
            if clave in (home, os.path.normcase(os.path.join(home, ".claude"))) or clave in vistas:
                break
            vistas.add(clave)
            comando = leer_comando_verify(carpeta)
            if comando:
                return comando
            if os.path.exists(os.path.join(carpeta, ".git")):
                break
            padre = os.path.dirname(carpeta)
            if padre == carpeta:
                break
            carpeta = padre
    return None


def decidir(datos):
    """Devuelve el dict de bloqueo o None. Puede lanzar excepciones (main las traga)."""
    if not isinstance(datos, dict) or datos.get("stop_hook_active"):
        return None
    comando = _buscar_verify(datos)
    if not comando:
        return None
    ruta = datos.get("transcript_path")
    if not ruta:
        return None
    entradas = leer_transcript(ruta)
    if not hace_falta_verificar(entradas, comando):
        return None
    return {
        "decision": "block",
        "reason": (
            f"Antes de terminar corre la verificación del proyecto: {comando}. "
            "Si falla, arréglalo; no digas terminado sin verla en verde."
        ),
    }


def main():
    try:
        datos = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", errors="replace") or "{}")
        resultado = decidir(datos)
        if resultado:
            sys.stdout.write(json.dumps(resultado))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
