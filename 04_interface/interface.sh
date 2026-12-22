#!/bin/bash
# Étape 4 du pipeline : lance l'interface Streamlit (app.py).
# Usage : bash 04_interface/interface.sh   (en développement : uv run bash 04_interface/interface.sh)
# Entrée : data/transformed/ (l'interface ne fait que lire, elle ne modifie jamais les données)

set -euo pipefail

NOM_ETAPE="interface"
source "$(dirname "$0")/../00_lancement/commun.sh"
PORT="${PORT:-8501}"

if [ ! -f "$ROOT_DIR/data/transformed/repartition.csv" ]; then
    log "ERREUR : données transformées introuvables. Lancer d'abord : bash 03_transformation/transformation.sh"
    exit 1
fi

log "Démarrage de l'interface (port $PORT, messages de Streamlit dans logs/interface.log) ..."
cd "$ROOT_DIR"  # Streamlit lit son thème dans .streamlit/, à la racine du projet
# exec : Streamlit remplace ce script, il reçoit donc directement le Ctrl+C
exec streamlit run 04_interface/app.py \
    --server.address=0.0.0.0 \
    --server.port="$PORT" \
    --server.headless=true \
    --browser.gatherUsageStats=false >> "$LOG_FILE" 2>&1
