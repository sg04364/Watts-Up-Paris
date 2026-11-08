"""app.py — Étape 3 du pipeline : l'interface Streamlit « Borne OK ? ».

Lancée dans Docker par scripts/app.sh. Lit les fichiers produits par process.py :
  - bornes.csv   → carte des bornes
  - stations.csv → stations proches d'une adresse, classement maintenance
"""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st

from geo import geocoder, stations_proches

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data/processed"))
BORNES_CSV = DATA_DIR / "bornes.csv"
STATIONS_CSV = DATA_DIR / "stations.csv"

COULEURS = {
    "Disponible": "#2E9E5B",
    "Occupée": "#E8A317",
    "En maintenance": "#D64545",
    "Autre": "#9AA0A6",
}
PASTILLES = {"Disponible": "🟢", "Occupée": "🟠", "En maintenance": "🔴", "Autre": "⚪"}


@st.cache_data
def charger(chemin: Path, date_fichier: float) -> pd.DataFrame:
    """Lit un CSV. date_fichier fait partie de la clé du cache : si le fichier est régénéré, il est relu."""
    return pd.read_csv(chemin)


st.set_page_config(page_title="Borne OK ?", page_icon="⚡", layout="wide")
st.title("⚡ Borne OK ?")

if not BORNES_CSV.exists() or not STATIONS_CSV.exists():
    st.error("Données introuvables. Lancez d'abord le pipeline : `bash launch.sh`")
    st.stop()

bornes = charger(BORNES_CSV, BORNES_CSV.stat().st_mtime)
stations = charger(STATIONS_CSV, STATIONS_CSV.stat().st_mtime)
maj = datetime.fromtimestamp(BORNES_CSV.stat().st_mtime, ZoneInfo("Europe/Paris"))
st.caption(f"État des bornes de recharge Belib' à Paris — données du {maj:%d/%m/%Y à %H:%M}")

# Chiffres clés
compte = bornes["statut"].value_counts()
colonnes = st.columns(4)
for colonne, statut in zip(colonnes, ["Disponible", "Occupée", "En maintenance", "Autre"]):
    colonne.metric(f"{PASTILLES[statut]} {statut}", int(compte.get(statut, 0)))

onglet_carte, onglet_recherche, onglet_maintenance = st.tabs(
    ["🗺️ Carte des bornes", "📍 Trouver une borne", "🔧 Stations en maintenance"]
)

# 1. Carte de toutes les bornes, colorées par statut
with onglet_carte:
    choix = st.multiselect("Statuts affichés", list(COULEURS), default=list(COULEURS))
    a_afficher = bornes[bornes["statut"].isin(choix)].assign(couleur=lambda d: d["statut"].map(COULEURS))
    st.map(a_afficher, latitude="lat", longitude="lon", color="couleur", size=35)
    st.caption(" · ".join(f"{PASTILLES[s]} {s}" for s in COULEURS))

# 2. Les 3 stations les plus proches d'une adresse, avec au moins une borne disponible
with onglet_recherche:
    adresse = st.text_input("Votre adresse", placeholder="ex. 10 rue de Rivoli, Paris")
    if adresse:
        try:
            resultat = geocoder(adresse)
        except requests.RequestException:
            st.error("Le service de géocodage ne répond pas. Réessayez dans un instant.")
            st.stop()
        if resultat is None:
            st.warning("Adresse introuvable. Essayez avec le numéro, la rue et « Paris ».")
            st.stop()

        lat, lon, adresse_reconnue = resultat
        proches = stations_proches(stations, lat, lon, n=3)
        st.write(f"Adresse reconnue : **{adresse_reconnue}**")
        if proches.empty or proches["distance_km"].iloc[0] > 10:
            st.warning("Aucune station disponible à moins de 10 km : l'adresse est-elle bien à Paris ?")

        st.dataframe(
            proches.assign(distance=(proches["distance_km"] * 1000).round(-1).astype(int))[
                ["adresse_station", "nb_disponibles", "nb_bornes", "distance"]
            ].rename(columns={
                "adresse_station": "Station",
                "nb_disponibles": "Bornes disponibles",
                "nb_bornes": "Bornes au total",
                "distance": "Distance (m)",
            }),
            hide_index=True,
            use_container_width=True,
        )
        point_depart = pd.DataFrame({"lat": [lat], "lon": [lon], "couleur": ["#1F6FEB"]})
        st.map(
            pd.concat([point_depart, proches[["lat", "lon"]].assign(couleur=COULEURS["Disponible"])]),
            latitude="lat", longitude="lon", color="couleur", size=25,
        )
        st.caption("🔵 Votre adresse · 🟢 Stations avec une borne disponible")

# 3. Classement des stations qui ont le plus de bornes en maintenance en ce moment
with onglet_maintenance:
    en_maintenance = stations[stations["nb_maintenance"] > 0].sort_values(
        ["nb_maintenance", "nb_bornes"], ascending=[False, True]
    )
    st.write(
        f"**{len(en_maintenance)}** stations sur {len(stations)} ont au moins une borne en maintenance "
        f"({int(stations['nb_maintenance'].sum())} bornes au total)."
    )
    st.dataframe(
        en_maintenance.head(10)[["adresse_station", "arrondissement", "nb_maintenance", "nb_bornes"]].rename(columns={
            "adresse_station": "Station",
            "arrondissement": "Arrondissement",
            "nb_maintenance": "Bornes en maintenance",
            "nb_bornes": "Bornes au total",
        }),
        hide_index=True,
        use_container_width=True,
    )