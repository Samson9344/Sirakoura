#!/usr/bin/env bash
# Sauvegarde PostgreSQL au format custom, horodatée, avec rotation locale. Aucun envoi vers le cloud.
# Usage : deploy/backup.sh [dossier]   (par défaut /var/backups/sirakoura)
set -euo pipefail
DEST="${1:-/var/backups/sirakoura}"
KEEP_DAYS="${KEEP_DAYS:-14}"
HERE="$(cd "$(dirname "$0")" && pwd)"
compose() { docker compose -f "$HERE/compose.prod.yaml" "$@"; }

mkdir -p "$DEST"
chmod 700 "$DEST"
FILE="$DEST/sirakoura-$(date +%Y%m%d-%H%M%S).dump"

# Les identifiants sont lus dans le conteneur : rien ne passe sur la ligne de commande de l'hôte.
compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner' >"$FILE.part"
mv "$FILE.part" "$FILE"
chmod 600 "$FILE"

# Contrôle : l'archive doit être lisible par pg_restore.
compose exec -T db pg_restore --list <"$FILE" >/dev/null

# Rotation : seules les archives sirakoura-*.dump de ce dossier plus vieilles que KEEP_DAYS.
find "$DEST" -maxdepth 1 -type f -name 'sirakoura-*.dump' -mtime +"$KEEP_DAYS" -delete
echo "Sauvegarde : $FILE ($(du -h "$FILE" | cut -f1))"
