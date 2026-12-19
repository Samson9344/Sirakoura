#!/usr/bin/env bash
# Restauration d'une sauvegarde pg_dump : arrête l'application, remplace la base, relance.
# Usage : deploy/restore.sh /var/backups/sirakoura/sirakoura-AAAAMMJJ-HHMMSS.dump
set -euo pipefail
FILE="${1:?indiquez le fichier .dump à restaurer}"
HERE="$(cd "$(dirname "$0")" && pwd)"
compose() { docker compose -f "$HERE/compose.prod.yaml" "$@"; }

test -s "$FILE" || { echo "Fichier vide ou introuvable : $FILE"; exit 1; }
read -r -p "Remplacer la base actuelle par $FILE ? Tapez RESTAURER : " answer
[ "$answer" = "RESTAURER" ] || { echo "Annulé."; exit 1; }

compose stop web worker-light worker-heavy
compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --single-transaction' <"$FILE"
compose up -d web worker-light worker-heavy
echo "Restauration terminée. Vérifiez /sante/, puis connectez-vous à /gestion/."
