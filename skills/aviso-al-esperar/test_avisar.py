import datetime
import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avisar

AQUI = os.path.dirname(os.path.abspath(__file__))


def todo(_):
    return "/bin/x"


def nada(_):
    return None


class TestPlataforma(unittest.TestCase):
    def test_windows_usa_powershell_oculto(self):
        c = avisar.construir_comandos("win32", nada, "T", "M")
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0][0][0], "powershell.exe")
        self.assertIn("Hidden", c[0][0])
        self.assertEqual(c[0][1]["AVISO_MENSAJE"], "M")

    def test_windows_mensaje_no_va_en_el_script(self):
        c = avisar.construir_comandos("win32", nada, "T", "'; calc; '")
        self.assertNotIn("calc", " ".join(c[0][0]))

    def test_mac_con_herramientas(self):
        c = avisar.construir_comandos("darwin", todo, "T", "M")
        self.assertEqual([x[0][0] for x in c], ["osascript", "afplay"])

    def test_mac_solo_sonido(self):
        c = avisar.construir_comandos("darwin", todo, "T", "M", solo_sonido=True)
        self.assertEqual([x[0][0] for x in c], ["afplay"])

    def test_linux_con_todo(self):
        c = avisar.construir_comandos("linux", todo, "T", "M", existe=lambda p: True)
        self.assertEqual([x[0][0] for x in c], ["notify-send", "paplay"])

    def test_linux_aplay_si_no_hay_paplay(self):
        w = lambda n: "/x" if n in ("aplay", "notify-send") else None
        c = avisar.construir_comandos("linux", w, "T", "M", existe=lambda p: True)
        self.assertEqual([x[0][0] for x in c], ["notify-send", "aplay"])

    def test_linux_sin_nada_es_vacio(self):
        self.assertEqual(avisar.construir_comandos("linux", nada, "T", "M", existe=lambda p: True), [])

    def test_linux_sin_archivo_de_sonido(self):
        c = avisar.construir_comandos("linux", todo, "T", "M", existe=lambda p: False)
        self.assertEqual([x[0][0] for x in c], ["notify-send"])


class TestEntrada(unittest.TestCase):
    def test_vacio_y_corrupto(self):
        for t in ("", "   ", "{no json", "[1,2]", "null", None):
            self.assertEqual(avisar.leer_evento(t), {})

    def test_leer_stdin_utf8_aunque_la_consola_sea_cp1252(self):
        crudo = io.TextIOWrapper(io.BytesIO('{"message":"Atención"}'.encode("utf-8")), encoding="cp1252")
        with mock.patch.object(sys, "stdin", crudo):
            self.assertEqual(avisar._leer_stdin(), '{"message":"Atención"}')

    def test_mensajes(self):
        self.assertEqual(avisar.mensaje_para({"hook_event_name": "Stop"}), "Terminó")
        self.assertEqual(avisar.mensaje_para({"hook_event_name": "Notification"}), "Te está esperando")
        self.assertEqual(avisar.mensaje_para({"message": "Claude necesita permiso"}), "Claude necesita permiso")
        self.assertEqual(len(avisar.mensaje_para({"message": "x" * 999})), avisar.MAX_MENSAJE)
        self.assertEqual(avisar.mensaje_para({"message": 5}), "Te está esperando")


class TestSilencio(unittest.TestCase):
    def h(self, hh, mm):
        return datetime.datetime(2026, 1, 1, hh, mm)

    def test_rango_normal(self):
        self.assertTrue(avisar.en_silencio("13:00-15:00", self.h(14, 0)))
        self.assertFalse(avisar.en_silencio("13:00-15:00", self.h(15, 0)))

    def test_cruza_medianoche(self):
        self.assertTrue(avisar.en_silencio("22:00-07:00", self.h(23, 30)))
        self.assertTrue(avisar.en_silencio("22:00-07:00", self.h(6, 59)))
        self.assertFalse(avisar.en_silencio("22:00-07:00", self.h(12, 0)))

    def test_mal_escrito_no_silencia(self):
        for r in ("", "abc", "25:00-26:00", "10:00", "10:00-10:00"):
            self.assertFalse(avisar.en_silencio(r, self.h(10, 0)))


class TestNuncaFalla(unittest.TestCase):
    def test_principal_no_lanza_aunque_todo_falle(self):
        with mock.patch.object(avisar.subprocess, "Popen", side_effect=OSError("no")):
            self.assertEqual(avisar.principal([], "{}"), 0)
        with mock.patch.object(avisar, "construir_comandos", side_effect=RuntimeError("x")):
            self.assertEqual(avisar.principal([], "{}"), 0)

    def test_argumentos_raros(self):
        with mock.patch.object(avisar, "lanzar"):
            self.assertEqual(avisar.principal(["--cosa", "--silencio-de"], "{"), 0)

    def test_en_silencio_no_lanza(self):
        with mock.patch.object(avisar, "lanzar") as l:
            avisar.principal(["--silencio-de", "00:00-23:59"], "{}", ahora=datetime.datetime(2026, 1, 1, 10, 0))
            l.assert_not_called()

    def test_no_espera_al_proceso(self):
        p = mock.Mock()
        with mock.patch.object(avisar.subprocess, "Popen", return_value=p) as popen:
            avisar.lanzar([(["x"], {})])
            popen.assert_called_once()
            p.wait.assert_not_called()
            p.communicate.assert_not_called()

    def test_proceso_real_sale_0_y_rapido(self):
        import time
        env = dict(os.environ, PATH="")  # sin herramientas: silencio total en mac/linux
        t = time.time()
        r = subprocess.run([sys.executable, os.path.join(AQUI, "avisar.py"), "--silencio-de", "00:00-23:59"],
                           input="{corrupto", capture_output=True, text=True, timeout=5)
        self.assertEqual(r.returncode, 0)
        self.assertLess(time.time() - t, 5)


if __name__ == "__main__":
    unittest.main()
