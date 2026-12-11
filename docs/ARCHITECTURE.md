# Architecture

## Processus

| Processus | Commande | Rôle |
|---|---|---|
| web | gunicorn (prod) / runserver (dev) | Pages rendues côté serveur, HTMX |
| worker-light | `procrastinate worker --queues=light --concurrency=4` | Tâches courtes : purge, notifications internes |
| worker-heavy | `procrastinate worker --queues=heavy --concurrency=1` | Tâches lourdes : extraction PDF, analyse (lot E) |
| db | PostgreSQL 17 | Données et file de tâches |

En production, Caddy termine TLS devant `web` (documenté au lot F, non exécuté).

## Applications Django

| App | Contenu |
|---|---|
| `apps.core` | Accueil, santé, en-têtes de sécurité, journalisation JSON masquée, tâches périodiques |
| `apps.accounts` | Utilisateur par e-mail, états (actif/suspendu/désactivé), liens d'activation hachés |
| `apps.audit` | `AuditEvent` : qui a fait quoi, sur quoi, empreinte d'IP non réversible |
| `apps.backoffice` | `/gestion/` : tableau de bord, comptes, double authentification |

| `apps.catalog` | Référentiels, établissements, formations, campagnes, opportunités, événements ; filtres, calendrier, expiration |
| `apps.provenance` | `SourceRecord`, `FieldProvenance` (statut par champ : vérifié, à vérifier, contradictoire, non communiqué, non applicable, expiré) |

| `apps.students` | Profil académique, préférences, favoris, demande de suppression ; `relevance.py` |
| `apps.feedback` | Retours des étudiants et leur traitement |

Lot suivant : `monitoring` (E).

## Pertinence (lot D)

`apps/students/relevance.py` : fonction pure `relevance(ProfileFacts, OpportunityFacts)`.
Critères réglementaires publiés (diplôme, spécialité, niveau) → correspond / ne correspond pas /
inconnu. Préférences (domaine, spécialité d'intérêt, ville, voie, secteur) → peuvent seulement
mettre en avant. Résultat : mis en avant, neutre ou moins pertinent, avec la liste des raisons
affichée dans le panneau. Un critère inconnu n'atténue jamais ; aucun verdict d'éligibilité.
La personnalisation (`?perso=1`) n'ajoute ni ne retire d'événement.

## Règles du catalogue

- Public = opportunité **publiée** d'une campagne non archivée. Brouillon et vérification renvoient 404.
- Publication impossible sans au moins une source ; une date ou un champ « vérifié » doit citer sa source (contrôlé dans les formulaires et par contrainte en base pour la provenance).
- Champs critiques listés une seule fois dans `apps/catalog/rules.py`.
- Tâche quotidienne `expire_past_events` (00 h 05) : événements passés marqués expirés, opportunités terminées expirées. Rien n'est recopié d'une campagne à l'autre.
- Les filtres du catalogue n'agissent jamais sur le calendrier.

## PWA

Manifest `/manifest.webmanifest`, service worker `/sw.js` (portée `/`). Les pages ne sont jamais servies depuis le cache : réseau d'abord, sinon page `/hors-ligne/` qui le dit. Seuls les fichiers statiques sont pré-cachés.

## Réglages

`config/settings/{base,dev,test,prod}.py`. Toute valeur sensible vient de l'environnement
(`config/env.py`) ; une variable obligatoire absente arrête le démarrage. `dev` lit `.env`.

## Rôles

| Rôle | Groupe | Droits (lot B) |
|---|---|---|
| Étudiant | aucun, `is_staff=False` | `/mon-espace/` |
| Éditeur | `editeur` | `/gestion/`, comptes étudiants |
| Administrateur | `administrateur` | + comptes de l'équipe |

L'admin Django n'est qu'un accès de secours (`DJANGO_ADMIN_PATH`), protégé par OTP.
