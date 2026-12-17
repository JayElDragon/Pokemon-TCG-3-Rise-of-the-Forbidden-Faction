"""Sketch of a redesigned Neo Continent, built only from the game's own map art (tiles and
buildings cut from game/assets/maps/neo continent.png and tcg island.png), laid out after the
user's concept drawing: forests in the north, airport and harbour in the west, the Grandmaster
Stadium in the middle, snowy mountains in the north-east, a lake with a castle island in the east,
rocky mountains in the south-west, a desert in the south, a temple with blossom trees on a southern
cape, the Forbidden Faction's dark land in the south-east, and a lighthouse on an islet.

A picture to judge, not a map the game loads. 320x240 Game Boy pixels (2x2 screens), 8-pixel
tiles. Writes tools/mockups/neo_continent_sketch.png (x3) and _numbered.png (with place numbers).

    python tools/neo_map_sketch.py
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "game", "assets", "maps")
OUT = os.path.join(ROOT, "tools", "mockups")

NEO = Image.open(os.path.join(MAPS, "neo continent.png")).convert("RGB")
ISL = Image.open(os.path.join(MAPS, "tcg island.png")).convert("RGB")
W, H = 320, 240
T = 8
INK = (8, 0, 40)          # the maps' outline colour


def tile(img, tx, ty):
    return img.crop((tx * T, ty * T, tx * T + T, ty * T + T))


# ---- terrain tiles (8x8) -----------------------------------------------------------------
TREE = tile(NEO, 0, 0)
GRASS = [tile(NEO, 8, 1), tile(NEO, 9, 2), tile(NEO, 10, 1)]
SAND = [tile(NEO, 6, 13), tile(NEO, 7, 14), tile(NEO, 8, 16)]
LAKE = tile(NEO, 21, 9)
SEA = [tile(ISL, 1, 0), tile(ISL, 0, 1), tile(ISL, 2, 3), tile(ISL, 3, 2)]


def colours(img):
    return {c for _, c in img.getcolors(1024)}


def recolour(img, table):
    img = img.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            c = px[x, y][:3]
            if c in table:
                px[x, y] = table[c] + ((px[x, y][3],) if len(px[x, y]) == 4 else ())
    return img


def by_brightness(img, ramp, skip=(INK,)):
    """Map an image's colours (darkest to lightest) onto a colour ramp."""
    cs = sorted((c for c in colours(img) if c not in skip), key=lambda c: sum(c))
    table = {}
    for i, c in enumerate(cs):
        table[c] = ramp[min(len(ramp) - 1, i * len(ramp) // max(1, len(cs)))]
    return recolour(img, table)


SNOW_RAMP = [(96, 112, 160), (168, 184, 224), (224, 232, 248), (248, 248, 255)]
DARK_RAMP = [(48, 32, 72), (88, 64, 120), (128, 104, 160), (168, 144, 200)]
PINK_RAMP = [(120, 40, 88), (216, 96, 160), (248, 168, 208), (255, 224, 240)]
SNOW = [by_brightness(g, SNOW_RAMP[1:]) for g in GRASS]
SNOW_TREE = by_brightness(TREE, SNOW_RAMP)
DARK = [by_brightness(s, DARK_RAMP) for s in SAND]
PINK_TREE = recolour(TREE, {(8, 120, 0): (216, 96, 160), (236, 236, 236): (255, 208, 232)})   # blossom, grass kept

BG = {(64, 208, 0), (72, 24, 248), (200, 144, 48)}     # plain grass, sea and sand: the ground round a building


def stamp(img, box):
    """Cut a building and clear the ground round it (flood from the edges over ground colours)."""
    s = img.crop(box).convert("RGBA")
    px = s.load()
    w, h = s.size
    todo = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    seen = set()
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        seen.add((x, y))
        if px[x, y][:3] in BG:
            px[x, y] = (0, 0, 0, 0)
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return s


def nb(tx, ty, w=2, h=2):
    return (tx * T, ty * T, tx * T + w * T, ty * T + h * T)


S = {
    "house_blue": stamp(NEO, nb(6, 0)), "house_sky": stamp(NEO, nb(14, 0)), "house_green": stamp(NEO, nb(22, 0)),
    "house_purple": stamp(NEO, nb(6, 6)), "house_white": stamp(NEO, nb(22, 4)), "house_brown": stamp(NEO, nb(12, 12)),
    "house_grey": stamp(NEO, nb(6, 16)), "house_dark": stamp(NEO, nb(14, 16)),
    "airport": stamp(NEO, (16, 24, 32, 48)), "castle_tan": stamp(NEO, nb(18, 4)), "castle_grey": stamp(NEO, nb(10, 8)),
    "pokeball": NEO.crop(nb(14, 8)).convert("RGBA"), "sign": stamp(NEO, nb(10, 17, 1, 1)),
    "lake_castle": stamp(NEO, (176, 88, 192, 112)), "bridge": stamp(NEO, (128, 96, 144, 112)),
    "rocks_big": stamp(NEO, (0, 96, 48, 144)), "rocks_small": stamp(NEO, (64, 96, 104, 128)),
    "pebble": stamp(NEO, nb(6, 15, 1, 1)),
    "dome": stamp(ISL, (56, 28, 86, 52)), "lighthouse": stamp(ISL, (96, 42, 112, 68)),
    "boat": stamp(ISL, (4, 90, 22, 102)), "sea_rock": stamp(ISL, (14, 6, 26, 18)), "sea_rocks": stamp(ISL, (36, 0, 62, 18)),
}
S["snow_peak"] = by_brightness(S["rocks_small"].convert("RGB"), SNOW_RAMP).convert("RGBA")
S["snow_peak"].putalpha(S["rocks_small"].getchannel("A"))
S["ff_castle"] = by_brightness(S["lake_castle"].convert("RGB"), [(40, 16, 56), (120, 40, 120), (200, 80, 180), (248, 160, 232)]).convert("RGBA")
S["ff_castle"].putalpha(S["lake_castle"].getchannel("A"))
S["dark_rocks"] = by_brightness(S["rocks_small"].convert("RGB"), DARK_RAMP).convert("RGBA")
S["dark_rocks"].putalpha(S["rocks_small"].getchannel("A"))
S["temple"] = by_brightness(S["castle_tan"].convert("RGB"), [(80, 40, 16), (200, 120, 32), (248, 200, 72), (255, 240, 176)]).convert("RGBA")
S["temple"].putalpha(S["castle_tan"].getchannel("A"))

# ---- the land: one letter per 16x16 cell (2x2 tiles) ---------------------------------------
# ~ sea   g grass   T forest   n snow   w lake   s sand (desert)   M rock mountains   d dark land
COARSE = [
    "~~~~~~~~~~~~~~~~~~~~",
    "~~~gTTTTgTTTTgTnnn~~",
    "~~gTTggTTggTTggnnnn~",
    "~ggggggggggggggnnnn~",
    "sggggggggggggggggnn~",
    "ssggggggggggggTwwwn~",
    "ssggTgggggggTwwwwwg~",
    "~~gggggggggggwwggwg~",
    "~MMMMggTTgggwwwggwg~",
    "~MMMMMsssssgwwwwwwg~",
    "~MMMMssssssggdddddd~",
    "~~MMMssssssgddddddd~",
    "~~~Msssssgggdddddd~~",
    "~gg~~~~gggg~~ddd~~~~",
    "~gg~~~~~gg~~~~~~~~~~",
]
TW, TH = W // T, H // T
terrain = [[COARSE[ty // 2][tx // 2] for tx in range(TW)] for ty in range(TH)]

# paths (tile coordinates, followed as straight runs); they turn grass into sand
PATHS = [
    [(2, 10), (9, 10), (9, 9)],                     # harbour -> airport
    [(9, 10), (9, 14), (19, 14), (19, 12)],         # airport -> stadium
    [(19, 14), (27, 14), (27, 11), (25, 11)],       # stadium -> Normal club
    [(11, 6), (11, 7), (19, 7), (19, 8)],           # Flying club -> stadium (north)
    [(19, 7), (27, 7), (27, 6)],                    # -> Bug club, ex cards
    [(27, 7), (32, 7), (32, 6)],                    # -> Ice club
    [(19, 14), (19, 18)],                           # stadium -> south
    [(19, 18), (22, 18), (22, 18)],                 # -> bridge to the dark land
    [(13, 16), (13, 18), (19, 18)],                 # Ghost/Metal -> crossroads
    [(19, 18), (19, 22), (16, 22)],                 # -> Ground club, trading post
    [(19, 22), (19, 25)],                           # -> temple
    [(25, 20), (30, 20), (30, 22)],                 # dark land -> FF base
]
path = set()
for line in PATHS:
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                path.add((x, y))
for (x, y) in path:
    if terrain[y][x] in "gT":
        terrain[y][x] = "p"

# (stamp, x, y, number for the legend or None)
PLACES = [
    ("airport", 64, 48, 1),
    ("house_sky", 8, 64, 2), ("boat", 0, 92, None),
    ("dome", 140, 60, 3), ("pokeball", 144, 90, None),
    ("house_sky", 80, 32, 4),          # Flying club
    ("house_green", 208, 32, 5),       # Bug club
    ("house_grey", 192, 72, 6),        # Normal club
    ("house_purple", 88, 104, 7),      # Ghost club
    ("castle_grey", 56, 112, 8),       # Metal club
    ("house_white", 256, 32, 9),       # Ice club
    ("house_dark", 216, 168, 10),      # Dark club
    ("house_brown", 128, 160, 11),     # Ground club
    ("castle_tan", 168, 24, 12),       # ex cards building
    ("lake_castle", 256, 104, 13),     # castle island
    ("house_blue", 104, 176, 14),      # Trading Post
    ("sign", 140, 184, 15),            # the wandering eccentric
    ("temple", 148, 200, 16),          # temple
    ("ff_castle", 256, 168, 17),       # Forbidden Faction base
    ("lighthouse", 20, 200, 18),
    ("bridge", 184, 144, None),
]
DECOR = [
    ("rocks_big", 4, 128), ("rocks_big", 28, 140), ("rocks_small", 60, 160), ("rocks_big", 0, 160),
    ("rocks_small", 40, 116),
    ("snow_peak", 264, 4), ("snow_peak", 236, 12), ("snow_peak", 262, 44),
    ("dark_rocks", 216, 192), ("dark_rocks", 280, 196),
    ("pebble", 112, 152), ("pebble", 168, 168), ("pebble", 96, 192),
    ("sea_rocks", 284, 216), ("sea_rock", 120, 220), ("sea_rock", 300, 120), ("sea_rock", 6, 26),
    ("sea_rock", 56, 222), ("boat", 210, 222),
]


def build():
    rnd = random.Random(7)
    img = Image.new("RGB", (W, H))
    reserved = set()
    for name, x, y, _n in PLACES:
        s = S[name]
        for tx in range(x // T - 1, (x + s.width) // T + 1):
            for ty in range(y // T - 1, (y + s.height) // T + 1):
                reserved.add((tx, ty))
    for ty in range(TH):
        for tx in range(TW):
            k = terrain[ty][tx]
            pos = (tx * T, ty * T)
            if k == "~":
                img.paste(SEA[(tx * 3 + ty * 5) % len(SEA)], pos)
            elif k in "sMp":
                img.paste(SAND[(tx + ty) % len(SAND)], pos)
            elif k == "w":
                img.paste(LAKE, pos)
            elif k == "d":
                img.paste(DARK[(tx + ty) % len(DARK)], pos)
            elif k == "n":
                tree = (tx, ty) not in reserved and rnd.random() < 0.35
                img.paste(SNOW_TREE if tree else SNOW[(tx + ty) % len(SNOW)], pos)
            else:   # g, T
                dense = 0.9 if k == "T" else 0.28
                near_temple = 15 <= tx <= 22 and 23 <= ty <= 28
                if (tx, ty) not in reserved and rnd.random() < (0.55 if near_temple else dense):
                    img.paste(PINK_TREE if near_temple else TREE, pos)
                else:
                    img.paste(GRASS[(tx * 7 + ty) % len(GRASS)], pos)
    # shores: a black line where land meets sea, and white foam beyond it
    a = np.array(img)
    sea = np.array([[terrain[y // T][x // T] == "~" for x in range(W)] for y in range(H)])
    lake = np.array([[terrain[y // T][x // T] == "w" for x in range(W)] for y in range(H)])

    def grow(m, r):
        g = m.copy()
        for _ in range(r):
            g = g | np.roll(g, 1, 0) | np.roll(g, -1, 0) | np.roll(g, 1, 1) | np.roll(g, -1, 1)
        return g
    land = ~sea
    a[sea & grow(land, 1)] = INK
    a[sea & grow(land, 2) & ~grow(land, 1)] = (248, 248, 248)
    wet = ~lake & ~sea
    a[lake & grow(wet, 1)] = (24, 40, 88)
    a[wet & grow(lake, 1)] = (40, 128, 56)
    img = Image.fromarray(a)
    for name, x, y in DECOR:
        img.paste(S[name], (x, y), S[name])
    for name, x, y, _n in PLACES:
        img.paste(S[name], (x, y), S[name])
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    img = build()
    big = img.resize((W * 3, H * 3), Image.NEAREST)
    big.save(os.path.join(OUT, "neo_continent_sketch.png"))
    d = ImageDraw.Draw(big)
    for name, x, y, n in PLACES:
        if n is None:
            continue
        cx, cy = (x + S[name].width) * 3 - 4, y * 3 - 4
        d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(255, 255, 255), outline=(0, 0, 0), width=2)
        t = str(n)
        d.text((cx - 3 * len(t), cy - 6), t, fill=(0, 0, 0))
    big.save(os.path.join(OUT, "neo_continent_sketch_numbered.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
