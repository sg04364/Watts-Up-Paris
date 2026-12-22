"""Lecture des données préparées par l'étape 3 (data/transformed/) et de leur heure."""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent / "data" / "transformed"))
FICHIERS = ["repartition", "stations", "bornes", "arrondissements"]


@st.cache_data
def charger(chemin: Path, date_fichier: float) -> pd.DataFrame:
    """Lit un CSV. date_fichier fait partie de la clé du cache : si le fichier est régénéré, il est relu."""
    return pd.read_csv(chemin)


def lire_donnees() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, datetime]:
    """Les 4 fichiers de data/transformed/ et l'heure des données (date de repartition.csv, écrit en dernier)."""
    chemins = {nom: DATA_DIR / f"{nom}.csv" for nom in FICHIERS}
    if not all(chemin.exists() for chemin in chemins.values()):
        st.error("Données introuvables. Lancez d'abord le pipeline : `bash launch.sh` (ou `uv run bash 00_lancement/start.sh` en développement)")
        st.stop()

    donnees = {nom: charger(chemin, chemin.stat().st_mtime) for nom, chemin in chemins.items()}
    repartition, stations, bornes, arrondissements = (donnees[nom] for nom in FICHIERS)
    maj = datetime.fromtimestamp(chemins["repartition"].stat().st_mtime, ZoneInfo("Europe/Paris"))
    return repartition, stations, bornes, arrondissements, maj
