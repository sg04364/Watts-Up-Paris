"""process.py — Étape 2 du pipeline : nettoie le CSV brut Belib' et prépare les données pour l'interface.

Usage : python src/process.py <csv_brut> <dossier_sortie>

Produit dans <dossier_sortie> :
  - bornes.csv   : une ligne par point de recharge (coordonnées séparées, statut simplifié, heure de Paris)
  - stations.csv : une ligne par station (nombre de bornes au total, disponibles, en maintenance)
"""

import sys
from pathlib import Path

import pandas as pd

# Statuts de l'API → statuts affichés dans l'appli.
# Tout autre statut (Inconnu, Mise en service planifiée, ...) devient "Autre".
STATUTS = {
    "Disponible": "Disponible",
    "Occupé (en charge)": "Occupée",
    "En maintenance": "En maintenance",
}


def ecrire_csv(df: pd.DataFrame, chemin: Path) -> None:
    """Écrit d'abord un fichier temporaire, puis le renomme d'un coup.

    Comme launch.sh relance le traitement pendant que l'interface tourne,
    l'interface ne doit jamais tomber sur un fichier à moitié écrit.
    """
    temporaire = chemin.with_suffix(".tmp")
    df.to_csv(temporaire, index=False)
    temporaire.replace(chemin)


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage : python src/process.py <csv_brut> <dossier_sortie>", file=sys.stderr)
        sys.exit(1)

    entree = Path(sys.argv[1])
    sortie = Path(sys.argv[2])
    sortie.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(entree, sep=";")
    print(f"Lu : {len(df)} points de recharge depuis {entree}")

    # 1. Coordonnées "48.839592, 2.3480084" → deux colonnes numériques lat et lon
    coords = df["coordonneesxy"].str.split(",", expand=True)
    df["lat"] = pd.to_numeric(coords[0].str.strip(), errors="coerce")
    df["lon"] = pd.to_numeric(coords[1].str.strip(), errors="coerce")

    # 2. Date du dernier changement d'état : UTC → heure de Paris
    df["last_updated"] = pd.to_datetime(df["last_updated"], utc=True).dt.tz_convert("Europe/Paris")

    # 3. Statut simplifié pour l'affichage
    df["statut"] = df["statut_pdc"].map(STATUTS).fillna("Autre")

    # 4. On écarte les lignes sans coordonnées (impossibles à placer sur la carte)
    avant = len(df)
    df = df.dropna(subset=["lat", "lon"])
    if len(df) < avant:
        print(f"Écarté : {avant - len(df)} points sans coordonnées")

    bornes = df[
        ["id_pdc", "statut", "statut_pdc", "last_updated",
         "arrondissement", "adresse_station", "lat", "lon"]
    ]

    # 5. Une ligne par station : combien de bornes, combien disponibles, combien en maintenance
    stations = (
        bornes.assign(
            disponible=bornes["statut"].eq("Disponible"),
            maintenance=bornes["statut"].eq("En maintenance"),
        )
        .groupby(["adresse_station", "arrondissement"], as_index=False)
        .agg(
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            nb_bornes=("id_pdc", "count"),
            nb_disponibles=("disponible", "sum"),
            nb_maintenance=("maintenance", "sum"),
        )
    )
    # On écrit bornes.csv en dernier : sa date sert à l'interface pour afficher la fraîcheur des données
    ecrire_csv(stations, sortie / "stations.csv")
    ecrire_csv(bornes, sortie / "bornes.csv")

    print("Répartition des statuts :")
    print(bornes["statut"].value_counts().to_string())
    print(f"Écrit : {len(bornes)} bornes et {len(stations)} stations dans {sortie}/")


if __name__ == "__main__":
    main()
