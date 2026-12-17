"""GIF of opening a pack by touch: the finger swipes across the top, the cards come out, and the
best card gets its RARE / HOLO RARE / ULTRA RARE reveal (booster_fx).

    python tools/tear_gif.py   ->  tools/shots/pack_tear.gif
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, ".")
import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))
clock = [0]
pygame.time.get_ticks = lambda: clock[0]
from PIL import Image  # noqa: E402
import booster_fx  # noqa: E402
import tcg_decks as D  # noqa: E402
from tcg.cards import CARDS  # noqa: E402

bg = pygame.image.load(os.path.join("assets", "duel backgrounds", "city skyline.jpg")).convert()
frames = []
STEP = 50


def run(o, ms, events=lambda: []):
    end = clock[0] + ms
    while clock[0] < end and o.active():
        o.render(events())
        img = Image.frombytes("RGB", screen.get_size(), pygame.image.tobytes(screen, "RGB"))
        frames.append(img.resize((320, 288), Image.NEAREST))
        clock[0] += STEP


def pack_with(best):
    p = D.set_booster(CARDS[best].set)
    p = [c for c in p if booster_fx.tier(c) == 0][:8] + [best]
    return p


errors = []
shining = next(k for k, c in CARDS.items() if c.name.startswith("Shining"))
holo = next(k for k in CARDS if booster_fx.holo(k) and CARDS[k].set == "base1")
for best in (holo, shining):
    screen.blit(bg, (0, 0))
    o = booster_fx.BoosterOpening(screen, [pack_with(best)], {best})
    run(o, 1300)                                    # drops in, shakes, then waits
    if o.torn:
        errors.append("tore by itself")
    box = o.tear_box()
    y = box.y + 60
    path = [(box.x + 40 + i * 20, y) for i in range(0, 13)]
    evs = [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=path[0])]
    evs += [pygame.event.Event(pygame.MOUSEMOTION, buttons=(1, 0, 0), pos=p, rel=(20, 0)) for p in path[1:]]
    evs.append(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=path[-1]))
    for e in evs:
        run(o, STEP, lambda e=e: [e])
    if not o.torn:
        errors.append("the swipe did not tear it")
    run(o, o.times()[2] - o.elapsed() + 900)
    clock[0] += 500

out = os.path.join(ROOT, "tools", "shots", "pack_tear.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=STEP, loop=0)
print("wrote", out, len(frames), "errors:", errors)
