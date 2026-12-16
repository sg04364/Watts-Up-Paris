#!/bin/bash
# clean.sh — Étape 2 du pipeline : nettoie les données brutes (src/clean.py, pandas).
# Usage : bash scripts/clean.sh   (en développement : uv run bash scripts/clean.sh)
# Entrée : data/raw/belib.csv  →  Sortie : data/clean/bornes.csv

set -euo pipefail

NOM_ETAPE="clean"
source "$(dirname "$0")/commun.sh"

if [ ! -f "$ROOT_DIR/data/raw/belib.csv" ]; then
    log "ERREUR : data/raw/belib.csv introuvable. Lancer d'abord : bash scripts/data_getter.sh data/raw/belib.csv"
    exit 1
fi

log "Nettoyage des données brutes ..."
if ! python "$ROOT_DIR/src/clean.py" "$ROOT_DIR/data/raw/belib.csv" "$ROOT_DIR/data/clean/bornes.csv" 2>&1 | tee -a "$LOG_FILE"; then
    log "ERREUR : le nettoyage a échoué (voir ci-dessus)"
    exit 1
fi
log "OK : données nettoyées dans data/clean/bornes.csv"
