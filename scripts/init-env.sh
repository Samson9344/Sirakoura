#!/usr/bin/env sh
# Crée .env à partir de .env.example, avec une clé Django et un mot de passe PostgreSQL
# aléatoires générés sur votre machine. Ne remplace jamais un .env existant.
set -eu
cd "$(dirname "$0")/.."

if [ -f .env ]; then
  echo ".env existe déjà : rien n'a été modifié."
  exit 0
fi

random() { python3 -c "import secrets; print(secrets.token_urlsafe($1))"; }
secret_key="$(random 50)"
db_password="$(random 24)"

sed \
  -e "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=${secret_key}|" \
  -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${db_password}|" \
  .env.example > .env
chmod 600 .env
echo ".env créé (clé et mot de passe aléatoires). Il est ignoré par git."
