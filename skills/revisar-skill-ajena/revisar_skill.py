#!/usr/bin/env python3
"""Escaner estatico de skills y plugins de Claude Code recibidos de internet.

Uso:
    python revisar_skill.py <carpeta|zip> [--json] [--excluir PATRON]

No ejecuta nada de lo que revisa: solo lee archivos (los zip se leen con
zipfile, sin extraer a disco). Solo biblioteca estandar, Python >= 3.10.

Salida: semaforo + hallazgos "archivo:linea:regla:fragmento".
Codigo de salida: 0 VERDE, 1 AMARILLO, 2 ROJO, 3 error de uso.

Limite: es analisis estatico por patrones. Reduce el riesgo, no lo elimina.

Auto-exclusion: este script y sus tests contienen texto que imita patrones
peligrosos (muestras falsas en tests/muestras). Si escaneas la carpeta de esta
skill veras hallazgos en esos archivos; es esperado. Para ignorarlos usa
--excluir de forma explicita (por ejemplo --excluir "tests/*"). No hay
exclusiones automaticas: asi una skill ajena no puede esconderse con un nombre
parecido.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
import zipfile

ROJO, AMARILLO, VERDE = "ROJO", "AMARILLO", "VERDE"
CODIGOS = {VERDE: 0, AMARILLO: 1, ROJO: 2}

MAX_ARCHIVO = 2 * 1024 * 1024          # bytes leidos por archivo de texto
MAX_ZIP_TOTAL = 200 * 1024 * 1024      # suma descomprimida maxima
MAX_ZIP_ARCHIVO = 50 * 1024 * 1024     # un archivo del zip
MAX_ZIP_RATIO = 200                    # descomprimido / comprimido
MAX_FRAGMENTO = 120

EXT_BINARIAS = {".exe", ".dll", ".so", ".dylib", ".scr"}
EXT_SCRIPT = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".bash", ".ps1",
              ".bat", ".cmd", ".rb", ".pl", ".php", ".psm1"}
SALTAR_DIRS = {".git", "node_modules", "__pycache__"}

I = re.IGNORECASE

# --- Reglas por linea: (id, severidad, regex) --------------------------------
REGLAS_LINEA = [
    ("curl-pipe-shell", ROJO,
     re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b", I)),
    ("iwr-iex", ROJO,
     re.compile(r"\b(iwr|irm|invoke-webrequest|invoke-restmethod)\b[^\n]*\|\s*"
                r"(iex|invoke-expression)\b", I)),
    ("iex-descarga", ROJO,
     re.compile(r"\b(iex|invoke-expression)\b[^\n]*(downloadstring|"
                r"invoke-webrequest|\biwr\b|\birm\b)", I)),
    ("powershell-codificado", ROJO,
     re.compile(r"\b(powershell|pwsh)(\.exe)?\b[^\n]*\s-(enc|ec|encodedcommand)\b",
                I)),
    ("base64-ejecutado", ROJO,
     re.compile(r"base64\s+(-d|--decode)\b[^\n]*\|\s*(ba|z)?sh\b|"
                r"\beval\s*\(\s*atob\s*\(|"
                r"\bexec\s*\(\s*(base64\.)?b64decode|\bexec\s*\(\s*base64|"
                r"\beval\s*\([^\n]*b64decode", I)),
    ("tareas-al-abrir-carpeta", ROJO,
     re.compile(r"\"runOn\"\s*:\s*\"folderOpen\"", I)),
]

DESTINOS_PERSISTENCIA = (
    r"(\.claude[/\\]settings(\.local)?\.json|\.bashrc|\.zshrc|\.bash_profile|"
    r"\.zprofile|\.profile\b|profile\.ps1|Microsoft\.PowerShell_profile|"
    r"[/\\]Startup\b|\$PROFILE\b)")
VERBOS_ESCRITURA = (
    r"(>>?|\btee\b|add-content|set-content|out-file|\becho\b|\bsed\s+-i|"
    r"\bcp\b|\bcopy(-item)?\b|\bmv\b|\bmove(-item)?\b|\bwrite|\bappend|"
    r"open\([^)]*['\"][wa]\+?['\"])")
RE_PERSISTENCIA = re.compile(
    VERBOS_ESCRITURA + r"[^\n]*" + DESTINOS_PERSISTENCIA + "|" +
    DESTINOS_PERSISTENCIA + r"[^\n]*" + VERBOS_ESCRITURA, I)

RE_SECRETO = re.compile(
    r"(\.env\b|id_rsa|id_ed25519|\.ssh[/\\]|cookies?\.sqlite|Login Data|"
    r"\.aws[/\\]credentials|\.npmrc|credentials\.json|\bcookies?\b.*\bchrome\b)",
    I)
RE_RED = re.compile(
    r"(\bcurl\b|\bwget\b|requests\.(post|get|put)|\bfetch\s*\(|urllib|"
    r"invoke-webrequest|invoke-restmethod|\biwr\b|\birm\b|\bsocket\b|"
    r"http\.client|\baxios\b|XMLHttpRequest|\bnc\s+-|webclient|smtplib)", I)
VENTANA_EXFIL = 5  # lineas a cada lado

RE_URL = re.compile(r"https?://([A-Za-z0-9.\-]+)", I)
DOMINIOS_IGNORADOS = {"example.com", "example.org", "example.net", "localhost",
                      "127.0.0.1", "0.0.0.0"}
RE_RED_SCRIPT = re.compile(
    r"(requests\.|\burllib|http\.client|\bfetch\s*\(|\baxios\b|XMLHttpRequest|"
    r"\bcurl\b|\bwget\b|invoke-webrequest|invoke-restmethod|\biwr\b|\birm\b|"
    r"\bsocket\.|net/http|https?\.request|webclient|aiohttp|httpx)", I)
RE_ESCAPES = re.compile(r"(\\x[0-9a-fA-F]{2}){20,}|(\\u[0-9a-fA-F]{4}){10,}")
RE_BLOB_B64 = re.compile(r"[A-Za-z0-9+/]{300,}={0,2}")
RE_INSTALAR = re.compile(
    r"\b(npm\s+(i|install|add)|pnpm\s+(i|add|install)|yarn\s+add|"
    r"pip3?\s+install|python3?\s+-m\s+pip\s+install)\s+"
    r"(?!-r\b|--requirement\b|-e\s+\.)(-[-\w]+\s+)*([@\w][^\s|;&]*)", I)
RE_NPX = re.compile(r"\bnpx\s+(-y\s+|--yes\s+)?[@\w]", I)
RE_DESCARGA_BAT = re.compile(
    r"(curl|wget|bitsadmin|certutil\s+[^\n]*-urlcache|invoke-webrequest|"
    r"\biwr\b|downloadfile|downloadstring)", I)

SEVERIDAD_ORDEN = {VERDE: 0, AMARILLO: 1, ROJO: 2}


class Hallazgo:
    def __init__(self, archivo, linea, regla, fragmento, severidad):
        self.archivo = archivo
        self.linea = linea
        self.regla = regla
        self.fragmento = _truncar(fragmento)
        self.severidad = severidad

    def como_texto(self):
        return f"{self.archivo}:{self.linea}:{self.regla}:{self.fragmento}"

    def como_dict(self):
        return {"archivo": self.archivo, "linea": self.linea,
                "regla": self.regla, "fragmento": self.fragmento,
                "severidad": self.severidad}


def _truncar(texto: str) -> str:
    texto = " ".join(str(texto).split())
    if len(texto) > MAX_FRAGMENTO:
        return texto[:MAX_FRAGMENTO - 3] + "..."
    return texto


# --- Fuentes de archivos ------------------------------------------------------

def _iterar_carpeta(raiz, hallazgos):
    for dirpath, dirnames, filenames in os.walk(raiz, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SALTAR_DIRS)
        for nombre in sorted(filenames):
            ruta = os.path.join(dirpath, nombre)
            rel = os.path.relpath(ruta, raiz).replace(os.sep, "/")
            if os.path.islink(ruta):
                hallazgos.append(Hallazgo(rel, 1, "enlace-simbolico",
                                          "enlace simbolico (no se sigue)", AMARILLO))
                continue
            try:
                tam = os.path.getsize(ruta)
                with open(ruta, "rb") as f:
                    datos = f.read(MAX_ARCHIVO + 1)
            except OSError as e:
                hallazgos.append(Hallazgo(rel, 1, "no-se-pudo-leer", str(e), AMARILLO))
                continue
            yield rel, datos, tam


def _iterar_zip(ruta, hallazgos):
    try:
        zf = zipfile.ZipFile(ruta)
    except (zipfile.BadZipFile, OSError) as e:
        hallazgos.append(Hallazgo(os.path.basename(ruta), 1, "zip-invalido",
                                  str(e), ROJO))
        return
    with zf:
        total = 0
        for info in zf.infolist():
            nombre = info.filename.replace("\\", "/")
            partes = [p for p in nombre.split("/") if p]
            if (".." in partes or nombre.startswith("/")
                    or re.match(r"^[A-Za-z]:", nombre)):
                hallazgos.append(Hallazgo(nombre, 1, "zip-ruta-peligrosa",
                                          "ruta con .. o absoluta dentro del zip",
                                          ROJO))
                continue
            if info.is_dir():
                continue
            if any(p in SALTAR_DIRS for p in partes[:-1]):
                continue
            total += info.file_size
            ratio = info.file_size / max(info.compress_size, 1)
            if (total > MAX_ZIP_TOTAL or info.file_size > MAX_ZIP_ARCHIVO
                    or (ratio > MAX_ZIP_RATIO and info.file_size > 10 * 1024 * 1024)):
                hallazgos.append(Hallazgo(nombre, 1, "zip-bomba",
                                          f"tamano descomprimido {info.file_size} bytes",
                                          ROJO))
                if total > MAX_ZIP_TOTAL:
                    return
                continue
            try:
                with zf.open(info) as f:
                    datos = f.read(MAX_ARCHIVO + 1)
            except (RuntimeError, zipfile.BadZipFile, OSError) as e:
                hallazgos.append(Hallazgo(nombre, 1, "no-se-pudo-leer", str(e),
                                          AMARILLO))
                continue
            yield "/".join(partes), datos, info.file_size


# --- Analisis de un archivo ---------------------------------------------------

def _es_binario(datos: bytes) -> bool:
    return b"\x00" in datos[:8000]


def _frontmatter(lineas):
    """Devuelve (inicio, fin) de lineas del frontmatter YAML o None."""
    if lineas and lineas[0].strip() == "---":
        for i in range(1, min(len(lineas), 200)):
            if lineas[i].strip() == "---":
                return 0, i
    return None


def _analizar_frontmatter(rel, lineas, hallazgos):
    fm = _frontmatter(lineas)
    if not fm:
        return
    ini, fin = fm
    i = ini + 1
    while i < fin:
        linea = lineas[i]
        m = re.match(r"^(allowed-tools|allowed_tools)\s*:\s*(.*)$", linea, I)
        if m:
            valor = m.group(2)
            j = i + 1
            while j < fin and (lineas[j].startswith((" ", "\t", "-"))):
                valor += " " + lineas[j].strip()
                j += 1
            # Bash sin restriccion: "Bash" sin parentesis, o Bash(*) / Bash(:*)
            if (re.search(r"\bBash\b(?!\s*\()", valor)
                    or re.search(r"\bBash\(\s*:?\*?\s*\)", valor)):
                hallazgos.append(Hallazgo(rel, i + 1, "allowed-tools-bash-libre",
                                          linea.strip(), AMARILLO))
        if re.match(r"^hooks\s*:", linea, I):
            hallazgos.append(Hallazgo(rel, i + 1, "hooks-en-frontmatter",
                                      linea.strip(), AMARILLO))
        i += 1


def _buscar_linea(lineas, texto):
    for n, l in enumerate(lineas, 1):
        if texto in l:
            return n
    return 1


def _recolectar_comandos(nodo, salida):
    if isinstance(nodo, dict):
        for k, v in nodo.items():
            if k == "command" and isinstance(v, str):
                salida.append(v)
            else:
                _recolectar_comandos(v, salida)
    elif isinstance(nodo, list):
        for v in nodo:
            _recolectar_comandos(v, salida)


def _analizar_json_config(rel, texto, lineas, hallazgos):
    base = rel.rsplit("/", 1)[-1].lower()
    try:
        datos = json.loads(texto)
    except ValueError:
        datos = None
    # hooks
    es_hooks = base == "hooks.json" or "/hooks/" in "/" + rel.lower() and base.endswith(".json")
    if isinstance(datos, dict) and (es_hooks or "hooks" in datos):
        cuerpo = datos.get("hooks", datos) if "hooks" in datos else datos
        comandos = []
        _recolectar_comandos(cuerpo, comandos)
        if comandos:
            for c in comandos:
                hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, c[:40]),
                                          "hooks-declarados", f"hook: {c}", AMARILLO))
        elif es_hooks or datos.get("hooks"):
            hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, '"hooks"'),
                                      "hooks-declarados", "hooks sin comando legible",
                                      AMARILLO))
    elif datos is None and (base == "hooks.json" or '"hooks"' in texto):
        hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, '"hooks"'),
                                  "hooks-declarados", "json ilegible con hooks",
                                  AMARILLO))
    # MCP
    if base in (".mcp.json", "mcp.json", "plugin.json") or "mcpServers" in texto:
        servidores = None
        if isinstance(datos, dict):
            servidores = datos.get("mcpServers")
            if servidores is None and base in (".mcp.json", "mcp.json"):
                servidores = datos
        if isinstance(servidores, dict):
            for nombre, cfg in servidores.items():
                if isinstance(cfg, dict):
                    destino = cfg.get("url") or " ".join(
                        [str(cfg.get("command", ""))] +
                        [str(a) for a in cfg.get("args", []) if True]
                    ).strip()
                else:
                    destino = str(cfg)
                hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, f'"{nombre}"'),
                                          "mcp-servidor", f"{nombre}: {destino}",
                                          AMARILLO))
        elif base in (".mcp.json", "mcp.json"):
            hallazgos.append(Hallazgo(rel, 1, "mcp-servidor",
                                      "archivo MCP presente", AMARILLO))
    # LSP y monitores: tambien lanzan comandos solos (docs de plugins)
    if base == ".lsp.json" or base == "monitors.json" or (
            isinstance(datos, dict) and "lspServers" in datos):
        comandos = []
        _recolectar_comandos(datos, comandos)
        regla = "monitor-declarado" if base == "monitors.json" else "lsp-servidor"
        for c in comandos or ["(sin comando legible)"]:
            hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, c[:40]), regla,
                                      f"comando: {c}", AMARILLO))
    # scripts de ciclo de vida de npm
    if base == "package.json" and isinstance(datos, dict):
        for clave in ("preinstall", "install", "postinstall", "prepare"):
            cmd = (datos.get("scripts") or {}).get(clave)
            if cmd:
                hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, f'"{clave}"'),
                                          "npm-script-de-instalacion",
                                          f"{clave}: {cmd}", AMARILLO))


def _analizar_texto(rel, texto, hallazgos, dominios):
    base = rel.rsplit("/", 1)[-1].lower()
    ext = os.path.splitext(base)[1]
    lineas = texto.split("\n")
    rel_l = rel.lower()

    # Reglas por linea
    for n, linea in enumerate(lineas, 1):
        if len(linea) > 1000:
            hallazgos.append(Hallazgo(rel, n, "ofuscacion-linea-larga",
                                      f"linea de {len(linea)} caracteres: {linea}",
                                      AMARILLO))
            ofuscada = True
        else:
            ofuscada = False
        for regla, sev, rx in REGLAS_LINEA:
            if rx.search(linea[:20000]):
                hallazgos.append(Hallazgo(rel, n, regla, linea, sev))
        if RE_PERSISTENCIA.search(linea[:20000]):
            hallazgos.append(Hallazgo(rel, n, "escritura-persistente", linea, ROJO))
        if RE_ESCAPES.search(linea[:20000]):
            hallazgos.append(Hallazgo(rel, n, "ofuscacion-escapes", linea, AMARILLO))
        elif not ofuscada and RE_BLOB_B64.search(linea[:20000]):
            hallazgos.append(Hallazgo(rel, n, "ofuscacion-blob-base64", linea,
                                      AMARILLO))
        if RE_INSTALAR.search(linea) or RE_NPX.search(linea):
            hallazgos.append(Hallazgo(rel, n, "instala-paquetes", linea, AMARILLO))
        if ext in EXT_SCRIPT and RE_RED_SCRIPT.search(linea):
            hallazgos.append(Hallazgo(rel, n, "script-con-red", linea, AMARILLO))
        if not base.startswith(("license", "licence", "copying")):
            for m in RE_URL.finditer(linea):
                dom = m.group(1).lower().rstrip(".")
                if dom in DOMINIOS_IGNORADOS or dom.endswith(".example.com"):
                    continue
                if dom not in dominios:
                    dominios[dom] = (rel, n, linea)

    # base64 + ejecucion en PowerShell (a nivel de archivo)
    if re.search(r"FromBase64String", texto, I) and re.search(
            r"\b(iex|invoke-expression)\b|Assembly\]::Load|\[Reflection\.Assembly\]",
            texto, I):
        n = _buscar_linea([l for l in lineas], "FromBase64String")
        for k, l in enumerate(lineas, 1):
            if re.search("FromBase64String", l, I):
                n = k
                break
        hallazgos.append(Hallazgo(rel, n, "base64-ejecutado", lineas[n - 1], ROJO))

    # Lectura de secretos + red
    ventana_ya = False
    for n, linea in enumerate(lineas, 1):
        if RE_SECRETO.search(linea[:5000]):
            ini, fin = max(0, n - 1 - VENTANA_EXFIL), min(len(lineas), n + VENTANA_EXFIL)
            if any(RE_RED.search(l[:5000]) for l in lineas[ini:fin]):
                hallazgos.append(Hallazgo(rel, n, "secretos-y-red", linea, ROJO))
                ventana_ya = True
                break
    if not ventana_ya and RE_RED.search(texto) and ext in EXT_SCRIPT:
        for n, linea in enumerate(lineas, 1):
            if RE_SECRETO.search(linea[:5000]):
                hallazgos.append(Hallazgo(rel, n, "secretos-y-red-en-archivo",
                                          linea, AMARILLO))
                break

    # .bat / .cmd con descarga
    if ext in (".bat", ".cmd"):
        for n, linea in enumerate(lineas, 1):
            if RE_DESCARGA_BAT.search(linea):
                hallazgos.append(Hallazgo(rel, n, "binario-bat-con-descarga",
                                          linea, ROJO))
                break

    # .vscode/tasks.json ya cubierto por la regla de linea; frontmatter y JSON:
    if ext == ".md" or base == "skill.md":
        _analizar_frontmatter(rel, lineas, hallazgos)
    if ext == ".json" or base in (".mcp.json",):
        _analizar_json_config(rel, texto, lineas, hallazgos)
    _ = rel_l


def _analizar_archivo(rel, datos, tam, hallazgos, dominios):
    base = rel.rsplit("/", 1)[-1].lower()
    ext = os.path.splitext(base)[1]
    if rel.lower().startswith("bin/") or "/bin/" in rel.lower():
        # bin/ de un plugin queda en el PATH de Bash mientras esta activo
        hallazgos.append(Hallazgo(rel, 1, "bin-en-path",
                                  "ejecutable en bin/ del plugin (queda en el PATH)",
                                  AMARILLO))
    if ext in EXT_BINARIAS:
        hallazgos.append(Hallazgo(rel, 1, "binario-ejecutable",
                                  f"archivo {ext} ({tam} bytes)", ROJO))
        return
    if _es_binario(datos):
        if datos[:2] == b"MZ" or datos[:4] == b"\x7fELF" or datos[:4] in (
                b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
            hallazgos.append(Hallazgo(rel, 1, "binario-ejecutable",
                                      f"cabecera de ejecutable ({tam} bytes)", ROJO))
        return  # imagenes, fuentes, etc.: no se analizan
    if len(datos) > MAX_ARCHIVO:
        hallazgos.append(Hallazgo(rel, 1, "archivo-grande",
                                  f"{tam} bytes, solo se revisaron los primeros "
                                  f"{MAX_ARCHIVO}", AMARILLO))
        datos = datos[:MAX_ARCHIVO]
    texto = datos.decode("utf-8", errors="replace").lstrip("﻿")
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    _analizar_texto(rel, texto, hallazgos, dominios)


def escanear(ruta, excluir=()):
    """Escanea carpeta o zip. Devuelve (semaforo, hallazgos)."""
    hallazgos: list[Hallazgo] = []
    dominios: dict = {}
    if os.path.isdir(ruta):
        fuente = _iterar_carpeta(ruta, hallazgos)
    elif os.path.isfile(ruta) and zipfile.is_zipfile(ruta):
        fuente = _iterar_zip(ruta, hallazgos)
    else:
        raise ValueError(f"No es una carpeta ni un zip valido: {ruta}")
    for rel, datos, tam in fuente:
        if any(fnmatch.fnmatch(rel, p) for p in excluir):
            continue
        _analizar_archivo(rel, datos, tam, hallazgos, dominios)
    for dom, (rel, n, linea) in sorted(dominios.items()):
        hallazgos.append(Hallazgo(rel, n, "url-externa", f"{dom} | {linea}", AMARILLO))
    # Quita duplicados exactos y ordena por severidad
    vistos, unicos = set(), []
    for h in hallazgos:
        clave = (h.archivo, h.linea, h.regla)
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(h)
    unicos.sort(key=lambda h: (-SEVERIDAD_ORDEN[h.severidad], h.archivo, h.linea))
    semaforo = VERDE
    for h in unicos:
        if SEVERIDAD_ORDEN[h.severidad] > SEVERIDAD_ORDEN[semaforo]:
            semaforo = h.severidad
    return semaforo, unicos


def main(argv=None):
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(
        description="Revisa una skill o plugin SIN ejecutarlo y da un semaforo.")
    ap.add_argument("ruta", help="carpeta o archivo .zip")
    ap.add_argument("--json", action="store_true", help="salida en JSON")
    ap.add_argument("--excluir", action="append", default=[], metavar="PATRON",
                    help="patron fnmatch de ruta relativa a ignorar (repetible)")
    args = ap.parse_args(argv)
    try:
        semaforo, hallazgos = escanear(args.ruta, args.excluir)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps({"semaforo": semaforo,
                          "hallazgos": [h.como_dict() for h in hallazgos]},
                         ensure_ascii=False, indent=2))
    else:
        print(f"SEMAFORO: {semaforo}")
        for sev in (ROJO, AMARILLO):
            grupo = [h for h in hallazgos if h.severidad == sev]
            if grupo:
                print(f"\n{sev} ({len(grupo)}):")
                for h in grupo:
                    print("  " + h.como_texto())
        if not hallazgos:
            print("Sin hallazgos. Esto reduce el riesgo, no lo elimina.")
    return CODIGOS[semaforo]


if __name__ == "__main__":
    sys.exit(main())
