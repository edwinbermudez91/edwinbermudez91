"""Limitar la aprobación de documentación a las tarjetas bilingües."""
import re

DOCS = ("README.md", "README.en.md")
CARD = re.compile(r'      <h3>[^\n]+</h3>\n(?:[^\n]*\n){5}      </p>\n')
NAME = r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}'
HEADER = re.compile(r'      <h3>[^\s<>\[\]]{1,8} <a href="https://github.com/edwinbermudez91/('
                    + NAME + r')">\1</a></h3>')


def proyectos(texto):
    nombres = []
    for card in CARD.findall(texto):
        titulo, _, apertura, stars, forks, badge, _ = card.splitlines()
        match = HEADER.fullmatch(titulo)
        if not match or apertura.strip() != "<p>":
            raise ValueError("Encabezado de proyecto inválido")
        nombre = match[1]
        for tipo, linea in (("stars", stars), ("forks", forks)):
            esperado = (f'<img src="https://img.shields.io/github/{tipo}/edwinbermudez91/{nombre}'
                        f'?style=flat-square&logo=github&label={tipo.title()}" alt="{tipo.title()} {nombre}" />')
            if linea.strip() not in (esperado, esperado.replace('AZ-104-Azure-Administrator" />', 'AZ-104" />')):
                raise ValueError("Insignia de otro repositorio")
        if not re.fullmatch(r' *<img src="https://img.shields.io/badge/[\w.%-]+\?style=flat-square" alt="[^"<>]+" />', badge):
            raise ValueError("Insignia inválida")
        nombres.append(nombre)
    if len(set(nombres)) != 6 or len(nombres) != 6:
        raise ValueError("Se requieren seis proyectos distintos")
    return nombres


def validar_docs(antes, despues):
    cambios = []
    for ruta in DOCS:
        base, nuevo = antes[ruta], despues[ruta]
        proyectos(base)
        nombres = proyectos(nuevo)
        if CARD.sub("", base) != CARD.sub("", nuevo):
            raise ValueError("Cambios fuera de las tarjetas")
        indices = []
        for i, (a, b) in enumerate(zip(CARD.findall(base), CARD.findall(nuevo))):
            if a == b:
                continue
            descripcion = b.splitlines()[1]
            if descripcion != a.splitlines()[1]:
                plano = re.sub(r'<a href="[^"]+">|</a>', '', descripcion)
                enlaces = re.findall(r'<a href="[^"]+">', descripcion)
                if (not set(enlaces) <= set(re.findall(r'<a href="[^"]+">', a))
                        or len(enlaces) != descripcion.count("</a>")
                        or not re.fullmatch(r'      <p><b>[^<>\[\]\\]+</b>[^<>\[\]\\]*</p>', plano)):
                    raise ValueError("Descripción o enlace fuera de política")
            indices.append(i)
        cambios.append((nombres, indices))
    if cambios[0] != cambios[1] or not cambios[0][1]:
        raise ValueError("Los proyectos y tarjetas editadas deben coincidir en ambos idiomas")
    return [cambios[0][0][i] for i in cambios[0][1]]
