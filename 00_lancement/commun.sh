#!/bin/bash
# Réglages partagés par les scripts du pipeline.
# Ne se lance pas seul : chaque script d'étape le charge avec  source "$(dirname "$0")/../00_lancement/commun.sh"
# après avoir défini NOM_ETAPE (qui sert à nommer son fichier de log).

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_FILE="$ROOT_DIR/logs/$NOM_ETAPE.log"
mkdir -p "$ROOT_DIR/logs"

# Écrit un message court à l'écran, et le même message horodaté dans le fichier de log de l'étape
log() {
    echo "[$NOM_ETAPE] $1"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [$NOM_ETAPE] $1" >> "$LOG_FILE"
}
