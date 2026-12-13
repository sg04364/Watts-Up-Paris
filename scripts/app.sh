#!/bin/bash
# app.sh — Étape 4 du pipeline : lance l'interface Streamlit (src/app.py) dans Docker.
# Usage : bash scripts/app.sh   puis ouvrir http://localhost:8501   (Ctrl+C pour arrêter)
# Entrée : data/transformed/ (montée en lecture seule : l'interface ne modifie jamais les données)

set -euo pipefail

NOM_ETAPE="app"
source "$(dirname "$0")/commun.sh"
CONTAINER_NAME="watts-up-paris-app"
PORT=8501

if [ ! -f "$ROOT_DIR/data/transformed/repartition.csv" ]; then
    log "ERREUR : données transformées introuvables. Lancer d'abord : bash scripts/transform.sh"
    exit 1
fi

# Si une ancienne interface tourne encore, on l'arrête
docker rm -f "$CONTAINER_NAME" > /dev/null 2>&1 || true

log "Interface disponible sur http://localhost:$PORT (Ctrl+C pour arrêter)"
docker run --rm --name "$CONTAINER_NAME" \
    -p "$PORT:8501" \
    --mount type=bind,source="$DOCKER_ROOT/data/transformed",target=/data/transformed,readonly \
    "$IMAGE_NAME" \
    streamlit run src/app.py \
        --server.address=0.0.0.0 \
        --server.port=8501 \
        --server.headless=true \
        --browser.gatherUsageStats=false
