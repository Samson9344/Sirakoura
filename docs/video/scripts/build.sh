#!/usr/bin/env bash
# Chaîne complète : captures → narration/sous-titres → musique → rendu image par image → exports.
# Prérequis : l'app Sirakoura qui tourne (données de démo chargées, compte étudiant de démonstration),
# Node + Playwright (Chromium), ffmpeg avec libass, Python 3 + numpy, piper-tts et la voix fr-siwis-medium.
# Usage : scripts/build.sh [URL_APP] [MODELE_VOIX]
set -euo pipefail
cd "$(dirname "$0")/.."
APP=${1:-http://localhost:9000}
VOICE=${2:-$HOME/tools/voice/fr-siwis-medium.onnx}
mkdir -p build audio exports

echo "1/5 Captures de l'app ($APP)"
rm -rf captures && node scripts/capture.js "$APP" captures

echo "2/5 Narration et sous-titres"
python3 scripts/voice.py . "$VOICE"

echo "3/5 Musique originale"
python3 scripts/music.py "$(python3 -c 'import json;print(json.load(open("src/timeline.json"))["duration"])')" audio/musique.wav

echo "4/5 Rendu des images (horizontal et vertical en parallèle)"
python3 -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1 &
SRV=$!
trap 'kill $SRV' EXIT
sleep 1
node scripts/render.js h build/visuel-h.mp4 &
RH=$!
node scripts/render.js v build/visuel-v.mp4
wait $RH

echo "5/5 Exports"
scripts/export.sh
