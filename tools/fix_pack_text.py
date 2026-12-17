"""Fixes the made-up text on the user's pack and box sprites, touching nothing else.

Reads the user's originals from reference/user_sprites/sprites/ (never changed) and writes the
fixed copies to game/assets/packs/:
- the side panels of the boxes lose their scrambled vertical letters;
- "PRPT" / "PAFT" go from the Base Set and Fossil boxes;
- Team Rocket's "EAN" becomes TEAM (box and packs);
- the Base Set 2 and Gym Challenge pack labels are redrawn in a 3x5 pixel font.

    python tools/fix_pack_text.py      -> also tools/shots/pack_text.png, before and after
"""
import os
import shutil

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "reference", "user_sprites", "sprites")
OUT = os.path.join(ROOT, "game", "assets", "packs")

GLYPHS = {
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##",
    "E": "###|#..|##.|#..|###", "G": ".##|#..|#.#|#.#|.##", "H": "#.#|#.#|###|#.#|#.#",
    "L": "#.|#.|#.|#.|##", "M": "#...#|##.##|#.#.#|#...#|#...#", "N": "#..#|##.#|#.##|#..#|#..#",
    "S": ".##|#..|.#.|..#|##.", "T": "###|.#.|.#.|.#.|.#.", "Y": "#.#|#.#|.#.|.#.|.#.",
    "2": "##.|..#|.#.|#..|###", " ": "|||",
}
# for words that don't fit: 3-wide M and N
NARROW = {"M": "#.#|###|###|#.#|#.#", "N": "##.|#.#|#.#|#.#|#.#"}


def text_width(word, glyphs=GLYPHS):
    return sum(len(glyphs[c].split("|")[0]) for c in word) + len(word) - 1


def write(a, word, x, y, colour, glyphs=GLYPHS):
    """3x5 letters, 1 pixel apart, top-left at (x, y)."""
    for ch in word:
        rows = glyphs[ch].split("|")
        for yy, row in enumerate(rows):
            for xx, c in enumerate(row):
                if c == "#":
                    a[y + yy, x + xx, :3] = colour
                    a[y + yy, x + xx, 3] = 255
        x += len(rows[0]) + 1


def lum(a):
    return a[..., :3].astype(int).sum(axis=2) / 3


def clear_side(a, x0, y0, x1, y1, tol=30):
    """The box's side panel is a plain strip: every pixel unlike the clean rows just above the
    letters takes their colour, so the scrambled letters go and the outline stays."""
    ref = a[y0 - 3:y0, x0:x1, :3].astype(float).mean(axis=0)
    block = a[y0:y1, x0:x1, :3].astype(float)
    far = np.abs(block - ref).sum(axis=2) > tol * 3 / 2
    far &= a[y0:y1, x0:x1, 3] == 255
    block[far] = np.broadcast_to(ref, block.shape)[far]
    a[y0:y1, x0:x1, :3] = block.round().astype(np.uint8)


def clear_marks(a, x0, y0, x1, y1, tol=18):
    """Rub out marks in a rectangle: each pixel unlike the colour around the rectangle takes it."""
    ring = np.concatenate([a[y0 - 1, x0:x1, :3], a[y1, x0:x1, :3], a[y0:y1, x0 - 1, :3], a[y0:y1, x1, :3]])
    ref = np.median(ring.astype(int), axis=0)
    block = a[y0:y1, x0:x1, :3].astype(int)
    mark = np.abs(block - ref).sum(axis=2) > tol * 3 / 2
    a[y0:y1, x0:x1, :3][mark] = ref.astype(np.uint8)


def team(a, x0, y0, x1, y1, tx, ty):
    """Team Rocket's small TEAM: the grey letters go (the red R stays), TEAM is written."""
    block = a[y0:y1, x0:x1].astype(int)
    r, g, b = block[..., 0], block[..., 1], block[..., 2]
    grey = (lum(block) > 70) & (r - np.minimum(g, b) < 60)
    dark = block[~grey & (lum(block) < 60)][:, :3]
    bg = np.median(dark, axis=0) if len(dark) else np.array([24, 24, 28])
    a[y0:y1, x0:x1, :3][grey] = bg.astype(np.uint8)
    write(a, "TEAM", tx, ty, (232, 232, 236))


def band_label(a, rect, word, text_colour=None):
    """Repaint a label band (x0, y0, x1, y1 inclusive border) in its own colours with `word`."""
    x0, y0, x1, y1 = rect
    inner = a[y0 + 1:y1, x0 + 1:x1, :3].astype(int)
    l = lum(inner)
    bg = np.median(inner[l <= np.percentile(l, 55)], axis=0)
    border = np.median(np.concatenate([a[y0, x0:x1 + 1, :3], a[y1, x0:x1 + 1, :3]]).astype(int), axis=0)
    if text_colour is None:
        text_colour = np.median(inner[l >= np.percentile(l, 90)], axis=0)
    a[y0:y1 + 1, x0:x1 + 1, :3] = border.astype(np.uint8)
    a[y0:y1 + 1, x0:x1 + 1, 3] = 255
    a[y0 + 1:y1, x0 + 1:x1, :3] = bg.astype(np.uint8)
    glyphs = GLYPHS
    if text_width(word) > x1 - x0 - 1:
        glyphs = dict(GLYPHS, **NARROW)
    w = text_width(word, glyphs)
    write(a, word, x0 + 1 + (x1 - x0 - 1 - w) // 2, y0 + 1 + (y1 - y0 - 1 - 5) // 2,
          tuple(int(v) for v in text_colour), glyphs)


def find_band(a, y0, y1, x_range, dark=60):
    """A label band whose border rows are y0 and y1: its ends come from the dark bottom border."""
    l = lum(a)
    xs = np.where(l[y1, x_range[0]:x_range[1]] < dark)[0] + x_range[0]
    return xs.min(), y0, xs.max(), y1


SIDES = {"base-caja": (1, 42, 10, 96), "fossil-caja": (1, 42, 10, 96), "base-2-caja": (1, 40, 10, 95),
         "rocket-caja": (1, 40, 10, 95), "gym-heroes-caja": (2, 26, 12, 82), "gym-challenge-caja": (2, 26, 12, 82)}


def fix(name, a):
    if name in SIDES:
        clear_side(a, *SIDES[name])
    if name == "base-caja":
        clear_marks(a, 84, 99, 108, 111)
    if name == "fossil-caja":
        clear_marks(a, 86, 100, 109, 111)
    if name == "rocket-caja":
        a[47:52, 75:97, :3] = a[45, 80, :3]       # what's left of the old letters, right of the R
        team(a, 74, 46, 97, 53, 78, 47)
    if name.startswith("rocket-") and name != "rocket-caja":
        team(a, 33, 43, 54, 50, 35, 44)
    if name.startswith("base-2-") and name != "base-2-caja":
        band_label(a, find_band(a, 34, 40, (6, 55)), "BASE SET 2", (248, 240, 224))
    if name.startswith("gym-challenge-") and name != "gym-challenge-caja":
        x0, y0, x1, y1 = find_band(a, 35, 39, (4, 57))
        band_label(a, (min(x0, 5), y0 - 1, max(x1, 55), y1 + 1), "GYM CHALLENGE")
    return a


def main():
    os.makedirs(OUT, exist_ok=True)
    pairs = []
    for f in sorted(os.listdir(SRC)):
        if not f.endswith(".png"):
            continue
        name = f[:-4]
        before = np.asarray(Image.open(os.path.join(SRC, f)).convert("RGBA")).copy()
        after = fix(name, before.copy())
        if (after != before).any():
            Image.fromarray(after, "RGBA").save(os.path.join(OUT, f))
            pairs.append((name, before, after))
        else:
            shutil.copy(os.path.join(SRC, f), os.path.join(OUT, f))
    # before / after, 4x
    z = 4
    W = sum(b.shape[1] * z + 12 for _n, b, _a in pairs)
    H = max(b.shape[0] for _n, b, _a in pairs) * z * 2 + 36
    sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    x = 0
    for _n, b, a in pairs:
        for k, img in enumerate((b, a)):
            im = Image.fromarray(img, "RGBA")
            im = im.resize((im.width * z, im.height * z), Image.NEAREST)
            sheet.alpha_composite(im, (x, k * (H // 2) + 6))
        x += b.shape[1] * z + 12
    shots = os.path.join(ROOT, "tools", "shots")
    os.makedirs(shots, exist_ok=True)
    sheet.save(os.path.join(shots, "pack_text.png"))
    print("fixed:", ", ".join(n for n, _b, _a in pairs))


if __name__ == "__main__":
    main()
