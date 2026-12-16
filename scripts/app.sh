#!/bin/bash
# app.sh — Étape 4 du pipeline : lance l'interface Streamlit (src/app.py).
# Usage : bash scripts/app.sh   (en développement : uv run bash scripts/app.sh)
# Entrée : data/transformed/ (l'interface ne fait que lire, elle ne modifie jamais les données)

set -euo pipefail

NOM_ETAPE="app"
source "$(dirname "$0")/commun.sh"
PORT="${PORT:-8501}"

if [ ! -f "$ROOT_DIR/data/transformed/repartition.csv" ]; then
    log "ERREUR : données transformées introuvables. Lancer d'abord : bash scripts/transform.sh"
    exit 1
fi

log "Démarrage de l'interface (port $PORT) ..."
cd "$ROOT_DIR"  # Streamlit lit son thème dans .streamlit/, à la racine du projet
# exec : Streamlit remplace ce script, il reçoit donc directement le Ctrl+C
exec streamlit run src/app.py \
    --server.address=0.0.0.0 \
    --server.port="$PORT" \
    --server.headless=true \
    --browser.gatherUsageStats=false
