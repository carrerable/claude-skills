import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import empaquetar_release as er


def _crear(base, archivos):
    for rel, texto in archivos.items():
        ruta = os.path.join(base, *rel.split("/"))
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)


class PaqueteTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.skills = os.path.join(self._t.name, "skills")
        self.dist = os.path.join(self._t.name, "dist")
        _crear(self.skills, {
            "simple/SKILL.md": "---\nname: simple\n---\nhola\n",
            "mixta/SKILL.md": "x",
            "mixta/README.md": "r",
            "mixta/herramienta.py": "print(1)\n",
            "mixta/THIRD-PARTY-NOTICES.md": "n",
            "mixta/test_herramienta.py": "t",
            "mixta/tests/test_a.py": "t",
            "mixta/tests_datos/x.json": "{}",
            "mixta/evals/disparo.json": "[]",
            "mixta/__pycache__/h.cpython-311.pyc": "b",
            "mixta/.DS_Store": "b",
            "mixta/datos/patrones.md": "p",
            "revisar-skill-ajena/SKILL.md": "s",
            "revisar-skill-ajena/README.md": "r",
            "revisar-skill-ajena/revisar_skill.py": "p",
            "revisar-skill-ajena/otro.py": "no",
            "revisar-skill-ajena/tests/t.py": "no",
        })

    def test_solo_skill_md_genera_md(self):
        ruta = er.empaquetar("simple", self.dist, self.skills)
        self.assertTrue(ruta.endswith("simple.md"))
        with open(ruta, "rb") as f:
            self.assertEqual(f.read(), b"---\nname: simple\n---\nhola\n")

    def test_excluye_tests_evals_y_basura(self):
        ruta = er.empaquetar("mixta", self.dist, self.skills)
        self.assertTrue(ruta.endswith("mixta.zip"))
        nombres = zipfile.ZipFile(ruta).namelist()
        self.assertEqual(nombres, sorted(nombres))
        self.assertEqual(nombres, [
            "mixta/README.md", "mixta/SKILL.md", "mixta/THIRD-PARTY-NOTICES.md",
            "mixta/datos/patrones.md", "mixta/herramienta.py"])

    def test_revisar_skill_ajena_lista_fija(self):
        ruta = er.empaquetar("revisar-skill-ajena", self.dist, self.skills)
        nombres = zipfile.ZipFile(ruta).namelist()
        self.assertEqual(nombres, [
            "revisar-skill-ajena/README.md", "revisar-skill-ajena/SKILL.md",
            "revisar-skill-ajena/revisar_skill.py"])

    def test_zip_reproducible_y_carpeta_raiz(self):
        a = er.empaquetar("mixta", os.path.join(self.dist, "a"), self.skills)
        b = er.empaquetar("mixta", os.path.join(self.dist, "b"), self.skills)
        with open(a, "rb") as fa, open(b, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())
        for zi in zipfile.ZipFile(a).infolist():
            self.assertTrue(zi.filename.startswith("mixta/"))
            self.assertEqual(zi.date_time, er.FECHA_ZIP)

    def test_sin_skill_md_falla(self):
        _crear(self.skills, {"vacia/otro.md": "x"})
        with self.assertRaises(ValueError):
            er.empaquetar("vacia", self.dist, self.skills)


class RepoRealTests(unittest.TestCase):
    def test_paquetes_reales_sin_tests_ni_evals(self):
        with tempfile.TemporaryDirectory() as d:
            for slug in ("humanizar-es", "dieta-de-contexto", "taller-de-skills"):
                ruta = er.empaquetar(slug, d)
                if ruta.endswith(".zip"):
                    for n in zipfile.ZipFile(ruta).namelist():
                        partes = n.split("/")
                        self.assertFalse({"tests", "evals", "tests_datos", "__pycache__"} & set(partes), n)
                        self.assertFalse(partes[-1].startswith("test_"), n)


class FalsoPositivoTests(unittest.TestCase):
    def test_rojo_solo_en_archivo_aceptado(self):
        j = '{"hallazgos":[{"severidad":"ROJO","archivo":"a/b.ps1"},{"severidad":"AMARILLO","archivo":"x"}]}'
        self.assertTrue(er._rojos_solo_en(j, "a/b.ps1"))
        self.assertFalse(er._rojos_solo_en(j, "otro"))
        self.assertFalse(er._rojos_solo_en("no json", "a/b.ps1"))


if __name__ == "__main__":
    unittest.main()
