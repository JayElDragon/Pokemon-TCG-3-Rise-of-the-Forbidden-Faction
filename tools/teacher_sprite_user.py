"""Malinda's teacher walking sprite from the user's own drawing (2026-12-09), made on the enlarged
grid they were given (10 frames 17 cells apart under a header); they made her 18 pixels tall.

Each grid cell is read as one pixel (the median of the cell, snapped to the drawing's own colours).
The glasses and the brooch were drawn finer than a pixel: they are kept at screen resolution (each
pixel is 4x4 on screen), so the result is a strip of 64x72 frames (68 px apart), not 16x16; the
game draws a frame taller than 64 upwards from the tile (characters.Character.draw).
Writes game/assets/npc sprites/neo/malinda_teacher_hd.png.

    python tools/teacher_sprite_user.py
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "teacher_sprite_src", "malinda_maestra_user.webp")
OUT = os.path.join(ROOT, "game", "assets", "npc sprites", "neo", "malinda_teacher_hd.png")
im = Image.open(SRC).convert("RGB")
W, H = im.size
PX = W / 170
TOP = 22.0                      # the grid line under the header
PY = PX                         # square cells
ROWS = 18                       # her height in pixels

BG = (56, 70, 62)
# the drawing's colours (cell medians, rounded); the transparent background is BG
PAL = {"k": (0, 0, 0), "s": (250, 222, 196), "w": (250, 250, 250), "p": (140, 112, 172),
       "v": (66, 50, 82), "b": (104, 56, 168), "g": (60, 40, 44)}


def near(c, keys):
    return min(keys, key=lambda k: sum((a - b) ** 2 for a, b in zip(c, PAL[k] if k != "." else BG)))


def cell(cx, cy):
    """The colour most of the cell is painted in (thin lines drawn over it don't count)."""
    xs = range(int(cx * PX + 2), int((cx + 1) * PX - 2))
    ys = range(int(TOP + cy * PY + 2), min(H, int(TOP + (cy + 1) * PY - 2)))
    votes = {}
    for x in xs:
        for y in ys:
            k = near(im.getpixel((x, y)), [".", "k", "s", "w", "p", "v", "b"])
            votes[k] = votes.get(k, 0) + 1
    return max(votes, key=votes.get)


def build():
    out = Image.new("RGBA", (680, ROWS * 4), (0, 0, 0, 0))
    for f in range(10):
        for cy in range(1, ROWS + 1):
            for cx in range(1, 17):
                gx = f * 17 + cx
                base = cell(gx, cy)
                for sy in range(4):
                    for sx in range(4):
                        c = base
                        # this quarter of the cell, in the drawing
                        x0, x1 = (gx + sx / 4) * PX, (gx + (sx + 1) / 4) * PX
                        y0, y1 = TOP + (cy + sy / 4) * PY, TOP + (cy + (sy + 1) / 4) * PY
                        pts = [im.getpixel((x, y)) for x in range(int(x0) + 1, max(int(x0) + 2, int(x1)))
                               for y in range(int(y0) + 1, max(int(y0) + 2, min(H, int(y1))))]
                        # fine detail drawn inside a cell: the glasses' lines on the face,
                        # the brooch on the cardigan
                        dark = sum(1 for q in pts if sum(q) < 300) / len(pts)
                        purple = sum(1 for q in pts if near(q, ["p", "w", "v", "b", "k"]) == "b") / len(pts)
                        if False and base in ("s", "w") and dark >= 0.2:
                            c = "g"         # the thin glasses lines: left out, they came out as dots (user)
                        elif False and base in ("p", "w", "v") and purple >= 0.5:   # brooch: whole pixels only
                            c = "b"
                        if c != ".":
                            out.putpixel((f * 68 + 4 + (cx - 1) * 4 + sx, (cy - 1) * 4 + sy), PAL[c] + (255,))
    out.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
