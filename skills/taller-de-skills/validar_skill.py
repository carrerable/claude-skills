#!/usr/bin/env python3
"""Valida una carpeta de skill de Claude Code (SKILL.md y archivos referenciados).

Uso:
    python validar_skill.py <carpeta> [--json]

Sale 0 si no hay errores (puede haber avisos) y 1 si hay al menos un error.
Solo usa la biblioteca estándar (Python 3.10+).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MAX_NOMBRE = 64
DESC_AVISO = 250
DESC_ERROR = 1024
CUERPO_AVISO = 500
BOM = b"\xef\xbb\xbf"
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# C:\Users\nombre, C:/Users/nombre, /home/nombre, /Users/nombre (ignora <placeholders>)
RUTA_PERSONAL = re.compile(
    r"(?:[A-Za-z]:[\\/]Users[\\/]|/home/|/Users/)(?![<%{$])([^\\/\s`'\"<>)]+)"
)
CUANDO = re.compile(r"(?i)\b(?:úsala|usala|úsalo|cuando|siempre que|use when|use it|when)\b")
ENLACE_MD =re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
RUTA_CODIGO = re.compile(r"`((?:scripts|references|assets|evals)/[\w./-]+)`")


def hallazgo(nivel: str, mensaje: str) -> dict:
    return {"nivel": nivel, "mensaje": mensaje}


def parsear_frontmatter(texto: str) -> tuple[dict | None, str, str | None]:
    """Devuelve (campos, cuerpo, error). YAML simple: clave: valor, comillas y bloques > o |."""
    lineas = texto.split("\n")
    if not lineas or lineas[0].strip() != "---":
        return None, texto, "El archivo no empieza con '---' (frontmatter ausente)."
    fin = None
    for i in range(1, len(lineas)):
        if lineas[i].strip() == "---":
            fin = i
            break
    if fin is None:
        return None, texto, "El frontmatter no se cierra con '---'."
    campos: dict[str, str] = {}
    i = 1
    while i < fin:
        linea = lineas[i].rstrip("\r")
        if not linea.strip() or linea.lstrip().startswith("#"):
            i += 1
            continue
        if (linea[:1] in (" ", "\t") or linea.startswith("- ")) and campos:
            ultima = list(campos)[-1]
            if ultima == "description" and not linea.lstrip().startswith("- "):
                campos[ultima] = (campos[ultima] + " " + linea.strip()).strip()
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", linea)
        if not m:
            return None, texto, f"Línea {i + 1} del frontmatter no es 'clave: valor': {linea!r}"
        clave, valor = m.group(1), m.group(2).strip()
        if valor in (">", "|", ">-", "|-", ">+", "|+"):
            bloque = []
            i += 1
            while i < fin and (lineas[i].startswith((" ", "\t")) or not lineas[i].strip()):
                bloque.append(lineas[i].strip())
                i += 1
            sep = " " if valor.startswith(">") else "\n"
            valor = sep.join(b for b in bloque if b).strip()
        else:
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            i += 1
        campos[clave] = valor
    cuerpo = "\n".join(lineas[fin + 1:])
    return campos, cuerpo, None


def validar(carpeta: Path) -> list[dict]:
    res: list[dict] = []
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return [hallazgo("error", f"No existe la carpeta: {carpeta}")]
    skill_md = carpeta / "SKILL.md"
    if not skill_md.is_file():
        return [hallazgo("error", "Falta SKILL.md en la carpeta (el nombre va en mayúsculas).")]

    crudo = skill_md.read_bytes()
    if crudo.startswith(BOM):
        res.append(hallazgo(
            "error",
            "SKILL.md empieza con BOM (marca invisible de Windows) y Claude no lee bien el frontmatter. "
            "Arréglalo guardando como 'UTF-8' (sin BOM) o ejecuta: "
            "python -c \"p='SKILL.md';b=open(p,'rb').read();open(p,'wb').write(b.lstrip(b'\\xef\\xbb\\xbf'))\"",
        ))
        crudo = crudo[len(BOM):]
    try:
        texto = crudo.decode("utf-8")
    except UnicodeDecodeError:
        res.append(hallazgo("error", "SKILL.md no es UTF-8 válido. Guárdalo como UTF-8."))
        texto = crudo.decode("utf-8", errors="replace")

    n_crlf = texto.count("\r\n")
    n_lf_solo = texto.count("\n") - n_crlf
    if n_crlf and n_lf_solo:
        res.append(hallazgo(
            "aviso",
            f"Saltos de línea mezclados en SKILL.md ({n_crlf} CRLF y {n_lf_solo} LF). Unifícalos a LF.",
        ))
    texto = texto.replace("\r\n", "\n")

    campos, cuerpo, err = parsear_frontmatter(texto)
    if err:
        res.append(hallazgo("error", err))
        cuerpo = texto
    else:
        nombre = campos.get("name", "")
        if not nombre:
            res.append(hallazgo("error", "Falta 'name' en el frontmatter."))
        else:
            if not KEBAB.match(nombre):
                res.append(hallazgo("error", f"'name' debe ser kebab-case (minúsculas, números y guiones): {nombre!r}."))
            if len(nombre) > MAX_NOMBRE:
                res.append(hallazgo("error", f"'name' mide {len(nombre)} caracteres; el máximo es {MAX_NOMBRE}."))
            if nombre != carpeta.resolve().name:
                res.append(hallazgo(
                    "error",
                    f"'name' ({nombre!r}) no coincide con el nombre de la carpeta ({carpeta.resolve().name!r}).",
                ))
        desc = campos.get("description", "")
        if not desc:
            res.append(hallazgo("error", "Falta 'description' en el frontmatter (sin ella la skill no se activa)."))
        else:
            n = len(desc)
            if n > DESC_ERROR:
                res.append(hallazgo("error", f"'description' mide {n} caracteres; el máximo permitido es {DESC_ERROR}."))
            elif n > DESC_AVISO:
                res.append(hallazgo(
                    "aviso",
                    f"'description' mide {n} caracteres; lo recomendado es ≤ {DESC_AVISO} "
                    "para que lo principal quede al inicio.",
                ))
            if not CUANDO.search(desc):
                res.append(hallazgo("aviso", "La descripción no dice cuándo usarla."))

    n_lineas = len(cuerpo.strip("\n").split("\n")) if cuerpo.strip() else 0
    if n_lineas > CUERPO_AVISO:
        res.append(hallazgo(
            "aviso",
            f"El cuerpo tiene {n_lineas} líneas (> {CUERPO_AVISO}). Mueve el detalle a archivos que se lean bajo demanda.",
        ))

    for m in RUTA_PERSONAL.finditer(texto):
        res.append(hallazgo(
            "aviso",
            f"Ruta absoluta personal en SKILL.md: {m.group(0)!r}. Usa rutas relativas o variables.",
        ))
        break

    vistos: set[str] = set()
    # Ejemplos: se ignoran líneas de tabla (empiezan por "|") y bloques de código ```.
    visibles, en_bloque = [], False
    for linea in cuerpo.splitlines():
        if linea.lstrip().startswith("```"):
            en_bloque = not en_bloque
            continue
        if en_bloque or linea.lstrip().startswith("|"):
            continue
        visibles.append(linea)
    cuerpo_ref = "\n".join(visibles)
    candidatos = [m.group(1) for m in ENLACE_MD.finditer(cuerpo_ref)] + [m.group(1) for m in RUTA_CODIGO.finditer(cuerpo_ref)]
    for ref in candidatos:
        if re.match(r"^([a-z][a-z0-9+.-]*:|#|/|[A-Za-z]:[\\/])", ref):
            continue  # URL, ancla o ruta absoluta
        ref = ref.split("#", 1)[0]
        if not ref or ref in vistos:
            continue
        vistos.add(ref)
        if not (carpeta / ref).exists():
            res.append(hallazgo("error", f"Archivo referenciado que no existe: {ref}"))
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Valida una carpeta de skill de Claude Code.")
    ap.add_argument("carpeta", help="Carpeta de la skill (la que contiene SKILL.md)")
    ap.add_argument("--json", action="store_true", help="Salida en JSON")
    args = ap.parse_args(argv)

    res = validar(Path(args.carpeta))
    errores = [h for h in res if h["nivel"] == "error"]
    avisos = [h for h in res if h["nivel"] == "aviso"]
    if args.json:
        print(json.dumps(
            {"carpeta": str(args.carpeta), "ok": not errores, "errores": len(errores),
             "avisos": len(avisos), "hallazgos": res},
            ensure_ascii=False, indent=2))
    else:
        for h in res:
            print(f"[{h['nivel'].upper()}] {h['mensaje']}")
        estado = "OK" if not errores else "CON ERRORES"
        print(f"\n{estado}: {len(errores)} error(es), {len(avisos)} aviso(s).")
    return 1 if errores else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
