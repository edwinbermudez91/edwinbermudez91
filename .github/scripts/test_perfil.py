import unittest
from pathlib import Path
from unittest.mock import patch

from documentacion import DOCS, proyectos, validar_docs
from enlaces import comprobar
from integrar import integrar
from revisar import aprobado, tipo_pr
from youtube import actualizar, START, END


class Perfil(unittest.TestCase):
    def setUp(self):
        self.base = {p: Path(p).read_text(encoding="utf-8") for p in DOCS}
        self.nuevo = {p: s.replace("      <p><b>", "      <p><b>avanzado ", 1)
                      for p, s in self.base.items()}

    def test_tarjetas(self):
        self.assertEqual(proyectos(self.base[DOCS[0]]), proyectos(self.base[DOCS[1]]))
        self.assertEqual(len(validar_docs(self.base, self.nuevo)), 1)

    def test_fuera_de_alcance(self):
        for texto in [self.base[DOCS[0]], self.nuevo[DOCS[0]] + "extra",
                      self.nuevo[DOCS[0]].replace("avanzado", "<script>"),
                      self.nuevo[DOCS[0]].replace("avanzado", "[link](https://example.org)"),
                      self.nuevo[DOCS[0]].replace("avanzado", '<a href="https://example.org">a</a>')]:
            with self.assertRaises(ValueError):
                validar_docs(self.base, dict(self.nuevo, **{DOCS[0]: texto}))

    def test_enlaces(self):
        self.assertIsNone(comprobar("./README.md"))
        self.assertTrue(comprobar("./ausente.md"))
        self.assertTrue(comprobar("http://example.org"))

    def test_autor_origen_y_borrador(self):
        pr = dict(state="open", draft=False, base=dict(ref="main"), changed_files=2,
                  head=dict(ref="codex/demo", repo=dict(full_name="edwinbermudez91/edwinbermudez91")),
                  user=dict(login="edwinbermudez91"))
        self.assertEqual(tipo_pr(pr), "docs")
        for cambio in [dict(draft=True), dict(head=dict(repo=None)), dict(user=dict(login="otra")),
                       dict(base=dict(ref="dev")), dict(state="closed")]:
            self.assertIsNone(tipo_pr(dict(pr, **cambio)))

    def test_aprobacion_por_commit(self):
        review = dict(user=dict(login="edwin-profile-automation-bot[bot]"),
                      commit_id="abc", state="APPROVED")
        self.assertTrue(aprobado([review], "abc"))
        self.assertFalse(aprobado([review], "otro"))
        self.assertFalse(aprobado([review, dict(review, state="DISMISSED")], "abc"))

    def test_archivo_youtube(self):
        archivo = START + "watch?v=12345678901\n" + END
        xml = """<feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:yt="http://www.youtube.com/xml/schemas/2015">
          <entry><yt:videoId>abcdefghijk</yt:videoId><title>Sesión 14 ](&lt;x&gt;)</title></entry>
          <entry><yt:videoId>12345678901</yt:videoId></entry></feed>"""
        actualizado = actualizar(archivo, xml)
        self.assertEqual(actualizado.count("watch?v="), 2)
        self.assertNotIn("<x>", actualizado)
        self.assertEqual(actualizar(actualizado, xml), actualizado)
        for entrada in (archivo + START, archivo.replace("12345678901", "00000000000")):
            with self.assertRaises(ValueError):
                actualizar(entrada, xml)


@patch("integrar.time.sleep")
@patch("integrar.subprocess.run")
@patch("integrar.estado")
class Merge(unittest.TestCase):
    abierto = dict(state="OPEN", headRefOid="abc", autoMergeRequest=None, reviewDecision="APPROVED")

    def test_carrera(self, ver, solicitar, dormir):
        ver.side_effect = [self.abierto, dict(self.abierto, state="MERGED")]
        solicitar.return_value.returncode = 1
        self.assertIn("integrado", integrar("3", "abc"))
        solicitar.assert_called_once()

    def test_pendiente(self, ver, solicitar, dormir):
        ver.return_value = dict(self.abierto, autoMergeRequest={"enabledAt": "hoy"})
        self.assertIn("pendiente", integrar("3", "abc"))
        solicitar.assert_not_called()

    def test_cambio_de_commit(self, ver, solicitar, dormir):
        ver.return_value = dict(self.abierto, headRefOid="otro")
        with self.assertRaises(RuntimeError):
            integrar("3", "abc")
        solicitar.assert_not_called()

    def test_error_real(self, ver, solicitar, dormir):
        ver.return_value = self.abierto
        with self.assertRaises(RuntimeError):
            integrar("3", "abc")
        solicitar.assert_called_once()
