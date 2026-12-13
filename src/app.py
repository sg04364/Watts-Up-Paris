"""app.py — Étape 4 du pipeline : l'interface Streamlit « Watt's Up Paris ».

Lancée par scripts/app.sh. Ne fait aucun calcul sur les données : elle affiche
les fichiers déjà préparés par transform.py dans data/transformed/ :
  - repartition.csv → en-tête (part de bornes libres, barre des statuts)
  - stations.csv    → les 3 stations les plus proches d'une adresse
  - bornes.csv      → la carte
  - pannes.csv      → le mur des bornes en panne
Seule la recherche des stations proches se calcule ici, car elle dépend de l'adresse tapée.
Le style (couleurs, polices, cartes) est défini dans src/style.css.
"""

import html
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation
from streamlit_searchbox import st_searchbox

from geo import minutes_a_pied, stations_proches, suggestions_adresses

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent / "data" / "transformed"))
FICHIERS = ["repartition", "stations", "bornes", "pannes"]
STYLE_CSS = Path(__file__).parent / "style.css"

COULEURS = {
    "Disponible": "#22A55B",
    "Occupée": "#F59E0B",
    "En maintenance": "#EF4444",
    "Autre": "#A8A29E",
}
COULEUR_VOUS = "#2563EB"
COULEUR_ENCRE = "#17171A"
MEDAILLES = ["🥇", "🥈", "🥉"]
FOND_DE_CARTE = "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"  # Carto, gratuit et sans clé
VUE_PARIS = {"latitude": 48.8566, "longitude": 2.3522, "zoom": 11.3}
ZOOM_QUARTIER = 15  # après une adresse ou une géolocalisation
ZOOM_STATION = 17.5  # après un clic sur « Voir sur la carte »


# ---------- Fonctions d'aide ----------

@st.cache_data
def charger(chemin: Path, date_fichier: float) -> pd.DataFrame:
    """Lit un CSV. date_fichier fait partie de la clé du cache : si le fichier est régénéré, il est relu."""
    return pd.read_csv(chemin)


def jauge(nb_libres: int, nb_total: int, maximum: int = 12) -> str:
    """Une case verte par borne libre, une case grise par borne prise (au plus `maximum` cases)."""
    cases = ['<span class="pl-case pl-libre"></span>'] * min(nb_libres, maximum)
    cases += ['<span class="pl-case"></span>'] * max(0, min(nb_total, maximum) - nb_libres)
    plus = '<span class="pl-plus">+</span>' if nb_total > maximum else ""
    return f'<div class="pl-jauge">{"".join(cases)}{plus}</div>'


def rgb(couleur_hex: str) -> list[int]:
    """'#22A55B' → [34, 165, 91] : pydeck attend des couleurs en liste de nombres."""
    return [int(couleur_hex[i:i + 2], 16) for i in (1, 3, 5)]


def suggerer_adresses(texte: str) -> list[tuple[str, tuple[float, float, str]]]:
    """Appelée à chaque frappe par la barre de recherche : (texte affiché, valeur renvoyée si choisi)."""
    try:
        return [(adresse, (lat, lon, adresse)) for adresse, lat, lon in suggestions_adresses(texte)]
    except requests.RequestException:
        return []  # service d'adresses indisponible : pas de suggestions plutôt qu'un plantage


def bloc(contenu_html: str) -> None:
    """Affiche du HTML. Les lignes sont désindentées : sinon Markdown prendrait l'indentation pour du code."""
    lignes = (ligne.strip() for ligne in contenu_html.splitlines())
    st.markdown("\n".join(ligne for ligne in lignes if ligne), unsafe_allow_html=True)


# ---------- Page ----------

st.set_page_config(page_title="Watt's Up Paris", page_icon="🔌", layout="wide")
bloc(f"<style>{STYLE_CSS.read_text(encoding='utf-8')}</style>")

chemins = {nom: DATA_DIR / f"{nom}.csv" for nom in FICHIERS}
if not all(chemin.exists() for chemin in chemins.values()):
    st.error("Données introuvables. Lancez d'abord le pipeline : `bash launch.sh` (ou `uv run bash scripts/start.sh` en développement)")
    st.stop()

donnees = {nom: charger(chemin, chemin.stat().st_mtime) for nom, chemin in chemins.items()}
repartition, stations, bornes, pannes = (donnees[nom] for nom in FICHIERS)
maj = datetime.fromtimestamp(chemins["repartition"].stat().st_mtime, ZoneInfo("Europe/Paris"))

# Fraîcheur des données : on dit honnêtement de quand elles datent
age_min = int((datetime.now(ZoneInfo("Europe/Paris")) - maj).total_seconds() // 60)
if age_min <= 15:
    badge = f'<div class="pl-badge">⚡ Belib\' en direct · {maj:%H:%M}</div>'
else:
    depuis = f"{age_min} min" if age_min < 60 else f"{age_min // 60} h {age_min % 60:02d}"
    badge = f'<div class="pl-badge pl-badge-vieux">⏳ Données Belib\' de {maj:%H:%M} · il y a {depuis}</div>'

# 1. En-tête : nom, accroche calculée en direct, barre de répartition des statuts
statuts = repartition.set_index("statut")
part_libre = round(statuts.loc["Disponible", "part"])
segments = "".join(
    f'<div style="width:{statuts.loc[s, "part"]}%;background:{c}"></div>'
    for s, c in COULEURS.items() if statuts.loc[s, "nombre"] > 0
)
legende = "".join(
    f'<span><i style="background:{c}"></i>{s} <b>{statuts.loc[s, "nombre"]}</b></span>'
    for s, c in COULEURS.items()
)
bloc(f"""
<div class="pl-hero">
  {badge}
  <h1 class="pl-titre">Watt's<span>Up Paris</span> 🔌</h1>
  <p class="pl-accroche">En ce moment, <mark>{part_libre}&nbsp;%</mark> des bornes de recharge de Paris sont libres.</p>
  <div class="pl-barre">{segments}</div>
  <div class="pl-legende">{legende}</div>
</div>
""")

# 2. Recherche d'abord : adresse (avec suggestions) ou géolocalisation → les 3 stations les plus proches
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
    if st.button("📍 Me localiser", use_container_width=True):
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

vous, proches = None, None
depart = st.session_state.get("depart")
if depart is not None:
    lat, lon, libelle = depart
    vous = pd.DataFrame({"lat": [lat], "lon": [lon]})
    proches = stations_proches(stations, lat, lon, n=3)
    bloc(f'<p class="pl-reconnue">📍 {html.escape(libelle)}</p>')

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
  <div class="pl-carte-haut"><span class="pl-medaille">{MEDAILLES[rang]}</span>
    <span class="pl-arr">{s["arr"]}</span></div>
  <div class="pl-adresse">{html.escape(s["adresse_courte"])}</div>
  {jauge(libres, total_station)}
  <div class="pl-libres"><b>{libres}</b> libre{"s" if libres > 1 else ""} sur {total_station}</div>
  <div class="pl-distance">🚶 {round(s["distance_km"] * 1000, -1):.0f} m · ~{minutes_a_pied(s["distance_km"])} min</div>
</div>""")
                if st.button("🔍 Voir sur la carte", key=f"zoom_{rang}", use_container_width=True):
                    st.session_state["station_zoomee"] = (s["lat"], s["lon"])
        bloc('<p class="pl-note">Temps à pied estimé à vol d\'oiseau, à 5 km/h.</p>')

# 3. La carte : tout Paris par défaut, zoomée sur ton quartier ou sur la station choisie
station_zoomee = st.session_state.get("station_zoomee")
if station_zoomee is not None:
    vue = {"latitude": station_zoomee[0], "longitude": station_zoomee[1], "zoom": ZOOM_STATION}
elif vous is not None:
    vue = {"latitude": vous["lat"].iloc[0], "longitude": vous["lon"].iloc[0], "zoom": ZOOM_QUARTIER}
else:
    vue = VUE_PARIS

bloc(f'<h2 class="pl-section">{"🗺️ Autour de toi" if vous is not None else "🗺️ Paris, borne par borne"}</h2>')
seulement_libres = st.toggle("Montrer seulement les bornes libres")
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
    bloc('<p class="pl-note">🔵 Ton point de départ · 🟡 Les 3 stations conseillées · survole un point pour voir son adresse</p>')

# 4. Le mur des bornes en panne
lignes = "".join(
    f"""<div class="pl-panne">
  <span class="pl-rang">{rang}</span>
  <span class="pl-panne-adresse">{html.escape(s["adresse_courte"])}
    <span class="pl-arr">{s["arr"]}</span></span>
  <span class="pl-cles">{"🔧" * min(int(s["nb_maintenance"]), 8)}</span>
  <span class="pl-panne-nb"><b>{int(s["nb_maintenance"])}</b>/{int(s["nb_bornes"])}</span>
</div>"""
    for rang, (_, s) in enumerate(pannes.head(5).iterrows(), start=1)
)
bloc(f"""
<h2 class="pl-section">🔧 Le mur des bornes en panne</h2>
<p class="pl-sous-titre"><b>{len(pannes)}</b> station{"s" if len(pannes) > 1 else ""} sur {len(stations)}
{"ont" if len(pannes) > 1 else "a"} au moins une borne en maintenance en ce moment. Le top 5 :</p>
<div class="pl-mur">{lignes or "<p>Aucune borne en panne. Champagne ! 🥂</p>"}</div>
""")

# Pied de page : sources des données
bloc("""
<div class="pl-pied">
  Données : <a href="https://opendata.paris.fr/explore/dataset/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/" target="_blank">Paris Data — Belib' temps réel</a>
  · Adresses : <a href="https://geoservices.ign.fr/" target="_blank">Géoplateforme IGN</a>
</div>
""")
