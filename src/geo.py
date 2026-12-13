"""geo.py — Fonctions géographiques de l'appli : suggérer des adresses et trouver les stations les plus proches.

Séparé de app.py pour que la logique soit testable sans lancer l'interface.
"""

import numpy as np
import pandas as pd
import requests

GEOCODAGE_URL = "https://data.geopf.fr/geocodage/search"  # API Géoplateforme (IGN), gratuite et sans clé
RAYON_TERRE_KM = 6371.0


def suggestions_adresses(texte: str, n: int = 5) -> list[tuple[str, float, float]]:
    """Adresses correspondant au texte tapé → [(adresse, latitude, longitude), ...], celles de Paris en premier.

    Renvoie une liste vide si le texte fait moins de 3 caractères (trop court pour chercher).
    """
    if len(texte.strip()) < 3:
        return []
    reponse = requests.get(GEOCODAGE_URL, params={"q": texte, "limit": 10}, timeout=5)
    reponse.raise_for_status()
    resultats = []
    for resultat in reponse.json().get("features", []):
        lon, lat = resultat["geometry"]["coordinates"]  # le format GeoJSON met la longitude en premier
        proprietes = resultat["properties"]
        a_paris = str(proprietes.get("citycode", "")).startswith("751")  # 75101 à 75120 = arrondissements
        resultats.append((proprietes.get("label", texte), lat, lon, a_paris))
    resultats.sort(key=lambda r: not r[3])  # Paris d'abord, l'ordre de pertinence est gardé sinon
    return [(adresse, lat, lon) for adresse, lat, lon, _ in resultats[:n]]


def distance_km(lat: float, lon: float, lats: pd.Series, lons: pd.Series) -> pd.Series:
    """Distance à vol d'oiseau (formule de haversine) entre un point et une série de points."""
    lat1, lon1 = np.radians(lat), np.radians(lon)
    lat2, lon2 = np.radians(lats), np.radians(lons)
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * RAYON_TERRE_KM * np.arcsin(np.sqrt(a))


def stations_proches(stations: pd.DataFrame, lat: float, lon: float, n: int = 3) -> pd.DataFrame:
    """Les n stations les plus proches qui ont au moins une borne disponible."""
    avec_dispo = stations[stations["nb_disponibles"] > 0].copy()
    avec_dispo["distance_km"] = distance_km(lat, lon, avec_dispo["lat"], avec_dispo["lon"])
    return avec_dispo.nsmallest(n, "distance_km")


def minutes_a_pied(distance_km: float, vitesse_kmh: float = 5.0) -> int:
    """Temps de marche estimé (au moins 1 minute), à partir d'une distance à vol d'oiseau."""
    return max(1, round(distance_km / vitesse_kmh * 60))