"""PreToolUse (Bash|PowerShell): bloquea instalar, correr o clonar código ajeno sin revisión.

Instalación y uso: ver README.md de esta carpeta.
- git clone / gh repo clone de repos cuyo dueño no esté en REVISAR_DUENOS_GITHUB -> bloqueado.
- npm/pip/node/python/code/Start-Process/descomprimir, etc. sobre carpetas que no están en
  carpetas-propias.txt (Descargas, cuarentena, carpetas nuevas) -> bloqueado.
Salida 2 + mensaje en stderr = Claude Code bloquea la herramienta y le muestra el motivo.
"""
import json
import os
import re
import shlex
import sys
from urllib.parse import urlsplit

HOME = os.path.expanduser("~")
LISTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carpetas-propias.txt")
# Dueños de GitHub cuyos repos se pueden clonar sin revisión (variable REVISAR_DUENOS_GITHUB, separados por comas).
DUENOS = [d.strip().lower() for d in os.environ.get("REVISAR_DUENOS_GITHUB", "").split(",") if d.strip()]

# Herramientas propias que sí pueden tocar código ajeno (son la revisión misma).
# Solo se aceptan los scripts de la skill por ruta exacta, con opciones y valores de una lista cerrada.
ENCADENA = re.compile(r"[;&|`><\r\n]|\$\(")
INVOCA_REV = re.compile(
    r"\b(?:powershell|pwsh)(?:\.exe)?\b.*(?:revisar-proyecto|abrir-sandbox)\.ps1|MpCmdRun", re.I | re.S
)
SCRIPTS_SKILL = ("revisar-proyecto.ps1", "abrir-sandbox.ps1")
OPC_SCRIPT = {"-origen": True, "-carpeta": True, "-conred": False, "-sandbox": False}
OPC_MP = {"-scan": False, "-scantype": True, "-file": True, "-disableremediation": False}
MALOS_RUTA = re.compile(r"""[;&|`<>\r\n(){}"']|@\(""")
MALOS_VALOR = re.compile(r"""[;&|`<>\r\n(){}%"']|@\(""")


def sin_comillas(t):
    return t.strip().strip("'\"")


def dividir_tokens(cmd):
    try:
        return shlex.split(cmd, posix=False)
    except ValueError:
        return None


def ruta_script_ok(tok):
    p = sin_comillas(tok)
    if MALOS_RUTA.search(p):
        return False
    p = re.sub(r"^(?:\$HOME|\$env:USERPROFILE|%USERPROFILE%|~)(?=[\\/])", lambda _: HOME, p, flags=re.I)
    if not os.path.isabs(p):
        return False
    p = os.path.normcase(os.path.abspath(p))
    base = os.path.join(HOME, ".claude", "skills", "revisar-proyecto")
    return p in {os.path.normcase(os.path.abspath(os.path.join(base, s))) for s in SCRIPTS_SKILL}


def ruta_mp_ok(tok):
    p = sin_comillas(tok)
    if MALOS_RUTA.search(p):
        return False
    p = re.sub(r"^%ProgramFiles%", lambda _: os.environ.get("ProgramFiles", r"C:\Program Files"), p, flags=re.I)
    p = re.sub(r"^%ProgramData%", lambda _: os.environ.get("ProgramData", r"C:\ProgramData"), p, flags=re.I)
    if not os.path.isabs(p):
        return False
    p = os.path.normcase(os.path.abspath(p))
    pf = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Windows Defender", "MpCmdRun.exe")
    if p == os.path.normcase(os.path.abspath(pf)):
        return True
    pd = os.path.normcase(os.path.abspath(os.path.join(
        os.environ.get("ProgramData", r"C:\ProgramData"), "Microsoft", "Windows Defender", "Platform")))
    return bool(re.fullmatch(re.escape(pd) + r"\\[\d.\-]+\\mpcmdrun\.exe", p))


def valor_ok(tok):
    v = sin_comillas(tok)
    if not v or v.startswith("-") or MALOS_VALOR.search(v):
        return False
    if "$" in v:
        if not tok.startswith('"'):
            return False
        m = re.match(r"^\$(?:HOME|env:(?:USERPROFILE|TEMP|LOCALAPPDATA))(?=[\\/]|$)", v, re.I)
        if not m or "$" in v[m.end():]:
            return False
    return True


def args_ok(toks, opciones):
    i = 0
    while i < len(toks):
        lleva_valor = opciones.get(toks[i].lower())
        if lleva_valor is None:
            return False
        if lleva_valor:
            i += 1
            if i >= len(toks) or not valor_ok(toks[i]):
                return False
        i += 1
    return True


def es_permitido(cmd):
    """True solo si TODO el comando es una de las herramientas de revisión, sin encadenar nada más."""
    cmd = cmd.strip()
    if ENCADENA.search(cmd):
        return False
    t = dividir_tokens(cmd)
    if not t:
        return False
    if sin_comillas(t[0]).lower() in ("powershell", "powershell.exe", "pwsh", "pwsh.exe"):
        i = 1
        while i < len(t):
            o = t[i].lower()
            if o in ("-noprofile", "-noninteractive"):
                i += 1
            elif o == "-executionpolicy" and i + 1 < len(t) and t[i + 1].lower() == "bypass":
                i += 2
            else:
                break
        if i + 1 >= len(t) or t[i].lower() != "-file":
            return False
        return ruta_script_ok(t[i + 1]) and args_ok(t[i + 2:], OPC_SCRIPT)
    if ruta_mp_ok(t[0]):
        return args_ok(t[1:], OPC_MP)
    return False


def es_propio(url, gh=False):
    """True solo si es una URL https/ssh exacta de github.com y el dueño (primer segmento) es confiable."""
    url = url.strip().strip("'\"")
    if re.search(r"[\s%\\]", url):
        return False
    m = re.match(r"^git@github\.com:(.+)$", url, re.I)  # forma scp
    if m:
        url = "ssh://git@github.com/" + m.group(1)
    elif gh and re.match(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$", url):  # gh repo clone dueño/repo
        url = "https://github.com/" + url
    try:
        p = urlsplit(url)
    except ValueError:
        return False
    esquema, netloc = p.scheme.lower(), p.netloc.lower()
    if p.query or p.fragment:
        return False
    if esquema == "https":
        if netloc != "github.com":
            return False
    elif esquema == "ssh":
        if netloc not in ("github.com", "git@github.com"):
            return False
    else:
        return False
    if not re.fullmatch(r"/[A-Za-z0-9-]+/[A-Za-z0-9._-]+?(?:\.git)?/?", p.path):
        return False
    segmentos = [s for s in p.path.split("/") if s]
    if any(s in (".", "..") for s in segmentos):
        return False
    return segmentos[0].lower() in DUENOS



def dividir_segmentos(cmd):
    """Parte el comando en ; & | y saltos de línea que estén fuera de comillas."""
    segs, actual, comilla = [], [], None
    for ch in cmd:
        if comilla:
            actual.append(ch)
            if ch == comilla:
                comilla = None
        elif ch in "\"'":
            comilla = ch
            actual.append(ch)
        elif ch in ";&|\r\n":
            segs.append("".join(actual))
            actual = []
        else:
            actual.append(ch)
    segs.append("".join(actual))
    return segs


# Lista blanca cerrada de opciones del clonado (comparación exacta del nombre completo: sin abreviaturas).
FLAGS_OK = {"--single-branch", "--no-single-branch", "--no-tags", "-q", "--quiet", "--progress", "--sparse"}
FILTROS_OK = {"blob:none", "tree:0"}
RAMA_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")


def tokenizar(seg):
    """Tokens del segmento sin comillas, acentos graves ni ^ (también dentro de un token: g""it -> git).
    None si quedan comillas sin cerrar. Las barras invertidas no se tocan (son rutas de Windows)."""
    toks, actual, comilla, hay = [], [], None, False
    for ch in seg:
        if comilla:
            if ch == comilla:
                comilla = None
            else:
                actual.append(ch)
        elif ch in "\"'":
            comilla, hay = ch, True
        elif ch in "`^":
            continue
        elif ch.isspace():
            if actual or hay:
                toks.append("".join(actual))
                actual, hay = [], False
        else:
            actual.append(ch)
    if comilla:
        return None
    if actual or hay:
        toks.append("".join(actual))
    return toks


def contar_palabra_clone(cmd):
    """Cuántas veces aparece la palabra suelta «clone» en todo el comando, ya sin comillas ni escapes."""
    t = re.sub(r"[\"'`^\\]", "", cmd.lower())
    return sum(1 for w in re.split(r"[\s;&|()<>{}]+", t) if w == "clone")


def revisar_args_git(args):
    """Aplica la lista blanca a los argumentos de git tras la palabra de clonado. Devuelve (posicionales, error)."""
    pos, i = [], 0
    while i < len(args):
        t = args[i]
        if not t.startswith("-"):
            pos.append(t)
            i += 1
            continue
        nombre, igual, val = t.partition("=")
        if nombre in FLAGS_OK and not igual:
            i += 1
        elif nombre == "--depth":
            if not igual:
                i += 1
                val = args[i] if i < len(args) else ""
            if not re.fullmatch(r"[0-9]+", val):
                return None, "--depth sin un número entero"
            i += 1
        elif nombre in ("-b", "--branch"):
            if igual and nombre == "-b":
                return None, "opción no permitida: " + t
            if not igual:
                i += 1
                val = args[i] if i < len(args) else ""
            if not RAMA_OK.fullmatch(val):
                return None, "rama con valor no permitido"
            i += 1
        elif nombre == "--filter" and igual and val in FILTROS_OK:
            i += 1
        else:
            return None, "opción no permitida: " + t
    return pos, None


def analizar_clon(toks):
    """None si el segmento no es un clonado reconocible; si lo es, (repo_o_None, es_gh, error_o_None)."""
    i = 0
    while i < len(toks) and (toks[i].lower() in ("sudo", "env") or re.match(r"^[A-Za-z_]\w*=", toks[i])):
        i += 1
    if i >= len(toks):
        return None
    prog = os.path.basename(toks[i].replace("\\", "/")).lower()
    if prog.endswith(".exe"):
        prog = prog[:-4]
    resto = toks[i + 1:]
    if prog == "git":
        j = 0
        while True:
            if j >= len(resto):
                return None
            t = resto[j]
            if t.lower() == "clone":
                break
            if t == "-C":
                if j + 1 >= len(resto) or resto[j + 1].startswith("-"):
                    return (None, False, "-C sin una carpeta válida")
                j += 2
            elif t.startswith("-"):
                return (None, False, "opción global de git no permitida antes de clone: " + t)
            else:
                return None
        pos, error = revisar_args_git(resto[j + 1:])
        gh = False
    elif prog == "gh":
        if len(resto) < 2 or resto[0].lower() != "repo" or resto[1].lower() != "clone":
            return None
        args, gh = resto[2:], True
        if "--" in args:
            k = args.index("--")
            antes, despues = args[:k], args[k + 1:]
        else:
            antes, despues = args, []
        if any(a.startswith("-") for a in antes):
            return (None, gh, "opción de gh no permitida")
        pos = antes
        extra, error = revisar_args_git(despues)
        if error is None and extra:
            error = "argumentos que no son opciones tras --"
    else:
        return None
    if error:
        return (None, gh, error)
    if not 1 <= len(pos) <= 2:
        return (None, gh, "debe llevar el repo y, como mucho, una carpeta destino")
    return (pos[0], gh, None)


EJECUTA = re.compile(
    r"(?<![\w-])("
    r"(npm|pnpm|yarn|bun)(\.cmd)?\s+(i|install|ci|add|run|start|test|exec|rebuild|link)\b"
    r"|npx|node(\.exe)?|deno|tsx|ts-node"
    r"|python[\d.]*(\.exe)?|py(\.exe)?|pip[\d.]*(\.exe)?|uv|poetry|pipenv"
    r"|code(\.cmd)?|cursor|make|cargo|go\s+run|dotnet|java|mvn|gradlew?"
    r"|docker(\s+compose)?\s+(build|run|up)|bash|sh|wsl"
    r"|Start-Process|saps|Invoke-Item|ii|explorer(\.exe)?|start|cmd(\.exe)?\s+/c|&"
    r"|Expand-Archive|unzip|tar\s+-?x\w*|7z|Import-Module"
    r")(?![\w-])"
    r"|\.[\\/][\w.-]+\.(ps1|bat|cmd|exe|sh|js|py)\b",
    re.I,
)
# Archivos que no se ejecutan: abrirlos o procesarlos (p. ej. redimensionar una foto) no es riesgo
INOFENSIVOS = re.compile(r"\.(jpe?g|png|gif|webp|bmp|svg|ico|pdf|docx?|xlsx?|pptx?|csv|txt|md|mp[34]|m4a|wav|mov|mkv|webm|json|log)$", re.I)


def leer_lista():
    rutas = []
    try:
        with open(LISTA, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if linea and not linea.startswith("#"):
                    rutas.append(norm(linea))
    except OSError:
        pass
    return rutas


def norm(p):
    p = p.strip().strip("'\"")
    p = re.sub(r"^\$env:USERPROFILE|^%USERPROFILE%|^~(?=[\\/]|$)", lambda _: HOME, p, flags=re.I)
    p = re.sub(r"^\$env:TEMP|^%TEMP%", lambda _: os.environ.get("TEMP", ""), p, flags=re.I)
    m = re.match(r"^/([a-z])/(.*)", p)  # /c/Users/... (Git Bash)
    if m:
        p = f"{m.group(1)}:/{m.group(2)}"
    return os.path.normcase(os.path.normpath(p))


def dentro(p, raiz):
    return p == raiz or p.startswith(raiz.rstrip("\\") + "\\")


def es_ajena(p, confiables):
    """True si la ruta está en zona de riesgo: dentro del perfil y fuera de lo confiable."""
    home = norm(HOME)
    if not dentro(p, home) or p == home:
        return False
    if any(dentro(p, r) for r in confiables):
        return False
    # Temp es donde cae lo descargado o descomprimido: nunca es zona segura.
    temporales = [norm(os.path.join(HOME, "AppData", "Local", "Temp"))]
    if os.environ.get("TEMP"):
        temporales.append(norm(os.environ["TEMP"]))
    if any(dentro(p, t) for t in temporales if dentro(t, home)):
        return True
    for seguro in ("AppData",".claude", ".config", ".cache", ".vscode", ".npm", ".nvm"):
        if dentro(p, norm(os.path.join(HOME, seguro))):
            return False
    escritorio = norm(os.path.join(HOME, "OneDrive", "Desktop"))
    if p in (escritorio, norm(os.path.join(HOME, "OneDrive"))):
        return False
    return True


def rutas_del_comando(cmd, cwd):
    rutas = [cwd] if cwd else []
    patrones = [
        r'"((?:[A-Za-z]:|\$env:\w+|%\w+%|~)[\\/][^"]*)"',
        r"'((?:[A-Za-z]:|\$env:\w+|%\w+%|~)[\\/][^']*)'",
        r"(?<![\w\"'])((?:[A-Za-z]:|\$env:\w+|%\w+%|~)[\\/][^\s\"';|&<>()`]*)",
        r"(?<![\w\"'])(/[a-z]/[^\s\"';|&<>()`]*)",
    ]
    for pat in patrones:
        rutas += re.findall(pat, cmd)
    # cd / Set-Location / Push-Location relativos
    for rel in re.findall(r"(?:\bcd|Set-Location|Push-Location|sl|pushd)\s+(?:-Path\s+)?[\"']?([^\s\"';|&]+)", cmd, re.I):
        if not re.match(r"^([A-Za-z]:|/|\$|%|~)", rel) and cwd:
            rutas.append(os.path.join(cwd, rel))
    return [norm(r) for r in rutas if r]


def bloquear(motivo):
    sys.stderr.reconfigure(encoding="utf-8")
    sys.stderr.write(
        "BLOQUEADO (revisar-codigo-ajeno): " + motivo + "\n"
        "Corre primero la skill /revisar-proyecto sobre ese código. "
        "VERDE: la carpeta queda aprobada y puedes seguir sin preguntar. "
        "AMARILLO o ROJO: detente y avisa al usuario.\n"
    )
    sys.exit(2)


def main():
    try:
        datos = json.load(sys.stdin)
    except Exception:
        return
    cmd = (datos.get("tool_input") or {}).get("command") or ""
    if not cmd:
        return
    if es_permitido(cmd):
        return
    if INVOCA_REV.search(cmd):
        bloquear("uso de revisar-proyecto, abrir-sandbox o MpCmdRun fuera de la forma exacta permitida (ruta fija de la skill y opciones de la lista)")
    cwd = datos.get("cwd") or ""

    n_clone = contar_palabra_clone(cmd)
    if n_clone:
        if re.search(r"`|\$\(", cmd):
            bloquear("clonar un repo dentro de una sustitución de comandos o con acentos graves: " + cmd[:120])
        clasificados = 0
        for seg in dividir_segmentos(cmd):
            toks = tokenizar(seg)
            if toks is None:
                bloquear("comillas sin cerrar en un comando de clonado: " + cmd[:120])
            r = analizar_clon(toks)
            if r is None:
                continue
            clasificados += 1
            repo, gh, error = r
            if error:
                bloquear(f"clonado con {error}: {cmd[:120]}")
            if not es_propio(repo, gh):
                bloquear(f"clonar un repo de un dueño no confiable (confiables: {', '.join(DUENOS) or 'ninguno'}): {repo}")
        if clasificados != n_clone:
            bloquear("no se pudo analizar con seguridad el comando de clonado (solo se aceptan git y gh directos): " + cmd[:120])

    if not EJECUTA.search(cmd):
        return
    confiables = leer_lista()
    for r in rutas_del_comando(cmd, cwd):
        if INOFENSIVOS.search(r):
            continue
        if es_ajena(r, confiables):
            bloquear(f"instalar, abrir o correr código en una carpeta no revisada: {r}")


if __name__ == "__main__":
    main()
