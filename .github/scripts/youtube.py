"""Conservar el archivo de sesiones y añadir únicamente novedades del canal."""
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCiABVeqrRbrHFA3orNOWNDA"
START = "<!-- YOUTUBE:START -->\n"
END = "<!-- YOUTUBE:END -->"
VIDEO = re.compile(r"watch\?v=([\w-]{11})", re.ASCII)


def actualizar(texto, xml):
    if texto.count(START) != 1 or texto.count(END) != 1:
        raise ValueError("Marcadores de YouTube ausentes o duplicados")
    antes, resto = texto.split(START)
    bloque, despues = resto.split(END)
    existentes = set(VIDEO.findall(bloque))
    nuevos = {}
    for entry in ET.fromstring(xml).findall("{http://www.w3.org/2005/Atom}entry"):
        video = entry.findtext("{http://www.youtube.com/xml/schemas/2015}videoId", "")
        if video in existentes:
            break
        titulo = entry.findtext("{http://www.w3.org/2005/Atom}title", "")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video):
            raise ValueError("ID de video inválido")
        if any(x in titulo.lower() for x in ("restream", "live with")):
            continue
        titulo = " ".join(re.sub(r"[^\w .,¡!¿?:()·+/%—–-]", " ", titulo).split())[:180]
        if titulo:
            nuevos[video] = f"- 🎬 [{titulo}](https://www.youtube.com/watch?v={video})\n"
    else:
        if existentes:
            raise ValueError("Feed sin coincidencias con el archivo. Revisar manualmente.")
    return antes + START + "".join(nuevos.values()) + bloque + END + despues


def generar(texto):
    with urllib.request.urlopen(FEED, timeout=20) as respuesta:
        return actualizar(texto, respuesta.read(1_000_000))


if __name__ == "__main__":
    ruta = Path("README.md")
    ruta.write_text(generar(ruta.read_text(encoding="utf-8")), encoding="utf-8")
