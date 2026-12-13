#!/bin/bash
# data_getter.sh — Étape 1 du pipeline : télécharge l'état temps réel des bornes Belib'.
# Usage   : bash scripts/data_getter.sh <chemin_du_fichier_csv>
# Exemple : bash scripts/data_getter.sh data/raw/belib.csv

set -euo pipefail

API_URL="https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/exports/csv"

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_FILE="$ROOT_DIR/logs/data_getter.log"

# Écrit un message horodaté à l'écran ET dans le fichier de log
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [data_getter] $1" | tee -a "$LOG_FILE"
}

# 1. Vérifier qu'on a bien reçu un argument
if [ $# -ne 1 ]; then
    echo "Usage : bash $0 <chemin_du_fichier_csv>" >&2
    exit 1
fi
OUTPUT_PATH=$1
mkdir -p "$(dirname "$OUTPUT_PATH")" "$(dirname "$LOG_FILE")"

# 2. Télécharger dans un fichier temporaire (supprimé automatiquement à la fin)
TMP_FILE=$(mktemp "${OUTPUT_PATH}.tmp.XXXXXX")
trap 'rm -f "$TMP_FILE"' EXIT

log "Téléchargement depuis opendata.paris.fr ..."
if ! curl -sS --fail --max-time 60 "$API_URL" -o "$TMP_FILE"; then
    log "ERREUR : échec du téléchargement (réseau coupé ou API indisponible)"
    exit 1
fi

# 3. Vérifier le contenu : le bon en-tête, et plus d'une ligne
if ! head -1 "$TMP_FILE" | grep -q "id_pdc"; then
    log "ERREUR : le fichier reçu n'a pas l'en-tête attendu (colonne id_pdc absente)"
    exit 1
fi

nb_lignes=$(wc -l < "$TMP_FILE" | tr -d ' ')
if [ "$nb_lignes" -le 1 ]; then
    log "ERREUR : fichier vide ou en-tête seul ($nb_lignes ligne)"
    exit 1
fi

# Fraîcheur des données : date du changement d'état le plus récent (colonne 4 = last_updated)
derniere_maj=$(tail -n +2 "$TMP_FILE" | cut -d ';' -f 4 | sort | tail -1)

# 4. Tout est bon : on remplace l'ancien fichier par le nouveau
mv "$TMP_FILE" "$OUTPUT_PATH"
chmod 644 "$OUTPUT_PATH"
log "OK : $((nb_lignes - 1)) lignes enregistrées dans $OUTPUT_PATH (dernier changement d'état : $derniere_maj)"