#!/bin/bash
# commun.sh — Réglages partagés par les scripts qui lancent Docker (clean.sh, transform.sh, app.sh).
# Ne se lance pas seul : chaque script le charge avec  source "$(dirname "$0")/commun.sh"
# après avoir défini NOM_ETAPE (qui sert à nommer son fichier de log).

IMAGE_NAME="watts-up-paris"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_FILE="$ROOT_DIR/logs/$NOM_ETAPE.log"
mkdir -p "$ROOT_DIR/logs"

# Compatibilité Windows (Git Bash) :
# - Docker attend un chemin Windows (C:/Users/...) et non /c/Users/... ;
# - Git Bash réécrit tout argument qui commence par / (ex. /data/raw → C:/Program Files/Git/data/raw),
#   ce qui casserait les chemins à l'intérieur du conteneur. MSYS_NO_PATHCONV=1 l'en empêche.
# Sur Mac et Linux, ces deux réglages ne changent rien.
if pwd -W > /dev/null 2>&1; then
    DOCKER_ROOT="$(cd "$ROOT_DIR" && pwd -W)"
else
    DOCKER_ROOT="$ROOT_DIR"
fi
export MSYS_NO_PATHCONV=1

# Écrit un message horodaté à l'écran ET dans le fichier de log de l'étape
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [$NOM_ETAPE] $1" | tee -a "$LOG_FILE"
}

# Lance un script Python dans le conteneur, avec le dossier data/ du projet monté dans /data.
# Ce qu'affiche Python (erreurs comprises) va à l'écran et dans le log.
lancer_python() {
    docker run --rm \
        --mount type=bind,source="$DOCKER_ROOT/data",target=/data \
        "$IMAGE_NAME" \
        python "$@" 2>&1 | tee -a "$LOG_FILE"
}
