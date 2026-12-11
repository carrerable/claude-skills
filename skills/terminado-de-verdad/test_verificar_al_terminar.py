import json
import os
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(AQUI, "verificar_al_terminar.py")
VERIFY = "python -B -m unittest discover"


def usuario(texto):
    return {"type": "user", "message": {"role": "user", "content": texto}}


def resultado_herramienta():
    return {
        "type": "user",
        "message": {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}],
        },
    }


def herramienta(nombre, **entrada):
    return {
        "type": "assistant",
        "message": {
            "role": "assistant",
            "content": [{"type": "tool_use", "id": "x", "name": nombre, "input": entrada}],
        },
    }


def editar(ruta="app.py"):
    return herramienta("Edit", file_path=ruta, old_string="a", new_string="b")


def correr(comando=VERIFY, nombre="Bash"):
    return herramienta(nombre, command=comando)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = self.tmp.name
        self.transcript = os.path.join(self.carpeta, "t.jsonl")

    def claude_md(self, texto):
        with open(os.path.join(self.carpeta, "CLAUDE.md"), "w", encoding="utf-8") as f:
            f.write(texto)

    def escribir(self, entradas):
        with open(self.transcript, "w", encoding="utf-8") as f:
            for e in entradas:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")

    def ejecutar(self, extra=None, stdin_crudo=None):
        datos = {"transcript_path": self.transcript, "cwd": self.carpeta}
        datos.update(extra or {})
        entrada = stdin_crudo if stdin_crudo is not None else json.dumps(datos)
        p = subprocess.run(
            [sys.executable, "-B", HOOK],
            input=entrada, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else None


class TestHook(Base):
    def setUp(self):
        super().setUp()
        self.claude_md(f"# Proyecto\n\n## Comandos\nverify: {VERIFY}\n")

    def test_edito_y_verifico_no_bloquea(self):
        self.escribir([usuario("arregla"), editar(), resultado_herramienta(), correr()])
        self.assertIsNone(self.ejecutar())

    def test_edito_y_no_verifico_bloquea(self):
        self.escribir([usuario("arregla"), editar(), resultado_herramienta()])
        r = self.ejecutar()
        self.assertEqual(r["decision"], "block")
        self.assertIn(VERIFY, r["reason"])
        self.assertIn("Antes de terminar corre la verificación del proyecto", r["reason"])

    def test_solo_docs_no_bloquea(self):
        self.escribir([usuario("docs"), editar("README.md"), editar("notas.txt")])
        self.assertIsNone(self.ejecutar())

    def test_docs_y_codigo_bloquea(self):
        self.escribir([usuario("x"), editar("README.md"), editar("app.py")])
        self.assertEqual(self.ejecutar()["decision"], "block")

    def test_stop_hook_active_no_bloquea(self):
        self.escribir([usuario("arregla"), editar()])
        self.assertIsNone(self.ejecutar({"stop_hook_active": True}))

    def test_sin_verify_en_claude_md_no_bloquea(self):
        self.claude_md("# Proyecto\nsin comando\n")
        self.escribir([usuario("arregla"), editar()])
        self.assertIsNone(self.ejecutar())

    def test_sin_claude_md_no_bloquea(self):
        os.remove(os.path.join(self.carpeta, "CLAUDE.md"))
        self.escribir([usuario("arregla"), editar()])
        self.assertIsNone(self.ejecutar())

    def test_transcript_corrupto_no_bloquea(self):
        with open(self.transcript, "wb") as f:
            f.write(b"\xff\xfe esto no es json\n{rota\n")
        self.assertIsNone(self.ejecutar())

    def test_transcript_inexistente_no_bloquea(self):
        self.assertIsNone(self.ejecutar())

    def test_stdin_basura_no_bloquea(self):
        self.assertIsNone(self.ejecutar(stdin_crudo="esto no es json"))
        self.assertIsNone(self.ejecutar(stdin_crudo=""))

    def test_verifico_antes_de_la_ultima_edicion_bloquea(self):
        self.escribir([usuario("x"), editar(), correr(), editar("otro.py")])
        self.assertEqual(self.ejecutar()["decision"], "block")

    def test_edicion_de_turno_anterior_no_cuenta(self):
        self.escribir([usuario("uno"), editar(), usuario("dos, solo pregunta")])
        self.assertIsNone(self.ejecutar())

    def test_tool_result_no_cuenta_como_mensaje_del_usuario(self):
        self.escribir([usuario("x"), editar(), resultado_herramienta(), herramienta("Read", file_path="a.py"), resultado_herramienta()])
        self.assertEqual(self.ejecutar()["decision"], "block")

    def test_powershell_cuenta_como_verificacion(self):
        self.escribir([usuario("x"), editar(), correr(f"cd app; {VERIFY}", "PowerShell")])
        self.assertIsNone(self.ejecutar())

    def test_otro_comando_no_cuenta_como_verificacion(self):
        self.escribir([usuario("x"), editar(), correr("ls -la")])
        self.assertEqual(self.ejecutar()["decision"], "block")

    def test_write_multiedit_notebook_cuentan_como_edicion(self):
        for h, k in (("Write", "file_path"), ("MultiEdit", "file_path"), ("NotebookEdit", "notebook_path")):
            with self.subTest(h=h):
                self.escribir([usuario("x"), herramienta(h, **{k: "a.py"})])
                self.assertEqual(self.ejecutar()["decision"], "block")

    def test_transcript_con_bom_y_lineas_vacias(self):
        with open(self.transcript, "w", encoding="utf-8-sig") as f:
            f.write(json.dumps(usuario("x")) + "\n\n" + json.dumps(editar()) + "\n")
        self.assertEqual(self.ejecutar()["decision"], "block")


    def test_ruta_con_acentos_en_utf8_crudo(self):
        sub = os.path.join(self.carpeta, "José Núñez")
        os.makedirs(sub)
        with open(os.path.join(sub, "CLAUDE.md"), "w", encoding="utf-8") as f:
            f.write(f"verify: {VERIFY}\n")
        self.escribir([usuario("x"), editar()])
        entrada = json.dumps(
            {"transcript_path": self.transcript, "cwd": sub}, ensure_ascii=False
        ).encode("utf-8")
        p = subprocess.run([sys.executable, "-B", HOOK], input=entrada, capture_output=True)
        self.assertEqual(json.loads(p.stdout)["decision"], "block")

    def test_claude_md_en_carpeta_padre_bloquea(self):
        sub = os.path.join(self.carpeta, "app", "src")
        os.makedirs(sub)
        self.escribir([usuario("x"), editar()])
        r = self.ejecutar({"cwd": sub})
        self.assertEqual(r["decision"], "block")

    def test_sin_claude_md_hasta_la_raiz_no_bloquea(self):
        os.remove(os.path.join(self.carpeta, "CLAUDE.md"))
        sub = os.path.join(self.carpeta, "app", "src")
        os.makedirs(sub)
        self.escribir([usuario("x"), editar()])
        self.assertIsNone(self.ejecutar({"cwd": sub}))


class TestLeerVerify(Base):
    def setUp(self):
        super().setUp()
        sys.path.insert(0, AQUI)
        import verificar_al_terminar as v
        self.v = v

    def test_formatos_de_la_linea(self):
        casos = {
            "verify: npm test": "npm test",
            "- verify: `npm test`": "npm test",
            "- **verify**: `powershell -File herramientas\\verify.ps1` (corre todo)": "powershell -File herramientas\\verify.ps1",
            "Verify: pytest -q": "pytest -q",
        }
        for linea, esperado in casos.items():
            with self.subTest(linea=linea):
                self.claude_md("# x\n" + linea + "\n")
                self.assertEqual(self.v.leer_comando_verify(self.carpeta), esperado)

    def test_marcador_sin_rellenar_se_ignora(self):
        self.claude_md("verify: <comando>\n")
        self.assertIsNone(self.v.leer_comando_verify(self.carpeta))


if __name__ == "__main__":
    unittest.main()
