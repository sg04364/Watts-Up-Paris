#!/bin/bash
# Enchaîne tout le pipeline :
#   API Belib' ─curl─▶ data/raw ─pandas─▶ data/clean ─pandas─▶ data/transformed ─▶ interface
# C'est la commande lancée dans le conteneur Docker (déploiement),
# et celle qu'on lance soi-même en développement : uv run bash 00_lancement/start.sh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

bash "$ROOT_DIR/00_lancement/create_target.sh" > /dev/null

# Étapes 1 à 3 : récupération, nettoyage, transformation
echo "[start] Récupération et préparation des données ..."
if bash "$ROOT_DIR/01_extraction/extraction.sh" "$ROOT_DIR/data/raw/belib.csv" \
    && bash "$ROOT_DIR/02_nettoyage/nettoyage.sh" \
    && bash "$ROOT_DIR/03_transformation/transformation.sh"; then
    echo "[start] Données à jour."
elif [ -f "$ROOT_DIR/data/transformed/repartition.csv" ]; then
    echo "[start] ATTENTION : mise à jour impossible (voir le message d'erreur ci-dessus)." >&2
    echo "[start] L'appli affichera les dernières données disponibles." >&2
else
    echo "[start] ERREUR : la préparation des données a échoué (voir le message d'erreur ci-dessus)" >&2
    echo "[start] et aucune donnée précédente n'est disponible. Corrigez le problème, puis relancez." >&2
    exit 1
fi

# Étape 4 : l'interface (exec : elle remplace ce script et reçoit directement le Ctrl+C)
exec bash "$ROOT_DIR/04_interface/interface.sh"
