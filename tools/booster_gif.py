"""Records the booster opening (game/booster_fx.py) to a GIF with a fake clock.

    python tools/booster_gif.py [out.gif] [packs]
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

CLOCK = [0]
pygame.time.get_ticks = lambda: CLOCK[0]

import booster_fx  # noqa: E402
import key_mappings as K  # noqa: E402
import tcg_decks  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tools", "shots", "booster.gif")
n_packs = int(sys.argv[2]) if len(sys.argv) > 2 else 2
rng = random.Random(7)
packs = [tcg_decks.set_booster(s, rng) for s in ("base1", "base3", "base4")[:n_packs]]
# make sure a shiny rare shows up in the first pack
if not any(booster_fx.holo(c) for c in packs[0]):
    packs[0][-1] = "base1-4"
new = set(c for p in packs for c in p[::2])

bg_path = os.path.join(ROOT, "tools", "shots", "phase3", "00_airport.png")
bg = pygame.image.load(bg_path) if os.path.exists(bg_path) else None
o = booster_fx.BoosterOpening(screen, packs, new)

FPS = 20
frames = []
script = {}   # frame -> key presses during browsing
t_browse = o.times()[2]
f_browse = t_browse * FPS // 1000 + 1
for k, b in enumerate(["right", "right", "down", "left", "down", "right"]):
    script[f_browse + 18 + k * 12] = b
script[f_browse + 18 + 6 * 12 + 20] = "affirm"

frame = 0
while o.active() and frame < 2000:
    if bg is not None and o.backdrop is None:
        screen.blit(bg, (0, 0))
    ev = []
    if frame in script:
        ev.append(pygame.event.Event(pygame.KEYDOWN, key=getattr(K, script[frame].upper())[0]))
    o.render(ev)
    if o.pack_i == 1 and 1 not in script.values():
        # the second pack: record it opening, look at the rare, then finish
        script[1] = 1
        t_b = o.times()[2]
        base = frame + t_b * FPS // 1000 + 1
        script[base + 30] = "affirm"
    img = pygame.image.tobytes(screen, "RGB")
    frames.append(Image.frombytes("RGB", (640, 576), img).quantize(128, dither=Image.Dither.NONE))
    frame += 1
    CLOCK[0] += 1000 // FPS

frames[0].save(out, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True)
print("frames:", len(frames), "->", out, os.path.getsize(out) // 1024, "KB")
for i in (8, 20, 34, 45, f_browse + 5, f_browse + 40):
    if i < len(frames):
        frames[i].save(out.replace(".gif", "_%03d.png" % i))
