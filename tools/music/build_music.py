"""Render songs.py to game/assets/music/<name>.ogg.

    python tools/music/build_music.py            # every song
    python tools/music/build_music.py duel lab   # just these
    python tools/music/build_music.py --check    # only check the scores

Looping songs are rendered twice in a row and the second pass is kept, so they loop without a seam.
"""
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gbsynth as G  # noqa: E402
from songs import SONGS  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "game", "assets", "music")

BASS_LO = 40   # E2: bass roots sit between E2 and D#3


def bass_root(pc):
    m = BASS_LO + ((pc - BASS_LO) % 12)
    return m


# ------------------------------------------------------------------ score assembly
def expand(song):
    secs = song["sections"]
    out = []
    for name in song["form"]:
        s = dict(secs[name])
        if "base" in s:
            base = dict(secs[s["base"]])
            base.update({k: v for k, v in s.items() if k != "base"})
            s = base
        for b, ch in enumerate(s["chords"]):
            out.append(dict(section=name, sec=s, chords=G.bar_chords(ch), lead=s["lead"][b],
                            p2bar=(s.get("p2_bars") or [None] * 99)[b], last=b == len(s["chords"]) - 1,
                            first=b == 0))
    return out


def check(name, song):
    bars = expand(song)
    key_pc = G.NOTE[song["key"][0]]
    scale = set((key_pc + d) % 12 for d in G.SCALES[song["key"][1]])
    if song["key"][1] == "minor":
        scale |= {(key_pc + 11) % 12, (key_pc + 9) % 12}   # leading tone and raised 6th are welcome
    problems = []
    for i, b in enumerate(bars):
        for line in (b["lead"], b["p2bar"]):
            if line is not None and len(line.split()) != 16:
                problems.append("%s bar %d (%s): %d steps" % (name, i + 1, b["section"], len(line.split())))
    lead = G.parse_line([b["lead"] for b in bars], len(bars))
    lo = min((n[2] for n in lead), default=0)
    hi = max((n[2] for n in lead), default=0)
    outside = 0
    for st, ln, m, fl in lead:
        bar = bars[st // 16]
        root, iv = G.chord(G.chord_at(bar["chords"], st % 16))
        tones = {(root + x) % 12 for x in iv}
        if m % 12 not in tones and m % 12 not in scale:
            outside += 1
            if ln >= 4 and st % 4 == 0:
                problems.append("%s bar %d: long %d against %s" % (name, st // 16 + 1, m, G.chord_at(bar["chords"], st % 16)))
    return problems, (lo, hi, outside, len(bars))


# ------------------------------------------------------------------ rendering
class Renderer:
    def __init__(self, song):
        self.song = song
        self.bars = expand(song)
        self.nsteps = len(self.bars) * 16
        self.step = 60 / song["bpm"] / 4
        self.loop = song.get("loop", True)
        self.length = self.nsteps * self.step
        passes = 2 if self.loop else 1
        tail = 0 if self.loop else 2.0
        self.mix = G.Mix(self.length * passes + tail + 0.5)
        self.passes = passes
        self.key = song["key"]

    def t(self, i):
        sw = self.song.get("swing", 0.0)
        return i * self.step + (self.step * sw if i % 2 else 0)

    def chord_tones(self, i):
        bar = self.bars[(i // 16) % len(self.bars)]
        root, iv = G.chord(G.chord_at(bar["chords"], i % 16))
        return root, iv

    # ---- channel 1
    def lead_notes(self):
        lead = G.parse_line([b["lead"] for b in self.bars], len(self.bars))
        return lead

    def render_pulse(self, off, st, ln, m, vol, duty, per, floor, pan, gain, vib=True, slide_from=None,
                     staccato=None, arp=None):
        dur = ln * self.step
        n = int((dur + 0.02) * G.SR)
        gate_frac = staccato if staccato else (0.72 if ln == 1 else 0.92)
        gate = int(dur * gate_frac * G.SR)
        v = (0.24, 5.6, 0.17) if (vib and ln >= 4) else None
        sig = G.tone(n, m, "pulse", duty=duty, vib=v, slide_from=slide_from, arp=arp)
        env = G.stepped_env(n, vol, per if ln > 2 else 0, floor=floor, gate=gate)
        self.mix.add(off + self.t(st), sig * env, pan=pan, gain=gain)

    def run(self):
        L = self.song["lead"]
        lead = self.lead_notes()
        for p in range(self.passes):
            off = p * self.length
            prev = None
            for st, ln, m, fl in lead:
                sec = self.bars[st // 16]["sec"]
                duty = sec.get("lead_duty", L["duty"])
                vol = L["vol"] + (1 if st % 16 == 0 else 0) + (1 if fl["acc"] else 0)
                self.render_pulse(off, st, ln, m, min(15, vol), duty, L["per"], L["floor"], -0.22, 1.0,
                                  slide_from=prev if fl["slide"] and prev else None)
                prev = m
            self.render_p2(off, lead)
            self.render_bass(off)
            self.render_drums(off)

    # ---- channel 2
    def render_p2(self, off, lead):
        L = self.song["lead"]
        by_bar = {}
        for note in lead:
            by_bar.setdefault(note[0] // 16, []).append(note)
        counter_lines = [b["p2bar"] if b["p2bar"] is not None else ". " * 16 for b in self.bars]
        counter = G.parse_line([c.strip() for c in counter_lines], len(self.bars))
        cbar = {}
        for note in counter:
            cbar.setdefault(note[0] // 16, []).append(note)
        for bi, bar in enumerate(self.bars):
            sec = bar["sec"]
            mode = sec.get("p2", "rest")
            if mode == "echo":
                d = sec.get("echo", 3)
                for st, ln, m, fl in by_bar.get(bi, []):
                    self.render_pulse(off, st + d, ln, m, max(3, L["vol"] - 6), 0.25, self.step * 1.5, 0,
                                      0.35, 0.8, vib=False)
            elif mode == "harm":
                for st, ln, m, fl in by_bar.get(bi, []):
                    h = self.harmony(st, m)
                    if h is not None:
                        self.render_pulse(off, st, ln, h, max(3, L["vol"] - 4), 0.25, L["per"] * 1.3, 4, 0.35, 0.75)
            elif mode == "counter":
                for st, ln, m, fl in cbar.get(bi, []):
                    self.render_pulse(off, st, ln, m, max(3, L["vol"] - 3), 0.25, L["per"], 5, 0.35, 0.8)
            elif mode == "arp":
                for s in range(16):
                    i = bi * 16 + s
                    root, iv = self.chord_tones(i)
                    tones = self.voicing(root, iv, 62)
                    seq = [0, 1, 2, 3, 2, 1] if len(tones) > 3 else [0, 1, 2, 1]
                    m = tones[seq[i % len(seq)] % len(tones)] + 12
                    self.render_pulse(off, i, 1, m, 6 if s % 4 else 7, 0.125, 1 / 64 * 1.5, 0, 0.35, 0.7,
                                      vib=False, staccato=0.85)
            elif mode == "chip":
                rhythm = sec.get("chip", "x . . . x . . . x . . . x . . .").split()
                for s in range(16):
                    if rhythm[s] != "x":
                        continue
                    i = bi * 16 + s
                    root, iv = self.chord_tones(i)
                    tones = self.voicing(root, iv, 64)
                    base = tones[0]
                    arp = [x - base for x in tones[:3]]
                    self.render_pulse(off, i, 2, base, 7, 0.25, 1 / 64 * 3, 2, 0.35, 0.7, vib=False,
                                      staccato=0.8, arp=arp)

    def voicing(self, root, iv, around):
        """Chord tones in close position starting near midi `around`."""
        r = around - ((around - root) % 12)
        return [r + x for x in iv if x < 12][:4]

    def harmony(self, st, m):
        root, iv = self.chord_tones(st)
        tones = {(root + x) % 12 for x in iv}
        best = None
        for d in (3, 4, 5, 8, 9):
            if (m - d) % 12 in tones:
                best = m - d
                break
        if best is None:
            # passing note: a diatonic third below
            key = G.NOTE[self.key[0]]
            sc = sorted((key + x) % 12 for x in G.SCALES["harmonic" if self.key[1] == "minor" else "major"])
            for d in (3, 4):
                if (m - d) % 12 in sc:
                    best = m - d
                    break
        return best

    # ---- wave channel
    def render_bass(self, off):
        table = G.WAVES[self.song["bass"]["table"]]
        for bi, bar in enumerate(self.bars):
            style = bar["sec"].get("bass", "octave")
            nxt = self.bars[(bi + 1) % len(self.bars)]
            nroot, _ = G.chord(nxt["chords"][0][1])
            for st, ln, m, gate in self.bass_bar(style, bi, bar, nroot):
                dur = ln * self.step
                n = int((dur + 0.02) * G.SR)
                sig = G.tone(n, m, "wave", table=table)
                env = G.stepped_env(n, 15, 0, gate=int(dur * gate * G.SR), release=0.004)
                self.mix.add(off + self.t(bi * 16 + st), sig * env, pan=0.0, gain=0.95 * self.song["bass"].get("gain", 1.0))

    def bass_bar(self, style, bi, bar, next_root):
        def R(s):
            root, iv = G.chord(G.chord_at(bar["chords"], s))
            return bass_root(root), iv

        def fifth(s):
            r, iv = R(s)
            return r + (iv[2] if len(iv) > 2 else 7)

        def third(s):
            r, iv = R(s)
            return r + iv[1]

        def seventh(s):
            r, iv = R(s)
            return r + (iv[3] if len(iv) > 3 else 7)

        nr = bass_root(next_root)
        cur_r, _ = R(15)
        approach = nr - 1 if nr != cur_r else fifth(15)
        if approach < 36:
            approach += 12
        notes = []
        if style == "octave":
            for s in range(0, 16, 2):
                r, _ = R(s)
                notes.append((s, 2, r + (12 if s % 4 else 0), 0.6))
        elif style == "drive":
            pat = "x . x x . x x . x . x x . x x ."
            for s, c in enumerate(pat.split()):
                if c == "x":
                    r, _ = R(s)
                    notes.append((s, 1, r + (12 if s in (6, 13) else 0), 0.75))
        elif style == "gallop":
            for s in range(16):
                if s % 4 != 1:
                    r, _ = R(s)
                    notes.append((s, 1, r + (12 if s % 8 == 0 and s else 0), 0.7))
        elif style == "walk":
            notes = [(0, 4, R(0)[0], 0.85), (4, 4, third(4) if bi % 2 else fifth(4), 0.85),
                     (8, 4, R(8)[0] + 12 if bi % 2 == 0 else fifth(8), 0.85), (12, 4, approach, 0.85)]
        elif style == "bounce":
            notes = [(0, 3, R(0)[0], 0.7), (3, 1, R(3)[0], 0.6), (4, 2, fifth(4), 0.7), (6, 2, R(6)[0] + 12, 0.6),
                     (8, 3, R(8)[0], 0.7), (11, 1, R(11)[0], 0.6), (12, 2, fifth(12), 0.7), (14, 2, approach, 0.7)]
        elif style == "march":
            notes = [(0, 2, R(0)[0], 0.8), (4, 1, fifth(4), 0.7), (5, 1, fifth(5), 0.7), (8, 2, R(8)[0], 0.8),
                     (12, 2, fifth(12), 0.8), (14, 2, approach, 0.7)]
        elif style == "funk":
            notes = [(0, 2, R(0)[0], 0.7), (3, 1, R(3)[0], 0.6), (4, 1, R(4)[0] + 12, 0.5), (6, 1, R(6)[0], 0.6),
                     (7, 1, seventh(7), 0.6), (8, 2, R(8)[0], 0.7), (10, 1, fifth(10), 0.6), (11, 1, R(11)[0] + 12, 0.5),
                     (12, 1, R(12)[0], 0.6), (14, 2, approach, 0.7)]
        elif style == "syncop":
            notes = [(0, 1, R(0)[0], 0.8), (1, 1, R(1)[0], 0.8), (5, 2, fifth(5), 0.8), (8, 2, R(8)[0], 0.8),
                     (12, 1, R(12)[0] + 12, 0.7), (13, 1, fifth(13), 0.7), (14, 2, approach, 0.7)]
        elif style == "half":
            notes = [(0, 8, R(0)[0], 0.9), (8, 8, fifth(8), 0.9)]
        return notes

    # ---- noise channel
    def render_drums(self, off):
        gain = 0.62 * self.song.get("drum_vol", 1.0)
        fill = self.song.get("fill")
        for bi, bar in enumerate(self.bars):
            pat = bar["sec"].get("drums", "").split()
            if not pat:
                continue
            if fill and bar["last"] and self.loop and not bar["sec"].get("nofill"):
                pat = pat[:8] + fill.split()
            for s, c in enumerate(pat):
                if c == ".":
                    continue
                # a crash-like open hat on the first beat of every section
                if s == 0 and bar["first"] and c in "kK":
                    self.mix.add(off + self.t(bi * 16), G.noise_hit("o", 7, None), pan=0.15, gain=gain)
                self.mix.add(off + self.t(bi * 16 + s), G.noise_hit(c, None, None), pan=0.1 if c in "hom" else 0.0,
                             gain=gain)

    # ---- output
    def finish(self):
        L, R = G.speaker(self.mix.L, self.mix.R)
        if self.loop:
            a = int(self.length * G.SR)
            L, R = L[a: 2 * a], R[a: 2 * a]
        else:
            end = int((self.length + 1.6) * G.SR)
            L, R = L[:end], R[:end]
            fade = int(0.3 * G.SR)
            L[-fade:] *= np.linspace(1, 0, fade)
            R[-fade:] *= np.linspace(1, 0, fade)
        return normalize(np.stack([L, R], axis=1))


def normalize(st, gain=None):
    """Bring the track to -17 dBFS RMS (or apply the given gain), soft-limiting the odd peak."""
    if gain is None:
        rms = np.sqrt(np.mean(st ** 2))
        gain = 10 ** (-17 / 20) / max(rms, 1e-9)
    st = st * gain
    k = 0.7
    over = np.abs(st) > k
    st[over] = np.sign(st[over]) * (k + (1 - k) * np.tanh((np.abs(st[over]) - k) / (1 - k)))
    return st, gain


def write(path, st):
    # libsndfile's Vorbis encoder can fall over on one huge write; feed it in blocks
    with sf.SoundFile(path, "w", G.SR, 2, format="OGG", subtype="VORBIS") as f:
        for i in range(0, len(st), 8192):
            f.write(np.ascontiguousarray(st[i: i + 8192], dtype=np.float32))


def section_bars(song, name):
    sec = song["sections"][name]
    if "chords" not in sec:
        sec = song["sections"][sec["base"]]
    return len(sec["chords"])


def build(name):
    """Write <name>.ogg; a song that opens with intro sections also gets <name>_intro.ogg, which
    plays once before the loop (the loop itself goes back to the first section after the intro)."""
    song = SONGS[name]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".ogg")
    ipath = os.path.join(OUT, name + "_intro.ogg")
    form = song["form"]
    n_intro = 0
    while n_intro < len(form) and song["sections"][form[n_intro]].get("intro"):
        n_intro += 1
    if not song.get("loop", True) or n_intro == 0:
        r = Renderer(song)
        r.run()
        st, _ = r.finish()
        write(path, st)
        if os.path.exists(ipath):
            os.remove(ipath)
        return path, len(st) / G.SR
    # intro + body + body in one continuous take: the intro's last notes ring into the body exactly
    # as they will in the game, and the second body pass gives a seamless loop
    intro, body = form[:n_intro], form[n_intro:]
    r = Renderer(dict(song, form=intro + body + body))
    r.passes = 1
    ilen = sum(section_bars(song, x) for x in intro) * 16 * r.step
    blen = sum(section_bars(song, x) for x in body) * 16 * r.step
    r.run()
    L, R = G.speaker(r.mix.L, r.mix.R)
    st = np.stack([L, R], axis=1)
    a, b, c = int(round(ilen * G.SR)), int(round((ilen + blen) * G.SR)), int(round((ilen + 2 * blen) * G.SR))
    loop, gain = normalize(st[b:c].copy())
    head, _ = normalize(st[:a].copy(), gain)
    write(path, loop)
    write(ipath, head)
    return path, len(loop) / G.SR


def main(args):
    names = [a for a in args if not a.startswith("--")] or list(SONGS)
    bad = False
    for n in names:
        problems, (lo, hi, outside, nbars) = check(n, SONGS[n])
        print("%-11s %3d bars  lead %d..%d  %d passing notes" % (n, nbars, lo, hi, outside))
        for p in problems:
            print("   !", p)
            bad = bad or "steps" in p
    if bad or "--check" in args:
        return
    for n in names:
        path, secs = build(n)
        print("wrote %s  %.1f s  %d KB" % (os.path.relpath(path), secs, os.path.getsize(path) // 1024))
    write_lengths()


def write_lengths():
    """assets/music/lengths.json: exact loop and intro lengths, so the game can resume a loop where it was."""
    import json
    out = {}
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".ogg") and not f.endswith("_intro.ogg"):
            n = f[:-4]
            info = sf.info(os.path.join(OUT, f))
            d = {"length": info.frames / info.samplerate, "loop": SONGS.get(n, {}).get("loop", True)}
            ip = os.path.join(OUT, n + "_intro.ogg")
            if os.path.exists(ip):
                ii = sf.info(ip)
                d["intro"] = ii.frames / ii.samplerate
            out[n] = d
    with open(os.path.join(OUT, "lengths.json"), "w", encoding="utf8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
