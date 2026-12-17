"""Final mix pass over game/assets/music (2026-12-15):

1. Claude's tracks (rendered by build_music/drafts with a wider stereo) are narrowed to the width of
   the rest of the soundtrack.
2. Tracks that are mostly deep bass get the lowest bass trimmed (a phone or handheld speaker can't
   play it, and it made the melody quieter after levelling).
3. Every track is levelled by how loud it SOUNDS (a K-weighting like broadcast loudness meters:
   deep bass counts less, presence counts more), not by raw energy.

Loops are filtered circularly, so the seam stays seamless; an intro is filtered together with the
loop it leads into, so the join is untouched too.

    python tools/music/master_mix.py     # ONCE, on freshly installed files: it narrows and trims what it finds
"""
import json
import os

import numpy as np
import soundfile as sf

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                     "game", "assets", "music")
CLAUDE = {"victory", "defeat", "medal", "booster", "duel_start", "rangers", "postgame_tournament",
          "old_temple", "malinda_school", "airport", "ishihara", "island", "retro_duel", "minigame",
          "bash_sting"}
BASSY = {"mirror_room", "mason_reveal", "mirror_duel", "credits", "menu", "jay_goodbye"}
SIDE = 0.45          # 0.18 -> about 0.08, the width of the rest
TARGET = None        # filled in: the average perceived loudness of the soundtrack


def k_weight(f):
    """Power weighting: a gentle high-pass under ~60 Hz and +4 dB above ~1.5 kHz."""
    hp = (f / 60.0) ** 4 / (1 + (f / 60.0) ** 4)
    shelf = 10 ** (4 / 10 * (f ** 2 / (f ** 2 + 1500.0 ** 2)))
    return hp * shelf


def bass_trim(f):
    """Amplitude gain: about -7 dB at 40 Hz, -3 dB at 80 Hz, nothing above ~200 Hz."""
    return 0.45 + 0.55 * (f ** 2 / (f ** 2 + 90.0 ** 2))


def filt(x, sr, gain_fn, circular):
    n = len(x) if circular else int(2 ** np.ceil(np.log2(len(x) * 2)))
    X = np.fft.rfft(x, n=n, axis=0)
    f = np.fft.rfftfreq(n, 1 / sr)
    y = np.fft.irfft(X * gain_fn(f)[:, None], n=n, axis=0)
    return y[:len(x)]


def loudness(x, sr):
    X = np.abs(np.fft.rfft(x.mean(1))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / sr)
    return 10 * np.log10((X * k_weight(f)).sum() / len(x) ** 2 + 1e-20)


def write(path, a, sr):
    with sf.SoundFile(path, "w", sr, a.shape[1], format="OGG", subtype="VORBIS") as fo:
        for i in range(0, len(a), 8192):
            fo.write(a[i:i + 8192])


def main():
    L = json.load(open(os.path.join(MUSIC, "lengths.json")))
    tracks = {}
    for name in L:
        loop, sr = sf.read(os.path.join(MUSIC, name + ".ogg"))
        ip = os.path.join(MUSIC, name + "_intro.ogg")
        intro = sf.read(ip)[0] if os.path.exists(ip) else None
        if name in CLAUDE:
            for part in [p for p in (loop, intro) if p is not None]:
                mid, side = part.mean(1), (part[:, 0] - part[:, 1]) / 2 * SIDE
                part[:, 0], part[:, 1] = mid + side, mid - side
        if name in BASSY:
            circ = L[name]["loop"]
            new_loop = filt(loop, sr, bass_trim, circ)
            if intro is not None:   # the intro with its loop behind it, so the join matches
                both = filt(np.concatenate([intro, loop]), sr, bass_trim, False)
                intro = both[:len(intro)]
            loop = new_loop
        tracks[name] = (loop, intro, sr)
    louds = {n: loudness(np.concatenate([t[1], t[0]]) if t[1] is not None else t[0], t[2])
             for n, t in tracks.items()}
    target = float(np.median([v for n, v in louds.items() if L[n]["loop"]]))
    for name, (loop, intro, sr) in tracks.items():
        g = 10 ** ((target - louds[name]) / 20)
        allx = loop if intro is None else np.concatenate([intro, loop])
        g = min(g, 0.95 / np.abs(allx).max())
        write(os.path.join(MUSIC, name + ".ogg"), loop * g, sr)
        if intro is not None:
            write(os.path.join(MUSIC, name + "_intro.ogg"), intro * g, sr)
        L[name]["length"] = len(loop) / sr
        if intro is not None:
            L[name]["intro"] = len(intro) / sr
        print("%-20s %+5.1f dB" % (name, 20 * np.log10(g)))
    json.dump(L, open(os.path.join(MUSIC, "lengths.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
