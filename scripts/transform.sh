#!/bin/bash
# transform.sh — Étape 3 du pipeline : transforme les données nettoyées (src/transform.py, pandas).
# Usage : bash scripts/transform.sh   (en développement : uv run bash scripts/transform.sh)
# Entrée : data/clean/bornes.csv  →  Sortie : data/transformed/ (repartition, bornes, stations, arrondissements)

set -euo pipefail

NOM_ETAPE="transform"
source "$(dirname "$0")/commun.sh"

if [ ! -f "$ROOT_DIR/data/clean/bornes.csv" ]; then
    log "ERREUR : data/clean/bornes.csv introuvable. Lancer d'abord : bash scripts/clean.sh"
    exit 1
fi

log "Transformation des données nettoyées ..."
if ! python "$ROOT_DIR/src/transform.py" "$ROOT_DIR/data/clean/bornes.csv" "$ROOT_DIR/data/transformed" 2>&1 | tee -a "$LOG_FILE"; then
    log "ERREUR : la transformation a échoué (voir ci-dessus)"
    exit 1
fi
log "OK : données prêtes à afficher dans data/transformed/"
