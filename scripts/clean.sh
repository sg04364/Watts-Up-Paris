#!/bin/bash
# clean.sh — Étape 2 du pipeline : nettoie les données brutes (src/clean.py, pandas) dans Docker.
# Usage : bash scripts/clean.sh
# Entrée : data/raw/belib.csv  →  Sortie : data/clean/bornes.csv

set -euo pipefail

NOM_ETAPE="clean"
source "$(dirname "$0")/commun.sh"

if [ ! -f "$ROOT_DIR/data/raw/belib.csv" ]; then
    log "ERREUR : data/raw/belib.csv introuvable. Lancer d'abord : bash scripts/data_getter.sh data/raw/belib.csv"
    exit 1
fi

log "Nettoyage dans Docker (image $IMAGE_NAME) ..."
if ! lancer_python src/clean.py /data/raw/belib.csv /data/clean/bornes.csv; then
    log "ERREUR : le nettoyage a échoué (voir ci-dessus)"
    exit 1
fi
log "OK : données nettoyées dans data/clean/bornes.csv"
