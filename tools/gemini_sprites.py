"""Walking sprites the user made with Gemini: one strip of 10 frames on flat magenta (about 2816x352,
each pixel of the art a square of roughly 14 px, saved as JPEG). Each one becomes an HD strip like
tools/user_sprites.py writes: frames 64 px wide at screen size (4x), 68 px apart, feet at the bottom,
as map_npcs loads with sprite_sheet = ("hd", name).

The art's pixel size is measured from the picture (where the colour changes line up with a grid from
each frame's corner), each grid cell takes its most common colour, the colours are snapped to the strip's own few colours, and
the magenta becomes transparent. Sources are copied to tools/art/gemini_sprites/ the first time.

    python -I tools/gemini_sprites.py
"""
import os
import shutil

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "gemini_sprites")
OUT = os.path.join(ROOT, "game", "assets", "npc sprites", "neo")
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop", "Sprites")

# game strip -> the user's file
SPRITES = {
    "benji_hd": "pupil benjj.jfif",
    "rosa_hd": "pupil rosa.jfif",
    "vanillicci_hd": "king.jfif",
    "rolando_hd": "rolando.jfif",        # this one was in Desktop/sprite malinda maestra
    "jay_hd": "jay.jpg",                 # the user as themself, for the end of the credits (sent in chat)
}
COLOURS = 14
# the art's pixel size where the measurement picks a wrong one (checked by eye against 12-17)
PIXEL = {"jay_hd": 12.0, "benji_hd": 13.0, "vanillicci_hd": 13.0, "rolando_hd": 14.0}


def is_bg(p):
    return p[0] > 170 and p[2] > 170 and p[1] < 110


def diff(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def frame_boxes(im):
    """The 10 frames' boxes round their art (rows/columns with a few non-magenta pixels)."""
    W, H = im.size
    px = im.load()
    boxes = []
    for k in range(10):
        x0, x1 = int(k * W / 10), int((k + 1) * W / 10)
        cols = [x for x in range(x0, x1) if sum(1 for y in range(0, H, 2) if not is_bg(px[x, y])) >= 3]
        rows = [y for y in range(H) if sum(1 for x in range(x0, x1, 2) if not is_bg(px[x, y])) >= 3]
        boxes.append((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1))
    return boxes


def grid(im, boxes):
    """The art's pixel size: the one (13-17.5 px) that lines the colour changes up best with a grid
    starting at each frame's top-left corner."""
    px = im.load()
    edges = []                                          # (distance from the frame's left/top, axis)
    for x0, y0, x1, y1 in boxes:
        for j in range(y0, y1, 3):
            for i in range(x0, x1 - 1):
                if diff(px[i, j], px[i + 1, j]) > 120:
                    edges.append(i + 1 - x0)
        for i in range(x0, x1, 3):
            for j in range(y0, y1 - 1):
                if diff(px[i, j], px[i, j + 1]) > 120:
                    edges.append(j + 1 - y0)
    scores = []
    for c10 in range(130, 176):
        c = c10 / 10
        hit = sum(1 for e in edges if min(e % c, c - e % c) < 2.0)
        scores.append((hit / len(edges), c))
    top = max(scores)[0]
    return max(c for sc, c in scores if sc >= top * 0.97)


def cell_colour(im, x0, y0, c):
    px = im.load()
    W, H = im.size
    ps = [px[x, y] for x in range(int(x0 + c * 0.25), int(x0 + c * 0.75))
          for y in range(int(y0 + c * 0.25), int(y0 + c * 0.75)) if 0 <= x < W and 0 <= y < H]
    if not ps:
        return None
    bg = sum(1 for p in ps if is_bg(p))
    if bg * 2 > len(ps):
        return None
    ps = sorted((p for p in ps if not is_bg(p)), key=sum)
    return ps[len(ps) // 2]


def convert(path, pixel=None):
    im = Image.open(path).convert("RGB")
    boxes = frame_boxes(im)
    c = pixel or grid(im, boxes)
    frames = []
    for x0, y0, x1, y1 in boxes:
        cols, rows = max(1, round((x1 - x0) / c)), max(1, round((y1 - y0) / c))
        cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
        cells = [[cell_colour(im, x0 + i * cw, y0 + j * ch, min(cw, ch)) for i in range(cols)] for j in range(rows)]
        frames.append(cells)
    # snap every frame to the strip's own colours
    allc = [p for f in frames for row in f for p in row if p is not None]
    sample = Image.new("RGB", (len(allc), 1))
    sample.putdata(allc)
    pal = sample.quantize(COLOURS, method=Image.Quantize.MEDIANCUT)
    colours = [tuple(pal.getpalette()[i * 3:i * 3 + 3]) for i in range(COLOURS)]
    snapped = []
    for cells in frames:
        f = Image.new("RGBA", (len(cells[0]), len(cells)), (0, 0, 0, 0))
        for j, row in enumerate(cells):
            for i, p in enumerate(row):
                if p is not None:
                    f.putpixel((i, j), min(colours, key=lambda q: diff(q, p)) + (255,))
        snapped.append(f)
    h = max(f.height for f in snapped)
    out = Image.new("RGBA", (680, h * 4), (0, 0, 0, 0))
    for k, f in enumerate(snapped):
        f = f.resize((f.width * 4, f.height * 4), Image.NEAREST)
        out.paste(f, (k * 68 + 4 + (64 - f.width) // 2, h * 4 - f.height), f)
    return out, c, [f.size for f in snapped]


if __name__ == "__main__":
    os.makedirs(SRC, exist_ok=True)
    for name, f in SPRITES.items():
        src = os.path.join(SRC, name + "_src.jpg")
        if not os.path.exists(src):
            shutil.copy(os.path.join(DESKTOP, f), src)
        strip, c, sizes = convert(src, PIXEL.get(name))
        strip.save(os.path.join(OUT, name + ".png"))
        print("wrote", name, "pixel %.1f" % c, sizes)
