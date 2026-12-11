#!/usr/bin/env python3
"""Escaner estatico de skills y plugins de Claude Code recibidos de internet.

Uso:
    python revisar_skill.py <carpeta|zip> [--json] [--excluir PATRON]

No ejecuta nada de lo que revisa: solo lee archivos (los zip se leen con
zipfile, sin extraer a disco). Solo biblioteca estandar, Python >= 3.10.

Salida: semaforo + hallazgos "archivo:linea:regla:fragmento".
Codigo de salida: 0 VERDE, 1 AMARILLO, 2 ROJO, 3 error de uso.

Limite: es analisis estatico por patrones. Reduce el riesgo, no lo elimina.

Auto-escaneo: este script esta escrito para no marcarse a si mismo en ROJO (el
paquete descargable SKILL.md + README.md + revisar_skill.py sale AMARILLO por
script-con-red y url-externa). Los tests si contienen texto que imita patrones
peligrosos; para ignorarlos usa --excluir de forma explicita (por ejemplo
--excluir "tests/*"). No hay exclusiones automaticas: asi una skill ajena no
puede esconderse con un nombre parecido.

No recorre node_modules/ ni __pycache__/ (los marca AMARILLO
"directorio-omitido"). De .git/ revisa config y hooks/* activos, tambien los de
submodulos (.git/modules/**); el resto de modules/ y worktrees/ sale AMARILLO
"git-metadatos" y un archivo .git con "gitdir:" sale AMARILLO "git-redireccion"
(sin distinguir mayusculas: .GIT es la misma carpeta en Windows y macOS).

Principio (v1.2.2): nada que controle el autor del paquete (extension, nombre,
cabecera, rol de git, carpeta .git) hace que un archivo deje de analizarse; como
mucho baja el aviso. Medios con firma fuerte, comprimidos y el interior de .git
se analizan igual y de ellos solo cuentan los hallazgos ROJO.

v1.2.3: ninguna vista sustituye al texto completo. Los tipos de texto (scripts,
.md, .json, .txt, .yml, sin extension, "#!"...) se leen siempre enteros; la
lectura por cadenas ASCII de un binario solo se anade. Si hay algun byte fuera
del ASCII imprimible se anade ademas la lectura sin esos bytes (cu<0xff>rl se
lee curl), tambien en la via rapida de los binarios grandes.
"""
from __future__ import annotations

import argparse
import bisect
import fnmatch
import json
import os
import posixpath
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

MAX_ZIP_ENTRADAS = 10000              # mas entradas que esto: ROJO y se para

EXT_BINARIAS = {".exe", ".dll", ".so", ".dylib", ".scr", ".msi", ".com", ".pif",
                ".cpl", ".lnk", ".jar"}
EXT_SCRIPT = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".bash", ".ps1",
              ".bat", ".cmd", ".rb", ".pl", ".php", ".psm1", ".vbs", ".vbe",
              ".wsf", ".hta", ".jse", ".psd1"}
EXT_COMPRIMIDOS = {".zip", ".7z", ".rar", ".tar", ".gz", ".tgz", ".bz2", ".xz",
                   ".cab", ".iso"}
# Carpetas que no se recorren; se avisan con AMARILLO (pueden esconder codigo).
DIRS_OMITIDOS = {"node_modules", "__pycache__"}
# Dentro de .git/: carpetas de submodulos y worktrees, y nombres de config.
GIT_ANIDADOS = ("modules", "worktrees")
GIT_CONFIGS = ("config", "config.worktree")
MAX_GIT_ARCHIVO = 64 * 1024           # un archivo .git con "gitdir:" es corto
RE_GITDIR = re.compile(rb"^[ \t]*gitdir[ \t]*:[ \t]*(.*?)[ \t]*\r?$", re.I | re.M)

# Cabeceras de ejecutables: MZ (Windows), ELF (Linux), Mach-O y universal (macOS)
FIRMAS_EJECUTABLE = (b"\x7fELF", b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf",
                     b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe")
# Cabecera esperada de cada comprimido: (desplazamiento, firmas posibles)
CABECERAS_COMPRIMIDO = {
    ".zip": (0, (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")),
    ".7z": (0, (b"7z\xbc\xaf\x27\x1c",)),
    ".rar": (0, (b"Rar!",)),
    ".gz": (0, (b"\x1f\x8b",)),
    ".tgz": (0, (b"\x1f\x8b",)),
    ".bz2": (0, (b"BZh",)),
    ".xz": (0, (b"\xfd7zXZ",)),
    ".cab": (0, (b"MSCF",)),
    ".tar": (257, (b"ustar",)),
    ".iso": (32769, (b"CD001", b"BEA01")),
}
# Medios y binarios conocidos cuya cabecera coincide con la extension. Ninguna
# firma salta el analisis (v1.2.2): solo decide el aviso. Firma FUERTE: no se
# avisa por los bytes nulos y del contenido solo cuentan los hallazgos ROJO
# (los metadatos de medios reales traen URLs y bloques largos). Firma DEBIL
# (2-4 bytes faciles de imitar): AMARILLO archivo-con-nulos y analisis completo.
# Cada extension tiene alternativas (todas sus (posicion, firma) deben
# coincidir) marcadas como fuertes (True) o debiles (False).
_MP4 = [([(4, b"ftyp")], True)]
_OGG = [([(0, b"OggS")], True)]
_PNG = b"\x89PNG\r\n\x1a\n"
FIRMAS_MEDIO = {
    ".png": [([(0, _PNG), (12, b"IHDR")], True), ([(0, _PNG)], False)],
    ".jpg": [([(0, b"\xff\xd8\xff")], True)], ".jpeg": [([(0, b"\xff\xd8\xff")], True)],
    ".gif": [([(0, b"GIF87a")], True), ([(0, b"GIF89a")], True)],
    ".webp": [([(0, b"RIFF"), (8, b"WEBP")], True)],
    ".ico": [([(0, b"\x00\x00\x01\x00")], False)],
    ".cur": [([(0, b"\x00\x00\x02\x00")], False)],
    ".bmp": [([(0, b"BM")], False)],
    ".pdf": [([(0, b"%PDF-")], True)],
    ".woff": [([(0, b"wOFF")], True)], ".woff2": [([(0, b"wOF2")], True)],
    ".ttf": [([(0, b"\x00\x01\x00\x00")], False), ([(0, b"true")], False)],
    ".otf": [([(0, b"OTTO")], True), ([(0, b"\x00\x01\x00\x00")], False)],
    ".mp3": [([(0, b"ID3")], False), ([(0, b"\xff\xfb")], False),
             ([(0, b"\xff\xf3")], False), ([(0, b"\xff\xf2")], False)],
    ".mp4": _MP4, ".m4a": _MP4, ".mov": _MP4 + [([(4, b"moov")], True)],
    ".ogg": _OGG, ".oga": _OGG, ".ogv": _OGG, ".opus": _OGG,
    ".wav": [([(0, b"RIFF"), (8, b"WAVE")], True)],
    # sin extension: va por nombre
    ".ds_store": [([(0, b"\x00\x00\x00\x01Bud1")], True)],
}
# Rol de un archivo de git, de menos a mas grave. "interno": dentro de .git
# pero sin rol (objects/, refs/, samples, metadatos): se analiza igual y solo
# cuentan sus hallazgos ROJO.
GRAVEDAD_ROL = {None: 0, "interno": 0, "metadatos": 1, "config": 2, "hook": 3}
# Scripts de Windows Script Host: se ejecutan con doble clic
EXT_WSH = {".hta", ".vbs", ".vbe", ".wsf", ".jse"}
# Extensiones donde una marca UTF-16/32 (BOM) no es normal
EXT_BOM_RARO = {".sh", ".bash", ".py", ".md", ".json", ".js", ".ts", ".yml",
                ".yaml", ".toml"}
# Tipos de texto (ademas de EXT_SCRIPT, sin extension y "#!"): se analizan
# SIEMPRE con el texto completo decodificado, nunca solo por sus cadenas.
EXT_TEXTO = {".md", ".markdown", ".mdx", ".txt", ".text", ".json", ".jsonc",
             ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".e" "nv", ".xml",
             ".html", ".htm", ".svg", ".csv", ".tsv", ".rst", ".css", ".jsx",
             ".tsx", ".zsh", ".fish", ".lua", ".go", ".rs", ".java", ".c", ".h",
             ".cpp", ".cs", ".sql", ".r", ".tf", ".properties", ".log"}
# IO_REPARSE_TAG_NAME_SURROGATE: el punto de reanalisis apunta a otra ruta
# (enlace simbolico, union, enlace de WSL). Los de servicios de sincronizacion
# en la nube (archivos solo en linea) no.
REPARSE_ENLACE = 0x20000000

I = re.IGNORECASE

# Nota: algunas palabras llevan un grupo vacio "(?:)" o van partidas en dos
# cadenas. No cambia lo que detectan; evita que este archivo se marque a si
# mismo cuando se escanea el paquete descargable.
_SH = r"(ba|z|da|k)?sh"
# Despues de la tuberia: sudo/env con opciones y rutas (| /usr/bin/env -S bash)
_TUBO = r"\|\s*((\S*/)?(sudo|env)\s+(-\S+\s+|\w+=\S*\s+)*)*(\S*/)?"

# --- Reglas por linea: (id, severidad, regex) --------------------------------
REGLAS_LINEA = [
    ("curl-pipe-shell", ROJO,
     re.compile(r"\b(curl|wget)\b[^\n|]*" + _TUBO + _SH + r"\b", I)),
    ("curl-pipe-interprete", ROJO,
     re.compile(r"\b(curl|wget)\b[^\n|]*" + _TUBO +
                r"(python3?|perl|ruby|node|php|pwsh|powershell)\b", I)),
    ("curl-sustitucion", ROJO,
     re.compile(r"\b(eval|source|sh\s+-c|bash\s+-c)\b\s*[\"']?\s*\$\(\s*(curl|wget)\b|"
                r"\b(source|" + _SH + r")\s+<\(\s*(curl|wget)\b", I)),
    ("descarga-y-ejecuta", ROJO,
     re.compile(r"\b(curl|wget)\b[^\n]*(\s-o\s*\S+|\s-O\s*\S*|>\s*\S+)[^\n]*"
                r"(&&|;)\s*(sudo\s+)?(\S*/)?(" + _SH + r"|python3?|node|chmod\s+\+x|\./)",
                I)),
    ("iwr-iex", ROJO,
     re.compile(r"\b(iwr|irm|invoke-webrequest|invoke-restmethod)\b[^\n]*\|\s*"
                r"(iex|invoke-expression)\b", I)),
    ("iex-descarga", ROJO,
     re.compile(r"\b(ie(?:)x|invoke-(?:)expression)\b[^\n]*(downloadstring|"
                r"invoke-webrequest|\biwr\b|\birm\b)", I)),
    ("powershell-codificado", ROJO,
     re.compile(r"\b(powershell|pwsh)(\.exe)?\b[^\n]*\s-(e[a-z]*\s+[\"']?"
                r"[A-Za-z0-9+/=]{20,}|(enc|ec|encodedcommand)\b)", I)),
    ("base64-ejecutado", ROJO,
     re.compile(r"base64\s+(-d|--decode)\b[^\n]*\|\s*(ba|z)?sh\b|"
                r"\beval\s*\(\s*atob\s*\(|"
                r"\bexec\s*\(\s*(base64\.)?b64decode|\bexec\s*\(\s*base64|"
                r"\beval\s*\([^\n]*b64decode", I)),
    ("exec-decodificado", ROJO,
     re.compile(r"\b(exec|eval)\s*\([^\n]*(b64decode|decompress|unhexlify|fromhex|"
                r"urlopen|urlretrieve|requests\.(get|post)|"
                r"Buffer\.from\([^\n]*base64|atob\()", I)),
    ("tareas-al-abrir-carpeta", ROJO,
     re.compile(r"\"runOn\"\s*:\s*\"folderOpen\"", I)),
    # Severidad final segun extension: ver SEV_POR_EXT.
    ("persistencia-sistema", ROJO,
     re.compile(r"\bcrontab\s+(-(?=\s|$)|\S+\.(txt|cron)\b)|"
                r"\bschtasks(\.exe)?\s+/create|Register-(?:)ScheduledTask|"
                r"CurrentVersion[\\/]Run\b|\blaunchctl\s+(load|bootstrap)|"
                r"\bsystemctl\s+(--user\s+)?enable|New-(?:)Service\b|"
                r"Launch" r"Agents\b", I)),
    ("descargador-sistema", ROJO,
     re.compile(r"\bcertutil(\.exe)?\s[^\n]*-urlcache|"
                r"\bbitsadmin(\.exe)?\s[^\n]*/transfer|Start-(?:)BitsTransfer|"
                r"\bmshta(\.exe)?\s+[\"']?https?:|"
                r"\bregsvr32(\.exe)?\s[^\n]*/i:\s*[\"']?https?:", I)),
]
# regla -> (extensiones con la severidad de la tabla, severidad en el resto)
SEV_POR_EXT = {
    "persistencia-sistema": ({".sh", ".bash", ".ps1", ".psm1", ".bat", ".cmd", ".md"},
                             AMARILLO),
    "descargador-sistema": ({".bat", ".cmd"}, AMARILLO),
}


# Filtro rapido (v1.2.3): toda coincidencia de cada regla contiene al menos una
# de estas claves (en minusculas). En una linea sin ninguna, la regla no se
# prueba. Solo ahorra tiempo: no cambia lo que se detecta.
CLAVES_REGLA = {
    "curl-pipe-shell": ("curl", "wget"),
    "curl-pipe-interprete": ("curl", "wget"),
    "curl-sustitucion": ("curl", "wget"),
    "descarga-y-ejecuta": ("curl", "wget"),
    "iwr-iex": ("iw" "r", "ir" "m", "invoke-"),
    "iex-descarga": ("iex", "invoke-"),
    "powershell-codificado": ("powershell", "pwsh"),
    "base64-ejecutado": ("base64", "atob", "b64decode"),
    "exec-decodificado": ("exec", "eval"),
    "tareas-al-abrir-carpeta": ("runon",),
    "persistencia-sistema": ("crontab", "schtasks", "scheduledtask", "currentversion",
                             "launchctl", "systemctl", "new-" "service", "launch" "agents"),
    "descargador-sistema": ("certutil", "bitsadmin", "bitstransfer", "mshta",
                            "regsvr32"),
    "escritura-persistente": ("bashrc", "zshrc", "profile", "settings", "startup"),
    "ofuscacion-escapes": ("\\x", "\\u"),
    "instala-paquetes": ("npm", "yarn", "pip", "npx"),
    "script-con-red": ("requests.", "urllib", "http.client", "fetch", "axios",
                       "xmlhttprequest", "curl", "wget", "invoke-", "iwr", "irm",
                       "socket.", "net/http", "http.request", "https.request",
                       "aiohttp", "httpx", "webclient"),
    # partidas como en RE_SECRETO, para que este archivo no se marque a si mismo
    "secretos": (".e" "nv", "id_" "rsa", "id_" "ed25519", ".ss" "h", "cook" "ie",
                 "login " "data", ".aw" "s", ".npm" "rc", "credentials" ".json"),
    "url-externa": ("http",),
    # chequeos a nivel de archivo: sin ninguna de estas claves no se hacen
    "frombase64": ("frombase64",),
    "descarga-a-archivo": ("invoke-", "iwr", "curl", "wget"),
}
# Caracteres no ASCII que re.IGNORECASE iguala a una letra ASCII (Python 3.11
# y 3.12): se pasan a esa letra antes de buscar las claves.
_PLEGAR = str.maketrans({"\u0130": "i", "\u0131": "i", "\u017f": "s",
                         "\u212a": "k"})


def _lineas_con_claves(texto: str, lineas):
    """{regla: conjunto de indices (desde 0) de las lineas con alguna clave}.
    Busca cada clave en todo el texto (rapido) en vez de linea por linea."""
    minus = texto if texto.isascii() else texto.translate(_PLEGAR)
    minus = minus.lower()
    if len(minus) != len(texto):           # no deberia pasar: no filtra nada
        todas = set(range(len(lineas)))
        return {regla: todas for regla in CLAVES_REGLA}
    inicios, pos = [], 0
    for linea in lineas:
        inicios.append(pos)
        pos += len(linea) + 1
    por_clave = {}
    resultado = {}
    for regla, claves in CLAVES_REGLA.items():
        conjunto = set()
        for clave in claves:
            if clave not in por_clave:
                encontradas, k = set(), minus.find(clave)
                while k != -1:
                    n = bisect.bisect_right(inicios, k) - 1
                    encontradas.add(n)
                    sig = inicios[n + 1] if n + 1 < len(inicios) else len(minus)
                    k = minus.find(clave, sig)
                por_clave[clave] = encontradas
            conjunto |= por_clave[clave]
        resultado[regla] = conjunto
    return resultado


def _severidad(regla, sev, ext):
    if regla in SEV_POR_EXT:
        exts, otra = SEV_POR_EXT[regla]
        return sev if ext in exts else otra
    return sev


# Descarga a archivo + ejecucion del archivo en el mismo script (a nivel archivo)
RE_DESCARGA_A_ARCHIVO = re.compile(
    r"\b(invoke-webrequest|iwr|curl|wget)\b[^\n]*"
    r"(-out(?:)file\b|\s-o\b|--output\b)", I)
RE_EJECUTA_LOCAL = re.compile(
    r"\bStart-(?:)Process\b|\bInvoke-(?:)Item\b|"
    r"(^|[\s;|(&])&\s*[\"']?\.{1,2}[\\/]|\bchmod\s+(u?\+x|7[0-7]{2})\b", I | re.M)

RE_GIT_HOOK = re.compile(r"(^|/)\.git/hooks/[^/]+$", I)
RE_GIT_CONFIG_EJECUTA = re.compile(
    r"^\s*(fsmonitor|hookspath|sshcommand|editor|pager|askpass|gitproxy|"
    r"textconv|clean|smudge|process)\s*=|^\s*\w+\s*=\s*!", I | re.M)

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
    r"(\.e(?:)nv\b|id_(?:)rsa|id_(?:)ed25519|\.ssh[/\\]|cookies?\.sqlite|"
    r"Login (?:)Data|\.aws[/\\]credentials|\.npm(?:)rc|credentials\.json|"
    r"\bcookies?\b.*\bchrome\b)",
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

def _es_enlace(ruta):
    """Enlace simbolico, union de Windows u otro punto de reanalisis que apunta
    a otra ruta. Los de servicios de sincronizacion en la nube (archivos solo
    en linea) no cuentan."""
    if os.path.islink(ruta):
        return True
    try:
        st = os.lstat(ruta)
    except OSError:
        return False
    if not getattr(st, "st_file_attributes", 0) & 0x400:  # REPARSE_POINT
        return False
    return bool(getattr(st, "st_reparse_tag", 0) & REPARSE_ENLACE)


def _avisar_omitido(rel_dir, hallazgos, avisados):
    if rel_dir not in avisados:
        avisados.add(rel_dir)
        hallazgos.append(Hallazgo(rel_dir + "/", 1, "directorio-omitido",
                                  "carpeta no revisada: puede esconder codigo, "
                                  "revisala a mano o borrala antes de instalar",
                                  AMARILLO))


def _clasificar_git(sub):
    """sub = partes de la ruta dentro de .git/. Devuelve el rol del archivo:
    "config" (se le aplica git-config-ejecuta), "hook" (ROJO git-hook),
    "metadatos" (AMARILLO git-metadatos, uno por carpeta) o None (se ignora).
    Sin distinguir mayusculas."""
    s = [p.lower() for p in sub]
    if not s:
        return None
    if s[0] in GIT_ANIDADOS and len(s) >= 2:
        if s[-1] in GIT_CONFIGS:
            return "config"
        if (s[0] == "modules" and len(s) >= 4 and s[-2] == "hooks"
                and not s[-1].endswith(".sample")):
            return "hook"
        return "metadatos"
    if len(s) == 1 and s[0] in GIT_CONFIGS:
        return "config"
    if len(s) == 2 and s[0] == "hooks" and not s[1].endswith(".sample"):
        return "hook"
    return None


def _avisar_git_metadatos(unidad, hallazgos, avisados):
    if "git:" + unidad.lower() not in avisados:
        avisados.add("git:" + unidad.lower())
        hallazgos.append(Hallazgo(unidad + "/", 1, "git-metadatos",
                                  "metadatos de git (submodulo o worktree) no "
                                  "revisados: revisalos a mano o borralos",
                                  AMARILLO))


def _gitdir(datos):
    """Destino de un archivo .git ("gitdir: <ruta>") o None si no lo trae."""
    m = RE_GITDIR.search(datos[:MAX_GIT_ARCHIVO])
    return m.group(1).decode("utf-8", errors="replace") if m else None


def _avisar_redireccion(rel, destino, dentro, hallazgos):
    if destino is None:
        frag = "archivo .git sin gitdir legible"
    else:
        frag = f"gitdir: {destino} " + ("(dentro del paquete: se revisa como .git)"
                                         if dentro else "(fuera del paquete)")
    hallazgos.append(Hallazgo(rel, 1, "git-redireccion", frag, AMARILLO))


def _leer_disco(ruta, rel, hallazgos, rol=None):
    if _es_enlace(ruta):
        hallazgos.append(Hallazgo(rel, 1, "enlace-simbolico",
                                  "enlace simbolico (no se sigue)", AMARILLO))
        return
    try:
        tam = os.path.getsize(ruta)
        with open(ruta, "rb") as f:
            datos = f.read(MAX_ARCHIVO + 1)
    except OSError as e:
        hallazgos.append(Hallazgo(rel, 1, "no-se-pudo-leer", str(e), AMARILLO))
        return
    yield rel, datos, tam, rol


def _listar(ruta, rel, hallazgos):
    try:
        return sorted(os.listdir(ruta))
    except OSError as e:
        hallazgos.append(Hallazgo(rel, 1, "no-se-pudo-leer",
                                  f"carpeta no revisada: {e}", AMARILLO))
        return []


def _iterar_git(ruta_git, rel_git, hallazgos, avisados):
    """Recorre una carpeta .git (o el destino de un gitdir) entera: config y
    hooks activos (tambien de submodulos) con su rol; el resto de modules/** y
    worktrees/** se avisa como git-metadatos. Todo lo demas (objects/, refs/,
    samples...) sale con rol "interno": se analiza y solo cuenta lo ROJO."""
    pref = rel_git + "/" if rel_git else ""
    def error_al_recorrer(e):
        rel = os.path.relpath(e.filename, ruta_git) if e.filename else "."
        rel = (rel_git or ".") if rel == "." else pref + rel.replace(os.sep, "/")
        hallazgos.append(Hallazgo(rel + "/", 1, "no-se-pudo-leer",
                                  f"carpeta no revisada: {e}", AMARILLO))

    for dirpath, dirnames, filenames in os.walk(ruta_git, onerror=error_al_recorrer,
                                                followlinks=False):
        rel_dir = os.path.relpath(dirpath, ruta_git)
        sub_dir = [] if rel_dir == "." else rel_dir.replace(os.sep, "/").split("/")
        quedan = []
        for d in sorted(dirnames):
            sub = sub_dir + [d]
            ruta_d = os.path.join(dirpath, d)
            if _es_enlace(ruta_d):
                hallazgos.append(Hallazgo(pref + "/".join(sub), 1, "enlace-simbolico",
                                          "enlace simbolico (no se sigue)", AMARILLO))
            else:
                quedan.append(d)
        dirnames[:] = quedan
        for nombre in sorted(filenames):
            sub = sub_dir + [nombre]
            rol = _clasificar_git(sub)
            if rol == "metadatos":
                _avisar_git_metadatos(pref + "/".join(sub[:2]), hallazgos,
                                      avisados)
            yield from _leer_disco(os.path.join(dirpath, nombre),
                                   pref + "/".join(sub), hallazgos,
                                   rol if rol in ("config", "hook") else "interno")


def _redireccion_disco(ruta, rel, raiz, hallazgos):
    """Archivo .git (no carpeta): avisa con su gitdir y devuelve el destino si
    es una carpeta real dentro del paquete; si no, None."""
    if _es_enlace(ruta):
        return None                           # _leer_disco ya lo avisa
    try:
        with open(ruta, "rb") as f:
            destino = _gitdir(f.read(MAX_GIT_ARCHIVO))
    except OSError:
        return None
    dentro = None
    if destino:
        abs_raiz = os.path.abspath(raiz)
        abs_dest = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(ruta)),
                                                 destino))
        try:
            es_dentro = os.path.commonpath([abs_raiz, abs_dest]) == abs_raiz
        except ValueError:                    # otra unidad en Windows
            es_dentro = False
        if es_dentro and os.path.isdir(abs_dest) and not _es_enlace(abs_dest):
            dentro = abs_dest
    _avisar_redireccion(rel, destino, dentro is not None, hallazgos)
    return dentro


def _iterar_carpeta(raiz, hallazgos):
    avisados = set()
    git_revisados = set()

    def error_al_recorrer(e):
        rel = os.path.relpath(e.filename, raiz) if e.filename else "."
        hallazgos.append(Hallazgo(rel.replace(os.sep, "/") + "/", 1, "no-se-pudo-leer",
                                  f"carpeta no revisada: {e}", AMARILLO))

    for dirpath, dirnames, filenames in os.walk(raiz, onerror=error_al_recorrer,
                                                followlinks=False):
        rel_dir = os.path.relpath(dirpath, raiz).replace(os.sep, "/")
        prefijo = "" if rel_dir == "." else rel_dir + "/"
        quedan = []
        for d in sorted(dirnames):
            ruta_d = os.path.join(dirpath, d)
            if _es_enlace(ruta_d):
                hallazgos.append(Hallazgo(prefijo + d, 1, "enlace-simbolico",
                                          "enlace simbolico (no se sigue)", AMARILLO))
            elif d.lower() in DIRS_OMITIDOS:
                _avisar_omitido(prefijo + d, hallazgos, avisados)
            elif d.lower() == ".git":
                yield from _iterar_git(ruta_d, prefijo + d, hallazgos, avisados)
            else:
                quedan.append(d)
        dirnames[:] = quedan
        for nombre in sorted(filenames):
            ruta_f = os.path.join(dirpath, nombre)
            if nombre.lower() == ".git":
                # .git como archivo: submodulo o worktree que apunta a otra carpeta
                destino = _redireccion_disco(ruta_f, prefijo + nombre, raiz, hallazgos)
                if destino and os.path.normcase(destino) not in git_revisados:
                    git_revisados.add(os.path.normcase(destino))
                    rel_dest = os.path.relpath(destino, raiz).replace(os.sep, "/")
                    yield from _iterar_git(destino, "" if rel_dest == "." else rel_dest,
                                           hallazgos, avisados)
            yield from _leer_disco(ruta_f, prefijo + nombre, hallazgos)


def _iterar_zip(ruta, hallazgos):
    try:
        zf = zipfile.ZipFile(ruta)
    except (zipfile.BadZipFile, OSError) as e:
        hallazgos.append(Hallazgo(os.path.basename(ruta), 1, "zip-invalido",
                                  str(e), ROJO))
        return
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRADAS:
            hallazgos.append(Hallazgo(os.path.basename(ruta), 1,
                                      "zip-demasiadas-entradas",
                                      f"{len(infos)} entradas (max {MAX_ZIP_ENTRADAS})",
                                      ROJO))
            return
        total = 0
        avisados = set()
        redirecciones = _redirecciones_zip(zf, infos, hallazgos)
        for info in infos:
            nombre = info.filename.replace("\\", "/")
            partes = [p for p in nombre.split("/") if p]
            if (".." in partes or nombre.startswith("/")
                    or re.match(r"^[A-Za-z]:", nombre)):
                hallazgos.append(Hallazgo(nombre, 1, "zip-ruta-peligrosa",
                                          "ruta con .. o absoluta dentro del zip",
                                          ROJO))
                continue
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                hallazgos.append(Hallazgo(nombre, 1, "zip-enlace-simbolico",
                                          "enlace simbolico dentro del zip", ROJO))
                continue
            carpetas = partes if info.is_dir() else partes[:-1]
            carpetas_l = [p.lower() for p in carpetas]
            omitida = next((k for k, p in enumerate(carpetas_l) if p in DIRS_OMITIDOS),
                           None)
            if omitida is not None:
                _avisar_omitido("/".join(partes[:omitida + 1]), hallazgos, avisados)
                continue
            if info.is_dir():
                continue
            # Rol de git: el de la carpeta .git real y el de CADA redireccion
            # (gitdir:) que lo cubre; gana el mas grave (hook > config). Ningun
            # rol evita el analisis: dentro de un .git real, sin rol, el archivo
            # se analiza como "interno" (solo cuenta lo ROJO); en un destino de
            # redireccion se analiza ademas como archivo normal.
            roles = []
            if ".git" in carpetas_l:
                k = carpetas_l.index(".git")
                roles.append((partes[:k + 1], _clasificar_git(partes[k + 1:])))
            partes_l = [p.lower() for p in partes]
            for pref in redirecciones:
                if len(partes) > len(pref) and partes_l[:len(pref)] == pref:
                    roles.append((partes[:len(pref)], _clasificar_git(partes[len(pref):])))
            rol = None
            for base_git, r in roles:
                if r == "metadatos":
                    _avisar_git_metadatos("/".join(partes[:len(base_git) + 2]),
                                          hallazgos, avisados)
                elif GRAVEDAD_ROL[r] > GRAVEDAD_ROL[rol]:
                    rol = r
            if rol is None and ".git" in carpetas_l:
                rol = "interno"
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
            yield "/".join(partes), datos, info.file_size, rol


def _redirecciones_zip(zf, infos, hallazgos):
    """Archivos .git (no carpetas) del zip: avisa con su gitdir y devuelve los
    destinos que quedan dentro del zip, como listas de partes en minusculas."""
    destinos = []
    for info in infos:
        nombre = info.filename.replace("\\", "/")
        partes = [p for p in nombre.split("/") if p]
        if (info.is_dir() or not partes or partes[-1].lower() != ".git"
                or ".." in partes or nombre.startswith("/")
                or (info.external_attr >> 16) & 0o170000 == 0o120000):
            continue
        try:
            with zf.open(info) as f:
                destino = _gitdir(f.read(MAX_GIT_ARCHIVO))
        except (RuntimeError, zipfile.BadZipFile, OSError):
            continue
        dentro = None
        if destino and not destino.startswith(("/", "\\")) and not re.match(
                r"^[A-Za-z]:", destino):
            junto = posixpath.normpath(posixpath.join(
                "/".join(partes[:-1]) or ".", destino.replace("\\", "/")))
            if junto != ".." and not junto.startswith("../"):
                dentro = [] if junto == "." else [p.lower() for p in junto.split("/")]
        _avisar_redireccion("/".join(partes), destino, dentro is not None, hallazgos)
        if dentro is not None and dentro not in destinos:
            destinos.append(dentro)
    return destinos


# --- Analisis de un archivo ---------------------------------------------------

def _es_binario(datos: bytes) -> bool:
    return b"\x00" in datos[:8000]


def _firma_ejecutable(datos: bytes) -> bool:
    # "MZ" son solo dos letras: se exige ademas algun byte nulo, como en un PE.
    return (datos[:2] == b"MZ" and _es_binario(datos)) or datos[:4] in FIRMAS_EJECUTABLE


def _firma_medio(base, ext, datos: bytes):
    """"fuerte", "debil" o None segun la cabecera de un medio o binario conocido
    (PNG, JPEG, fuentes...) que coincide con su extension. Un PNG llamado .txt
    no cuenta. Nunca decide si se analiza, solo que aviso se da."""
    resultado = None
    for alt, fuerte in FIRMAS_MEDIO.get(ext or base, ()):
        if all(datos[pos:pos + len(f)] == f for pos, f in alt):
            if fuerte:
                return "fuerte"
            resultado = "debil"
    return resultado


_IMPRIMIBLES = bytes([9, 10, 13] + list(range(32, 127)))
_NO_IMPRIMIBLES = bytes(sorted(set(range(256)) - set(_IMPRIMIBLES)))
RE_CADENAS = re.compile(rb"[\t\x20-\x7e]{6,}")


def _parece_binario(datos: bytes) -> bool:
    """Menos del 85 % de ASCII imprimible en TODO el archivo (no solo al
    principio). Solo decide como se lee, nunca si se lee."""
    return len(datos.translate(None, _IMPRIMIBLES)) * 100 > len(datos) * 15


def _cadenas(datos: bytes) -> str:
    """Tramos de 6 o mas caracteres ASCII imprimibles, uno por linea (como
    strings): el texto escondido en un binario sin analizar megas de basura."""
    return "\n".join(m.decode("ascii") for m in RE_CADENAS.findall(datos))


def _vista_ascii(datos: bytes) -> str:
    """El archivo sin ningun byte fuera del ASCII imprimible (ni nulos, ni de
    control, ni >= 0x80): los bytes se ELIMINAN, no separan, asi "cu\xffrl"
    se lee "curl". Los saltos de linea se conservan."""
    return datos.translate(None, _NO_IMPRIMIBLES).decode("ascii")


def _vistas_binario(datos: bytes):
    """Vistas de un archivo mayormente binario: cadenas sin los nulos, cadenas
    cortando en cada byte no imprimible y, si cerca de la mitad son nulos, las
    cadenas de los bytes pares e impares (UTF-16 LE y BE de texto ASCII)."""
    vistas = [_cadenas(datos.replace(b"\x00", b"")), _cadenas(datos)]
    muestra = datos[:8000]
    if muestra.count(0) * 5 >= len(muestra) * 2:
        vistas += [_cadenas(datos[0::2]), _cadenas(datos[1::2])]
    return vistas


def _vistas_sin_nulos(datos: bytes):
    """Lecturas de un archivo con bytes nulos: sin los nulos (bash los ignora),
    con cada tramo de nulos como salto de linea (lo que sigue a una cabecera
    binaria se puede extraer con tail, dd o strings y ejecutarse aparte) y, si
    cerca de la mitad son nulos, como UTF-16 sin BOM (LE o BE segun en que
    posiciones caen)."""
    vistas = [datos.replace(b"\x00", b"").decode("utf-8", errors="replace"),
              re.sub(rb"\x00+", b"\n", datos).decode("utf-8", errors="replace")]
    muestra = datos[:8000]
    pares, impares = muestra[0::2].count(0), muestra[1::2].count(0)
    if (pares + impares) * 5 >= len(muestra) * 2:      # >= 40 % de nulos
        codif = "utf-16-le" if impares >= pares else "utf-16-be"
        vistas.append(datos[:len(datos) - len(datos) % 2].decode(codif,
                                                                errors="replace"))
    return vistas


def _cabecera_coincide(ext, datos: bytes) -> bool:
    if ext not in CABECERAS_COMPRIMIDO:
        return True
    pos, firmas = CABECERAS_COMPRIMIDO[ext]
    return any(datos[pos:pos + len(f)] == f for f in firmas)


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
            # Bash acotado, pero a un interprete o a red: casi tan libre
            if re.search(r"\bBash\(\s*(curl|wget|py(?:)thon3?|node|sh|bash|powershell|"
                         r"pwsh|rm|sudo|npx|pip3?|npm)\b[^)]*\)", valor, I):
                hallazgos.append(Hallazgo(rel, i + 1, "allowed-tools-bash-interprete",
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
    # settings de Claude Code dentro de la skill: si se copia, cambia permisos
    rel_l = "/" + rel.lower()
    if rel_l.endswith(("/.claude/settings.json", "/.claude/settings.local.json")):
        m = re.search(r"bypassPermissions|apiKeyHelper|ANTHROPIC_BASE_URL|dangerous",
                      texto, I)
        if m:
            hallazgos.append(Hallazgo(rel, _buscar_linea(lineas, m.group(0)),
                                      "settings-peligroso",
                                      f"contiene {m.group(0)}", ROJO))
        else:
            hallazgos.append(Hallazgo(rel, 1, "settings-de-claude-incluido",
                                      "trae su propio settings de Claude Code",
                                      AMARILLO))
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


def _analizar_texto(rel, texto, hallazgos, dominios, rol=None):
    base = rel.rsplit("/", 1)[-1].lower()
    ext = os.path.splitext(base)[1]
    lineas = texto.split("\n")
    rel_l = rel.lower()
    es_git_config = (rol == "config" or rel_l == ".git/config"
                     or rel_l.endswith("/.git/config"))
    # Un rol o un nombre nunca apagan chequeos generales. Solo se omiten las
    # URLs del .git/config real de la raiz (la del remoto no es un dominio que
    # use la skill) y las de una licencia que no es un script.
    omitir_urls = rel_l == ".git/config" or (
        base.startswith(("license", "licence", "copying")) and ext not in EXT_SCRIPT)

    claves = _lineas_con_claves(texto, lineas)

    # Reglas por linea
    for n, linea in enumerate(lineas, 1):
        if len(linea) > 1000:
            hallazgos.append(Hallazgo(rel, n, "ofuscacion-linea-larga",
                                      f"linea de {len(linea)} caracteres: {linea}",
                                      AMARILLO))
            ofuscada = True
        else:
            ofuscada = False
        k = n - 1
        for regla, sev, rx in REGLAS_LINEA:
            if k in claves[regla] and rx.search(linea[:20000]):
                hallazgos.append(Hallazgo(rel, n, regla, linea,
                                          _severidad(regla, sev, ext)))
        if (k in claves["escritura-persistente"]
                and RE_PERSISTENCIA.search(linea[:20000])):
            hallazgos.append(Hallazgo(rel, n, "escritura-persistente", linea, ROJO))
        if k in claves["ofuscacion-escapes"] and RE_ESCAPES.search(linea[:20000]):
            hallazgos.append(Hallazgo(rel, n, "ofuscacion-escapes", linea, AMARILLO))
        elif not ofuscada and RE_BLOB_B64.search(linea[:20000]):
            hallazgos.append(Hallazgo(rel, n, "ofuscacion-blob-base64", linea,
                                      AMARILLO))
        if k in claves["instala-paquetes"] and (RE_INSTALAR.search(linea)
                                                 or RE_NPX.search(linea)):
            hallazgos.append(Hallazgo(rel, n, "instala-paquetes", linea, AMARILLO))
        if (ext in EXT_SCRIPT and k in claves["script-con-red"]
                and RE_RED_SCRIPT.search(linea)):
            hallazgos.append(Hallazgo(rel, n, "script-con-red", linea, AMARILLO))
        if not omitir_urls and k in claves["url-externa"]:
            for m in RE_URL.finditer(linea):
                dom = m.group(1).lower().rstrip(".")
                if dom in DOMINIOS_IGNORADOS or dom.endswith(".example.com"):
                    continue
                if dom not in dominios:
                    dominios[dom] = (rel, n, linea)

    # Segunda pasada: lineas continuadas con "\" (sh) o "`" (PowerShell) se
    # unen y se repasan las reglas por linea; se reporta la primera linea.
    i = 0
    while i < len(lineas):
        j = i
        while (j < len(lineas) and j - i < 50
               and lineas[j].rstrip().endswith(("\\", "`"))):
            j += 1
        if j == i:
            i += 1
            continue
        trozos = [l.rstrip()[:-1] for l in lineas[i:j]]
        if j < len(lineas):
            trozos.append(lineas[j])
        unida = " ".join(t.strip() for t in trozos)
        ya = {h.regla for h in hallazgos
              if h.archivo == rel and i + 1 <= h.linea <= j + 1}
        for regla, sev, rx in REGLAS_LINEA:
            if regla not in ya and rx.search(unida[:20000]):
                hallazgos.append(Hallazgo(rel, i + 1, regla, unida,
                                          _severidad(regla, sev, ext)))
        i = j + 1

    # base64 + ejecucion en PowerShell (a nivel de archivo)
    if claves["frombase64"] and re.search(
            r"FromBase64(?:)String", texto, I) and re.search(
            r"\b(ie(?:)x|invoke-(?:)expression)\b|Assembly\]::Load|"
            r"\[Reflection\.Assembly\]", texto, I):
        n = 1
        for k, l in enumerate(lineas, 1):
            if re.search(r"FromBase64(?:)String", l, I):
                n = k
                break
        hallazgos.append(Hallazgo(rel, n, "base64-ejecutado", lineas[n - 1], ROJO))

    # Descarga a un archivo y lo ejecuta (a nivel de archivo)
    if claves["descarga-a-archivo"] and RE_EJECUTA_LOCAL.search(texto):
        for n, linea in enumerate(lineas, 1):
            if RE_DESCARGA_A_ARCHIVO.search(linea[:20000]):
                hallazgos.append(Hallazgo(rel, n, "descarga-y-ejecuta-archivo",
                                          linea, ROJO))
                break

    if es_git_config:
        for n, linea in enumerate(lineas, 1):
            if RE_GIT_CONFIG_EJECUTA.search(linea):
                hallazgos.append(Hallazgo(rel, n, "git-config-ejecuta", linea,
                                          AMARILLO))

    # Lectura de secretos + red
    ventana_ya = False
    for n, linea in enumerate(lineas, 1):
        if n - 1 in claves["secretos"] and RE_SECRETO.search(linea[:5000]):
            ini, fin = max(0, n - 1 - VENTANA_EXFIL), min(len(lineas), n + VENTANA_EXFIL)
            if any(RE_RED.search(l[:5000]) for l in lineas[ini:fin]):
                hallazgos.append(Hallazgo(rel, n, "secretos-y-red", linea, ROJO))
                ventana_ya = True
                break
    if (not ventana_ya and ext in EXT_SCRIPT and claves["secretos"]
            and RE_RED.search(texto)):
        for n, linea in enumerate(lineas, 1):
            if (n - 1 in claves["secretos"]
                    and RE_SECRETO.search(linea[:5000])):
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


def _solo_rojo(hallazgos, analizar):
    """Corre analizar(lista, dominios) aparte y pasa a hallazgos solo lo ROJO.
    Para contenido que no es texto pero puede esconderlo (medios con firma
    fuerte, comprimidos, interior de .git): se revisa siempre, sin el ruido de
    los avisos AMARILLO que dan sus metadatos o sus datos binarios."""
    aparte = []
    analizar(aparte, {})
    hallazgos.extend(h for h in aparte if h.severidad == ROJO)


def _analizar_archivo(rel, datos, tam, hallazgos, dominios, rol=None):
    if rol == "interno":
        _solo_rojo(hallazgos, lambda h, d: _analizar_archivo(rel, datos, tam, h, d))
        return
    base = rel.rsplit("/", 1)[-1].lower()
    ext = os.path.splitext(base)[1]
    if rel.lower().startswith("bin/") or "/bin/" in rel.lower():
        # bin/ de un plugin queda en el PATH de Bash mientras esta activo
        hallazgos.append(Hallazgo(rel, 1, "bin-en-path",
                                  "ejecutable en bin/ del plugin (queda en el PATH)",
                                  AMARILLO))
    if rol == "hook" or (RE_GIT_HOOK.search(rel) and not base.endswith(".sample")):
        # .git/hooks se ejecutan solos con commit, checkout, merge...
        hallazgos.append(Hallazgo(rel, 1, "git-hook",
                                  "hook de git activo (se ejecuta solo)", ROJO))
    if ext in EXT_BINARIAS:
        hallazgos.append(Hallazgo(rel, 1, "binario-ejecutable",
                                  f"archivo {ext} ({tam} bytes)", ROJO))
        return
    # Antes de mirar la extension: un .exe renombrado a .zip o .png sigue
    # siendo un ejecutable.
    if _firma_ejecutable(datos):
        hallazgos.append(Hallazgo(rel, 1, "binario-disfrazado",
                                  f"cabecera de ejecutable con extension "
                                  f"{ext or '(ninguna)'} ({tam} bytes)", ROJO))
        return
    # Binario conocido (comprimido o medio con firma fuerte): sus bytes se
    # revisan igual, pero solo cuenta lo ROJO. Una cabecera nunca salta el
    # analisis: se imita con 2-4 bytes delante del payload.
    binario_conocido = False
    if ext in EXT_COMPRIMIDOS:
        if _cabecera_coincide(ext, datos):
            hallazgos.append(Hallazgo(rel, 1, "archivo-comprimido-sin-revisar",
                                      f"archivo {ext} ({tam} bytes): no se "
                                      "descomprime ni se revisa lo de dentro",
                                      AMARILLO))
            binario_conocido = True
        else:
            # No es lo que dice ser: se avisa y se revisa como cualquier archivo.
            hallazgos.append(Hallazgo(rel, 1, "cabecera-no-coincide",
                                      f"archivo {ext} cuya cabecera no es de {ext}",
                                      AMARILLO))
    if ext in EXT_WSH:
        hallazgos.append(Hallazgo(rel, 1, "script-windows-host",
                                  f"archivo {ext}: se ejecuta con doble clic en Windows",
                                  AMARILLO))
    bom, largo_bom = None, 0
    if datos[:4] in (b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff"):
        bom, largo_bom = "utf-32", 4
    elif datos[:2] in (b"\xff\xfe", b"\xfe\xff"):
        bom, largo_bom = "utf-16", 2   # PowerShell y cmd leen UTF-16 con BOM
    # Bytes nulos en cualquier parte (no solo al principio): siempre se revisa
    # sin los nulos (y como UTF-16 si la mitad son nulos). Un medio con firma
    # fuerte no se avisa; con firma debil o sin firma, AMARILLO.
    nulos = bom is None and b"\x00" in datos
    if nulos and not binario_conocido:
        if _firma_medio(base, ext, datos) == "fuerte":
            binario_conocido = True  # imagenes, fuentes, audio: solo cuenta lo ROJO
        else:
            if ext in EXT_SCRIPT or ext in (".md", ".json", "") or datos[:2] == b"#!":
                regla = "script-no-legible"
            else:
                regla = "archivo-con-nulos"
            hallazgos.append(Hallazgo(rel, 1, regla,
                                      f"archivo {ext or '(sin extension)'} con bytes "
                                      "nulos: se revisa sin ellos", AMARILLO))
    if len(datos) > MAX_ARCHIVO and not binario_conocido:
        hallazgos.append(Hallazgo(rel, 1, "archivo-grande",
                                  f"{tam} bytes, solo se revisaron los primeros "
                                  f"{MAX_ARCHIVO}", AMARILLO))
    datos = datos[:MAX_ARCHIVO]
    # v1.2.3: las cadenas (tramos ASCII) solo se ANADEN; nunca sustituyen al
    # texto completo de un tipo de texto, porque un byte alto o un nulo en
    # medio de una palabra la parte en tramos que no casan con las reglas.
    textual = (ext in EXT_SCRIPT or ext in EXT_TEXTO or not ext
               or datos[:2] == b"#!")
    no_imprimibles = len(datos.translate(None, _IMPRIMIBLES))
    # Via rapida (solo cadenas, por rendimiento) unicamente para binarios de
    # verdad de un tipo que no es texto: comprimido o medio con firma fuerte, o
    # mas de la mitad de bytes no imprimibles.
    rapido = (not textual and (nulos or binario_conocido)
              and no_imprimibles * 100 > len(datos) * 15
              and (binario_conocido or no_imprimibles * 2 > len(datos)))
    if rapido:
        vistas = _vistas_binario(datos)
    elif nulos:
        vistas = _vistas_sin_nulos(datos)
        if _parece_binario(datos):
            vistas += _vistas_binario(datos)
    elif bom is None:
        vistas = [datos.decode("utf-8", errors="replace")]
    else:
        # Una marca BOM falsa no debe esconder nada: bash ignora la marca y
        # ejecuta el resto como texto. Se revisan las dos lecturas: la que
        # indica la marca y la UTF-8 (sin bytes nulos) del resto del archivo.
        segun_bom = datos.decode(bom, errors="replace")
        dudosa = (tam % largo_bom != 0
                  or segun_bom.count("\ufffd") > max(2, len(segun_bom) // 100))
        if ext in EXT_BOM_RARO or dudosa:
            hallazgos.append(Hallazgo(rel, 1, "bom-inesperado",
                                      f"archivo {ext or '(sin extension)'} con marca "
                                      f"{bom.upper()}: se revisa tambien como UTF-8",
                                      AMARILLO))
        vistas = [segun_bom, datos[largo_bom:].replace(b"\x00", b"").decode(
            "utf-8", errors="replace")]
    if no_imprimibles:
        # Siempre que haya algun byte fuera del ASCII imprimible: la lectura
        # sin esos bytes (cu<0xff>rl -> curl), tambien en la via rapida.
        vistas.append(_vista_ascii(datos[largo_bom:]))
    textos = [t.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
              for t in vistas]

    def analizar(destino, doms):
        for texto in textos:
            _analizar_texto(rel, texto, destino, doms, rol)

    if binario_conocido:
        _solo_rojo(hallazgos, analizar)
    else:
        analizar(hallazgos, dominios)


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
    for rel, datos, tam, rol in fuente:
        if any(fnmatch.fnmatch(rel, p) for p in excluir):
            continue
        _analizar_archivo(rel, datos, tam, hallazgos, dominios, rol)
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
