import unittest
from unittest.mock import Mock

from tripulantes import obtener_total


TABLA = """## Título distinto
<!-- INICIO_TABLA_ASISTENTES -->
| # | Nombre |
| --- | --- |
| 🥇 #1 | Ana |
| #2 | Luis |
<!-- FIN_TABLA_ASISTENTES -->
| #3 | Organizador |
"""


class Conteo(unittest.TestCase):
    def test_solo_filas_del_ranking(self):
        self.assertEqual(obtener_total(lambda _: TABLA), 2)

    def test_conservar_valor(self):
        for fetch in (Mock(side_effect=TimeoutError), lambda _: "",
                      lambda _: TABLA.split("<!-- FIN")[0],
                      lambda _: TABLA.replace("#2", "#3")):
            with self.subTest(fetch=fetch), unittest.mock.patch(
                "tripulantes.ET.parse"
            ) as parse:
                parse.return_value.findtext.return_value = "42"
                self.assertEqual(obtener_total(fetch), 42)

    def test_sin_historial(self):
        self.assertEqual(obtener_total(lambda _: "", "ausente.svg"), "—")
