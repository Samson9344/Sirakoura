#!/usr/bin/env bash
# Répétition générale de la mise en ligne, sur ton poste, avant d'ouvrir quoi que ce soit dans le
# cloud. Même image, même compose.prod.yaml, même Caddy, mêmes réglages Django de production ;
# seule différence : le domaine est « localhost » avec un certificat interne de Caddy.
#
# Usage : deploy/rehearse.sh          lance et vérifie (https://localhost:8443)
#         deploy/rehearse.sh --stop   arrête et efface tout (conteneurs, volumes, secrets jetables)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$HERE")"
export COMPOSE_PROJECT_NAME=sirakoura-repetition
export SIRAKOURA_ENV_FILE="$HERE/.rehearsal.env"
export REHEARSAL_HTTPS_PORT="${REHEARSAL_HTTPS_PORT:-8443}"
URL="https://localhost:$REHEARSAL_HTTPS_PORT"
compose() { docker compose -f "$HERE/compose.prod.yaml" -f "$HERE/compose.rehearsal.yaml" "$@"; }

if [ "${1:-}" = "--stop" ]; then
  compose down -v --remove-orphans
  rm -f "$SIRAKOURA_ENV_FILE"
  echo "Répétition arrêtée, volumes et secrets jetables effacés."
  exit 0
fi

ok() { printf '  \033[32mOK\033[0m %s\n' "$1"; }
ko() { printf '  \033[31mÉCHEC\033[0m %s\n' "$1"; FAILED=1; }
FAILED=0

# 1. Secrets jetables, propres à la répétition (jamais réutilisés en production).
if [ ! -f "$SIRAKOURA_ENV_FILE" ]; then
  umask 077
  rand() { python3 -c "import secrets; print(secrets.token_urlsafe($1))"; }
  cat >"$SIRAKOURA_ENV_FILE" <<ENV
DJANGO_SECRET_KEY=$(rand 64)
DJANGO_ALLOWED_HOSTS=localhost
DJANGO_CSRF_TRUSTED_ORIGINS=$URL
DJANGO_ADMIN_PATH=secours-$(rand 6)/
POSTGRES_DB=sirakoura
POSTGRES_USER=sirakoura
POSTGRES_PASSWORD=$(rand 32)
SIRAKOURA_DOMAIN=localhost
ACME_EMAIL=repetition@exemple.test
SIRAKOURA_DEMO_MODE=true
SIRAKOURA_ALLOW_BILLABLE=false
DEEPSEEK_API_KEY=
ENV
  echo "Secrets jetables créés : $SIRAKOURA_ENV_FILE (mode 600)"
fi

# 2. Image : construite sur place, comme sur le serveur.
if [ "${SKIP_BUILD:-0}" != "1" ]; then
  docker build -t sirakoura:local "$ROOT"
fi

# 3. Démarrage : migration d'abord, puis web, workers et Caddy.
compose up -d
echo "Attente de l'application…"
for _ in $(seq 1 60); do
  if curl -ksf "$URL/sante/" >/dev/null 2>&1; then break; fi
  sleep 2
done

echo "Contrôles :"
code=$(curl -ks -o /dev/null -w '%{http_code}' "$URL/sante/" || true)
[ "$code" = 200 ] && ok "/sante/ répond 200" || ko "/sante/ répond $code"

headers=$(curl -ksI "$URL/" || true)
for h in content-security-policy strict-transport-security x-content-type-options referrer-policy; do
  grep -qi "^$h:" <<<"$headers" && ok "en-tête $h" || ko "en-tête $h absent"
done
grep -qi "^server:" <<<"$headers" && ko "en-tête Server visible" || ok "en-tête Server masqué"

code=$(curl -ks -o /dev/null -w '%{http_code}' "$URL/gestion/" || true)
[ "$code" = 302 ] && ok "/gestion/ exige la connexion (302)" || ko "/gestion/ répond $code"

code=$(curl -ks -o /dev/null -w '%{http_code}' "$URL/static/css/base.css" || true)
[ "$code" = 200 ] && ok "fichiers statiques servis" || ko "statiques : $code"

if compose exec -T web python manage.py check --deploy --fail-level WARNING >/tmp/sirakoura-check.log 2>&1; then
  ok "manage.py check --deploy sans avertissement"
else
  ko "check --deploy : voir /tmp/sirakoura-check.log"
fi

compose exec -T web sh -c 'touch /app/private/.ecriture && rm /app/private/.ecriture' \
  && ok "stockage privé inscriptible" || ko "stockage privé non inscriptible"
compose exec -T web sh -c 'touch /app/.interdit' 2>/dev/null \
  && ko "le code de l'application est modifiable" || ok "code de l'application en lecture seule"

# 4. Sauvegarde puis contrôle de l'archive, avec le vrai script.
BACKUP_DIR="$(mktemp -d)"
if "$HERE/backup.sh" "$BACKUP_DIR" >/dev/null; then ok "sauvegarde pg_dump lisible"; else ko "sauvegarde"; fi
rm -rf "$BACKUP_DIR"

echo "Mémoire des conteneurs :"
docker stats --no-stream --format '  {{.Name}} {{.MemUsage}}' | grep "$COMPOSE_PROJECT_NAME" || true

if [ "$FAILED" = 0 ]; then
  echo "Répétition réussie. Ouvre $URL (certificat interne : accepte l'avertissement du navigateur)."
  echo "Arrêter et tout effacer : deploy/rehearse.sh --stop"
else
  echo "Répétition terminée avec des échecs (ci-dessus). Journaux : docker compose -p $COMPOSE_PROJECT_NAME logs"
  exit 1
fi
