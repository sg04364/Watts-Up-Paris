#!/bin/bash
# transform.sh — Étape 3 du pipeline : transforme les données nettoyées (src/transform.py, pandas) dans Docker.
# Usage : bash scripts/transform.sh
# Entrée : data/clean/bornes.csv  →  Sortie : data/transformed/ (repartition, bornes, stations, pannes)

set -euo pipefail

NOM_ETAPE="transform"
source "$(dirname "$0")/commun.sh"

if [ ! -f "$ROOT_DIR/data/clean/bornes.csv" ]; then
    log "ERREUR : data/clean/bornes.csv introuvable. Lancer d'abord : bash scripts/clean.sh"
    exit 1
fi

log "Transformation dans Docker (image $IMAGE_NAME) ..."
if ! lancer_python src/transform.py /data/clean/bornes.csv /data/transformed; then
    log "ERREUR : la transformation a échoué (voir ci-dessus)"
    exit 1
fi
log "OK : données prêtes à afficher dans data/transformed/"
