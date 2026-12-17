"""Moves the parts of room pictures that were drawn 8 px off the 16 px walking grid back onto it.

- Airport (both sides): the plane gate (rope posts, carpet, gap in the wall) was drawn 8 px low;
  the gate's cells are rows 6-7, so the whole gate moves up 8 px.
- FF base entrance: the wall ended half way into row 2, which is walkable; the picture moves up 8 px
  and the dirt at the bottom is repeated.

The originals are kept in tools/art/map_originals/ and every run starts from them.

    python tools/fix_map_grid.py
"""
import os
import shutil

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "game", "assets", "maps")
KEEP = os.path.join(ROOT, "tools", "art", "map_originals")


def original(name):
    src = os.path.join(KEEP, name)
    if not os.path.exists(src):
        os.makedirs(KEEP, exist_ok=True)
        shutil.copy(os.path.join(MAPS, name), src)
    return Image.open(src).convert("RGB")


def lift(im, box, by=8):
    """Moves the pixels in box up by `by`; the bottom strip keeps the original pixels."""
    x0, y0, x1, y1 = box
    out = im.copy()
    out.paste(im.crop((x0, y0 + by, x1, y1)), (x0, y0))
    return out


def carpet_to_cell(im, border_x, step):
    """The carpet began half a cell early: floor goes over that half, the white edge moves in."""
    px = im.load()
    edge = px[border_x, 100]
    for y in range(96, 128):
        for i in range(8):
            px[border_x + step * i, y] = px[border_x + step * i - step * 8, y]
        if px[border_x + step * 9, y][0] > 240 and px[border_x + step * 9, y][1] < 160:
            px[border_x + step * 8, y] = edge
    return im


def airport():
    tcg = lift(original("airport tcg side.png"), (136, 72, 192, 160))
    carpet_to_cell(tcg, 136, 1).save(os.path.join(MAPS, "airport tcg side.png"))
    neo = lift(original("airport neo side.png"), (0, 72, 56, 160))
    carpet_to_cell(neo, 55, -1).save(os.path.join(MAPS, "airport neo side.png"))


def ff_entrance():
    im = original("FF entrance.png")
    w, h = im.size
    out = Image.new("RGB", (w, h))
    out.paste(im.crop((0, 8, w, h)), (0, 0))
    out.paste(im.crop((0, h - 16, w, h - 8)), (0, h - 8))
    out.save(os.path.join(MAPS, "FF entrance.png"))


if __name__ == "__main__":
    airport()
    ff_entrance()
    print("done")
