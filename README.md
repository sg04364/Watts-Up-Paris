# Watt's Up Paris

**Trouver une borne de recharge Belib' libre à Paris, en temps réel.**

Projet du cours d'ingénierie de code (M2 MoSEF, Université Paris 1), par Valérie Kessavane et Solène Gaillot.

![Page d'accueil de Watt's Up Paris](docs/accueil.png)

## Sommaire

1. [Ce que fait l'application](#1-ce-que-fait-lapplication)
2. [Lancer l'application](#2-lancer-lapplication)
3. [Fonctionnement du code, étape par étape](#3-fonctionnement-du-code-étape-par-étape)
4. [Utiliser l'application](#4-utiliser-lapplication)

---

## 1. Ce que fait l'application

Paris compte environ 2 000 points de recharge publics **Belib'** pour les voitures électriques. Avant d'arriver devant une borne, on ne sait pas si elle est libre, occupée ou en panne. Watt's Up Paris récupère l'état de toutes les bornes sur l'open data de la Ville de Paris, le nettoie, le transforme, puis l'affiche dans une page web qui répond à trois questions :

- **Combien de bornes sont libres en ce moment ?** La part de bornes disponibles, occupées et en maintenance dans tout Paris.
- **Où me brancher près de chez moi ?** À partir d'une adresse ou de sa position, les 3 stations les plus proches qui ont au moins une borne libre, avec la distance et le temps de marche, et une carte de toutes les bornes.
- **Dans quel arrondissement se brancher ?** Une carte de Paris qui colore chaque arrondissement selon ses bornes libres et ses pannes.

Les données viennent de l'API [Belib' : disponibilité en temps réel](https://opendata.paris.fr/explore/dataset/belib-points-de-recharge-pour-vehicules-electriques-disponibilite-temps-reel/) de Paris Data. Elle est gratuite et ne demande ni compte ni clé. Les données sont récupérées automatiquement à chaque lancement de l'application.

---

## 2. Lancer l'application

### 2.1 Ce qu'il faut installer

**Docker**, avec Docker Compose, et **Git** pour récupérer le projet. Rien d'autre : Python, les bibliothèques, bash et curl sont installés dans l'image Docker du projet.

| | macOS | Linux (Ubuntu) | Windows 10 / 11 |
| --- | --- | --- | --- |
| **Docker** | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | `sudo apt install docker.io docker-compose-v2`, puis `sudo usermod -aG docker $USER` et se reconnecter | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (avec WSL 2) |
| **Terminal** | Terminal | Terminal | **Git Bash** (installé avec [Git for Windows](https://git-scm.com/download/win)) |

Docker doit être **démarré** avant le lancement : ouvrir Docker Desktop et attendre qu'il indique *running*. Sur Linux, le service démarre tout seul. Il faut aussi une connexion internet, pour télécharger les données.

### 2.2 Les commandes

```bash
git clone https://github.com/sg04364/Watts-Up-Paris.git
cd Watts-Up-Paris && bash launch.sh
```

La première fois, la construction de l'image prend 1 à 3 minutes. Quand l'application est prête, le terminal affiche :

```
[launch] Watt's Up Paris est prête : http://localhost:8501 (Ctrl+C pour arrêter)
```

et le navigateur s'ouvre tout seul. Sinon, aller sur http://localhost:8501.

- **Arrêter** : `Ctrl+C` dans le terminal.
- **Avoir des données plus récentes** : arrêter, puis relancer `bash launch.sh`.
- **Le port 8501 est déjà pris** : `PORT=8600 bash launch.sh`, puis ouvrir http://localhost:8600.

### 2.3 En cas de problème

| Message | Solution |
| --- | --- |
| `Docker n'est pas installé` ou `Docker n'est pas démarré` | Installer ou ouvrir Docker Desktop, attendre *running*, relancer. |
| `Docker Compose est introuvable` | Installer Docker Desktop, ou `docker-compose-v2` sur Ubuntu. |
| `permission denied ... docker.sock` (Linux) | `sudo usermod -aG docker $USER`, puis se déconnecter et se reconnecter. |
| `port is already allocated` | `PORT=8600 bash launch.sh`. |
| `read-only file system` | Le disque est plein : libérer de la place, redémarrer Docker Desktop, relancer. |
| `mise à jour impossible` | Pas d'internet ou API indisponible : l'application démarre avec les dernières données préparées, s'il y en a. |
| `$'\r': command not found` (Windows) | Récupérer le projet avec `git clone` et non en zip : `.gitattributes` garde les scripts au format Linux. |

### 2.4 Sans Docker, pour développer

Docker sert à déployer. Pour développer, on lance les mêmes scripts directement sur sa machine avec [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 et les bibliothèques :

```bash
uv sync                          # crée l'environnement .venv avec les versions de uv.lock
uv run bash scripts/start.sh     # tout le pipeline, puis l'interface sur http://localhost:8501
uv run bash scripts/clean.sh     # ou une seule étape
```

Pour ajouter une bibliothèque : `uv add nom-du-paquet`, puis commiter `pyproject.toml` et `uv.lock`.

---

## 3. Fonctionnement du code, étape par étape

### 3.1 Vue d'ensemble

Le code suit le schéma vu en cours : un **pipeline** dont chaque étape est un module séparé, lancé par son propre script bash, qui lit le résultat de l'étape précédente dans un dossier et écrit le sien dans le suivant.

```
API Paris Data ──curl──▶ data/raw/ ──pandas──▶ data/clean/ ──pandas──▶ data/transformed/ ──▶ interface
                 Étape 1             Étape 2               Étape 3                       Étape 4
              Extraction            Nettoyage           Transformation                  Affichage
            data_getter.sh     clean.sh → clean.py   transform.sh → transform.py     app.sh → app.py
```

C'est un pipeline de type **ETL** (*Extract, Transform, Load*) : l'étape 1 extrait les données, les étapes 2 et 3 les transforment, l'étape 4 les met à disposition. Ce découpage permet de lancer, tester et corriger chaque étape seule, et de garder les fichiers intermédiaires pour vérifier ce qu'une étape a produit. L'interface ne fait presque aucun calcul : elle affiche des fichiers déjà prêts.

Les quatre étapes sont enchaînées par `scripts/start.sh`. Au lancement avec Docker, `launch.sh` construit l'image puis démarre un conteneur qui exécute `start.sh`.

| Élément | Technologie |
| --- | --- |
| Scripts, extraction | Bash, curl |
| Nettoyage, transformation | Python 3.12, pandas |
| Interface | Streamlit, pydeck (carte des bornes), SVG (carte des arrondissements) |
| Recherche d'adresse | API de géocodage de la Géoplateforme IGN (gratuite, sans clé) |
| Environnement Python | uv (`pyproject.toml`, `uv.lock`) |
| Déploiement | Docker, Docker Compose |
| Tests | GitHub Actions sur Ubuntu |

Organisation du dépôt :

```
Watts-Up-Paris/
├── launch.sh               # lancement en une commande
├── install.sh              # vérifie Docker et construit l'image (appelé par launch.sh)
├── Dockerfile              # contenu de l'image : Python 3.12, bash, curl, uv, bibliothèques, code
├── docker-compose.yml      # comment lancer l'image : port, dossiers partagés, utilisateur
├── pyproject.toml, uv.lock, .python-version   # environnement Python (uv)
├── scripts/
│   ├── start.sh            # enchaîne les étapes 1 → 2 → 3 → 4
│   ├── commun.sh           # fonction de log partagée
│   ├── create_target.sh    # crée data/ et logs/
│   ├── data_getter.sh      # étape 1 : extraction (bash + curl)
│   ├── clean.sh            # étape 2 : lance src/clean.py
│   ├── transform.sh        # étape 3 : lance src/transform.py
│   └── app.sh              # étape 4 : lance l'interface
├── src/
│   ├── clean.py            # étape 2 : nettoyage (pandas)
│   ├── transform.py        # étape 3 : transformation (pandas)
│   ├── app.py              # étape 4 : interface Streamlit
│   ├── geo.py              # recherche d'adresse, distances, stations proches
│   ├── carte_paris.json    # contours fixes des arrondissements
│   └── style.css           # mise en forme de la page
├── .streamlit/config.toml  # thème Streamlit
├── .github/workflows/      # test automatique sur Ubuntu
├── docs/                   # captures d'écran du README
├── data/                   # créé au lancement, non versionné (raw/, clean/, transformed/)
└── logs/                   # un journal par étape, non versionné
```

### 3.2 Le lancement : `launch.sh`, `install.sh` et l'image Docker

Ces deux scripts sont les seuls qui tournent sur la machine de la personne qui déploie, et ils ne contiennent que des commandes Docker.

**`install.sh`** vérifie que Docker est installé (`command -v docker`), démarré (`docker info`) et que Compose est disponible (`docker compose version`). Sinon, il affiche un message clair et s'arrête. Il construit ensuite l'image avec `docker compose build`.

**`launch.sh`** appelle `install.sh`, crée les dossiers `data/` et `logs/`, puis lance le conteneur avec `docker compose up`. En parallèle, une petite fonction attend que l'interface réponde (`curl` sur `/_stcore/health`, l'adresse de contrôle de Streamlit) et ouvre le navigateur (`open` sur Mac, `xdg-open` sur Linux, `start` sur Windows). À l'arrêt (`Ctrl+C`), `docker compose down` supprime le conteneur.

**L'image** (`Dockerfile`). Une image est un modèle figé qui contient un système et tout ce qu'il faut pour faire tourner l'application ; un conteneur est une exécution de cette image. La nôtre :

1. part de l'image officielle `python:3.12-slim-trixie` (un Debian 13 minimal avec Python 3.12) ;
2. **installe elle-même `bash` et `curl`**. Le shell disponible dans une image n'est pas forcément bash, et `python:3.12-slim` n'a pas curl : on installe ce dont nos scripts ont besoin au lieu de le supposer ;
3. installe `tzdata` et fixe `TZ=Europe/Paris`, pour que les journaux soient à l'heure de Paris ;
4. copie uv, puis installe les bibliothèques avec `uv sync --frozen --no-dev`, exactement aux versions de `uv.lock`. Cette étape est placée avant la copie du code, pour que Docker la garde en cache tant que les dépendances ne changent pas ;
5. copie `scripts/`, `src/` et `.streamlit/`, et lance `bash scripts/start.sh` au démarrage du conteneur.

Tout le pipeline, y compris l'extraction en bash, tourne donc dans le conteneur : il ne dépend ni du shell ni des outils de la machine qui déploie.

**Docker Compose** (`docker-compose.yml`) décrit le lancement dans un fichier lisible plutôt qu'une longue commande `docker run` : le port 8501 du conteneur est relié à celui de l'ordinateur, les dossiers `data/` et `logs/` sont partagés avec l'ordinateur (on peut donc ouvrir les données de chaque étape après coup), et le conteneur tourne avec l'utilisateur de l'ordinateur pour que les fichiers créés lui appartiennent.

### 3.3 L'enchaînement des étapes : `scripts/start.sh`

`start.sh` crée les dossiers de travail (`create_target.sh`), puis lance les étapes 1, 2 et 3 reliées par `&&` : chaque étape ne démarre que si la précédente a réussi.

- Si tout réussit, il affiche « Données à jour. » et lance l'étape 4.
- Si une étape échoue (réseau coupé, API indisponible) mais que des données préparées existent déjà, il affiche un avertissement et lance quand même l'interface avec les dernières données.
- Si aucune donnée n'existe, il affiche une erreur et s'arrête.

L'interface est lancée avec `exec` : elle remplace le script et reçoit directement le `Ctrl+C`.

Tous les scripts commencent par `set -euo pipefail` : ils s'arrêtent à la première erreur, refusent les variables non définies et détectent l'échec d'une commande au milieu d'un `|`.

### 3.4 Étape 1 : extraction (`scripts/data_getter.sh`)

L'étape 1 télécharge l'état de toutes les bornes. C'est le module écrit entièrement en bash.

**Entrée** : l'API Paris Data. **Sortie** : `data/raw/belib.csv`.

1. Le script vérifie qu'il a reçu un argument, le chemin du fichier de sortie.
2. Il télécharge l'export CSV de l'API avec `curl -sS --fail --max-time 60` dans un **fichier temporaire** (`mktemp`), supprimé automatiquement à la fin grâce à `trap ... EXIT`. `--fail` fait échouer curl si le serveur répond par une erreur, au lieu d'enregistrer la page d'erreur ; `--max-time 60` évite d'attendre indéfiniment.
3. Il contrôle le contenu : la première ligne doit contenir la colonne `id_pdc`, et le fichier doit avoir plus d'une ligne (`wc -l`).
4. Il lit la date du changement d'état le plus récent (`cut -d ';' -f 4 | sort | tail -1`), pour savoir de quand datent vraiment les données.
5. Il remplace l'ancien fichier par le nouveau avec `mv`. Un téléchargement raté n'écrase donc jamais un bon fichier.

Le CSV brut contient une ligne par point de recharge et 8 colonnes séparées par des `;` : `id_pdc`, `statut_pdc`, `url_description_pdc`, `last_updated`, `arrondissement`, `adresse_station`, `coordonneesxy`, `code_insee_commune`.

### 3.5 Étape 2 : nettoyage (`scripts/clean.sh` → `src/clean.py`)

L'étape 2 rend les données utilisables, sans rien calculer de nouveau.

**Entrée** : `data/raw/belib.csv`. **Sortie** : `data/clean/bornes.csv`.

`clean.sh` vérifie que le fichier brut existe, puis lance `clean.py`, qui :

1. lit le CSV avec `pd.read_csv(..., sep=";")` ;
2. supprime les doublons sur `id_pdc` (`drop_duplicates`) : un point de recharge ne doit apparaître qu'une fois ;
3. sépare les coordonnées : `coordonneesxy` (`"48.839592, 2.3480084"`) devient deux colonnes numériques `lat` et `lon` (`str.split(",", expand=True)`, puis `pd.to_numeric(errors="coerce")`, qui met `NaN` à la place d'une valeur invalide) ;
4. convertit `last_updated` de l'heure UTC à l'heure de Paris (`tz_convert("Europe/Paris")`) ;
5. simplifie les statuts avec un dictionnaire (`map`) : Disponible, Occupée, En maintenance, et « Autre » pour tous les autres (Inconnu, Mise en service planifiée…) grâce à `fillna` ;
6. écarte les points sans coordonnées (`dropna`), qu'on ne peut pas placer sur une carte ;
7. écrit seulement les colonnes utiles.

Exemple de journal : `Lu : 2113 points de recharge` → `Écarté : 86 point(s) sans coordonnées` → `Écrit : 2027 points de recharge nettoyés`.

### 3.6 Étape 3 : transformation (`scripts/transform.sh` → `src/transform.py`)

L'étape 3 calcule exactement ce que l'interface va afficher.

**Entrée** : `data/clean/bornes.csv`. **Sortie** : quatre fichiers dans `data/transformed/`.

| Fichier | Contenu | Calcul | Utilisé pour |
| --- | --- | --- | --- |
| `repartition.csv` | nombre et part des bornes par statut | `value_counts`, puis `reindex` dans un ordre fixe (un statut absent vaut 0) | l'en-tête |
| `bornes.csv` | une ligne par borne : position, adresse, statut | sélection de colonnes | la carte des bornes |
| `stations.csv` | une ligne par station : bornes au total, libres, en maintenance | `groupby` sur l'adresse, puis `agg` (moyenne des coordonnées, `count`, `sum`) | la recherche des stations proches |
| `arrondissements.csv` | une ligne par arrondissement : part de bornes libres, part en panne, score, rang | `groupby` sur l'arrondissement, puis calcul du score | la carte des arrondissements |

Une **station** regroupe les bornes qui ont la même adresse : environ 400 stations pour 2 000 bornes. Les adresses sont aussi raccourcies pour l'affichage, avec une expression régulière qui retire le code postal (`"36 rue Claude Bernard 75005 PARIS"` → `"36 rue Claude Bernard"`).

**Le score des arrondissements.** Pour chaque arrondissement, `part_libres` est la part de bornes disponibles et `part_pannes` la part de bornes en maintenance, en pourcentage. Le score vaut :

```
score = part_libres − part_pannes
```

Beaucoup de bornes libres et peu de pannes donnent un score élevé. Les arrondissements sont triés par score, et la colonne `rang` donne leur place (1 = le meilleur).

**Paris centre.** Depuis 2020, la Ville regroupe les 1er, 2e, 3e et 4e arrondissements en un seul secteur, et les données Belib' les notent « Paris centre ». La fonction `zone_arrondissement` lit le numéro de l'arrondissement (`"05e Arrondissement"` → 5) ou repère « centre » (→ zone 0). Il y a donc 17 zones : « Centre » et les 5e à 20e.

`repartition.csv` est écrit en dernier : l'interface utilise sa date comme « heure des données », il n'est donc mis à jour que si tous les autres fichiers ont bien été écrits.

### 3.7 Étape 4 : affichage (`scripts/app.sh` → `src/app.py` et `src/geo.py`)

L'étape 4 affiche les données dans une page web.

**Entrée** : `data/transformed/`. **Sortie** : la page http://localhost:8501.

`app.sh` vérifie que les données transformées existent, puis lance `streamlit run src/app.py` sur le port 8501, avec l'adresse `0.0.0.0` pour que le navigateur de l'ordinateur puisse atteindre le serveur qui tourne dans le conteneur.

**Streamlit** réexécute tout `app.py` de haut en bas à chaque action de l'utilisateur. Pour ne pas relire les fichiers à chaque fois, la fonction `charger` est mise en cache (`@st.cache_data`) ; la date du fichier fait partie de la clé du cache, donc des données régénérées sont relues. Ce qui doit être gardé d'une exécution à l'autre (l'adresse choisie, la station zoomée) est rangé dans `st.session_state`.

La page a quatre parties, notées A à D dans `app.py` : l'en-tête, la recherche, la carte des bornes et la carte des arrondissements.

**`geo.py`** regroupe les calculs géographiques, pour pouvoir les tester sans lancer l'interface :

- `suggestions_adresses` interroge l'API de géocodage de l'IGN à partir de 3 caractères et renvoie jusqu'à 5 adresses, celles de Paris en premier ;
- `distance_km` calcule la distance à vol d'oiseau avec la **formule de haversine**, qui tient compte de la courbure de la Terre, pour toutes les stations à la fois (numpy) ;
- `stations_proches` garde les stations qui ont au moins une borne libre et renvoie les 3 plus proches ;
- `minutes_a_pied` estime le temps de marche à 5 km/h.

**L'arrondissement de la personne** est lu uniquement dans le code postal parisien de l'adresse (75001 à 75020, ou 75116), jamais dans le numéro de rue. Avec la géolocalisation, qui ne donne pas de code postal, c'est celui de la station la plus proche si elle est à moins de 2 km. Une adresse hors de Paris n'a donc pas d'arrondissement.

**La carte des arrondissements** est dessinée en SVG par `app.py`. Les contours viennent de `src/carte_paris.json`, un petit fichier fixe versionné avec le code : rien de plus n'est téléchargé au lancement. La couleur de chaque zone dépend de l'écart de son score à la moyenne de Paris.

**Robustesse.** Si l'API d'adresses ne répond pas, l'application n'affiche pas de suggestions mais ne plante pas. Les adresses affichées passent par `html.escape` avant d'être insérées dans la page.

### 3.8 Journaux et test automatique

Chaque étape écrit ses messages, horodatés, à l'écran et dans son propre fichier : `logs/data_getter.log`, `logs/clean.log`, `logs/transform.log` et `logs/app.log`.

À chaque `git push` sur `main` ou `develop`, **GitHub Actions** (`.github/workflows/deploiement-ubuntu.yml`) prend une machine Ubuntu neuve et lance l'application des deux façons : avec Docker (`bash launch.sh`) et sans Docker (`uv run`). Le test vérifie que l'interface répond et que chaque étape a produit ses fichiers. Le résultat est visible dans l'onglet *Actions* du dépôt.

### 3.9 Nos choix et leurs limites

**Les données sont récupérées à chaque lancement, pas en continu.** Nous avions d'abord mis en place une mise à jour automatique toutes les 5 minutes pendant que l'application tournait. Nous l'avons retirée : elle demandait une boucle en arrière-plan, un arrêt propre de cette boucle et une écriture des fichiers en deux temps, pour un usage où l'on ouvre l'application, on cherche une borne, puis on la ferme. L'en-tête indique toujours de quand datent les données.

**Pas d'historique.** L'API ne donne que l'état actuel des bornes. Construire un historique, par exemple pour trouver le meilleur moment de la journée pour se brancher, demanderait de collecter les données en continu sur une machine allumée en permanence, et de les stocker. Nous avons préféré une application complète et fiable sur l'état actuel, qui répond à la question qu'on se pose vraiment : où se brancher maintenant ?

**Docker pour déployer, uv pour développer.** La personne qui déploie n'a besoin que de Docker et d'une commande ; nous développons sans Docker, avec `uv run`. Comme uv fixe les versions exactes dans `uv.lock`, l'image et nos machines ont le même environnement.

**Ce que nous avons remarqué sur les données :**

- l'API ne renvoie pas toujours la version la plus récente : trois collectes à 10 secondes d'intervalle ont donné un dernier changement d'état à 13:14:48, puis 13:10:46, puis 13:16:09. Les données peuvent donc avoir quelques minutes de retard, ce qui reste correct pour trouver une borne ;
- `last_updated` n'est pas l'heure de la collecte, mais celle du dernier changement d'état de la borne ;
- environ 4 % des points de recharge (86 sur 2 113 lors de nos derniers lancements) n'ont pas de coordonnées. Lors d'un premier test, la plupart étaient des bornes en « Mise en service planifiée », pas encore installées.

---

## 4. Utiliser l'application

**1. Regarder l'état du réseau.** En haut de la page, une phrase donne la part de bornes libres dans tout Paris, et une barre colorée montre la répartition des statuts : vert pour Disponible, orange pour Occupée, rouge pour En maintenance, gris pour Autre. Le badge indique l'heure des données : « Belib' en direct » si elles ont moins de 15 minutes, sinon leur âge en rouge (il suffit alors de relancer `bash launch.sh`).

**2. Indiquer son point de départ.** Dans le champ « Où veux-tu te brancher ? », taper une adresse, par exemple *10 rue de Rivoli*, puis la choisir dans la liste qui apparaît. On peut aussi cliquer sur **« Me localiser »** et autoriser le navigateur à partager sa position.

**3. Lire les 3 stations conseillées.** L'application affiche les 3 stations les plus proches qui ont au moins une borne libre, de la plus proche à la plus éloignée. Pour chacune : l'adresse, une jauge (une case verte par borne libre, une case grise par borne prise), « 3 libres sur 6 », la distance et le temps à pied. Le bouton **« Voir sur la carte »** zoome sur la station.

En dessous, un encadré fait le bilan de l'arrondissement de la personne : nombre de bornes libres, comparaison avec la moyenne de Paris et nombre de bornes en panne. Si l'adresse est hors de Paris, l'application le signale et n'affiche pas cet encadré.

![Recherche d'une adresse et stations conseillées](docs/recherche.png)

**4. Explorer la carte des bornes.** Chaque point est une borne, colorée selon son statut. Après une recherche, la carte zoome sur le quartier : le point bleu est le point de départ, les gros points jaunes sont les 3 stations conseillées. Survoler un point affiche son adresse et son statut. L'interrupteur **« Montrer seulement les bornes libres »** masque les autres.

**5. Choisir un arrondissement.** La dernière partie montre une carte de Paris : chaque arrondissement est coloré du rose (à éviter) au vert (idéal), avec la part de bornes libres et le nombre de bornes en panne. Le contour noir désigne le meilleur arrondissement du moment ; après une recherche, le contour bleu marque celui de la personne. La phrase au-dessus de la carte résume : le meilleur arrondissement et les 3 à éviter.

![Carte des arrondissements](docs/arrondissements.png)

Le pied de page renvoie vers les sources : Paris Data (Belib' temps réel) et la Géoplateforme de l'IGN (adresses).
