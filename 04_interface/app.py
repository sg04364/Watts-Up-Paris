"""Étape 4 du pipeline : l'interface Streamlit « Watt's Up Paris ».

Lancée par 04_interface/interface.sh. Elle ne refait pas les calculs du pipeline : elle affiche
les fichiers préparés par l'étape 3 dans data/transformed/. Seul ce qui dépend de la personne
se calcule ici : les stations proches de son adresse et son arrondissement.

La page a quatre parties, chacune dans son fichier :
  - entete.py                → A : badge de fraîcheur, titre, part de bornes libres, barre des statuts
  - recherche.py             → B : adresse ou géolocalisation, 3 stations conseillées, bilan du quartier
  - carte_bornes.py          → C : la carte de toutes les bornes
  - carte_arrondissements.py → D : les arrondissements sur une carte de Paris
Fichiers partagés : donnees.py (lecture des données), affichage.py (couleurs, HTML), geo.py (distances,
adresses), style.css (mise en forme).
"""

from pathlib import Path

import streamlit as st

from affichage import bloc
from carte_arrondissements import afficher_carte_arrondissements
from carte_bornes import afficher_carte_bornes
from donnees import lire_donnees
from entete import afficher_entete
from recherche import afficher_recherche

STYLE_CSS = Path(__file__).parent / "style.css"

st.set_page_config(page_title="Watt's Up Paris", page_icon="🔌", layout="wide")
bloc(f"<style>{STYLE_CSS.read_text(encoding='utf-8')}</style>")

repartition, stations, bornes, arrondissements, maj = lire_donnees()

part_libre = afficher_entete(repartition, maj)
vous, proches, mon_arr, bilan_quartier = afficher_recherche(stations, arrondissements, part_libre)
afficher_carte_bornes(bornes, vous, proches, bilan_quartier)
afficher_carte_arrondissements(arrondissements, mon_arr)

# Pied de page : sources des données
bloc("""
<div class="pl-pied">
  Données : <a href="https://opendata.paris.fr/explore/dataset/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/" target="_blank">Paris Data, Belib' temps réel</a>
  · Adresses : <a href="https://geoservices.ign.fr/" target="_blank">Géoplateforme IGN</a>
</div>
""")

