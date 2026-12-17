"""All ten credits pictures (credits_art.py) on one sheet: tools/shots/credits_pictures.png."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, os.getcwd())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))
import credits_art as A  # noqa: E402

scale = int(sys.argv[1]) if len(sys.argv) > 1 else 3
sheet = pygame.Surface((5 * (A.W * scale + 8), 2 * (A.H * scale + 8)))
sheet.fill((40, 40, 40))
for n in range(1, 11):
    c = pygame.Surface((A.W, A.H))
    c.fill(A.WHITE)
    A.PICTURES[n - 1](c)
    i = n - 1
    sheet.blit(pygame.transform.scale(c, (A.W * scale, A.H * scale)),
               ((i % 5) * (A.W * scale + 8), (i // 5) * (A.H * scale + 8)))
out = os.path.join(ROOT, "tools", "shots", "credits_pictures.png")
pygame.image.save(sheet, out)
print(out)
