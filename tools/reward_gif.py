"""GIFs of the reward animations (reward_fx): a booster box opening and a medal, the cup and the crown.

    python tools/reward_gif.py   ->  tools/shots/box_opening.gif, tools/shots/medal.gif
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
import reward_fx  # noqa: E402
import booster_fx  # noqa: E402
import tcg_decks as D  # noqa: E402

bg = pygame.image.load(os.path.join("assets", "duel backgrounds", "city skyline.jpg")).convert()


def grab(fx, ms, step=60, stop=None):
    frames = []
    while clock[0] < ms and fx.active() and not (stop and stop()):
        fx.render([])
        img = Image.frombytes("RGB", screen.get_size(), pygame.image.tobytes(screen, "RGB"))
        frames.append(img.resize((320, 288), Image.NEAREST))
        clock[0] += step
    return frames


def save(frames, name, step=60):
    out = os.path.join(ROOT, "tools", "shots", name)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=step, loop=0)
    print("wrote", out, len(frames))


screen.blit(bg, (0, 0))
packs = [D.set_booster("base1") for _ in range(D.BOX_PACKS)]
box = reward_fx.BoxOpening(screen, "base1", booster_fx.BoosterOpening(screen, packs))
start = clock[0]
frames = grab(box, 6500)
save(frames, "box_opening.gif")

all_frames = []
for name, title in (("Fire", "FIRE MEDAL!"), ("Neo Ghost", "GHOST MEDAL!"), ("Cup", "CHALLENGE CUP!"), ("Crown", "CHAMPION!")):
    clock[0] += 1000
    screen.blit(bg, (0, 0))
    m = reward_fx.MedalFX(screen, name, title)
    base = clock[0]
    all_frames += grab(m, base + 3200)
save(all_frames, "medal.gif")
