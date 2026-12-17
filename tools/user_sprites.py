"""Walking sprites the user drew on the enlarged sprite grid (2026-12-09): one picture per character,
10 frames 17 cells apart under a header, saved at 2000x250 (cells about 11.8 px).

Each cell is one pixel: its most common colour, snapped to the picture's own colours (found by
grouping the cells), the grid's background left transparent. The result is a strip of 64-px-wide
frames at screen size (4x), 68 px apart, 80 px tall (20 rows of the grid, feet at the bottom), as
map_npcs loads with sprite_sheet = ("hd", name). Sources in tools/art/user_sprites/.

    python tools/user_sprites.py [name ...]
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "user_sprites")
OUT = os.path.join(ROOT, "game", "assets", "npc sprites", "neo")
BG = (56, 70, 62)
ROWS = 20          # grid rows 0-19: Kit's hair pokes into the top gap, the feet reach the picture's bottom edge
TOP = 22.0


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def cell_pixels(im, gx, cy, px):
    W, H = im.size
    xs = range(int(gx * px + 2), int((gx + 1) * px - 2))
    ys = range(int(TOP + cy * px + 2), min(H, int(TOP + (cy + 1) * px - 2)))
    return [im.getpixel((x, y)) for x in xs for y in ys]


def mode_colour(pixels):
    """The colour most of the cell has: the median of the biggest group of similar pixels."""
    groups = []
    for p in pixels:
        for g in groups:
            if dist(g[0], p) < 40 ** 2:
                g.append(p)
                break
        else:
            groups.append([p])
    big = max(groups, key=len)
    return tuple(sorted(c[i] for c in big)[len(big) // 2] for i in range(3))


def convert(name):
    im = Image.open(os.path.join(SRC, name + ".jpg")).convert("RGB")
    px = im.size[0] / 170
    cells = {}
    for f in range(10):
        for cy in range(0, ROWS):
            for cx in range(1, 17):
                c = mode_colour(cell_pixels(im, f * 17 + cx, cy, px))
                if dist(c, BG) > 28 ** 2:
                    cells[(f, cx, cy)] = c
    # the picture's own colours: group what the cells hold, each group's average is the colour
    palette = []
    for c in cells.values():
        for g in palette:
            if dist(g[0], c) < 34 ** 2:
                g[1].append(c)
                break
        else:
            palette.append([c, [c]])
    colours = []
    for _, members in palette:
        avg = tuple(sum(m[i] for m in members) // len(members) for i in range(3))
        if max(avg) < 40:
            avg = (0, 0, 0)          # the outline is pure black, as in the game's own sprites
        colours.append(avg)
    out = Image.new("RGBA", (680, ROWS * 4), (0, 0, 0, 0))
    for (f, cx, cy), c in cells.items():
        col = min(colours, key=lambda k: dist(k, c)) + (255,)
        for sy in range(4):
            for sx in range(4):
                out.putpixel((f * 68 + 4 + (cx - 1) * 4 + sx, cy * 4 + sy), col)
    out.save(os.path.join(OUT, name + "_hd.png"))
    print("wrote", name, "colours:", len(colours))


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".jpg"))
    for n in names:
        convert(n)
