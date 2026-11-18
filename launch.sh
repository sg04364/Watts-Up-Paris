#!/bin/bash
# launch.sh — Orchestrateur du pipeline. À chaque lancement, les données sont récupérées à nouveau :
#   API Belib' ─curl─▶ data/raw ─pandas─▶ data/clean ─pandas─▶ data/transformed ─▶ interface
# Usage : bash launch.sh   puis ouvrir http://localhost:8501   (Ctrl+C pour arrêter)
# Prérequis : bash install.sh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$ROOT_DIR/scripts"

# Étapes 1 à 3 : récupération (bash + curl), nettoyage puis transformation (Python dans Docker)
echo "[launch] Récupération et préparation des données ..."
if bash "$SCRIPTS/data_getter.sh" "$ROOT_DIR/data/raw/belib.csv" \
    && bash "$SCRIPTS/clean.sh" \
    && bash "$SCRIPTS/transform.sh"; then
    echo "[launch] Données à jour."
elif [ -f "$ROOT_DIR/data/transformed/repartition.csv" ]; then
    # Réseau coupé ou API indisponible : on affiche quand même les dernières données préparées
    echo "[launch] ATTENTION : mise à jour impossible, l'appli affichera les dernières données disponibles." >&2
else
    echo "[launch] ERREUR : aucune donnée disponible. Vérifiez la connexion, puis relancez." >&2
    exit 1
fi

# Étape 4 : l'interface (reste au premier plan jusqu'au Ctrl+C)
bash "$SCRIPTS/app.sh"
