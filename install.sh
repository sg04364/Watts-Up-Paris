#!/bin/bash
# install.sh — Déploiement : vérifie que Docker est prêt, puis construit l'image de l'appli (docker compose build).
# Usage : bash install.sh   (launch.sh l'appelle automatiquement : pas besoin de le lancer à la main)
# Seul prérequis sur la machine : Docker (avec Compose, inclus dans Docker Desktop).
# Python, bash, curl... sont installés DANS l'image (voir le Dockerfile).

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

if ! command -v docker > /dev/null 2>&1; then
    echo "[install] ERREUR : Docker n'est pas installé (https://www.docker.com/products/docker-desktop/)." >&2
    exit 1
fi
if ! docker info > /dev/null 2>&1; then
    echo "[install] ERREUR : Docker n'est pas démarré (ouvrez Docker Desktop, puis relancez)." >&2
    exit 1
fi
if ! docker compose version > /dev/null 2>&1; then
    echo "[install] ERREUR : Docker Compose est introuvable (il est inclus dans Docker Desktop)." >&2
    exit 1
fi

# Rapide après la première fois : Docker ne refait que les étapes dont les fichiers ont changé
echo "[install] Construction de l'image (1 à 3 min la première fois, quelques secondes ensuite) ..."
docker compose build --quiet
echo "[install] Image prête."
