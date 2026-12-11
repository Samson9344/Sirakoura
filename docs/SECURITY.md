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
