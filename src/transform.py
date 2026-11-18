"""transform.py — Étape 3 du pipeline : transforme les données nettoyées en données prêtes à afficher.

Usage : python src/transform.py <csv_nettoyé> <dossier_sortie>

Produit dans <dossier_sortie> :
  - repartition.csv : nombre et part des bornes par statut (en-tête de l'appli)
  - bornes.csv      : une ligne par point de recharge, juste ce qu'il faut pour la carte
  - stations.csv    : une ligne par station (bornes au total, libres, en maintenance)
  - pannes.csv      : les stations qui ont au moins une borne en maintenance, de la plus touchée à la moins touchée
"""

import re
import sys
from pathlib import Path

import pandas as pd

ORDRE_STATUTS = ["Disponible", "Occupée", "En maintenance", "Autre"]


def adresse_courte(adresse: str) -> str:
    """'36 rue Claude bernard 75005 PARIS' → '36 rue Claude bernard' (l'arrondissement est affiché à part)."""
    return re.sub(r"\s*\b75\d{3}\b.*$", "", adresse).strip()


def arrondissement_court(arrondissement: str) -> str:
    """'05e Arrondissement' → '5e'."""
    return arrondissement.replace(" Arrondissement", "").lstrip("0")


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage : python src/transform.py <csv_nettoyé> <dossier_sortie>", file=sys.stderr)
        sys.exit(1)

    entree, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    sortie.mkdir(parents=True, exist_ok=True)

    bornes = pd.read_csv(entree)
    print(f"Lu : {len(bornes)} points de recharge nettoyés depuis {entree}")

    # 1. Répartition des statuts, dans un ordre fixe (un statut absent compte 0)
    repartition = (
        bornes["statut"].value_counts().reindex(ORDRE_STATUTS, fill_value=0)
        .rename_axis("statut").reset_index(name="nombre")
    )
    repartition["part"] = (100 * repartition["nombre"] / repartition["nombre"].sum()).round(1)

    # 2. Une ligne par station : combien de bornes, combien libres, combien en maintenance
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
    stations["adresse_courte"] = stations["adresse_station"].map(adresse_courte)
    stations["arr"] = stations["arrondissement"].map(arrondissement_court)

    # 3. Classement des stations touchées par une panne
    pannes = stations[stations["nb_maintenance"] > 0].sort_values(
        ["nb_maintenance", "nb_bornes"], ascending=[False, True]
    )

    # 4. Écriture (repartition.csv en dernier : sa date indique dans l'appli de quand datent les données)
    bornes[["lat", "lon", "adresse_station", "statut"]].to_csv(sortie / "bornes.csv", index=False)
    stations.to_csv(sortie / "stations.csv", index=False)
    pannes.to_csv(sortie / "pannes.csv", index=False)
    repartition.to_csv(sortie / "repartition.csv", index=False)

    print("Répartition des statuts :")
    print(repartition.to_string(index=False))
    print(f"Écrit : {len(stations)} stations, dont {len(pannes)} avec une panne, dans {sortie}/")


if __name__ == "__main__":
    main()
