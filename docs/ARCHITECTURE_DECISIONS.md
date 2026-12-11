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
| 13 | Panneau d'événement rendu côté serveur (`?evenement=`), sans JavaScript requis ; HTMX viendra seulement si un besoin d'interactivité le justifie | Par défaut |
| 14 | Mobile : agenda par jour à la place de la grille, navigation principale en barre basse | Par défaut |
| 15 | Service worker sans cache des pages : jamais d'échéance périmée affichée hors ligne | Par défaut, conforme au cahier |
| 16 | Niveaux acceptés stockés en liste d'entiers (JSON) ; diplômes et spécialités en relations vers des référentiels administrables | Par défaut |
| 17 | Un intervalle de dates n'est montré qu'à ses extrémités dans la grille, pour ne pas la saturer | Par défaut |
| 18 | Pertinence par règles explicites, sans IA : une préférence n'atténue jamais, un critère inconnu reste neutre | Par défaut, conforme au cahier |
| 19 | Suppression de compte : demande de l'étudiant, exécution par un administrateur ; les retours sont conservés sans auteur | Par défaut |
| 20 | Retirer une source fait repasser les champs qu'elle justifiait en « à vérifier » | Par défaut |
| 21 | Veille éteinte par défaut ; adaptateurs factices en local ; appel facturable soumis à trois verrous (clé, variable d'environnement, option admin) et à un quota quotidien | Par défaut, conforme au cahier |
| 22 | Toute information détectée par la veille passe par une proposition validée par un humain ; aucune écriture directe dans le catalogue | Par défaut, conforme au cahier |
| 23 | Recul exponentiel après échec (plafonné à 48 h), refroidissement après N échecs consécutifs | Par défaut |
| 24 | Le contrôle de rôle passe avant le contrôle de méthode HTTP : une personne non autorisée reçoit 403, jamais 405 | Par défaut |
| 25 | États « passé », « atténué », « clos » rendus par la couleur et le style (barré, pointillés), jamais par l'opacité, pour garder un contraste AA | Par défaut |
| 26 | Production : Caddy en frontal (TLS automatique), conteneurs en lecture seule sans capacités, sauvegardes pg_dump locales avec rotation | Préparé, non exécuté |
| 27 | Données réelles importées « en vérification », dates « à vérifier » avec extrait de l'avis ; publication par un humain uniquement | Par défaut, conforme au cahier |
| 28 | Sites agrégateurs (orientation, emploi public…) : pistes de découverte seulement, jamais une source | Par défaut |
| 29 | Campagnes de démonstration distinctes des campagnes réelles (`Campaign.is_demo`), pour qu'elles puissent partager une année | Par défaut |
| 30 | Veille réelle gratuite : lecteur HTTP respectueux de `robots.txt` et analyse locale par règles (dates en français, pages et PDF via pypdf) ; chaque date reste une proposition avec extrait | Demandé par Minara (11/12/2026) |
| 31 | `robots.txt` absent (4xx) : lecture permise ; 401/403, 5xx ou injoignable : lecture refusée et comptée comme un échec | Par défaut |
| 32 | Mise en ligne préparée en scripts idempotents (`setup-server.sh`, `make-prod-env.sh`) et répétée à l'identique en local (`rehearse.sh`) avant tout compte cloud | Demandé par Minara (11/12/2026) |
| 33 | Préchargement HSTS non activé (quasi irréversible) : avertissement W021 neutralisé, à revoir avec le domaine définitif | Par défaut, à décider par Minara |
