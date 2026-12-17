"""Neo Continent sketch built from the downloaded Game Boy tile packs, painted in GBC colours.

Same layout as tools/neo_map_draw.py (the user's concept, places 1-18), but at 16-pixel tiles
(640x480, 4x4 Game Boy screens). Every green 4-shade piece is recoloured by zones: water, land,
rock, roofs and walls each get their own 4-colour ramp, so a shore tile is blue on one side and
green on the other.

The packs live in reference/packs/ (gitignored: they may not be redistributed loose).
Only a picture for the user to judge.

    python tools/neo_map_packs.py   -> tools/mockups/neo_packs.png (x2) and neo_packs_numbered.png
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw

import neo_map_draw as N

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PK = os.path.join(ROOT, "reference", "packs")
FREE = os.path.join(PK, "Free_1.1", "Free")
OUT = os.path.join(ROOT, "tools", "mockups")
S = 2                                    # scale against the 320x240 layout
W, H, T = N.W * S, N.H * S, 16
TW, TH = W // T, H // T
GB = [(7, 24, 33), (48, 104, 80), (134, 192, 108), (224, 248, 207)]
INK = N.INK

# 4-colour ramps, darkest first
R = {
    "grass": [INK, N.GRASS_D, N.GRASS, N.GRASS_L],
    "tree": [INK, N.TREE_D, N.TREE_M, N.TREE_L],
    "sea": [INK, N.SEA_D, N.SEA, (152, 200, 255)],
    "lake": [INK, N.LAKE_D, N.LAKE, N.LAKE_L],
    "sand": [INK, N.SAND_D, N.SAND, N.SAND_L],
    "rock": [INK, N.CLIFF_D, N.CLIFF, N.CLIFF_L],
    "snow": [INK, N.SNOW_D, N.SNOW_M, N.SNOW],
    "snowtree": [INK, (24, 88, 72), (120, 176, 200), N.SNOW],
    "dark": [INK, N.DARK_D, N.DARK, N.DARK_L],
    "deadtree": [INK, (48, 24, 64), N.DARK_D, N.DARK],
    "crystal": [INK, (144, 24, 120), N.MAGENTA, N.MAGENTA_L],
    "stone": [INK, N.STONE_D, N.STONE, N.STONE_L],
    "wood": [INK, (88, 48, 16), (152, 88, 32), (232, 200, 120)],
    "path": [INK, N.PATH_D, N.PATH, (248, 232, 176)],
    "wall": [INK, N.CREAM_D, N.CREAM, (255, 252, 240)],
    "pink": [INK, N.PINK_D, N.PINK, N.PINK_L],
    "gold": [INK, N.GOLD_D, N.GOLD, N.GOLD_L],
    "steel": [INK, (56, 64, 96), (120, 136, 168), (200, 216, 240)],
    "ff": [INK, (64, 16, 48), (136, 24, 72), (224, 48, 96)],
}
ROOFS = {"blue": [INK, N.BLUE_D, N.BLUE, N.BLUE_L], "sky": [INK, N.BLUE, N.BLUE_L, N.WHITE],
         "green": R["tree"], "grey": R["stone"], "purple": R["dark"], "ice": R["lake"],
         "night": [INK, (40, 16, 72), N.DARK_D, N.DARK], "orange": [INK, N.CLIFF_D, N.ORANGE, N.GOLD_L],
         "red": [INK, N.RED_D, N.RED, (248, 136, 120)]}
GROUND = {"g": "grass", "T": "grass", "i": "grass", "s": "sand", "M": "rock", "n": "snow", "d": "dark", "w": "lake", "~": "sea"}

rnd = random.Random(7)
_cache = {}


def load(rel, box=None):
    key = (rel, box)
    if key not in _cache:
        im = Image.open(os.path.join(PK, rel)).convert("RGBA")
        _cache[key] = im.crop(box) if box else im
    return _cache[key]


def cut(rel, box=None, only=None):
    """A nature piece without the ground square it was drawn on (all that is outside its outline)."""
    im = load(rel, box).copy()
    w, h = im.size
    border = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]
    a = np.asarray(im).copy()
    z = flood_zone(im, border)
    if only is not None:                              # flood only through that shade
        idx = shade_index(im)
        z = np.zeros(idx.shape, int)
        stack = [b for b in border if idx[b[1], b[0]] == only]
        while stack:
            x, y = stack.pop()
            if 0 <= x < w and 0 <= y < h and not z[y, x] and idx[y, x] == only:
                z[y, x] = 1
                stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    a[z == 1, 3] = 0
    return Image.fromarray(a, "RGBA")


def shade_index(im):
    """Array of 0..3 shade indices (-1 = transparent) for a green 4-shade piece."""
    a = np.asarray(im)
    idx = np.full(a.shape[:2], -1, int)
    for i, c in enumerate(GB):
        idx[(a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]) & (a[..., 3] > 0)] = i
    return idx


def paint(im, ramps, zones=None):
    """Recolour a piece. ramps: one ramp, or a list indexed by the zones array."""
    idx = shade_index(im)
    if zones is None:
        zones, ramps = np.zeros(idx.shape, int), [ramps]
    out = np.zeros(idx.shape + (4,), np.uint8)
    for z, ramp in enumerate(ramps):
        for i, c in enumerate(ramp):
            m = (idx == i) & (zones == z)
            out[m] = (tuple(c) + (255,))[:4]
    return Image.fromarray(out, "RGBA")


def bands(im, cuts):
    """Zones by rows: zone k from cuts[k-1] to cuts[k]."""
    z = np.zeros((im.height, im.width), int)
    for k, y in enumerate(cuts, 1):
        z[y:] = k
    return z


def flood_zone(im, seeds):
    """Zone 1 = the part reachable from the seed pixels without crossing the darkest outline."""
    idx = shade_index(im)
    h, w = idx.shape
    z = np.zeros((h, w), int)
    stack = [s for s in seeds if idx[s[1], s[0]] > 0]
    while stack:
        x, y = stack.pop()
        if not (0 <= x < w and 0 <= y < h) or z[y, x] or idx[y, x] <= 0:
            continue
        z[y, x] = 1
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return z


# ------------------------------------------------------------------ the land, per 16px tile
def kind(tx, ty):
    if 0 <= tx < TW and 0 <= ty < TH:
        return N.COARSE[ty // 2][tx // 2]
    return "~"


def is_water(k):
    return k in "~w"


def ground_tile(k, tx, ty):
    name = GROUND[k]
    if k == "s":
        src = load("Free_1.1/Free/Sand/Sand_1.png")
    elif is_water(k):
        src = load("Free_1.1/Free/Water Tiles/Water_1.png")
    else:
        g = load("Free_1.1/Free/Nature/Grass_16x16.png")
        r = random.Random(tx * 977 + ty * 131)
        c, rr = r.randrange(3), r.randrange(3)
        src = g.crop((c * 16, rr * 16, c * 16 + 16, rr * 16 + 16))
    return paint(src, R[name])


# shore autotiles: quarters of the 3x3 "outer" / "inner" sets, the land side recoloured apart
_shore = {}


def shore_piece(sheet, col, row, water, land):
    key = (sheet, col, row, water, land)
    if key not in _shore:
        src = load(f"Free_1.1/Free/Water Tiles/{sheet}.png", (col * 16, row * 16, col * 16 + 16, row * 16 + 16))
        if sheet.endswith("Outer_16x16"):
            seeds = []
            if col == 0: seeds += [(0, y) for y in range(16)]
            if col == 2: seeds += [(15, y) for y in range(16)]
            if row == 0: seeds += [(x, 0) for x in range(16)]
            if row == 2: seeds += [(x, 15) for x in range(16)]
        else:
            cx, cy = (15 if col == 0 else 0), (15 if row == 0 else 0)
            seeds = [(cx, cy), (cx, 15 - cy if False else cy), (abs(cx - 1), cy), (cx, abs(cy - 1))]
        z = flood_zone(src, seeds)
        _shore[key] = paint(src, [R[water], R[land]], z)
    return _shore[key]


def shore_tile(tx, ty, water_kind):
    """Water tile with land around: built from 4 quarters (8x8)."""
    water = GROUND[water_kind]
    sand = any(kind(tx + a, ty + b) == "s" for a in (-1, 0, 1) for b in (-1, 0, 1))
    sheet = "Water_1_Sand_1" if sand else "Water_1_Grass"
    lands = [kind(tx + a, ty + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if not is_water(kind(tx + a, ty + b))]
    land = GROUND[max(set(lands), key=lands.count)] if lands else "grass"
    if water_kind == "w" and land == "lake":
        land = "grass"
    out = Image.new("RGBA", (16, 16))
    any_land = False
    for qy in (0, 1):
        for qx in (0, 1):
            dx, dy = (-1 if qx == 0 else 1), (-1 if qy == 0 else 1)
            land_k = lambda a, b: not is_water(kind(tx + a, ty + b)) or (kind(tx + a, ty + b) != water_kind)
            h, v, d = land_k(dx, 0), land_k(0, dy), land_k(dx, dy)
            col, row = (0 if dx < 0 else 2), (0 if dy < 0 else 2)
            if h and v:
                piece = shore_piece(sheet + "_Outer_16x16", col, row, water, land)
            elif v:
                piece = shore_piece(sheet + "_Outer_16x16", 1, row, water, land)
            elif h:
                piece = shore_piece(sheet + "_Outer_16x16", col, 1, water, land)
            elif d:
                piece = shore_piece(sheet + "_Inner_16x16", 2 - col, 2 - row, water, land)
            else:
                piece = shore_piece(sheet + "_Outer_16x16", 1, 1, water, land)
            any_land |= h or v or d
            out.paste(piece.crop((qx * 8, qy * 8, qx * 8 + 8, qy * 8 + 8)), (qx * 8, qy * 8))
    return out if any_land else None


# ------------------------------------------------------------------ pieces
def outdoors(box, ramp, zones=None):
    return paint(load("outdoors.png", box), ramp, zones)


def tree_round():
    im = load("outdoors.png", (112, 32, 144, 64))
    return paint(im, [R["tree"], R["rock"]], bands(im, [22]))


def tree_small(ramp="tree"):
    im = load("outdoors.png", (64, 16, 80, 48))
    return paint(im, [R[ramp], R["rock"] if ramp == "tree" else R["deadtree"]], bands(im, [17]))


def pine(big=False, ramp="tree"):
    im = cut("Free_1.1/Free/Nature/Tree_Pine_4_16x32.png") if big else cut("Free_1.1/Free/Nature/Tree_Pine_2_16x16.png")
    return paint(im, R[ramp])


def house(roof):
    """The small village house (64x40) narrowed to 48, roof recoloured per club."""
    full = load("small-village-tileset.png", (0, 64, 64, 104))
    im = Image.new("RGBA", (48, 40))
    im.paste(full.crop((0, 0, 24, 40)), (0, 0))
    im.paste(full.crop((40, 0, 64, 40)), (24, 0))
    return paint(im, [ROOFS[roof], R["wall"]], bands(im, [20]))


def hall(roof, wall="wall"):
    """A big timber hall from the modular house set: roof (64x48) over an arched front."""
    roof_im = load("GB Modular Houses/GB Modular Houses/tileset.png", (0, 0, 64, 48))
    front = load("GB Modular Houses/GB Modular Houses/tileset.png", (0, 48, 64, 112))
    im = Image.new("RGBA", (64, 112 - 48 + 48))
    im.paste(front, (0, 48))
    im.alpha_composite(roof_im, (0, 0))
    return paint(im, [ROOFS[roof] if roof in ROOFS else R[roof], R[wall]], bands(im, [52]))


def stadium():
    im = load("GB Modular Houses/GB Modular Houses/tileset.png", (240, 0, 384, 144))
    idx = shade_index(im)
    z = np.zeros(idx.shape, int)
    z[idx == 3] = 2                                   # the light floor -> sand court
    z[(idx == 0)] = 0
    a = np.asarray(im)[..., 3] > 0
    z[~a] = 0
    z[idx == 1] = 3                                   # the big flat roof -> red
    return paint(im, [R["stone"], R["grass"], R["path"], ROOFS["red"]], z)


def modern(ramp):
    im = load("GB Modular Houses/GB Modular Houses/tileset.png", (160, 160, 224, 208))
    return paint(im, [R[ramp], R["wall"]], bands(im, [32]))


def bunker():
    im = load("GB Modular Houses/GB Modular Houses/tileset.png", (0, 160, 144, 208))
    return paint(im, R["ff"])


def temple():
    im = load("outdoors.png", (160, 80, 224, 160))
    return paint(im, [R["wall"], R["gold"]], bands(im, [48]))


def stall():
    im = load("outdoors.png", (288, 64, 336, 96))
    return paint(im, [ROOFS["red"], R["wood"]], bands(im, [12]))


def fountain():
    return outdoors((288, 0, 336, 48), R["stone"])


def slime(colour, frame=0):
    im = load(f"slimes/PocketWitch-Slimes_v2.1/Slimes/{colour} slime/slime_{colour}_front.png")
    return im.crop((frame * 16, 0, frame * 16 + 16, 14))


def old_piece(fn, w, h, *a):
    """A landmark from the hand-drawn sketch (no pack has one), drawn at x2."""
    im = Image.new("RGBA", (w, h), (255, 0, 255, 255))
    rgb = im.convert("RGB")
    fn(rgb, 0, 0, *a)
    arr = np.asarray(rgb.convert("RGBA")).copy()
    mag = (arr[..., 0] == 255) & (arr[..., 1] == 0) & (arr[..., 2] == 255)
    arr[mag, 3] = 0
    out = Image.fromarray(arr, "RGBA")
    return out.resize((w * S, h * S), Image.NEAREST)


# ------------------------------------------------------------------ the map
# where each place goes now (top-left, in the 640x480 map) and what it is
SPOTS = [
    ("airport", 1, 122, 100), ("harbour", 2, 12, 120), ("stadium", 3, 236, 92), ("Flying", 4, 156, 52),
    ("Bug", 5, 404, 52), ("Normal", 6, 380, 140), ("Ghost", 7, 168, 196), ("metal", 8, 84, 212),
    ("Ice", 9, 516, 52), ("Dark", 10, 424, 300), ("Ground", 11, 248, 300), ("ex", 12, 308, 20),
    ("lake", 13, 504, 196), ("trade", 14, 184, 340), ("question", 15, 244, 404), ("temple", 16, 272, 392),
    ("ff", 17, 488, 308), ("monument", 18, 32, 408),
]
CLUB_ROOF = {"Flying": "sky", "Bug": "green", "Normal": "grey", "Ghost": "purple", "Ice": "ice",
             "Dark": "night", "Ground": "orange", "harbour": "blue", "trade": "blue"}


def piece_for(name):
    if name in CLUB_ROOF:
        return house(CLUB_ROOF[name])
    return {
        "airport": lambda: modern("steel"),
        "stadium": stadium,
        "metal": lambda: hall("steel", "stone"),
        "ex": lambda: hall("gold", "sand"),
        "lake": lambda: hall("sky", "wall"),
        "temple": lambda: old_piece(N.temple, 25, 18),
        "ff": lambda: old_piece(N.ff_fortress, 28, 19),
        "monument": lambda: old_piece(N.monument, 10, 13),
        "question": lambda: old_piece(N.question_stone, 10, 10),
    }[name]()


PATHS = [
    [(136, 166), (136, 150)], [(60, 166), (136, 166), (136, 190)], [(180, 108), (180, 120), (470, 120)],
    [(150, 120), (150, 150)], [(330, 120), (330, 140)], [(470, 120), (470, 108)], [(540, 120), (540, 108)],
    [(470, 120), (540, 120)], [(308, 120), (308, 92)], [(344, 72), (344, 92)],
    [(308, 236), (308, 300)], [(308, 250), (192, 250), (192, 238)], [(308, 250), (404, 250), (404, 182)],
    [(108, 264), (108, 250), (192, 250)], [(308, 300), (308, 396)], [(308, 340), (208, 340), (208, 380)],
    [(308, 380), (548, 380), (548, 356)], [(448, 380), (448, 342)], [(308, 380), (300, 380)],
    [(52, 420), (120, 420), (120, 380)], [(404, 182), (404, 180)], [(530, 196), (530, 120)],
]


def path_tiles():
    tiles = set()
    for run in PATHS:
        for (x0, y0), (x1, y1) in zip(run, run[1:]):
            for x in range(min(x0, x1), max(x0, x1) + 1, 4):
                for y in range(min(y0, y1), max(y0, y1) + 1, 4):
                    tiles.add((x // T, y // T))
    return tiles


def path_tile(tx, ty, paths, base):
    """Gravel path autotile over the ground."""
    out = base.copy()
    sheet_o = "Free_1.1/Free/Path Tiles/Path_Gravel_Outer_16x16.png"
    sheet_i = "Free_1.1/Free/Path Tiles/Path_Gravel_Inner_16x16.png"
    on = lambda a, b: (tx + a, ty + b) in paths
    for qy in (0, 1):
        for qx in (0, 1):
            dx, dy = (-1 if qx == 0 else 1), (-1 if qy == 0 else 1)
            h, v, d = not on(dx, 0), not on(0, dy), not on(dx, dy)
            col, row = (0 if dx < 0 else 2), (0 if dy < 0 else 2)
            if h and v: c, r, sh = col, row, sheet_o
            elif v: c, r, sh = 1, row, sheet_o
            elif h: c, r, sh = col, 1, sheet_o
            elif d: c, r, sh = 2 - col, 2 - row, sheet_i
            else: c, r, sh = 1, 1, sheet_o
            src = load(sh, (c * 16, r * 16, c * 16 + 16, r * 16 + 16))
            q = paint(src, R["path"]).crop((qx * 8, qy * 8, qx * 8 + 8, qy * 8 + 8))
            out.alpha_composite(q, (qx * 8, qy * 8))
    return out


def build():
    img = Image.new("RGBA", (W, H), R["sea"][2] + (255,))
    paths = path_tiles()
    # 1. ground, water and shores
    for ty in range(TH):
        for tx in range(TW):
            k = kind(tx, ty)
            tile = None
            if is_water(k):
                tile = shore_tile(tx, ty, k)
            if tile is None:
                tile = ground_tile(k, tx, ty)
            img.alpha_composite(tile, (tx * T, ty * T))
    # 2. mountains: cliff faces where the rock plateau ends
    for ty in range(TH - 1):
        for tx in range(TW):
            if kind(tx, ty) == "M" and kind(tx, ty + 1) != "M":
                left, right = kind(tx - 1, ty) != "M", kind(tx + 1, ty) != "M"
                c = 0 if left else 2 if right else 1
                face = load("Free_1.1/Free/Cliff tiles/Cliff_Short_16x16.png", (c * 16, 0, c * 16 + 16, 32))
                img.alpha_composite(paint(face, R["rock"]), (tx * T, ty * T))
    # 3. paths (and bridges where they cross water)
    taken = set()
    for (tx, ty) in sorted(paths):
        if not (0 <= tx < TW and 0 <= ty < TH):
            continue
        k = kind(tx, ty)
        if is_water(k):
            vert = (tx, ty - 1) in paths or (tx, ty + 1) in paths
            if vert and not ((tx - 1, ty) in paths or (tx + 1, ty) in paths):
                br = paint(load("Free_1.1/Free/Man made/Bridge_Simple_Vertical_16x32.png", (0, 8, 16, 24)), R["wood"])
            else:
                br = paint(load("Free_1.1/Free/Man made/Bridge_Simple_Horizontal_16x32.png", (8, 0, 24, 16)), R["wood"])
            img.alpha_composite(br, (tx * T, ty * T))
        else:
            base = img.crop((tx * T, ty * T, tx * T + T, ty * T + T))
            img.paste(path_tile(tx, ty, paths, base), (tx * T, ty * T))
        taken.add((tx, ty))
    # 4. buildings (reserve their tiles first so nature stays clear)
    placed = []
    for name, n, x, y in SPOTS:
        p = piece_for(name)
        placed.append((name, n, x, y, p))
        for tx in range((x - 4) // T, (x + p.width + 4) // T + 1):
            for ty in range((y - 4) // T, (y + p.height + 8) // T + 1):
                taken.add((tx, ty))
    # 5. nature, back to front
    sprites = []
    for ty in range(TH):
        for tx in range(TW):
            if (tx, ty) in taken:
                continue
            k, r = kind(tx, ty), rnd.random()
            x, y = tx * T, ty * T
            near_path = any((tx + a, ty + b) in paths for a in (-1, 0, 1) for b in (-1, 0, 1))
            if k == "T" and r < 0.8 and not near_path:
                sprites.append((y + 16, tree_round(), x - 8, y - 16) if r < 0.45 else (y + 16, pine(True), x, y - 16))
            elif k == "g":
                if r < 0.08 and not near_path:
                    sprites.append((y + 16, tree_round(), x - 8, y - 16))
                elif r < 0.14:
                    sprites.append((y, paint(load("Free_1.1/Free/Nature/Grass_Tall_16x16.png", (0, 0, 16, 16)), R["grass"]), x, y))
                elif r < 0.19:
                    sprites.append((y, outdoors((112, 16, 128, 32), [R["pink"], R["grass"]],
                                                bands(load("outdoors.png", (112, 16, 128, 32)), [8])), x, y))
            elif k == "n" and r < 0.35:
                sprites.append((y + 16, pine(r < 0.2, "snowtree"), x, y - (16 if r < 0.2 else 0)))
            elif k == "s":
                if r < 0.05:
                    sprites.append((y + 16, paint(cut("Free_1.1/Free/Nature/Cactus_1.png", only=3), R["tree"]), x + 4, y))
                elif r < 0.08:
                    sprites.append((y + 16, paint(cut("Free_1.1/Free/Nature/Rock_big_1_16x16.png"), R["rock"]), x, y))
                elif r < 0.10:
                    sprites.append((y + 16, paint(cut("Free_1.1/Free/Nature/Skull_sand_16x16.png"), R["sand"]), x, y))
            elif k == "M" and r < 0.35 and kind(tx, ty + 1) == "M":
                sprites.append((y + 16, paint(cut("Free_1.1/Free/Nature/Rock_big_2_16x16.png"), R["rock"]), x, y))
            elif k == "d":
                if r < 0.10:
                    sprites.append((y + 16, tree_small("deadtree"), x, y - 16))
                elif r < 0.16:
                    sprites.append((y + 16, paint(cut("Free_1.1/Free/Nature/Rock_big_1_16x16.png"), R["crystal"]), x, y))
    # palms on the sandy coast, rocks in the sea
    for ty in range(TH):
        for tx in range(TW):
            if kind(tx, ty) == "s" and (tx, ty) not in taken and any(is_water(kind(tx + a, ty + b)) for a in (-1, 1) for b in (-1, 1)) \
                    and rnd.random() < 0.3:
                im = cut("Free_1.1/Free/Nature/Tree_Palm_32x32.png")
                sprites.append((ty * T + 16, paint(im, [R["tree"], R["sand"]], bands(im, [20])), tx * T - 8, ty * T - 16))
    for x, y in ((30, 40), (600, 250), (250, 452), (600, 444), (130, 456)):
        sprites.append((y + 16, paint(cut("Free_1.1/Free/Nature/Rock_big_2_16x16.png"), R["stone"]), x, y))
    # set pieces
    cave = load("Free_1.1/Free/Cave/Cave_Entrance_48x32.png")
    sprites.append((392, paint(cave, R["rock"]), 40, 360))
    sprites.append((382, stall(), 234, 352))
    sprites.append((260, fountain(), 280, 236 - 44 + 40))
    for fx in range(0, 48, 8):
        sprites.append((132, paint(load("Free_1.1/Free/Man made/Fence_Picket_8x16.png", (8, 0, 16, 16)), R["wood"]), 200 + fx, 116))
    for lx, ly in ((228, 190), (390, 190)):
        sprites.append((ly + 48, paint(load("Free_1.1/Free/Man made/Lampost_16x48.png"), R["steel"]), lx, ly))
    sign = paint(load("Free_1.1/Free/Man made/Signs_16x16.png", (0, 0, 16, 16)), R["wood"])
    for sx, sy in ((152, 136), (384, 236), (290, 296), (160, 296), (440, 342)):
        sprites.append((sy + 16, sign, sx, sy))
    # dock at the harbour
    for dx in range(0, 48, 16):
        sprites.append((150, paint(load("Free_1.1/Free/Man made/Bridge_Simple_Horizontal_16x32.png", (8, 0, 24, 16)), R["wood"]), dx, 168))
    for name, n, x, y, p in placed:
        sprites.append((y + p.height, p, x, y))
    # wild slimes as fauna
    for col, (x, y) in zip(("green", "blue", "gold", "lightblue", "maroon", "aquamarine"),
                           ((104, 136), (440, 96), (240, 280), (560, 140), (460, 420), (420, 280))):
        sprites.append((y + 14, slime(col), x, y))
    for _z, im, x, y in sorted(sprites, key=lambda s: s[0]):
        img.alpha_composite(im, (x, y))
    return img.convert("RGB"), placed


def main():
    os.makedirs(OUT, exist_ok=True)
    img, placed = build()
    big = img.resize((W * 2, H * 2), Image.NEAREST)
    big.save(os.path.join(OUT, "neo_packs.png"))
    d = ImageDraw.Draw(big)
    for name, n, x, y, p in placed:
        cx, cy = (x + p.width) * 2, y * 2
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=N.WHITE, outline=INK, width=3)
        d.text((cx - 3 * len(str(n)), cy - 6), str(n), fill=INK)
    big.save(os.path.join(OUT, "neo_packs_numbered.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
