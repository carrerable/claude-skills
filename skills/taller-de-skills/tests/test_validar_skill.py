import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import validar_skill as v  # noqa: E402

BUENA = (
    "---\nname: {nombre}\ndescription: Hace algo útil. Úsala cuando el usuario diga «hazlo».\n---\n\n"
    "# Título\n\nCuerpo.\n"
)


def crear(base: Path, nombre: str, contenido: bytes) -> Path:
    c = base / nombre
    c.mkdir(parents=True)
    (c / "SKILL.md").write_bytes(contenido)
    return c


def niveles(res, nivel):
    return [h["mensaje"] for h in res if h["nivel"] == nivel]


class TestValidar(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.base = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_skill_buena_sin_hallazgos(self):
        c = crear(self.base, "mi-skill", BUENA.format(nombre="mi-skill").encode("utf-8"))
        self.assertEqual(v.validar(c), [])

    def test_bom_es_error(self):
        c = crear(self.base, "mi-skill", b"\xef\xbb\xbf" + BUENA.format(nombre="mi-skill").encode("utf-8"))
        errores = niveles(v.validar(c), "error")
        self.assertTrue(any("BOM" in e for e in errores))

    def test_descripcion_400_es_aviso_y_1100_es_error(self):
        def con_desc(n):
            return f"---\nname: mi-skill\ndescription: {'a' * n}\n---\ncuerpo\n".encode("utf-8")
        c = crear(self.base, "mi-skill", con_desc(400))
        res = v.validar(c)
        self.assertEqual(niveles(res, "error"), [])
        self.assertTrue(any("400" in a for a in niveles(res, "aviso")))
        c2 = crear(self.base, "otra", con_desc(1100).replace(b"mi-skill", b"otra"))
        self.assertTrue(any("1100" in e for e in niveles(v.validar(c2), "error")))

    def test_nombre_distinto_a_carpeta(self):
        c = crear(self.base, "carpeta-x", BUENA.format(nombre="otro-nombre").encode("utf-8"))
        self.assertTrue(any("no coincide" in e for e in niveles(v.validar(c), "error")))

    def test_nombre_no_kebab(self):
        c = crear(self.base, "Mi_Skill", BUENA.format(nombre="Mi_Skill").encode("utf-8"))
        self.assertTrue(any("kebab" in e for e in niveles(v.validar(c), "error")))

    def test_archivo_referenciado_inexistente(self):
        txt = BUENA.format(nombre="mi-skill") + "\nVer [guía](references/guia.md) y `scripts/x.py`.\n"
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        errores = niveles(v.validar(c), "error")
        self.assertEqual(len(errores), 2)
        (c / "references").mkdir()
        (c / "references" / "guia.md").write_text("hola", encoding="utf-8")
        self.assertEqual(len(niveles(v.validar(c), "error")), 1)

    def test_url_y_ancla_no_cuentan_como_archivo(self):
        txt = BUENA.format(nombre="mi-skill") + "\n[web](https://ejemplo.com/a) [ancla](#x)\n"
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(niveles(v.validar(c), "error"), [])

    def test_enlaces_en_tabla_y_bloque_de_codigo_se_ignoran(self):
        txt = (BUENA.format(nombre="mi-skill")
               + "\n| Archivo | Resumen |\n|---|---|\n| a.mp4 | [a](a/resumen.md) |\n"
               + "\n```\n[b](b/resumen.md) `scripts/y.py`\n```\n")
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(niveles(v.validar(c), "error"), [])

    def test_enlace_fuera_de_tabla_y_bloque_sigue_siendo_error(self):
        txt = (BUENA.format(nombre="mi-skill")
               + "\n```\nx\n```\n\nVer [c](c/resumen.md).\n")
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(len(niveles(v.validar(c), "error")), 1)

    def test_sin_frontmatter(self):
        c = crear(self.base, "mi-skill", b"# Solo titulo\n")
        self.assertTrue(niveles(v.validar(c), "error"))

    def test_falta_description(self):
        c = crear(self.base, "mi-skill", b"---\nname: mi-skill\n---\ncuerpo\n")
        self.assertTrue(any("description" in e for e in niveles(v.validar(c), "error")))

    def test_ruta_personal_es_aviso(self):
        txt = BUENA.format(nombre="mi-skill") + "\nLee C:\\Users\\maria\\Desktop\\x.txt\n"
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertTrue(any("Ruta absoluta" in a for a in niveles(v.validar(c), "aviso")))

    def test_ruta_con_placeholder_no_avisa(self):
        txt = BUENA.format(nombre="mi-skill") + "\nEvita C:\\Users\\<nombre>\\x y /home/<nombre>/x\n"
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(niveles(v.validar(c), "aviso"), [])

    def test_crlf_mezclado_es_aviso(self):
        c = crear(self.base, "mi-skill", b"---\r\nname: mi-skill\r\ndescription: Hola.\n---\ncuerpo\n")
        self.assertTrue(any("mezclados" in a for a in niveles(v.validar(c), "aviso")))

    def test_cuerpo_largo_es_aviso(self):
        txt = BUENA.format(nombre="mi-skill") + "linea\n" * 600
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertTrue(any("600" in a or "líneas" in a for a in niveles(v.validar(c), "aviso")))

    def test_descripcion_en_bloque_plegado(self):
        txt = "---\nname: mi-skill\ndescription: >\n  Primera parte\n  segunda parte cuando haga falta.\n---\ncuerpo\n"
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        campos, _, err = v.parsear_frontmatter(txt)
        self.assertIsNone(err)
        self.assertEqual(campos["description"], "Primera parte segunda parte cuando haga falta.")
        self.assertEqual(v.validar(c), [])

    def test_yaml_descripcion_plana_continuada(self):
        txt = "---\nname: mi-skill\ndescription: Hace algo útil.\n  Úsala cuando pidan algo.\n---\ncuerpo\n"
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(niveles(v.validar(c), "error"), [])

    def test_yaml_metadata_anidado(self):
        txt = ("---\nname: mi-skill\ndescription: Hace algo. Úsala cuando pidan algo.\n"
               "metadata:\n  autor: yo\n  version: 1\n---\ncuerpo\n")
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(niveles(v.validar(c), "error"), [])

    def test_yaml_allowed_tools_en_lista(self):
        txt = ("---\nname: mi-skill\ndescription: Hace algo. Úsala cuando pidan algo.\n"
               "allowed-tools:\n  - Read\n  - Grep\n---\ncuerpo\n")
        c = crear(self.base, "mi-skill", txt.encode("utf-8"))
        self.assertEqual(niveles(v.validar(c), "error"), [])

    def test_descripcion_sin_cuando_es_aviso(self):
        c = crear(self.base, "mi-skill", b"---\nname: mi-skill\ndescription: Hace algo.\n---\ncuerpo\n")
        self.assertTrue(any("cuándo usarla" in a for a in niveles(v.validar(c), "aviso")))

    def test_cli_exit_codes_y_json(self):
        malo = crear(
            self.base, "malo",
            b"\xef\xbb\xbf---\nname: malo\ndescription: " + b"x" * 400 + b"\n---\ncuerpo\n",
        )
        bueno = crear(self.base, "bueno", BUENA.format(nombre="bueno").encode("utf-8"))
        script = str(RAIZ / "validar_skill.py")
        r = subprocess.run([sys.executable, script, str(malo)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("BOM", r.stdout)
        r = subprocess.run([sys.executable, script, str(bueno), "--json"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(json.loads(r.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
