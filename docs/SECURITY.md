# Sécurité

## Secrets

- Aucun secret dans le dépôt : `.env` est ignoré, `.env.example` ne contient que des valeurs fictives.
- `DJANGO_SECRET_KEY` n'a pas de valeur par défaut hors tests.
- Les journaux JSON passent par `RedactSecretsFilter` et `JsonFormatter`, qui masquent clés `sk-…`,
  jetons `Bearer`, et toute valeur `api_key=`, `token=`, `secret=`, `password=`.
- Les échecs de connexion ne journalisent que le domaine de l'adresse.

## Comptes

- Pas d'inscription publique : l'équipe crée les comptes.
- Nouveau compte sans mot de passe utilisable ; activation par lien unique haché (voir ADR 5).
- Un compte suspendu ou désactivé est déconnecté à la requête suivante.
- Un membre ne peut pas modifier l'état de son propre compte ; un éditeur ne voit ni ne gère l'équipe.

## Espace de gestion

- Connexion, puis rôle d'équipe, puis code TOTP vérifié, sinon redirection vers la configuration.
- Le paramètre `next` après vérification est limité au même hôte (pas de redirection ouverte).
- Chaque action sensible crée un `AuditEvent`.

## En-têtes

CSP `default-src 'self'` (aucun script en ligne), `X-Content-Type-Options`, `Referrer-Policy`,
`Permissions-Policy`, `Cross-Origin-Opener-Policy`. En production : HTTPS forcé, cookies
`Secure`, HSTS (préchargement non activé tant que le domaine n'est pas définitif).

## Fournisseurs externes

Aucun appel réel facturable sans clé **et** autorisation explicite de Minara. Sans clé, les
adaptateurs factices sont utilisés.

## Signaler un problème

Contactez l'équipe Minara directement ; ne publiez pas de détail dans un ticket public.

## Matrice des permissions (lot F)

`tests/test_permissions.py` lit toutes les routes de `/gestion/` et de l'espace étudiant dans le routeur, puis vérifie chaque profil. Un anonyme est renvoyé vers la connexion. Un étudiant reçoit 403. Un membre de l'équipe sans TOTP vérifié est renvoyé vers la double authentification. Un membre de l'équipe sans rôle reçoit 403. Un éditeur reçoit 403 sur les routes réservées aux administrateurs, et n'est refusé nulle part ailleurs. Une nouvelle route est couverte d'office.
