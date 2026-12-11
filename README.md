# Sirakoura

Application web progressive (PWA) de Minara pour suivre les admissions parallèles au Maroc :
calendrier des échéances, catalogue des écoles et formations, espace étudiant, veille des
sources officielles. Chaque information publiée cite sa source.

> Phase actuelle : développement **local** uniquement. Aucune ressource cloud, aucun achat,
> aucun appel facturable. Les fournisseurs externes (recherche, DeepSeek) sont remplacés par
> des adaptateurs factices tant qu'aucune clé n'est fournie et autorisée par Minara.

## Stack

Django 6.1 · Python 3.13 · PostgreSQL 17 (16 accepté en local) · Procrastinate (file de tâches
sur PostgreSQL) · HTMX + Alpine · CSS « Carnet » écrit à la main · uv · Docker multi-arch.

## Démarrer en local

### Avec Docker (Linux, macOS, ou WSL2 sous Windows)

```bash
./scripts/init-env.sh                         # crée .env (clé et mot de passe aléatoires)
docker compose up --build -d                  # web, 2 workers, PostgreSQL ; migrations auto
docker compose exec web python manage.py bootstrap_admin vous@exemple.ma --nom "Votre nom"
docker compose exec web python manage.py load_demo              # données fictives (facultatif)
docker compose exec web python manage.py import_reference_data  # admissions réelles à vérifier
```

L'application répond sur http://localhost:8000. Pour un autre port, réglez `SIRAKOURA_PORT` dans `.env`
(sans toucher `compose.yaml`) et ajoutez `--base-url http://localhost:<port>` aux commandes qui
affichent un lien (`bootstrap_admin`, `issue_link`). `.env` n'est jamais commité ; `.env.example`
(fichier caché, visible avec `ls -a`) liste toutes les variables avec des valeurs fictives.
Pour repartir de zéro : `docker compose down -v` (supprime aussi la base locale).

### Sans Docker

```bash
uv sync
cp .env.example .env          # POSTGRES_HOST=localhost, base PostgreSQL existante
uv run python manage.py migrate
uv run python manage.py bootstrap_admin vous@exemple.ma --nom "Votre nom"
uv run python manage.py runserver
```

`bootstrap_admin` crée le premier administrateur **sans mot de passe** et affiche un lien
d'activation à usage unique (72 h). Ouvrez-le, choisissez un mot de passe, puis configurez la
double authentification demandée à l'entrée de `/gestion/`.

Lien perdu ou expiré, mot de passe non enregistré, téléphone TOTP perdu :

```bash
docker compose exec web python manage.py issue_link vous@exemple.ma               # nouveau lien
docker compose exec web python manage.py issue_link vous@exemple.ma --reset-totp  # + nouveau QR code
docker compose exec web python manage.py axes_reset_username vous@exemple.ma      # après 5 échecs
```

## Données de démonstration

```bash
SIRAKOURA_DEMO_MODE=true uv run python manage.py load_demo
```

Charge 6 établissements **fictifs** (marqués « Fictif », drapeau `is_demo`) avec des dates
relatives à aujourd'hui. Refusé hors mode démonstration.

## Données réelles (sources officielles)

```bash
uv run python manage.py import_reference_data
```

Importe les admissions parallèles 2026-2027 relevées sur les sites officiels des établissements
(`apps/catalog/reference_data/admissions_2026_2027.py`). Le fichier compte 19 établissements,
13 opportunités et 49 dates, avec 23 pages officielles à surveiller et 28 pistes. Chaque date et
chaque champ cite l'avis d'origine avec un extrait, au statut « à vérifier ». Rien n'est publié :
l'équipe confirme sur la source, puis publie depuis `/gestion/`. Les sites agrégateurs ne sont
jamais des sources, seulement des pistes de découverte. La commande est idempotente et ne
touche jamais une fiche déjà publiée.

## Veille réelle en local (gratuite)

Par défaut la veille est factice. Pour qu'elle lise les vraies pages officielles, sans clé et
sans aucun coût, remplacez ces deux lignes dans `.env` puis redémarrez les conteneurs :

```bash
MONITORING_FETCHER=apps.monitoring.adapters.fetchers.HttpFetcher
MONITORING_ANALYZER=apps.monitoring.adapters.rules.RuleAnalyzer
```

```bash
docker compose up -d
```

Ensuite, activez la veille dans `/gestion/veille/` (interrupteur) et lancez une première passe
sans attendre l'ordonnanceur :

```bash
docker compose exec web python manage.py veille --toutes
```

- Le lecteur respecte `robots.txt`, s'identifie (`MONITORING_USER_AGENT`), ne relit une page que
  si elle a changé (ETag, empreinte du texte) et s'arrête à 5 Mo par document.
- L'analyse par règles repère les dates écrites en français dans les pages **et dans les PDF**
  (« 22 juin 2026 », « 03/08/2026 », « du 3 au 15 juillet 2026 ») et les range par catégorie
  d'après la phrase. Elle se trompe parfois de catégorie : chaque date devient une proposition
  avec l'extrait exact, à valider dans `/gestion/veille/`. Rien n'est publié seul.
- Ensuite, les workers prennent le relais : l'ordonnanceur passe toutes les 10 minutes et ne
  vérifie que les sources dues, à la fréquence choisie pour chacune (hebdomadaire par défaut).
- DeepSeek reste éteint : il exige une clé, `SIRAKOURA_ALLOW_BILLABLE=true` et l'option dans
  les paramètres de veille.

## Mise en ligne

`deploy/rehearse.sh` répète la production sur ton poste (même image, Caddy, réglages de
production) et vérifie 12 points. Le pas-à-pas OCI à cocher est dans
[docs/DEPLOYMENT_OCI.md](docs/DEPLOYMENT_OCI.md).

## Vérifier

```bash
uv run ruff check . && uv run ruff format --check .
POSTGRES_PASSWORD=... uv run pytest -q
```

Les tests n'utilisent que des données synthétiques (`@exemple.test`).

## Adresses

| Adresse | Rôle |
|---|---|
| `/` | Accueil public : calendrier d'abord, puis opportunités |
| `/calendrier/` | Calendrier mensuel, panneau `?evenement=` partageable |
| `/catalogue/` | Catalogue, 9 filtres combinables dans l'URL |
| `/catalogue/historique/` | Campagnes passées |
| `/opportunites/<slug>-<année>/` | Fiche détaillée |
| `/connexion/` | Connexion étudiants et équipe |
| `/activation/<jeton>/` | Choix du mot de passe depuis un lien unique |
| `/mon-espace/` | Espace étudiant |
| `/gestion/` | Espace de l'équipe (rôle + double authentification) |
| `/sante/` | Sonde de santé |

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Décisions d'architecture](docs/ARCHITECTURE_DECISIONS.md)
- [Sécurité](docs/SECURITY.md)
- [Système de design Carnet](docs/DESIGN_SYSTEM.md)
- [Déploiement OCI (préparé, non exécuté)](docs/DEPLOYMENT_OCI.md)
- [Exploitation : mémoire, tâches, sauvegardes](docs/OPERATIONS.md)

## Avancement

| Lot | Contenu | État |
|---|---|---|
| B | Socle : configuration, comptes, rôles, double authentification, audit, journaux, gabarits | ✅ |
| C | Catalogue, calendrier public, fiche sourcée, saisie dans /gestion/, PWA | ✅ |
| D | Espace étudiant : profil, préférences, pertinence explicable, calendrier personnalisé, favoris, retours, demande de suppression | ✅ |
| E | Veille des sources (factice en local), propositions de mise à jour validées par un humain, découverte encadrée | ✅ |
| F | Matrice de permissions, audit d'accessibilité, Caddy, sauvegarde/restauration, documentation OCI (non exécutée) | ✅ |
