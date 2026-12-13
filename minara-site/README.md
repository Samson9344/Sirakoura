# Site institutionnel de Minara Digital

Site statique écrit à la main (HTML + CSS, quelques lignes de JavaScript pour le menu mobile).
Aucun framework, aucune étape de construction : le dossier se sert tel quel.

Source du contenu : **plateforme de marque Minara Digital v1.0**. Rien n'y est affirmé
qui n'y figure pas.

## Fichiers

- `index.html` — les sept sections : Accueil, À propos, Mission et vision,
  Domaines d'activité (avec les publics), Produits et initiatives, Actualités et ressources, Contact.
- `assets/site.css` — styles, thème clair et sombre (suivant le système).
- `assets/fonts/` — Manrope (SIL Open Font License), hébergée localement : aucun appel à Google Fonts.

## Aperçu local

Ouvrir `index.html` dans un navigateur, ou :

    python3 -m http.server 8080 --directory minara-site

## Ce qui reste à définir (marqué dans le code par « À REMPLIR » ou « à définir »)

| Élément | Où | État |
| --- | --- | --- |
| Logo officiel | `index.html`, bloc `logo-slot` de l'en-tête | Emplacement réservé, aucun logo inventé |
| Références colorimétriques | `assets/site.css`, variables `--cobalt`, `--nuit`, `--casse`, `--ardoise` | Valeurs provisoires dans la direction de la plateforme |
| Accent secondaire | — | À définir (non utilisé) |
| Typographies définitives | `assets/site.css`, `@font-face` | Manrope provisoire |
| Adresse du site | `<head>` (canonical, og:url) | À définir |
| Lien vers Sirakoura | section Produits, `span.pending` | « Lien bientôt disponible » |
| Liens WhatsApp communauté / TikTok | section Actualités | Noms seuls, sans lien |
| Actualités | section Actualités | Modèle commenté prêt à copier |

## Mise en ligne à côté de Sirakoura

Le dossier se sert comme fichiers statiques. Avec le Caddy de Sirakoura (`deploy/`),
il suffit d'un bloc de site supplémentaire, par exemple :

    minara.example {
        root * /srv/minara-site
        file_server
        encode zstd gzip
    }

(le domaine est à définir).
