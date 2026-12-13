#!/bin/bash
# install.sh — Installation du projet : vérifie les prérequis, crée les dossiers et construit l'image Docker.
# Usage : bash install.sh   (une fois, puis après chaque modification du code ou des dépendances)

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
IMAGE_NAME="watts-up-paris"

echo "[install] 1/3 Vérification des prérequis ..."
for outil in curl docker; do
    if ! command -v "$outil" > /dev/null 2>&1; then
        echo "[install] ERREUR : $outil n'est pas installé." >&2
        exit 1
    fi
done
if ! docker info > /dev/null 2>&1; then
    echo "[install] ERREUR : Docker n'est pas démarré (ouvrez Docker Desktop, puis relancez)." >&2
    exit 1
fi

echo "[install] 2/3 Création des dossiers de travail ..."
bash "$ROOT_DIR/scripts/create_target.sh"

echo "[install] 3/3 Construction de l'image Docker « $IMAGE_NAME » ..."
docker build -t "$IMAGE_NAME" "$ROOT_DIR"

echo "[install] Installation terminée. Lancez maintenant : bash launch.sh"
