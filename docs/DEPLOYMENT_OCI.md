# Déploiement sur OCI (ARM64) — procédure préparée, non exécutée

> Phase locale : rien de ce document n'a été lancé. Aucune ressource cloud n'a été créée et aucun
> achat n'a été fait. Ouvrir un compte, choisir une forme d'instance ou un domaine reste une
> décision de Minara.

## Cible

- Une instance Ampere (ARM64) sous Ubuntu LTS. Prévoir au moins 2 Go de mémoire (voir le budget
  dans [OPERATIONS.md](OPERATIONS.md)).
- Docker Engine et le plugin Compose.
- Ports ouverts : 22 (restreint à vos IP), 80 et 443. Rien d'autre : PostgreSQL n'est pas exposé.
- Les fichiers sont dans `deploy/` : `compose.prod.yaml`, `Caddyfile`, `backup.sh` et `restore.sh`.

## Image

La CI construit l'image pour `linux/amd64` et `linux/arm64`, sans la publier (`push: false`).
Pour la production, au choix :

1. Construire l'image sur l'instance elle-même : `docker build -t sirakoura:local .` (natif ARM64).
2. Ou activer la publication vers un registre privé dans la CI. C'est un changement de sécurité,
   à décider par Minara.

`compose.prod.yaml` utilise `SIRAKOURA_IMAGE`, et par défaut `sirakoura:local`.

## Secrets

Créez `/etc/sirakoura/.env` (propriétaire root, mode 600). Partez de `.env.example`, puis :

| Variable | Valeur |
|---|---|
| `DJANGO_SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `DJANGO_ALLOWED_HOSTS` | le domaine réel |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<domaine>` |
| `DJANGO_ADMIN_PATH` | un chemin difficile à deviner, terminé par `/` |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | un mot de passe long, généré |
| `SIRAKOURA_DOMAIN`, `ACME_EMAIL` | pour Caddy |
| `SIRAKOURA_DEMO_MODE` | `false` |
| `DEEPSEEK_API_KEY`, `SIRAKOURA_ALLOW_BILLABLE` | vides / `false` tant que Minara n'a pas autorisé d'appel facturable |

Ne mettez jamais ce fichier dans le dépôt, une capture ou un ticket.

## Premier démarrage

```bash
git clone <dépôt> /opt/sirakoura && cd /opt/sirakoura
docker build -t sirakoura:local .
docker compose -f deploy/compose.prod.yaml up -d          # la migration tourne d'abord
docker compose -f deploy/compose.prod.yaml exec web python manage.py check --deploy
docker compose -f deploy/compose.prod.yaml exec web python manage.py bootstrap_admin
curl -fsS https://<domaine>/sante/
```

`bootstrap_admin` crée le premier administrateur. Celui-ci configure sa double authentification
à la première connexion sur `/gestion/`.

## Mise à jour

```bash
cd /opt/sirakoura && git pull
deploy/backup.sh                                          # toujours avant une migration
docker build -t sirakoura:local .
docker compose -f deploy/compose.prod.yaml up -d
```

Pour revenir en arrière : reprenez le commit précédent, reconstruisez l'image, puis lancez
`deploy/restore.sh` si une migration a déjà modifié la base.

## Sauvegardes

Ajoutez une entrée cron sur l'hôte, une fois par jour :

```
30 3 * * * /opt/sirakoura/deploy/backup.sh /var/backups/sirakoura >> /var/log/sirakoura-backup.log 2>&1
```

Les archives restent sur l'instance, 14 jours par défaut. Une copie hors de la machine est
recommandée. Elle suppose un stockage externe : c'est à Minara de décider.

## Contrôles après déploiement

- `https://<domaine>/sante/` répond 200.
- Le certificat est valide et `http://` redirige vers `https://`.
- Les en-têtes de sécurité sont présents (CSP, HSTS, X-Content-Type-Options, Referrer-Policy).
- `/gestion/` exige la connexion puis le code TOTP.
- La veille est éteinte (`/gestion/veille/`). L'allumer est une décision de Minara.
