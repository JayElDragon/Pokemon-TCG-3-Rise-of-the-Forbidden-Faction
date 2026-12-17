"""Pixel art for the title screen (game/title_screen.py), drawn pixel by pixel at Game Boy Color
size (the screen is 160x144) and written as separate transparent PNGs to game/assets/title/:

    logo_pokemon.png      the POKEMON lettering (yellow, gold underside, blue outline, shadow)
    logo_tcg.png          the TRADING CARD GAME plate
    three.png             the big 3
    pokeball.png          the ball in the middle
    energy_<type>_<size>.png   the eight energies at 16, 14 and 12 pixels (near, middle, far)
    sparkle_<colour>_<n>.png   four-point stars, three frames, white and gold
    press_start.png, subtitle.png   the texts
    credit_jay.png, credit_brendan.png   the two credits, bold cream with a black outline, in our own 5x7 pixel font

The background (bg_frame.png, bg_palette.png) comes from the user's picture (tools/title_bg.py),
and so do logo_pokemon.png, logo_tcg.png and pokeball.png (tools/title_user_art.py); the old hand-drawn
versions below are kept but no longer written.

Every shape is written out below as a grid ('#' = a pixel); the circles of the ball and of the
energies are traced with a pixel circle and shaded by hand-picked rules. Nothing is scaled.

    python tools/title_art.py            (also writes tools/shots/title_gif/art_sheet.png at x4)
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "game", "assets", "title")
SHEET = os.path.join(ROOT, "tools", "shots", "title_gif", "art_sheet.png")

CLEAR = (0, 0, 0, 0)
INK = (24, 24, 40, 255)
WHITE = (248, 248, 248, 255)
NAVY = (32, 48, 136, 255)
SHADOW = (16, 24, 80, 255)
BLUE = (64, 120, 224, 255)
SKY = (168, 200, 248, 255)
YELLOW = (248, 216, 56, 255)
GOLD = (224, 152, 24, 255)
PALE = (248, 248, 176, 255)
RED = (224, 48, 40, 255)
DARK_RED = (152, 24, 32, 255)
PINK = (248, 144, 120, 255)
GREY = (176, 176, 192, 255)
DARK_GREY = (112, 112, 136, 255)


def grid(rows):
    return [r.replace(" ", "") for r in rows.strip("\n").split("\n")]


def paint(img, rows, x0, y0, colour, char="#"):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == char:
                img.putpixel((x0 + x, y0 + y), colour)


def outline(img, colour, width=1, diagonal=True):
    """Ring every opaque pixel with `colour` on the transparent ones around it."""
    w, h = img.size
    src = img.copy()
    px = src.load()
    for _ in range(width):
        cur = img.copy()
        cp = cur.load()
        for y in range(h):
            for x in range(w):
                if cp[x, y][3]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (-1, -1), (1, -1), (-1, 1)) if diagonal else ()):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and cp[nx, ny][3]:
                        img.putpixel((x, y), colour)
                        break
    del px
    return img


def drop_shadow(img, colour, dx, dy):
    w, h = img.size
    out = Image.new("RGBA", (w + dx, h + dy), CLEAR)
    sh = Image.new("RGBA", img.size, CLEAR)
    for y in range(h):
        for x in range(w):
            if img.getpixel((x, y))[3]:
                sh.putpixel((x, y), colour)
    out.alpha_composite(sh, (dx, dy))
    out.alpha_composite(img, (0, 0))
    return out


def trim(img):
    return img.crop(img.getbbox())


# =============================================================================================
# POKEMON lettering: chunky 3-pixel strokes, 15 rows, the E carries its accent above the line.
# The letters ride a gentle arch (the middle ones sit higher).
# =============================================================================================
LETTERS = {
    "P": grid("""
##########.
###########
###.....###
###.....###
###.....###
###....####
##########.
#########..
###........
###........
###........
###........
###........
###........
###........
"""),
    "O": grid("""
..#######..
.#########.
####...####
###.....###
###.....###
###.....###
###.....###
###.....###
###.....###
###.....###
###.....###
###.....###
####...####
.#########.
..#######..
"""),
    "K": grid("""
###.....###
###....###.
###...###..
###..###...
###.###....
######.....
#####......
#####......
######.....
###.###....
###..###...
###...###..
###....###.
###.....###
###.....###
"""),
    "E": grid("""
......###
.....###.
....###..
.........
#########
#########
###......
###......
###......
###......
#######..
#######..
###......
###......
###......
###......
###......
#########
#########
"""),
    "M": grid("""
###.......###
####.....####
#####...#####
######.######
###.#####.###
###..###..###
###...#...###
###.......###
###.......###
###.......###
###.......###
###.......###
###.......###
###.......###
###.......###
"""),
    "N": grid("""
####.....###
#####....###
######...###
###.###..###
###.###..###
###..###.###
###..###.###
###...######
###...######
###....#####
###.....####
###......###
###......###
###......###
###......###
"""),
}
ARCH = [4, 2, 1, 0, 1, 2, 4]          # how far each letter sits below the top of the arch
WORD = "POKEMON"


def logo_pokemon():
    gap = 2
    widths = [len(LETTERS[c][0]) for c in WORD]
    w = sum(widths) + gap * (len(WORD) - 1)
    body_h = 15
    top = 4                                # room for the accent
    h = top + body_h + max(ARCH)
    fill = Image.new("RGBA", (w, h), CLEAR)
    x = 0
    for i, c in enumerate(WORD):
        rows = LETTERS[c]
        y = top + ARCH[i] - (len(rows) - body_h)
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                if ch != "#":
                    continue
                line = ry - (len(rows) - body_h)          # 0..14 inside the letter's body
                col = YELLOW
                if line >= 11:
                    col = GOLD                              # the underside in gold
                elif line in (0, 1) and line >= 0:
                    col = PALE if line == 0 else YELLOW     # a pale top edge
                fill.putpixel((x + rx, y + ry), col)
        x += widths[i] + gap
    img = Image.new("RGBA", (w + 6, h + 6), CLEAR)
    img.alpha_composite(fill, (3, 3))
    outline(img, NAVY, 2)
    img = drop_shadow(img, SHADOW, 1, 2)
    return trim(img)


# =============================================================================================
# Our 5x7 pixel font (lowercase with descenders), proportional, one pixel between letters
# =============================================================================================
FONT = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".###.|#...#|#....|.###.|....#|#...#|.###.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "a": "....|....|.##.|...#|.###|#..#|.###",
    "b": "#...|#...|###.|#..#|#..#|#..#|###.",
    "c": "....|....|.##.|#..#|#...|#..#|.##.",
    "d": "...#|...#|.###|#..#|#..#|#..#|.###",
    "e": "....|....|.##.|#..#|####|#...|.###",
    "f": ".##|#..|###|#..|#..|#..|#..",
    "g": "....|....|.###|#..#|#..#|#..#|.###|...#|.##.",
    "h": "#...|#...|###.|#..#|#..#|#..#|#..#",
    "i": "#|.|#|#|#|#|#",
    "l": "#.|#.|#.|#.|#.|#.|.#",
    "m": ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#",
    "n": "....|....|###.|#..#|#..#|#..#|#..#",
    "o": "....|....|.##.|#..#|#..#|#..#|.##.",
    "r": "...|...|#.#|##.|#..|#..|#..",
    "s": "....|....|.###|#...|.##.|...#|###.",
    "t": ".#.|.#.|###|.#.|.#.|.#.|..#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "k": "#...|#...|#..#|#.#.|##..|#.#.|#..#",
    "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.",
    "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "y": "....|....|#..#|#..#|#..#|#..#|.###|...#|.##.",
    "-": "...|...|...|###|...|...|...",
    " ": "...|...|...|...|...|...|...",
}


def text(s, colour, ring=None, shadow=None):
    glyphs = [FONT[c].split("|") for c in s]
    w = sum(len(g[0]) for g in glyphs) + len(glyphs) - 1
    h = 9
    pad = 1 if ring else 0
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), CLEAR)
    x = pad
    for g in glyphs:
        paint(img, g, x, pad, colour)
        x += len(g[0]) + 1
    if ring:
        outline(img, ring, 1, diagonal=False)
    if shadow:
        img = drop_shadow(img, shadow, 1, 1)
    return img.crop((0, 0, img.width, max(y for y in range(img.height)
                                          if any(img.getpixel((x, y))[3] for x in range(img.width))) + 1))


def bold(s, fill, ring):
    """The credits, in the style of the user's mock-up: thick cream letters (every stroke doubled
    sideways) with a solid black outline."""
    glyphs = [FONT[c].split("|") for c in s]
    w = sum(len(g[0]) + 1 for g in glyphs) + len(glyphs) - 1
    img = Image.new("RGBA", (w + 2, 11), CLEAR)
    x = 1
    for g in glyphs:
        paint(img, g, x, 1, fill)
        paint(img, g, x + 1, 1, fill)
        x += len(g[0]) + 2
    outline(img, ring, 1)
    return img.crop(img.getbbox())


def logo_tcg():
    words = text("TRADING CARD GAME", RED)
    words = words.crop(words.getbbox())
    w, h = words.width + 8, words.height + 5
    img = Image.new("RGBA", (w + 2, h + 3), CLEAR)
    for y in range(h):                             # the plate: navy rim, white face, sky underline
        for x in range(w):
            edge = x in (0, w - 1) or y in (0, h - 1)
            img.putpixel((x, y), NAVY if edge else WHITE)
    for x in range(2, w - 2):
        img.putpixel((x, h - 2), SKY)
    for x in range(2, w + 2):                      # a hard shadow right and below
        img.putpixel((x, h), SHADOW)
        img.putpixel((x, h + 1), SHADOW)
    for y in range(2, h):
        img.putpixel((w, y), SHADOW)
        img.putpixel((w + 1, y), SHADOW)
    img.alpha_composite(words, (4, 2))
    return img


THREE = grid("""
.########.
##########
###....###
.......###
.......###
....#####.
....#####.
.......###
.......###
.......###
###....###
##########
.########.
""")


def three():
    img = Image.new("RGBA", (16, 19), CLEAR)
    for y, row in enumerate(THREE):
        for x, ch in enumerate(row):
            if ch == "#":
                img.putpixel((3 + x, 3 + y), PINK if y == 0 else (DARK_RED if y >= 11 else RED))
    outline(img, WHITE, 1)
    outline(img, NAVY, 1)
    return trim(drop_shadow(img, SHADOW, 1, 1))


# =============================================================================================
# Circles: the ball and the energies
# =============================================================================================
def disc(d):
    """Pixels of a filled circle of diameter d."""
    r = d / 2.0
    return {(x, y) for y in range(d) for x in range(d)
            if (x + 0.5 - r) ** 2 + (y + 0.5 - r) ** 2 <= r * r - 0.3 * r}


def rim(pix):
    return {(x, y) for (x, y) in pix
            if any((x + dx, y + dy) not in pix for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def pokeball(d=36):
    img = Image.new("RGBA", (d, d), CLEAR)
    pix = disc(d)
    edge = rim(pix)
    c = d / 2.0
    for (x, y) in pix:
        dx, dy = x + 0.5 - c, y + 0.5 - c
        if (x, y) in edge:
            col = INK
        elif abs(dy) <= 1.6:
            col = INK                               # the band
        elif dy < 0:
            col = RED
            if dx + dy > c * 0.55 and dx * dx + dy * dy > (c * 0.72) ** 2:
                col = DARK_RED                      # shade toward the lower right of the top half
        else:
            col = WHITE
            if dx + dy > c * 0.62 and dx * dx + dy * dy > (c * 0.7) ** 2:
                col = GREY
        img.putpixel((x, y), col)
    # the shine on the red: a short arc and a dot, upper left
    for (x, y) in ((8, 7), (9, 6), (10, 5), (11, 5), (7, 8), (7, 9), (9, 9)):
        img.putpixel((x, y), PINK if (x, y) == (9, 9) else WHITE)
    # the button: ink ring, white face, grey inner ring
    b = disc(12)
    for (x, y) in b:
        img.putpixel((x + int(c) - 6, y + int(c) - 6), INK)
    for (x, y) in disc(8):
        img.putpixel((x + int(c) - 4, y + int(c) - 4), WHITE)
    for (x, y) in rim(disc(6)):
        img.putpixel((x + int(c) - 3, y + int(c) - 3), GREY)
    return img


ENERGY_COLOURS = {   # face, shade, light
    "fire": ((232, 64, 40), (168, 24, 24), (248, 144, 104)),
    "water": ((56, 144, 232), (24, 88, 176), (152, 208, 248)),
    "leaf": ((72, 184, 72), (32, 120, 48), (168, 232, 128)),
    "lightning": ((248, 208, 48), (208, 144, 16), (248, 240, 168)),
    "psychic": ((176, 96, 224), (112, 48, 160), (224, 176, 248)),
    "fighting": ((224, 120, 48), (160, 72, 24), (248, 184, 120)),
    "darkness": ((64, 120, 136), (32, 64, 80), (128, 176, 184)),
    "metal": ((184, 184, 196), (120, 120, 136), (240, 240, 248)),
}

# glyphs: 10x10 for the 16 and 14 pixel energies, 7x7 for the 12 pixel ones
BIG = {
    "fire": """
....#.....
....##....
...###....
...####.#.
..#######.
.###.####.
.##..####.
.##...###.
..##.###..
...####...
""",
    "water": """
......#...
.....##...
....###...
...####...
..######..
.#######..
.##.#####.
.##..####.
..##.###..
...####...
""",
    "leaf": """
.......###
.....#####
....######
...##.####
..##.#####
.##.#####.
.#.#####..
.######...
#.####....
#.........
""",
    "lightning": """
.....####.
....####..
...####...
..####....
.########.
....####..
...####...
..###.....
.##.......
.#........
""",
    "psychic": """
..........
...####...
.##....##.
#...##...#
#..####..#
#..####..#
#...##...#
.##....##.
...####...
..........
""",
    "fighting": """
..........
.##.##.##.
.##.##.##.
.########.
.########.
.#.......#
.########.
..#######.
..######..
..........
""",
    "darkness": """
..........
.#......#.
.##....##.
.###..###.
.########.
.########.
.########.
..######..
...####...
..........
""",
    "metal": """
..........
.##....##.
.#......#.
..........
..######..
...####...
....##....
.#......#.
.##....##.
..........
""",
}
SMALL = {
    "fire": "...#...|...##..|..###..|..####.|.##.##.|.##.##.|..###..",
    "water": "....#..|...##..|..###..|.####..|.##.##.|.##.##.|..###..",
    "leaf": "....###|...####|..##.##|.##.##.|.#.##..|.###...|#......",
    "lightning": "...###.|..###..|.###...|.#####.|..###..|.##....|.#.....",
    "psychic": "..###..|.#...#.|#..#..#|#.###.#|#..#..#|.#...#.|..###..",
    "fighting": ".#.#.#.|.#.#.#.|.#####.|.#####.|.#....#|.#####.|..####.",
    "darkness": "#.....#|##...##|###.###|#######|#######|.#####.|..###..",
    "metal": "##...##|#.....#|.......|.#####.|..###..|...#...|##...##",
}


def energy(kind, d):
    face, shade, light = ENERGY_COLOURS[kind]
    img = Image.new("RGBA", (d, d), CLEAR)
    pix = disc(d)
    edge = rim(pix)
    c = d / 2.0
    for (x, y) in pix:
        dx, dy = x + 0.5 - c, y + 0.5 - c
        col = face
        if (x, y) in edge:
            col = INK
        elif dx + dy > c * 0.7 and dx * dx + dy * dy > (c * 0.55) ** 2:
            col = shade
        img.putpixel((x, y), col[:3] + (255,))
    # a two-pixel shine at the upper left of the rim
    k = 2 if d >= 14 else 1
    for (x, y) in ((k + 1, k + 2), (k + 2, k + 1)):
        if (x, y) in pix and (x, y) not in edge:
            img.putpixel((x, y), light + (255,))
    glyph = grid(BIG[kind]) if d >= 14 else SMALL[kind].split("|")
    g = len(glyph)
    off = (d - g) // 2
    paint(img, glyph, off, off, INK)
    return img


SPARKLES = [
    grid("""
.#.
###
.#.
"""),
    grid("""
..#..
..#..
##o##
..#..
..#..
"""),
    grid("""
...#...
...#...
..#o#..
###o###
..#o#..
...#...
...#...
"""),
]


def sparkle(i, colour, core):
    rows = SPARKLES[i]
    n = len(rows)
    img = Image.new("RGBA", (7, 7), CLEAR)
    off = (7 - n) // 2
    paint(img, rows, off, off, colour)
    paint(img, rows, off, off, core, "o")
    return img


def build():
    os.makedirs(OUT, exist_ok=True)
    art = {
        "three": three(),
        "press_start": text("PRESS START", NAVY, ring=(252, 248, 236, 255)),
        "subtitle": text("Rise of the Forbidden Faction", NAVY, ring=(252, 248, 236, 255)),
        "credit_jay": bold("Made by JayElDragon", (240, 236, 208, 255), INK),
        "credit_brendan": bold("Original work by BrendanRgb", (240, 236, 208, 255), INK),
    }
    for kind in ENERGY_COLOURS:
        for d in (16, 14, 12):
            art["energy_%s_%d" % (kind, d)] = energy(kind, d)
    for i in range(3):
        art["sparkle_white_%d" % i] = sparkle(i, WHITE, WHITE)
        art["sparkle_gold_%d" % i] = sparkle(i, YELLOW, WHITE)
    for name, img in art.items():
        img.save(os.path.join(OUT, name + ".png"))
    # a sheet at x4 to look at
    os.makedirs(os.path.dirname(SHEET), exist_ok=True)
    sheet = Image.new("RGBA", (200, 200), (200, 208, 224, 255))
    x = y = 2
    row_h = 0
    for name in sorted(art, key=lambda n: -art[n].height):
        img = art[name]
        if x + img.width > 198:
            x, y = 2, y + row_h + 2
            row_h = 0
        sheet.alpha_composite(img, (x, y))
        x += img.width + 2
        row_h = max(row_h, img.height)
    sheet = sheet.crop((0, 0, 200, y + row_h + 2))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(SHEET)
    print("wrote %d sprites to %s" % (len(art), os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    build()
