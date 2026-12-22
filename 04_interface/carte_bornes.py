"""Partie C de la page : la carte de toutes les bornes (tout Paris, ou zoomée sur le quartier ou une station)."""

import pandas as pd
import pydeck as pdk
import streamlit as st

from affichage import COULEUR_ENCRE, COULEUR_VOUS, COULEURS, bloc, rgb

FOND_DE_CARTE = "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"  # Carto, gratuit et sans clé
VUE_PARIS = {"latitude": 48.8566, "longitude": 2.3522, "zoom": 11.3}
ZOOM_QUARTIER = 15  # après une adresse ou une géolocalisation
ZOOM_STATION = 17.5  # après un clic sur « Voir sur la carte »


def afficher_carte_bornes(bornes: pd.DataFrame, vous, proches, bilan_quartier: str) -> None:
    """Affiche le bilan du quartier (s'il y en a un), puis la carte des bornes."""
    # Le bilan de l'arrondissement de la personne, juste avant la carte
    if bilan_quartier:
        bloc(bilan_quartier)

    bloc('<h2 class="pl-section">La carte des bornes</h2>')
    bloc('<p class="pl-sous-titre">Chaque point est une borne. Survole un point pour voir son adresse et son état.</p>')
    seulement_libres = st.toggle("Montrer seulement les bornes libres")

    station_zoomee = st.session_state.get("station_zoomee")
    if station_zoomee is not None:
        vue = {"latitude": station_zoomee[0], "longitude": station_zoomee[1], "zoom": ZOOM_STATION}
    elif vous is not None:
        vue = {"latitude": vous["lat"].iloc[0], "longitude": vous["lon"].iloc[0], "zoom": ZOOM_QUARTIER}
    else:
        vue = VUE_PARIS

    points = bornes[bornes["statut"] == "Disponible"] if seulement_libres else bornes
    points = points.assign(
        couleur=points["statut"].map(lambda statut: rgb(COULEURS[statut]))
    )

    calques = [
        pdk.Layer(  # toutes les bornes, colorées par statut ; survol = adresse et statut
            "ScatterplotLayer", data=points, get_position=["lon", "lat"], get_fill_color="couleur",
            get_radius=6, radius_min_pixels=4, radius_max_pixels=12,
            stroked=True, get_line_color=rgb(COULEUR_ENCRE), line_width_min_pixels=1, pickable=True,
        )
    ]
    if proches is not None:
        calques.append(pdk.Layer(  # les 3 stations conseillées, en gros points jaunes
            "ScatterplotLayer", data=proches[["lat", "lon"]], get_position=["lon", "lat"],
            get_fill_color=[255, 214, 10], get_radius=14, radius_min_pixels=10,
            stroked=True, get_line_color=rgb(COULEUR_ENCRE), line_width_min_pixels=3,
        ))
    if vous is not None:
        calques.append(pdk.Layer(  # ton point de départ
            "ScatterplotLayer", data=vous, get_position=["lon", "lat"],
            get_fill_color=rgb(COULEUR_VOUS), get_radius=10, radius_min_pixels=9,
            stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=3,
        ))

    st.pydeck_chart(
        pdk.Deck(
            layers=calques,
            initial_view_state=pdk.ViewState(**vue),
            map_style=FOND_DE_CARTE,
            tooltip={"text": "{adresse_station}\n{statut}"},
        ),
        use_container_width=True,
    )
    if vous is not None:
        bloc(
            f'<p class="pl-legende pl-note"><span><i style="background:{COULEUR_VOUS}"></i>Ton point de départ</span>'
            '<span><i style="background:#FFD60A"></i>Les 3 stations conseillées</span></p>'
        )
