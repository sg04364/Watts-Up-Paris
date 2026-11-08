# Image unique du projet : elle contient Python et les bibliothèques,
# utilisée à la fois par le traitement (process.sh) et, plus tard, par l'interface.
FROM python:3.12-slim

WORKDIR /code

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY .streamlit/ ./.streamlit/

COPY src/ ./src/