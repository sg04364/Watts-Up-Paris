#!/bin/bash
# process.sh — Étape 2 du pipeline : lance le traitement Python (src/process.py) dans le conteneur Docker.
# Usage : bash scripts/process.sh
# Prérequis : l'image a été construite (install.sh) et data/raw/belib.csv existe (data_getter.sh).

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_FILE="$ROOT_DIR/logs/process.log"
IMAGE_NAME="prise-libre"
RAW_FILE="$ROOT_DIR/data/raw/belib.csv"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [process] $1" | tee -a "$LOG_FILE"
}

mkdir -p "$(dirname "$LOG_FILE")"

# 1. Vérifier que la collecte a bien eu lieu
if [ ! -f "$RAW_FILE" ]; then
    log "ERREUR : $RAW_FILE introuvable. Lancer d'abord : bash scripts/data_getter.sh data/raw/belib.csv"
    exit 1
fi

# 2. Lancer process.py dans le conteneur, avec le dossier data/ monté dans /data
log "Traitement dans Docker (image $IMAGE_NAME) ..."
if ! docker run --rm \
        --mount type=bind,source="$ROOT_DIR/data",target=/data \
        "$IMAGE_NAME" \
        python src/process.py /data/raw/belib.csv /data/processed \
        2>&1 | tee -a "$LOG_FILE"; then
    log "ERREUR : le traitement a échoué (voir ci-dessus)"
    exit 1
fi

log "OK : données prêtes dans data/processed/"