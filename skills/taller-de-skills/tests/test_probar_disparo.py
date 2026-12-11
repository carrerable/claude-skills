import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import probar_disparo as p  # noqa: E402

FIX = AQUI / "fixtures"


def lineas(nombre):
    return (FIX / nombre).read_text(encoding="utf-8").splitlines()


def item(frase, *disparos):
    return {"frase": frase, "corridas": [{"estado": "ok", "disparo": d} for d in disparos]}


class TestDeteccion(unittest.TestCase):
    def test_skill_invocada(self):
        ok, ev = p.detectar_disparo(lineas("con_skill.jsonl"), "mi-skill")
        self.assertTrue(ok)
        self.assertIn("Skill", ev)

    def test_skill_con_prefijo_de_plugin(self):
        ls = ['{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"plugin:mi-skill"}}]}}']
        self.assertTrue(p.detectar_disparo(ls, "mi-skill")[0])

    def test_read_del_skill_md(self):
        ok, ev = p.detectar_disparo(lineas("con_read.jsonl"), "mi-skill")
        self.assertTrue(ok)
        self.assertIn("Read", ev)

    def test_sin_disparo(self):
        self.assertFalse(p.detectar_disparo(lineas("sin_disparo.jsonl"), "mi-skill")[0])

    def test_salida_vacia_o_basura(self):
        self.assertFalse(p.detectar_disparo([], "mi-skill")[0])
        self.assertFalse(p.detectar_disparo(["no json", "{roto"], "mi-skill")[0])

    def test_info_init(self):
        info = p.info_init(lineas("con_skill.jsonl"))
        self.assertEqual(info["skills"], ["mi-skill", "debug"])
        self.assertEqual(info["plugins"], ["cc-plugin-verbs"])

    def test_comando_lleva_aislamiento_y_modelo(self):
        cmd = p.construir_comando("claude", "hola", "sonnet")
        self.assertIn("--setting-sources", cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(cmd[cmd.index("--model") + 1], "sonnet")
        self.assertIn("stream-json", cmd)


class TestEvaluar(unittest.TestCase):
    def test_cumple_5_de_6_sin_falsos_positivos(self):
        r = {"debe": [item(f"d{i}", True) for i in range(5)] + [item("d5", False)],
             "no_debe": [item(f"n{i}", False) for i in range(4)]}
        res = p.evaluar(r)
        self.assertTrue(res["cumple"])
        self.assertEqual((res["aciertos"], res["fallos"], res["falsos_positivos"]), (5, 1, 0))

    def test_no_cumple_con_4_de_6(self):
        r = {"debe": [item(f"d{i}", True) for i in range(4)] + [item("a", False), item("b", False)],
             "no_debe": [item("n", False)]}
        self.assertFalse(p.evaluar(r)["cumple"])

    def test_un_falso_positivo_no_cumple(self):
        r = {"debe": [item(f"d{i}", True) for i in range(6)],
             "no_debe": [item("n1", False), item("n2", True)]}
        res = p.evaluar(r)
        self.assertFalse(res["cumple"])
        self.assertEqual(res["falsos_positivos"], 1)

    def test_repeticiones_por_mayoria(self):
        r = {"debe": [item("d", True, True, False)] * 6, "no_debe": [item("n", True, False, False)]}
        res = p.evaluar(r)
        self.assertTrue(res["cumple"])

    def test_error_no_cumple(self):
        r = {"debe": [item(f"d{i}", True) for i in range(6)],
             "no_debe": [{"frase": "n", "corridas": [{"estado": "error", "error": "timeout"}]}]}
        res = p.evaluar(r)
        self.assertEqual(res["errores"], 1)
        self.assertFalse(res["cumple"])

    def test_informe_contiene_veredictos(self):
        r = {"debe": [item("quiero crear una skill", True)], "no_debe": [item("hola", True)]}
        res = p.evaluar(r)
        md = p.informe_md("mi-skill", "sonnet", 1, r, res, {"skills": ["mi-skill"], "plugins": []})
        self.assertIn("FALSO POSITIVO", md)
        self.assertIn("NO CUMPLE", md)


def _proc(stdout):
    return subprocess.CompletedProcess(args=[], returncode=1, stdout=stdout, stderr="")


def _result(subtype, texto, is_error=True):
    return json.dumps({"type": "result", "subtype": subtype, "is_error": is_error, "result": texto})


class TestErroresDeSesion(unittest.TestCase):
    def correr(self, stdout):
        with mock.patch("probar_disparo.subprocess.run", return_value=_proc(stdout)):
            return p.correr_frase("claude", "hola", "sonnet", Path("."), "mi-skill", 10)

    def test_sin_sesion_es_error_no_fallo(self):
        r = self.correr(_result("success", "Not logged in - Please run /login"))
        self.assertEqual(r["estado"], "error")
        self.assertIn("sesión", r["error"])

    def test_sin_sesion_por_stdout_sin_json(self):
        r = self.correr("Not logged in · Please run /login")
        self.assertEqual(r["estado"], "error")
        self.assertIn("sesión", r["error"])

    def test_sin_json_ni_palabras_de_sesion_mantiene_mensaje(self):
        r = self.correr("algo raro")
        self.assertEqual(r["estado"], "error")
        self.assertIn("sin salida stream-json", r["error"])

    def test_max_turns_con_skill_sigue_siendo_acierto(self):
        skill = ('{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill",'
                 '"input":{"skill":"mi-skill"}}]}}')
        r = self.correr(skill + "\n" + _result("error_max_turns", ""))
        self.assertEqual(r["estado"], "ok")
        self.assertTrue(r["disparo"])

    def test_error_de_cupo(self):
        r = self.correr(_result("success", "Claude usage limit reached"))
        self.assertEqual(r["estado"], "error")
        self.assertIn("cupo", r["error"])


class TestCarga(unittest.TestCase):
    def test_disparo_json_valido_e_invalido(self):
        with tempfile.TemporaryDirectory() as t:
            ok = Path(t) / "ok.json"
            ok.write_text(json.dumps({"debe": ["a"], "no_debe": ["b"]}), encoding="utf-8")
            self.assertEqual(p.cargar_frases(ok), {"debe": ["a"], "no_debe": ["b"]})
            mal = Path(t) / "mal.json"
            mal.write_text(json.dumps({"debe": "a"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                p.cargar_frases(mal)

    def test_sandbox_copia_la_skill_sin_evals(self):
        with tempfile.TemporaryDirectory() as t:
            origen = Path(t) / "mi-skill"
            (origen / "evals").mkdir(parents=True)
            (origen / "SKILL.md").write_text("---\nname: mi-skill\n---\n", encoding="utf-8")
            (origen / "evals" / "x.json").write_text("{}", encoding="utf-8")
            destino = Path(t) / "sb"
            destino.mkdir()
            slug = p.preparar_sandbox(origen, destino)
            self.assertEqual(slug, "mi-skill")
            self.assertTrue((destino / ".claude" / "skills" / "mi-skill" / "SKILL.md").is_file())
            self.assertFalse((destino / ".claude" / "skills" / "mi-skill" / "evals").exists())


if __name__ == "__main__":
    unittest.main()
