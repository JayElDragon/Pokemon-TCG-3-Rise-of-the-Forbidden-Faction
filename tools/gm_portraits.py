"""The four Neo Grandmasters' portraits: the user's Gemini pictures (tools/art/grandmasters/<name>_src.jpg,
1024px on a 48-cell grid) turned into 48x48 PNGs in game/assets/duellists/neo/<name>.png.
Each cell takes the median colour of its middle 11x11 pixels; colours closer than 14 are merged
(never snapped to a palette, so nothing shifts).

    python -I tools/gm_portraits.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "grandmasters")
OUT = os.path.join(ROOT, "game", "assets", "duellists", "neo")
NAMES = ("krona", "merle", "lucky", "maggus")
CELLS, NEAR = 48, 14


def median(block):
    px = list(block.get_flattened_data())
    return tuple(sorted(p[i] for p in px)[len(px) // 2] for i in range(3))


def merge(colours):
    """Map every colour to the most common colour within NEAR of it."""
    count = {}
    for c in colours:
        count[c] = count.get(c, 0) + 1
    keep, out = [], {}
    for c in sorted(count, key=count.get, reverse=True):
        for k in keep:
            if sum((a - b) ** 2 for a, b in zip(c, k)) < NEAR * NEAR:
                out[c] = k
                break
        else:
            keep.append(c)
            out[c] = c
    return [out[c] for c in colours]


def convert(src):
    img = Image.open(src).convert("RGB")
    p = img.width / CELLS
    cells = []
    for y in range(CELLS):
        for x in range(CELLS):
            cx, cy = int(x * p) + 5, int(y * p) + 5
            cells.append(median(img.crop((cx, cy, cx + 11, cy + 11))))
    out = Image.new("RGB", (CELLS, CELLS))
    out.putdata(merge(cells))
    return out


if __name__ == "__main__":
    for n in NAMES:
        path = os.path.join(SRC, n + "_src.jpg")
        if os.path.exists(path):
            convert(path).save(os.path.join(OUT, n + ".png"))
            print("wrote", n)
