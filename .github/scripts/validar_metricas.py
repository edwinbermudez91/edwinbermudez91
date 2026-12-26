import re

SVG = "assets/github-stats.svg"
CAMPO = re.compile(rb'^    <text [^>\n]* y="86" [^>\n]*>([0-9]{1,12})</text>$', re.M)


def validar_svg(original, nuevo):
    def plantilla(datos):
        campos = list(CAMPO.finditer(datos))
        if len(campos) != 5:
            raise ValueError("Se esperaban cinco métricas")
        for campo in reversed(campos):
            datos = datos[:campo.start(1)] + datos[campo.end(1):]
        return datos
    if original == nuevo or plantilla(original) != plantilla(nuevo):
        raise ValueError("Solo se permiten cambios numéricos en las métricas")
