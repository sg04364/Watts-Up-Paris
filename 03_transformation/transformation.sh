#!/bin/bash
# Étape 3 du pipeline : transforme les données nettoyées (transformation.py, pandas).
# Usage : bash 03_transformation/transformation.sh   (en développement : uv run bash 03_transformation/transformation.sh)
# Entrée : data/clean/bornes.csv  →  Sortie : data/transformed/ (repartition, bornes, stations, arrondissements)

set -euo pipefail

NOM_ETAPE="transformation"
source "$(dirname "$0")/../00_lancement/commun.sh"

if [ ! -f "$ROOT_DIR/data/clean/bornes.csv" ]; then
    log "ERREUR : data/clean/bornes.csv introuvable. Lancer d'abord : bash 02_nettoyage/nettoyage.sh"
    exit 1
fi

log "Transformation des données nettoyées ..."
if ! python "$ROOT_DIR/03_transformation/transformation.py" "$ROOT_DIR/data/clean/bornes.csv" "$ROOT_DIR/data/transformed" 2>&1 | tee -a "$LOG_FILE"; then
    log "ERREUR : la transformation a échoué (voir ci-dessus)"
    exit 1
fi
log "OK : données prêtes à afficher dans data/transformed/"
