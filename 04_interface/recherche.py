"""Partie B de la page : adresse (avec suggestions) ou géolocalisation, les 3 stations les plus proches
et le bilan de l'arrondissement de la personne."""

import html
import re

import pandas as pd
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation
from streamlit_searchbox import st_searchbox

from affichage import bloc, jauge
from geo import distance_km, minutes_a_pied, stations_proches, suggestions_adresses


def arrondissement_adresse(adresse: str) -> int | None:
    """Arrondissement lu dans le code postal d'une adresse : '… 75005 Paris' → 5, '… 75116 Paris' → 16.

    Rien d'autre n'est lu : le numéro de rue ('5 Rue …') ne doit pas passer pour un arrondissement.
    """
    code_postal = re.search(r"\b75(?:0(\d{2})|1(16))\b", adresse)
    if not code_postal:
        return None
    numero = int(code_postal.group(1) or code_postal.group(2))
    return numero if 1 <= numero <= 20 else None


def zone_carte(numero: int | None) -> int | None:
    """Zone de la carte des arrondissements : 0 pour Paris Centre (1er à 4e), sinon le numéro."""
    return None if numero is None else 0 if numero <= 4 else numero


def suggerer_adresses(texte: str) -> list[tuple[str, tuple[float, float, str]]]:
    """Appelée à chaque frappe par la barre de recherche : (texte affiché, valeur renvoyée si choisi)."""
    try:
        return [(adresse, (lat, lon, adresse)) for adresse, lat, lon in suggestions_adresses(texte)]
    except requests.RequestException:
        return []  # service d'adresses indisponible : pas de suggestions plutôt qu'un plantage


def afficher_recherche(stations: pd.DataFrame, arrondissements: pd.DataFrame, part_libre: int):
    """Affiche la recherche et les 3 stations conseillées.

    Renvoie (vous, proches, mon_arr, bilan_quartier), utilisés par les cartes des parties C et D.
    """
    bloc('<h2 class="pl-question">Où veux-tu te brancher ?</h2>')
    colonne_recherche, colonne_geo = st.columns([4, 1], vertical_alignment="bottom")
    with colonne_recherche:
        choix = st_searchbox(
            suggerer_adresses,
            placeholder="Tape une adresse, ex. 10 rue de Rivoli",
            key="recherche_adresse",
            debounce=300,  # on attend 300 ms après la dernière frappe avant d'interroger l'API
        )
    with colonne_geo:
        if st.button("Me localiser", use_container_width=True):
            st.session_state["geoloc_demandee"] = True

    # Une nouvelle adresse choisie dans la liste devient le point de départ
    if choix is not None and choix != st.session_state.get("dernier_choix"):
        st.session_state["dernier_choix"] = choix
        st.session_state["depart"] = choix
        st.session_state.pop("station_zoomee", None)

    # Géolocalisation : le navigateur demande l'autorisation, puis renvoie la position (None tant qu'il n'a pas répondu)
    if st.session_state.get("geoloc_demandee"):
        position = get_geolocation()
        if position:
            st.session_state["geoloc_demandee"] = False
            if "coords" in position:
                coords = position["coords"]
                st.session_state["depart"] = (coords["latitude"], coords["longitude"], "Ta position actuelle")
                st.session_state.pop("station_zoomee", None)
            else:
                st.warning("Géolocalisation refusée ou indisponible : tape plutôt ton adresse.")

    vous, proches, mon_arr, bilan_quartier = None, None, None, ""
    depart = st.session_state.get("depart")
    if depart is not None:
        lat, lon, libelle = depart
        vous = pd.DataFrame({"lat": [lat], "lon": [lon]})
        proches = stations_proches(stations, lat, lon, n=3)
        bloc(f'<p class="pl-reconnue">Départ : <b>{html.escape(libelle)}</b></p>')

        # L'arrondissement de la personne (affiché juste avant la carte) : celui du code postal parisien de l'adresse.
        # Sans code postal (géolocalisation), on prend celui de la station la plus proche, seulement si elle est
        # à moins de 2 km : une adresse hors de Paris n'a pas d'arrondissement.
        mon_arr = zone_carte(arrondissement_adresse(libelle))
        if mon_arr is None and not stations.empty:
            distances = distance_km(lat, lon, stations["lat"], stations["lon"])
            la_plus_proche = distances.idxmin()
            if distances[la_plus_proche] <= 2 and pd.notna(stations.loc[la_plus_proche, "zone"]):
                mon_arr = int(stations.loc[la_plus_proche, "zone"])
        chez_moi = arrondissements[arrondissements["zone"] == mon_arr]
        if not chez_moi.empty:
            a = chez_moi.iloc[0]
            nb_pannes = int(a["nb_maintenance"])
            comparaison = "au-dessus" if a["part_libres"] >= part_libre else "en dessous"
            bilan_quartier = f"""
    <div class="pl-quartier">
      <span class="pl-arr">{a["arr"]}</span>
      Dans ton arrondissement : <b>{int(a["nb_disponibles"])} bornes libres</b> sur {int(a["nb_bornes"])}
      ({a["part_libres"]:.0f}&nbsp;%, {comparaison} de la moyenne de Paris)
      et {f'<b class="pl-rouge">{nb_pannes} en panne</b>' if nb_pannes else "aucune en panne"}.
    </div>"""

        if proches.empty or proches["distance_km"].iloc[0] > 10:
            st.warning("Aucune borne libre à moins de 10 km : es-tu bien à Paris ?")
            proches = None
        else:
            # Une colonne par station : la carte HTML, puis un bouton pour zoomer dessus
            for rang, (colonne, (_, s)) in enumerate(zip(st.columns(len(proches)), proches.iterrows())):
                libres, total_station = int(s["nb_disponibles"]), int(s["nb_bornes"])
                with colonne:
                    bloc(f"""
    <div class="pl-carte{' pl-premiere' if rang == 0 else ''}">
      <div class="pl-carte-haut"><span class="pl-rang-carte">{rang + 1}</span>
        <span class="pl-arr">{s["arr"]}</span></div>
      <div class="pl-adresse">{html.escape(s["adresse_courte"])}</div>
      {jauge(libres, total_station)}
      <div class="pl-libres"><b>{libres}</b> libre{"s" if libres > 1 else ""} sur {total_station}</div>
      <div class="pl-distance">{round(s["distance_km"] * 1000, -1):.0f} m · ~{minutes_a_pied(s["distance_km"])} min à pied</div>
    </div>""")
                    if st.button("Voir sur la carte", key=f"zoom_{rang}", use_container_width=True):
                        st.session_state["station_zoomee"] = (s["lat"], s["lon"])
            bloc('<p class="pl-note">Temps à pied estimé à vol d\'oiseau, à 5 km/h.</p>')
    return vous, proches, mon_arr, bilan_quartier
