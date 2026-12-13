#!/bin/bash
# create_target.sh — crée les dossiers de travail du projet (données et logs).
# Appelé par install.sh. Peut être relancé sans risque (mkdir -p).

set -euo pipefail

# Racine du projet = dossier parent de scripts/, quel que soit l'endroit d'où on lance le script
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

for dir in data/raw data/clean data/transformed logs; do
    mkdir -p "$ROOT_DIR/$dir"
    echo "  ok : $dir/"
done
