#!/bin/bash
# Étape 2 du pipeline : nettoie les données brutes (nettoyage.py, pandas).
# Usage : bash 02_nettoyage/nettoyage.sh   (en développement : uv run bash 02_nettoyage/nettoyage.sh)
# Entrée : data/raw/belib.csv  →  Sortie : data/clean/bornes.csv

set -euo pipefail

NOM_ETAPE="nettoyage"
source "$(dirname "$0")/../00_lancement/commun.sh"

if [ ! -f "$ROOT_DIR/data/raw/belib.csv" ]; then
    log "ERREUR : data/raw/belib.csv introuvable. Lancer d'abord : bash 01_extraction/extraction.sh data/raw/belib.csv"
    exit 1
fi

log "Nettoyage des données brutes ..."
# Le détail (lignes lues, écartées, écrites) va dans logs/nettoyage.log ; à l'écran, un résumé
if ! python "$ROOT_DIR/02_nettoyage/nettoyage.py" "$ROOT_DIR/data/raw/belib.csv" "$ROOT_DIR/data/clean/bornes.csv" >> "$LOG_FILE" 2>&1; then
    tail -n 5 "$LOG_FILE" >&2
    log "ERREUR : le nettoyage a échoué (détail ci-dessus et dans logs/nettoyage.log)"
    exit 1
fi
nb_bruts=$(($(wc -l < "$ROOT_DIR/data/raw/belib.csv") - 1))
nb_propres=$(($(wc -l < "$ROOT_DIR/data/clean/bornes.csv") - 1))
log "OK : $nb_propres points de recharge gardés sur $nb_bruts, dans data/clean/bornes.csv"
