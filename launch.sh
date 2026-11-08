#!/bin/bash
# launch.sh — Orchestrateur du pipeline : collecte → traitement → interface.
# Pendant que l'interface tourne, la collecte et le traitement sont relancés toutes les 5 minutes.
# Usage : bash launch.sh   puis ouvrir http://localhost:8501   (Ctrl+C pour tout arrêter)
# Prérequis : bash install.sh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$ROOT_DIR/scripts"
RAW_FILE="$ROOT_DIR/data/raw/belib.csv"
PROCESSED_FILE="$ROOT_DIR/data/processed/bornes.csv"
INTERVALLE=300  # secondes entre deux mises à jour (5 minutes)

# Étapes 1 et 2 du pipeline : collecte (bash + curl) puis traitement (Python dans Docker)
mettre_a_jour() {
    bash "$SCRIPTS/data_getter.sh" "$RAW_FILE" && bash "$SCRIPTS/process.sh"
}

# 1. Première mise à jour. Si elle échoue (réseau coupé...), on continue avec les dernières données, s'il y en a.
echo "[launch] Collecte et traitement des données ..."
if ! mettre_a_jour; then
    if [ -f "$PROCESSED_FILE" ]; then
        echo "[launch] ATTENTION : mise à jour impossible, l'appli affichera les dernières données disponibles." >&2
    else
        echo "[launch] ERREUR : aucune donnée disponible. Vérifiez la connexion, puis relancez." >&2
        exit 1
    fi
fi

# 2. Mise à jour automatique en arrière-plan, toutes les 5 minutes (le détail va dans logs/)
boucle_de_mise_a_jour() {
    while true; do
        sleep "$INTERVALLE"
        mettre_a_jour > /dev/null 2>&1 \
            || echo "[launch] Mise à jour échouée, nouvel essai dans $((INTERVALLE / 60)) min (voir logs/)" >&2
    done
}
boucle_de_mise_a_jour &
PID_BOUCLE=$!

# À l'arrêt (Ctrl+C ou fin de l'interface), on arrête aussi la boucle de mise à jour
arreter_la_boucle() {
    kill "$PID_BOUCLE" 2> /dev/null || true
}
trap arreter_la_boucle EXIT
trap 'exit 130' INT TERM

echo "[launch] Mise à jour automatique activée (toutes les $((INTERVALLE / 60)) min)."

# 3. Étape 3 du pipeline : l'interface (reste au premier plan jusqu'au Ctrl+C)
bash "$SCRIPTS/app.sh"
