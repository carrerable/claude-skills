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


# Opciones de git clone / gh repo clone que llevan un valor aparte, y las que se bloquean siempre
OPC_VALOR = {"-b", "--branch", "--depth", "-o", "--origin", "--template", "--reference",
             "--separate-git-dir", "-j", "--jobs", "--filter"}
OPC_BLOQUEADAS = {"-c", "--config", "--config-env", "-u", "--upload-pack"}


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


def analizar_clon(toks):
    """None si el segmento no clona; si clona, (repo_o_None, es_gh, error_o_None)."""
    n = len(toks)
    for i in range(n):
        base = os.path.basename(sin_comillas(toks[i]).replace("\\", "/")).lower()
        gh = False
        if base in ("git", "git.exe"):
            j = i + 1
            while j < n:
                t = sin_comillas(toks[j])
                if t.lower() == "clone":
                    break
                if t in ("--no-pager", "-P"):
                    j += 1
                elif t == "-C":
                    j += 2
                elif t == "-c" or t.lower().startswith(("--config", "--exec-path")):
                    return (None, False, "opción de configuración antes de clone")
                else:
                    j = n
            if j >= n:
                continue
        elif base in ("gh", "gh.exe"):
            if i + 2 < n and sin_comillas(toks[i + 1]).lower() == "repo" and sin_comillas(toks[i + 2]).lower() == "clone":
                j, gh = i + 2, True
            else:
                continue
        else:
            continue
        k, repo = j + 1, None
        while k < n:
            t = sin_comillas(toks[k])
            if t == "--":
                if k + 1 < n:
                    return (None, gh, "argumentos extra tras --")
                break
            if t.startswith("-"):
                nombre = t.split("=")[0].lower()
                if nombre in OPC_BLOQUEADAS:
                    return (None, gh, f"opción no permitida: {nombre}")
                if nombre in OPC_VALOR and "=" not in t:
                    k += 1
            elif repo is None:
                repo = t
            k += 1
        return (repo, gh, None)
    return None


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
CLON = re.compile(r"\bgit(?:\.exe)?(?:\s+-{1,2}[\w-]+(?:=\S+)?(?:\s+[^\s-]\S*)?)*\s+clone\b|\bgh\s+repo\s+clone\b", re.I)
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

    if CLON.search(cmd):
        if re.search(r"`|\$\(", cmd):
            bloquear("clonar un repo dentro de una sustitución de comandos: " + cmd[:120])
        encontrados = 0
        for seg in dividir_segmentos(cmd):
            toks = dividir_tokens(seg)
            if toks is None:
                bloquear("comillas sin cerrar en un comando de clonado: " + cmd[:120])
            r = analizar_clon(toks)
            if r is None:
                continue
            encontrados += 1
            repo, gh, error = r
            if error:
                bloquear(f"clonado con {error}: {cmd[:120]}")
            if not repo or not es_propio(repo, gh):
                bloquear(f"clonar un repo de un dueño no confiable (confiables: {', '.join(DUENOS) or 'ninguno'}): {repo or cmd[:120]}")
        if encontrados != len(CLON.findall(cmd)):
            bloquear("no se pudo analizar con seguridad el comando de clonado: " + cmd[:120])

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
