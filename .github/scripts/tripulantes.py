from http.client import HTTPException
import re
import xml.etree.ElementTree as ET


URL = "https://raw.githubusercontent.com/edwinbermudez91/Fundamentos-Kubernetes/main/ASISTENTES.md"


def contar(documento):
    inicio = "<!-- INICIO_TABLA_ASISTENTES -->"
    fin = "<!-- FIN_TABLA_ASISTENTES -->"
    if documento.count(inicio) != 1 or documento.count(fin) != 1:
        raise ValueError("Marcadores ausentes o duplicados")
    tabla, cierre, _ = documento.split(inicio)[1].partition(fin)
    filas = tabla.strip().splitlines()[2:]
    if not cierre or not filas:
        raise ValueError("Tabla vacía o incompleta")
    for posicion, fila in enumerate(filas, 1):
        numero = re.match(r"^\|[^|]*#([0-9]+)\s*\|", fila)
        if not numero or int(numero[1]) != posicion or not fila.rstrip().endswith("|"):
            raise ValueError(f"Fila inválida en la posición {posicion}")
    return len(filas)


def obtener_total(fetch, archivo="assets/github-stats.svg"):
    try:
        total = contar(fetch(URL))
    except (OSError, ValueError, EOFError, HTTPException) as error:
        print(f"::warning::Ranking no disponible ({type(error).__name__}). Se conserva el valor anterior.")
        try:
            anterior = ET.parse(archivo).findtext(".//*[@id='tripulantes']", "")
            if re.fullmatch(r"[1-9][0-9]*", anterior):
                return int(anterior)
        except (OSError, ET.ParseError):
            pass
        return "—"
    print(f"Tripulantes verificados en ASISTENTES.md: {total}")
    return total
