import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import medir_contexto as mc  # noqa: E402

HOME = AQUI / "tests_datos" / "home"
PROYECTO = AQUI / "tests_datos" / "proyecto"


def leer(p):
    return Path(p).read_text(encoding="utf-8")


class TestMedicion(unittest.TestCase):
    def setUp(self):
        self.res = mc.medir(PROYECTO, HOME)
        self.por_ruta = {i["ruta"].split("tests_datos/")[1]: i for i in self.res["items"]}

    def test_conteo_de_elementos(self):
        cats = [i["categoria"] for i in self.res["items"]]
        self.assertEqual(cats.count("CLAUDE.md (global)"), 2)  # principal + extra.md
        self.assertEqual(cats.count("CLAUDE.md (proyecto)"), 1)
        self.assertEqual(cats.count("skill (global)"), 3)
        self.assertEqual(cats.count("agente (global)"), 2)
        self.assertEqual(cats.count("mcp"), 1)

    def test_import_circular_no_se_cuelga_ni_duplica(self):
        globales = [i for i in self.res["items"] if i["categoria"] == "CLAUDE.md (global)"]
        rutas = [i["ruta"] for i in globales]
        self.assertEqual(len(rutas), len(set(rutas)))

    def test_import_dentro_de_bloque_de_codigo_se_ignora(self):
        self.assertFalse(any("dentro-de-codigo" in i["ruta"] for i in self.res["items"]))

    def test_tokens_de_claude_md_proyecto(self):
        texto = leer(PROYECTO / "CLAUDE.md")
        esperado = (len(texto) + 3) // 4
        self.assertEqual(self.por_ruta["proyecto/CLAUDE.md"]["tokens"], esperado)
        self.assertEqual(self.por_ruta["proyecto/CLAUDE.md"]["caracteres"], len(texto))

    def test_skill_cuenta_solo_nombre_y_descripcion(self):
        it = self.por_ruta["home/.claude/skills/alfa/SKILL.md"]
        esperado = "alfa: Descripción corta de la skill alfa, con acentos: canción."
        self.assertEqual(it["caracteres"], len(esperado))

    def test_descripcion_multilinea_y_con_comillas(self):
        beta = self.por_ruta["home/.claude/skills/beta/SKILL.md"]
        self.assertEqual(beta["caracteres"], len("beta: Descripción en varias líneas de la skill beta."))
        gamma = self.por_ruta["home/.claude/skills/gamma/SKILL.md"]
        self.assertEqual(gamma["caracteres"], len("gamma: Descripción entre comillas de la skill gamma."))

    def test_agentes(self):
        it = self.por_ruta["home/.claude/agents/revisor.md"]
        self.assertEqual(it["caracteres"], len("revisor: Revisa cambios de código y avisa de errores."))

    def test_mcp_solo_nombres(self):
        self.assertEqual(self.res["mcp_servidores"], ["servidor-dos", "servidor-uno"])

    def test_total_es_suma_de_items(self):
        self.assertEqual(self.res["total_tokens"], sum(i["tokens"] for i in self.res["items"]))

    def test_ranking_de_mayor_a_menor(self):
        t = [i["tokens"] for i in self.res["items"]]
        self.assertEqual(t, sorted(t, reverse=True))

    def test_utf8_con_acentos_cuenta_caracteres_no_bytes(self):
        texto = leer(HOME / ".claude" / "CLAUDE.md")
        self.assertGreater(len(texto.encode("utf-8")), len(texto))
        it = self.por_ruta["home/.claude/CLAUDE.md"]
        self.assertEqual(it["caracteres"], len(texto))


class TestCasosLimite(unittest.TestCase):
    def test_todo_ausente_no_falla(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            res = mc.medir(Path(p), Path(h))
            self.assertEqual(res["items"], [])
            self.assertEqual(res["total_tokens"], 0)

    def test_json_mcp_corrupto_no_falla(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            (Path(h) / ".claude.json").write_text("{esto no es json", encoding="utf-8")
            (Path(p) / ".mcp.json").write_text("[1, 2]", encoding="utf-8")
            res = mc.medir(Path(p), Path(h))
            self.assertEqual(res["mcp_servidores"], [])

    def test_import_circular_directo(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            (Path(p) / "CLAUDE.md").write_text("hola @CLAUDE.md y @otro.md", encoding="utf-8")
            (Path(p) / "otro.md").write_text("vuelve a @CLAUDE.md", encoding="utf-8")
            res = mc.medir(Path(p), Path(h))
            self.assertEqual(len(res["items"]), 2)

    def test_archivo_con_bom_no_rompe(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            (Path(p) / "CLAUDE.md").write_bytes(b"\xef\xbb\xbfhola")
            res = mc.medir(Path(p), Path(h))
            self.assertEqual(res["items"][0]["caracteres"], 4)

    def test_recorte_de_descripcion_larga(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            d = Path(h) / ".claude" / "skills" / "larga"
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text("---\nname: larga\ndescription: " + "x" * 1000 + "\n---\n", encoding="utf-8")
            res = mc.medir(Path(p), Path(h))
            self.assertEqual(len(res["recortes"]), 1)
            self.assertGreater(res["recortes"][0]["ahorro_tokens"], 150)


class TestLinea(unittest.TestCase):
    def test_cli_json(self):
        r = subprocess.run(
            [sys.executable, str(AQUI / "medir_contexto.py"), "--proyecto", str(PROYECTO),
             "--inicio", str(HOME), "--json"],
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        datos = json.loads(r.stdout)
        self.assertTrue(datos["aproximado"])

    def test_cli_texto(self):
        r = subprocess.run(
            [sys.executable, str(AQUI / "medir_contexto.py"), "--proyecto", str(PROYECTO),
             "--inicio", str(HOME)],
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("APROXIMADA", r.stdout)
        self.assertIn("/context", r.stdout)

    def test_cli_argumento_invalido_falla(self):
        r = subprocess.run([sys.executable, str(AQUI / "medir_contexto.py"), "--no-existe"],
                           capture_output=True, encoding="utf-8")
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
