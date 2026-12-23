<img src="docs/entete.svg" alt="Watt's Up Paris" width="100%">

[![Tests sur Ubuntu](https://github.com/sg04364/Watts-Up-Paris/actions/workflows/deploiement-ubuntu.yml/badge.svg)](https://github.com/sg04364/Watts-Up-Paris/actions/workflows/deploiement-ubuntu.yml)

Projet du cours d'ingénierie de code\
M2 MoSEF - Université Paris 1 Panthéon-Sorbonne\
**Solène Gaillot & Valérie Kessavane**

**Où se brancher maintenant à Paris ?** Watt's Up Paris montre en un coup d'œil les bornes de recharge Belib' libres autour d'une adresse, à partir des données ouvertes de la Ville.

Le rapport du projet (problématique et réponse apportée par l'application) : [docs/rapport.pdf](docs/rapport_Watts_Up_Paris.pdf).

**Lancer l'application en une ligne**, avec seulement Git et Docker (détails dans la partie 2) :

```bash
git clone https://github.com/sg04364/Watts-Up-Paris.git && cd Watts-Up-Paris && bash launch.sh
```

## Sommaire

1. [Ce que fait l'application](#1-ce-que-fait-lapplication)
2. [Lancer l'application](#2-lancer-lapplication)
3. [Fonctionnement du code, étape par étape](#3-fonctionnement-du-code-étape-par-étape)
4. [Utiliser l'application](#4-utiliser-lapplication)

---

## 1. Ce que fait l'application

Paris compte environ 2 000 points de recharge publics Belib' pour les voitures électriques, mais avant d'arriver devant une borne, on ne sait pas si elle est libre, occupée ou en panne. Watt's Up Paris récupère l'état de toutes les bornes sur l'open data de la Ville de Paris, le nettoie, le transforme, puis l'affiche dans une page web qui répond aux questions que se pose un conducteur.

<img src="docs/questions.svg" alt="Les 4 questions du conducteur : est-ce que le réseau est saturé ? où me brancher près de chez moi ? mon quartier est-il bien servi ? dans quel arrondissement aller ?" width="100%">

Les données viennent de l'API [Belib' : disponibilité en temps réel](https://opendata.paris.fr/explore/dataset/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/) de Paris Data. Elle est gratuite et ne demande ni compte ni clé. Les données sont récupérées automatiquement à chaque lancement de l'application.

---

## 2. Lancer l'application

Il y a deux façons de lancer l'application :

- **avec Docker** (recommandé, c'est le déploiement prévu) : l'application tourne dans un conteneur, avec exactement le même environnement sur toutes les machines ;
- **sans Docker**, avec [uv](https://docs.astral.sh/uv/) : utile si Docker ne peut pas être installé, et c'est ainsi que nous développons.

Dans les deux cas, il faut une connexion internet au lancement, pour télécharger les données.

### 2.1 Ce qu'il faut installer

| | macOS | Linux (Ubuntu) | Windows 10 / 11 |
| --- | --- | --- | --- |
| **Git** | déjà installé (sinon `xcode-select --install`) | `sudo apt install git` | [Git for Windows](https://git-scm.com/download/win), qui fournit aussi Git Bash, bash et curl |
| **Terminal à utiliser** | Terminal | Terminal | **Git Bash** (pas PowerShell ni cmd) |
| **Docker** (lancement avec Docker) | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | `sudo apt install docker.io docker-compose-v2`, puis `sudo usermod -aG docker $USER` et se reconnecter | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (avec WSL 2) |
| **uv** (seulement pour le lancement sans Docker) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | dans PowerShell : `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |

Avec Docker, il suffit d'avoir Git et Docker : Python, uv, les bibliothèques, bash et curl sont installés dans l'image, pas sur l'ordinateur. Sans Docker, uv télécharge lui-même Python 3.12 s'il n'est pas installé.

Docker doit être démarré avant le lancement : ouvrir Docker Desktop et attendre qu'il indique *running* (sur Linux, le service démarre tout seul). Après l'installation de uv, il faut fermer et rouvrir le terminal pour que la commande `uv` soit reconnue.

### 2.2 Récupérer le projet

Dans un terminal (sur Windows : Git Bash) :

```bash
git clone https://github.com/sg04364/Watts-Up-Paris.git
cd Watts-Up-Paris
```

Toutes les commandes qui suivent se lancent depuis ce dossier. Sur Windows, on peut aussi faire un clic droit dans le dossier `Watts-Up-Paris`, puis *Open Git Bash here*. Il vaut mieux utiliser `git clone` qu'un zip, qui peut perdre les fichiers cachés et les fins de ligne Linux des scripts.

### 2.3 Avec Docker (recommandé)

La même commande marche sur macOS, Linux et Windows (Git Bash), depuis le dossier `Watts-Up-Paris` :

```bash
bash launch.sh
```

`launch.sh` lance d'abord `install.sh`, qui vérifie que Docker est prêt et construit l'image (1 à 3 minutes la première fois, quelques secondes ensuite), puis démarre le conteneur, qui enchaîne tout le pipeline : récupération, nettoyage, transformation, interface. Il n'y a pas besoin de `uv sync`, puisque l'image installe elle-même les bibliothèques avec uv (voir §3.2). Quand l'application est prête, le terminal affiche :

```
[launch] Watt's Up Paris est prête : http://localhost:8501 (Ctrl+C pour arrêter)
```

et le navigateur s'ouvre tout seul. Sinon, il suffit d'ouvrir http://localhost:8501.

- **Arrêter** : `Ctrl+C` dans le terminal (le conteneur est supprimé automatiquement).
- **Avoir des données plus récentes** : arrêter, puis relancer `bash launch.sh`.
- **Le port 8501 est déjà pris** : `PORT=8600 bash launch.sh`, puis ouvrir http://localhost:8600.
- **La laisser tourner en arrière-plan** (pour pouvoir fermer le terminal) : `docker compose up -d`, puis `docker compose down` pour l'arrêter.

Les données et les journaux de chaque étape restent sur l'ordinateur, dans `data/` et `logs/`.

### 2.4 Sans Docker, avec uv

On lance les mêmes scripts directement sur la machine. uv crée un environnement `.venv/` avec exactement les versions de `uv.lock`.

**macOS, Linux et Windows (Git Bash)** :

```bash
uv sync                          # une fois, puis après chaque changement de dépendances
uv run bash 00_lancement/start.sh   # tout le pipeline, puis l'interface sur http://localhost:8501
```

Le navigateur ne s'ouvre pas tout seul : ouvrir http://localhost:8501 quand le terminal affiche `Démarrage de l'interface`. Arrêter avec `Ctrl+C`.

On peut aussi lancer une seule étape, par exemple pour la tester :

```bash
uv run bash 01_extraction/extraction.sh data/raw/belib.csv   # étape 1 : extraction
uv run bash 02_nettoyage/nettoyage.sh                         # étape 2 : nettoyage
uv run bash 03_transformation/transformation.sh               # étape 3 : transformation
uv run bash 04_interface/interface.sh                         # étape 4 : interface
```

### 2.5 En cas de problème

| Message | Solution |
| --- | --- |
| `Docker n'est pas installé` ou `Docker n'est pas démarré` | Ouvrir Docker Desktop, attendre *running*, puis relancer. Sinon, lancer sans Docker (§2.4). |
| `permission denied ... docker.sock` (Linux) | `sudo usermod -aG docker $USER`, puis se déconnecter et se reconnecter. |
| `port is already allocated` | Le port 8501 est déjà pris : `PORT=8600 bash launch.sh`, ou arrêter l'ancienne instance avec `docker rm -f watts-up-paris`. |
| `mise à jour impossible` | Pas d'internet ou API indisponible. L'application démarre quand même avec les dernières données, s'il y en a. |

---

## 3. Fonctionnement du code, étape par étape

### 3.1 Vue d'ensemble

Le code suit le schéma vu en cours : un pipeline dont chaque étape est un module séparé, lancé par son propre script bash, qui lit le résultat de l'étape précédente dans un dossier et écrit le sien dans le suivant.

<img src="docs/schema_pipeline.svg" alt="Le pipeline de Watt's Up Paris" width="100%">

On peut ainsi lancer chaque étape seule et ouvrir les fichiers intermédiaires pour vérifier ce qu'elle a produit. L'interface ne fait presque aucun calcul, elle affiche des fichiers déjà prêts.

Le code est rangé comme le pipeline : un dossier par étape, numéroté de `01_` à `04_`, qui contient le script bash qui lance l'étape et, pour les étapes 2 à 4, son code Python. Le dossier `00_lancement/` contient ce qui fait tourner le pipeline, et `start.sh` enchaîne les quatre étapes.

| Élément | Technologie |
| --- | --- |
| Scripts, extraction | Bash, curl |
| Nettoyage, transformation | Python 3.12, pandas |
| Interface | Streamlit, pydeck (carte des bornes), SVG (carte des arrondissements) |
| Recherche d'adresse | API de géocodage de la Géoplateforme IGN (gratuite, sans clé) |
| Environnement Python | uv (`pyproject.toml`, `uv.lock`) |
| Déploiement | Docker, Docker Compose |
| Tests | GitHub Actions sur Ubuntu |

À chaque `git push` sur `main`, GitHub Actions (`.github/workflows/deploiement-ubuntu.yml`) lance l'application sur une machine Ubuntu neuve, avec Docker (`bash launch.sh`) et sans Docker (`uv run`), et vérifie que l'interface répond et que chaque étape a produit ses fichiers. Le résultat est visible dans l'onglet *Actions* du dépôt.

Organisation du dépôt :

```
Watts-Up-Paris/
├── launch.sh               # lancement en une commande
├── install.sh              # vérifie Docker et construit l'image (appelé par launch.sh)
├── Dockerfile              # contenu de l'image : Python 3.12, bash, curl, uv, bibliothèques, code
├── docker-compose.yml      # comment lancer l'image : port, dossiers partagés, utilisateur
├── pyproject.toml, uv.lock, .python-version   # environnement Python (uv)
├── 00_lancement/
│   ├── start.sh            # enchaîne les étapes 1 → 2 → 3 → 4
│   ├── commun.sh           # fonction de log partagée par les étapes
│   └── create_target.sh    # crée data/ et logs/
├── 01_extraction/
│   └── extraction.sh       # étape 1 : téléchargement (bash + curl)
├── 02_nettoyage/
│   ├── nettoyage.sh        # étape 2 : lance nettoyage.py
│   └── nettoyage.py        # nettoyage (pandas)
├── 03_transformation/
│   ├── transformation.sh   # étape 3 : lance transformation.py
│   └── transformation.py   # transformation (pandas)
├── 04_interface/          # étape 4 : interface.sh, app.py, un fichier par partie de la page, geo.py (adresse, distances)
├── .streamlit/config.toml  # thème Streamlit
├── .github/workflows/      # test automatique sur Ubuntu
├── docs/                   # en-tête, questions, schéma du pipeline et captures du README
├── data/                   # créé au lancement, non versionné (raw/, clean/, transformed/)
└── logs/                   # un journal par étape, non versionné
```

### 3.2 Le lancement : `launch.sh`, `install.sh` et l'image Docker

`install.sh` vérifie que Docker est installé et démarré, puis construit l'image. `launch.sh` l'appelle, démarre le conteneur avec `docker compose up`, attend que l'interface réponde pour ouvrir le navigateur, et supprime le conteneur au `Ctrl+C`. Ce sont les seuls scripts qui tournent sur la machine qui déploie, et ils ne contiennent que des commandes Docker.

L'image (`Dockerfile`) part de `python:3.12-slim-trixie` et installe elle-même `bash` et `curl`, parce que le shell d'une image n'est pas forcément bash et que cette image n'a pas curl. Elle installe ensuite les bibliothèques avec `uv sync --frozen`, aux versions exactes de `uv.lock`, puis copie le code et lance `00_lancement/start.sh`. Tout le pipeline tourne donc dans le conteneur, sans dépendre des outils de la machine.

`docker-compose.yml` relie le port 8501 du conteneur à celui de l'ordinateur et partage les dossiers `data/` et `logs/`, pour qu'on puisse ouvrir les fichiers de chaque étape après coup. Docker vérifie aussi toutes les 30 secondes que l'interface répond (`HEALTHCHECK` du `Dockerfile`) : `docker ps` affiche alors `healthy`.

### 3.3 L'enchaînement des étapes : `00_lancement/start.sh`

`start.sh` lance les étapes 1, 2 et 3 reliées par `&&`, pour que chaque étape ne démarre que si la précédente a réussi, puis lance l'interface. Si une étape échoue (réseau coupé, API indisponible) mais que des données existent déjà, il affiche un avertissement et lance quand même l'interface avec les dernières données. S'il n'y en a aucune, il s'arrête avec une erreur.

Chaque étape affiche un résumé à l'écran et écrit le détail, horodaté, dans son journal (`logs/extraction.log`, `nettoyage.log`, `transformation.log`, `interface.log`). Les scripts lancés commencent tous par `set -euo pipefail`, pour s'arrêter à la première erreur.

Les données sont récupérées une seule fois, au lancement. Nous avions d'abord prévu une mise à jour toutes les 5 minutes, puis nous l'avons retirée, parce qu'elle compliquait beaucoup le code pour un usage où l'on ouvre l'application, on cherche une borne, puis on la ferme. Il n'y a pas non plus d'historique, puisque l'API ne donne que l'état actuel. Ces choix sont expliqués dans le rapport.

### 3.4 Les quatre étapes

| Étape | Lancée par | Entrée → sortie | Ce qu'elle fait |
| --- | --- | --- | --- |
| 1. Extraction | `01_extraction/extraction.sh` (bash) | API Paris Data → `data/raw/belib.csv` | télécharge le CSV avec `curl` dans un fichier temporaire, vérifie qu'il est valide, puis remplace l'ancien : un téléchargement raté n'écrase jamais de bonnes données |
| 2. Nettoyage | `02_nettoyage/nettoyage.sh` → `nettoyage.py` (pandas) | `data/raw/belib.csv` → `data/clean/bornes.csv` | supprime les doublons, sépare les coordonnées en `lat` et `lon`, passe les dates en heure de Paris, ramène les statuts à quatre, écarte les points sans coordonnées |
| 3. Transformation | `03_transformation/transformation.sh` → `transformation.py` (pandas) | `data/clean/bornes.csv` → 4 fichiers dans `data/transformed/` | calcule la répartition des statuts, regroupe les bornes d'une même adresse en stations, et donne à chaque arrondissement un score : part de bornes libres − part de bornes en panne |
| 4. Interface | `04_interface/interface.sh` → Streamlit | `data/transformed/` → la page http://localhost:8501 | affiche les quatre parties de la page ; `geo.py` cherche l'adresse (API de l'IGN) et les 3 stations libres les plus proches, à vol d'oiseau |

L'étape 3 écrit un fichier par partie de la page, pour que l'interface n'ait presque rien à calculer :

| Fichier de `data/transformed/` | Contenu | Utilisé pour |
| --- | --- | --- |
| `repartition.csv` | nombre et part des bornes par statut | l'en-tête |
| `bornes.csv` | une ligne par borne : position, adresse, statut | la carte des bornes |
| `stations.csv` | une ligne par station : bornes au total, libres, en panne | la recherche des stations proches |
| `arrondissements.csv` | une ligne par arrondissement : part de bornes libres, part en panne, score | la carte des arrondissements |

Les 1er à 4e arrondissements sont regroupés en « Centre », comme dans les données de la Ville, ce qui fait 17 zones.

---

## 4. Utiliser l'application

**1. Regarder l'état du réseau.** En haut de la page, une phrase donne la part de bornes libres dans tout Paris, et une barre colorée montre la répartition des statuts : vert pour Disponible, orange pour Occupée, rouge pour En maintenance, gris pour Autre. Le badge indique l'heure des données : « Belib' en direct » si elles ont moins de 15 minutes, sinon leur âge en rouge (il suffit alors de relancer `bash launch.sh`).

![L'en-tête de l'application](docs/accueil.png)

**2. Indiquer son point de départ.** Dans le champ « Où veux-tu te brancher ? », taper une adresse, par exemple *rue de Campo-Formio*, puis la choisir dans la liste qui apparaît. On peut aussi cliquer sur « Me localiser » et autoriser le navigateur à partager sa position.

**3. Lire les 3 stations conseillées.** L'application affiche les 3 stations les plus proches qui ont au moins une borne libre, de la plus proche à la plus éloignée. Pour chacune : l'adresse, une jauge (une case verte par borne libre, une case grise par borne prise), « 3 libres sur 6 », la distance et le temps à pied. Le bouton « Voir sur la carte » zoome sur la station.

En dessous, un encadré fait le bilan de l'arrondissement de départ : nombre de bornes libres, comparaison avec la moyenne de Paris et nombre de bornes en panne. Si l'adresse est hors de Paris, l'application le signale et n'affiche pas cet encadré.

![Recherche d'une adresse et stations conseillées](docs/recherche.png)

**4. Explorer la carte des bornes.** Chaque point est une borne, colorée selon son statut. Après une recherche, la carte zoome sur le quartier : le point bleu est le point de départ, les gros points jaunes sont les 3 stations conseillées. Survoler un point affiche son adresse et son statut. L'interrupteur « Montrer seulement les bornes libres » masque les autres.

**5. Choisir un arrondissement.** La dernière partie montre une carte de Paris : chaque arrondissement est coloré du rose (à éviter) au vert (idéal), avec la part de bornes libres et le nombre de bornes en panne. Le contour noir désigne le meilleur arrondissement du moment ; après une recherche, le contour bleu marque celui de l'utilisateur. La phrase au-dessus de la carte résume : le meilleur arrondissement et les 3 à éviter.

![Carte des arrondissements](docs/arrondissements.png)
