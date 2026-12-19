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

## Mise en ligne : GitHub Pages

Le site est publié par le workflow `.github/workflows/minara-site.yml` : il est construit à chaque
pull request qui touche `minara-site/`, et publié sur GitHub Pages à chaque fusion dans `main`.
Hébergement gratuit, HTTPS compris, indépendant du serveur de Sirakoura.

Activation, une seule fois : dépôt › **Settings › Pages › Build and deployment › Source : GitHub Actions**,
puis relancer le workflow « Site Minara » (onglet Actions › Run workflow) ou fusionner une modification.

Adresse provisoire : `https://samson9344.github.io/Sirakoura/` (les chemins relatifs du build
fonctionnent dans ce sous-dossier). Le build s'ouvre toujours aussi en double-clic, sans serveur.

### Brancher le domaine, une fois choisi

1. Créer `public/CNAME` contenant le domaine seul (exemple : `minara.me`).
2. Renseigner `site` dans `astro.config.mjs` avec `https://` + ce domaine.
3. Chez le fournisseur DNS : pour le domaine nu, quatre enregistrements A vers
   185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153 ; pour `www`, un CNAME vers
   `samson9344.github.io`.
4. Settings › Pages : saisir le domaine, attendre la vérification, cocher **Enforce HTTPS**.
5. Conseillé : vérifier le domaine dans les réglages Pages du compte GitHub, pour qu'il ne puisse
   pas être repris par un autre dépôt.
