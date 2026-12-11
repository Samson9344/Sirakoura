# Décisions d'architecture

Chaque décision indique si elle a été validée par Minara ou prise par défaut en pilote automatique.

| # | Décision | Statut |
|---|---|---|
| 1 | Stack A : Django + PostgreSQL + Procrastinate + HTMX/Alpine | Validée (11/12/2026) |
| 2 | Direction visuelle A « Carnet » | Validée (11/12/2026) |
| 3 | CSS écrit à la main, sans Tailwind ni étape de build front | Par défaut |
| 4 | Aucun e-mail envoyé : l'équipe copie le lien d'activation et le transmet elle-même | Par défaut, conforme au cahier (pas d'intégration Gmail/Outlook) |
| 5 | Liens d'activation : jeton aléatoire 256 bits, seul le SHA-256 est stocké, 72 h, usage unique, un nouveau lien invalide les précédents | Par défaut |
| 6 | Double authentification TOTP obligatoire pour toute l'équipe sur `/gestion/` | Par défaut |
| 7 | Verrouillage après 5 échecs pendant 15 min (email + IP), via django-axes | Par défaut |
| 8 | Argon2 pour les mots de passe, 10 caractères minimum | Par défaut |
| 9 | Fuseau `Africa/Casablanca`, interface en français | Par défaut |
| 10 | Dépôt dédié `sirakoura`, isolé des autres applications Minara | Par défaut, confirmé par SK |
| 11 | File de tâches dans PostgreSQL (pas de Redis) pour tenir sur une petite instance ARM | Validée avec la stack |
| 12 | Le lien émis est gardé en session le temps d'un affichage, puis retiré | Par défaut |
