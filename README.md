# Watt's Up Paris

**Trouver une borne de recharge Belib' libre à Paris, en temps réel.**

Watt's Up Paris est une application web qui affiche l'état en direct des quelque 2 000 points de recharge pour véhicules électriques du réseau public parisien **Belib'**. Elle répond à trois questions :

1. **Combien de bornes sont libres en ce moment à Paris ?** Une barre en haut de page montre la part de bornes disponibles, occupées, en maintenance ou dans un autre état.
2. **Où me brancher près de chez moi ?** On tape une adresse, ou on se géolocalise, et l'app propose les 3 stations les plus proches qui ont au moins une borne libre, avec la distance et le temps de marche.
3. **Quelles stations sont en panne ?** Le « mur des bornes en panne » classe les stations qui ont le plus de bornes en maintenance.

Les données viennent de l'API ouverte de la Ville de Paris ([Paris Data — Belib' temps réel](https://opendata.paris.fr/explore/dataset/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/)). Elles sont récupérées à nouveau à chaque lancement de l'application.

---

## Sommaire

1. [Lancer l'application en local](#1-lancer-lapplication-en-local)
2. [Architecture et fonctionnement de chaque étape](#2-architecture-et-fonctionnement-de-chaque-étape)
3. [Guide d'utilisation de l'application](#3-guide-dutilisation-de-lapplication)
4. [Structure du projet](#4-structure-du-projet)

---

## 1. Lancer l'application en local

### 1.1 Prérequis

| | macOS | Linux (Ubuntu) | Windows 10 / 11 |
| --- | --- | --- | --- |
| **Docker** | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Docker Engine : `sudo apt install docker.io`, puis `sudo usermod -aG docker $USER` et se reconnecter | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (avec WSL 2) |
| **uv** | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | PowerShell : `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| **bash + curl** | déjà installés | déjà installés | [Git for Windows](https://git-scm.com/download/win), qui fournit **Git Bash** et curl |
| **Terminal à utiliser** | Terminal | Terminal | **Git Bash** (pas PowerShell ni cmd) |

Il faut aussi une connexion internet au lancement, pour télécharger les données.

> **Docker doit être démarré** avant chaque utilisation : ouvrir Docker Desktop et attendre qu'il indique *running*. Sur Linux, le service démarre tout seul.

### 1.2 Lancement (mêmes commandes sur Mac, Linux et Windows)

Ouvrir un terminal **dans le dossier du projet** (`Watts-Up-Paris`). Sur Windows, faire un clic droit dans le dossier puis *Open Git Bash here*.

**Étape 1 : créer l'environnement Python avec uv** (une fois, puis après chaque changement de dépendances)

```bash
uv sync
```

uv lit `pyproject.toml` et `uv.lock`, télécharge Python 3.12 s'il n'est pas installé, puis crée un environnement virtuel `.venv/` avec exactement les versions de bibliothèques fixées dans `uv.lock`. Cet environnement sert à développer (éditeur de code, lancement sans Docker). Docker, lui, refait la même installation dans son image.

**Étape 2 : installer le projet** (une fois, puis après chaque modification du code)

```bash
bash install.sh
```

Ce script vérifie que `curl` et `docker` sont présents et que Docker est démarré. Il crée ensuite les dossiers `data/` et `logs/`, puis construit l'image Docker `watts-up-paris`. La première fois, cela prend quelques minutes, le temps de télécharger l'image Python et les bibliothèques.

**Étape 3 : lancer l'application**

```bash
bash launch.sh
```

Le script télécharge les données, les nettoie, les transforme, puis démarre l'interface. Quand le terminal affiche :

```
[app] Interface disponible sur http://localhost:8501 (Ctrl+C pour arrêter)
```

**Étape 4 : ouvrir l'application** en cliquant sur le lien **http://localhost:8501** (Cmd+clic sur Mac, Ctrl+clic sur Linux et Windows), ou en le copiant dans un navigateur.

**Arrêter** : `Ctrl+C` dans le terminal.
**Rafraîchir les données** : arrêter, puis relancer `bash launch.sh`.

### 1.3 Variante sans Docker (uv seul)

Si Docker ne peut pas être installé, on peut lancer chaque étape directement avec uv, après `uv sync`.

macOS / Linux (Terminal) :

```bash
bash scripts/create_target.sh
bash scripts/data_getter.sh data/raw/belib.csv
uv run python src/clean.py data/raw/belib.csv data/clean/bornes.csv
uv run python src/transform.py data/clean/bornes.csv data/transformed
DATA_DIR=data/transformed uv run streamlit run src/app.py
```

Windows (PowerShell) :

```powershell
mkdir -Force data\raw, data\clean, data\transformed
curl.exe -sSf -o data\raw\belib.csv "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/exports/csv"
uv run python src\clean.py data\raw\belib.csv data\clean\bornes.csv
uv run python src\transform.py data\clean\bornes.csv data\transformed
$env:DATA_DIR = "data\transformed"; uv run streamlit run src\app.py
```

La variable `DATA_DIR` indique à l'interface où lire les données préparées. Dans Docker, elle vaut `/data/transformed` par défaut.

### 1.4 Dépannage

| Message | Cause | Solution |
| --- | --- | --- |
| `Docker n'est pas démarré` | Docker Desktop est fermé | L'ouvrir, attendre *running*, relancer |
| `permission denied ... docker.sock` (Linux) | L'utilisateur n'est pas dans le groupe `docker` | `sudo usermod -aG docker $USER`, puis se déconnecter et se reconnecter |
| `port is already allocated` | Le port 8501 est déjà pris (ancienne app encore lancée) | `docker ps` pour voir le conteneur, `docker rm -f <nom>` pour l'arrêter, ou `Ctrl+C` dans l'autre terminal |
| `"/.streamlit": not found` ou `"/uv.lock": not found` | Un fichier caché manque dans le dossier | Vérifier avec `ls -a` que `.streamlit/`, `uv.lock` et `.dockerignore` sont présents |
| `aucune donnée disponible` | Pas d'internet ou API indisponible au premier lancement | Vérifier la connexion, relancer |
| `$'\r': command not found` (Windows) | Scripts convertis en fins de ligne Windows | Récupérer le projet avec Git : le fichier `.gitattributes` garde les scripts en format Linux |

### 1.5 Gérer les dépendances avec uv

```bash
uv add nom-du-paquet   # ajoute une dépendance dans pyproject.toml et met à jour uv.lock
uv lock --upgrade      # met à jour toutes les versions permises
```

Puis relancer `bash install.sh` pour reconstruire l'image Docker.

---

## 2. Architecture et fonctionnement de chaque étape

### 2.1 Vue d'ensemble

L'application suit une architecture en **pipeline ETL** (*Extract, Transform, Load*) en quatre étapes. Chaque étape lit le résultat de la précédente dans un dossier dédié et écrit le sien dans le suivant :

```
   API Paris Open Data
          │  HTTPS (curl)
          ▼
 ┌──────────────────┐   data/raw/belib.csv
 │ 1. data_getter   │ ─────────────────────────┐
 │    bash + curl   │                          │
 └──────────────────┘                          ▼
                                     ┌──────────────────┐   data/clean/bornes.csv
                                     │ 2. clean         │ ──────────────────────────┐
                                     │    Python/pandas │                           │
                                     └──────────────────┘                           ▼
                                                                          ┌──────────────────┐
                                                                          │ 3. transform     │
                                                                          │    Python/pandas │
                                                                          └──────────────────┘
                                                                                    │ data/transformed/
                                                                                    │  repartition.csv
                                                                                    │  stations.csv
                                                                                    │  bornes.csv
                                                                                    │  pannes.csv
                                                                                    ▼
                                                                          ┌──────────────────┐
                                                        navigateur  ◀──── │ 4. app           │
                                                     localhost:8501       │    Streamlit     │
                                                                          └──────────────────┘
```

Ce découpage a plusieurs avantages :

- **Chaque étape a une seule responsabilité.** On peut la lancer, la tester et la déboguer seule (par exemple `bash scripts/clean.sh`).
- **Les fichiers intermédiaires sont conservés.** On peut ouvrir `data/raw/belib.csv` ou `data/clean/bornes.csv` pour vérifier ce qu'une étape a produit.
- **L'interface ne fait aucun calcul lourd.** Elle affiche des fichiers déjà prêts, donc elle s'ouvre vite. Le seul calcul fait en direct, la recherche des stations proches, dépend de l'adresse tapée et ne peut pas être préparé à l'avance.
- **Le mode dégradé est possible.** Si l'API ne répond pas, l'app réaffiche les dernières données préparées.

### 2.2 Technologies et langages

| Élément | Technologie | Rôle |
| --- | --- | --- |
| Orchestration et téléchargement | **Bash** + **curl** | Enchaîner les étapes, télécharger les données, gérer les erreurs et les logs |
| Nettoyage et transformation | **Python 3.12** + **pandas** | Manipuler des tableaux de données (lecture CSV, filtres, regroupements) |
| Interface web | **Streamlit** | Construire une application web en Python, sans écrire de JavaScript |
| Carte | **pydeck** (deck.gl) + fond de carte **Carto Positron** | Afficher des milliers de points sur une carte interactive |
| Recherche d'adresse | **requests** + API **Géoplateforme IGN** | Transformer une adresse tapée en coordonnées GPS (géocodage) |
| Composants additionnels | **streamlit-searchbox**, **streamlit-js-eval** | Barre de recherche avec suggestions, géolocalisation du navigateur |
| Style | **CSS** (`src/style.css`) + thème `.streamlit/config.toml` | Identité visuelle (couleurs, polices, cartes) |
| Environnement Python | **uv** (`pyproject.toml`, `uv.lock`) | Déclarer les dépendances et fixer leurs versions exactes |
| Conteneurisation | **Docker** | Faire tourner le code Python de la même façon sur toutes les machines |

Aucune clé d'API n'est nécessaire : les trois services externes (Paris Open Data, Géoplateforme IGN, Carto) sont gratuits et ouverts.

### 2.3 Environnement : uv et Docker

**uv** gère l'environnement Python :

- `pyproject.toml` déclare le projet (`watts-up-paris`), la version minimale de Python (3.12) et les bibliothèques nécessaires, avec leurs versions.
- `uv.lock` est généré par uv. Il fixe la version exacte de **toutes** les bibliothèques, y compris les dépendances des dépendances (42 paquets). Deux personnes qui lancent `uv sync` obtiennent donc exactement le même environnement.
- `[tool.uv] package = false` indique que le projet est une application (des scripts dans `src/`) et non une bibliothèque à installer.

**Docker** isole l'exécution. Le `Dockerfile` construit une image unique, `watts-up-paris`, utilisée par les étapes 2, 3 et 4 :

1. Il part de l'image officielle `python:3.12-slim` (Linux minimal avec Python 3.12).
2. Il copie le binaire `uv` depuis son image officielle (`ghcr.io/astral-sh/uv`).
3. Il copie `pyproject.toml` et `uv.lock`, puis lance `uv sync --frozen --no-dev`. `--frozen` installe exactement ce que dit `uv.lock`, sans rien recalculer. Cette étape est placée avant la copie du code pour que Docker la garde en cache : tant que les dépendances ne changent pas, une modification du code ne relance pas l'installation.
4. Il ajoute l'environnement `.venv` au `PATH`, puis copie `.streamlit/` et `src/`.

Les données ne sont **pas** copiées dans l'image (voir `.dockerignore`). Elles sont **montées** au moment de l'exécution (`docker run --mount type=bind ...`) : le conteneur lit et écrit directement dans le dossier `data/` de l'ordinateur. L'image reste ainsi légère et les données survivent à l'arrêt du conteneur.

**Scripts partagés.** `scripts/commun.sh` est chargé par `clean.sh`, `transform.sh` et `app.sh` (`source`). Il définit :

- le nom de l'image et le chemin racine du projet ;
- la fonction `log`, qui écrit chaque message horodaté à l'écran **et** dans `logs/<étape>.log` (grâce à `tee -a`) ;
- la fonction `lancer_python`, qui exécute un script Python dans un conteneur jetable (`--rm`) avec `data/` monté sur `/data` ;
- une compatibilité Windows (Git Bash) : il convertit le chemin du projet au format Windows (`pwd -W`) et désactive la réécriture automatique des chemins par Git Bash (`MSYS_NO_PATHCONV=1`).

Tous les scripts commencent par `set -euo pipefail` : ils s'arrêtent à la première erreur, refusent les variables non définies, et détectent l'échec d'une commande même au milieu d'un enchaînement `|`.

### 2.4 Installation : `install.sh`

Lancé une fois. Il fait trois choses :

1. **Vérifier les prérequis** : `command -v curl docker`, puis `docker info` pour s'assurer que Docker est démarré. Sinon, il affiche un message clair et s'arrête.
2. **Créer les dossiers de travail** en appelant `scripts/create_target.sh`, qui fait `mkdir -p` sur `data/raw`, `data/clean`, `data/transformed` et `logs`. `mkdir -p` peut être relancé sans risque.
3. **Construire l'image Docker** : `docker build -t watts-up-paris .`

### 2.5 Orchestration : `launch.sh`

C'est le chef d'orchestre. Il enchaîne les étapes 1 à 3 avec `&&` : chaque étape ne démarre que si la précédente a réussi.

- **Si tout réussit** : « Données à jour. », puis lancement de l'interface (étape 4).
- **Si une étape échoue** (réseau coupé, API indisponible) **mais que des données préparées existent déjà** (`data/transformed/repartition.csv`) : un avertissement s'affiche et l'interface démarre quand même avec les dernières données. C'est le **mode dégradé**.
- **Si rien n'existe** : message d'erreur et arrêt.

Les données sont donc rafraîchies **à chaque lancement**, et non en continu. Un choix délibéré : une boucle de mise à jour en arrière-plan compliquait le code et le déploiement, alors que l'usage réel (ouvrir l'app pour trouver une borne) n'en a pas besoin. L'interface indique toujours l'heure des données affichées (voir §3.1).

### 2.6 Étape 1 — Récupération : `scripts/data_getter.sh` (Bash)

**Entrée** : l'API Paris Open Data. **Sortie** : `data/raw/belib.csv`.

```bash
bash scripts/data_getter.sh data/raw/belib.csv
```

1. **Vérifier l'argument** : le script attend exactement un chemin de sortie (`$# -ne 1`).
2. **Télécharger dans un fichier temporaire** créé avec `mktemp`. Une commande `trap ... EXIT` garantit qu'il sera supprimé même en cas d'erreur. On n'écrase donc jamais un bon fichier avec un téléchargement raté.
3. **Appeler l'API** avec `curl -sS --fail --max-time 60` sur le point d'accès d'export CSV (API Opendatasoft v2.1). `--fail` fait échouer curl si le serveur répond par une erreur HTTP, `--max-time 60` évite d'attendre indéfiniment.
4. **Contrôler le contenu** :
   - la première ligne doit contenir la colonne `id_pdc`, sinon ce n'est pas le bon fichier (page d'erreur, format modifié) ;
   - le fichier doit avoir plus d'une ligne, sinon il ne contient que l'en-tête.
5. **Mesurer la fraîcheur** : le script extrait la 4ᵉ colonne (`last_updated`) avec `cut -d ';' -f 4`, la trie et garde la date la plus récente.
6. **Remplacer l'ancien fichier** avec `mv`, qui est une opération atomique, puis écrire dans le log le nombre de lignes et la date du dernier changement d'état.

Le CSV brut, séparé par des `;`, contient une ligne par point de recharge (PDC) avec les colonnes `id_pdc`, `statut_pdc`, `url_description_pdc`, `last_updated`, `arrondissement`, `adresse_station`, `coordonneesxy` et `code_insee_commune`.

### 2.7 Étape 2 — Nettoyage : `src/clean.py` (Python/pandas, lancé par `scripts/clean.sh`)

**Entrée** : `data/raw/belib.csv`. **Sortie** : `data/clean/bornes.csv`.

Nettoyer, c'est rendre les données utilisables **sans rien calculer de nouveau** : une ligne par point de recharge, des colonnes au bon format, et les lignes inutilisables écartées.

`clean.sh` vérifie que le fichier brut existe, puis lance `python src/clean.py /data/raw/belib.csv /data/clean/bornes.csv` dans Docker. Les chemins `/data/...` sont ceux vus depuis l'intérieur du conteneur.

Le script Python :

1. **Lit le CSV** avec `pd.read_csv(..., sep=";")`.
2. **Supprime les doublons** sur l'identifiant `id_pdc` (`drop_duplicates`) : un point de recharge ne doit apparaître qu'une fois.
3. **Sépare les coordonnées** : la colonne `coordonneesxy` (`"48.839592, 2.3480084"`) est découpée sur la virgule (`str.split(",", expand=True)`) en deux colonnes numériques, `lat` et `lon`. `pd.to_numeric(errors="coerce")` transforme les valeurs invalides en `NaN` au lieu de planter.
4. **Convertit les dates** : `last_updated` passe de l'UTC à l'heure de Paris (`tz_convert("Europe/Paris")`).
5. **Simplifie les statuts** avec un dictionnaire de correspondance (`map`) :

   | Statut de l'API | Statut dans l'app |
   | --- | --- |
   | Disponible | Disponible |
   | Occupé (en charge) | Occupée |
   | En maintenance | En maintenance |
   | tout autre statut (Inconnu, Mise en service planifiée…) | Autre (`fillna`) |

6. **Écarte les lignes sans coordonnées** (`dropna(subset=["lat", "lon"])`), impossibles à placer sur une carte.
7. **Écrit** seulement les colonnes utiles : `id_pdc`, `statut`, `statut_pdc`, `last_updated`, `arrondissement`, `adresse_station`, `lat`, `lon`.

Exemple de sortie : `Lu : 2113 points de recharge` → `Écarté : 86 point(s) sans coordonnées` → `Écrit : 2027 points de recharge nettoyés`.

### 2.8 Étape 3 — Transformation : `src/transform.py` (Python/pandas, lancé par `scripts/transform.sh`)

**Entrée** : `data/clean/bornes.csv`. **Sortie** : quatre fichiers dans `data/transformed/`, chacun adapté à une partie de l'interface.

1. **`repartition.csv`** — combien de bornes par statut (en-tête de l'app).
   `value_counts()` compte les statuts. `reindex(ORDRE_STATUTS, fill_value=0)` impose un ordre fixe et met 0 pour un statut absent, ce qui évite un plantage de l'interface. La colonne `part` donne le pourcentage, arrondi à 0,1.

2. **`stations.csv`** — une ligne par station (une station regroupe plusieurs bornes à la même adresse).
   Le script ajoute deux colonnes booléennes, `disponible` et `maintenance`, puis regroupe par `adresse_station` et `arrondissement` (`groupby(...).agg(...)`) :
   - `lat`, `lon` : moyenne des coordonnées des bornes (le centre de la station) ;
   - `nb_bornes` : nombre de bornes (`count`) ;
   - `nb_disponibles`, `nb_maintenance` : somme des booléens (`True` compte 1).

   Il ajoute aussi deux colonnes d'affichage :
   - `adresse_courte` : expression régulière `\s*\b75\d{3}\b.*$`, qui retire le code postal et la ville (`"36 rue Claude Bernard 75005 PARIS"` → `"36 rue Claude Bernard"`) ;
   - `arr` : `"05e Arrondissement"` → `"5e"`.

3. **`pannes.csv`** — les stations qui ont au moins une borne en maintenance, triées par nombre de bornes en maintenance décroissant puis par nombre total de bornes croissant. À nombre de pannes égal, une petite station passe donc devant, car elle est proportionnellement plus touchée.

4. **`bornes.csv`** — une ligne par borne avec seulement `lat`, `lon`, `adresse_station` et `statut` : juste ce qu'il faut pour la carte.

`repartition.csv` est écrit **en dernier**. L'interface utilise sa date de modification comme « heure des données » : il n'est mis à jour que si tous les autres fichiers ont bien été écrits avant.

### 2.9 Étape 4 — Interface : `src/app.py` + `src/geo.py` (Streamlit, lancé par `scripts/app.sh`)

**Entrée** : `data/transformed/`. **Sortie** : une page web sur http://localhost:8501.

`app.sh` vérifie que les données transformées existent, supprime un éventuel ancien conteneur `watts-up-paris-app` (`docker rm -f`), puis lance `streamlit run src/app.py` dans Docker avec :

- `-p 8501:8501` : relie le port 8501 de l'ordinateur à celui du conteneur ;
- `data/transformed` monté **en lecture seule** (`readonly`) : l'interface ne peut pas modifier les données ;
- `--server.address=0.0.0.0` : le serveur accepte les connexions venant de l'extérieur du conteneur, indispensable pour que le navigateur de l'ordinateur puisse l'atteindre ;
- `--server.headless=true` et `--browser.gatherUsageStats=false` : pas d'ouverture de navigateur dans le conteneur, pas de statistiques envoyées.

**Fonctionnement de Streamlit.** Streamlit réexécute tout le script `app.py` de haut en bas à chaque interaction (clic, saisie). Pour ne pas relire les CSV à chaque fois, la fonction `charger` est décorée par `@st.cache_data`. La date de modification du fichier fait partie de la clé du cache : si `launch.sh` régénère les données, elles sont relues automatiquement. Ce qui doit survivre entre deux exécutions (l'adresse choisie, la station zoomée) est stocké dans `st.session_state`.

**Séparation `app.py` / `geo.py`.** La logique géographique est isolée dans `geo.py`, pour être testable sans lancer l'interface :

- `suggestions_adresses(texte)` interroge l'API de géocodage de l'IGN (`data.geopf.fr/geocodage/search`, délai maximal de 5 s). Elle renvoie jusqu'à 5 adresses avec leurs coordonnées, celles de Paris en premier (code commune qui commence par `751`). Elle ne cherche rien en dessous de 3 caractères. Attention, le format GeoJSON donne la longitude **avant** la latitude.
- `distance_km(...)` calcule la distance à vol d'oiseau avec la **formule de haversine**, qui tient compte de la courbure de la Terre (rayon 6 371 km). Elle est vectorisée avec numpy : toutes les stations sont calculées en une seule opération.
- `stations_proches(stations, lat, lon, n=3)` garde les stations qui ont au moins une borne disponible, calcule leur distance, et renvoie les 3 plus proches (`nsmallest`).
- `minutes_a_pied(distance)` estime le temps de marche à 5 km/h (au moins 1 minute).

**Robustesse.** Si l'API d'adresses ne répond pas, `suggerer_adresses` attrape l'exception `requests.RequestException` et renvoie une liste vide : pas de suggestions, mais pas de plantage. Les adresses affichées passent par `html.escape` avant d'être injectées dans le HTML de la page.

**Style.** `src/style.css` est injecté dans la page (fond crème, contours noirs épais, ombres décalées, accent jaune, polices *Bricolage Grotesque* et *DM Sans*). `.streamlit/config.toml` définit le thème Streamlit (couleurs principales). Il limite aussi le serveur à `localhost` quand on lance l'app sans Docker ; dans Docker, `app.sh` remplace ce réglage par `0.0.0.0`.

### 2.10 Logs

Chaque étape écrit dans son propre fichier, en plus de l'affichage à l'écran :

| Fichier | Contenu |
| --- | --- |
| `logs/data_getter.log` | Téléchargements : nombre de lignes, date du dernier changement d'état, erreurs réseau |
| `logs/clean.log` | Lignes lues, doublons et points sans coordonnées écartés |
| `logs/transform.log` | Répartition des statuts, nombre de stations et de stations en panne |
| `logs/app.log` | Démarrages de l'interface |

Chaque ligne est horodatée (`[AAAA-MM-JJ HH:MM:SS] [étape] message`). Les fichiers grossissent à chaque lancement, ce qui donne un historique.

---

## 3. Guide d'utilisation de l'application

### 3.1 L'en-tête : l'état du réseau en un coup d'œil

- **Le badge** en haut indique l'heure des données :
  - noir et jaune, « ⚡ Belib' en direct · 11:44 », si elles ont moins de 15 minutes ;
  - rouge, « ⏳ Données Belib' de 11:44 · il y a 1 h 20 », si elles sont plus anciennes. Il suffit alors de relancer `bash launch.sh`.
- **La phrase d'accroche** donne la part de bornes libres : « En ce moment, 55 % des bornes de recharge de Paris sont libres. »
- **La barre colorée** montre la répartition des statuts : 🟩 Disponible, 🟧 Occupée, 🟥 En maintenance, ⬜ Autre. La légende en dessous donne le nombre exact de bornes pour chaque statut.

### 3.2 « Où veux-tu te brancher ? » : trouver une borne libre

Deux façons d'indiquer son point de départ :

1. **Taper une adresse** dans la barre de recherche, par exemple *10 rue de Rivoli*. Des suggestions apparaissent dès 3 caractères, environ 300 ms après la dernière frappe. Cliquer sur la bonne adresse.
2. **Cliquer sur « 📍 Me localiser »** : le navigateur demande l'autorisation de partager sa position. En cas de refus, un message invite à taper l'adresse.

L'app affiche alors **les 3 stations les plus proches qui ont au moins une borne libre**, sous forme de cartes :

- 🥇 🥈 🥉 : le classement par distance, avec l'arrondissement ;
- l'adresse de la station ;
- une **jauge** : une case verte par borne libre et une case grise par borne prise (12 cases au maximum, un « + » s'il y en a plus) ;
- « **3 libres sur 6** » ;
- « 🚶 **450 m · ~5 min** » : distance à vol d'oiseau et temps de marche estimé à 5 km/h. Le vrai trajet est souvent un peu plus long.

Le bouton **« 🔍 Voir sur la carte »** sous chaque carte zoome la carte sur cette station.

Si aucune borne libre n'est à moins de 10 km (adresse hors de Paris), un message le signale.

### 3.3 La carte

- **Par défaut**, elle montre tout Paris. Chaque point est une borne, colorée selon son statut (mêmes couleurs que la barre d'en-tête).
- **Après une recherche**, elle zoome sur le quartier. 🔵 marque le point de départ et 🟡 les 3 stations conseillées.
- **Survoler un point** affiche l'adresse de la station et le statut de la borne.
- **L'interrupteur « Montrer seulement les bornes libres »** masque les bornes occupées, en maintenance ou dans un autre état.
- On peut zoomer à la molette et se déplacer en cliquant-glissant.

### 3.4 Le mur des bornes en panne

En bas de page :

- une phrase résume la situation : « **29** stations sur 401 ont au moins une borne en maintenance en ce moment » ;
- le **top 5** des stations les plus touchées, avec leur rang, leur adresse, leur arrondissement, une clé 🔧 par borne en maintenance et le ratio « 3/4 » (bornes en maintenance / bornes de la station).

S'il n'y a aucune panne : « Aucune borne en panne. Champagne ! 🥂 »

### 3.5 Sources

Le pied de page renvoie vers les sources des données : Paris Data (Belib' temps réel) et la Géoplateforme de l'IGN (adresses).

---

## 4. Structure du projet

```
Watts-Up-Paris/
├── install.sh              # Installation : prérequis, dossiers, image Docker
├── launch.sh               # Lancement : étapes 1 → 2 → 3 → 4
├── Dockerfile              # Image Docker (Python 3.12 + uv + dépendances)
├── pyproject.toml          # Projet et dépendances (uv)
├── uv.lock                 # Versions exactes des dépendances (généré par uv)
├── .streamlit/config.toml  # Thème Streamlit et adresse du serveur
├── .dockerignore           # Fichiers exclus de l'image (data, logs, .venv, .git)
├── .gitignore              # Fichiers exclus de Git (données générées, .venv, logs)
├── .gitattributes          # Garde les scripts .sh en fins de ligne Linux (LF)
├── scripts/
│   ├── commun.sh           # Réglages et fonctions partagés (log, lancer_python)
│   ├── create_target.sh    # Crée data/ et logs/
│   ├── data_getter.sh      # Étape 1 : téléchargement (bash + curl)
│   ├── clean.sh            # Étape 2 : lance src/clean.py dans Docker
│   ├── transform.sh        # Étape 3 : lance src/transform.py dans Docker
│   └── app.sh              # Étape 4 : lance l'interface dans Docker
├── src/
│   ├── clean.py            # Nettoyage (pandas)
│   ├── transform.py        # Transformation (pandas)
│   ├── app.py              # Interface Streamlit
│   ├── geo.py              # Géocodage, distances, stations proches
│   └── style.css           # Identité visuelle
├── data/                   # Créé par install.sh (non versionné)
│   ├── raw/                # Données brutes de l'API
│   ├── clean/              # Données nettoyées
│   └── transformed/        # Données prêtes à afficher
└── logs/                   # Un fichier de log par étape (non versionné)
```
