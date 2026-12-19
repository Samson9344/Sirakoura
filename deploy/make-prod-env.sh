#!/usr/bin/env bash
# Crée /etc/sirakoura/.env (root, mode 600) avec des secrets générés sur le serveur.
# Usage : sudo deploy/make-prod-env.sh   (demande le domaine et l'e-mail pour Let's Encrypt)
# N'écrase jamais un fichier existant. Les secrets ne sont affichés nulle part.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Lancez ce script avec sudo."; exit 1; }
FILE="${1:-/etc/sirakoura/.env}"
[ -e "$FILE" ] && { echo "$FILE existe déjà : rien n'est modifié."; exit 1; }
read -r -p "Domaine (ex. sirakoura.minara.ma) : " DOMAIN
read -r -p "E-mail pour les certificats Let's Encrypt : " EMAIL
[ -n "$DOMAIN" ] && [ -n "$EMAIL" ] || { echo "Domaine et e-mail obligatoires."; exit 1; }
rand() { python3 -c "import secrets; print(secrets.token_urlsafe($1))"; }
install -d -m 700 "$(dirname "$FILE")"
umask 077
cat >"$FILE" <<ENV
DJANGO_SECRET_KEY=$(rand 64)
DJANGO_ALLOWED_HOSTS=$DOMAIN
DJANGO_CSRF_TRUSTED_ORIGINS=https://$DOMAIN
DJANGO_ADMIN_PATH=secours-$(rand 9)/
POSTGRES_DB=sirakoura
POSTGRES_USER=sirakoura
POSTGRES_PASSWORD=$(rand 32)
SIRAKOURA_DOMAIN=$DOMAIN
ACME_EMAIL=$EMAIL
SIRAKOURA_DEMO_MODE=false
# Veille réelle gratuite (s'allume ensuite dans /gestion/veille/).
MONITORING_FETCHER=apps.monitoring.adapters.fetchers.HttpFetcher
MONITORING_ANALYZER=apps.monitoring.adapters.rules.RuleAnalyzer
# Appels facturables : interdits tant que Minara ne les a pas autorisés.
SIRAKOURA_ALLOW_BILLABLE=false
DEEPSEEK_API_KEY=
ENV
chmod 600 "$FILE"
echo "Créé : $FILE (mode 600). Le chemin d'administration de secours est dans ce fichier."
