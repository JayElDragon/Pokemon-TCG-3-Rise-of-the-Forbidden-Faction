"""A new Neo Continent sketch, drawn from scratch (no pixels taken from the game's maps), in the
style of the game's overworld maps: Game Boy Color colours, dark outlines, 8-pixel tiles, round
bush trees, white surf on the shore. The layout follows the user's improved concept:

  1 airport          2 harbour            3 Grandmaster Stadium   4 Flying club    5 Bug club
  6 Normal club      7 Ghost club         8 Metal club (fort)     9 Ice club      10 Dark club
 11 Ground club     12 ex cards castle   13 lake castle          14 Trading Post  15 "?" stone
 16 temple          17 Forbidden Faction fortress                18 crystal monument

320x240 pixels (2x2 Game Boy screens). Only a picture for the user to judge.

    python tools/neo_map_draw.py   -> tools/mockups/neo_draw.png (x3) and neo_draw_numbered.png
"""
import math
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "mockups")
W, H, T = 320, 240, 8

INK = (8, 0, 40)
WHITE = (248, 248, 248)
SEA, SEA_D = (56, 40, 232), (32, 16, 168)
GRASS, GRASS_D, GRASS_L = (64, 200, 24), (16, 128, 8), (152, 232, 88)
TREE_D, TREE_M, TREE_L = (8, 96, 32), (24, 152, 40), (96, 216, 64)
SAND, SAND_D, SAND_L = (216, 168, 72), (152, 96, 24), (240, 208, 136)
PATH, PATH_D = (232, 200, 120), (184, 136, 56)
CLIFF, CLIFF_D, CLIFF_L = (152, 88, 32), (88, 48, 16), (200, 136, 64)
ROCK, ROCK_D, ROCK_L = (144, 96, 56), (88, 56, 32), (200, 152, 96)
SNOW, SNOW_D, SNOW_M = (240, 244, 255), (136, 152, 208), (192, 204, 240)
LAKE, LAKE_D, LAKE_L = (88, 160, 248), (40, 88, 200), (184, 224, 255)
DARK, DARK_D, DARK_L = (120, 72, 168), (72, 40, 112), (168, 120, 208)
MAGENTA, MAGENTA_L = (216, 48, 168), (248, 136, 224)
PINK, PINK_D, PINK_L = (240, 128, 184), (184, 64, 128), (255, 208, 232)
STONE, STONE_D, STONE_L = (168, 168, 184), (104, 104, 128), (216, 216, 232)
CREAM, CREAM_D = (248, 240, 208), (200, 184, 144)
RED, RED_D = (224, 48, 40), (144, 24, 24)
BLUE, BLUE_D, BLUE_L = (48, 96, 216), (24, 48, 144), (120, 168, 248)
GOLD, GOLD_D, GOLD_L = (240, 184, 40), (176, 112, 16), (255, 232, 128)
ORANGE = (240, 136, 40)

rnd = random.Random(11)


def grid(img, rows, x0, y0, pal):
    px = img.load()
    for y, row in enumerate(rows.strip("\n").split("\n")):
        for x, ch in enumerate(row.strip()):
            if ch in pal and 0 <= x0 + x < img.width and 0 <= y0 + y < img.height:
                px[x0 + x, y0 + y] = pal[ch]


# ------------------------------------------------------------------ the land (16x16 cells)
# ~ sea   g grass   T forest   n snow   w lake   s desert   M mountains   d dark land   i lake islet
COARSE = [
    "~~~~~~~~~~~~~~~nnnn~",
    "~~~TTTTTTTTTTTTnnnn~",
    "~~gTgggTTTTgTTgnnnn~",
    "~ggggggggggggggnnnn~",
    "sgTTggggggggggggnnn~",
    "sgTTggTTggTTTgwwwwn~",
    "~ggggTTTggTTgwwiiww~",
    "~gggggTTggggwwwiiww~",
    "~MMMggggTTgggwwwwgg~",
    "~MMMMMsssssgwwwwwwg~",
    "~MMMMssssssswdddddd~",
    "~MMMMssssssswdddddd~",
    "~ggMsssssssgwddddd~~",
    "~gg~~gggggggwdddd~~~",
    "~~~~~~~gggg~~~~~~~~~",
]
TW, TH = W // T, H // T


def kind(tx, ty):
    if 0 <= tx < TW and 0 <= ty < TH:
        return COARSE[ty // 2][tx // 2]
    return "~"


def is_sea(tx, ty):
    return kind(tx, ty) == "~"


def is_lake(tx, ty):
    return kind(tx, ty) == "w"


# ------------------------------------------------------------------ 8x8 tiles, drawn here
def tile_sea(img, x, y, tx, ty):
    d = ImageDraw.Draw(img)
    d.rectangle((x, y, x + 7, y + 7), SEA)
    if (tx * 5 + ty * 3) % 7 == 0:                      # a little white wave, like the game's
        grid(img, """
            .w.w..
            w.w.w.""", x + 1, y + 3, {"w": WHITE})
    elif (tx * 3 + ty * 7) % 11 == 0:
        img.putpixel((x + 5, y + 2), SEA_D)
        img.putpixel((x + 6, y + 2), SEA_D)


def tile_ground(img, x, y, base, dot, light, seed):
    d = ImageDraw.Draw(img)
    d.rectangle((x, y, x + 7, y + 7), base)
    r = random.Random(seed)
    for _ in range(2):
        img.putpixel((x + r.randrange(8), y + r.randrange(8)), dot)
    if light and r.random() < 0.4:
        img.putpixel((x + r.randrange(8), y + r.randrange(8)), light)


TREE = """
    ..kkkk..
    .kmmlmk.
    kmmllmmk
    kmllmmdk
    kmmmmddk
    .kddddk.
    ..kbbk..
    ...kk..."""
PINE = """
    ...kk...
    ..kllk..
    ..kmlk..
    .kmmmlk.
    .kmmmmk.
    kmmmmmdk
    kkkbbkkk
    ...kk..."""
CHERRY = """
    ..kkkk..
    .kppPpk.
    kpPPppPk
    kpppPpdk
    kPppppdk
    .kddddk.
    ..kbbk..
    ...kk..."""
DEAD = """
    .k...k..
    ..k.k..k
    k..kk.k.
    .k.kkk..
    ..kkk...
    ...kk...
    ...kk...
    ..kkkk.."""
CACTUS = """
    ...kk...
    ..kgGk..
    k.kgGk..
    kgkgGk.k
    kggggkgk
    .kkgGggk
    ...gGkk.
    ..kkkk.."""
TREE_PAL = {"k": INK, "m": TREE_M, "l": TREE_L, "d": TREE_D, "b": CLIFF_D}
PINE_PAL = {"k": INK, "m": TREE_M, "l": TREE_L, "d": TREE_D, "b": CLIFF_D}
SNOW_PINE_PAL = {"k": INK, "m": SNOW_M, "l": SNOW, "d": SNOW_D, "b": CLIFF_D}
CHERRY_PAL = {"k": INK, "p": PINK, "P": PINK_L, "d": PINK_D, "b": CLIFF_D}


# ------------------------------------------------------------------ buildings, drawn here
def house(img, x, y, roof, roof_d, roof_l):
    """16x16: a roof in the club's colour over a cream wall, door and window."""
    grid(img, """
        ...kkkkkkkkkk...
        ..kllllllllrrk..
        .klrrrrrrrrrrrk.
        klrrrrrrrrrrrrdk
        krrrrrrrrrrrrddk
        kddddddddddddddk
        kkkkkkkkkkkkkkkk
        .kccccccccccccCk
        .kcwwkccccccccCk
        .kcwwkcckkkkccCk
        .kckkkcckdddkcCk
        .kcccccckdddkcCk
        .kcccccckdddkcCk
        .kCCCCCCkdddkCCk
        .kkkkkkkkkkkkkkk
        ................""", x, y, {"k": INK, "r": roof, "d": roof_d, "l": roof_l,
                                     "c": CREAM, "C": CREAM_D, "w": LAKE_L})


def castle(img, x, y, wall, wall_d, wall_l, flag=RED):
    """24x24 fort: towers with battlements, a gate, flags."""
    grid(img, """
        ..f.................f...
        ..ff................ff..
        ..k..................k..
        .kkk.k.k.k.k.k.k.k..kkk.
        kwwwkkkkkkkkkkkkkkkkwwwk
        kwlwkwlwwkwlwwkwlwwkwlwk
        kwlwkwwwwwwwwwwwwwwkwlwk
        kwwwkwwwwwwwwwwwwwwkwwwk
        kwkwkwwwwwwkkwwwwwwkwkwk
        kwkwkwwwwwkddkwwwwwkwkwk
        kwwwkwwwwkddddkwwwwkwwwk
        kwlwkwwwwkddddkwwwwkwlwk
        kwlwkwwwkddddddkwwwkwlwk
        kwwwkwwwkddddddkwwwkwwwk
        kDDDkDDDkddddddkDDDkDDDk
        kkkkkkkkkkkkkkkkkkkkkkkk""", x, y, {"k": INK, "w": wall, "l": wall_l, "d": INK, "D": wall_d, "f": flag})


def stadium(img, x, y):
    """32x24: a round arena, blue dome roof, banners, steps."""
    d = ImageDraw.Draw(img)
    d.ellipse((x, y + 4, x + 31, y + 19), fill=INK)
    d.ellipse((x + 1, y + 5, x + 30, y + 18), fill=STONE)
    d.rectangle((x + 1, y + 11, x + 30, y + 15), fill=STONE)
    d.ellipse((x + 6, y + 1, x + 25, y + 11), fill=INK)
    d.ellipse((x + 7, y + 2, x + 24, y + 10), fill=BLUE)
    d.ellipse((x + 10, y + 3, x + 18, y + 6), fill=BLUE_L)
    for k in range(5):                                   # columns
        cx = x + 5 + k * 5
        d.line((cx, y + 12, cx, y + 17), fill=STONE_D)
    d.rectangle((x + 13, y + 14, x + 18, y + 19), fill=INK)
    d.rectangle((x + 14, y + 15, x + 17, y + 19), fill=BLUE_D)
    for i in range(3):                                   # steps
        d.line((x + 12 - i, y + 20 + i, x + 19 + i, y + 20 + i), fill=CREAM_D if i % 2 else STONE_L)
    for bx in (x + 3, x + 26):                           # banners
        d.line((bx, y, bx, y + 10), fill=INK)
        d.rectangle((bx + 1, y + 1, bx + 3, y + 5), fill=RED)
        img.putpixel((bx + 2, y + 3), GOLD)


def pokeball_plate(img, x, y):
    grid(img, """
        kkkkkkkkkkkk
        kwwwwwwwwwwk
        kwwkkkkkkwwk
        kwkrrrrrrkwk
        kwkrrkkrrkwk
        kwkkkwwkkkwk
        kwkcckkcckwk
        kwkcccccckwk
        kwwkkkkkkwwk
        kwwwwwwwwwwk
        kkkkkkkkkkkk""", x, y, {"k": INK, "w": BLUE_L, "r": RED, "c": WHITE})


def airport(img, x, y):
    grid(img, """
        ...kkk..........
        ...kwk..........
        ..kkrkk.........
        ..kwwwk.........
        kkkkkkkkkkkkkkkk
        kcccccccccccccck
        kccccccocccccccck
        kccccccooccccccck
        kcoooooooooooccck
        kccooooooooooocck
        kcccccccooocccck
        kccccccoocccccck
        kcccccccccccccck
        kCCCCCCCCCCCCCCk
        kkkkkkkkkkkkkkkk""", x, y, {"k": INK, "w": LAKE_L, "r": RED, "c": CREAM, "C": CREAM_D, "o": ORANGE})


def temple(img, x, y):
    grid(img, """
        ...........kk...........
        ..........kggk..........
        ...kkkkkkkkggkkkkkkkkk..
        ..kGGGGGGGGGGGGGGGGGGGk.
        .kgggggggggggggggggggggk
        kkkkkkkkkkkkkkkkkkkkkkkk
        ..krrkcccccccccccckrrk..
        ..krrkcckkkkkkkkcckrrk..
        .kkkkkkkkkkkkkkkkkkkkkk.
        .kGGGGGGGGGGGGGGGGGGGGk.
        kgggggggggggggggggggggggk
        kkkkkkkkkkkkkkkkkkkkkkkkk
        ..krrkccccckkkcccccckrrk.
        ..krrkcccckdddkccccckrrk.
        ..krrkcccckdddkccccckrrk.
        ..kkkkkkkkkkkkkkkkkkkkkk.
        ...ssssssssssssssssssss..
        ..ssssssssssssssssssssss.""", x, y, {"k": INK, "g": GOLD, "G": GOLD_L, "r": RED, "c": CREAM,
                                              "d": RED_D, "s": STONE_L})


def ff_fortress(img, x, y):
    grid(img, """
        ......k.......k.......k.....
        .....kmk.....kmk.....kmk....
        .....kdk.....kdk.....kdk....
        ....kdddk...kdddk...kdddk...
        ....kdlddk..kdldk..kddldk...
        ....kdlddkkkkdldkkkkddldk...
        ...kkdddkddddddddddkdddkk...
        ...kdkdkddddddddddddkdkdk...
        ...kdddkddkkkkkkkddkdddk....
        ...kdddkdkmmmmmmmkdkdddk....
        ...kdldkdkmkkkkkmkdkdldk....
        ...kdldkdkmkMMMkmkdkdldk....
        ...kdddkdkmkkkkkmkdkdddk....
        ...kdddkdkmmmmmmmkdkdddk....
        .kkkkkkkkkkkkkkkkkkkkkkkkk..
        .kDDDDDDDDDkkkkkkDDDDDDDDk..
        .kDDDDDDDDkdddddkDDDDDDDDk..
        .kDDDDDDDDkdmmmdkDDDDDDDDk..
        .kkkkkkkkkkkkkkkkkkkkkkkkk..""", x, y, {"k": INK, "d": DARK_D, "l": DARK_L, "m": MAGENTA,
                                                 "M": MAGENTA_L, "D": DARK})


def monument(img, x, y):
    grid(img, """
        ....kk....
        ...kLbk...
        ...kLbk...
        ..kLLbbk..
        ..kLbbbk..
        ..kLbbbk..
        ..kLbbdk..
        ..kLbbdk..
        ..kbbbdk..
        ..kkkkkk..
        .kssssssk.
        kSSSSSSSSk
        kkkkkkkkkk""", x, y, {"k": INK, "L": LAKE_L, "b": BLUE, "d": BLUE_D, "s": STONE_L, "S": STONE})


def question_stone(img, x, y):
    grid(img, """
        ..kkkkkk..
        .kssssssk.
        kssskksssk
        ksskssksk.
        kssssksssk
        ksssksssSk
        kssssssssk
        ksssksssSk
        .kSSSSSSk.
        ..kkkkkk..""", x, y, {"k": INK, "s": STONE_L, "S": STONE})


def bridge(img, x, y):
    grid(img, """
        ..kkkkkkkkkkkk..
        .kgggggggggggggk.
        kgGkGkGkGkGkGkgk
        kgGkGkGkGkGkGkgk
        kggggggggggggggk
        kgkkkkkkkkkkkkgk
        kgk..........kgk
        kgk..........kgk""", x, y, {"k": INK, "g": TREE_M, "G": TREE_L})


def cave(img, x, y):
    grid(img, """
        ...kkkkkk...
        ..kRRRRRRk..
        .kRkkkkkkRk.
        kRkooooookRk
        kRkoyyyyokRk
        kRkoyyyyokRk
        kRkooooookRk""", x, y, {"k": INK, "R": ROCK_D, "o": ORANGE, "y": GOLD_L})


def waterfall(img, x, y, h):
    d = ImageDraw.Draw(img)
    d.rectangle((x, y, x + 6, y + h), fill=LAKE)
    for yy in range(y, y + h, 2):
        img.putpixel((x + 1 + (yy // 2) % 3, yy), WHITE)
        img.putpixel((x + 4, yy + 1), LAKE_L)
    d.line((x - 1, y, x - 1, y + h), fill=INK)
    d.line((x + 7, y, x + 7, y + h), fill=INK)
    d.ellipse((x - 4, y + h - 2, x + 10, y + h + 3), fill=WHITE)


def crystal(img, x, y):
    grid(img, """
        ..k...
        .kMk..
        .kMmk.
        kMmmk.
        kMmmkk
        kkkkk.""", x, y, {"k": INK, "M": MAGENTA_L, "m": MAGENTA})


def rock(img, x, y, pal=(ROCK, ROCK_D, ROCK_L)):
    grid(img, """
        ..kkkk..
        .klllmk.
        klllmmmk
        klmmmmdk
        kmmmmddk
        .kkkkkk.""", x, y, {"k": INK, "l": pal[2], "m": pal[0], "d": pal[1]})


def fence(img, x, y, n=3):
    for i in range(n):
        grid(img, """
            k.k.
            kkkk
            kbkb
            kkkk
            k.k.""", x + i * 4, y, {"k": INK, "b": CLIFF_L})


def dock(img, x, y):
    for i in range(4):
        grid(img, """
            kkkk
            kbbk
            kBBk
            kkkk""", x + i * 4, y, {"k": INK, "b": CLIFF_L, "B": CLIFF})
    for i in (1, 13):
        ImageDraw.Draw(img).line((x + i, y + 4, x + i, y + 6), fill=INK)


def lily(img, x, y):
    grid(img, """
        .gg.
        gGgg
        .gp.""", x, y, {"g": TREE_M, "G": TREE_L, "p": PINK})


def mountain(img, x, y, w, h, cols, snow_cap=True):
    """A peak: light left face, dark right face, outline, snow on top."""
    base, dark, light, cap = cols
    d = ImageDraw.Draw(img)
    top = (x + w // 2, y)
    d.polygon([top, (x, y + h), (x + w, y + h)], fill=INK)
    d.polygon([(top[0], top[1] + 2), (x + 2, y + h - 1), (top[0], y + h - 1)], fill=light)
    d.polygon([(top[0], top[1] + 2), (top[0], y + h - 1), (x + w - 2, y + h - 1)], fill=dark)
    for k in range(3, h, 4):                                         # rock streaks
        img.putpixel((top[0] + k // 3, y + k), base)
        img.putpixel((top[0] - k // 3 - 1, y + k + 1), base)
    if snow_cap:
        ch = h // 3
        d.polygon([(top[0], top[1] + 2), (top[0] - ch // 2 - 1, y + ch), (top[0] - 1, y + ch - 2),
                   (top[0] + 2, y + ch), (top[0] + ch // 2, y + ch - 1)], fill=cap)


# ------------------------------------------------------------------ the map
# (what, x, y, number)
PLACES = [
    ("airport", 64, 52, 1), ("house_blue", 10, 64, 2), ("stadium", 136, 62, 3), ("house_flying", 82, 30, 4),
    ("house_bug", 206, 30, 5), ("house_normal", 194, 72, 6), ("house_ghost", 88, 100, 7),
    ("fort_metal", 48, 114, 8), ("house_ice", 260, 36, 9), ("house_dark", 214, 158, 10),
    ("house_ground", 126, 154, 11), ("fort_ex", 160, 26, 12), ("lake_castle", 252, 100, 13),
    ("house_trade", 100, 172, 14), ("question", 138, 178, 15), ("temple", 140, 198, 16),
    ("ff", 250, 156, 17), ("monument", 16, 206, 18),
]
# the paths, in pixels, as runs of 6-pixel-wide road
PATHS = [
    [(18, 82), (72, 82), (72, 70)], [(72, 82), (72, 96)], [(72, 56), (88, 56), (88, 46)],
    [(88, 56), (232, 56), (232, 48)], [(172, 56), (172, 50)], [(232, 56), (232, 64), (248, 64), (248, 52)],
    [(152, 56), (152, 66)], [(152, 88), (152, 118), (96, 118), (96, 116)], [(152, 118), (200, 118), (200, 90)],
    [(152, 118), (152, 150)], [(70, 132), (70, 118), (96, 118)], [(152, 150), (134, 150), (134, 156)],
    [(134, 170), (134, 182), (116, 182)], [(152, 150), (152, 196)],
    [(152, 182), (270, 182)], [(222, 182), (222, 174)], [(264, 182), (264, 176)], [(96, 132), (96, 116)],
    [(40, 200), (60, 200), (60, 184)], [(30, 210), (40, 210), (40, 200)],
]


def draw_path(img, run):
    d = ImageDraw.Draw(img)
    for (x0, y0), (x1, y1) in zip(run, run[1:]):
        d.rectangle((min(x0, x1) - 3, min(y0, y1) - 3, max(x0, x1) + 2, max(y0, y1) + 2), fill=PATH)
    r = random.Random(sum(sum(p) for p in run))
    for (x0, y0), (x1, y1) in zip(run, run[1:]):
        for _ in range(abs(x1 - x0) + abs(y1 - y0)):
            t = r.random()
            img.putpixel((int(x0 + (x1 - x0) * t) + r.randint(-2, 2), int(y0 + (y1 - y0) * t) + r.randint(-2, 2)), PATH_D)


def footprint(name):
    return {"airport": (16, 15), "stadium": (32, 24), "temple": (25, 18), "ff": (28, 19), "monument": (10, 13),
            "question": (10, 10), "lake_castle": (24, 16)}.get(name, (24, 16) if name.startswith("fort") else (16, 15))


def place(img, name, x, y):
    houses = {"house_blue": (BLUE, BLUE_D, BLUE_L), "house_flying": (BLUE_L, BLUE, WHITE),
              "house_bug": (TREE_M, TREE_D, TREE_L), "house_normal": (STONE, STONE_D, STONE_L),
              "house_ghost": (DARK, DARK_D, DARK_L), "house_ice": (LAKE, LAKE_D, LAKE_L),
              "house_dark": (DARK_D, INK, DARK), "house_ground": (ORANGE, CLIFF_D, GOLD_L),
              "house_trade": (BLUE, BLUE_D, LAKE_L)}
    if name in houses:
        house(img, x, y, *houses[name])
    elif name == "airport":
        airport(img, x, y)
    elif name == "stadium":
        stadium(img, x, y)
        pokeball_plate(img, x + 10, y + 26)
    elif name == "fort_metal":
        castle(img, x, y, STONE, STONE_D, STONE_L, BLUE)
    elif name == "fort_ex":
        castle(img, x, y, SAND, SAND_D, SAND_L, ORANGE)
    elif name == "lake_castle":
        castle(img, x, y, BLUE_L, BLUE, WHITE, GOLD)
    elif name == "temple":
        temple(img, x, y)
    elif name == "ff":
        ff_fortress(img, x, y)
    elif name == "monument":
        monument(img, x, y)
    elif name == "question":
        question_stone(img, x, y)


def build():
    img = Image.new("RGB", (W, H), SEA)
    reserved = set()
    for name, x, y, _n in PLACES:
        w, h = footprint(name)
        for tx in range((x - 2) // T, (x + w + 2) // T + 1):
            for ty in range((y - 2) // T, (y + h + 6) // T + 1):
                reserved.add((tx, ty))
    # ground
    for ty in range(TH):
        for tx in range(TW):
            k, x, y = kind(tx, ty), tx * T, ty * T
            seed = tx * 131 + ty * 17
            if k == "~":
                tile_sea(img, x, y, tx, ty)
            elif k in "w":
                tile_ground(img, x, y, LAKE, LAKE_D if (tx + ty) % 3 else LAKE_L, None, seed)
            elif k in "sM":
                tile_ground(img, x, y, SAND, SAND_D, SAND_L, seed)
            elif k == "n":
                tile_ground(img, x, y, SNOW, SNOW_M, SNOW_D, seed)
            elif k == "d":
                tile_ground(img, x, y, DARK, DARK_D, DARK_L, seed)
            else:
                tile_ground(img, x, y, GRASS, GRASS_D, GRASS_L, seed)
    for run in PATHS:
        draw_path(img, run)
    path_px = img.copy()
    # shores: outline + surf on the sea, a cliff face on south-facing coasts
    px = img.load()
    for y in range(H):
        for x in range(W):
            tx, ty = x // T, y // T
            if not is_sea(tx, ty):
                continue
            near = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            land1 = any(0 <= a < W and 0 <= b < H and not is_sea(a // T, b // T) for a, b in near)
            land2 = any(0 <= a < W and 0 <= b < H and not is_sea(a // T, b // T)
                        for a, b in ((x + 2, y), (x - 2, y), (x, y + 2), (x, y - 2)))
            if land1:
                px[x, y] = INK
            elif land2:
                px[x, y] = WHITE
    for ty in range(TH - 1):
        for tx in range(TW):
            if not is_sea(tx, ty) and not is_lake(tx, ty) and is_sea(tx, ty + 1):
                x, y = tx * T, ty * T + 4
                d = ImageDraw.Draw(img)
                d.rectangle((x, y, x + 7, y + 3), fill=CLIFF)
                d.line((x, y, x + 7, y), fill=INK)
                for k in range(0, 8, 3):
                    img.putpixel((x + k, y + 2), CLIFF_D)
                    img.putpixel((x + k + 1, y + 1), CLIFF_L)
    for y in range(H):                                   # lake edges
        for x in range(W):
            if is_lake(x // T, y // T):
                for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= a < W and 0 <= b < H and not is_lake(a // T, b // T):
                        px[x, y] = INK
                        break
    # mountains: rows of peaks in the rock and snow areas
    for ty in range(0, TH, 2):
        for tx in range(0, TW, 2):
            k = kind(tx, ty)
            if (tx, ty) in reserved:
                continue
            x, y = tx * T + (ty % 4), ty * T - 6
            if k == "M":
                mountain(img, x - 2, y, 20, 22, (ROCK, ROCK_D, ROCK_L, WHITE))
            elif k == "n" and (tx + ty) % 4 == 0:
                mountain(img, x - 2, y, 20, 20, (SNOW_M, SNOW_D, SNOW, WHITE))
            elif k == "d" and (tx * 3 + ty) % 5 == 0 and ty > 22:
                mountain(img, x - 2, y + 2, 18, 18, (DARK, DARK_D, DARK_L, MAGENTA_L), snow_cap=True)
    # trees and decorations on free tiles
    for ty in range(TH):
        for tx in range(TW):
            if (tx, ty) in reserved:
                continue
            x, y = tx * T, ty * T
            if path_px.getpixel((x + 4, y + 4)) in (PATH, PATH_D) or path_px.getpixel((x + 1, y + 1)) in (PATH, PATH_D):
                continue
            if path_px.getpixel((x + 6, y + 6)) in (PATH, PATH_D):
                continue
            k = kind(tx, ty)
            r = rnd.random()
            cape = 15 <= tx <= 24 and 24 <= ty <= 29
            if k == "T" and r < 0.9:
                grid(img, TREE if (tx + ty) % 3 else PINE, x, y, TREE_PAL)
            elif k == "g" and cape and r < 0.45:
                grid(img, CHERRY, x, y, CHERRY_PAL)
            elif k == "g" and r < 0.3:
                grid(img, TREE if r < 0.2 else PINE, x, y, TREE_PAL)
            elif k == "n" and r < 0.3:
                grid(img, PINE, x, y, SNOW_PINE_PAL)
            elif k == "s" and r < 0.06:
                grid(img, CACTUS, x, y, {"k": INK, "g": TREE_M, "G": TREE_L})
            elif k == "s" and r < 0.1:
                rock(img, x, y + 2)
            elif k == "d" and r < 0.08:
                grid(img, DEAD, x, y, {"k": INK})
            elif k == "d" and r < 0.13:
                crystal(img, x + 1, y + 2)
    # set pieces
    waterfall(img, 36, 166, 22)
    cave(img, 22, 182)
    bridge(img, 192, 178)
    dock(img, 0, 96)
    for lx, ly in ((216, 128), (226, 134)):
        lily(img, lx, ly)
    for fx, fy in ((106, 48), (186, 48), (24, 78)):
        fence(img, fx, fy)
    for sx, sy in ((8, 26), (296, 120), (124, 226), (300, 222), (60, 228)):
        rock(img, sx, sy)
    rock(img, 234, 104, (STONE, STONE_D, STONE_L))
    grid(img, """
        k.....k
        .k...k.
        ..k.k..""", 34, 20, {"k": WHITE})                # gulls
    grid(img, """
        k.....k
        .k...k.
        ..k.k..""", 92, 224, {"k": WHITE})
    for name, x, y, _n in PLACES:
        place(img, name, x, y)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    img = build()
    big = img.resize((W * 3, H * 3), Image.NEAREST)
    big.save(os.path.join(OUT, "neo_draw.png"))
    d = ImageDraw.Draw(big)
    for name, x, y, n in PLACES:
        w, _h = footprint(name)
        cx, cy = (x + w) * 3 + 2, y * 3 - 2
        d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=WHITE, outline=INK, width=3)
        t = str(n)
        d.text((cx - 3 * len(t), cy - 6), t, fill=INK)
    big.save(os.path.join(OUT, "neo_draw_numbered.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
