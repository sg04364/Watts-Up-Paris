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
# Le détail (répartition des statuts, fichiers écrits) va dans logs/transformation.log ; à l'écran, un résumé
if ! python "$ROOT_DIR/03_transformation/transformation.py" "$ROOT_DIR/data/clean/bornes.csv" "$ROOT_DIR/data/transformed" >> "$LOG_FILE" 2>&1; then
    tail -n 5 "$LOG_FILE" >&2
    log "ERREUR : la transformation a échoué (détail ci-dessus et dans logs/transformation.log)"
    exit 1
fi
nb_stations=$(($(wc -l < "$ROOT_DIR/data/transformed/stations.csv") - 1))
nb_zones=$(($(wc -l < "$ROOT_DIR/data/transformed/arrondissements.csv") - 1))
log "OK : $nb_stations stations et $nb_zones arrondissements, dans data/transformed/"
