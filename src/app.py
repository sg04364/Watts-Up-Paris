"""app.py — Étape 4 du pipeline : l'interface Streamlit « Watt's Up Paris ».

Lancée par scripts/app.sh. Ne fait aucun calcul sur les données : elle affiche
les fichiers déjà préparés par transform.py dans data/transformed/ :
  - repartition.csv → en-tête (part de bornes libres, barre des statuts)
  - stations.csv    → les 3 stations les plus proches d'une adresse
  - bornes.csv      → la carte
  - arrondissements.csv → la carte des arrondissements (contours fixes dans src/carte_paris.json, 1er à 4e = « Centre »)
Seule la recherche des stations proches se calcule ici, car elle dépend de l'adresse tapée.
Le style (couleurs, polices, cartes) est défini dans src/style.css.
"""

import html
import json
import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation
from streamlit_searchbox import st_searchbox

from geo import distance_km, minutes_a_pied, stations_proches, suggestions_adresses

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent / "data" / "transformed"))
FICHIERS = ["repartition", "stations", "bornes", "arrondissements"]
STYLE_CSS = Path(__file__).parent / "style.css"
CARTE_PARIS = Path(__file__).parent / "carte_paris.json"  # contours fixes des 20 arrondissements

COULEURS = {
    "Disponible": "#22A55B",
    "Occupée": "#F59E0B",
    "En maintenance": "#EF4444",
    "Autre": "#A8A29E",
}
COULEUR_VOUS = "#2563EB"
COULEUR_ENCRE = "#17171A"
ROSE_EVITER, VERT_IDEAL = (246, 196, 196), (134, 206, 156)  # extrémités du dégradé de la carte des arrondissements
# Logo du titre : une prise dessinée en SVG, dans la même encre que le texte
LOGO_PRISE = (
    '<svg class="pl-logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" aria-hidden="true">'
    '<g transform="rotate(-20 60 60)" stroke="#17171A" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="46" y1="8" x2="46" y2="32" stroke-width="8"/><line x1="74" y1="8" x2="74" y2="32" stroke-width="8"/>'
    '<path d="M28 32 H92 V52 Q92 76 68 80 V90 H52 V80 Q28 76 28 52 Z" fill="#17171A" stroke-width="4"/>'
    '<path d="M60 90 C60 110 30 100 30 118" fill="none" stroke-width="7"/></g></svg>'
)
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


def numero_arrondissement(texte: str) -> int | None:
    """Numéro d'arrondissement tiré d'un code postal ('... 75005 Paris' → 5) ou d'un libellé ('5e', '1er' → 5)."""
    code_postal = re.search(r"\b750(\d{2})\b", texte)
    if code_postal:
        return int(code_postal.group(1))
    debut = re.match(r"\s*(\d+)", texte)
    return int(debut.group(1)) if debut else None


def zone_carte(numero: int | None) -> int | None:
    """Zone de la carte des arrondissements : 0 pour Paris Centre (1er à 4e), sinon le numéro."""
    return None if numero is None else 0 if numero <= 4 else numero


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
repartition, stations, bornes, arrondissements = (donnees[nom] for nom in FICHIERS)
maj = datetime.fromtimestamp(chemins["repartition"].stat().st_mtime, ZoneInfo("Europe/Paris"))

# Fraîcheur des données : on dit honnêtement de quand elles datent
age_min = int((datetime.now(ZoneInfo("Europe/Paris")) - maj).total_seconds() // 60)
if age_min <= 15:
    badge = f'<div class="pl-badge"><span class="pl-point"></span>Belib\' en direct · {maj:%H:%M}</div>'
else:
    depuis = f"{age_min} min" if age_min < 60 else f"{age_min // 60} h {age_min % 60:02d}"
    badge = f'<div class="pl-badge pl-badge-vieux">Données Belib\' de {maj:%H:%M} · il y a {depuis}</div>'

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
  <h1 class="pl-titre">Watt's Up <span>Paris</span> {LOGO_PRISE}</h1>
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

    # L'arrondissement de la personne (affiché juste avant la carte) : celui du code postal de l'adresse, sinon celui de la station la plus proche
    mon_arr = zone_carte(numero_arrondissement(libelle))
    if mon_arr is None and not stations.empty:
        la_plus_proche = distance_km(lat, lon, stations["lat"], stations["lon"]).idxmin()
        mon_arr = stations.loc[la_plus_proche, "zone"] if pd.notna(stations.loc[la_plus_proche, "zone"]) else None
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

# 3. La carte : tout Paris par défaut, zoomée sur ton quartier ou sur la station choisie
# Le bilan de l'arrondissement de la personne, juste avant la carte
if bilan_quartier:
    bloc(bilan_quartier)

bloc('<h2 class="pl-section">La carte des bornes</h2>')
bloc('<p class="pl-sous-titre">Chaque point est une borne. Survole un point pour voir son adresse et son état.</p>')
colonne_filtre, colonne_recentrer = st.columns([3, 1], vertical_alignment="center")
with colonne_filtre:
    seulement_libres = st.toggle("Montrer seulement les bornes libres")
with colonne_recentrer:
    # Revient à la vue de départ (ton quartier, sinon tout Paris) après avoir zoomé ou déplacé la carte
    if st.button("Recentrer la carte", use_container_width=True):
        st.session_state.pop("station_zoomee", None)
        st.session_state["recentrages"] = st.session_state.get("recentrages", 0) + 1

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
    # Une nouvelle clé recrée la carte : c'est ce qui la remet à la vue de départ si on l'a déplacée à la main
    key=f"carte_bornes_{st.session_state.get('recentrages', 0)}",
)
if vous is not None:
    bloc(
        f'<p class="pl-legende pl-note"><span><i style="background:{COULEUR_VOUS}"></i>Ton point de départ</span>'
        '<span><i style="background:#FFD60A"></i>Les 3 stations conseillées</span></p>'
    )

# 4. Les arrondissements sur une carte de Paris : couleur selon le score, part de bornes libres, pannes
def couleur_score(score: float, moyenne: float, ecart: float) -> str:
    """Rose sous la moyenne de Paris, blanc autour, vert au-dessus (même dégradé que la légende)."""
    t = max(-1.0, min(1.0, (score - moyenne) / ecart)) if ecart else 0.0
    cible = ROSE_EVITER if t < 0 else VERT_IDEAL
    return "rgb({},{},{})".format(*(round(255 + (c - 255) * abs(t)) for c in cible))


def carte_arrondissements(arr: pd.DataFrame, chez_toi: int | None) -> str:
    """Dessine en SVG les arrondissements (contours fixes de src/carte_paris.json), colorés selon leur score.

    Chaque zone a la même étiquette, centrée sur sa forme : nom, part de bornes libres, bornes en panne.
    La zone 0 est Paris Centre (1er à 4e) : ses 4 morceaux ont la même couleur et une seule étiquette.
    """
    carte = json.loads(CARTE_PARIS.read_text(encoding="utf-8"))
    par_zone = {int(a["zone"]): a for _, a in arr.iterrows()}
    meilleur = int(arr.iloc[0]["zone"])
    moyenne = arr["score"].mean()
    # 90e centile des écarts : un arrondissement extrême (ex. 1 seule borne, libre) n'écrase pas les autres couleurs
    ecart = (arr["score"] - moyenne).abs().quantile(0.9)

    def points(contour: list) -> str:
        return " ".join(f"{x},{y}" for x, y in contour)

    formes, traits, textes = [], [], []
    for cle, zone in carte["zones"].items():
        numero, a = int(cle), par_zone.get(int(cle))
        fond = couleur_score(a["score"], moyenne, ecart) if a is not None else "#E7E1D6"
        formes += [f'<polygon points="{points(c)}" fill="{fond}" class="pl-arr-forme"/>' for c in zone["parties"]]
        if numero == meilleur:
            traits.append(f'<polygon points="{points(zone["contour"])}" class="pl-arr-trait-meilleur"/>')
        if numero == chez_toi:
            traits.append(f'<polygon points="{points(zone["contour"])}" class="pl-arr-trait-moi"/>')

        # Étiquette : des lignes de même hauteur, centrées verticalement sur le point fourni par le JSON
        lignes = [f'<tspan class="pl-arr-nom">{zone["nom"]}</tspan>']
        if a is not None:
            pannes = int(a["nb_maintenance"])
            lignes.append(f'<tspan class="pl-arr-pct">{a["part_libres"]:.0f} %</tspan>')
            lignes.append(f'<tspan class="pl-arr-pannes{" pl-arr-zero" if not pannes else ""}">● {pannes}</tspan>')
        x, y = zone["etiquette"]
        haut = y - 8 * (len(lignes) - 1) + 5
        textes.append(f'<text x="{x}" y="{haut}" class="pl-arr-etiquette">' + "".join(
            ligne.replace("<tspan ", f'<tspan x="{x}" dy="{0 if i == 0 else 16}" ', 1) for i, ligne in enumerate(lignes)
        ) + "</text>")
    traits.sort(key=lambda t: "moi" in t)  # « chez toi » par-dessus « meilleur » si c'est le même
    return (f'<svg class="pl-arr-carte" viewBox="0 0 {carte["largeur"]} {carte["hauteur"]}" role="img" '
            f'aria-label="Carte des arrondissements de Paris">{"".join(formes + traits + textes)}</svg>')


if len(arrondissements) >= 6:
    a_eviter = arrondissements.tail(3).iloc[::-1]
    liste_eviter = ", ".join(f'le {a}' for a in a_eviter["arr"])
    legende_arr = f"""
<div class="pl-arr-legende">
  <div><div class="pl-arr-degrade"></div><div class="pl-arr-degrade-mots"><span>à éviter</span><span>moyen</span><span>idéal</span></div></div>
  <span><i class="pl-arr-point"></i>bornes en panne</span>
  {'<span><i class="pl-arr-carre pl-arr-carre-moi"></i>chez toi</span>' if mon_arr is not None else ""}
  <span><i class="pl-arr-carre"></i>le meilleur en ce moment</span>
</div>"""
    bloc(f"""
<h2 class="pl-section">Quel arrondissement pour se brancher ?</h2>
<p class="pl-sous-titre">En ce moment, c'est dans le <b>{arrondissements.iloc[0]["arr"]}</b> qu'il est le plus facile de se brancher.
Évite plutôt {liste_eviter}.</p>
<div class="pl-arr-bloc">{carte_arrondissements(arrondissements, mon_arr)}{legende_arr}
<p class="pl-arr-note">La couleur combine les bornes libres et les pannes. Le chiffre est la part de bornes libres.</p></div>
""")

# Pied de page : sources des données
bloc("""
<div class="pl-pied">
  Données : <a href="https://opendata.paris.fr/explore/dataset/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/" target="_blank">Paris Data — Belib' temps réel</a>
  · Adresses : <a href="https://geoservices.ign.fr/" target="_blank">Géoplateforme IGN</a>
</div>
""")
