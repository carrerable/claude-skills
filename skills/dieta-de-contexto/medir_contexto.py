#!/usr/bin/env python3
"""Mide (de forma aproximada) lo que Claude Code carga al arrancar.

Solo biblioteca estandar. Solo lectura: nunca modifica archivos.
Uso: python medir_contexto.py [--proyecto RUTA] [--inicio RUTA_HOME] [--json]
"""
import argparse
import json
import re
import sys
from pathlib import Path

MAX_PROF_IMPORTS = 5
CHARS_POR_TOKEN = 4
# Ahorro HIPOTETICO por tipo de recorte (fraccion de los tokens del elemento que se supone movible).
FACTOR_CLAUDE_MD = 0.5
FACTOR_MEMORIA = 0.3
DESC_OBJETIVO_CHARS = 250  # descripcion razonable para skills/agentes
PALABRAS_ES = {
    "de", "la", "el", "los", "las", "que", "y", "en", "un", "una", "por", "con",
    "para", "del", "se", "es", "no", "al", "lo", "como", "su", "sus", "si", "más",
}
IMPORT_RE = re.compile(r"(?:(?<=\s)|^)@([^\s`\"'()<>\[\]]+)")


def tokens(chars):
    return (chars + CHARS_POR_TOKEN - 1) // CHARS_POR_TOKEN


def leer(ruta):
    """Lee un archivo como UTF-8; devuelve None si no existe o no se puede leer."""
    try:
        return Path(ruta).read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, ValueError):
        return None


def item(categoria, ruta, texto, nota=""):
    chars = len(texto)
    return {
        "categoria": categoria,
        "ruta": str(ruta).replace("\\", "/"),
        "caracteres": chars,
        "tokens": tokens(chars),
        "nota": nota,
    }


def quitar_bloques_codigo(texto):
    salida, dentro = [], False
    for linea in texto.splitlines():
        if linea.lstrip().startswith("```"):
            dentro = not dentro
            continue
        if not dentro:
            salida.append(linea)
    return "\n".join(salida)


def resolver_import(ref, base, home):
    ref = ref.rstrip(".,;:")
    if ref.startswith("~"):
        return Path(home) / ref[1:].lstrip("/\\")
    p = Path(ref)
    return p if p.is_absolute() else Path(base) / p


def medir_claude_md(ruta, categoria, home, vistos, items, prof=0):
    """Mide un CLAUDE.md y sus @imports recursivos, sin bucles."""
    ruta = Path(ruta)
    try:
        clave = ruta.resolve()
    except OSError:
        clave = ruta
    if clave in vistos:
        return
    texto = leer(ruta)
    if texto is None:
        return
    vistos.add(clave)
    items.append(item(categoria, ruta, texto, "import" if prof else ""))
    if prof >= MAX_PROF_IMPORTS:
        return
    for m in IMPORT_RE.finditer(quitar_bloques_codigo(texto)):
        destino = resolver_import(m.group(1), ruta.parent, home)
        if destino.is_file():
            medir_claude_md(destino, categoria, home, vistos, items, prof + 1)


def frontmatter(texto):
    """Devuelve dict simple con los campos del frontmatter YAML (name, description)."""
    lineas = texto.splitlines()
    if not lineas or lineas[0].strip() != "---":
        return {}
    campos, clave = {}, None
    for linea in lineas[1:]:
        if linea.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", linea)
        if m:
            clave = m.group(1)
            valor = m.group(2).strip()
            if valor in (">", "|", ">-", "|-"):
                valor = ""
            campos[clave] = valor
        elif clave and linea.startswith((" ", "\t")):
            campos[clave] = (campos[clave] + " " + linea.strip()).strip()
    for k, v in campos.items():
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            campos[k] = v[1:-1]
    return campos


def medir_skills(carpeta, origen, items):
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return
    for md in sorted(carpeta.glob("*/SKILL.md")):
        texto = leer(md)
        if texto is None:
            continue
        fm = frontmatter(texto)
        nombre = fm.get("name") or md.parent.name
        desc = fm.get("description", "")
        items.append(item("skill (" + origen + ")", md, nombre + ": " + desc, "nombre + descripción"))


def medir_agentes(carpeta, origen, items):
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return
    for md in sorted(carpeta.glob("*.md")):
        texto = leer(md)
        if texto is None:
            continue
        fm = frontmatter(texto)
        nombre = fm.get("name") or md.stem
        desc = fm.get("description", "")
        items.append(item("agente (" + origen + ")", md, nombre + ": " + desc, "nombre + descripción"))


def medir_comandos(carpeta, origen, items):
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return
    for md in sorted(carpeta.glob("*.md")):
        texto = leer(md)
        if texto is None:
            continue
        desc = frontmatter(texto).get("description", "")
        items.append(item("comando (" + origen + ")", md, md.stem + ": " + desc, "nombre + descripción"))


def _json_dict(archivo):
    texto = leer(archivo)
    if texto is None:
        return {}
    try:
        datos = json.loads(texto)
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def plugins_habilitados(home, proyecto):
    """enabledPlugins fusionado: home, proyecto, proyecto local (manda el último)."""
    estado = {}
    for archivo in (Path(home) / ".claude" / "settings.json",
                    Path(proyecto) / ".claude" / "settings.json",
                    Path(proyecto) / ".claude" / "settings.local.json"):
        ep = _json_dict(archivo).get("enabledPlugins")
        if isinstance(ep, dict):
            for clave, valor in ep.items():
                estado[clave] = valor is True
    return [c for c, v in estado.items() if v]


def carpetas_plugin(raiz, tipo):
    """raiz/tipo más las rutas que plugin.json declare en `tipo` (sin salir de la raíz, sin repetir)."""
    manifiesto = _json_dict(raiz / ".claude-plugin" / "plugin.json")
    extra = manifiesto.get(tipo)
    declaradas = [extra] if isinstance(extra, str) else (extra if isinstance(extra, list) else [])
    base = raiz.resolve()
    salida, vistos = [], set()
    for ruta in [raiz / tipo] + [raiz / e for e in declaradas if isinstance(e, str)]:
        try:
            r = ruta.resolve()
        except OSError:
            continue
        if r in vistos or not r.is_dir() or not r.is_relative_to(base):
            continue
        vistos.add(r)
        salida.append(r)
    return salida


def medir_plugins(home, proyecto, items):
    habilitados = plugins_habilitados(home, proyecto)
    if not habilitados:
        return
    plugins = _json_dict(Path(home) / ".claude" / "plugins" / "installed_plugins.json").get("plugins")
    if not isinstance(plugins, dict):
        return
    for clave in habilitados:
        entradas = plugins.get(clave)
        if not isinstance(entradas, list) or not entradas or not isinstance(entradas[0], dict):
            continue
        ruta = entradas[0].get("installPath")
        if not isinstance(ruta, str) or not Path(ruta).is_dir():
            continue
        nombre = clave.split("@")[0]
        raiz = Path(ruta)
        for c in carpetas_plugin(raiz, "skills"):
            medir_skills(c, "plugin " + nombre, items)
        for c in carpetas_plugin(raiz, "agents"):
            medir_agentes(c, "plugin " + nombre, items)
        for c in carpetas_plugin(raiz, "commands"):
            medir_comandos(c, "plugin " + nombre, items)


def medir_reglas(carpeta, origen, items):
    """Reglas .claude/rules/**/*.md sin `paths:` (las que llevan paths no cargan al arrancar)."""
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return
    for md in sorted(carpeta.rglob("*.md")):
        texto = leer(md)
        if texto is None or "paths" in frontmatter(texto):
            continue
        items.append(item("regla (" + origen + ")", md, texto))


def slug_proyecto(ruta):
    return re.sub(r"[^A-Za-z0-9]", "-", str(ruta))


def medir_memoria(home, proyecto, items):
    base = Path(home) / ".claude" / "projects"
    if not base.is_dir():
        return
    slug = slug_proyecto(proyecto).lower()
    for d in base.iterdir():
        if d.is_dir() and d.name.lower() == slug:
            idx = d / "memory" / "MEMORY.md"
            texto = leer(idx)
            if texto is not None:
                texto = "\n".join(texto.splitlines()[:200])[:25600]
                items.append(item("memoria", idx, texto, "solo índice (primeras 200 líneas / 25 KB)"))


def servidores_mcp(archivo, proyecto=None):
    """Nombres de servidores MCP de un JSON (raiz y, si aplica, por proyecto)."""
    texto = leer(archivo)
    if texto is None:
        return []
    try:
        datos = json.loads(texto)
    except ValueError:
        return []
    if not isinstance(datos, dict):
        return []
    nombres = []
    raiz = datos.get("mcpServers")
    if isinstance(raiz, dict):
        nombres += list(raiz)
    proyectos = datos.get("projects")
    if proyecto is not None and isinstance(proyectos, dict):
        for ruta, cfg in proyectos.items():
            try:
                igual = Path(ruta).resolve() == Path(proyecto).resolve()
            except OSError:
                igual = False
            if igual and isinstance(cfg, dict) and isinstance(cfg.get("mcpServers"), dict):
                nombres += list(cfg["mcpServers"])
    return nombres


def medir_mcp(home, proyecto, items):
    fuentes = [
        (Path(home) / ".claude.json", proyecto),
        (Path(proyecto) / ".mcp.json", None),
        (Path(home) / ".claude" / "settings.json", None),
        (Path(proyecto) / ".claude" / "settings.json", None),
        (Path(proyecto) / ".claude" / "settings.local.json", None),
    ]
    for archivo, proy in fuentes:
        nombres = servidores_mcp(archivo, proy)
        if nombres:
            it = item("mcp", archivo, "", "servidores: " + ", ".join(nombres))
            it["servidores"] = nombres
            it["tokens"] = 0
            items.append(it)


def es_mayormente_espanol(textos):
    palabras = re.findall(r"[a-záéíóúñü]+", " ".join(textos).lower())
    if len(palabras) < 20:
        return False
    return sum(1 for p in palabras if p in PALABRAS_ES) / len(palabras) > 0.12


def recortes(items):
    """Los 3 recortes con mas ahorro estimado."""
    cand = []
    for it in items:
        cat = it["categoria"]
        if cat.startswith("CLAUDE.md") and it["tokens"] >= 200:
            cand.append((int(it["tokens"] * FACTOR_CLAUDE_MD),
                         "Mover detalle de este archivo a otros que se lean bajo demanda", it["ruta"], "hipotetico"))
        elif cat == "memoria" and it["tokens"] >= 200:
            cand.append((int(it["tokens"] * FACTOR_MEMORIA),
                         "Limpiar o acortar entradas del índice de memoria", it["ruta"], "hipotetico"))
        elif cat.startswith(("skill", "agente")):
            exceso = it["caracteres"] - DESC_OBJETIVO_CHARS
            if exceso > 0:
                cand.append((tokens(exceso), "Acortar la descripción a ~250 caracteres", it["ruta"], "calculado"))
    cand.sort(key=lambda c: c[0], reverse=True)
    return [{"ahorro_tokens": a, "accion": ac, "ruta": r, "tipo": t} for a, ac, r, t in cand[:3] if a > 0]


def medir(proyecto, inicio):
    home = Path(inicio)
    proyecto = Path(proyecto)
    items, vistos = [], set()
    medir_claude_md(home / ".claude" / "CLAUDE.md", "CLAUDE.md (global)", home, vistos, items)
    for nombre, ruta in (("CLAUDE.md (proyecto)", proyecto / "CLAUDE.md"),
                         ("CLAUDE.md (proyecto)", proyecto / ".claude" / "CLAUDE.md"),
                         ("CLAUDE.local.md", proyecto / "CLAUDE.local.md")):
        medir_claude_md(ruta, nombre, home, vistos, items)
    for padre in proyecto.parents:
        if padre == padre.parent:  # raíz del disco
            continue
        for nombre in ("CLAUDE.md", "CLAUDE.local.md"):
            medir_claude_md(padre / nombre, "CLAUDE.md (carpeta superior)", home, vistos, items)
    medir_reglas(home / ".claude" / "rules", "global", items)
    medir_reglas(proyecto / ".claude" / "rules", "proyecto", items)
    medir_memoria(home, proyecto, items)
    medir_skills(home / ".claude" / "skills", "global", items)
    medir_skills(proyecto / ".claude" / "skills", "proyecto", items)
    medir_agentes(home / ".claude" / "agents", "global", items)
    medir_agentes(proyecto / ".claude" / "agents", "proyecto", items)
    medir_comandos(home / ".claude" / "commands", "global", items)
    medir_comandos(proyecto / ".claude" / "commands", "proyecto", items)
    medir_plugins(home, proyecto, items)
    medir_mcp(home, proyecto, items)
    items.sort(key=lambda i: i["tokens"], reverse=True)
    total = sum(i["tokens"] for i in items)
    mcp = sorted({n for i in items for n in i.get("servidores", [])})
    textos = [leer(i["ruta"]) or "" for i in items if i["categoria"].startswith("CLAUDE")]
    return {
        "aproximado": True,
        "total_tokens": total,
        "items": items,
        "mcp_servidores": mcp,
        "recortes": recortes(items),
        "mayormente_espanol": es_mayormente_espanol(textos),
    }


def imprimir(res):
    print("MEDICIÓN APROXIMADA (caracteres/4). El número real lo da /context.\n")
    print("%-8s  %-24s  %s" % ("TOKENS~", "CATEGORÍA", "RUTA"))
    for i in res["items"]:
        ruta = i["ruta"]
        if i["categoria"] == "mcp":
            ruta += "  [" + i["nota"] + "]"
        print("%-8s  %-24s  %s" % (i["tokens"], i["categoria"], ruta))
    print("\nTOTAL medido: ~%d tokens (solo lo que puedes editar; sin carga fija de Claude Code ni herramientas MCP)" % res["total_tokens"])
    if res["mcp_servidores"]:
        print("\nMCP: %d servidor(es): %s." % (len(res["mcp_servidores"]), ", ".join(res["mcp_servidores"])))
        print("Según tu configuración, cada servidor MCP suma solo los nombres de sus herramientas o también")
        print("sus definiciones completas. Los conectores de claude.ai y los MCP de plugins no están en tus")
        print("archivos y el script no los ve. /context muestra la cifra real.")
    if res["mayormente_espanol"]:
        print("\nAviso: tus archivos están mayormente en español; el español suele gastar más")
        print("tokens que caracteres/4, así que la cifra real puede ser algo mayor.")
    print("\nTop recortes (los de CLAUDE.md y memoria son hipotéticos: suponen mover el 50 % / 30 % del archivo; el de descripciones sí es calculado):")
    if not res["recortes"]:
        print("  (ninguno evidente: todo está ligero)")
    for n, r in enumerate(res["recortes"], 1):
        print("  %d. ~%d tokens (%s): %s -> %s" % (n, r["ahorro_tokens"], r["tipo"], r["accion"], r["ruta"]))


def main(argv=None):
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Mide el contexto que Claude Code carga al arrancar.")
    ap.add_argument("--proyecto", default=".", help="carpeta del proyecto (por defecto, la actual)")
    ap.add_argument("--inicio", default=str(Path.home()), help="carpeta home (para pruebas)")
    ap.add_argument("--json", action="store_true", help="salida en JSON")
    a = ap.parse_args(argv)
    res = medir(Path(a.proyecto).resolve(), Path(a.inicio))
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        imprimir(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
