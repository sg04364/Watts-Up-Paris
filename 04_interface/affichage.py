"""Outils d'affichage partagés par les parties de la page : couleurs, HTML, jauge."""

import streamlit as st

COULEURS = {
    "Disponible": "#22A55B",
    "Occupée": "#F59E0B",
    "En maintenance": "#EF4444",
    "Autre": "#A8A29E",
}
COULEUR_VOUS = "#2563EB"
COULEUR_ENCRE = "#17171A"


def jauge(nb_libres: int, nb_total: int, maximum: int = 12) -> str:
    """Une case verte par borne libre, une case grise par borne prise (au plus `maximum` cases)."""
    cases = ['<span class="pl-case pl-libre"></span>'] * min(nb_libres, maximum)
    cases += ['<span class="pl-case"></span>'] * max(0, min(nb_total, maximum) - nb_libres)
    plus = '<span class="pl-plus">+</span>' if nb_total > maximum else ""
    return f'<div class="pl-jauge">{"".join(cases)}{plus}</div>'


def rgb(couleur_hex: str) -> list[int]:
    """'#22A55B' → [34, 165, 91] : pydeck attend des couleurs en liste de nombres."""
    return [int(couleur_hex[i:i + 2], 16) for i in (1, 3, 5)]


def bloc(contenu_html: str) -> None:
    """Affiche du HTML. Les lignes sont désindentées : sinon Markdown prendrait l'indentation pour du code."""
    lignes = (ligne.strip() for ligne in contenu_html.splitlines())
    st.markdown("\n".join(ligne for ligne in lignes if ligne), unsafe_allow_html=True)
