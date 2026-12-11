import io
import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import detectar_patrones as dp  # noqa: E402


def conteo(texto, pid):
    res = dp.analizar(texto)
    return next(r["conteo"] for r in res["patrones"] if r["id"] == pid)


HUMANO = (
    "Ayer fui al taller a recoger la camioneta. El mecánico me dijo que el cambio de aceite "
    "costaba 850 pesos y que los frenos aguantaban otros dos meses. Le pagué en efectivo, "
    "le pedí la factura y me fui a comer con mi hermano. Quedamos en vernos el jueves a las 10:30."
)


class Positivos(unittest.TestCase):
    def test_es_importante_destacar(self):
        self.assertEqual(conteo("Es importante destacar que el plan cambió.", "es_importante"), 1)
        self.assertEqual(conteo("Cabe mencionar que llegó tarde.", "es_importante"), 1)
        self.assertEqual(conteo("Vale la pena señalar el costo.", "es_importante"), 1)

    def test_apertura_y_cierre(self):
        self.assertEqual(conteo("En el mundo actual todo cambia.", "apertura_mundo"), 1)
        self.assertEqual(conteo("En un mundo cada vez más conectado, vendemos.", "apertura_mundo"), 1)
        self.assertEqual(conteo("En resumen, funciona.", "cierre_resumen"), 1)
        self.assertEqual(conteo("En definitiva, sirve.", "cierre_resumen"), 1)

    def test_verbo_vacio(self):
        self.assertEqual(conteo("Vamos a realizar una revisión del código.", "verbo_vacio"), 1)
        self.assertEqual(conteo("Se llevó a cabo el monitoreo.", "llevar_a_cabo"), 1)

    def test_calcos(self):
        self.assertEqual(conteo("Eso juega un rol clave. No hace sentido.", "calco_ingles"), 2)
        self.assertEqual(conteo("Lo hicimos en orden a cumplir.", "calco_ingles"), 1)

    def test_gerundio_cola(self):
        self.assertEqual(conteo("Lanzó la app, permitiendo que todos entren.", "gerundio_cola"), 1)

    def test_no_solo_sino(self):
        self.assertEqual(conteo("No solo ahorra tiempo, sino también dinero.", "no_solo_sino"), 1)
        self.assertEqual(conteo("No es una herramienta, es un aliado.", "no_solo_sino"), 1)

    def test_palabras_moda_y_publicidad(self):
        self.assertEqual(conteo("Vamos a potenciar el ecosistema y desbloquear valor.", "palabras_moda"), 3)
        self.assertEqual(conteo("Una experiencia única e inigualable.", "lenguaje_publicitario"), 2)

    def test_resto_chat(self):
        self.assertEqual(conteo("¡Excelente pregunta! Espero que te sirva.", "resto_chat"), 2)

    def test_emojis_vinetas(self):
        txt = "- 🚀 Rápido\n- ✅ Seguro\n## 💡 Ideas\nTexto normal."
        self.assertEqual(conteo(txt, "emoji_vinetas"), 3)

    def test_vosotros(self):
        self.assertEqual(conteo("Vosotros podéis venir y tenéis tiempo.", "peninsular"), 3)

    def test_guion_largo_exceso(self):
        txt = " ".join(["palabra"] * 60) + " — uno — dos — tres — cuatro — cinco — seis."
        self.assertGreaterEqual(conteo(txt, "guion_largo"), 3)

    def test_dos_puntos_exceso(self):
        txt = "Hay tres cosas: la primera: casa. Segunda: perro. Tercera: gato. Cuarta: luz."
        self.assertGreaterEqual(conteo(txt, "dos_puntos"), 3)

    def test_titulo_ingles(self):
        self.assertEqual(conteo("## Cómo Mejorar Tu Estrategia De Ventas\nTexto.", "titulo_ingles"), 1)

    def test_negritas_exceso(self):
        txt = "**a** **b** **c** **d** **e** texto corto."
        self.assertGreaterEqual(conteo(txt, "negritas"), 3)


class Negativos(unittest.TestCase):
    def test_texto_humano_limpio(self):
        res = dp.analizar(HUMANO)
        self.assertEqual(res["total_hallazgos"], 0, res["patrones"])
        self.assertEqual(res["puntuacion_por_100_palabras"], 0.0)

    def test_parrafo_natural_no_marca_falsos_positivos(self):
        txt = ("Ayer llegué tarde a la oficina porque el metro se detuvo veinte minutos. "
               "En la actualidad casi nadie lleva paraguas, pero yo siempre cargo uno. "
               "La realidad es que me lo dejé en casa de mi hermana. Para entrar al sistema "
               "necesitas tu usuario y la clave que te llegó al correo.")
        for pid in ("apertura_mundo", "contrario_inexistente", "sabiduria_vacia"):
            self.assertEqual(conteo(txt, pid), 0, pid)
        self.assertEqual(conteo("No me malinterpretes, seamos honestos.", "contrario_inexistente"), 2)

    def test_aviso_heuristico(self):
        self.assertIn("heurístico", dp.analizar("Hola.")["aviso"])

    def test_citas_no_marcan(self):
        txt = 'Ella escribió «es importante destacar que en resumen todo cambia» y se fue.'
        res = dp.analizar(txt)
        self.assertEqual(res["total_hallazgos"], 0)
        txt2 = 'Dijo: "En el mundo actual es importante destacar esto".'
        self.assertEqual(dp.analizar(txt2)["total_hallazgos"], 0)
        self.assertEqual(dp.analizar("> En resumen, esto es una cita.\nTexto.")["total_hallazgos"], 0)

    def test_codigo_y_urls_no_marcan(self):
        txt = "Mira `realizar una revisión` y https://ejemplo.com/en-resumen y\n```\nen conclusión\n```\nlisto."
        self.assertEqual(dp.analizar(txt)["total_hallazgos"], 0)

    def test_horas_no_son_dos_puntos(self):
        self.assertEqual(conteo("Nos vemos a las 10:30 y luego a las 11:45 y a las 12:15 y a las 1:00.", "dos_puntos"), 0)

    def test_titulo_normal_no_marca(self):
        self.assertEqual(conteo("## Cómo mejorar tu estrategia de ventas\nTexto.", "titulo_ingles"), 0)

    def test_una_negrita_y_un_guion_son_normales(self):
        self.assertEqual(conteo("Esto es **importante** y punto.", "negritas"), 0)
        self.assertEqual(conteo("Llegó — por fin — a casa.", "guion_largo"), 0)

    def test_latino_no_marca_peninsular(self):
        self.assertEqual(conteo("Ustedes pueden venir y tienen tiempo.", "peninsular"), 0)

    def test_vacio(self):
        res = dp.analizar("")
        self.assertEqual(res["palabras"], 0)
        self.assertEqual(res["puntuacion_por_100_palabras"], 0.0)


class AcentosYMayusculas(unittest.TestCase):
    def test_mayusculas(self):
        self.assertEqual(conteo("EN RESUMEN, listo. Cabe Mencionar esto.", "cierre_resumen"), 1)
        self.assertEqual(conteo("CABE MENCIONAR que sí.", "es_importante"), 1)

    def test_descompuestos_nfd(self):
        txt = unicodedata.normalize("NFD", "Vamos a realizar una revisión. En conclusión, sí.")
        self.assertEqual(conteo(txt, "verbo_vacio"), 1)
        self.assertEqual(conteo(txt, "cierre_resumen"), 1)

    def test_puntuacion_sube_con_patrones(self):
        sucio = "En el mundo actual es importante destacar que, en resumen, hay que potenciar el ecosistema."
        self.assertGreater(dp.analizar(sucio)["puntuacion_por_100_palabras"], 20)


class Cli(unittest.TestCase):
    def correr(self, *args, entrada=None):
        return subprocess.run([sys.executable, os.path.join(AQUI, "detectar_patrones.py"), *args],
                              input=entrada, capture_output=True, timeout=30)

    def test_archivo_y_json(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "t.md")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write("En resumen, es importante destacar el plan.")
            r = self.correr(ruta, "--json")
            self.assertEqual(r.returncode, 0)
            datos = json.loads(r.stdout.decode("utf-8"))
            self.assertEqual(datos["total_hallazgos"], 2)

    def test_stdin_tabla(self):
        r = self.correr("-", entrada="En resumen, listo.".encode("utf-8"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("cierre_resumen", r.stdout.decode("utf-8"))

    def test_archivo_inexistente_falla(self):
        r = self.correr("no-existe-xyz.md")
        self.assertEqual(r.returncode, 2)

    def test_bom_ok(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "b.md")
            with open(ruta, "wb") as f:
                f.write(b"\xef\xbb\xbfEn resumen, listo.")
            r = self.correr(ruta, "--json")
            self.assertEqual(json.loads(r.stdout.decode("utf-8"))["total_hallazgos"], 1)


if __name__ == "__main__":
    unittest.main()
