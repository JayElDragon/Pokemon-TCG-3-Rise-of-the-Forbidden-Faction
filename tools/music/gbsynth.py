"""A small Game Boy style renderer: two pulse channels, a 4-bit wave channel and an LFSR noise
channel, with stepped volume envelopes, delayed vibrato and the handheld's speaker colour.

Songs are written as bars of 16 sixteenth steps (see songs.py). Each song is rendered twice in a
row and the second pass is kept, so the tails of the last notes ring into the top of the loop and
the file loops without a seam.
"""
import math

import numpy as np

SR = 44100
NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
        "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
SCALES = {"major": (0, 2, 4, 5, 7, 9, 11), "minor": (0, 2, 3, 5, 7, 8, 10), "harmonic": (0, 2, 3, 5, 7, 8, 11)}


def midi(name):
    name = name.strip()
    i = 2 if len(name) > 2 and name[1] in "#b" else 1
    return NOTE[name[:i]] + 12 * (int(name[i:]) + 1)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------------ chords
QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11),
        "dim": (0, 3, 6), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9),
        "7b9": (0, 4, 7, 10, 13), "aug": (0, 4, 8), "add9": (0, 4, 7, 14), "m9": (0, 3, 7, 10, 14)}


def chord(sym):
    """'Am7' -> (root pitch class, intervals). A slash bass ('C/G') is ignored for the voicing."""
    sym = sym.split("/")[0]
    i = 2 if len(sym) > 1 and sym[1] in "#b" else 1
    return NOTE[sym[:i]], QUAL[sym[i:]]


def bar_chords(spec):
    """'Am|B7' -> [(0, 'Am'), (8, 'B7')]; 'C' -> [(0, 'C')]."""
    parts = spec.split("|")
    n = len(parts)
    return [(16 * k // n, p) for k, p in enumerate(parts)]


def chord_at(chords_bar, step):
    cur = chords_bar[0][1]
    for s, c in chords_bar:
        if step >= s:
            cur = c
    return cur


# ------------------------------------------------------------------ parsing
def parse_line(bars, nbars):
    """Bars of 16 tokens -> list of (step, length, midi, flags). '-' holds, '.' rests.
    A note may carry '~' in front (slide in from the previous note) or '!' after (accent)."""
    toks = []
    for b in bars:
        t = b.split()
        if len(t) != 16:
            raise ValueError("bar has %d steps: %r" % (len(t), b))
        toks += t
    toks += ["."] * (16 * nbars - len(toks))
    out = []
    for i, t in enumerate(toks):
        if t in ("-", "."):
            continue
        n = 1
        while i + n < len(toks) and toks[i + n] == "-":
            n += 1
        slide = t.startswith("~")
        acc = t.endswith("!")
        name = t.strip("~!")
        out.append((i, n, midi(name), {"slide": slide, "acc": acc}))
    return out


# ------------------------------------------------------------------ oscillators
def polyblep(t, dt):
    y = np.zeros_like(t)
    m = t < dt
    x = t[m] / dt[m]
    y[m] = x + x - x * x - 1
    m = t > 1 - dt
    x = (t[m] - 1) / dt[m]
    y[m] = x * x + x + x + 1
    return y


def pulse(phase, f, duty):
    dt = np.clip(f / SR, 1e-6, 0.45)
    t = phase % 1.0
    y = np.where(t < duty, 1.0, -1.0)
    y += polyblep(t, dt)
    y -= polyblep((t - duty) % 1.0, dt)
    return y


WAVES = {
    # stepped triangle with a bit of bite: the classic handheld bass
    "tri": np.array([min(15, round(v * 1.12)) for v in list(range(16)) + list(range(15, -1, -1))]) / 7.5 - 1,
    # a rounder, hollow tone for soft rooms
    "soft": np.array([round(7.5 + 7.5 * math.sin(2 * math.pi * i / 32)) for i in range(32)]) / 7.5 - 1,
    # saw-ish for the masters' bass
    "saw": np.array([min(15, i // 2) for i in range(32)]) / 7.5 - 1,
}
for k in WAVES:
    WAVES[k] = WAVES[k] - WAVES[k].mean()


def wavetable(phase, table):
    idx = (np.floor((phase % 1.0) * 32).astype(int)) % 32
    return table[idx]


_LFSR = {}


def lfsr(clock, short):
    key = (clock, short)
    if key not in _LFSR:
        n = SR * 2
        out = np.empty(n)
        reg, acc, bit = 0x7FFF, 0.0, 1.0
        per = clock / SR
        for i in range(n):
            acc += per
            while acc >= 1:
                acc -= 1
                x = (reg ^ (reg >> 1)) & 1
                reg = (reg >> 1) | (x << 14)
                if short:
                    reg = (reg & ~0x40) | (x << 6)
                bit = -1.0 if reg & 1 else 1.0
            out[i] = bit
        _LFSR[key] = out
    return _LFSR[key]


# ------------------------------------------------------------------ envelopes
def stepped_env(n, vol, per, floor=0, gate=None, release=0.006):
    """Game Boy style: level vol/15, one step down every `per` seconds (0 = hold) down to `floor`,
    then cut at `gate` samples with a few ms of release so it does not click."""
    t = np.arange(n) / SR
    if per > 0:
        lv = np.maximum(vol - np.floor(t / per), floor)
    else:
        lv = np.full(n, float(vol))
    env = lv / 15.0
    if gate is not None and gate < n:
        r = max(1, int(release * SR))
        tail = np.clip(1 - (np.arange(n - gate) / r), 0, 1)
        env[gate:] *= tail
    a = min(n, int(0.002 * SR))
    env[:a] *= np.linspace(0, 1, a)
    return env


# ------------------------------------------------------------------ renderer
class Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR) + SR
        self.L = np.zeros(self.n)
        self.R = np.zeros(self.n)

    def add(self, start, sig, pan=0.0, gain=1.0):
        s = int(start * SR)
        if s >= self.n:
            return
        e = min(self.n, s + len(sig))
        sig = sig[: e - s] * gain
        self.L[s:e] += sig * (1 - pan) * 0.5 * 2 ** 0.5 * 0.71
        self.R[s:e] += sig * (1 + pan) * 0.5 * 2 ** 0.5 * 0.71


def tone(dur_samples, f0, kind, duty=0.5, table=None, vib=None, slide_from=None, arp=None, sweep=None):
    n = dur_samples
    t = np.arange(n) / SR
    m = np.full(n, float(f0))   # midi pitch over time
    if slide_from is not None:
        k = min(n, int(0.035 * SR))
        m[:k] = slide_from + (f0 - slide_from) * (np.arange(k) / k)
    if sweep is not None:   # (semitones, seconds): a pitch drop or rise, stepped like the sweep unit
        st, sec = sweep
        steps = np.minimum(np.floor(t / (sec / 8)), 8) / 8
        m = m + st * steps
    if arp is not None:     # fast chip chord: cycle offsets every frame (1/60 s)
        idx = (np.floor(t * 60).astype(int)) % len(arp)
        m = m + np.array(arp)[idx]
    if vib is not None:
        delay, rate, depth = vib
        ramp = np.clip((t - delay) / 0.12, 0, 1)
        m = m + depth * ramp * np.sin(2 * math.pi * rate * np.maximum(t - delay, 0))
    f = 440.0 * 2 ** ((m - 69) / 12)
    phase = np.cumsum(f / SR)
    if kind == "pulse":
        return pulse(phase, f, duty)
    return wavetable(phase, table)


def noise_hit(kind, vol, per):
    """Drum sounds on the noise channel."""
    specs = {
        "k": (2048, False, 0.11, 1 / 64 * 1.2, 15),     # kick: low rumble, very short
        "K": (1600, False, 0.16, 1 / 64 * 2, 15),       # heavy kick
        "s": (16384, False, 0.16, 1 / 64 * 2.2, 12),     # snare
        "S": (11000, False, 0.24, 1 / 64 * 3, 13),       # big snare / clap
        "h": (262144, False, 0.03, 1 / 64 * 0.6, 7),    # closed hat
        "o": (262144, False, 0.14, 1 / 64 * 2.5, 6),    # open hat
        "m": (65536, True, 0.05, 1 / 64 * 0.8, 7),      # metallic tick (7-bit)
        "t": (8192, False, 0.12, 1 / 64 * 1.6, 12),     # tom-ish
    }
    clock, short, dur, eper, v0 = specs[kind]
    v0 = vol if vol is not None else v0
    n = int(dur * SR)
    src = lfsr(clock, short)
    off = np.random.randint(0, len(src) - n - 1)
    sig = src[off: off + n].copy()
    env = stepped_env(n, v0, eper, gate=n - int(0.004 * SR))
    out = sig * env
    if kind in ("k", "K"):
        # a short pitched thump under the noise, like drivers that borrow a pulse channel for the kick
        tt = np.arange(n) / SR
        f = 150 * np.exp(-tt * 38) + 45
        ph = np.cumsum(f / SR)
        out = out * 0.55 + np.where(ph % 1 < 0.5, 1, -1) * stepped_env(n, v0, eper * 0.8) * 0.75
    return out


def speaker(L, R):
    """DC block and a gentle top roll-off (one-pole filters applied in the frequency domain)."""
    def filt(x):
        X = np.fft.rfft(x)
        w = 2 * np.pi * np.fft.rfftfreq(len(x)) # radians per sample
        z = np.exp(-1j * w)
        a = math.exp(-2 * math.pi * 9000 / SR)
        lp = (1 - a) / (1 - a * z)
        r = math.exp(-2 * math.pi * 25 / SR)
        hp = (1 - z) / (1 - r * z)
        return np.fft.irfft(X * lp * hp, len(x))
    return filt(L), filt(R)
