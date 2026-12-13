#!/usr/bin/env bash
# Assemble les 4 MP4 finaux à partir des rendus visuels (build/visuel-*.mp4),
# de la narration (audio/narration.wav), de la musique (audio/musique.wav) et des sous-titres ASS.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p exports
# Mixage : voix + musique discrète (−22 dB environ), normalisé à −16 LUFS (réseaux sociaux)
ffmpeg -v error -y -i audio/narration.wav -i audio/musique.wav -filter_complex \
  "[1:a]volume=0.09[m];[0:a][m]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]" \
  -map "[a]" -ac 2 build/mix.wav
for f in h v; do
  name=$([ $f = h ] && echo horizontal-1920x1080 || echo vertical-1080x1920)
  # A. silencieuse : aucune piste audio
  ffmpeg -v error -y -i build/visuel-$f.mp4 -c:v copy -an -movflags +faststart "exports/sirakoura-silencieuse-$name.mp4"
  # B. narrée : même image + sous-titres incrustés + voix et musique
  ffmpeg -v error -y -i build/visuel-$f.mp4 -i build/mix.wav \
    -vf "subtitles=build/sous-titres-$f.ass:fontsdir=src/fonts" \
    -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart \
    "exports/sirakoura-narree-$name.mp4"
done
cp build/sous-titres.srt build/sous-titres.vtt exports/
ls -la exports
