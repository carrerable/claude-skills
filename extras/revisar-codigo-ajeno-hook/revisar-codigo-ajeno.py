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
import sys
from urllib.parse import urlsplit

HOME = os.path.expanduser("~")
LISTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carpetas-propias.txt")
# Dueños de GitHub cuyos repos se pueden clonar sin revisión (variable REVISAR_DUENOS_GITHUB, separados por comas).
DUENOS = [d.strip().lower() for d in os.environ.get("REVISAR_DUENOS_GITHUB", "").split(",") if d.strip()]

# Herramientas propias que sí pueden tocar código ajeno (son la revisión misma)
PERMITIDO_PS = re.compile(
    r'^(?:powershell|pwsh)(?:\.exe)?(?:\s+-(?:NoProfile|NonInteractive))*(?:\s+-ExecutionPolicy\s+Bypass)?'
    r'\s+-File\s+"?[^"\s]*[\\/](?:revisar-proyecto|abrir-sandbox)\.ps1"?(?:\s+[^\s].*)?$',
    re.I,
)
PERMITIDO_MP = re.compile(r'^"?[^"\s]*[\\/]MpCmdRun\.exe"?(?:\s+[^\s].*)?$', re.I)
ENCADENA = re.compile(r"[;&|`><\r\n]|\$\(")


def es_permitido(cmd):
    """True solo si TODO el comando es una de las herramientas de revisión, sin encadenar nada más."""
    cmd = cmd.strip()
    if ENCADENA.search(cmd):
        return False
    return bool(PERMITIDO_PS.match(cmd) or PERMITIDO_MP.match(cmd))


def es_propio(url):
    """True solo si la URL apunta a github.com y el primer segmento de la ruta es un dueño confiable."""
    url = url.strip().strip("'\"")
    m = re.match(r"^git@github\.com:(.+)$", url, re.I)  # forma scp
    if m:
        url = "https://github.com/" + m.group(1)
    elif re.match(r"^[\w.-]+/[\w.-]+$", url):  # gh repo clone dueño/repo
        url = "https://github.com/" + url
    try:
        partes = urlsplit(url)
        host = (partes.hostname or "").lower()
    except ValueError:
        return False
    if host != "github.com":
        return False
    primero = partes.path.lstrip("/").split("/")[0].lower()
    return bool(primero) and primero in DUENOS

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
CLON = re.compile(r"\bgit(\.exe)?\s+(?:-c\s+\S+\s+)*clone\b|\bgh\s+repo\s+clone\b", re.I)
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
    if not cmd or es_permitido(cmd):
        return
    cwd = datos.get("cwd") or ""

    if CLON.search(cmd):
        urls = re.findall(r"(?:https?://|git@|ssh://)\S+|(?<=clone\s)[\w.-]+/[\w.-]+", cmd, re.I)
        ajenos = [u for u in urls if not es_propio(u)]
        if ajenos or not urls:
            bloquear(f"clonar un repo de un dueño no confiable (confiables: {', '.join(DUENOS) or 'ninguno'}): {', '.join(ajenos) or cmd[:120]}")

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
