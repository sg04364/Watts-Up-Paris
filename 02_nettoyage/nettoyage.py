"""Étape 2 du pipeline : nettoie le CSV brut Belib'.

Usage : python 02_nettoyage/nettoyage.py <csv_brut> <csv_nettoyé>

Nettoyer, c'est rendre les données utilisables sans rien calculer de nouveau :
une ligne par point de recharge, des colonnes au bon format, les lignes inutilisables écartées.
"""

import sys
from pathlib import Path

import pandas as pd

# Statuts de l'API → statuts de l'appli.
# Tout autre statut (Inconnu, Mise en service planifiée, ...) devient "Autre".
STATUTS = {
    "Disponible": "Disponible",
    "Occupé (en charge)": "Occupée",
    "En maintenance": "En maintenance",
}

COLONNES = ["id_pdc", "statut", "statut_pdc", "last_updated", "arrondissement", "adresse_station", "lat", "lon"]


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage : python 02_nettoyage/nettoyage.py <csv_brut> <csv_nettoyé>", file=sys.stderr)
        sys.exit(1)

    entree, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    sortie.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(entree, sep=";")  # l'API sépare les colonnes par des ;
    print(f"Lu : {len(df)} points de recharge depuis {entree}")

    # 1. Doublons : un point de recharge ne doit apparaître qu'une fois
    avant = len(df)
    df = df.drop_duplicates(subset="id_pdc")
    if len(df) < avant:
        print(f"Écarté : {avant - len(df)} doublon(s)")

    # 2. Coordonnées "48.839592, 2.3480084" → deux colonnes numériques lat et lon
    coords = df["coordonneesxy"].str.split(",", expand=True)
    df["lat"] = pd.to_numeric(coords[0].str.strip(), errors="coerce")
    df["lon"] = pd.to_numeric(coords[1].str.strip(), errors="coerce")

    # 3. Date du dernier changement d'état : UTC → heure de Paris
    df["last_updated"] = pd.to_datetime(df["last_updated"], utc=True).dt.tz_convert("Europe/Paris")

    # 4. Statut simplifié
    df["statut"] = df["statut_pdc"].map(STATUTS).fillna("Autre")

    # 5. Lignes sans coordonnées : impossibles à placer sur une carte, on les écarte
    avant = len(df)
    df = df.dropna(subset=["lat", "lon"])
    if len(df) < avant:
        print(f"Écarté : {avant - len(df)} point(s) sans coordonnées")

    # 6. On ne garde que les colonnes utiles (identifiant, statuts, date, arrondissement, adresse, coordonnées)
    df[COLONNES].to_csv(sortie, index=False)
    print(f"Écrit : {len(df)} points de recharge nettoyés dans {sortie}")


if __name__ == "__main__":
    main()
