from pathlib import Path
import unittest

from validar_metricas import SVG, CAMPO, validar_svg


class Metricas(unittest.TestCase):
    def test_limites(self):
        base = Path(SVG).read_bytes()
        campo = CAMPO.search(base)
        nuevo = base[:campo.start(1)] + b"123456789" + base[campo.end(1):]
        validar_svg(base, nuevo)
        for cambio in (base, nuevo + b"<script/>", nuevo.replace(b"123456789", b"-1"),
                       nuevo.replace(b"Stars", b"Texto"), nuevo.replace(b"86", b"87")):
            with self.assertRaises(ValueError):
                validar_svg(base, cambio)
