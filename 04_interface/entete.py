"""Partie A de la page : badge de fraîcheur, titre, part de bornes libres et barre des statuts."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from affichage import COULEURS, bloc

# Logo du titre : une prise dessinée en SVG, dans la même encre que le texte
LOGO_PRISE = (
    '<svg class="pl-logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" aria-hidden="true">'
    '<g transform="rotate(-20 60 60)" stroke="#17171A" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="46" y1="8" x2="46" y2="32" stroke-width="8"/><line x1="74" y1="8" x2="74" y2="32" stroke-width="8"/>'
    '<path d="M28 32 H92 V52 Q92 76 68 80 V90 H52 V80 Q28 76 28 52 Z" fill="#17171A" stroke-width="4"/>'
    '<path d="M60 90 C60 110 30 100 30 118" fill="none" stroke-width="7"/></g></svg>'
)


def afficher_entete(repartition: pd.DataFrame, maj: datetime) -> int:
    """Affiche l'en-tête et renvoie la part de bornes libres dans Paris (en %), utile au bilan du quartier."""
    # Fraîcheur des données : le badge dit de quand elles datent
    age_min = int((datetime.now(ZoneInfo("Europe/Paris")) - maj).total_seconds() // 60)
    if age_min <= 15:
        badge = f'<div class="pl-badge"><span class="pl-point"></span>Belib\' en direct · {maj:%H:%M}</div>'
    else:
        depuis = f"{age_min} min" if age_min < 60 else f"{age_min // 60} h {age_min % 60:02d}"
        badge = f'<div class="pl-badge pl-badge-vieux">Données Belib\' de {maj:%H:%M} · il y a {depuis}</div>'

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
    return part_libre
