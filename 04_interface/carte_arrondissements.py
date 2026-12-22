"""Partie D de la page : les arrondissements sur une carte de Paris, colorés selon leur score."""

import json
from pathlib import Path

import pandas as pd

from affichage import bloc

CARTE_PARIS = Path(__file__).parent / "carte_paris.json"  # contours fixes des arrondissements
ROSE_EVITER, VERT_IDEAL = (246, 196, 196), (134, 206, 156)  # extrémités du dégradé de la carte des arrondissements


def couleur_score(score: float, moyenne: float, ecart: float) -> str:
    """Rose sous la moyenne de Paris, blanc autour, vert au-dessus (même dégradé que la légende)."""
    t = max(-1.0, min(1.0, (score - moyenne) / ecart)) if ecart else 0.0
    cible = ROSE_EVITER if t < 0 else VERT_IDEAL
    return "rgb({},{},{})".format(*(round(255 + (c - 255) * abs(t)) for c in cible))


def carte_arrondissements(arr: pd.DataFrame, chez_toi: int | None) -> str:
    """Dessine en SVG les arrondissements (contours fixes de carte_paris.json), colorés selon leur score.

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



def afficher_carte_arrondissements(arrondissements: pd.DataFrame, mon_arr) -> None:
    """Affiche le titre, la phrase « où aller / quoi éviter », la carte et sa légende."""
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
