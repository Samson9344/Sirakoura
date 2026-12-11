# Exploitation

## Budget mémoire

Mesures locales du 11/12/2026, en mémoire résidente (RSS). Conditions : réglages `prod`, données
de démo, après environ 150 requêtes sur les pages publiques, sous amd64. Sur ARM64, les chiffres
sont du même ordre. Ils restent à confirmer sur l'instance réelle.

| Processus | Mesuré | Limite dans `compose.prod.yaml` |
|---|---|---|
| gunicorn, processus maître | 26 Mio | |
| gunicorn, chacun des 3 workers | 71 Mio | `web` : 512 Mio au total |
| worker Procrastinate `light` | 70 Mio | 256 Mio |
| worker Procrastinate `heavy` | 68 Mio (au repos) | 768 Mio (analyse de PDF à venir) |
| PostgreSQL 17 (`shared_buffers=256MB`) | environ 300 à 400 Mio en usage courant | 1 Gio |
| Caddy | environ 30 Mio (ordre de grandeur courant) | 128 Mio |

Total courant estimé : environ 0,8 à 0,9 Gio. Une instance de 2 Go laisse de la marge ; 4 Go est
confortable. On réduit en baissant les workers gunicorn à 2 ou `shared_buffers` à 128 Mo.

## Tâches périodiques

| Tâche | Fréquence | File |
|---|---|---|
| `purge_expired_tokens` | quotidienne, 03 h 17 | light |
| `expire_past_events` | quotidienne, 00 h 05 | light |
| `schedule_checks` (veille) | toutes les 10 min, sans effet si la veille est éteinte | light |
| `check_source` | à la demande de l'ordonnanceur | heavy |
| `run_discovery` | quotidienne, 04 h 30, si la découverte est activée | light |

## Sauvegarde et restauration

- `deploy/backup.sh [dossier]` lance `pg_dump` au format custom, vérifie l'archive avec
  `pg_restore --list` et efface les archives de plus de `KEEP_DAYS` jours (14 par défaut). Il
  ne touche que les fichiers `sirakoura-*.dump` du dossier.
- `deploy/restore.sh fichier.dump` demande de taper `RESTAURER`, arrête l'application, restaure
  la base dans une seule transaction, puis relance.
- Test fait en local : une sauvegarde de la base de démo restaurée dans une base vide redonne les
  mêmes comptes (12 opportunités, 60 échéances, 2 utilisateurs).
- Les fichiers privés (volume `private`) se sauvegardent à part. En v1, ce volume est vide :
  aucun envoi de fichier n'existe encore.

## Journaux

Les journaux sont écrits en JSON sur la sortie standard. Les secrets sont masqués : jetons,
`Authorization`, `api_key`, mots de passe. Pour les lire :
`docker compose -f deploy/compose.prod.yaml logs -f web`.

## Incidents courants

| Symptôme | Piste |
|---|---|
| `/sante/` en 503 | la base est inaccessible : `docker compose ps db`, puis les journaux de `db` |
| Un membre de l'équipe est bloqué | 5 échecs verrouillent le compte 15 min (axes) ; `python manage.py axes_reset_username <email>` |
| La veille ne tourne pas | l'interrupteur global est éteint, ou la source est en refroidissement (voir `/gestion/veille/sources/`) |
| Erreur « Appels facturables non autorisés » | c'est normal : la clé ou `SIRAKOURA_ALLOW_BILLABLE` manque, volontairement |
