"""geo.py — Fonctions géographiques de l'appli : géocoder une adresse et trouver les stations les plus proches.

Séparé de app.py pour que la logique soit testable sans lancer l'interface.
"""

import numpy as np
import pandas as pd
import requests

GEOCODAGE_URL = "https://data.geopf.fr/geocodage/search"  # API Géoplateforme (IGN), gratuite et sans clé
RAYON_TERRE_KM = 6371.0


def geocoder(adresse: str) -> tuple[float, float, str] | None:
    """Adresse en texte → (latitude, longitude, adresse reconnue), ou None si rien n'est trouvé."""
    reponse = requests.get(GEOCODAGE_URL, params={"q": adresse, "limit": 1}, timeout=10)
    reponse.raise_for_status()
    resultats = reponse.json().get("features", [])
    if not resultats:
        return None
    lon, lat = resultats[0]["geometry"]["coordinates"]  # le format GeoJSON met la longitude en premier
    return lat, lon, resultats[0]["properties"].get("label", adresse)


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