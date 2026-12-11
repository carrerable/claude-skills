#!/usr/bin/env python3
"""Empaqueta las skills de skills/ en dist/ para un release de GitHub.

Por cada carpeta de skills/<slug>/:
  - dist/<slug>.md  si el paquete queda solo con SKILL.md;
  - dist/<slug>.zip en cualquier otro caso (carpeta raiz <slug>/).
Excluye tests, evals y basura (ver EXCLUIR_*). revisar-skill-ajena solo lleva
una lista fija de archivos. Los zips son reproducibles (orden y fechas fijos).
Al final corre el escaner de revisar-skill-ajena sobre cada paquete y sale con
codigo 1 si alguno es ROJO.

Uso: python herramientas/empaquetar_release.py [--solo SLUG] [--salida DIR]
Solo biblioteca estandar.
"""
import argparse
import fnmatch
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(RAIZ, "skills")
ESCANER = os.path.join(SKILLS, "revisar-skill-ajena", "revisar_skill.py")
FECHA_ZIP = (2026, 1, 1, 0, 0, 0)

EXCLUIR_DIRS = {"tests", "evals", "tests_datos", "__pycache__", "node_modules", ".git"}
EXCLUIR_ARCHIVOS = ["*.pyc", "test_*.py", ".DS_Store"]
SOLO_ARCHIVOS = {
    "revisar-skill-ajena": ["SKILL.md", "README.md", "revisar_skill.py"],
}


def _excluido(nombre):
    return any(fnmatch.fnmatch(nombre, p) for p in EXCLUIR_ARCHIVOS)


def archivos_de(slug, skills_dir=SKILLS):
    """Rutas relativas (con /) a incluir, en orden fijo."""
    base = os.path.join(skills_dir, slug)
    if slug in SOLO_ARCHIVOS:
        return sorted(a for a in SOLO_ARCHIVOS[slug]
                      if os.path.isfile(os.path.join(base, a)))
    salida = []
    for dirpath, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUIR_DIRS)
        for f in files:
            if _excluido(f):
                continue
            rel = os.path.relpath(os.path.join(dirpath, f), base)
            salida.append(rel.replace(os.sep, "/"))
    return sorted(salida)


def _leer(slug, rel, skills_dir):
    with open(os.path.join(skills_dir, slug, *rel.split("/")), "rb") as f:
        return f.read()


def empaquetar(slug, dist, skills_dir=SKILLS):
    """Genera el paquete de una skill. Devuelve la ruta creada."""
    archivos = archivos_de(slug, skills_dir)
    if "SKILL.md" not in archivos:
        raise ValueError(f"{slug}: no tiene SKILL.md")
    os.makedirs(dist, exist_ok=True)
    if archivos == ["SKILL.md"]:
        ruta = os.path.join(dist, slug + ".md")
        with open(ruta, "wb") as f:
            f.write(_leer(slug, "SKILL.md", skills_dir))
        return ruta
    ruta = os.path.join(dist, slug + ".zip")
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in archivos:
            zi = zipfile.ZipInfo(f"{slug}/{rel}", FECHA_ZIP)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zi.create_system = 3
            zf.writestr(zi, _leer(slug, rel, skills_dir))
    return ruta


# Falsos positivos conocidos: el ROJO viene de la tabla de patrones del propio
# escaner de malware (busca "Login Data", etc.), no de comportamiento.
# slug -> archivo (dentro del paquete) donde se aceptan hallazgos ROJO.
ROJO_ACEPTADO = {"revisar-proyecto": "revisar-proyecto/revisar-proyecto.ps1"}


def _rojos_solo_en(salida_json, archivo):
    import json
    try:
        datos = json.loads(salida_json)
    except ValueError:
        return False
    rojos = [h for h in datos.get("hallazgos", []) if h.get("severidad") == "ROJO"]
    return bool(rojos) and all(h.get("archivo") == archivo for h in rojos)


def escanear(ruta):
    """Corre el escaner sobre un paquete. Devuelve el semaforo (texto)."""
    tmp = None
    objetivo = ruta
    try:
        if ruta.endswith(".md"):
            tmp = tempfile.mkdtemp(prefix="paquete-")
            shutil.copy(ruta, os.path.join(tmp, "SKILL.md"))
            objetivo = tmp
        p = subprocess.run([sys.executable, "-B", ESCANER, objetivo],
                           capture_output=True, text=True, encoding="utf-8")
        primera = (p.stdout.splitlines() or [""])[0]
        if primera.startswith("SEMAFORO:"):
            sem = primera.split(":", 1)[1].strip()
            slug = os.path.splitext(os.path.basename(ruta))[0]
            if sem == "ROJO" and slug in ROJO_ACEPTADO:
                pj = subprocess.run([sys.executable, "-B", ESCANER, objetivo, "--json"],
                                    capture_output=True, text=True, encoding="utf-8")
                if _rojos_solo_en(pj.stdout, ROJO_ACEPTADO[slug]):
                    return "ROJO (falso positivo conocido: patrones del propio escaner)"
            return sem
        return "ERROR"
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--solo", action="append", default=[], metavar="SLUG",
                    help="empaqueta solo esta skill (repetible)")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "dist"))
    args = ap.parse_args(argv)
    todas = sorted(d for d in os.listdir(SKILLS)
                   if os.path.isfile(os.path.join(SKILLS, d, "SKILL.md")))
    slugs = args.solo or todas
    desconocidas = [s for s in slugs if s not in todas]
    if desconocidas:
        print("Skill desconocida: " + ", ".join(desconocidas), file=sys.stderr)
        return 2
    hay_rojo = False
    print(f"{'paquete':36} {'bytes':>9}  semaforo")
    for slug in slugs:
        ruta = empaquetar(slug, args.salida)
        sem = escanear(ruta)
        print(f"{os.path.basename(ruta):36} {os.path.getsize(ruta):>9}  {sem}")
        if sem in ("ROJO", "ERROR"):  # el falso positivo conocido no coincide
            hay_rojo = True
    if hay_rojo:
        print("FALLO: hay paquetes en ROJO o con error del escaner.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
