import json
import os
import re
import subprocess

REPO = "edwinbermudez91/edwinbermudez91"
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


def git(*args):
    return subprocess.check_output(["git", *args])


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def validar(pr):
    head = pr["head"]
    if not (pr["state"] == "open" and not pr["draft"]
            and pr["user"]["login"] == "github-actions[bot]"
            and pr["base"]["ref"] == "main" and head["repo"]["full_name"] == REPO
            and re.fullmatch(r"codex/metricas-perfil-[0-9]+-[0-9]+", head["ref"])
            and pr["commits"] == 1 and pr["changed_files"] == 1):
        raise ValueError("El PR requiere revisión manual")
    sha = head["sha"]
    git("fetch", "--no-tags", "origin", f"refs/pull/{pr['number']}/head")
    if git("rev-parse", "FETCH_HEAD").decode().strip() != sha:
        raise ValueError("El PR cambió durante la revisión")
    base = git("merge-base", "HEAD", sha).decode().strip()
    if git("diff", "--name-status", base, sha) != f"M\t{SVG}\n".encode():
        raise ValueError("Archivos fuera de alcance")
    if git("diff", "--summary", base, sha) or git("diff", base, "HEAD", "--", SVG):
        raise ValueError("Cambio de permisos o métricas desactualizadas")
    validar_svg(git("show", f"HEAD:{SVG}"), git("show", f"{sha}:{SVG}"))
    print(f"PR #{pr['number']} validado: {sha}")
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"pr={pr['number']}\nsha={sha}", file=out)


if __name__ == "__main__":
    numero = os.environ.get("PR")
    if not numero:
        rama = f"codex/metricas-perfil-{os.environ['RUN_ID']}-{os.environ['ATTEMPT']}"
        candidatos = api(f"pulls?state=open&base=main&head=edwinbermudez91:{rama}")
        if not candidatos:
            print("Sin PR nuevo de métricas")
            raise SystemExit(0)
        numero = str(candidatos[0]["number"])
    if not numero.isdecimal():
        raise ValueError("Número de PR inválido")
    pr = api(f"pulls/{numero}")
    if pr["merged"] and pr["base"]["ref"] == "main":
        git("merge-base", "--is-ancestor", pr["merge_commit_sha"], "HEAD")
        print(f"PR #{numero} ya integrado en main: {pr['merge_commit_sha']}")
    else:
        validar(pr)
