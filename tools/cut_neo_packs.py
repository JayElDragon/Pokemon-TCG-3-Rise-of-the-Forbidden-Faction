"""Cuts the user's Neo pack and box sheet (reference/user_sprites/neo/sheet.jpg) into one PNG per
sprite: the white around each one becomes transparent (only the white that touches the edge of
the cut, so white inside a pack stays), the full-size cut goes to reference/user_sprites/neo/crops
and a half-size copy (the size of the other sets' packs) to game/assets/packs.

    python tools/cut_neo_packs.py
"""
import os
from collections import deque

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "reference", "user_sprites", "neo", "sheet.jpg")
# the user's second sheet (2026-12-03): only these sprites are taken from it, the rest stay from the first
SRC2 = os.path.join(ROOT, "reference", "user_sprites", "neo", "sheet2.webp")
FROM_SHEET2 = {"southern-islands-caja": 16, "southern-islands-mew": 19}
CROPS = os.path.join(ROOT, "reference", "user_sprites", "neo", "crops")
OUT = os.path.join(ROOT, "game", "assets", "packs")

# left to right, top to bottom: each set is a box and three packs
NAMES = [
    "neo-genesis-caja", "neo-genesis-lugia", "neo-genesis-typhlosion", "neo-genesis-feraligatr",
    "neo-discovery-caja", "neo-discovery-umbreon", "neo-discovery-espeon", "neo-discovery-smeargle",
    "neo-revelation-caja", "neo-revelation-suicune", "neo-revelation-entei", "neo-revelation-raikou",
    "neo-destiny-caja", "neo-destiny-celebi", "neo-destiny-togetic", "neo-destiny-tyranitar",
    "southern-islands-caja", "southern-islands-mew", "southern-islands-togepi", "southern-islands-marill",
    "promos-caja", "promos-pikachu", "promos-mew", "promos-entei",
]


def runs(v, minlen=20, gap=3):
    out, start, last = [], None, None
    for i, x in enumerate(v):
        if x:
            if start is None:
                start = i
            last = i
        elif start is not None and i - last > gap:
            if last - start >= minlen:
                out.append((start, last + 1))
            start = None
    if start is not None and last - start >= minlen:
        out.append((start, last + 1))
    return out


def boxes(rgb):
    mask = rgb.min(axis=2) < 225
    out = []
    for r0, r1 in runs(mask.sum(axis=1) > 2):
        for c0, c1 in runs(mask[r0:r1].sum(axis=0) > 2):
            ys = np.where(mask[r0:r1, c0:c1].any(axis=1))[0]
            out.append((c0, r0 + ys[0], c1, r0 + ys[-1] + 1))
    return out


def cut(rgb, box):
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = x0 - 2, y0 - 2, x1 + 2, y1 + 2
    part = rgb[y0:y1, x0:x1]
    h, w, _ = part.shape
    white = (part.min(axis=2) > 200) & (part.max(axis=2) - part.min(axis=2) < 40)
    bg = np.zeros((h, w), bool)
    q = deque((y, x) for y in range(h) for x in (0, w - 1))
    q.extend((y, x) for x in range(w) for y in (0, h - 1))
    while q:
        y, x = q.popleft()
        if 0 <= y < h and 0 <= x < w and white[y, x] and not bg[y, x]:
            bg[y, x] = True
            q.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.dstack([part.astype(np.uint8), alpha]), "RGBA")
    return img.crop(img.getbbox())


def half(img):
    w, h = img.size
    rgb = img.convert("RGB").resize((w // 2, h // 2), Image.BOX)
    a = img.getchannel("A").resize((w // 2, h // 2), Image.BOX).point(lambda v: 255 if v >= 128 else 0)
    out = rgb.convert("RGBA")
    out.putalpha(a)
    return out


def main():
    rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
    found = boxes(rgb)
    rgb2 = np.asarray(Image.open(SRC2).convert("RGB")).astype(int)
    found2 = boxes(rgb2)
    assert len(found) == len(NAMES), len(found)
    os.makedirs(CROPS, exist_ok=True)
    for name, box in zip(NAMES, found):
        img = cut(rgb2, found2[FROM_SHEET2[name]]) if name in FROM_SHEET2 else cut(rgb, box)
        img.save(os.path.join(CROPS, name + ".png"))
        small = half(img)
        small.save(os.path.join(OUT, name + ".png"))
        print(name, img.size, "->", small.size)


if __name__ == "__main__":
    main()
