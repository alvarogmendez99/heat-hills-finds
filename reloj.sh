#!/usr/bin/env bash
# Lanza las búsquedas que tocan. Lo llaman reloj.yml y el final de cada búsqueda: así siguen solas aunque GitHub se salte el horario.
# De 8:00 a 2:00 de Madrid, cada media hora. De 2:00 a 8:00, nada (lo último sale a la 1:35 para acabar a tiempo).
set -u
# Si el reloj se ha parado, lo vuelve a poner en marcha
V=$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/reloj.yml/runs?per_page=5" --jq '[.workflow_runs[] | select(.status != "completed")] | length') || V=1
if [ "$V" = 0 ]; then gh workflow run reloj.yml -R "$GITHUB_REPOSITORY" && echo "Reloj en marcha otra vez"; fi
M=$(TZ=Europe/Madrid date +%H:%M)
if [[ "$M" > "01:35" && "$M" < "08:00" ]]; then echo "$M en Madrid: de noche no se busca"; exit 0; fi
for W in actualizar.yml gangas.yml; do
  # Otra en marcha o en cola (sin contar esta) o lanzada hace menos de 28 minutos: no toca
  N=$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/$W/runs?per_page=10" --jq "[.workflow_runs[] | select(.event != \"issues\") | select((.status != \"completed\" and .id != $GITHUB_RUN_ID) or ((now - (.created_at | fromdate)) < 1680))] | length") || { echo "$W: no puedo mirarlo"; continue; }
  if [ "$N" = 0 ]; then gh workflow run "$W" -R "$GITHUB_REPOSITORY" && echo "$M: lanzado $W"; else echo "$M: $W no toca todavía"; fi
done
