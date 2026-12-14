# Site institutionnel de Minara

Site **Astro** (sortie 100 % statique) : composants, contenu séparé de la mise en page,
un peu de TypeScript pour l'interactivité. Le résultat (`dist/`) se sert comme de simples fichiers.

Source du contenu : **plateforme de marque v1.0**. Identité : **guide de style et d'identité visuelle Minara** (Bleu Cobalt #2857EC, Orange Accent #F06647, Crème #F3EFE6, Navy Profond #1C1E25, Plus Jakarta Sans).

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
- Contact : bouton « Copier » l'adresse, lien WhatsApp.
- Tout est désactivé sous « réduire les an## Logo

`public/logo/` : symbole M redessiné en SVG d'après l'image fournie, mot-symbole « Minara » en Plus Jakarta Sans Bold vectorisé (aucune police requise) :
`minara-logo.svg`, `minara-logo-signature.svg` (avec « Des idées aux possibilités. »), `minara-logo-centre.svg`, `minara-logo-blanc.svg` (fonds foncés), `minara-symbole.svg`, `minara-symbole-mono-blanc.svg`, `minara-icone-app.svg` (aussi favicon).

## Ce qui reste à définir

| Élément | Où | État |
| --- | --- | --- |
| Adresse du site | `astro.config.mjs` (`site`), `Base.astro` | À définir |
| Lien Sirakoura | `sirakouraUrl` dans `src/data/minara.ts` | Vide = « Lien bientôt disponible » |
| Liens WhatsApp communauté / TikTok | `canaux` dans `src/data/minara.ts` | Vides |

munauté / TikTok | `canaux` dans `minara.ts` | Vides |

## Mise en ligne à côté de Sirakoura

Le build utilise des chemins relatifs : `dist/index.html` s'ouvre aussi en double-clic, sans serveur.

Copier `dist/` sur le serveur, puis un bloc dans le Caddyfile de Sirakoura (`deploy/`) :

    minara.example {
        root * /srv/minara-site
        file_server
        encode zstd gzip
    }

(le domaine est à définir).
