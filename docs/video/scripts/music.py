"""Nappe musicale originale, générée par calcul (aucune source tierce, aucun droit à céder).

Usage : python3 music.py <durée_s> <sortie.wav>
Accords doux (Ré majeur 9 / Si mineur 7 / Sol majeur 7 / La sus4), attaque lente, filtre passe-bas.
"""
import sys
import wave

import numpy as np

SR = 44100
dur = float(sys.argv[1])
out = sys.argv[2]
n = int(SR * dur)
t = np.arange(n) / SR


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


chords = [
    [50, 57, 62, 66, 69, 76],  # Dmaj9
    [47, 54, 62, 66, 69, 74],  # Bm7
    [43, 55, 59, 62, 66, 71],  # Gmaj7
    [45, 57, 62, 64, 69, 74],  # Asus4
]
chord_len = 5.5
audio = np.zeros(n)
rng = np.random.default_rng(7)
k = 0
start = 0.0
while start < dur:
    a = int(start * SR)
    length = int((chord_len + 2.5) * SR)
    b = min(n, a + length)
    seg_t = np.arange(b - a) / SR
    env = np.minimum(1, seg_t / 1.8) * np.minimum(1, np.maximum(0, (chord_len + 2.5 - seg_t) / 2.5))
    for i, m in enumerate(chords[k % len(chords)]):
        f = hz(m)
        ph = rng.uniform(0, 2 * np.pi)
        vib = 1 + 0.0015 * np.sin(2 * np.pi * 0.2 * seg_t + i)
        tone = np.sin(2 * np.pi * f * vib * seg_t + ph) + 0.18 * np.sin(4 * np.pi * f * seg_t + ph)
        gain = 0.5 if i == 0 else 0.22
        audio[a:b] += gain * tone * env
    start += chord_len
    k += 1

# passe-bas à un pôle (adoucit les aigus)
alpha = 0.08
y = np.empty_like(audio)
acc = 0.0
for i in range(n):
    acc += alpha * (audio[i] - acc)
    y[i] = acc

fade = int(3 * SR)
y[:fade] *= np.linspace(0, 1, fade)
y[-fade:] *= np.linspace(1, 0, fade)
y = y / np.max(np.abs(y)) * 0.6
stereo = np.stack([y, np.roll(y, int(0.012 * SR))], axis=1)
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((stereo * 32767).astype(np.int16).tobytes())
