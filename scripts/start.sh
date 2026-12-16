#!/bin/bash
# start.sh — Enchaîne tout le pipeline :
#   API Belib' ─curl─▶ data/raw ─pandas─▶ data/clean ─pandas─▶ data/transformed ─▶ interface
# C'est la commande lancée dans le conteneur Docker (déploiement),
# et celle qu'on lance soi-même en développement : uv run bash scripts/start.sh

set -euo pipefail

SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPTS")"

bash "$SCRIPTS/create_target.sh" > /dev/null

# Étapes 1 à 3 : récupération, nettoyage, transformation
echo "[start] Récupération et préparation des données ..."
if bash "$SCRIPTS/data_getter.sh" "$ROOT_DIR/data/raw/belib.csv" \
    && bash "$SCRIPTS/clean.sh" \
    && bash "$SCRIPTS/transform.sh"; then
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
exec bash "$SCRIPTS/app.sh"
