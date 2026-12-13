# Vidéos de présentation Sirakoura

Deux vidéos de 88 s tirées d'une seule composition :

| Fichier | Format | Audio |
|---|---|---|
| `sirakoura-silencieuse-horizontal-1920x1080.mp4` | 16:9 | aucune piste audio, textes intégrés |
| `sirakoura-silencieuse-vertical-1080x1920.mp4` | 9:16 | aucune piste audio, textes intégrés |
| `sirakoura-narree-horizontal-1920x1080.mp4` | 16:9 | narration + musique + sous-titres incrustés |
| `sirakoura-narree-vertical-1080x1920.mp4` | 9:16 | narration + musique + sous-titres incrustés |
| `sous-titres.srt`, `sous-titres.vtt` | | sous-titres séparés de la narration |

Storyboard validé par SK le 13/12/2026 : https://claude.ai/artifact/4jY3o4a3moKoGseKXeQ6CH

## Écarts par rapport au storyboard

- 88 s au lieu de 85 : S2 passe à 8 s (la phrase de narration est plus longue) et la clôture S10 à 9 s pour
  afficher l'e-mail et le WhatsApp de Minara.
- Version verticale : même minutage que l'horizontale (une seule piste de narration pour les deux). En S9,
  au lieu de fusionner avec S8, c'est l'écran ordinateur qui entre dans le cadre à côté du téléphone.
- Pas de passage au mois suivant en S4 ; en S5 la démonstration utilise le filtre Ville (Casablanca).

## Règle d'exactitude

Les images montrent les **données de démonstration** de l'app (établissements fictifs). La mention
« Images de démonstration · données fictives » reste à l'écran pendant toutes les images de l'app, en plus
du bandeau de l'app elle-même. Les campagnes réelles 2026-2027 étant closes, rien de réel n'est présenté
comme ouvert. Quand les fiches 2027-2028 seront publiées, relancer `scripts/build.sh` sur l'app réelle et
retirer la mention dans `src/timeline.json` (`"mention"`) puis dans `src/composition.html`.

## Organisation

```
src/timeline.json      la composition : durées des séquences, textes à l'écran, départs de la voix, contact
src/narration.json     texte de la narration, phrase par phrase, par séquence
src/composition.html   la mise en scène (animations, caméra, surlignages, curseur) ; ?f=h ou ?f=v
src/fonts/             Fraunces et Inter (licence SIL OFL, reprises de l'app)
scripts/capture.js     captures de l'app avec Playwright (ordinateur 1920×1080 @2x, mobile 390 px @2,77x)
scripts/voice.py       narration Piper + piste calée + sous-titres SRT, VTT et ASS
scripts/music.py       nappe musicale originale générée par calcul
scripts/render.js      rendu image par image (30 i/s) envoyé à ffmpeg ; --stills pour des images de contrôle
scripts/export.sh      mixage (−16 LUFS), incrustation des sous-titres, 4 MP4 finaux
scripts/build.sh       toute la chaîne
```

Pour changer un texte ou une durée : modifier `src/timeline.json` ou `src/narration.json`, puis relancer
`scripts/build.sh` (environ 6 minutes sur 4 cœurs). Pour regarder une image précise sans tout rendre :
`node scripts/render.js h --stills /tmp/controle 24 47.5` avec un serveur `python3 -m http.server 8765`
lancé à la racine de ce dossier.

## Préparer l'app pour les captures

```
uv run python manage.py migrate
SIRAKOURA_DEMO_MODE=true uv run python manage.py load_demo
uv run python manage.py shell < docs/video/scripts/compte-demo.py   # compte étudiant fictif « Amina »
uv run python manage.py runserver 0.0.0.0:9000
```

Les dates de démonstration sont relatives au jour de la capture : refaire les captures un autre jour
change les dates affichées, pas la mise en scène (les positions sont relues dans `captures/rects.json`).

## Sources audio et licences

- Voix : synthèse Piper (logiciel libre), voix `fr-siwis-medium` entraînée sur le corpus SIWIS
  (CC BY 4.0, Université d'Édimbourg). Mention à garder dans la description de la vidéo :
  « Voix de synthèse Piper, modèle SIWIS (CC BY 4.0) ».
- Musique : composée par calcul dans `scripts/music.py`, sans échantillon ni source tierce.
- Polices : Fraunces et Inter, SIL Open Font License.

## Contrôle qualité fait

- Les 4 MP4 se lisent en entier (décodage ffmpeg sans erreur), 2 640 images à 30 i/s, 88,0 s.
- Résolutions vérifiées : 1920×1080 et 1080×1920 ; versions silencieuses sans aucune piste audio.
- Volume de la version narrée : −16,4 LUFS intégrés (norme des réseaux sociaux).
- Sous-titres et voix calculés à partir des mêmes durées de phrases : synchrones par construction
  (à 0,1 s près pour les phrases découpées en deux sous-titres).
- Textes à l'écran relus contre l'app (filtres, sources, personnalisation, mention « pas un avis
  d'éligibilité ») ; aucune promesse d'inscription libre, les comptes étant créés par Minara.
- Lisibilité mobile : titres de 64 px et sous-titres de 44 px sur 1080 px de large en vertical.
- Défaut de l'app repéré pendant les captures : sur mobile, la page Mon espace › Profil déborde en
  largeur (456 px pour 390 px d'écran) à cause des onglets ; visible en S7 de la version verticale
  (« Mon espace » coupé dans la barre du bas).
