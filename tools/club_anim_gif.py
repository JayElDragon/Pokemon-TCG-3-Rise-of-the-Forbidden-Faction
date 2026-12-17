"""GIF of the animated club rooms (map_anim): each map's picture with its effects running, no game needed.

    python tools/club_anim_gif.py OUT.gif FireClub FireClubLobby FireClubLounge
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, os.path.join(ROOT, "game"))

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
pygame.display.set_mode((640, 576))
import map_anim  # noqa: E402
import mapinfo  # noqa: E402

out, names = sys.argv[1], sys.argv[2:]
SCALE, H = 0.5, 512
maps = []
for n in names:
    cls = getattr(mapinfo, n, None) or (mapinfo.LOUNGES.get(n.replace("ClubLounge", "")) if hasattr(mapinfo, "LOUNGES") else None)
    if cls is None:
        print("no map", n)
        continue
    m = cls() if isinstance(cls, type) else cls
    maps.append(m)
frames = []
for t in range(48):
    row = []
    for m in maps:
        bg = m.bg_image
        surf = bg.copy()
        map_anim._tick[0] = t * 2 - 1
        map_anim.draw(surf, m, 0, 0)
        k = H / surf.get_height()
        row.append(pygame.transform.scale(surf, (int(surf.get_width() * k), H)))
    w = sum(r.get_width() for r in row) + 8 * (len(row) - 1)
    canvas = pygame.Surface((w, H))
    canvas.fill((20, 20, 30))
    x = 0
    for r in row:
        canvas.blit(r, (x, 0))
        x += r.get_width() + 8
    frames.append(Image.frombytes("RGB", canvas.get_size(), pygame.image.tobytes(canvas, "RGB")))
pal = frames[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
q[0].save(out, save_all=True, append_images=q[1:], duration=66, loop=0)
print(out, len(q), "frames", q[0].size)
