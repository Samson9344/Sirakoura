"""Narration et sous-titres à partir de src/timeline.json et src/narration.json.

Usage : python3 voice.py <racine_projet> <modele_piper.onnx>
Produit : audio/phrases/*.wav, audio/narration.wav (piste complète calée sur la timeline),
          build/sous-titres.srt, build/sous-titres.vtt, build/sous-titres-h.ass, build/sous-titres-v.ass
"""
import json
import os
import re
import subprocess
import sys

root, model = sys.argv[1], sys.argv[2]
tl = json.load(open(os.path.join(root, "src/timeline.json")))
narr = json.load(open(os.path.join(root, "src/narration.json")))
os.makedirs(os.path.join(root, "audio/phrases"), exist_ok=True)
os.makedirs(os.path.join(root, "build"), exist_ok=True)
GAP = 0.3


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout)


def chunks(sentence, limit=78):
    """Coupe une phrase longue aux virgules / deux-points pour des sous-titres lisibles."""
    if len(sentence) <= limit:
        return [sentence]
    parts = re.split(r"(?<=[,:;])\s+", sentence)
    out, cur = [], ""
    for p in parts:
        if cur and len(cur) + 1 + len(p) > limit:
            out.append(cur)
            cur = p
        else:
            cur = f"{cur} {p}".strip()
    if cur:
        out.append(cur)
    return out


def two_lines(text, width=42):
    if len(text) <= width:
        return [text]
    words = text.split()
    best, best_diff = None, 1e9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        diff = abs(len(a) - len(b))
        if diff < best_diff:
            best, best_diff = [a, b], diff
    return best


cues = []
placements = []
for scene in tl["scenes"]:
    t = scene["voice_at"]
    for i, sentence in enumerate(narr[scene["id"]]):
        wav = os.path.join(root, f"audio/phrases/{scene['id']}-{i + 1}.wav")
        subprocess.run(
            ["python3", "-m", "piper", "-m", model, "--sentence-silence", "0.2", "-f", wav],
            input=sentence.encode(), capture_output=True, check=True,
        )
        d = duration(wav)
        placements.append((t, wav))
        parts = chunks(sentence)
        total = sum(len(p) for p in parts)
        ct = t
        for p in parts:
            pd = d * len(p) / total
            cues.append((ct, ct + pd, p))
            ct += pd
        t += d + GAP
    if t > scene["end"] + 0.05:
        print(f"ATTENTION {scene['id']} : la voix finit à {t:.2f}s après la fin de séquence {scene['end']}s")
    print(f"{scene['id']}: voix {scene['voice_at']:.2f} → {t - GAP:.2f} (séquence {scene['start']}–{scene['end']})")

# piste complète
inputs, filters = [], []
for k, (start, wav) in enumerate(placements):
    inputs += ["-i", wav]
    ms = int(start * 1000)
    filters.append(f"[{k}:a]aresample=44100,adelay={ms}|{ms}[a{k}]")
mix = "".join(f"[a{k}]" for k in range(len(placements)))
filters.append(f"{mix}amix=inputs={len(placements)}:normalize=0,apad,atrim=0:{tl['duration']}[out]")
subprocess.run(
    ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]",
     "-ac", "2", os.path.join(root, "audio/narration.wav")],
    check=True,
)


def ts(sec, sep):
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s % 1) * 1000)) % 1000:03d}"


with open(os.path.join(root, "build/sous-titres.srt"), "w") as f:
    for i, (a, b, txt) in enumerate(cues, 1):
        f.write(f"{i}\n{ts(a, ',')} --> {ts(b, ',')}\n" + "\n".join(two_lines(txt)) + "\n\n")
with open(os.path.join(root, "build/sous-titres.vtt"), "w") as f:
    f.write("WEBVTT\n\n")
    for a, b, txt in cues:
        f.write(f"{ts(a, '.')} --> {ts(b, '.')}\n" + "\n".join(two_lines(txt)) + "\n\n")


def ass(path, w, h, size, margin_v, width_chars):
    def at(sec):
        cs = int(round(sec * 100))
        return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

    with open(path, "w") as f:
        f.write(
            "[Script Info]\nScriptType: v4.00+\n"
            f"PlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
            "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
            "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            # texte papier (#F6F1E7) sur boîte encre (#173A2E) ; couleurs ASS en &HAABBGGRR
            f"Style: Sous,Inter,{size},&H00E7F1F6,&H00E7F1F6,&H202E3A17,&H202E3A17,0,0,0,0,100,100,0,0,3,"
            f"{int(size * 0.32)},0,2,60,60,{margin_v},1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )
        for a, b, txt in cues:
            f.write(f"Dialogue: 0,{at(a)},{at(b)},Sous,,0,0,0,,{'\\N'.join(two_lines(txt, width_chars))}\n")


ass(os.path.join(root, "build/sous-titres-h.ass"), 1920, 1080, 40, 46, 48)
ass(os.path.join(root, "build/sous-titres-v.ass"), 1080, 1920, 44, 400, 32)
print(f"{len(cues)} sous-titres")
