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


def escribir(ruta, texto):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def crear_plugin(raiz, nombre):
    base = Path(raiz) / "cache" / nombre
    escribir(base / "skills" / "s1" / "SKILL.md", "---\nname: s1\ndescription: Skill del plugin.\n---\n")
    escribir(base / "agents" / "a1.md", "---\nname: a1\ndescription: Agente del plugin.\n---\n")
    escribir(base / "commands" / "c1.md", "---\ndescription: Comando del plugin.\n---\ncuerpo")
    return base


class TestPlugins(unittest.TestCase):
    def preparar(self, h, habilitado):
        base = crear_plugin(Path(h) / "plugs", "demo")
        escribir(Path(h) / ".claude" / "settings.json",
                 json.dumps({"enabledPlugins": {"demo@mercado": habilitado}}))
        escribir(Path(h) / ".claude" / "plugins" / "installed_plugins.json",
                 json.dumps({"version": 2, "plugins": {"demo@mercado": [{"installPath": str(base)}]}}))

    def test_plugin_habilitado_se_cuenta(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self.preparar(h, True)
            cats = sorted(i["categoria"] for i in mc.medir(Path(p), Path(h))["items"])
            self.assertEqual(cats, ["agente (plugin demo)", "comando (plugin demo)", "skill (plugin demo)"])

    def test_plugin_deshabilitado_no_se_cuenta(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self.preparar(h, False)
            self.assertEqual(mc.medir(Path(p), Path(h))["items"], [])

    def test_proyecto_local_manda_sobre_home(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self.preparar(h, True)
            escribir(Path(p) / ".claude" / "settings.local.json",
                     json.dumps({"enabledPlugins": {"demo@mercado": False}}))
            self.assertEqual(mc.medir(Path(p), Path(h))["items"], [])

    def test_sin_installed_plugins_no_falla(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            escribir(Path(h) / ".claude" / "settings.json",
                     json.dumps({"enabledPlugins": {"demo@mercado": True}}))
            self.assertEqual(mc.medir(Path(p), Path(h))["items"], [])

    def test_install_path_inexistente_no_falla(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self.preparar(h, True)
            escribir(Path(h) / ".claude" / "plugins" / "installed_plugins.json",
                     json.dumps({"plugins": {"demo@mercado": [{"installPath": str(Path(h) / "no-existe")}]}}))
            self.assertEqual(mc.medir(Path(p), Path(h))["items"], [])

    def _plugin_con_manifiesto(self, h, declarado, carpeta_skill):
        base = Path(h) / "plugs" / "demo"
        escribir(base / carpeta_skill / "x" / "SKILL.md", "---\nname: x\ndescription: Skill x.\n---\ncuerpo")
        escribir(base / ".claude-plugin" / "plugin.json", json.dumps({"skills": declarado}))
        escribir(Path(h) / ".claude" / "settings.json",
                 json.dumps({"enabledPlugins": {"demo@mercado": True}}))
        escribir(Path(h) / ".claude" / "plugins" / "installed_plugins.json",
                 json.dumps({"version": 2, "plugins": {"demo@mercado": [{"installPath": str(base)}]}}))

    def _skills_plugin(self, p, h):
        return [i for i in mc.medir(Path(p), Path(h))["items"] if i["categoria"] == "skill (plugin demo)"]

    def test_plugin_json_ruta_declarada_se_cuenta_una_vez(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self._plugin_con_manifiesto(h, "./.claude/skills/", ".claude/skills")
            self.assertEqual(len(self._skills_plugin(p, h)), 1)

    def test_plugin_json_ruta_fuera_de_la_raiz_no_se_cuenta(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self._plugin_con_manifiesto(h, "../fuera", "../fuera")
            self.assertEqual(self._skills_plugin(p, h), [])

    def test_plugin_json_ruta_igual_a_la_por_defecto_no_duplica(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            self._plugin_con_manifiesto(h, "./skills", "skills")
            self.assertEqual(len(self._skills_plugin(p, h)), 1)

    def test_comandos_globales_y_de_proyecto(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            escribir(Path(h) / ".claude" / "commands" / "x.md", "---\ndescription: Hace x.\n---\n")
            escribir(Path(p) / ".claude" / "commands" / "y.md", "---\ndescription: Hace y.\n---\n")
            cats = sorted(i["categoria"] for i in mc.medir(Path(p), Path(h))["items"])
            self.assertEqual(cats, ["comando (global)", "comando (proyecto)"])


class TestCarpetasYReglas(unittest.TestCase):
    def test_claude_md_de_carpetas_superiores(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as t:
            escribir(Path(t) / "CLAUDE.md", "regla del padre")
            escribir(Path(t) / "CLAUDE.local.md", "local del padre")
            proyecto = Path(t) / "sub" / "proy"
            proyecto.mkdir(parents=True)
            items = mc.medir(proyecto, Path(h))["items"]
            sup = [i for i in items if i["categoria"] == "CLAUDE.md (carpeta superior)"]
            rutas = {Path(i["ruta"]).name for i in sup if Path(i["ruta"]).parent == Path(t).resolve() or Path(i["ruta"]).parent == Path(t)}
            self.assertEqual(rutas, {"CLAUDE.md", "CLAUDE.local.md"})

    def test_reglas_sin_paths_se_cuentan_y_con_paths_no(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            escribir(Path(h) / ".claude" / "rules" / "g.md", "regla global")
            escribir(Path(p) / ".claude" / "rules" / "sub" / "a.md", "regla proyecto")
            escribir(Path(p) / ".claude" / "rules" / "b.md", "---\npaths:\n  - src/**\n---\nsolo bajo demanda")
            cats = sorted(i["categoria"] for i in mc.medir(Path(p), Path(h))["items"]
                          if i["categoria"].startswith("regla"))
            self.assertEqual(cats, ["regla (global)", "regla (proyecto)"])


class TestHonestidad(unittest.TestCase):
    def test_recortes_marcan_tipo(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            escribir(Path(p) / "CLAUDE.md", "x" * 4000)
            escribir(Path(h) / ".claude" / "skills" / "l" / "SKILL.md",
                     "---\nname: l\ndescription: " + "y" * 1000 + "\n---\n")
            tipos = {r["tipo"] for r in mc.medir(Path(p), Path(h))["recortes"]}
            self.assertEqual(tipos, {"hipotetico", "calculado"})

    def test_memoria_se_limita_a_200_lineas(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as p:
            d = Path(h) / ".claude" / "projects" / mc.slug_proyecto(Path(p)).lower() / "memory"
            escribir(d / "MEMORY.md", "\n".join("linea %d" % n for n in range(500)))
            mem = [i for i in mc.medir(Path(p), Path(h))["items"] if i["categoria"] == "memoria"][0]
            self.assertLessEqual(mem["caracteres"], len("\n".join("linea %d" % n for n in range(200))))
            self.assertIn("200 líneas", mem["nota"])

    def test_texto_total_aclara_carga_fija(self):
        r = subprocess.run([sys.executable, str(AQUI / "medir_contexto.py"), "--proyecto", str(PROYECTO),
                            "--inicio", str(HOME)], capture_output=True, encoding="utf-8")
        self.assertIn("sin carga fija de Claude Code", r.stdout)
        self.assertIn("hipotéticos", r.stdout)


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
