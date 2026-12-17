"""The booster pack, as hand-placed pixel art: 48x64 pixels shown at 4x.

Foil crimps top and bottom, a header with the TCG logo, a window with a burst of rays and a
medallion holding the type's emblem (16x16, drawn by hand below), sparkles, and a ribbon that
says BOOSTER. Every type has its own colours and emblem.

    body, top = pack_art("Fire")   # top is the strip that tears off; body has it cut out
"""
import math

import pygame

PX = 4
W, H = 48, 64

# per type: deep, dark, mid, light, shine
COLOURS = {
    "Fire": ((88, 16, 16), (152, 32, 24), (216, 72, 40), (248, 152, 72), (255, 232, 168)),
    "Water": ((16, 24, 88), (24, 56, 152), (48, 112, 216), (120, 184, 248), (224, 244, 255)),
    "Grass": ((16, 56, 24), (24, 104, 40), (56, 160, 64), (136, 216, 104), (232, 255, 200)),
    "Lightning": ((96, 64, 8), (160, 112, 8), (232, 184, 24), (255, 232, 96), (255, 252, 224)),
    "Psychic": ((48, 16, 80), (96, 40, 144), (152, 72, 200), (208, 152, 248), (252, 232, 255)),
    "Fighting": ((72, 32, 16), (128, 64, 24), (192, 112, 56), (236, 176, 120), (255, 236, 208)),
    "Colorless": ((48, 48, 72), (96, 96, 128), (160, 160, 188), (216, 216, 232), (255, 255, 255)),
}
INK = (24, 16, 32)
FOIL = ((96, 96, 120), (152, 152, 176), (200, 200, 220), (244, 244, 252))
GOLD = ((120, 72, 8), (192, 128, 16), (248, 200, 48), (255, 240, 160))
CREAM = (255, 250, 232)

# emblems: k outline, d dark, m mid, l light, w shine
EMBLEMS = {
    "Fire": """
.......k........
......kwk.......
......kwlk......
.....kwllk...k..
.....klmlk..kwk.
....klmmlk..klk.
...klmmdmlk.klk.
...klmddmmlkklk.
..klmmdwdmmlmmk.
..klmdwwwdmmmmk.
..klmdwwwwdmmmk.
..kmmdwwwwdmmdk.
..kdmmdwwdmmmdk.
...kdmmddmmmdk..
....kddmmmddk...
.....kkkkkkk....
""",
    "Water": """
.......kk.......
......kwmk......
......kwmk......
.....kwlmmk.....
.....kwlmmk.....
....kwllmmmk....
....kwlmmmmk....
...kwlmmmmmdk...
...kwlmmmmmdk...
..kwlmmmmmmmdk..
..klmmmmmmmmdk..
..klwmmmmmmmdk..
..kmwwmmmmmddk..
...kmmmmmmddk...
....kkddddkk....
......kkkk......
""",
    "Grass": """
.............kk.
..........kkkwk.
........kklllwk.
......kklllmmlk.
.....klllmmmdmk.
....kllmmmmdmmk.
...kllmmmmdmmdk.
...klmmmmdmmmdk.
..klmmmmdmmmdk..
..klmmmdmmmddk..
..kmmmdmmmddk...
..kmmdmmmddk....
..kmddmdddk.....
..kddkkkkk......
.kdkk...........
kk..............
""",
    "Lightning": """
........kkkkkk..
.......kwllllk..
......kwlllmk...
.....kwlllmk....
....kwlllmk.....
...kwlllmkkkkk..
..kwllllllllmk..
..kkkkkwlllmk...
.....kwlllmk....
....kwllmmk.....
...kwlmmdk......
...klmmdk.......
..klmdk.........
..kmdk..........
.kmdk...........
.kk.............
""",
    "Fighting": """
...kkkkkkkkk....
..kwlkwlkwlkk...
..klmklmklmkmk..
..klmklmklmkmk..
..kmmkmmkmmkmk..
..kkkkkkkkkkmk..
.kwllllllllkmk..
.klmmmmmmmmkdk..
.klmmmmmmmmmdk..
.kmmmmmmmmmmdk..
..kmmmmmmmmddk..
..kdmmmmmmdddk..
...kddddddddk...
....klmmmmdk....
....kmmmmddk....
....kkkkkkkk....
""",
    "Colorless": """
.......kk.......
.......kwk......
......kwlk......
......kwlmk.....
kkkkkkwllmkkkkkk
kwwwlllllmmmmmdk
.kwllllllmmmmdk.
..kwlllllmmmdk..
...kllllmmmmk...
...klllmmmmmk...
..klllmkkmmmdk..
..kllmk..kmmdk..
.kllmk....kmddk.
.klmk......kmdk.
kkkk........kkkk
................
""",
}

# 5x7 letters for the logo, 3x5 for the ribbon
BIG_GLYPHS = {
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
}
SMALL_GLYPHS = {
    "B": ["##.", "#.#", "##.", "#.#", "##."], "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "E": ["###", "#..", "##.", "#..", "###"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
}

_cache = {}


class Canvas:
    def __init__(self):
        self.s = pygame.Surface((W, H), pygame.SRCALPHA)

    def px(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            self.s.set_at((int(x), int(y)), col)

    def get(self, x, y):
        return tuple(self.s.get_at((x, y)))[:3]

    def rect(self, x, y, w, h, col):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, col)


def _psychic_emblem(c, x0, y0, pal):
    """An eye: almond outline, iris in rings, a pupil and a glint (drawn, not typed in)."""
    deep, dark, mid, light, shine = pal
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            half = 4.8 * (1 - (dx / 8.2) ** 2) if abs(dx) < 8.2 else -1
            if half < 0 or abs(dy) > half + 1:
                continue
            if abs(dy) > half:
                col = INK
            else:
                r = math.hypot(dx, dy)
                col = (CREAM if dy > -1 else (236, 228, 248)) if r > 4.3 else \
                    INK if r > 3.6 else light if r > 2.7 else mid if r > 1.6 else INK
            c.px(x0 + x, y0 + y, col)
    c.px(x0 + 6, y0 + 6, shine)
    c.px(x0 + 6, y0 + 5, (255, 255, 255))
    c.px(x0 + 5, y0 + 6, (255, 255, 255))
    # lashes
    for x, y in ((3, 2), (7, 1), (12, 2)):
        c.px(x0 + x, y0 + y, INK)


def _emblem(c, typ, x0, y0, pal):
    if typ == "Psychic":
        _psychic_emblem(c, x0, y0, pal)
        return
    deep, dark, mid, light, shine = pal
    m = {"k": INK, "d": dark, "m": mid, "l": light, "w": shine}
    for y, row in enumerate(EMBLEMS[typ].strip("\n").split("\n")):
        for x, ch in enumerate(row):
            if ch in m:
                c.px(x0 + x, y0 + y, m[ch])


def _text(c, glyphs, word, x0, y0, col, shade=None, outline=None, step=None):
    width = len(next(iter(glyphs.values()))[0])
    step = step or width + 1
    cells = set()
    for i, ch in enumerate(word):
        for gy, row in enumerate(glyphs[ch]):
            for gx, v in enumerate(row):
                if v == "#":
                    cells.add((x0 + i * step + gx, y0 + gy, gy))
    if outline:
        for x, y, _ in cells:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1), (0, 2), (1, 2)):
                if not any((x + dx, y + dy) == (a, b) for a, b, _ in cells):
                    c.px(x + dx, y + dy, outline)
    rows = len(next(iter(glyphs.values())))
    for x, y, gy in cells:
        c.px(x, y, shade if shade and gy >= rows - 2 else col)


def _sparkle(c, x, y, col, big=False):
    c.px(x, y, (255, 255, 255))
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c.px(x + d[0], y + d[1], col)
    if big:
        for d in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            c.px(x + d[0], y + d[1], col)


def _draw(typ):
    pal = COLOURS.get(typ, COLOURS["Colorless"])
    deep, dark, mid, light, shine = pal
    c = Canvas()

    # ---- body, with a faint diagonal foil pattern and shaded sides
    for y in range(6, H - 6):
        for x in range(1, W - 1):
            col = mid if ((x + y) // 3) % 4 else (
                tuple(min(255, v + 14) for v in mid))
            if x <= 2:
                col = light
            elif x == 3:
                col = tuple((a + b) // 2 for a, b in zip(light, mid))
            elif x >= W - 3:
                col = dark
            elif x == W - 4:
                col = tuple((a + b) // 2 for a, b in zip(dark, mid))
            c.px(x, y, col)
    for y in range(6, H - 6):
        c.px(0, y, INK)
        c.px(W - 1, y, INK)

    # ---- foil crimps: a toothed edge, ridges, a shiny row and a shadow row
    for x in range(W):
        for y in range(6):
            if y == 0 and x % 3 != 1:
                continue
            ridge = FOIL[3] if x % 2 == 0 else FOIL[2]
            if y == 1:
                ridge = FOIL[1] if x % 3 != 1 else ridge
            if y >= 4:
                ridge = FOIL[1] if x % 2 == 0 else FOIL[0]
            c.px(x, y, ridge)
            yb = H - 1 - y
            ridge_b = FOIL[2] if x % 2 == 0 else FOIL[1]
            if y >= 4:
                ridge_b = FOIL[3] if x % 2 == 0 else FOIL[2]
            if y == 0 and x % 3 != 1:
                continue
            c.px(x, yb, ridge_b)
        c.px(x, 6, INK)
        c.px(x, H - 7, INK)
    # the tear notch on the left of the top crimp
    for y in range(2, 5):
        c.px(0, y, (0, 0, 0, 0))
    c.px(1, 3, (0, 0, 0, 0))

    # ---- header: deep colour, the logo, little stars
    c.rect(1, 7, W - 2, 12, deep)
    for x in range(1, W - 1):
        c.px(x, 7, dark)
        c.px(x, 19, GOLD[1])
        c.px(x, 20, INK)
    _text(c, BIG_GLYPHS, "TCG", (W - 17) // 2, 9, GOLD[2], shade=GOLD[1], outline=INK)
    for x in range((W - 17) // 2, (W - 17) // 2 + 17):   # a shine line across the top of the logo
        if c.get(x, 9) == GOLD[2]:
            c.px(x, 9, GOLD[3])
    _sparkle(c, 5, 12, shine)
    _sparkle(c, W - 6, 11, shine)
    c.px(8, 16, shine)
    c.px(W - 9, 16, shine)

    # ---- the window: rays from the middle, a gold frame
    wx, wy, ww, wh = 4, 22, W - 8, 26
    cx, cy = wx + ww / 2 - 0.5, wy + wh / 2 - 0.5
    for y in range(wy, wy + wh):
        for x in range(wx, wx + ww):
            a = math.atan2(y - cy, x - cx)
            ray = int((a + math.pi) / (2 * math.pi) * 16) % 2
            r = math.hypot(x - cx, (y - cy) * 1.3)
            col = light if ray else mid
            if r > 17:
                col = mid if ray else dark
            c.px(x, y, col)
    for x in range(wx - 1, wx + ww + 1):
        c.px(x, wy - 1, GOLD[2])
        c.px(x, wy + wh, GOLD[1])
    for y in range(wy - 1, wy + wh + 1):
        c.px(wx - 1, y, GOLD[2])
        c.px(wx + ww, y, GOLD[1])
    for x, y in ((wx - 1, wy - 1), (wx + ww, wy - 1), (wx - 1, wy + wh), (wx + ww, wy + wh)):
        c.px(x, y, GOLD[3])

    # ---- the medallion: ink ring, gold rim with a shine, cream face, the emblem
    R = 11.2
    for y in range(wy, wy + wh):
        for x in range(wx, wx + ww):
            d = math.hypot(x - cx, y - cy)
            if d <= R + 1:
                if d > R:
                    col = INK
                elif d > R - 2:
                    ang = math.atan2(y - cy, x - cx)
                    col = GOLD[3] if -2.6 < ang < -1.6 else GOLD[2] if ang < 0.4 else GOLD[1]
                elif d > R - 2.8:
                    col = GOLD[0]
                else:
                    col = CREAM if (y - cy) < 4 else (244, 236, 212)
                c.px(x, y, col)
    _emblem(c, typ, int(cx - 7.5), int(cy - 7.5), pal)
    _sparkle(c, wx + 4, wy + 4, shine, big=True)
    _sparkle(c, wx + ww - 5, wy + wh - 5, shine)
    c.px(wx + ww - 6, wy + 4, shine)
    c.px(wx + 6, wy + wh - 4, shine)

    # ---- the ribbon: folded tails, a band, BOOSTER
    ry = 50
    c.rect(4, ry, W - 8, 7, GOLD[2])
    for x in range(4, W - 4):
        c.px(x, ry, GOLD[3])
        c.px(x, ry + 6, GOLD[1])
        c.px(x, ry - 1, INK)
        c.px(x, ry + 7, INK)
    for i in range(3):          # tails folding behind
        c.px(3 - i, ry + 2 + i, GOLD[0])
        c.px(W - 4 + i, ry + 2 + i, GOLD[0])
        c.px(3 - i, ry + 1 + i, INK)
        c.px(W - 4 + i, ry + 1 + i, INK)
    c.px(3, ry, INK)
    c.px(W - 4, ry, INK)
    _text(c, SMALL_GLYPHS, "BOOSTER", (W - 27) // 2, ry + 1, deep)
    return c.s


def pack_art(typ, scale=PX):
    """(body, top strip): the pack at `scale`; the top strip (the upper crimp and a little more)
    tears off when the pack opens."""
    key = (typ, scale)
    if key not in _cache:
        art = _draw(typ)
        big = pygame.transform.scale(art, (W * scale, H * scale))
        cut = 7 * scale
        top = big.subsurface((0, 0, W * scale, cut)).copy()
        body = big.copy()
        body.fill((0, 0, 0, 0), (0, 0, W * scale, cut))
        _cache[key] = (body, top)
    return _cache[key]


# ---------------------------------------------------------------- the set packs
# The user's own pack sprites (assets/packs/<name>.png, about 62-82 wide and 101-111 tall), shown
# at 2x: the game's own pixel size. Each set has three or four; a pack gets the one whose mascot
# shares its main type.
import os  # noqa: E402

PACK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "packs")
SET_PACKS = {
    "base1": {"Fire": "base-charizard", "Water": "base-blastoise", "Grass": "base-venusaur"},
    "base2": {"Colorless": "jungle-wigglytuff", "Grass": "jungle-scyther", "Fire": "jungle-flareon"},
    "base3": {"Fighting": "fossil-aerodactyl", "Water": "fossil-lapras", "Lightning": "fossil-zapdos"},
    "base4": {"Psychic": "base-2-mewtwo", "Water": "base-2-gyarados", "Colorless": "base-2-pidgeot",
              "Lightning": "base-2-raichu"},
    "base5": {"Fighting": "rocket-recluta", "Psychic": "rocket-jessie-james", "Grass": "rocket-giovanni",
              "Water": "rocket-dark-gyarados"},
    "gym1": {"Water": "gym-heroes-misty", "Fighting": "gym-heroes-brock", "Grass": "gym-heroes-erika",
             "Lightning": "gym-heroes-lt-surge"},
    "gym2": {"Fire": "gym-challenge-blaine", "Psychic": "gym-challenge-sabrina", "Grass": "gym-challenge-koga"},
    "neo1": {"Colorless": "neo-genesis-lugia", "Fire": "neo-genesis-typhlosion", "Water": "neo-genesis-feraligatr"},
    "neo2": {"Darkness": "neo-discovery-umbreon", "Psychic": "neo-discovery-espeon", "Colorless": "neo-discovery-smeargle"},
    "neo3": {"Water": "neo-revelation-suicune", "Fire": "neo-revelation-entei", "Lightning": "neo-revelation-raikou"},
    "neo4": {"Grass": "neo-destiny-celebi", "Colorless": "neo-destiny-togetic", "Darkness": "neo-destiny-tyranitar"},
    "si1": {"Psychic": "southern-islands-mew", "Colorless": "southern-islands-togepi", "Water": "southern-islands-marill"},
    "basep": {"Lightning": "promos-pikachu", "Psychic": "promos-mew", "Fire": "promos-entei"},
}
SPRITE_SCALE = 2
CRIMP = 10                      # sprite rows of the top crimp: the strip that tears off
_sprites = {}


def pick_pack(set_id, typ, seed=0):
    """The sprite for a pack of `set_id` leaning to `typ`, or None when the set has none yet."""
    packs = SET_PACKS.get(set_id)
    if not packs:
        return None
    if typ in packs:
        return packs[typ]
    names = sorted(packs.values())
    return names[seed % len(names)]


HD_DIR = os.path.join(PACK_DIR, "hd")   # the user's fixed packs, already at 2x (tools/pack_hd.py)


def _scaled(name, scale):
    """The sprite at `scale`: the sharp 2x copy when there is one, else the 1x sprite blown up."""
    hd = os.path.join(HD_DIR, name + ".png")
    if os.path.exists(hd):
        art = pygame.image.load(hd).convert_alpha()
        if scale == 2:
            return art
        w, h = art.get_width() // 2, art.get_height() // 2
        return pygame.transform.smoothscale(art, (w * scale, h * scale))
    art = pygame.image.load(os.path.join(PACK_DIR, name + ".png")).convert_alpha()
    return pygame.transform.scale(art, (art.get_width() * scale, art.get_height() * scale))


def set_pack_art(name, scale=SPRITE_SCALE):
    """(body, top strip) of a set pack sprite at `scale`, like pack_art()."""
    key = (name, scale)
    if key not in _sprites:
        big = _scaled(name, scale)
        w, h = big.get_width() // scale, big.get_height() // scale
        cut = CRIMP * scale
        top = big.subsurface((0, 0, w * scale, cut)).copy()
        body = big.copy()
        body.fill((0, 0, 0, 0), (0, 0, w * scale, cut))
        _sprites[key] = (body, top)
    return _sprites[key]


SET_BOXES = {"base1": "base-caja", "base2": "jungle-caja", "base3": "fossil-caja", "base4": "base-2-caja", "base5": "rocket-caja",
             "gym1": "gym-heroes-caja", "gym2": "gym-challenge-caja", "neo1": "neo-genesis-caja", "neo2": "neo-discovery-caja",
             "neo3": "neo-revelation-caja", "neo4": "neo-destiny-caja", "si1": "southern-islands-caja", "basep": "promos-caja"}


def sprite(name, scale=SPRITE_SCALE):
    """A pack or box sprite from assets/packs at `scale`, whole."""
    key = ("whole", name, scale)
    if key not in _sprites:
        _sprites[key] = _scaled(name, scale)
    return _sprites[key]


def set_pack_sprites(set_id, scale=SPRITE_SCALE):
    """The set's pack sprites; a set without its own gets the drawn pack of its main type."""
    names = sorted(SET_PACKS.get(set_id, {}).values())
    if names:
        return [sprite(n, scale) for n in names]
    body, top = pack_art(SET_TYPES.get(set_id, "Colorless"))
    whole = body.copy()
    whole.blit(top, (0, 0))
    return [whole]


def set_box_sprite(set_id, scale=SPRITE_SCALE):
    name = SET_BOXES.get(set_id)
    return sprite(name, scale) if name else None


SET_TYPES = {}   # set -> type of the drawn stand-in pack, for a set without its own sprites
