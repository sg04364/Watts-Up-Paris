# Watt's Up Paris

**Trouver une borne de recharge Belib' libre à Paris, en temps réel.**

Watt's Up Paris est une application web qui affiche l'état en direct des quelque 2 000 points de recharge pour véhicules électriques du réseau public parisien **Belib'**. Elle répond à trois questions :

1. **Combien de bornes sont libres en ce moment à Paris ?** Une barre en haut de page montre la part de bornes disponibles, occupées, en maintenance ou dans un autre état.
2. **Où me brancher près de chez moi ?** On tape une adresse, ou on se géolocalise, et l'app propose les 3 stations les plus proches qui ont au moins une borne libre, avec la distance et le temps de marche.
3. **Dans quel arrondissement se brancher ?** Une carte des arrondissements les colore du rose (à éviter) au vert (idéal) selon leurs bornes libres et leurs pannes. Le meilleur du moment est entouré en noir, celui de la personne en bleu.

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

**Une seule chose à installer : Docker**, et il doit être **démarré**.

| | macOS | Linux (Ubuntu) | Windows 10 / 11 |
| --- | --- | --- | --- |
| **Docker** (avec Compose) | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Docker Engine et le plugin Compose : `sudo apt install docker.io docker-compose-v2`, puis `sudo usermod -aG docker $USER` et se reconnecter | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (avec WSL 2) |
| **Terminal à utiliser** | Terminal | Terminal | **Git Bash**, fourni par [Git for Windows](https://git-scm.com/download/win) |

Il n'y a besoin ni de Python, ni de uv, ni de bibliothèques : tout est installé **dans** l'image Docker du projet, y compris bash et curl. Il faut seulement une connexion internet au lancement, pour télécharger les données.

> **Docker doit être démarré** avant chaque utilisation : ouvrir Docker Desktop et attendre qu'il indique *running*. Sur Linux, le service démarre tout seul.

### 1.2 Lancement : une seule commande

```bash
git clone https://github.com/sg04364/Watts-Up-Paris.git
cd Watts-Up-Paris && bash launch.sh
```

`launch.sh` fait tout :

1. il vérifie que Docker est installé et démarré (`install.sh`) ;
2. il construit l'image `watts-up-paris` (quelques minutes la première fois, quelques secondes ensuite grâce au cache de Docker) ;
3. il lance le conteneur avec Docker Compose. Le conteneur enchaîne les quatre étapes : récupération, nettoyage, transformation, interface ;
4. dès que l'interface répond, il **ouvre le navigateur** sur http://localhost:8501 et affiche :

```
[launch] Watt's Up Paris est prête : http://localhost:8501 (Ctrl+C pour arrêter)
```

Si le navigateur ne s'ouvre pas tout seul, il suffit d'aller sur http://localhost:8501.

- **Arrêter** : `Ctrl+C` dans le terminal.
- **Rafraîchir les données** : arrêter, puis relancer `bash launch.sh`.
- **Le port 8501 est déjà pris** : `PORT=8600 bash launch.sh`, puis ouvrir http://localhost:8600.
- **Sans le script** : `docker compose up --build` fait la même chose, sans l'ouverture automatique du navigateur.

### 1.3 Pour développer : sans Docker, avec uv

Docker sert au déploiement. Pour développer, on lance les mêmes scripts directement sur sa machine avec [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 et les bibliothèques.

Installer uv (une fois) :

- macOS / Linux : `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Windows (PowerShell) : `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

Puis, dans le dossier du projet :

```bash
uv sync                          # crée l'environnement .venv (et télécharge Python 3.12 si besoin)
uv run bash scripts/start.sh     # tout le pipeline, puis l'interface sur http://localhost:8501
uv run bash scripts/clean.sh     # ou une seule étape
```

`uv sync` lit `pyproject.toml`, `uv.lock` et `.python-version`, puis crée un environnement virtuel `.venv/` avec exactement les versions de bibliothèques fixées dans `uv.lock`. `uv run` lance la commande avec cet environnement.

### 1.4 Dépannage

| Message | Cause | Solution |
| --- | --- | --- |
| `Docker n'est pas installé` / `Docker n'est pas démarré` | Docker absent ou fermé | L'installer ou l'ouvrir, attendre *running*, relancer |
| `Docker Compose est introuvable` | Ancienne installation de Docker | Installer Docker Desktop (qui contient Compose), ou `docker-compose-v2` sur Ubuntu |
| `permission denied ... docker.sock` (Linux) | L'utilisateur n'est pas dans le groupe `docker` | `sudo usermod -aG docker $USER`, puis se déconnecter et se reconnecter |
| `port is already allocated` | Le port 8501 est déjà pris | `PORT=8600 bash launch.sh`, ou arrêter l'autre appli (`docker ps`, puis `docker rm -f <nom>`) |
| `read-only file system` | Le disque de l'ordinateur est plein | Libérer de la place, redémarrer Docker Desktop, relancer |
| `mise à jour impossible` | Pas d'internet ou API indisponible | L'appli démarre quand même avec les dernières données préparées, s'il y en a |
| `$'\r': command not found` (Windows) | Scripts convertis en fins de ligne Windows | Récupérer le projet avec `git clone` (pas en zip) : le fichier `.gitattributes` garde les scripts au format Linux |

### 1.5 Gérer les dépendances avec uv

```bash
uv add nom-du-paquet   # ajoute une dépendance dans pyproject.toml et met à jour uv.lock
uv lock --upgrade      # met à jour toutes les versions permises
```

Il faut ensuite commiter `pyproject.toml` **et** `uv.lock` : l'image Docker est construite à partir de ces deux fichiers. Au lancement suivant, `launch.sh` reconstruit l'image automatiquement.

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
                                                                                    │  arrondissements.csv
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
| Orchestration et téléchargement | **Bash** + **curl** (installés dans l'image) | Enchaîner les étapes, télécharger les données, gérer les erreurs et les logs |
| Nettoyage et transformation | **Python 3.12** + **pandas** | Manipuler des tableaux de données (lecture CSV, filtres, regroupements) |
| Interface web | **Streamlit** | Construire une application web en Python, sans écrire de JavaScript |
| Carte | **pydeck** (deck.gl) + fond de carte **Carto Positron** | Afficher des milliers de points sur une carte interactive |
| Recherche d'adresse | **requests** + API **Géoplateforme IGN** | Transformer une adresse tapée en coordonnées GPS (géocodage) |
| Composants additionnels | **streamlit-searchbox**, **streamlit-js-eval** | Barre de recherche avec suggestions, géolocalisation du navigateur |
| Style | **CSS** (`src/style.css`) + thème `.streamlit/config.toml` | Identité visuelle (couleurs, polices, cartes) |
| Environnement Python | **uv** (`pyproject.toml`, `uv.lock`) | Déclarer les dépendances et fixer leurs versions exactes |
| Conteneurisation | **Docker** + **Docker Compose** | Faire tourner tout le pipeline de la même façon sur toutes les machines |
| Tests automatiques | **GitHub Actions** (Ubuntu) | Vérifier à chaque `git push` que l'appli se déploie et répond |

Aucune clé d'API n'est nécessaire : les trois services externes (Paris Open Data, Géoplateforme IGN, Carto) sont gratuits et ouverts.

### 2.3 Environnement : uv et Docker

**uv** gère l'environnement Python :

- `pyproject.toml` déclare le projet (`watts-up-paris`), la version de Python (3.12) et les bibliothèques nécessaires, avec leurs versions. Toutes les bibliothèques importées dans le code y sont déclarées explicitement, y compris `numpy` (utilisé par `geo.py`), qu'on aurait pu laisser arriver en dépendance de pandas.
- `uv.lock` est généré par uv. Il fixe la version exacte de **toutes** les bibliothèques, y compris les dépendances des dépendances. Deux personnes qui lancent `uv sync` obtiennent donc exactement le même environnement, et l'image Docker aussi.
- `.python-version` fixe Python 3.12 pour le développement.
- `[tool.uv] package = false` indique que le projet est une application (des scripts dans `src/`) et non une bibliothèque à installer.

**Docker** sert au déploiement. Le `Dockerfile` construit une image unique, `watts-up-paris`, dans laquelle tourne **tout** le pipeline :

1. Il part de l'image officielle `python:3.12-slim-trixie` : un Linux minimal (Debian 13, dont le nom de code est *trixie*) avec Python 3.12. On précise la version de Debian pour que l'image de base ne change pas d'elle-même le jour où Debian passe à une nouvelle version.
2. Il **installe lui-même `bash` et `curl`** (`apt-get install bash curl ca-certificates`). On ne sait pas ce que contient une image de base (certaines n'ont même pas bash, `python:3.12-slim` n'a pas curl) : on garantit ce dont nos scripts ont besoin au lieu de le supposer.
3. Il copie le binaire `uv` depuis son image officielle (`ghcr.io/astral-sh/uv`, version fixée).
4. Il copie `pyproject.toml`, `uv.lock` et `.python-version`, puis lance `uv sync --frozen --no-dev`. `--frozen` installe exactement ce que dit `uv.lock`, sans rien recalculer. `UV_NO_CACHE=1` empêche uv de laisser son cache de téléchargement dans l'image : elle passe ainsi d'environ 1,37 Go à 870 Mo, soit autant de moins à construire pour la personne qui déploie. Cette étape est placée avant la copie du code pour que Docker la garde en cache : tant que les dépendances ne changent pas, une modification du code ne relance pas l'installation.
5. Il ajoute l'environnement `.venv` au `PATH`, puis copie `.streamlit/`, `scripts/` et `src/`.
6. Au démarrage du conteneur, il lance `bash scripts/start.sh` (`CMD`), c'est-à-dire tout le pipeline.

C'est une différence volontaire avec l'exemple VeLibre du cours, où le téléchargement (`curl`) tourne sur la machine et seul le Python est dans Docker : chez nous, **aucun script ne dépend du shell ni des outils de la machine qui déploie**.

**Docker Compose.** `docker-compose.yml` décrit comment lancer l'image, dans un fichier lisible plutôt qu'une longue commande `docker run` :

- `ports: "8501:8501"` relie le port 8501 de l'ordinateur à celui du conteneur ;
- `volumes` partage les dossiers `data/` et `logs/` avec l'ordinateur : les données ne sont **pas** copiées dans l'image (voir `.dockerignore`), elles sont écrites directement dans le dossier du projet, et on peut les ouvrir après coup ;
- `user` fait tourner le conteneur avec l'utilisateur de l'ordinateur, pour que les fichiers créés lui appartiennent (sous Linux, sinon ils appartiendraient à `root`) ;
- `init: true` transmet proprement le `Ctrl+C` à l'appli.

Les chemins sont relatifs (`./data`) : Compose les traduit lui-même sur Mac, Linux et Windows.

**Scripts partagés.** `scripts/commun.sh` est chargé par `clean.sh`, `transform.sh` et `app.sh` (`source`). Il définit le chemin racine du projet et la fonction `log`, qui écrit chaque message horodaté à l'écran **et** dans `logs/<étape>.log` (grâce à `tee -a`).

Tous les scripts commencent par `set -euo pipefail` : ils s'arrêtent à la première erreur, refusent les variables non définies, et détectent l'échec d'une commande même au milieu d'un enchaînement `|`.

### 2.4 Déploiement : `install.sh` et `launch.sh`

Ces deux scripts tournent sur la machine de la personne qui déploie. Ils ne contiennent que des commandes Docker.

**`install.sh`** (appelé par `launch.sh`) :

1. vérifie que Docker est installé (`command -v docker`), démarré (`docker info`) et que Compose est disponible (`docker compose version`). Sinon, il affiche un message clair et s'arrête ;
2. construit l'image : `docker compose build`.

**`launch.sh`** :

1. appelle `install.sh` ;
2. crée `data/` et `logs/`, et transmet l'identité de l'utilisateur à Compose ;
3. lance en arrière-plan une petite fonction qui attend que l'interface réponde (`curl` sur `/_stcore/health`, l'adresse de contrôle de Streamlit), puis ouvre le navigateur (`open` sur Mac, `xdg-open` sur Linux, `start` sur Windows) ;
4. lance `docker compose up`. À l'arrêt (`Ctrl+C`), `docker compose down` fait le ménage.

**Tests automatiques sur Ubuntu.** À chaque `git push` sur `main` ou `develop`, GitHub Actions (`.github/workflows/deploiement-ubuntu.yml`) prend une machine Ubuntu neuve et teste les deux façons de lancer l'appli : comme la personne qui déploie (`bash launch.sh`, avec Docker), et comme un développeur (`uv run`, sans Docker). Le test vérifie que l'interface répond et que chaque étape a bien produit ses fichiers. Le résultat est visible dans l'onglet *Actions* du dépôt.

### 2.5 Orchestration du pipeline : `scripts/start.sh`

C'est le chef d'orchestre. Il tourne **dans le conteneur** en déploiement, et sur la machine en développement (`uv run bash scripts/start.sh`). Il crée les dossiers de travail (`create_target.sh`), puis enchaîne les étapes 1 à 3 avec `&&` : chaque étape ne démarre que si la précédente a réussi.

- **Si tout réussit** : « Données à jour. », puis lancement de l'interface (étape 4).
- **Si une étape échoue** (réseau coupé, API indisponible) **mais que des données préparées existent déjà** (`data/transformed/repartition.csv`) : un avertissement s'affiche et l'interface démarre quand même avec les dernières données. C'est le **mode dégradé**.
- **Si rien n'existe** : message d'erreur et arrêt.

L'interface est lancée avec `exec` : elle remplace le script et reçoit directement le `Ctrl+C`.

Les données sont donc rafraîchies **à chaque lancement**, et non en continu. C'est un choix délibéré. Nous avions d'abord mis en place une mise à jour automatique toutes les 5 minutes pendant que l'appli tournait, mais elle demandait une boucle en arrière-plan, un arrêt propre de cette boucle et une écriture des fichiers en deux temps, alors que l'usage réel (ouvrir l'app pour trouver une borne) n'en a pas besoin. L'interface indique toujours l'heure des données affichées (voir §3.1).

### 2.6 Étape 1 — Extraction : `scripts/data_getter.sh` (Bash)

C'est le module écrit entièrement en bash : l'extraction des données se fait avec `curl`.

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

`clean.sh` vérifie que le fichier brut existe, puis lance `python src/clean.py data/raw/belib.csv data/clean/bornes.csv`.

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

3. **`arrondissements.csv`** — une ligne par arrondissement, obtenue en regroupant les stations (`groupby("zone")`). Les 1er à 4e forment une seule zone, « Centre », car Paris les a regroupés en 2020 (« Paris Centre ») et les données Belib' ne les distinguent plus ; la fonction `zone_arrondissement` lit le numéro (`05e Arrondissement` → 5) ou repère « Centre » (→ 0). Pour chaque zone : nombre de bornes, de bornes libres et de bornes en panne, puis `part_libres` et `part_pannes` en pourcentage. Le script calcule ensuite un **score** : `score = part_libres − part_pannes`. Beaucoup de bornes libres et peu de pannes donnent un score élevé ; peu de bornes libres et beaucoup de pannes, un score bas. Les arrondissements sont triés par score, et la colonne `rang` donne leur place (1 = le meilleur). C'est le principal calcul d'analyse du pipeline.

4. **`bornes.csv`** — une ligne par borne avec seulement `lat`, `lon`, `adresse_station` et `statut` : juste ce qu'il faut pour la carte.

`repartition.csv` est écrit **en dernier**. L'interface utilise sa date de modification comme « heure des données » : il n'est mis à jour que si tous les autres fichiers ont bien été écrits avant.

### 2.9 Étape 4 — Interface : `src/app.py` + `src/geo.py` (Streamlit, lancé par `scripts/app.sh`)

**Entrée** : `data/transformed/`. **Sortie** : une page web sur http://localhost:8501.

`app.sh` vérifie que les données transformées existent, puis lance `streamlit run src/app.py` avec :

- `--server.port=8501` : le port de l'interface ;
- `--server.address=0.0.0.0` : le serveur accepte les connexions venant de l'extérieur du conteneur, indispensable pour que le navigateur de l'ordinateur puisse l'atteindre ;
- `--server.headless=true` et `--browser.gatherUsageStats=false` : pas d'ouverture de navigateur dans le conteneur, pas de statistiques envoyées.

**Fonctionnement de Streamlit.** Streamlit réexécute tout le script `app.py` de haut en bas à chaque interaction (clic, saisie). Pour ne pas relire les CSV à chaque fois, la fonction `charger` est décorée par `@st.cache_data`. La date de modification du fichier fait partie de la clé du cache : si `launch.sh` régénère les données, elles sont relues automatiquement. Ce qui doit survivre entre deux exécutions (l'adresse choisie, la station zoomée) est stocké dans `st.session_state`.

**Séparation `app.py` / `geo.py`.** La logique géographique est isolée dans `geo.py`, pour être testable sans lancer l'interface :

- `suggestions_adresses(texte)` interroge l'API de géocodage de l'IGN (`data.geopf.fr/geocodage/search`, délai maximal de 5 s). Elle renvoie jusqu'à 5 adresses avec leurs coordonnées, celles de Paris en premier (code commune qui commence par `751`). Elle ne cherche rien en dessous de 3 caractères. Attention, le format GeoJSON donne la longitude **avant** la latitude.
- `distance_km(...)` calcule la distance à vol d'oiseau avec la **formule de haversine**, qui tient compte de la courbure de la Terre (rayon 6 371 km). Elle est vectorisée avec numpy : toutes les stations sont calculées en une seule opération.
- `stations_proches(stations, lat, lon, n=3)` garde les stations qui ont au moins une borne disponible, calcule leur distance, et renvoie les 3 plus proches (`nsmallest`).
- `minutes_a_pied(distance)` estime le temps de marche à 5 km/h (au moins 1 minute).

**Robustesse.** Si l'API d'adresses ne répond pas, `suggerer_adresses` attrape l'exception `requests.RequestException` et renvoie une liste vide : pas de suggestions, mais pas de plantage. Les adresses affichées passent par `html.escape` avant d'être injectées dans le HTML de la page.

**Style.** `src/style.css` est injecté dans la page (fond crème, contours noirs épais, ombres décalées, accent jaune, polices *Bricolage Grotesque* et *DM Sans*). `.streamlit/config.toml` définit le thème Streamlit (couleurs principales).

### 2.10 Logs

Chaque étape écrit dans son propre fichier, en plus de l'affichage à l'écran :

| Fichier | Contenu |
| --- | --- |
| `logs/data_getter.log` | Téléchargements : nombre de lignes, date du dernier changement d'état, erreurs réseau |
| `logs/clean.log` | Lignes lues, doublons et points sans coordonnées écartés |
| `logs/transform.log` | Répartition des statuts, nombre de stations et d'arrondissements |
| `logs/app.log` | Démarrages de l'interface |

Chaque ligne est horodatée (`[AAAA-MM-JJ HH:MM:SS] [étape] message`). Les fichiers grossissent à chaque lancement, ce qui donne un historique.

---

## 3. Guide d'utilisation de l'application

### 3.1 L'en-tête : l'état du réseau en un coup d'œil

- **Le badge** en haut indique l'heure des données :
  - noir, avec un point vert, « Belib' en direct · 11:44 », si elles ont moins de 15 minutes ;
  - rouge, « Données Belib' de 11:44 · il y a 1 h 20 », si elles sont plus anciennes. Il suffit alors de relancer `bash launch.sh`.
- **La phrase d'accroche** donne la part de bornes libres : « En ce moment, 55 % des bornes de recharge de Paris sont libres. »
- **La barre colorée** montre la répartition des statuts : vert pour Disponible, orange pour Occupée, rouge pour En maintenance, gris pour Autre. La légende en dessous donne le nombre exact de bornes pour chaque statut.

### 3.2 « Où veux-tu te brancher ? » : trouver une borne libre

Deux façons d'indiquer son point de départ :

1. **Taper une adresse** dans la barre de recherche, par exemple *10 rue de Rivoli*. Des suggestions apparaissent dès 3 caractères, environ 300 ms après la dernière frappe. Cliquer sur la bonne adresse.
2. **Cliquer sur « Me localiser »** : le navigateur demande l'autorisation de partager sa position. En cas de refus, un message invite à taper l'adresse.

L'app affiche alors **les 3 stations les plus proches qui ont au moins une borne libre**, sous forme de cartes numérotées de 1 à 3, de la plus proche à la plus éloignée :

- l'arrondissement et l'adresse de la station ;
- une **jauge** : une case verte par borne libre et une case grise par borne prise (12 cases au maximum, un « + » s'il y en a plus) ;
- « **3 libres sur 6** » ;
- « **450 m · ~5 min à pied** » : distance à vol d'oiseau et temps de marche estimé à 5 km/h. Le vrai trajet est souvent un peu plus long.

Le bouton **« Voir sur la carte »** sous chaque carte zoome la carte sur cette station.

En dessous, un encadré fait le **bilan de l'arrondissement** de la personne : « Dans ton arrondissement : 34 bornes libres sur 80 (43 %, en dessous de la moyenne de Paris) et 2 en panne. » L'arrondissement est lu dans le code postal de l'adresse ; avec « Me localiser », c'est celui de la station la plus proche.

Si aucune borne libre n'est à moins de 10 km (adresse hors de Paris), un message le signale.

### 3.3 La carte

- **Par défaut**, elle montre tout Paris. Chaque point est une borne, colorée selon son statut (mêmes couleurs que la barre d'en-tête).
- **Après une recherche**, elle zoome sur le quartier. Un point bleu marque le point de départ et trois gros points jaunes les 3 stations conseillées.
- **Survoler un point** affiche l'adresse de la station et le statut de la borne.
- **L'interrupteur « Montrer seulement les bornes libres »** masque les bornes occupées, en maintenance ou dans un autre état.
- On peut zoomer à la molette et se déplacer en cliquant-glissant.

### 3.4 Quel arrondissement pour se brancher ?

Une carte de Paris montre les arrondissements avec leurs vraies formes ; les 1er à 4e forment une seule zone, « Centre », comme dans les données de la Ville. Chaque zone est colorée selon son score (part de bornes libres moins part de bornes en panne) :

- **la couleur** va du rose (à éviter) au vert (idéal), en passant par le blanc autour de la moyenne de Paris ;
- **chaque étiquette** a le même format, centré sur la forme : le nom, la part de bornes libres, puis le nombre de bornes en panne (en rouge, ou « 0 » en gris s'il n'y en a pas) ;
- **le contour noir** désigne l'arrondissement où il est le plus facile de se brancher en ce moment ;
- après une recherche, **le contour bleu** marque l'arrondissement de la personne ;
- au-dessus de la carte, une phrase donne le meilleur arrondissement et les 3 à éviter.

Les contours sont un petit fichier fixe, `src/carte_paris.json`, tracé une fois pour toutes et versionné avec le code. Il ne change jamais : rien de plus n'est téléchargé au lancement. Pour chaque zone, il contient le contour et la position de l'étiquette, au centre de la forme (pour le 12e, au centre de la partie urbaine, car le centre de la forme entière tombe dans le bois de Vincennes). La carte elle-même est dessinée en SVG par `app.py`, avec les chiffres de `arrondissements.csv`. Pour que la couleur reste lisible, l'échelle est calée sur le 90e centile des écarts à la moyenne : un arrondissement extrême (par exemple une seule borne, libre) ne rend pas tous les autres pâles.

Au départ, l'appli affichait un « mur des bornes en panne » (le top 5 des stations les plus touchées), puis un podium. Nous les avons remplacés par cette carte : le mur servait surtout à un gestionnaire du réseau, et le podium ne montrait que 6 arrondissements sur 20. La carte répond d'un coup d'œil à la question du conducteur, « où trouver une borne libre, et où ne pas aller ? », pour tout Paris.

### 3.5 Sources

Le pied de page renvoie vers les sources des données : Paris Data (Belib' temps réel) et la Géoplateforme de l'IGN (adresses).

---

## 4. Structure du projet

```
Watts-Up-Paris/
├── launch.sh               # Lancement en une commande (déploiement)
├── install.sh              # Vérifie Docker et construit l'image (appelé par launch.sh)
├── Dockerfile              # Contenu de l'image : Python 3.12, bash, curl, uv, dépendances, code
├── docker-compose.yml      # Comment lancer l'image : port, dossiers partagés, utilisateur
├── pyproject.toml          # Projet et dépendances (uv)
├── uv.lock                 # Versions exactes des dépendances (généré par uv)
├── .python-version         # Python 3.12 pour le développement
├── .streamlit/config.toml  # Thème Streamlit
├── .dockerignore           # Fichiers exclus de l'image (data, logs, .venv, .git)
├── .gitignore              # Fichiers exclus de Git (données générées, .venv, logs)
├── .gitattributes          # Garde les scripts .sh en fins de ligne Linux (LF)
├── .github/workflows/      # Tests automatiques sur Ubuntu (GitHub Actions)
├── scripts/
│   ├── start.sh            # Enchaîne les étapes 1 → 2 → 3 → 4 (lancé dans le conteneur)
│   ├── commun.sh           # Fonctions partagées (log)
│   ├── create_target.sh    # Crée data/ et logs/
│   ├── data_getter.sh      # Étape 1 : extraction (bash + curl)
│   ├── clean.sh            # Étape 2 : lance src/clean.py
│   ├── transform.sh        # Étape 3 : lance src/transform.py
│   └── app.sh              # Étape 4 : lance l'interface
├── src/
│   ├── clean.py            # Nettoyage (pandas)
│   ├── transform.py        # Transformation (pandas)
│   ├── app.py              # Interface Streamlit
│   ├── carte_paris.json    # Contours fixes des arrondissements (carte SVG)
│   ├── geo.py              # Géocodage, distances, stations proches
│   └── style.css           # Identité visuelle
├── data/                   # Créé au lancement (non versionné)
│   ├── raw/                # Données brutes de l'API
│   ├── clean/              # Données nettoyées
│   └── transformed/        # Données prêtes à afficher
└── logs/                   # Un fichier de log par étape (non versionné)
```
