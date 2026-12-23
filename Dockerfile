# Image de déploiement de Watt's Up Paris (en développement, on n'utilise pas Docker : voir le README).
# Tout le pipeline tourne dans cette image : les scripts bash, curl, Python et l'interface.
# On ne compte pas sur ce que contient l'image de base : on installe nous-mêmes bash et curl.
# Base officielle et légère, avec la version de Debian fixée (trixie = Debian 13) pour qu'elle ne change pas sans prévenir
FROM python:3.12-slim-trixie

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash curl ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/*

# uv, copié depuis son image officielle (version fixée pour des installations reproductibles)
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /uvx /bin/

WORKDIR /code

# Utiliser le Python de l'image (ne pas en télécharger un autre) et copier les paquets plutôt que les lier.
# UV_COMPILE_BYTECODE=1 : le Python est précompilé à la construction, l'appli démarre plus vite.
# UV_NO_CACHE=1 : uv ne garde pas son cache de téléchargement dans l'image (environ 370 Mo inutiles).
# HOME=/tmp : l'appli peut tourner avec n'importe quel utilisateur (voir docker-compose.yml).
# TZ=Europe/Paris : les logs affichent l'heure de Paris.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1 \
    HOME=/tmp \
    TZ=Europe/Paris

# Dépendances d'abord : cette étape reste en cache tant que pyproject.toml et uv.lock ne changent pas.
# --frozen : on installe exactement les versions de uv.lock, sans rien recalculer.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev

# Les commandes « python » et « streamlit » des scripts utilisent l'environnement créé par uv
ENV PATH="/code/.venv/bin:$PATH"

COPY .streamlit/ ./.streamlit/
COPY 00_lancement/ ./00_lancement/
COPY 01_extraction/ ./01_extraction/
COPY 02_nettoyage/ ./02_nettoyage/
COPY 03_transformation/ ./03_transformation/
COPY 04_interface/ ./04_interface/

# L'interface écoute sur le port 8501
EXPOSE 8501

# Toutes les 30 s, Docker vérifie que l'interface répond (« docker ps » affiche alors healthy ou unhealthy).
# --start-period : le temps de récupérer et préparer les données avant le premier contrôle.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD curl -fs http://localhost:8501/_stcore/health || exit 1

# Au démarrage du conteneur : tout le pipeline (récupération → nettoyage → transformation → interface)
CMD ["bash", "00_lancement/start.sh"]
