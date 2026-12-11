#!/usr/bin/env python3
"""Prueba si una skill de Claude Code se activa con las frases correctas (y no con las demás).

Uso:
    python probar_disparo.py <carpeta_skill> <disparo.json> [--modelo sonnet] [--repeticiones 1]
                             [--salida informe.md] [--timeout 120] [--paralelo 2]

disparo.json:  {"debe": ["frase que debe activarla", ...], "no_debe": ["frase que no", ...]}

Para cada frase corre `claude -p` en una carpeta temporal donde la skill probada se copia a
.claude/skills/<nombre>/, con --setting-sources project (sin tus skills, plugins ni hooks de usuario)
y --strict-mcp-config. Cuenta como activación un tool_use de `Skill` cuyo nombre contenga el de la
skill (o, como respaldo, un `Read` de su SKILL.md).

Sale 0 si cumple el umbral (>= 5/6 de las frases `debe` y 0 falsos positivos), 1 si no cumple y
2 si no se pudo probar (sin sesión, sin cupo o claude no instalado).
Solo biblioteca estándar (Python 3.10+). Requiere Claude Code CLI en el PATH.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UMBRAL_DEBE = 5 / 6
EXCLUIR_AL_COPIAR = {"evals", "tests", "__pycache__", ".git"}

# Banderas de aislamiento verificadas en ejecución real con Claude Code 2.1.345 (`--max-turns` no aparece en `--help`).
BANDERAS_AISLAMIENTO = [
    "--setting-sources", "project",   # ignora skills, plugins y hooks de ~/.claude
    "--strict-mcp-config",            # ningún servidor MCP salvo los pasados (ninguno)
    "--no-session-persistence",       # no guarda sesiones de prueba
    "--max-turns", "1",               # solo interesa la primera decisión del modelo
    "--tools", "Skill,Read",          # no puede editar ni ejecutar nada
]


def construir_comando(exe: str, frase: str, modelo: str) -> list[str]:
    return [exe, "-p", frase, "--output-format", "stream-json", "--verbose",
            "--model", modelo, *BANDERAS_AISLAMIENTO]


def eventos(lineas) -> list[dict]:
    """Parsea líneas JSON ignorando basura."""
    out = []
    for linea in lineas:
        linea = linea.strip()
        if not linea.startswith("{"):
            continue
        try:
            d = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def detectar_disparo(lineas, slug: str) -> tuple[bool, str]:
    """Devuelve (se_activó, evidencia) leyendo el stream-json."""
    slug = slug.lower()
    for ev in eventos(lineas):
        if ev.get("type") != "assistant":
            continue
        contenido = (ev.get("message") or {}).get("content") or []
        if not isinstance(contenido, list):
            continue
        for bloque in contenido:
            if not isinstance(bloque, dict) or bloque.get("type") != "tool_use":
                continue
            nombre = bloque.get("name")
            entrada = bloque.get("input") or {}
            if nombre == "Skill":
                invocada = str(entrada.get("skill") or entrada.get("name") or "")
                if slug in invocada.lower():
                    return True, f"Skill({invocada})"
            elif nombre == "Read":
                ruta = str(entrada.get("file_path") or "").replace("\\", "/").lower()
                if f"/{slug}/skill.md" in ruta:
                    return True, f"Read({ruta})"
    return False, ""


def info_init(lineas) -> dict:
    """Skills y plugins visibles en la sesión de prueba (evidencia de aislamiento)."""
    for ev in eventos(lineas):
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            plugins = [p.get("name", "?") if isinstance(p, dict) else str(p) for p in ev.get("plugins") or []]
            return {"skills": list(ev.get("skills") or []), "plugins": plugins,
                    "mcp": [m.get("name", "?") if isinstance(m, dict) else str(m)
                            for m in ev.get("mcp_servers") or []]}
    return {}


def preparar_sandbox(carpeta_skill: Path, destino: Path) -> str:
    slug = carpeta_skill.resolve().name
    ignorar = shutil.ignore_patterns(*EXCLUIR_AL_COPIAR)
    shutil.copytree(carpeta_skill, destino / ".claude" / "skills" / slug, ignore=ignorar)
    return slug


def traducir_error(texto: str) -> str:
    bajo = texto.lower()
    if any(s in bajo for s in ("/login", "invalid api key", "not logged in", "authentication")):
        return "Claude Code no tiene sesión iniciada. Abre una terminal, escribe `claude`, usa /login y repite la prueba."
    if any(s in bajo for s in ("rate limit", "usage limit", "limit reached")):
        return "Se agotó tu cupo de uso de Claude. Espera a que se reinicie y repite la prueba."
    return "Claude Code devolvió un error: " + texto[:200]


def correr_frase(exe: str, frase: str, modelo: str, sandbox: Path, slug: str, timeout: int) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    try:
        p = subprocess.run(
            construir_comando(exe, frase, modelo), cwd=str(sandbox), env=env, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"estado": "error", "error": f"timeout de {timeout}s"}
    except OSError as e:
        return {"estado": "error", "error": str(e)}
    lineas = p.stdout.splitlines()
    if not eventos(lineas):
        traducido = traducir_error(p.stdout + " " + p.stderr)
        if not traducido.startswith("Claude Code devolvió un error"):
            return {"estado": "error", "error": traducido}
        return {"estado": "error", "error": f"sin salida stream-json (exit {p.returncode}): {p.stderr.strip()[:200]}"}
    se_activo, evidencia = detectar_disparo(lineas, slug)
    if not se_activo:
        for ev in eventos(lineas):
            if (ev.get("type") == "result" and ev.get("is_error")
                    and ev.get("subtype") != "error_max_turns"):
                return {"estado": "error", "error": traducir_error(str(ev.get("result") or ""))}
    return {"estado": "ok", "disparo": se_activo, "evidencia": evidencia, "init": info_init(lineas)}


def evaluar(resultados: dict) -> dict:
    """resultados = {'debe': [{'frase','corridas':[...]}], 'no_debe': [...]}. Decide por mayoría."""
    def activada(item) -> bool | None:
        ok = [c for c in item["corridas"] if c.get("estado") == "ok"]
        if not ok:
            return None
        return sum(1 for c in ok if c["disparo"]) * 2 > len(ok)

    aciertos = fallos = fps = errores = 0
    for it in resultados["debe"]:
        a = activada(it)
        it["veredicto"] = "ERROR" if a is None else ("ACIERTO" if a else "FALLO")
        errores += a is None
        aciertos += bool(a)
        fallos += a is False
    for it in resultados["no_debe"]:
        a = activada(it)
        it["veredicto"] = "ERROR" if a is None else ("FALSO POSITIVO" if a else "CORRECTO")
        errores += a is None
        fps += bool(a)
    total_debe = len(resultados["debe"])
    tasa = aciertos / total_debe if total_debe else 0.0
    cumple = bool(total_debe) and tasa >= UMBRAL_DEBE - 1e-9 and fps == 0 and errores == 0
    return {"aciertos": aciertos, "total_debe": total_debe, "fallos": fallos,
            "falsos_positivos": fps, "total_no_debe": len(resultados["no_debe"]),
            "errores": errores, "tasa_debe": tasa, "cumple": cumple}


def informe_md(slug: str, modelo: str, reps: int, resultados: dict, resumen: dict, init: dict) -> str:
    L = [f"# Prueba de disparo: {slug}", "",
         f"- Modelo: `{modelo}` · Repeticiones por frase: {reps}",
         f"- Aciertos (debe): {resumen['aciertos']}/{resumen['total_debe']} ({resumen['tasa_debe']:.0%}) · "
         f"Fallos: {resumen['fallos']} · Falsos positivos: {resumen['falsos_positivos']}/{resumen['total_no_debe']}"
         f" · Errores: {resumen['errores']}",
         f"- Umbral (>= 5/6 de `debe` y 0 falsos positivos): **{'CUMPLE' if resumen['cumple'] else 'NO CUMPLE'}**",
         "- Aislamiento: `" + " ".join(BANDERAS_AISLAMIENTO) + "`"]
    if init:
        L.append(f"- Skills visibles en la sesión de prueba: {', '.join(init.get('skills', [])) or '(ninguna)'}")
        L.append(f"- Plugins cargados: {', '.join(init.get('plugins', [])) or '(ninguno)'} · "
                 f"MCP: {', '.join(init.get('mcp', [])) or '(ninguno)'}")
    for clave, titulo in (("debe", "Frases que DEBEN activarla"), ("no_debe", "Frases que NO deben activarla")):
        L += ["", f"## {titulo}", "", "| Resultado | Activaciones | Frase |", "|---|---|---|"]
        for it in resultados[clave]:
            ok = [c for c in it["corridas"] if c.get("estado") == "ok"]
            act = sum(1 for c in ok if c["disparo"])
            err = len(it["corridas"]) - len(ok)
            extra = f" (+{err} error)" if err else ""
            L.append(f"| {it['veredicto']} | {act}/{len(it['corridas'])}{extra} | {it['frase'].replace('|', '/')} |")
    errs = [(it["frase"], c["error"]) for k in ("debe", "no_debe") for it in resultados[k]
            for c in it["corridas"] if c.get("estado") == "error"]
    if errs:
        L += ["", "## Errores", ""] + [f"- {f}: {e}" for f, e in errs]
    return "\n".join(L) + "\n"


def cargar_frases(ruta: Path) -> dict:
    datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    debe, no_debe = datos.get("debe"), datos.get("no_debe")
    if not isinstance(debe, list) or not isinstance(no_debe, list) or not all(isinstance(x, str) for x in debe + no_debe):
        raise ValueError('disparo.json debe ser {"debe": [frases], "no_debe": [frases]}')
    return {"debe": debe, "no_debe": no_debe}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Prueba el disparo de una skill con claude -p aislado.")
    ap.add_argument("carpeta_skill")
    ap.add_argument("disparo_json")
    ap.add_argument("--modelo", default="sonnet")
    ap.add_argument("--repeticiones", type=int, default=1)
    ap.add_argument("--salida", help="Ruta del informe .md a escribir")
    ap.add_argument("--timeout", type=int, default=120, help="Segundos máximos por frase")
    ap.add_argument("--paralelo", type=int, default=2, help="Frases simultáneas")
    args = ap.parse_args(argv)

    carpeta = Path(args.carpeta_skill)
    if not (carpeta / "SKILL.md").is_file():
        print(f"No hay SKILL.md en {carpeta}", file=sys.stderr)
        return 1
    try:
        frases = cargar_frases(Path(args.disparo_json))
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"disparo.json inválido: {e}", file=sys.stderr)
        return 1
    exe = shutil.which("claude")
    if not exe:
        print("No encuentro `claude` en el PATH. Instala Claude Code CLI.", file=sys.stderr)
        return 2

    reps = max(1, args.repeticiones)
    with tempfile.TemporaryDirectory(prefix="probar-disparo-") as tmp:
        sandbox = Path(tmp)
        slug = preparar_sandbox(carpeta, sandbox)
        trabajos = [(k, f) for k in ("debe", "no_debe") for f in frases[k] for _ in range(reps)]

        def hacer(t):
            return correr_frase(exe, t[1], args.modelo, sandbox, slug, args.timeout)

        with ThreadPoolExecutor(max_workers=max(1, args.paralelo)) as pool:
            salidas = list(pool.map(hacer, trabajos))

    resultados = {"debe": [], "no_debe": []}
    for clave in ("debe", "no_debe"):
        for f in frases[clave]:
            resultados[clave].append({"frase": f, "corridas": []})
    for (clave, f), out in zip(trabajos, salidas):
        for it in resultados[clave]:
            if it["frase"] == f and len(it["corridas"]) < reps:
                it["corridas"].append(out)
                break
    init = next((c["init"] for k in resultados for it in resultados[k] for c in it["corridas"] if c.get("init")), {})
    resumen = evaluar(resultados)
    md = informe_md(slug, args.modelo, reps, resultados, resumen, init)
    print(md)
    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(md, encoding="utf-8")
    return 0 if resumen["cumple"] else (2 if resumen["errores"] else 1)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
