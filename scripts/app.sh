#!/bin/bash
# app.sh — Étape 3 du pipeline : lance l'interface Streamlit (src/app.py) dans le conteneur Docker.
# Usage : bash scripts/app.sh   puis ouvrir http://localhost:8501   (Ctrl+C pour arrêter)
# Prérequis : l'image a été construite (install.sh) et les données traitées (process.sh).

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_FILE="$ROOT_DIR/logs/app.log"
IMAGE_NAME="prise-libre"
CONTAINER_NAME="prise-libre-app"
PORT=8501

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [app] $1" | tee -a "$LOG_FILE"
}

mkdir -p "$(dirname "$LOG_FILE")"

# 1. Vérifier que le traitement a bien eu lieu
if [ ! -f "$ROOT_DIR/data/processed/bornes.csv" ]; then
    log "ERREUR : données traitées introuvables. Lancer d'abord : bash scripts/process.sh"
    exit 1
fi

# 2. Si une ancienne interface tourne encore, on l'arrête
docker rm -f "$CONTAINER_NAME" > /dev/null 2>&1 || true

# 3. Lancer Streamlit dans le conteneur
log "Interface disponible sur http://localhost:$PORT (Ctrl+C pour arrêter)"
docker run --rm --name "$CONTAINER_NAME" \
    -p "$PORT:8501" \
    --mount type=bind,source="$ROOT_DIR/data/processed",target=/data/processed,readonly \
    "$IMAGE_NAME" \
    streamlit run src/app.py \
        --server.address=0.0.0.0 \
        --server.port=8501 \
        --server.headless=true \
        --browser.gatherUsageStats=false