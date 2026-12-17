"""The ten credits scenes (credits_art.py) as they move in the credits: tools/shots/credits_scenes.gif,
plus tools/shots/credits_scenes_check.png (frames 0, 120, 240 of each scene, to look at them still)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, os.getcwd())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))
import credits  # noqa: E402
import credits_art as A  # noqa: E402

LENGTH = credits.HOLD + 2 * credits.FADE
STEP = 3
PAPER = credits.PAPER


def frame(n, t):
    c = pygame.Surface((A.W, A.H))
    c.fill(A.WHITE)
    A.PICTURES[n - 1](c, t)
    c = pygame.transform.scale(c, (A.W * 2, A.H * 2))
    return Image.frombytes("RGB", c.get_size(), pygame.image.tobytes(c, "RGB"))


frames = []
for n in range(1, 11):
    for t in range(0, LENGTH, STEP):
        im = frame(n, t)
        w = 1 - t / credits.FADE if t < credits.FADE else max(0, (t - (LENGTH - credits.FADE)) / credits.FADE)
        if w > 0:
            im = Image.blend(im, Image.new("RGB", im.size, PAPER), w)
        frames.append(im)
out = os.path.join(ROOT, "tools", "shots", "credits_scenes.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=1000 * STEP // 60, loop=0)
check = Image.new("RGB", (3 * 320 + 16, 10 * 288 + 72), (40, 40, 40))
for n in range(1, 11):
    for k, t in enumerate((0, 120, 240)):
        check.paste(frame(n, t), (k * 328, (n - 1) * 296))
check.save(os.path.join(ROOT, "tools", "shots", "credits_scenes_check.png"))
print(out, len(frames))
