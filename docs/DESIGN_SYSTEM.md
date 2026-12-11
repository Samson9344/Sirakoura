# Système de design « Carnet »

Direction visuelle validée le 11/12/2026. Fichiers : `static/css/tokens.css`, `base.css`,
`components.css`, polices auto-hébergées dans `static/fonts/`.

## Couleurs

| Jeton | Valeur | Usage |
|---|---|---|
| `--c-paper` | #F6F1E7 | Fond |
| `--c-ink` | #173A2E | Texte fort, boutons principaux, navigation de gestion |
| `--c-terracotta` | #B4532A | Accent, focus, onglet actif |
| sable | #E7DCC6 | Surfaces secondaires |
| graphite / ardoise | #3E4640 / #5B6159 | Texte courant / secondaire |

Catégories du calendrier (toujours avec une icône, jamais la couleur seule) : candidatures
#B3261E, examens #6B3FA0, résultats #2A7449, inscriptions #C99A06.

## Typographie

Fraunces (titres, monogramme) et Inter (texte), en woff2 local, aucun appel à un CDN.

## Logo

Monogramme « SK » italique dans un sceau, souligné d'un tracé terracotta terminé par un point
d'étape (`templates/partials/logo.html`).

## Composants

Boutons (`btn--primary|secondary|ghost|danger`), champs (`field`, erreurs, aide), badges d'état
(`ok|warn|err|mute|outline|expired|open|upcoming|historic`), cartes, panneaux, états vides,
messages, tableaux, onglets, mise en page d'authentification et de gestion, icônes en sprite SVG
(`static/icons/sprite.svg`).

## Composants du lot C

Puce d'événement (`chip cat--*`, états expiré et sélectionné), grille du calendrier, agenda mobile,
panneau d'événement, carte d'opportunité (atténuée si clôturée ou historique), pastille de filtre
retirable, ligne de temps de la fiche, badges de provenance (`partials/prov_badge.html`), extrait
justificatif, badges de publication côté gestion.

## Accessibilité

Lien d'évitement, focus visible terracotta, cibles d'au moins 44 px, `aria-current` sur la
navigation, libellés reliés aux champs et à leur aide.
