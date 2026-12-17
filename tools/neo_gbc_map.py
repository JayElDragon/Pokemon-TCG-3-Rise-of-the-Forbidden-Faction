"""Neo Continent as a one-screen Game Boy Color overworld map, in the style of the game's own
TCG Island map (game/assets/maps/tcg island.png): blue sea with little white waves, bright grass
with white and dark-green specks, a black shadow band and white surf under south coasts, pill
trees, and every place as a small icon with a black outline and a white halo.

Everything is drawn here, pixel by pixel; only the palette and the 8x8 grass speck pattern follow
the TCG Island map so both maps look like the same game. Places 1-18 follow the user's concept.

    python tools/neo_gbc_map.py  -> tools/mockups/neo_gbc.png (x4), neo_gbc_numbered.png, neo_gbc_1x.png
"""
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "mockups")
W, H = 160, 144

P = {
    "~": (72, 24, 248), "g": (64, 208, 0), "G": (8, 120, 0), "k": (8, 0, 40), "w": (248, 248, 248),
    "s": (200, 144, 48), "b": (120, 48, 0), "r": (248, 0, 0), "R": (160, 0, 24), "y": (248, 216, 0),
    "o": (240, 136, 40), "t": (248, 232, 176), "e": (176, 176, 192), "E": (104, 104, 128),
    "c": (136, 200, 248), "B": (40, 96, 216), "p": (136, 80, 184), "q": (72, 32, 112), "Q": (40, 16, 64),
    "m": (232, 56, 168), "v": (184, 136, 224), "n": (232, 240, 255), "N": (168, 184, 232), "l": (64, 136, 248),
}
SEA, GRASS = P["~"], P["g"]

# ------------------------------------------------------------------ the land, 8x8 cells (20 x 18)
# ~ sea  g grass  T forest  s desert  M rocky mountain  n snow  w lake  i islet  d dark land
LAND = [
    "~~~~~~~~~~~~~~~~~~~~",
    "~~~~gTTTggTTTTggnn~~",
    "~~~gTTTgggTTTTTnnnn~",
    "~~ggTgggggTTTTTgnnn~",
    "~~gggggggggTTTTTgnn~",
    "~ssggTTggggTTTTTgnn~",
    "~ssggTTTgggTTTTgwwnn",
    "~~ggggggggggTTgwwwgg",
    "~~ggggggggggggwwiiwg",
    "~MMMgggggTTgggwwiiwg",
    "~MMMMgggggggggwwwwgg",
    "~MMMMMsssssggwwwwgg~",
    "~MMMMsssssssswddddd~",
    "~~MMssssssssswdddddd",
    "~ggMssssssssgwddddd~",
    "~gg~~ssggggggwdddd~~",
    "~~~~~~ggggggg~~dd~~~",
    "~~~~~~~~~~~~~~~~~~~~",
]
assert len(LAND) == 18 and all(len(r) == 20 for r in LAND), [len(r) for r in LAND]
WATER = "~w"

GRASS_TILE = ["gggggggg", "gggggggg", "gggggwgg", "ggwgggGg", "gggGgggg", "gggggggg", "gggggggg", "wggggggg"]
SNOW_TILE = ["nnnnnnnn", "nnnnnnnn", "nnnnnNnn", "nnwnnnnn", "nnnNnnnn", "nnnnnnnn", "nnnnnnnn", "Nnnnnnnn"]
DARK_TILE = ["pppppppp", "pppppppp", "pppppqpp", "ppvpppqp", "pppqpppp", "pppppppp", "pppppppp", "qppppppp"]


def hsh(x, y, s=0):
    return ((x * 73856093) ^ (y * 19349663) ^ (s * 83492791)) & 0xFFFF


def cell(cx, cy):
    if 0 <= cx < 20 and 0 <= cy < 18:
        return LAND[cy][cx]
    return "~"


def kind_at(x, y):
    """Kind of a pixel; borders between two land kinds are ragged, sea coasts stay on the grid."""
    k = cell(x // 8, y // 8)
    if k in WATER:
        return k
    jx = (hsh(x // 4, y // 4, 1) % 5) - 2
    jy = (hsh(x // 4, y // 4, 2) % 5) - 2
    k2 = cell((x + jx) // 8, (y + jy) // 8)
    return k if k2 in WATER else k2


def build_kinds():
    K = [[kind_at(x, y) for x in range(W)] for y in range(H)]
    water = lambda x, y: not (0 <= x < W and 0 <= y < H) or K[y][x] in WATER
    # round the convex corners of the coasts (and of the lake), twice for a softer curve
    for _ in range(2):
        cut = []
        for y in range(H):
            for x in range(W):
                if K[y][x] in WATER:
                    continue
                n = [water(x + 1, y), water(x - 1, y), water(x, y + 1), water(x, y - 1)]
                if (n[0] or n[1]) and (n[2] or n[3]):
                    near = [K[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                            if 0 <= x + a < W and 0 <= y + b < H and K[y + b][x + a] in WATER]
                    cut.append((x, y, near[0] if near else "~"))
        for x, y, k in cut:
            K[y][x] = k
    return K


# ------------------------------------------------------------------ drawing helpers
def put(img, x, y, ch):
    if ch in P and 0 <= x < W and 0 <= y < H:
        img.putpixel((x, y), P[ch])


def stamp(img, rows, x0, y0, sub=None, halo=False):
    rows = [r for r in rows.strip("\n").split("\n")]
    rows = [r.strip() for r in rows]
    sub = sub or {}
    pts = set()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                pts.add((x0 + x, y0 + y))
    if halo:
        for x, y in pts:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (x + a, y + b) not in pts:
                        put(img, x + a, y + b, "w")
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                put(img, x0 + x, y0 + y, sub.get(ch, ch))
    return max(len(r) for r in rows), len(rows)


# ------------------------------------------------------------------ icons (drawn here)
HOUSE = """
...kkkkkkkk...
..kRRRRRRRRk..
.kRLLRRRRRRRk.
kRLRRRRRRRRRRk
kRRRRRRRRRRRRk
kDDDDDDDDDDDDk
kkkkkkkkkkkkkk
.kttttttttttk.
.ktkktttkcckk.
.ktkktttkcckk.
.ktkktttttttk.
.kkkkkkkkkkkk.
"""
CASTLE = """
kk.kk.....kk.kk.
kAkAk.....kAkAk.
kAAAk.kkk.kAAAk.
kALAk.kFk.kALAk.
kAAAkkkkkkkAAAk.
kAAAkAAAAAkAAAk.
kALAkALAAAkALAk.
kAAAkAAAAAkAAAk.
kAkAkAAkAAkAkAk.
kAAAkAkkkAkAAAk.
kDDDkDkkkDkDDDk.
kkkkkkkkkkkkkkk.
"""
STADIUM = """
.....kkkkkkkkkkkkkk.....
...kkyyyyyyyyyyyyyykk...
..kyyrrrrrrrrrrrrrryyk..
.kyrrkkkkkkkkkkkkkkrryk.
kyrrkgGggggwwggggGgkrryk
kyrkgggggwwwwwwgggggkryk
kyrkggggwggwwggwggggkryk
kyrkgggggwwwwwwgggggkryk
kyrrkgGggggwwggggGgkrryk
.kyrrkkkkkkkkkkkkkkrryk.
kkkyyrrrrrrrrrrrrrryykkk
kwwkkyyyyyyyyyyyyyykkwwk
kwkwkkkkkkkkkkkkkkkkwkwk
kwkwkwkwkwkkkkwkwkwkwkwk
kwkwkwkwkwkbbkwkwkwkwkwk
kkkkkkkkkkkkkkkkkkkkkkkk
"""
AIRPORT = """
.kkk............
.kck............
kkkkk...........
.kek............
.kek............
kkkkkkkkkkkkkkkk
ktttttttbttttttk
kttttttbbbtttttk
ktbbbbbbbbbbbbtk
kttttttbbbtttttk
ktttttttbttttttk
kttttttbbbtttttk
kttttttttttttttk
kkkkkkkkkkkkkkkk
"""
TEMPLE = """
.......kk.......
.....kkyykk.....
...kkyyRRyykk...
.kkyyyRyyRyyykk.
kyyyyyyRRyyyyyyk
kkkkkkkkkkkkkkkk
.kwkwkkkkkkwkwk.
.kwkwkkyykkwkwk.
.kwkwkkyykkwkwk.
.kwkwkkyykkwkwk.
kkkkkkkkkkkkkkkk
keeeeeeeeeeeeeek
kkkkkkkkkkkkkkkk
"""
FORTRESS = """
kk.kk..........kk.kk
kqkqk..........kqkqk
kqqqk.k.k.k.k.kqqqqk
kqpqkkqkqkqkqkkqpqqk
kqqqkqqqqqqqqqkqqqqk
kqrqkqqqkmmkqqkqrqqk
kqrqkqqkmyymkqkqrqqk
kqrqkqqqkmmkqqkqrqqk
kqqqkqqqqqqqqqkqqqqk
kqpqkqqkkkkkqqkqpqqk
kqqqkqkkkkkkkqkqqqqk
kQQQkQkkkkkkkQkQQQQk
kkkkkkkkkkkkkkkkkkkk
"""
TENT = """
.......kk.......
.....kkrwkk.....
...kkrwrwrwkk...
.kkrwrwrwrwrwkk.
krwrwrwrwrwrwrwk
kkkkkkkkkkkkkkkk
.ktttttkktttttk.
.ktttttkktttttk.
.kkkkkkkkkkkkkk.
"""
STONE = """
..kkkk..
.keeeek.
keekkeek
keeeekek
keeekeek
keeekeek
keeeeeek
keeekeek
kEEEEEEk
.kkkkkk.
"""
CRYSTAL = """
...kk...
..kcnk..
..kcnk..
.kccnnk.
.kBccnk.
.kBccnk.
.kBcnnk.
.kBccnk.
.kBBcnk.
..kBck..
.kkkkkk.
keeeeeek
kEEEEEEk
kkkkkkkk
"""
BRIDGE = """
kkkkkkkkkk
sskssksskk
bbkbbkbbkk
sskssksskk
kkkkkkkkkk
"""
BOAT = """
...kk....
...kwk...
...kwwk..
...kwwwk.
kkkkkkkkk
kbbbbbbbk
.kbbbbbk.
"""
ROCK = """
..kk...
.kssk..
ksbssk.
kssbbsk
kkkkkkk
"""
TREE = """
.kkk.
kgwGk
kwGGk
kggGk
kgGGk
kGGGk
.kkk.
..k..
"""
SNOW_TREE = """
.kkk.
knnNk
knNNk
kNnNk
kGNGk
kGGGk
.kkk.
..k..
"""
DEAD_TREE = """
.k.k.
kqkqk
.kqk.
.kqk.
..k..
"""
CACTUS = """
..k..
.kGk.
kkGkk
kGGGk
.kGk.
.kGk.
"""
CAVE = """
..kkkk..
.kkkkkk.
kkkkkkkk
kkkkkkkk
"""

ROOFS = {  # R roof, L light, D dark
    "blue": {"R": "B", "L": "c", "D": "k"}, "sky": {"R": "c", "L": "w", "D": "B"},
    "green": {"R": "G", "L": "g", "D": "k"}, "grey": {"R": "e", "L": "w", "D": "E"},
    "purple": {"R": "p", "L": "m", "D": "q"}, "ice": {"R": "n", "L": "w", "D": "c"},
    "night": {"R": "q", "L": "p", "D": "Q"}, "orange": {"R": "o", "L": "y", "D": "b"},
}
CASTLES = {"gold": {"A": "y", "L": "w", "D": "o", "F": "r"}, "steel": {"A": "e", "L": "w", "D": "E", "F": "B"},
           "lake": {"A": "c", "L": "w", "D": "B", "F": "y"}}

# (number, what, x, y): top-left corners on the 160x144 screen
PLACES = [  # each icon is centred on its 16x16 walking cell (the airport on its plate, like TCG Island)
    (1, "airport", 13, 24), (2, "harbour", 1, 114), (3, "stadium", 60, 48), (4, "house:sky", 49, 18),
    (5, "house:green", 113, 18), (6, "house:grey", 97, 66), (7, "house:purple", 49, 82),
    (8, "castle:steel", 16, 66), (9, "house:ice", 129, 34), (10, "house:night", 113, 114),
    (11, "house:orange", 81, 82), (12, "castle:gold", 80, 18), (13, "castle:lake", 128, 66),
    (14, "tent", 48, 100), (16, "temple", 80, 114), (17, "fortress", 126, 98),
]


def tcg_airport(img, x, y):
    """The airport icon copied pixel for pixel from the TCG Island map, halo included, so the
    airport looks the same on both maps. Source box: x 77-97, y 104-131 (the tower is x 81-87)."""
    src = Image.open(os.path.join(ROOT, "game", "assets", "maps", "tcg island.png")).convert("RGB")
    for sy in range(104, 132):
        for sx in range(77, 98):
            if sy >= 109 or 81 <= sx <= 87:
                img.putpixel((x + sx - 77, y + sy - 104), src.getpixel((sx, sy)))
    return 21, 28


def icon(img, what, x, y):
    if what == "airport":
        return tcg_airport(img, x, y)
    if what.startswith("house:"):
        return stamp(img, HOUSE, x, y, ROOFS[what.split(":")[1]], halo=True)
    if what.startswith("castle:"):
        return stamp(img, CASTLE, x, y, CASTLES[what.split(":")[1]], halo=True)
    if what == "harbour":
        return stamp(img, HOUSE, x, y, ROOFS["blue"], halo=True)
    return stamp(img, {"airport": AIRPORT, "stadium": STADIUM, "temple": TEMPLE, "fortress": FORTRESS,
                       "tent": TENT, "stone": STONE, "crystal": CRYSTAL}[what], x, y, halo=True)


def mountain(img, cx, base, h, snow=False):
    """A hill like TCG Island's volcano: a rounded, lumpy top with a black outline, the lit left
    side in sand with a few white highlights, the right side in brown shadow with black streaks."""
    left, right, rows = 1, 1, []
    for r in range(h):                                         # each side walks out on its own
        rows.append((left, right))
        left += 1 + (hsh(cx, r, 31) % 3 == 0)
        right += 1 + (hsh(cx, r, 32) % 4 == 0) - (r > 2 and hsh(cx, r, 33) % 5 == 0)
    lean = 0
    pts = {}
    for r, (lw, rw) in enumerate(rows):
        y = base - h + r
        for x in range(cx - lw, cx + rw + 1):
            pts[(x, y)] = r
    for (x, y), r in pts.items():
        mid = cx + (r // 3)                             # the light/shadow line slants right
        ch = "s" if x <= mid else "b"
        if x > mid + 1 and (x + y) % 4 == 0 and hsh(x, y, 22) % 3:
            ch = "k"
        if x <= mid and hsh(x, y, 21) % 11 == 0:
            ch = "w" if r < h // 2 else "b"
        if snow and r < h // 2:
            ch = "n" if x <= mid else "N"
        put(img, x, y, ch)
    # black outline on the top and the sides, none along the base
    for (x, y), r in pts.items():
        for dx, dy in ((0, -1), (-1, 0), (1, 0)):
            if (x + dx, y + dy) not in pts and y + dy < base:
                put(img, x + dx, y + dy, "k")


def build():
    K = build_kinds()
    img = Image.new("RGB", (W, H), SEA)
    rnd = random.Random(3)
    # ground
    for y in range(H):
        for x in range(W):
            k = K[y][x]
            if k in WATER:
                continue
            if k in "gTiM":
                ch = GRASS_TILE[y % 8][x % 8]
            elif k == "n":
                ch = SNOW_TILE[y % 8][x % 8]
            elif k == "d":
                ch = DARK_TILE[y % 8][x % 8]
            else:                                          # desert and rocky ground
                v = hsh(x, y, 5) % 89
                ch = "s" if v > 3 else ("w" if v == 0 else "b" if v < 3 else "k" if k == "s" else "b")
            put(img, x, y, ch)
    water = lambda x, y: not (0 <= x < W and 0 <= y < H) or K[y][x] in WATER
    land = lambda x, y: 0 <= x < W and 0 <= y < H and K[y][x] not in WATER
    # coasts: a dark-green lip on land, a black shadow band and white surf under south coasts,
    # a black edge on the east and west coasts (like TCG Island)
    for y in range(H):
        for x in range(W):
            if land(x, y) and water(x, y + 1) and K[y][x] in "gTiM":
                put(img, x, y, "G")
            if not water(x, y):
                continue
            if land(x, y - 1) or land(x, y - 2):
                put(img, x, y, "k")
            elif land(x, y - 3):
                put(img, x, y, "w" if hsh(x // 2, y, 7) % 3 else "k")
            elif land(x, y - 4) and hsh(x // 3, y, 8) % 4:
                put(img, x, y, "w")
            elif land(x - 1, y) or land(x + 1, y):
                put(img, x, y, "k")
            elif (land(x - 2, y) or land(x + 2, y)) and hsh(x, y // 2, 9) % 3:
                put(img, x, y, "w")
    # sea: little white waves and green specks on a 16x16 rhythm, never near a coast
    def open_sea(x0, y0, x1, y1):
        return all(water(x, y) for x in range(x0 - 3, x1 + 4) for y in range(y0 - 5, y1 + 3))
    for ty in range(0, H, 16):
        for tx in range(0, W, 16):
            for (wx, wy, dx, dy) in ((3, 5, 10, 6), (11, 13, 2, 14)):
                x, y = tx + wx, ty + wy
                if open_sea(x, y, x + 2, y + 1):
                    put(img, x + 1, y, "w")
                    for i in range(3):
                        put(img, x + i, y + 1, "w")
                if open_sea(tx + dx, ty + dy, tx + dx, ty + dy):
                    put(img, tx + dx, ty + dy, "g")
    # keep-out areas around the places
    busy = set()
    sizes = {}
    for n, what, x, y in PLACES:
        tmp = Image.new("RGB", (W, H))
        w, h = icon(tmp, what, x, y)
        sizes[n] = (w, h)
        for a in range(x - 3, x + w + 3):
            for b in range(y - 3, y + h + 3):
                busy.add((a, b))
    def free(x0, y0, w, h, kinds):
        if not (0 <= x0 + w // 2 < W and 0 <= y0 + h // 2 < H) or K[y0 + h // 2][x0 + w // 2] not in kinds:
            return False
        return all(0 <= x < W and 0 <= y < H and K[y][x] not in WATER and (x, y) not in busy
                   for x in range(x0, x0 + w) for y in range(y0, y0 + h))
    # mountains on the rocky west, with the cave
    for cx, base, h in ((24, 100, 14), (40, 106, 10)):
        mountain(img, cx, base, h)
        for x in range(cx - h, cx + h + 2):
            for y in range(base - h - 1, base + 1):
                busy.add((x, y))
    stamp(img, CAVE, 20, 96)
    # forests: rows of pill trees, staggered
    trees = []
    for y in range(0, H, 8):
        for x in range(0, W, 6):
            ox = x + (3 if (y // 8) % 2 else 0)
            k = K[min(H - 1, y + 4)][min(W - 1, ox + 2)]
            if k == "T" and free(ox, y, 5, 8, "T"):
                trees.append((TREE, ox, y))
            elif k == "n" and free(ox, y, 5, 8, "n") and hsh(ox, y, 11) % 2 == 0:
                trees.append((SNOW_TREE, ox, y))
            elif k == "d" and free(ox, y, 5, 5, "d") and hsh(ox, y, 12) % 4 == 0:
                trees.append((DEAD_TREE, ox, y + 2))
            elif k in "gi" and free(ox, y, 5, 8, "gi") and hsh(ox, y, 13) % 61 == 0:
                trees.append((TREE, ox, y))
            elif k == "s" and free(ox, y, 5, 6, "s") and hsh(ox, y, 14) % 29 == 0:
                trees.append((CACTUS, ox, y + 1))
    for rows, x, y in trees:
        stamp(img, rows, x, y)
        for a in range(x, x + 5):
            for b in range(y, y + 8):
                busy.add((a, b))
    # the sea: rocks and a boat at the harbour
    for x, y in ((6, 4), (32, 128), (146, 134), (100, 135)):
        stamp(img, ROCK, x, y)
    stamp(img, BOAT, 20, 128, halo=True)
    # places
    for n, what, x, y in PLACES:
        icon(img, what, x, y)
    # a plank bridge from the lake castle's islet to the east shore (the post-game Lakeside Hall)
    stamp(img, BRIDGE, 144, 70)
    return img, sizes


def main():
    os.makedirs(OUT, exist_ok=True)
    img, sizes = build()
    img.save(os.path.join(OUT, "neo_gbc_1x.png"))
    big = img.resize((W * 4, H * 4), Image.NEAREST)
    big.save(os.path.join(OUT, "neo_gbc.png"))
    d = ImageDraw.Draw(big)
    for n, what, x, y in PLACES:
        w, _h = sizes[n]
        cx, cy = (x + w) * 4, y * 4
        d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(255, 255, 255), outline=(0, 0, 0), width=3)
        d.text((cx - 3 * len(str(n)), cy - 6), str(n), fill=(0, 0, 0))
    big.save(os.path.join(OUT, "neo_gbc_numbered.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
