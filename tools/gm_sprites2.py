"""Merle's and Maggus's walking sprites (Grandmaster Stadium), drawn at 16x16 in the game's three
sprite colours (black, skin, one accent) on TCG2 bodies, after the user's Gemini sheets (which came
out 16x22 with too many colours):
  Merle  - the blonde girl (row 21) with a high ponytail added;
  Maggus - the long-haired figure in a dark robe (row 50), hair recoloured pale blue.
Writes game/assets/npc sprites/neo/merle.png and maggus.png.

    python -I tools/gm_sprites2.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPC = os.path.join(ROOT, "game", "assets", "npc sprites")
SHEET = Image.open(os.path.join(NPC, "pokemon tcg2 sprites.png")).convert("RGBA")
K = (0, 0, 0, 255)
STEP = (0, 2, 3, 5, 7, 9)          # walking frames sit one pixel lower than the standing ones


def strip(row):
    return [SHEET.crop((i * 17 + 1, row * 17 + 1, i * 17 + 17, row * 17 + 17)).copy() for i in range(10)]


def recolour(frames, old, new):
    for f in frames:
        px = f.load()
        for y in range(16):
            for x in range(16):
                if px[x, y][3] and px[x, y][:3] == old:
                    px[x, y] = new


def overlay(f, pixels, dy, mirror, colours):
    px = f.load()
    for (x, y), ch in pixels.items():
        x = 15 - x if mirror else x
        if 0 <= y + dy < 16:
            px[x, y + dy] = colours[ch]


def save(frames, name):
    out = Image.new("RGBA", (170, 17), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.paste(f, (i * 17 + 1, 1))
    out.save(os.path.join(NPC, "neo", name + ".png"))
    print("wrote", name)


def grid(rows, x0, y0):
    return {(x0 + x, y0 + y): ch for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."}


def merle():
    f = strip(21)
    hair = (224, 192, 40, 255)
    c = {"#": K, "r": hair}
    c["s"] = (240, 216, 192, 255)
    front = grid(["..###.",     # the ponytail: tied high, swinging out to the right of the head
                  ".#rrr#",
                  "#rrrr#",
                  ".#rrr#",
                  "..#rr#",
                  "...#r#",
                  "....#."], 10, 0)
    back = grid([".#ss#.",      # the hair tie, then the tail hanging down the back
                 "......",
                 "......",
                 "......",
                 "......",
                 "......",
                 "......",
                 "......",
                 "......",
                 ".#rr#.",
                 ".#rr#.",
                 "#rrrr#",
                 ".#rr#.",
                 "..##.."], 5, 1)
    side = grid(["..###.",      # out behind the head
                 ".#rrr#",
                 "#rrrr#",
                 ".#rrr#",
                 "..#rr#",
                 "...##."], 10, 0)
    for i in range(10):
        dy = 1 if i in STEP else 0
        if i < 3:
            overlay(f[i], front, dy, False, c)
        elif i < 6:
            overlay(f[i], back, dy, False, c)
        else:
            overlay(f[i], side, dy, i >= 8, c)
    save(f, "merle")


def maggus():
    f = strip(50)
    recolour(f, (120, 64, 208), (136, 192, 240, 255))
    save(f, "maggus")


if __name__ == "__main__":
    merle()
    maggus()
