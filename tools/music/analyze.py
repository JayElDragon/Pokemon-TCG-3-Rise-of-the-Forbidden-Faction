"""Measure a song without listening: stem balance, peaks, loudness over time and the loop seam.

    python tools/music/analyze.py duel
"""
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_music as BM  # noqa: E402
import gbsynth as G  # noqa: E402
from songs import SONGS  # noqa: E402


def db(x):
    return 20 * np.log10(max(x, 1e-9))


def stems(name):
    out = {}
    for part in ("lead", "p2", "bass", "drums"):
        r = BM.Renderer(SONGS[name])
        lead = r.lead_notes()
        for p in range(r.passes):
            off = p * r.length
            if part == "lead":
                for st, ln, m, fl in lead:
                    r.render_pulse(off, st, ln, m, r.song["lead"]["vol"], 0.5, r.song["lead"]["per"],
                                   r.song["lead"]["floor"], 0, 1.0)
            elif part == "p2":
                r.render_p2(off, lead)
            elif part == "bass":
                r.render_bass(off)
            else:
                r.render_drums(off)
        x = np.concatenate([r.mix.L, r.mix.R])
        out[part] = np.sqrt(np.mean(x ** 2))
    return out


def main(name):
    s = stems(name)
    ref = s["lead"]
    print("stem balance (dB vs lead):", ", ".join("%s %+.1f" % (k, db(v) - db(ref)) for k, v in s.items()))
    path = os.path.join(BM.OUT, name + ".ogg")
    x, sr = sf.read(path)
    m = x.mean(axis=1)
    print("length %.1f s  peak %.1f dBFS  rms %.1f dBFS" % (len(x) / sr, db(np.max(np.abs(x))), db(np.sqrt(np.mean(x ** 2)))))
    w = sr * 4
    seg = [db(np.sqrt(np.mean(m[i:i + w] ** 2))) for i in range(0, len(m) - w, w)]
    print("loudness every 4 s:", " ".join("%.0f" % v for v in seg))
    jump = np.abs(x[0] - x[-1]).max()
    d = np.abs(np.diff(x, axis=0)).mean()
    print("loop seam jump %.4f (typical sample step %.4f)" % (jump, d))
    spec = np.abs(np.fft.rfft(m[: sr * 20]))
    f = np.fft.rfftfreq(len(m[: sr * 20]), 1 / sr)
    bands = [(20, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 16000)]
    tot = (spec ** 2).sum()
    print("energy by band:", ", ".join("%d-%d %.0f%%" % (a, b, 100 * (spec[(f >= a) & (f < b)] ** 2).sum() / tot) for a, b in bands))


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print("==", n)
        main(n)
