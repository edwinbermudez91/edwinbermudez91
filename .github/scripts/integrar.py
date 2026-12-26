"""Solicitar el auto-merge una vez y distinguir pendiente de integrado."""
import json
import os
import subprocess
import time

from revisar import resumen


def estado(pr):
    return json.loads(subprocess.check_output([
        "gh", "pr", "view", pr, "--json", "state,reviewDecision,headRefOid,autoMergeRequest"]))


def integrar(pr, sha):
    solicitado = False
    for intento in range(13):
        if intento:
            time.sleep(3)
        datos = estado(pr)
        if datos["headRefOid"] != sha:
            raise RuntimeError("El commit revisado cambió")
        if datos["state"] == "MERGED":
            return f"PR #{pr} integrado en main."
        if datos["state"] != "OPEN" or datos["reviewDecision"] == "CHANGES_REQUESTED":
            raise RuntimeError("PR cerrado o con cambios solicitados")
        if datos["reviewDecision"] == "APPROVED" and not datos["autoMergeRequest"] and not solicitado:
            solicitado = True
            # Puede integrarse entre la lectura y la solicitud. Confirmar con otra consulta.
            subprocess.run(["gh", "pr", "merge", pr, "--auto", "--squash",
                            "--match-head-commit", sha], check=False)
    if datos["autoMergeRequest"] and datos["reviewDecision"] == "APPROVED":
        return f"PR #{pr} aprobado. Auto-merge pendiente de las reglas de main."
    raise RuntimeError("No se confirmó la integración ni el auto-merge")


if __name__ == "__main__":
    resumen(integrar(os.environ["PR"], os.environ["SHA"]))
