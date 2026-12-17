"""Hand fixes on the user's box sprites (user, 2026-12-09): Blaine's red glasses and white
moustache (Gym Challenge).
The untouched originals are in tools/art/box_originals; this always starts from them.

    python tools/fix_boxes.py
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "box_originals")
DST = os.path.join(ROOT, "game", "assets", "packs")

INK = (28, 22, 34, 255)
WHITE = (248, 248, 240, 255)


def paint(name, pixels):
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    for (x, y), c in pixels.items():
        im.putpixel((x, y), c)
    im.save(os.path.join(DST, name))


def skin(im, x, y):
    return im.getpixel((x, y))


# Fossil (Aerodactyl's eye) and Gym Heroes (Misty's eyes): the user rejected the first try; originals kept.

# Gym Challenge: Blaine's round red sunglasses and his white moustache
FRAME = (40, 16, 20, 255)
LENS = (204, 40, 40, 255)
SHINE = (255, 150, 140, 255)
GREY = (196, 196, 192, 255)
px = {}
for x in (25, 28, 29, 30, 31, 34):
    px[(x, 67)] = FRAME
for x in (25, 28, 31, 34):
    px[(x, 68)] = FRAME
for x in (26, 27, 32, 33):
    px[(x, 66)] = FRAME
    px[(x, 69)] = FRAME
px.update({(26, 67): SHINE, (27, 67): LENS, (26, 68): LENS, (27, 68): LENS,
           (32, 67): SHINE, (33, 67): LENS, (32, 68): LENS, (33, 68): LENS})
for x in range(27, 34):
    px[(x, 73)] = WHITE
px.update({(26, 74): GREY, (27, 74): WHITE, (28, 74): GREY, (32, 74): GREY, (33, 74): WHITE, (34, 74): GREY})
paint("gym-challenge-caja.png", px)
print("done")
