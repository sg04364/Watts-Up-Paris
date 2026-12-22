"""Étape 3 du pipeline : transforme les données nettoyées en données prêtes à afficher.

Usage : python 03_transformation/transformation.py <csv_nettoyé> <dossier_sortie>

Produit dans <dossier_sortie> :
  - repartition.csv : nombre et part des bornes par statut (en-tête de l'appli)
  - bornes.csv      : une ligne par point de recharge, juste ce qu'il faut pour la carte
  - stations.csv    : une ligne par station (bornes au total, libres, en maintenance)
  - arrondissements.csv : part des bornes libres et des bornes en panne dans chaque arrondissement
                          (1er à 4e regroupés en « Centre », comme Paris depuis 2020),
                          et un score (libres − pannes) pour les classer du plus au moins favorable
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


def zone_arrondissement(arrondissement: str) -> int | None:
    """Zone de la carte des arrondissements : 0 pour Paris Centre (1er à 4e, regroupés depuis 2020), sinon le numéro.

    '05e Arrondissement' → 5, '02e Arrondissement' → 0, 'Paris Centre' → 0, texte sans numéro → None.
    """
    numero = re.match(r"\s*0*(\d+)", arrondissement)
    if numero:
        n = int(numero.group(1))
        return 0 if n <= 4 else n if n <= 20 else None
    return 0 if "centre" in arrondissement.lower() else None


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage : python 03_transformation/transformation.py <csv_nettoyé> <dossier_sortie>", file=sys.stderr)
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

    # 3. Par arrondissement : part des bornes libres et des bornes en panne, pour savoir où se brancher.
    #    Les 1er à 4e forment une seule zone, « Centre » : c'est ainsi que Paris les regroupe depuis 2020.
    stations["zone"] = stations["arrondissement"].map(zone_arrondissement)
    arrondissements = (
        stations.dropna(subset=["zone"])
        .astype({"zone": int})
        .groupby("zone", as_index=False)
        .agg(
            nb_bornes=("nb_bornes", "sum"),
            nb_disponibles=("nb_disponibles", "sum"),
            nb_maintenance=("nb_maintenance", "sum"),
        )
    )
    arrondissements["arr"] = arrondissements["zone"].map(lambda z: "Centre" if z == 0 else f"{z}e")
    arrondissements["part_libres"] = (100 * arrondissements["nb_disponibles"] / arrondissements["nb_bornes"]).round(1)
    arrondissements["part_pannes"] = (100 * arrondissements["nb_maintenance"] / arrondissements["nb_bornes"]).round(1)
    # Score : beaucoup de bornes libres et peu de pannes = bon arrondissement pour se brancher.
    # Le fichier est trié du meilleur au moins bon : l'appli prend la première ligne comme « meilleur ».
    arrondissements["score"] = (arrondissements["part_libres"] - arrondissements["part_pannes"]).round(1)
    arrondissements = arrondissements.sort_values(["score", "nb_bornes"], ascending=[False, False])

    # 4. Écriture (repartition.csv en dernier : sa date indique dans l'appli de quand datent les données)
    bornes[["lat", "lon", "adresse_station", "statut"]].to_csv(sortie / "bornes.csv", index=False)
    stations.to_csv(sortie / "stations.csv", index=False)
    arrondissements.to_csv(sortie / "arrondissements.csv", index=False)
    repartition.to_csv(sortie / "repartition.csv", index=False)

    print("Répartition des statuts :")
    print(repartition.to_string(index=False))
    print(f"Écrit : {len(stations)} stations et {len(arrondissements)} arrondissements dans {sortie}/")


if __name__ == "__main__":
    main()
