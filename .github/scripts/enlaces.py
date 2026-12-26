"""Comprobar recursos locales y enlaces HTTPS publicados en ambos perfiles."""
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

from documentacion import DOCS, proyectos


def comprobar(url):
    enlace = urlsplit(url)
    if not enlace.scheme and not enlace.netloc:
        return None if not enlace.path or Path(enlace.path).is_file() else "archivo ausente"
    if enlace.scheme != "https":
        return "se requiere HTTPS"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GitHub-profile-link-check"})
        with urllib.request.urlopen(req, timeout=12) as respuesta:
            respuesta.read(1)
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 410):
            return f"HTTP {exc.code}"
        return f"aviso HTTP {exc.code}"
    except OSError:
        return "aviso de conexión"


def main():
    textos = [Path(p).read_text(encoding="utf-8") for p in DOCS]
    if proyectos(textos[0]) != proyectos(textos[1]):
        raise ValueError("Los proyectos destacados difieren entre idiomas")
    urls = sorted(set(re.findall(r'(?:href="|src="|srcset="|\]\()([^"\s)]+)', ''.join(textos))))
    errores = 0
    with ThreadPoolExecutor(max_workers=5) as pool:
        for url, motivo in zip(urls, pool.map(comprobar, urls)):
            if motivo:
                errores += int(not motivo.startswith("aviso"))
                print(f"- {motivo} · {url}")
    print(f"Enlaces comprobados: {len(urls)}. Errores: {errores}.")
    return int(errores > 0)


if __name__ == "__main__":
    sys.exit(main())
