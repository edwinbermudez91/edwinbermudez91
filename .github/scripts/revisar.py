import json
import os
import re
import subprocess

from documentacion import DOCS, validar_docs
from validar_metricas import SVG, validar_svg
from youtube import generar


REPO = "edwinbermudez91/edwinbermudez91"


def git(*args):
    return subprocess.check_output(["git", *args])


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def resumen(mensaje):
    print(mensaje)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as salida:
        print(mensaje, file=salida)


def tipo_pr(pr):
    head = pr["head"]
    if (pr["state"] != "open" or pr["draft"] or pr["base"]["ref"] != "main"
            or not head["repo"] or head["repo"]["full_name"] != REPO):
        return None
    autor = pr["user"]["login"]
    if autor == "edwinbermudez91" and pr["changed_files"] == 2:
        return "docs"
    rama = re.fullmatch(r"codex/(metricas|youtube)-perfil-[0-9]+-[0-9]+", head["ref"])
    if autor == "github-actions[bot]" and rama and pr["commits"] == pr["changed_files"] == 1:
        return rama[1]
    return None


def validar(pr, tipo):
    sha = pr["head"]["sha"]
    git("fetch", "--no-tags", "origin", f"refs/pull/{pr['number']}/head")
    if git("rev-parse", "FETCH_HEAD").decode().strip() != sha:
        raise ValueError("El PR cambió durante la revisión")
    base = git("merge-base", "HEAD", sha).decode().strip()
    rutas = {"docs": DOCS, "youtube": ("README.md",), "metricas": (SVG,)}[tipo]
    cambios = git("diff", "--name-status", base, sha).decode().splitlines()
    if sorted(cambios) != sorted("M\t" + ruta for ruta in rutas):
        raise ValueError("Archivos fuera del alcance automático")
    if git("diff", "--summary", base, sha) or git("diff", base, "HEAD", "--", *rutas):
        raise ValueError("Cambio de permisos o base desactualizada")

    def leer(ref, ruta):
        obj = f"{ref}:{ruta}"
        if int(git("cat-file", "-s", obj)) > 250000:
            raise ValueError("Archivo demasiado grande")
        return git("show", obj)

    if tipo == "metricas":
        validar_svg(leer("HEAD", SVG), leer(sha, SVG))
    elif tipo == "youtube":
        if generar(leer("HEAD", rutas[0]).decode()).encode() != leer(sha, rutas[0]):
            raise ValueError("El bloque no coincide con el canal")
    else:
        versiones = [{r: leer(ref, r).decode() for r in rutas} for ref in ("HEAD", sha)]
        for nombre in validar_docs(*versiones):
            repo = json.loads(subprocess.check_output(["gh", "api", f"repos/edwinbermudez91/{nombre}"]))
            if repo["private"] or repo["full_name"] != f"edwinbermudez91/{nombre}":
                raise ValueError("Repositorio no público o renombrado")


def aprobado(revisiones, sha):
    for r in reversed(revisiones):
        if (r["user"]["login"] == "edwin-profile-automation-bot[bot]"
                and r["commit_id"] == sha and r["state"] != "COMMENTED"):
            return r["state"] == "APPROVED"
    return False


def main():
    numero = os.environ["PR"]
    if not numero.isdecimal():
        raise ValueError("Número de PR inválido")
    pr = api(f"pulls/{numero}")
    if pr["merged"] and pr["base"]["ref"] == "main":
        git("merge-base", "--is-ancestor", pr["merge_commit_sha"], "HEAD")
        resumen(f"PR #{numero} ya integrado.")
        return
    tipo = tipo_pr(pr)
    if not tipo:
        resumen(f"PR #{numero} requiere revisión manual.")
        return
    try:
        validar(pr, tipo)
    except ValueError as exc:
        resumen(f"PR #{numero} requiere revisión manual. {exc}")
        return
    sha = pr["head"]["sha"]
    revisiones = json.loads(subprocess.check_output([
        "gh", "api", "--paginate", "--slurp", f"repos/{REPO}/pulls/{numero}/reviews"]))
    existente = aprobado([r for pagina in revisiones for r in pagina], sha)
    resumen(f"PR #{numero} validado ({tipo}), commit {sha}. Aprobación previa de la App: {existente}.")
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"pr={numero}\nsha={sha}\naprobar={str(not existente).lower()}", file=out)


if __name__ == "__main__":
    main()
