"""The club medals, the Challenge Cup trophy and the Champion's crown as hand-placed 16x16
pixel art (one small palette each), shown at 4x.

    icon("Fire")            # a Surface, 64x64
    icon("Fire", got=False) # the empty slot: a dark silhouette
"""
import pygame

SCALE = 4

# the medallion every club medal shares: k outline, r/R gold rim, f face (the club colour)
MEDAL = """
.....kkkkkk.....
...kkrrrrrrkk...
..krrRRRRRRrrk..
.krRffffffffRrk.
.krffffffffffrk.
krRffffffffffRrk
krffffffffffffrk
krffffffffffffrk
krffffffffffffrk
krffffffffffffrk
krRffffffffffRrk
.krffffffffffrk.
.krRffffffffRrk.
..krrRRRRRRrrk..
...kkrrrrrrkk...
.....kkkkkk.....
"""

# 8x8 emblems drawn on the face: k dark line, e light colour, w white shine
EMBLEM = {
    "Fighting": """
.kkkkkk.
kwewewek
kewewewk
keeeeeek
.keeeeek
.keeeek.
..keeek.
..kkkk..
""",
    "Water": """
...kk...
...kk...
..kwek..
.kweeek.
.kweeek.
kweeeeek
.keeeek.
..kkkk..
""",
    "Fire": """
...k....
..kek..k
..kwek.k
.kweekek
.kwweeek
kewweeek
.keeeek.
..kkkk..
""",
    "Grass": """
.....kkk
...kkeek
..kweeek
.kweekek
.keekek.
.keeekk.
.kkkk...
k.......
""",
    "Lightning": """
....kkkk
...kweek
..kweek.
.kweeekk
.kkkweek
...kwek.
..kwek..
..kkk...
""",
    "Psychic": """
........
..kkkk..
.keeeek.
kewkkeek
kewkkeek
.keeeek.
..kkkk..
........
""",
    "Rock": """
........
...kk...
..kwek..
.kweeek.
.keeekek
keekeeek
keeeeeek
kkkkkkkk
""",
    "Science": """
..kkkk..
...kk...
...kek..
..kweek.
..kweek.
.kweeeek
.keeeeek
.kkkkkk.
""",
}

COLOURS = {   # face, light emblem colour
    "Fighting": ((184, 104, 56), (248, 208, 168)),
    "Water": ((48, 104, 216), (176, 216, 255)),
    "Fire": ((216, 72, 40), (255, 208, 120)),
    "Grass": ((56, 152, 64), (184, 240, 136)),
    "Lightning": ((216, 168, 16), (255, 248, 176)),
    "Psychic": ((144, 64, 192), (232, 184, 255)),
    "Rock": ((128, 104, 80), (224, 208, 184)),
    "Science": ((32, 152, 168), (176, 240, 248)),
}

TROPHY = """
..kkkkkkkkkkkk..
.kwrrrrrrrrrrRk.
kk.krrrrrrrrRk.k
kr.kwrrrrrrRRk.k
.kr.kwrrrrrRk.k.
..kkkwrrrrRkkk..
.....kwrrRRk....
......krRRk.....
.......kRk......
.......krk......
......krrRk.....
.....kkkkkkk....
....kRRRRRRRk...
....kRRwwRRRk...
....kRRRRRRRk...
....kkkkkkkkk...
"""

CROWN = """
................
.k.....k.....k..
kwk...kwk...kwk.
.krk..krk..krk..
.krrk.krk.krrk..
.krrrkrrrkrrrk..
.krrrrrrrrrrrk..
.kRrrrrrrrrrRk..
.kRrbbrrrbbrRk..
.kRrbbrrrbbrRk..
.kRrrrrrrrrrRk..
.kkkkkkkkkkkkk..
.kRRRRRRRRRRRk..
.kRwwRRRRRwwRk..
.kkkkkkkkkkkkk..
................
"""

# the eight Neo club medals: the same medallion with a silver rim, "Neo Flying" etc.
NEO_EMBLEM = {
    "Flying": """
........
kk......
kwek....
.kwekk..
.kweeekk
..kweeek
...kkkkk
........
""",
    "Bug": """
.k....k.
..k..k..
..kkkk..
.kwekek.
kwekeeek
kekeeeek
.keeeek.
..kkkk..
""",
    "Colorless": """
...kk...
...kek..
kkkweekk
kweeeeek
.keeeek.
.kekkek.
kek..kek
kk....kk
""",
    "Ghost": """
..kkkk..
.kweeek.
kwkeekek
keeeeeek
keeeeeek
keeeeeek
kekekeek
k.k.k.kk
""",
    "Metal": """
..kkkk..
.kweeek.
kwekkeek
kek..kek
kek..kek
keekkeek
.keeeek.
..kkkk..
""",
    "Ice": """
...kk...
.k.ek.k.
..kwek..
kkweeekk
kkeeeekk
..keek..
.k.ek.k.
...kk...
""",
    "Dark": """
..kkkk..
.kwek...
kwek....
kek.....
kek.....
keek...k
.keeekk.
..kkkk..
""",
    "Ground": """
........
........
...kk...
..kwek..
.kweeekk
kweeekek
keeekeek
kkkkkkkk
""",
}
NEO_COLOURS = {
    "Flying": ((112, 144, 232), (224, 232, 255)),
    "Bug": ((136, 168, 24), (224, 240, 136)),
    "Colorless": ((152, 152, 152), (248, 248, 248)),
    "Ghost": ((96, 72, 160), (200, 184, 248)),
    "Metal": ((112, 128, 144), (216, 224, 232)),
    "Ice": ((72, 184, 224), (224, 248, 255)),
    "Dark": ((72, 56, 72), (184, 160, 176)),
    "Ground": ((192, 152, 64), (248, 224, 160)),
}
SILVER = {"k": (24, 32, 56), "r": (224, 232, 248), "R": (136, 152, 184), "w": (255, 255, 255), "b": (72, 120, 216)}

GOLD = {"k": (56, 32, 8), "r": (248, 200, 48), "R": (192, 128, 24), "w": (255, 252, 224), "b": (216, 40, 72)}

_cache = {}


def _surface(rows, pal):
    lines = rows.strip("\n").split("\n")
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    for y, line in enumerate(lines):
        for x, ch in enumerate(line):
            if ch in pal:
                s.set_at((x, y), pal[ch])
    return s


def _medal(club):
    if club.startswith("Neo "):
        club = club[4:]
        face, light = NEO_COLOURS[club]
        s = _surface(MEDAL, dict(SILVER, f=face))
        rows = NEO_EMBLEM[club]
    else:
        face, light = COLOURS[club]
        s = _surface(MEDAL, dict(GOLD, f=face))
        rows = EMBLEM[club]
    dark = tuple(max(0, c // 3) for c in face)
    emblem = _surface(rows, {"k": dark, "e": light, "w": (255, 255, 255)})
    s.blit(emblem, (4, 4))
    return s


def _silhouette(img):
    mask = pygame.mask.from_surface(img)
    sil = mask.to_surface(setcolor=(48, 48, 80, 255), unsetcolor=(0, 0, 0, 0))
    edge = mask.to_surface(setcolor=(96, 96, 152, 255), unsetcolor=(0, 0, 0, 0))
    res = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        res.blit(edge, (dx, dy))
    res.blit(sil, (0, 0))
    return res


def icon(name, got=True, scale=SCALE):
    """name: a club, "Neo <club>", "Cup" or "Crown"."""
    key = (name, got, scale)
    img = _cache.get(key)
    if img is None:
        if name == "Cup":
            base = _surface(TROPHY, GOLD)
        elif name == "Crown":
            base = _surface(CROWN, GOLD)
        else:
            base = _medal(name)
        if not got:
            base = _silhouette(base)
        img = pygame.transform.scale(base, (16 * scale, 16 * scale))
        _cache[key] = img
    return img
