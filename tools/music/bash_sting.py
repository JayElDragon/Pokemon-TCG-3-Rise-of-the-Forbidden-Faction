"""The cartoon sting when Jay shoulder-bashes Brendan off the credits screen (original):
a slide whistle as he flies off, a far-off twinkle where he lands, then a cheeky staccato
"ta-da-da-dum!" before Jay's goodbye theme starts.

    python tools/music/bash_sting.py      # writes game/assets/music/bash_sting.ogg
"""
import json
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sfx as X  # noqa: E402

MUSIC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "game", "assets", "music")


def make():
    f = X.Fx(4.2)
    # slide whistle: up and away, wobbling
    f.put(0.02, X.note("C5", 0.85, duty=0.5, vol=11, per=0, slide=("C7", 0.8), vib=(9, 0.35)), 0.8)
    # the twinkle far away
    for i, n in enumerate(("E7", "B7", "E8")):
        f.put(0.95 + i * 0.05, X.note(n, 0.18, duty=0.125, vol=9, per=X.FRAME * 1.2), 0.45)
    # cheeky staccato riff, 150 BPM sixteenths, C with a flat seventh
    step = 60 / 150 / 4
    riff = ["G4", None, "G4", "A#4", None, "C5", None, "G4", "F4", None, "D#4", "F4", "G4"]
    t0 = 1.35
    for i, n in enumerate(riff):
        if n:
            f.put(t0 + i * step, X.note(n, step * 0.7, duty=0.25, vol=12, per=X.FRAME * 0.5), 0.8)
            f.put(t0 + i * step, X.wave_note(n.replace("4", "2").replace("5", "3"), step * 0.6), 0.5)
        if i % 4 == 0:
            f.put(t0 + i * step, X.noise(0.05, 5000, 1500, vol=12, per=X.FRAME * 0.8), 0.6)
    end = t0 + len(riff) * step + step
    # "ta-daa!": a short pickup and a held chord with a boing in the bass
    f.put(end - step, X.note("B4", step * 0.7, duty=0.25, vol=12), 0.8)
    for n in ("C5", "E5", "G5"):
        f.put(end, X.note(n, 1.0, duty=0.5, vol=12, per=X.FRAME * 3), 0.45)
    f.put(end, X.wave_note("C2", 0.5, slide=("C3", 0.08)), 0.8)
    f.put(end, X.noise(0.12, 9000, 3000, vol=13, per=X.FRAME), 0.7)
    return f.done(-3)


if __name__ == "__main__":
    x = make()
    sr = X.SR
    out = os.path.join(MUSIC, "bash_sting.ogg")
    st = np.stack([x, x], 1) * 0.55
    with sf.SoundFile(out, "w", sr, 2, format="OGG", subtype="VORBIS") as fo:
        for i in range(0, len(st), 8192):
            fo.write(st[i:i + 8192])
    p = os.path.join(MUSIC, "lengths.json")
    L = json.load(open(p))
    L["bash_sting"] = {"length": len(x) / sr, "loop": False}
    json.dump(L, open(p, "w"), indent=1)
    print("bash_sting.ogg %.1f s" % (len(x) / sr))
