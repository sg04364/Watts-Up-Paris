#!/bin/bash
# Lance Watt's Up Paris en une commande : bash launch.sh   (Ctrl+C pour arrêter)
# Construit l'image si besoin, puis lance le conteneur (docker compose), qui enchaîne tout le pipeline
# (récupération → nettoyage → transformation → interface), et ouvre l'appli dans le navigateur.
# Autre port si le 8501 est déjà pris :  PORT=8600 bash launch.sh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"
URL="http://localhost:${PORT:-8501}"

# 1. L'image : Docker vérifié, puis construction ou mise à jour
bash install.sh

# 2. Dossiers partagés avec le conteneur, créés à notre nom (et pas à celui de root)
mkdir -p data logs
HOST_UID="$(id -u)"
HOST_GID="$(id -g)"
export HOST_UID HOST_GID  # lus par docker-compose.yml
export COMPOSE_MENU=false   # pas de menu interactif de Docker en bas du terminal

# 3. Dès que l'interface répond, on ouvre le navigateur (s'il y en a un sur la machine)
ouvrir_navigateur() {
    for _ in $(seq 1 120); do
        if curl -fs "$URL/_stcore/health" > /dev/null 2>&1; then
            echo "[launch] Watt's Up Paris est prête : $URL"
            echo "[launch] Pour arrêter : Ctrl+C"
            if command -v xdg-open > /dev/null 2>&1; then xdg-open "$URL" > /dev/null 2>&1 || true  # Linux
            elif command -v open > /dev/null 2>&1; then open "$URL" || true                       # macOS
            elif command -v cmd.exe > /dev/null 2>&1; then cmd.exe /c start "" "$URL" || true      # Windows
            fi
            return 0
        fi
        sleep 1
    done
}
ouvrir_navigateur &

# 4. Le conteneur : tout le pipeline tourne dedans. À l'arrêt (Ctrl+C), on fait le ménage.
trap 'docker compose down > /dev/null 2>&1 || true; echo "[launch] Application arrêtée."' EXIT
docker compose up --no-log-prefix
