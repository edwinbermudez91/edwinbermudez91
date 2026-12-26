#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  metricas) archivo=assets/github-stats.svg; titulo="Actualizar métricas del perfil" ;;
  youtube) archivo=README.md; titulo="Añadir sesiones del canal de Edwin Bermúdez" ;;
  *) exit 2 ;;
esac
prefijo="codex/$1-perfil-"
if git diff --quiet -- "$archivo"; then
  echo "Sin cambios en $archivo." >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi
pendiente=$(gh pr list --base main --state open --author 'app/github-actions' \
  --json headRefName,url --jq "[.[] | select(.headRefName | startswith(\"$prefijo\"))][0].url // empty")
if [[ -n "$pendiente" ]]; then
  echo "Propuesta pendiente: $pendiente" >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi
rama="$prefijo$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -- "$archivo"
git commit -m "docs(profile): $titulo"
git push origin "HEAD:refs/heads/$rama"
gh pr create --base main --head "$rama" --title "$titulo" \
  --body "Actualización automática de $archivo. Validación independiente antes de integrar." | tee -a "$GITHUB_STEP_SUMMARY"
