# Image unique du projet : elle contient Python et les bibliothèques,
# utilisée à la fois par le traitement (clean.sh, transform.sh) et par l'interface (app.sh).
FROM python:3.12-slim

# uv, copié depuis son image officielle (version fixée pour des installations reproductibles)
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /uvx /bin/

WORKDIR /code

# Utiliser le Python de l'image (ne pas en télécharger un autre) et copier les paquets plutôt que les lier
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

# Dépendances d'abord : cette étape reste en cache tant que pyproject.toml et uv.lock ne changent pas.
# --frozen : on installe exactement les versions de uv.lock, sans rien recalculer.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Les commandes « python » et « streamlit » des scripts utilisent l'environnement créé par uv
ENV PATH="/code/.venv/bin:$PATH"

COPY .streamlit/ ./.streamlit/
COPY src/ ./src/
