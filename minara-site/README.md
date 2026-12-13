# Site institutionnel de Minara Digital

Site **Astro** (sortie 100 % statique) : composants, contenu séparé de la mise en page,
un peu de TypeScript pour l'interactivité. Le résultat (`dist/`) se sert comme de simples fichiers.

Source du contenu : **plateforme de marque Minara Digital v1.0**. Rien n'y est affirmé qui n'y figure pas.

## Commandes

    npm install
    npm run dev       # http://localhost:4321, rechargement à chaud
    npm run build     # génère dist/
    npm run preview   # sert dist/

Node 22.12 ou plus récent.

## Où modifier quoi

- `src/data/minara.ts` : **tout le texte** (piliers, valeurs, pôles, publics, canaux, contact, lien Sirakoura).
- `src/pages/index.astro` : les sections de la page et leurs scripts.
- `src/components/Hero.astro` : l'illustration animée « Une idée → des possibilités ».
- `src/components/Header.astro` : en-tête, menu mobile, emplacement du logo.
- `src/styles/global.css` : couleurs, typographies, mise en page.

## Interactivité

- Héros : branches qui se dessinent, particules, halo qui suit la souris ; un clic sur un domaine ouvre le pôle correspondant.
- À propos : diagramme Humain / Technologie au survol ou au toucher.
- Mission et vision : onglets (Mission, Vision, Raison d'être, Promesse).
- Valeurs : tuiles dépliables.
- Domaines : onglets des quatre pôles (flèches du clavier), bascule Personnes / Organisations.
- Sirakoura : carte qui suit le pointeur.
- Contact : bouton « Copier » l'adresse, lien WhatsApp.
- Tout est désactivé sous « réduire les animations » ; le contenu reste lisible sans JavaScript.

## Ce qui reste à définir

| Élément | Où | État |
| --- | --- | --- |
| Logo officiel | `Header.astro`, `logo-slot` | Emplacement réservé |
| Couleurs exactes | `global.css`, `:root` | Provisoires |
| Accent secondaire | `--accent` | Orange corail **proposé**, à valider |
| Typographies | `Base.astro` (Sora + Manrope) | Provisoires |
| Adresse du site | `astro.config.mjs` (`site`), `Base.astro` | À définir |
| Lien Sirakoura | `sirakouraUrl` dans `minara.ts` | Vide = « Lien bientôt disponible » |
| Liens WhatsApp communauté / TikTok | `canaux` dans `minara.ts` | Vides |

## Mise en ligne à côté de Sirakoura

Copier `dist/` sur le serveur, puis un bloc dans le Caddyfile de Sirakoura (`deploy/`) :

    minara.example {
        root * /srv/minara-site
        file_server
        encode zstd gzip
    }

(le domaine est à définir).
