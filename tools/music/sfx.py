"""Sound effects for Pokémon TCG GB3 on the same Game Boy channels as the music (gbsynth.py):
pulse blips and sweeps, LFSR noise whose clock can slide, stepped volume envelopes.

    python tools/music/sfx.py            # writes game/assets/sfx/*.wav
    python tools/music/sfx.py hit_fire   # just some

Every effect is designed here; none is copied from a game.
"""
import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gbsynth as G  # noqa: E402

SR = G.SR
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "game", "assets", "sfx")
FRAME = 1 / 64      # the envelope clock


# ------------------------------------------------------------------ building blocks
class Fx:
    def __init__(self, seconds):
        self.x = np.zeros(int(seconds * SR) + SR // 2)

    def put(self, at, sig, gain=1.0):
        s = int(at * SR)
        e = min(len(self.x), s + len(sig))
        self.x[s:e] += sig[: e - s] * gain
        return self

    def done(self, peak_db=-4.0):
        x = self.x
        nz = np.nonzero(np.abs(x) > 1e-4)[0]
        x = x[: (nz[-1] + int(0.01 * SR)) if len(nz) else 1]
        # small speaker: DC block and a soft top
        X = np.fft.rfft(x, len(x) * 2)
        w = 2 * np.pi * np.fft.rfftfreq(len(x) * 2)
        z = np.exp(-1j * w)
        a = math.exp(-2 * math.pi * 9500 / SR)
        r = math.exp(-2 * math.pi * 30 / SR)
        y = np.fft.irfft(X * (1 - a) / (1 - a * z) * (1 - z) / (1 - r * z))[: len(x)]
        y *= 10 ** (peak_db / 20) / max(1e-9, np.max(np.abs(y)))
        return y


def note(name_or_midi, dur, duty=0.5, vol=12, per=0.0, floor=0, slide=None, vib=None, arp=None, sweep=None):
    """One pulse note. slide=(target, seconds) glides in steps like the sweep unit."""
    m = G.midi(name_or_midi) if isinstance(name_or_midi, str) else name_or_midi
    n = int(dur * SR)
    t = np.arange(n) / SR
    mm = np.full(n, float(m))
    if slide is not None:
        tgt, sec = slide
        tgt = G.midi(tgt) if isinstance(tgt, str) else tgt
        steps = 12
        k = np.minimum(np.floor(t / (sec / steps)), steps) / steps
        mm = m + (tgt - m) * k
    if arp is not None:
        idx = (np.floor(t * 60).astype(int)) % len(arp)
        mm = mm + np.array(arp)[idx]
    if vib is not None:
        rate, depth = vib
        mm = mm + depth * np.sin(2 * math.pi * rate * t)
    f = 440.0 * 2 ** ((mm - 69) / 12)
    sig = G.pulse(np.cumsum(f / SR), f, duty)
    env = G.stepped_env(n, vol, per, floor=floor, gate=n - int(0.003 * SR), release=0.003)
    return sig * env


def wave_note(name_or_midi, dur, slide=None, table="tri", vol=15):
    m = G.midi(name_or_midi) if isinstance(name_or_midi, str) else name_or_midi
    n = int(dur * SR)
    t = np.arange(n) / SR
    mm = np.full(n, float(m))
    if slide is not None:
        tgt, sec = slide
        tgt = G.midi(tgt) if isinstance(tgt, str) else tgt
        mm = m + (tgt - m) * np.clip(t / sec, 0, 1)
    f = 440.0 * 2 ** ((mm - 69) / 12)
    sig = G.wavetable(np.cumsum(f / SR), G.WAVES[table])
    return sig * G.stepped_env(n, vol, 0, gate=n - int(0.003 * SR), release=0.003)


def noise(dur, clock=16384, clock_end=None, short=False, vol=12, per=FRAME * 2, floor=0):
    """LFSR noise; the clock may slide (a falling clock = a darker, lower rush)."""
    n = int(dur * SR)
    c0, c1 = clock, clock_end or clock
    out = np.empty(n)
    reg, acc, bit = 0x7FFF, 0.0, 1.0
    for i in range(n):
        c = c0 * (c1 / c0) ** (i / n)
        acc += c / SR
        while acc >= 1:
            acc -= 1
            x = (reg ^ (reg >> 1)) & 1
            reg = (reg >> 1) | (x << 14)
            if short:
                reg = (reg & ~0x40) | (x << 6)
            bit = -1.0 if reg & 1 else 1.0
        out[i] = bit
    return out * G.stepped_env(n, vol, per, floor=floor, gate=n - int(0.003 * SR), release=0.003)


def seq(notes, step, **kw):
    """Several notes one after another, `step` seconds apart; the last one rings longer."""
    fx = Fx(step * len(notes) + 1)
    for i, nm in enumerate(notes):
        last = i == len(notes) - 1
        fx.put(i * step, note(nm, step * (3 if last else 1.05), per=FRAME * (3 if last else 0), **kw))
    return fx


# ------------------------------------------------------------------ the effects
def make():
    S = {}

    # ---- menus and the overworld
    S["move"] = Fx(0.1).put(0, note("D6", 0.028, duty=0.25, vol=8)).done(-9)
    f = Fx(0.2)
    f.put(0, note("A5", 0.032, duty=0.5, vol=11)).put(0.032, note("E6", 0.09, duty=0.5, vol=11, per=FRAME * 1.5))
    S["select"] = f.done(-10)
    S["back"] = Fx(0.2).put(0, note("E6", 0.1, duty=0.25, vol=10, per=FRAME * 2, slide=("A5", 0.07))).done(-7)
    f = Fx(0.3)
    f.put(0, note("D#4", 0.07, duty=0.5, vol=11)).put(0.1, note("D#4", 0.11, duty=0.5, vol=11, per=FRAME * 2))
    S["error"] = f.done(-9)
    S["open"] = seq(["C5", "G5", "C6", "E6"], 0.028, duty=0.125, vol=10).done(-7)
    S["close"] = seq(["E6", "C6", "G5"], 0.028, duty=0.125, vol=9).done(-8)
    f = Fx(0.1)
    f.put(0, noise(0.02, 262144, short=True, vol=6, per=0)).put(0.004, note("G6", 0.022, duty=0.125, vol=6))
    S["text"] = f.done(-12)
    f = Fx(0.4)
    f.put(0, note("C4", 0.16, duty=0.5, vol=11, per=FRAME * 2, slide=("C3", 0.14)))
    f.put(0, noise(0.22, 32768, 2048, vol=11, per=FRAME * 2.2))
    S["door"] = f.done(-6)
    f = Fx(0.2)
    f.put(0, wave_note("A2", 0.07, slide=("E2", 0.06))).put(0, noise(0.06, 4096, vol=9, per=FRAME))
    S["bump"] = f.done(-10)
    f = seq(["C5", "E5", "G5", "C6"], 0.05, duty=0.5, vol=11)
    f.put(0.24, note("G6", 0.25, duty=0.125, vol=9, per=FRAME * 3))
    S["save"] = f.done(-6)

    # ---- the duel table
    f = Fx(0.7)
    for i in range(11):   # a riffle: quick card ticks speeding up, then the deck squared on the table
        f.put(i * 0.034 - 0.0012 * i * i / 4, noise(0.022, 131072 + 9000 * (i % 3), vol=8 + (i % 2), per=FRAME * 0.6))
    f.put(0.42, noise(0.09, 6000, 2500, vol=12, per=FRAME * 1.5))
    S["shuffle"] = f.done(-6)
    f = Fx(0.2)
    f.put(0, noise(0.08, 200000, 40000, vol=10, per=FRAME * 1.3)).put(0.05, note("B5", 0.03, duty=0.125, vol=6))
    S["draw"] = f.done(-8)
    f = Fx(0.2)
    f.put(0, noise(0.06, 5000, 2200, vol=13, per=FRAME * 1.2)).put(0, note("G3", 0.05, duty=0.5, vol=10, slide=("D3", 0.04)))
    S["place"] = f.done(-6)
    f = Fx(0.5)
    f.put(0, noise(0.05, 5000, 2200, vol=12, per=FRAME * 1.2))
    for i, nm in enumerate(["G5", "C6", "E6", "G6", "C7"]):
        f.put(0.035 + i * 0.03, note(nm, 0.05 if i < 4 else 0.16, duty=0.125, vol=10 - i, per=FRAME * (0 if i < 4 else 2)))
    S["energy"] = f.done(-6)
    f = Fx(0.5)
    f.put(0, noise(0.07, 120000, 20000, vol=10, per=FRAME * 1.4))
    for i, nm in enumerate(["E5", "A5", "C#6"]):
        f.put(0.07 + i * 0.055, note(nm, 0.06 if i < 2 else 0.2, duty=0.5, vol=10, per=FRAME * (0 if i < 2 else 2)))
    S["trainer"] = f.done(-6)
    f = Fx(1.6)
    f.put(0, note("C4", 1.0, duty=0.5, vol=10, slide=("C7", 0.95)))
    f.put(0.04, note("G4", 0.96, duty=0.25, vol=6, slide=("G7", 0.92)))
    for i, nm in enumerate(["C6", "E6", "G6", "C7", "E7"]):
        f.put(1.0 + i * 0.06, note(nm, 0.08 if i < 4 else 0.4, duty=0.125, vol=11, per=FRAME * (0 if i < 4 else 2.5)))
    S["evolve"] = f.done(-5)
    f = Fx(0.4)
    f.put(0, noise(0.1, 90000, 15000, vol=10, per=FRAME * 2))
    for i, nm in enumerate(["G5", "D5", "G4"]):
        f.put(0.04 + i * 0.05, note(nm, 0.05, duty=0.25, vol=9 - i))
    S["retreat"] = f.done(-7)
    f = Fx(1.3)
    t = 0.0
    for i in range(14):   # the coin spinning in the air: metallic pings that slow down
        f.put(t, noise(0.025, 65536, short=True, vol=10 - i // 3, per=FRAME * 0.6))
        f.put(t, note("E7" if i % 2 else "B6", 0.02, duty=0.125, vol=6 - i // 4 if i < 20 else 2))
        t += 0.045 + 0.0045 * i
    S["coin"] = f.done(-9)
    S["heads"] = seq(["B5", "E6", "B6"], 0.06, duty=0.5, vol=12).done(-9)
    S["tails"] = seq(["E5", "B4"], 0.08, duty=0.25, vol=11).done(-8)
    S["attack"] = Fx(0.4).put(0, noise(0.26, 8000, 200000, vol=11, per=FRAME * 3, floor=2)).done(-9)

    # ---- impacts, one per kind of attack (they land on the animation's hit frame)
    f = Fx(0.8)   # fire: a roaring burst that crackles out
    f.put(0, noise(0.5, 20000, 1800, vol=15, per=FRAME * 2.2))
    f.put(0, wave_note("A2", 0.3, slide=("C2", 0.3)), 0.6)
    for i in range(6):
        f.put(0.18 + i * 0.05, noise(0.02, 200000, short=True, vol=8, per=0), 0.7)
    S["hit_fire"] = f.done(-4)
    f = Fx(0.8)   # water: a splash and bubbles that rise
    f.put(0, noise(0.3, 60000, 9000, vol=13, per=FRAME * 1.8))
    for i, m in enumerate([70, 76, 73, 80, 77, 84, 82]):
        f.put(0.06 + i * 0.045, note(m, 0.04, duty=0.125, vol=9, slide=(m + 7, 0.035)))
    S["hit_water"] = f.done(-4)
    f = Fx(0.8)   # lightning: a buzzing zap
    f.put(0, noise(0.35, 262144, 120000, short=True, vol=15, per=FRAME * 2))
    f.put(0, note("C7", 0.3, duty=0.125, vol=10, arp=[0, -12, 7, -5], per=FRAME * 2))
    f.put(0.05, wave_note("C2", 0.18), 0.5)
    S["hit_lightning"] = f.done(-4)
    f = Fx(0.8)   # grass: two leaf swipes and a soft rustle
    f.put(0, noise(0.11, 160000, 30000, vol=12, per=FRAME * 1.5))
    f.put(0.12, noise(0.11, 160000, 30000, vol=12, per=FRAME * 1.5))
    f.put(0.05, note("E6", 0.2, duty=0.25, vol=7, slide=("B6", 0.18), per=FRAME * 2))
    f.put(0.24, noise(0.25, 40000, 20000, vol=7, per=FRAME * 3))
    S["hit_grass"] = f.done(-5)
    f = Fx(1.0)   # psychic: a warping, wobbling tone
    f.put(0, note("E5", 0.55, duty=0.5, vol=12, vib=(9, 1.6), slide=("E6", 0.5), per=FRAME * 3, floor=4))
    f.put(0.03, note("B5", 0.55, duty=0.125, vol=7, vib=(7, 2.0), slide=("B4", 0.5), per=FRAME * 3, floor=2))
    S["hit_psychic"] = f.done(-5)
    f = Fx(0.6)   # fighting: a heavy punch
    f.put(0, noise(0.16, 3000, 1200, vol=15, per=FRAME * 1.4))
    f.put(0, wave_note("E3", 0.16, slide=("A1", 0.12)))
    f.put(0, noise(0.03, 120000, vol=12, per=0), 0.8)
    S["hit_fighting"] = f.done(-3)
    f = Fx(0.5)   # slash: two quick cuts
    f.put(0, noise(0.07, 262144, 60000, vol=13, per=FRAME * 0.9))
    f.put(0.09, noise(0.08, 262144, 50000, vol=13, per=FRAME * 1.0))
    f.put(0.02, note("A6", 0.05, duty=0.125, vol=6, slide=("A5", 0.04)))
    S["hit_slash"] = f.done(-5)
    f = Fx(0.5)   # tackle: a body slam
    f.put(0, noise(0.12, 6000, 2000, vol=15, per=FRAME * 1.3))
    f.put(0, wave_note("C3", 0.12, slide=("C2", 0.1)))
    S["hit_tackle"] = f.done(-3)
    f = Fx(0.5)   # bite: two crunching chomps
    for t0 in (0.0, 0.14):
        f.put(t0, noise(0.06, 14000, 3000, vol=15, per=FRAME * 0.8))
        f.put(t0, noise(0.015, 262144, short=True, vol=11, per=0), 0.8)
        f.put(t0, wave_note("G2", 0.06, slide=("D2", 0.05)), 0.7)
    S["hit_bite"] = f.done(-4)
    f = Fx(0.5)   # sting: a thin stab and a sour prick
    f.put(0, noise(0.04, 262144, 200000, vol=12, per=FRAME * 0.6))
    f.put(0, note("B6", 0.05, duty=0.125, vol=9, slide=("E7", 0.04)))
    f.put(0.06, note("F6", 0.14, duty=0.25, vol=8, vib=(14, 0.5), per=FRAME * 1.5))
    S["hit_sting"] = f.done(-6)
    f = Fx(1.0)   # wind: a gust that rises and falls
    f.put(0, noise(0.3, 10000, 90000, vol=11, per=0))
    f.put(0.3, noise(0.35, 90000, 8000, vol=11, per=FRAME * 2.5))
    S["hit_wind"] = f.done(-6)
    f = Fx(1.2)   # song: a little lullaby phrase
    for i, nm in enumerate(["E6", "G6", "D6", "B5"]):
        f.put(i * 0.16, note(nm, 0.2 if i < 3 else 0.45, duty=0.25, vol=10, vib=(6, 0.25), per=FRAME * 3))
    S["hit_song"] = f.done(-7)

    f = Fx(0.5)   # damage counters landing
    f.put(0, noise(0.12, 9000, 3000, vol=13, per=FRAME * 1.3)).put(0, note("A3", 0.12, duty=0.5, vol=12, slide=("A1", 0.1)))
    S["damage"] = f.done(-5)
    f = Fx(0.8)
    f.put(0, noise(0.25, 7000, 1500, vol=15, per=FRAME * 2)).put(0, wave_note("E3", 0.3, slide=("E1", 0.25)))
    f.put(0.02, note("E5", 0.2, duty=0.5, vol=11, slide=("E3", 0.18)))
    S["damage_big"] = f.done(-3)
    f = Fx(1.2)   # knocked out: the long fall
    f.put(0, note("C6", 0.75, duty=0.5, vol=13, slide=("C3", 0.7), per=FRAME * 4))
    f.put(0.25, noise(0.5, 20000, 1500, vol=11, per=FRAME * 3))
    S["ko"] = f.done(-4)
    f = Fx(0.8)
    f.put(0, noise(0.05, 150000, 40000, vol=10, per=FRAME))
    for i, nm in enumerate(["C6", "E6", "G6", "C7"]):
        f.put(0.06 + i * 0.065, note(nm, 0.065 if i < 3 else 0.35, duty=0.5, vol=11, per=FRAME * (0 if i < 3 else 2.5)))
    S["prize"] = f.done(-8)
    S["turn"] = seq(["G5", "C6", "E6"], 0.075, duty=0.5, vol=11).done(-8)
    S["opp_turn"] = seq(["A5", "E5"], 0.08, duty=0.25, vol=10).done(-8)
    f = Fx(0.6)   # a status condition sets in: a sour wobble downwards
    f.put(0, note("F5", 0.42, duty=0.25, vol=11, vib=(12, 0.7), slide=("D5", 0.38), per=FRAME * 3, floor=3))
    S["status"] = f.done(-7)
    f = Fx(0.7)
    for i, nm in enumerate(["C5", "E5", "G5", "C6", "E6"]):
        f.put(i * 0.07, note(nm, 0.12 if i < 4 else 0.35, duty=0.125, vol=10, vib=(7, 0.2), per=FRAME * 2))
    S["heal"] = f.done(-7)

    # ---- the title screen (each lands on a beat of the title music's opening)
    f = Fx(1.2)   # the energies swoop in: a rising rush and eight quick blips, one per energy
    f.put(0, noise(0.9, 6000, 90000, vol=9, per=FRAME * 5, floor=2), 0.6)
    for i, m in enumerate([67, 71, 74, 79, 71, 74, 79, 83]):
        f.put(i * 0.05 + 0.02, note(m, 0.045, duty=0.125, vol=8, slide=(m + 5, 0.04)), 0.8)
    S["title_energy"] = f.done(-9)
    f = Fx(0.6)   # the ball lands: a thump with a bright ping on top
    f.put(0, noise(0.14, 4000, 1500, vol=14, per=FRAME * 1.3))
    f.put(0, wave_note("G3", 0.16, slide=("G1", 0.13)))
    f.put(0.01, note("G6", 0.25, duty=0.125, vol=10, per=FRAME * 2.5), 0.7)
    S["title_ball"] = f.done(-5)
    f = Fx(0.4)   # the small bounce: a lighter tap
    f.put(0, noise(0.07, 5000, 2000, vol=10, per=FRAME))
    f.put(0, wave_note("D3", 0.08, slide=("D2", 0.07)), 0.7)
    f.put(0.01, note("D7", 0.12, duty=0.125, vol=7, per=FRAME * 2), 0.6)
    S["title_bounce"] = f.done(-9)
    f = Fx(1.0)   # the lettering hits: a heavy landing and a shimmer climbing out of it
    f.put(0, noise(0.3, 9000, 1200, vol=15, per=FRAME * 2))
    f.put(0, wave_note("D3", 0.3, slide=("D1", 0.25)))
    for i, nm in enumerate(["D6", "F#6", "A6", "D7"]):
        f.put(0.06 + i * 0.045, note(nm, 0.05 if i < 3 else 0.3, duty=0.25, vol=9, per=FRAME * (0 if i < 3 else 3)), 0.8)
    S["title_logo"] = f.done(-5)
    f = Fx(0.8)   # the 3: two bright bell notes
    f.put(0, noise(0.04, 120000, vol=8, per=0), 0.5)
    f.put(0, note("A6", 0.08, duty=0.125, vol=12))
    f.put(0.07, note("E7", 0.4, duty=0.125, vol=11, per=FRAME * 3.5, vib=(8, 0.15)))
    S["title_three"] = f.done(-6)
    S["title_sparkle"] = seq(["E7", "B7"], 0.035, duty=0.125, vol=7).done(-13)
    f = Fx(1.0)   # PRESS START: the confirm fanfare
    for i, nm in enumerate(["G5", "B5", "D6", "G6"]):
        f.put(i * 0.055, note(nm, 0.06, duty=0.5, vol=12))
    f.put(0.22, note("G6", 0.35, duty=0.5, vol=12, per=FRAME * 3, arp=[0, 4, 7]))
    S["title_start"] = f.done(-5)

    # ---- Part C, the ending (ending.py)
    f = Fx(2.0)   # a dial-up modem: two dial blips, a carrier bong, then the screech
    f.put(0, note("A5", 0.1, duty=0.5, vol=10)).put(0, note("E6", 0.1, duty=0.25, vol=7))
    f.put(0.14, note("C6", 0.1, duty=0.5, vol=10)).put(0.14, note("G6", 0.1, duty=0.25, vol=7))
    f.put(0.3, note("F5", 0.28, duty=0.5, vol=11, slide=("F6", 0.06)))
    for i in range(16):
        m = 84 + (7 if i % 3 == 0 else -5 if i % 3 == 1 else 2)
        f.put(0.6 + i * 0.055, note(m, 0.05, duty=0.125, vol=10, arp=[0, 12, 5]))
    f.put(0.6, noise(0.95, 262144, 90000, short=True, vol=9, per=0), 0.7)
    S["dialup"] = f.done(-7)
    f = Fx(1.0)   # a low, sad "wahhhnk": a fat note that sags and wobbles
    f.put(0, note("E3", 0.7, duty=0.5, vol=13, slide=("A#2", 0.6), vib=(6, 0.5), per=FRAME * 4, floor=4))
    f.put(0, wave_note("E2", 0.7, slide=("A#1", 0.6)), 0.8)
    S["wahnk"] = f.done(-5)
    f = Fx(1.4)   # M's fade: a crunchy 8-bit explosion that breaks up
    f.put(0, noise(1.0, 24000, 700, vol=15, per=FRAME * 5))
    f.put(0, wave_note("C3", 0.5, slide=("C1", 0.45)), 0.8)
    for i in range(9):
        f.put(0.08 + i * 0.09, noise(0.03, 200000 - i * 15000, short=True, vol=11 - i // 2, per=0), 0.8)
    S["crunch"] = f.done(-4)
    f = Fx(1.4)   # the stairs opening: Doontsch! Doontsch! Doontsch!
    for i in range(3):
        t0 = i * 0.36
        f.put(t0, wave_note("C3", 0.22, slide=("C1", 0.18)))
        f.put(t0, noise(0.2, 9000, 1200, vol=15, per=FRAME * 1.6))
        f.put(t0 + 0.05, note("G4", 0.12, duty=0.25, vol=8, slide=("C4", 0.1)), 0.7)
    S["doontsch"] = f.done(-4)
    f = Fx(0.6)   # Jay's shoulder bash in the credits: a heavy body thud with a little "pow" on top
    f.put(0, wave_note("D3", 0.2, slide=("A0", 0.16)))
    f.put(0, noise(0.24, 7000, 700, vol=15, per=FRAME * 1.8))
    f.put(0, noise(0.04, 120000, 40000, vol=12, per=FRAME * 0.6), 0.7)
    f.put(0.01, note("E5", 0.06, duty=0.25, vol=10, slide=("E4", 0.05)), 0.6)
    f.put(0.05, wave_note("A1", 0.14, slide=("E1", 0.12)), 0.6)
    S["bash_thud"] = f.done(-2)

    # ---- the boot animation before the title (game/boot_logo.py)
    S["boot_step"] = Fx(0.06).put(0, noise(0.03, 65536, short=False, vol=5, per=0)).done(-16)
    f = Fx(0.3)
    f.put(0, note("C5", 0.12, duty=0.25, vol=10, slide=("C6", 0.1)))
    S["boot_jump"] = f.done(-11)
    f = Fx(0.35)
    f.put(0, noise(0.08, 16384, 4096, vol=10, per=FRAME * 1.5)).put(0, note("G3", 0.1, duty=0.5, vol=10, slide=("C3", 0.08)))
    S["boot_land"] = f.done(-6)
    # the name lands: a bright rising chime, then a held sparkle (our own, not a console's boot sound)
    f = Fx(1.4)
    for i, n in enumerate(["G5", "B5", "D6", "G6"]):
        f.put(i * 0.07, note(n, 0.16, duty=0.25, vol=11, per=FRAME * 3))
    f.put(0.28, note("D7", 0.9, duty=0.125, vol=9, per=FRAME * 10, vib=(6.0, 0.15)))
    f.put(0.28, note("G6", 0.9, duty=0.5, vol=7, per=FRAME * 10))
    f.put(0.5, note("B7", 0.05, duty=0.125, vol=5))
    S["boot_chime"] = f.done(-7)
    return S


def write_wav(path, x):
    y = np.clip(x, -1, 1)
    pcm = (y * 32767).astype("<i2").tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm)


def main(names):
    np.random.seed(7)
    os.makedirs(OUT, exist_ok=True)
    S = make()
    for k, x in S.items():
        if names and k not in names:
            continue
        write_wav(os.path.join(OUT, k + ".wav"), x)
    print("wrote %d effects to %s (%d KB)" % (len(names or S), os.path.relpath(OUT),
                                             sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024))


if __name__ == "__main__":
    main(sys.argv[1:])
