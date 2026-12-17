"""The eight Neo Continent club rooms.

Four are the original author's own maps (Flying, Bug, Ghost, Metal: game/assets/maps/<type> club.png),
kept as they are and furnished: duel tables and props from vryell's "Pocket RPG Indoors" pack.
The other four of the author's were copies of official gyms or unfinished, so Colorless, Ice, Dark
and Ground are laid out here with the pack's pieces.

What every club shares (so they belong together, and with the TCG Island clubs):
  - the TCG Island club frame: a brown band between white and navy lines, the front wall at the
    bottom with the door gap and the corridor going out,
  - pure Game Boy Color colours: the pack's pastel palette is mapped onto PURE below,
  - three duel tables, one per member, and the Club Leader at the top centre.

Plants come from the green Game Boy indoor pack (reference/packs/indoors.png), recoloured into
the same palette. Licence (vryell): use and modify in any project; the source files themselves
are not redistributed.

    python tools/neo_club_maps.py
      -> game/assets/maps/neo <type> club.png   (the rooms)
      -> game/neo_club_cells.py                 (size, blocked cells, door, leader and table spots)
      -> tools/mockups/neo_clubs.png            (all eight side by side)
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "reference", "packs", "Pocket RPG Indoors v3", "Pocket RPG Indoors v2")
GB_PACK = os.path.join(ROOT, "reference", "packs", "indoors.png")
GB_OUT = os.path.join(ROOT, "reference", "packs", "outdoors.png")
GB_EXT = os.path.join(ROOT, "reference", "packs", "RPG_fantasy_tilesets", "RPG_exterior.png")
OUT_MAPS = os.path.join(ROOT, "game", "assets", "maps")
OUT_CELLS = os.path.join(ROOT, "game", "neo_club_cells.py")
OUT_MOCK = os.path.join(ROOT, "tools", "mockups")

# the pack palette
NAVY = (54, 50, 94)
CYAN = (128, 223, 223)
GREEN = (170, 223, 138)
MINT = (132, 219, 180)
TEAL = (95, 163, 171)
BLUE = (117, 151, 213)
LILAC = (240, 198, 255)
PINK = (255, 173, 189)
MAGENTA = (205, 94, 143)
ORANGE = (237, 143, 84)
YELLOW = (248, 211, 134)
PEACH = (255, 229, 186)
CREAM = (255, 254, 230)
GREY = (198, 199, 184)

# the pack palette -> pure GBC colours, close to the ones of the TCG Island clubs
PURE = {
    NAVY: (0, 0, 48), CREAM: (248, 248, 248), PEACH: (248, 224, 176), YELLOW: (248, 208, 64),
    ORANGE: (248, 128, 32), PINK: (248, 144, 176), MAGENTA: (192, 32, 120), LILAC: (208, 152, 248),
    BLUE: (40, 104, 248), CYAN: (112, 208, 248), TEAL: (0, 144, 160), MINT: (96, 224, 160),
    GREEN: (72, 200, 64), GREY: (168, 168, 168),
}
F_NAVY, F_WHITE, F_BROWN, F_BLACK = (0, 0, 48), (248, 248, 248), (88, 64, 40), (0, 0, 0)

T = 16

SHEETS = {}


def sheet(name):
    if name not in SHEETS:
        path = {"gb": GB_PACK, "gbo": GB_OUT, "ext": GB_EXT}.get(name) or os.path.join(PACK, name)
        SHEETS[name] = Image.open(path).convert("RGBA")
    return SHEETS[name]


def trim(img):
    box = img.getchannel("A").getbbox()
    return img.crop(box) if box else img


def crop(name, x, y, w, h):
    return trim(sheet(name).crop((x, y, x + w, y + h)))


def gb(x, y, w, h, name="gb"):
    """A sprite from the green GB packs (indoors / outdoors), recoloured into the pack palette."""
    src = crop(name, x, y, w, h)
    remap = {(7, 24, 33): NAVY, (48, 104, 80): TEAL, (134, 192, 108): GREEN, (224, 248, 207): CREAM}
    px = src.load()
    for j in range(src.height):
        for i in range(src.width):
            r, g, b, a = px[i, j]
            if a:
                px[i, j] = remap.get((r, g, b), (r, g, b)) + (255,)
    return src


GB4 = [(7, 24, 33), (48, 104, 80), (134, 192, 108), (224, 248, 207)]   # the green packs' four shades
LEAF = dict(zip(GB4, [(0, 0, 48), (24, 112, 48), (72, 184, 64), (176, 232, 128)]))
WOOD = dict(zip(GB4, [(0, 0, 48), (112, 64, 32), (176, 120, 64), (232, 192, 128)]))


def outdoor(name, x, y, w, h, tones, key=False):
    """A piece of the green outdoor packs in natural colours. key: the sheet has no transparency,
    so the light background around the piece is cleared from the edges in."""
    src = sheet(name).crop((x, y, x + w, y + h)).convert("RGBA")
    px = src.load()
    if key:
        bg = GB4[3]
        todo = [(i, j) for i in range(w) for j in (0, h - 1)] + [(i, j) for i in (0, w - 1) for j in range(h)]
        while todo:
            i, j = todo.pop()
            if 0 <= i < w and 0 <= j < h and px[i, j][:3] == bg and px[i, j][3]:
                px[i, j] = (0, 0, 0, 0)
                todo += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    for j in range(h):
        for i in range(w):
            p = px[i, j]
            if p[3]:
                px[i, j] = tones.get(p[:3], p[:3]) + (255,)
    return trim(src)


F = "furniture.png"
W = "Windows doors and stairs.png"
WF = "Walls and floors.png"

TABLE_COL = {"teal": 0, "grey": 1, "magenta": 2, "pink": 3, "blue": 4, "green": 5, "orange": 6}
TABLE2_COL = {"grey": 0, "cream": 1, "orange": 2, "peach": 3, "cyan": 4, "green": 5, "yellow": 6}
WIN_GROUP = {"pink": (0, 0), "magenta": (96, 0), "orange": (0, 64), "blue": (96, 64), "teal": (0, 128), "grey": (96, 128)}
SOFA_ROW = {"orange": 0, "pink": 32, "rose": 64, "green": 96, "blue": 128, "white": 160}


def sprite(kind, *arg):
    """Every piece used, by name. Coordinates are on a 16px grid of the pack sheets."""
    if kind == "table":            # duel table, square with a cloth (32x32)
        return crop(F, 688 + 32 * TABLE_COL[arg[0]], 32, 32, 32)
    if kind == "table_round":      # octagonal duel table
        return crop(F, 688 + 32 * TABLE_COL[arg[0]], 64, 32, 32)
    if kind == "table_metal":      # square table with rivets
        return crop(F, 688 + 32 * TABLE2_COL[arg[0]], 96, 32, 32)
    if kind == "window":           # small / cross / wide / wide cross, style row 0 glass, 1 shutter, 2 bars, 3 blinds
        gx, gy = WIN_GROUP[arg[0]]
        style, row = arg[1], arg[2] if len(arg) > 2 else 0
        ox, w = {"small": (0, 16), "cross": (16, 16), "wide": (32, 32), "wide_cross": (64, 32)}[style]
        return crop(W, gx + ox, gy + 16 * row, w, 16)
    if kind == "sofa":
        return crop(F, 448, SOFA_ROW[arg[0]], 32, 32)
    if kind == "armchair":
        return crop(F, 576, SOFA_ROW[arg[0]], 32, 32)
    if kind == "cushion":          # 0-5 square cushions, 6-11 framed ones
        return crop(F, 448 + 16 * arg[0], 192, 16, 16)
    if kind == "stool":            # 0-5 round seats, 6-11 round stools
        return crop(F, 448 + 16 * arg[0], 208, 16, 16)
    if kind == "rock":             # a round grey seat reads as a smooth stone
        return crop(F, 448 + 16 * 2, 208, 16, 16)
    named = {
        "arrow_r": (F, 288, 80, 16, 16), "arrow_l": (F, 304, 80, 16, 16),
        "arrow_u": (F, 320, 80, 16, 16), "arrow_d": (F, 336, 80, 16, 16),
        "painting": (F, 368, 32, 16, 16), "painting2": (F, 368, 48, 16, 16),
        "landscape": (F, 384, 32, 32, 16), "landscape2": (F, 384, 48, 32, 16),
        "clock": (F, 416, 32, 16, 16), "clock2": (F, 432, 48, 16, 16),
        "smiley": (F, 336, 32, 16, 16), "monster": (F, 352, 32, 16, 16),
        "warning": (F, 320, 32, 16, 16), "no_entry": (F, 304, 32, 16, 16), "alert": (F, 288, 48, 16, 16),
        "board": (F, 288, 0, 32, 16), "board_dark": (F, 288, 16, 32, 16),
        "glass_case": (F, 0, 32, 16, 32), "glass_case_b": (F, 32, 32, 16, 32), "glass_case_g": (F, 112, 32, 16, 32),
        "locker_white": (F, 128, 0, 16, 32), "locker_cyan": (F, 16, 0, 16, 32),
        "fridge": (F, 0, 64, 16, 32), "fridge_b": (F, 16, 64, 16, 32),
        "books_tall": (F, 240, 96, 16, 32), "books_tall2": (F, 256, 96, 16, 32), "shelf_tall": (F, 208, 96, 16, 32),
        "books_wide": (F, 128, 96, 32, 32), "books_wide2": (F, 64, 96, 32, 32),
        "dresser": (F, 192, 160, 16, 32), "crates": (F, 0, 160, 32, 32), "crates2": (F, 64, 160, 32, 32),
        "rack": (F, 352, 224, 16, 32), "rack2": (F, 368, 224, 16, 32),
        "speaker": (F, 384, 224, 16, 32), "speaker_b": (F, 400, 224, 16, 32),
        "arcade": (F, 288, 224, 16, 32), "arcade2": (F, 304, 224, 16, 32),
        "arcade3": (F, 320, 224, 16, 32), "arcade4": (F, 336, 224, 16, 32),
        "panel": (F, 288, 320, 16, 16), "panel2": (F, 304, 320, 16, 16), "machine": (F, 384, 320, 16, 16),
        "computer": (F, 0, 368, 32, 32), "computer2": (F, 32, 368, 32, 32), "pc": (F, 384, 368, 32, 32),
        "candle": (F, 160, 288, 16, 32), "candle2": (F, 176, 288, 16, 32),
        "lamp": (F, 96, 288, 16, 32), "lamp2": (F, 128, 288, 16, 32),
        "cobweb": (F, 416, 224, 32, 32),
        "mushroom": (F, 0, 416, 16, 32), "mushroom2": (F, 16, 416, 16, 32), "mushroom3": (F, 32, 416, 16, 32),
        "bear": (F, 288, 384, 16, 16), "bear2": (F, 320, 384, 16, 16), "bear3": (F, 368, 384, 16, 16),
        "amp": (F, 288, 368, 16, 16), "amp2": (F, 304, 368, 16, 16), "keyboard": (F, 320, 368, 32, 16),
        "drums": (F, 352, 368, 16, 16), "boombox": (F, 416, 368, 16, 16),
        "tub": (F, 320, 288, 32, 32),
        "tree": ("gb", 96, 64, 16, 32), "pot": ("gb", 80, 80, 16, 16), "sprout": ("gb", 48, 64, 16, 16),
        "flowers": ("gb", 64, 64, 32, 16),
        "booth": (F, 912, 112, 48, 32),
    }
    if kind in STAMPS:
        return stamp(kind)
    outdoor_pieces = {
        "pine": ("gbo", 160, 16, 32, 48, LEAF), "pine_small": ("gbo", 144, 24, 16, 24, LEAF),
        "tree_round": ("gbo", 80, 16, 32, 48, LEAF), "tree_small": ("gbo", 64, 16, 16, 32, LEAF),
        "bush": ("gbo", 0, 0, 16, 16, LEAF), "bush_long": ("gbo", 16, 0, 48, 16, LEAF),
        "wildflowers": ("gbo", 112, 16, 32, 16, LEAF),
        "bench_l": ("gbo", 224, 16, 16, 32, WOOD), "bench_r": ("gbo", 272, 16, 16, 32, WOOD),
        "bench": ("gbo", 240, 16, 32, 32, WOOD),
    }
    if kind in outdoor_pieces:
        return outdoor(*outdoor_pieces[kind])
    if kind == "stump_table":          # a big tree stump, the Ground Club's duel table
        return outdoor("ext", 64, 112, 32, 24, WOOD, key=True)
    if kind == "stump":
        return outdoor("ext", 0, 112, 16, 24, WOOD, key=True)
    src = named[kind]
    return gb(*src[1:]) if src[0] == "gb" else crop(*src)


def nine_slice(sq, w, h, b):
    s = sq.width
    out = Image.new("RGBA", (w, h))
    for y in range(h):
        sy = y if y < b else (s - (h - y) if y >= h - b else b + (y - b) % (s - 2 * b))
        for x in range(w):
            sx = x if x < b else (s - (w - x) if x >= w - b else b + (x - b) % (s - 2 * b))
            out.putpixel((x, y), sq.getpixel((sx, sy)))
    return out


RUGS = {"grey": (0, 880), "grey_blue": (80, 880), "blue": (160, 880), "teal": (240, 880),
        "magenta": (0, 928), "orange": (80, 928), "pink": (160, 928), "green": (240, 928)}


def rug(colour, w, h):
    bx, by = RUGS[colour]
    return nine_slice(sheet(WF).crop((bx + 16, by, bx + 48, by + 32)), w, h, 6)


# floor tiles in 'Walls and floors.png': x = 16 * colour column, y = pattern row
FLOOR_COL = {"navy": 0, "grey": 1, "teal": 2, "green": 3, "mint": 4, "cyan": 5, "blue": 6, "lilac": 7,
             "pink": 8, "magenta": 9, "orange": 10, "yellow": 11, "peach": 12, "cream": 13}
FLOOR_ROW = {"plain": 432, "framed": 448, "riveted": 464, "quarters": 480, "diamond": 496,
             "diamond_line": 512, "diamond_dark": 528, "diamond_dark_line": 544, "check": 560,
             "check_dither": 576, "check_dark": 592, "check_dark_dither": 608, "check_small": 624}
# back walls: style x (64 px wide units), colour y
WALL_STYLE = {"plain": 0, "planks": 64, "brick": 128, "stripes": 192, "thin_brick": 256, "two_tone": 320}
WALL_ROW = {"cream": 256, "grey_teal": 272, "grey_blue": 288, "yellow": 304, "blue": 320, "pink": 336,
            "green": 352, "teal": 368, "orange": 384, "cyan": 400}


def floor_tile(pattern, colour):
    return sheet(WF).crop((16 * FLOOR_COL[colour], FLOOR_ROW[pattern], 16 * FLOOR_COL[colour] + 16, FLOOR_ROW[pattern] + 16))


def wall_strip(style, colour, cells=13):
    x, y = WALL_STYLE[style], WALL_ROW[colour]
    unit = sheet(WF).crop((x + 16, y, x + 48, y + 16))   # the middle of a style, without its end caps
    strip = Image.new("RGBA", (cells * T, T))
    for i in range(0, cells * T, 32):
        strip.paste(unit, (i, 0))
    return strip


# ------------------------------------------------------------------ the four rooms laid out here
# Each has its own size and its own centrepiece, like the author's rooms and the TCG Island clubs.
# "size": cells (the frame, back wall and front wall included). "areas": floor patches drawn over the
# floor (pattern, colour, x, y, w, h). "wall": (column, piece) on the back wall. "props": (piece,
# column, row) top-left cell, blocking every cell they cover. "tables": each member's 2x2 duel table.
CLUBS = {
    # a stone garden: two gravel beds full of rocks either side of a straight stone walk to the leader
    "colorless": {
        "size": (13, 18), "floor": ("check", "grey"), "wall_style": ("brick", "cream"),
        "areas": [("check_dither", "grey", 1, 4, 4, 11), ("check_dither", "grey", 8, 4, 4, 11),
                  ("framed", "grey", 5, 2, 3, 14)],
        "wall": [(2, "clock"), (5, "board"), (10, "clock")],
        "rug": ("grey", 5, 2, 3, 2), "leader": (6, 2),
        "props": [("books_tall", 1, 2), ("books_tall2", 2, 2), ("shelf_tall", 3, 2),
                  ("shelf_tall", 9, 2), ("books_tall", 10, 2), ("books_tall2", 11, 2),
                  ("boulder", 4, 5), ("boulder", 4, 8), ("boulder", 3, 13),
                  ("boulder", 11, 4), ("boulder", 8, 10), ("boulder", 10, 13)],
        "table": ("table_metal", "grey"), "tables": [(1, 5), (9, 6), (2, 10)],
    },
    # a wide hall round a frozen pond with a glass floor; the duels are played out on the ice
    "ice": {
        "size": (17, 15), "floor": ("stamp", "snow"), "wall_style": ("thin_brick", "cyan"), "icicles": True,
        "areas": [("framed", "cyan", 4, 6, 9, 5), ("diamond_line", "cyan", 5, 7, 7, 3)],
        "wall": [(2, ("window", "grey", "wide")), (5, "clock"), (11, "clock"), (13, ("window", "grey", "wide"))],
        "rug": ("teal", 7, 2, 3, 2), "leader": (8, 2),
        "props": [("fridge", 1, 2), ("fridge_b", 2, 2), ("fridge_b", 14, 2), ("fridge", 15, 2),
                  (("sofa", "white"), 3, 2), (("sofa", "white"), 12, 2),
                  ("ice_block", 6, 3), ("ice_block", 10, 3), ("ice_block", 3, 5), ("ice_block", 13, 5)],
        "table": ("table_metal", "cyan"), "tables": [(1, 7), (14, 7), (14, 11)],
    },
    # a dance club: the band and the leader up on a stage, a big light-up floor, arcade cabinets
    "dark": {
        "size": (15, 17), "floor": ("night", ((28, 18, 62), (38, 26, 82))),
        "wall_style": ("stripes", "pink"),
        "wall_recolour": {PINK: (56, 32, 104), MAGENTA: (40, 24, 80), CREAM: (0, 224, 248)},
        "areas": [("framed", "blue", 2, 2, 11, 4, {BLUE: (72, 40, 136), CREAM: (120, 88, 184), NAVY: (24, 12, 56)})],
        "dance": (4, 8, 7, 5),
        "neon": [(0, 224, 248), (248, 24, 168), (248, 224, 0), (168, 72, 248)],
        "wall": [(2, "monster"), (4, "smiley"), (10, "smiley"), (12, "monster")],
        "leader": (7, 3),
        "props": [("speaker", 1, 2), ("speaker_b", 13, 2), ("keyboard", 3, 2), ("drums", 5, 2), ("amp2", 9, 2),
                  ("amp", 10, 2), ("booth", 6, 4),
                  ("arcade", 13, 6), ("arcade3", 13, 8), ("boombox", 1, 13),
                  (("stool", 9), 12, 14), (("stool", 9), 13, 14)],
        "table": ("table_round", "magenta"), "tables": [(1, 6), (1, 9), (11, 12)],
    },
    # "we meet outdoors to feel the dirt" / "it's a little cramped in here": a small packed dirt yard
    # round a sand pit, trees crowding in
    "ground": {
        "size": (13, 13), "floor": ("ext", (32, 96, WOOD)), "wall_style": ("planks", "orange"), "fence": True,
        "areas": [("plain", "yellow", 4, 4, 5, 4, {YELLOW: (224, 184, 112)}),
                  ("ext", (48, 96, LEAF), 1, 2, 2, 9), ("ext", (48, 96, LEAF), 10, 2, 2, 9)],
        "wall": [],
        "leader": (6, 2),
        "props": [("pine", 1, 2), ("pine", 10, 2), ("bench_l", 4, 2), ("bench_r", 8, 2),
                  ("tree_small", 1, 8), ("tree_small", 11, 8), ("bush", 1, 10), ("bush", 11, 10),
                  ("wildflowers", 3, 9), ("wildflowers", 8, 9), ("boulder", 9, 7), ("stump", 3, 7)],
        "table": ("stump_table",), "tables": [(1, 5), (10, 5), (6, 8)],
    },
}


# ------------------------------------------------------------------ pieces drawn here, pixel by pixel
# The packs have no top-down boulders, ice or snow, so these are drawn for the game, in its colours.
STAMP_COLOURS = {
    "k": (0, 0, 48), "w": (248, 248, 248), "c": (176, 232, 248), "b": (104, 176, 232), "B": (56, 120, 200),
    "l": (208, 208, 200), "m": (160, 160, 152), "d": (104, 104, 104), "s": (0, 0, 48, 70),
    "1": (240, 244, 248), "2": (200, 224, 240),
}
STAMPS = {
    "boulder": [
        "......kkkk......",
        "....kkllllkk....",
        "...kllwwlllmk...",
        "..klwwllllllmk..",
        "..klwlllllllmk..",
        ".kllllllllllmmk.",
        ".klllllllllmmdk.",
        ".kmlllllllmmmdk.",
        ".kmmllllmmmmddk.",
        ".kmmmmmmmmmmddk.",
        "..kmmmmmmmmddk..",
        "..kdmmmmmmdddk..",
        "...kddddddddk...",
        "..sskkkkkkkkss..",
        "...ssssssssss...",
        "................",
    ],
    "ice_block": [
        ".kkkkkkkkkkkkkk.",
        "kwwwwwwwwwwwwwck",
        "kwwccccccccccccbk"[:16],
        "kwcwwcccccccccbk",
        "kwcwccccccccccbk",
        "kwcccccccccwccbk",
        "kwccccccccwcccbk",
        "kwcccccccwccccbk",
        "kwccccccccccccbk",
        "kwcccwccccccccbk",
        "kwccwcccccccccbk",
        "kwccccccccccccbk",
        "kcbbbbbbbbbbbbBk",
        "kbBBBBBBBBBBBBBk",
        ".kkkkkkkkkkkkkk.",
        "..ssssssssssss..",
    ],
    "icicles": [
        "kwcbk.kck.kwcbk.",
        "kwcbk.kck.kwcbk.",
        ".kcbk.kbk..kcbk.",
        ".kcbk..k...kcbk.",
        "..kbk......kcb..",
        "..kbk.......kbk.",
        "...k........kb..",
        ".............k..",
    ],
    "snow": [
        "1111111111111111",
        "1111211111111111",
        "1111111111112111",
        "1111111111111111",
        "1121111111111111",
        "1111111112111111",
        "1111111111111111",
        "1111111111111121",
        "1111121111111111",
        "1111111111111111",
        "1111111111211111",
        "1211111111111111",
        "1111111111111111",
        "1111111211111111",
        "1111111111111211",
        "1111111111111111",
    ],
}


def stamp(name):
    rows = STAMPS[name]
    img = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                c = STAMP_COLOURS[ch]
                img.putpixel((x, y), c if len(c) == 4 else c + (255,))
    return img


def recolour(img, table):
    if not table:
        return img
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            p = px[x, y]
            q = table.get(p[:3])
            if q:
                px[x, y] = q + p[3:]
    return out


def get(piece):
    return sprite(*piece) if isinstance(piece, tuple) else sprite(piece)


def pure(img):
    """The pack's pastel colours -> PURE. Colours that aren't the pack's are left alone."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            p = px[x, y]
            q = PURE.get(p[:3])
            if q:
                px[x, y] = q + p[3:]
    return out


def place(room, img, cx, cy):
    """Put a piece on its cells: centred across them, standing on the bottom one. Returns the cells."""
    fw, fh = -(-img.width // T), -(-img.height // T)
    x = cx * T + (fw * T - img.width) // 2
    y = cy * T + fh * T - img.height
    room.alpha_composite(img, (x, y))
    return {(cx + i, cy + j) for i in range(fw) for j in range(fh)}


def band(n):
    """The frame's cross-section, outside in: navy, white, brown, white, navy."""
    return [F_NAVY, F_WHITE] + [F_BROWN] * (n - 4) + [F_WHITE, F_NAVY]


def frame(room, gap):
    """The TCG Island club frame: 16px sides, 8px top, 8px bottom band with the door gap (x range)."""
    W, H = room.size
    px = room.load()
    side, thin = band(16), band(8)
    for y in range(0, H - 24):
        for i, c in enumerate(side):
            px[i, y] = c + (255,)
            px[W - 1 - i, y] = c + (255,)
    for x in range(W):
        for i, c in enumerate(thin):
            if not (x < 16 or x >= W - 16) or i in (0, 7) or True:
                px[x, i] = c + (255,)
            if not (gap[0] <= x < gap[1]):
                px[x, H - 32 + i] = c + (255,)
    # the sides meet the top and bottom bands: redraw their inner lines over the corners
    for y in list(range(0, 8)) + list(range(H - 32, H - 24)):
        for x in list(range(0, 16)) + list(range(W - 16, W)):
            yy = y if y < 8 else y - (H - 32)
            xx = x if x < 16 else W - 1 - x
            px[x, y] = (F_NAVY if min(xx, yy) == 0 else F_WHITE if min(xx, yy) == 1 else F_BROWN) + (255,)


def reachable(blocked, cols, rows, start):
    free = {(x, y) for x in range(cols) for y in range(rows)} - blocked
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in free and n not in seen:
                seen.add(n)
                todo.append(n)
    return free, seen


# ------------------------------------------------------------------ building the rooms laid out here
def build(spec):
    cols, rows = spec["size"]
    W, H = cols * T, rows * T
    door = [cols // 2] if cols % 2 else [cols // 2 - 1, cols // 2]
    room = Image.new("RGBA", (W, H), F_BLACK + (255,))
    kind, arg = spec["floor"]
    if kind == "stamp":
        tile = stamp(arg)
    elif kind == "ext":                         # a ground texture of the fantasy exterior sheet
        x, y, tones = arg
        tile = outdoor("ext", x, y, T, T, tones)
    elif kind == "night":                       # a dark two-tone checker with a faint grid
        tiles = []
        for c in arg:
            t = Image.new("RGBA", (T, T), c + (255,))
            for i in range(T):
                t.putpixel((i, T - 1), (14, 8, 36, 255))
                t.putpixel((T - 1, i), (14, 8, 36, 255))
            tiles.append(t)
        tile = tiles[0]
    else:
        tile = recolour(floor_tile(kind, arg), spec.get("floor_recolour"))
    for ty in range(2, rows - 2):
        for tx in range(1, cols - 1):
            room.paste(tiles[(tx + ty) % 2] if kind == "night" else tile, (tx * T, ty * T))
    for area in spec.get("areas", []):
        pattern, colour, x0, y0, w, h = area[:6]
        if pattern == "ext":
            t = outdoor("ext", colour[0], colour[1], T, T, colour[2])
        else:
            t = recolour(floor_tile(pattern, colour), area[6] if len(area) > 6 else None)
        for ty in range(y0, y0 + h):
            for tx in range(x0, x0 + w):
                room.paste(t, (tx * T, ty * T))
    for ty in (rows - 2, rows - 1):             # the corridor out through the front wall
        for dx in door:
            room.paste(tile, (dx * T, ty * T))
    if spec.get("fence"):
        # outdoors: grass and bushes behind a wooden fence, and the same fence at the front
        grass = floor_tile("quarters", "green")
        wood = {CREAM: (232, 184, 120), GREEN: (184, 120, 64), TEAL: (120, 72, 32)}
        fence = recolour(gb(240, 64, 16, 16, "gbo"), wood)
        bush = outdoor("gbo", 0, 0, 16, 16, LEAF)
        for x in range(1, cols - 1):
            room.paste(grass, (x * T, 8))
            room.paste(grass, (x * T, T))
            room.alpha_composite(bush, (x * T + (fence.width - bush.width) // 2, 8))
            room.alpha_composite(fence, (x * T, 2 * T - fence.height))
            if x not in door:
                room.paste(grass, (x * T, H - 24))
                room.alpha_composite(fence, (x * T, H - 24 + T - fence.height))
    else:
        strip = recolour(wall_strip(*spec["wall_style"], cols - 2), spec.get("wall_recolour"))
        room.paste(strip, (T, T))               # back wall, 24px: a band of its top, then the wall
        room.paste(strip.crop((0, 0, strip.width, 8)), (T, 8))
        for x in range(1, cols - 1):            # the front wall, either side of the door
            if x not in door:
                room.paste(strip.crop(((x - 1) * T, 0, x * T, T)), (x * T, H - 24))
    if spec.get("icicles"):
        ice = stamp("icicles")
        for x in range(1, cols - 1):
            room.alpha_composite(ice, (x * T, 2 * T))
    for col, piece in spec["wall"]:
        img = get(piece)
        room.alpha_composite(img, (col * T + (-(-img.width // T) * T - img.width) // 2, T + (T - img.height) // 2))
    if spec.get("dance"):
        x0, y0, w, h = spec["dance"]
        for ty in range(y0, y0 + h):
            for tx in range(x0, x0 + w):
                if spec.get("neon"):            # light-up tiles in neon colours on the dark floor
                    c = spec["neon"][(tx * 3 + ty * 2) % len(spec["neon"])] + (255,)
                else:
                    c = (PINK if (tx + ty) % 2 else LILAC) + (255,)
                room.paste(Image.new("RGBA", (T - 2, T - 2), c), (tx * T + 1, ty * T + 1))
    if spec.get("rug"):
        colour, cx, cy, w, h = spec["rug"]
        room.alpha_composite(rug(colour, w * T, h * T), (cx * T, cy * T))
    for piece, cx, cy in spec.get("floor_deco", []):
        room.alpha_composite(get(piece), (cx * T, cy * T))
    blocked, table_cells = set(), []
    for piece, cx, cy in spec["props"]:
        blocked |= place(room, get(piece), cx, cy)
    for cx, cy in spec["tables"]:
        table_cells.append(place(room, get(spec["table"]), cx, cy))
        blocked |= table_cells[-1]
    room = pure(room)
    frame(room, (door[0] * T, (door[-1] + 1) * T))
    for x in range(cols):
        blocked |= {(x, 0), (x, 1)}
        if x not in door:
            blocked |= {(x, rows - 2), (x, rows - 1)}
    for y in range(rows):
        blocked |= {(0, y), (cols - 1, y)}
    return room, {"size": (cols, rows), "blocked": blocked, "exit": [(x, rows - 1) for x in door],
                  "spawn": (door[0], rows - 2), "leader": spec["leader"], "tables": spec["tables"],
                  "table_cells": table_cells}


# ------------------------------------------------------------------ the author's rooms, furnished
# Cell maps of each picture: '#' blocked, '.' free, 'E' the way out. Pieces added from the pack go
# on top and block their own cells.
AUTHOR = {
    # sky floor with clouds, three wind vanes, the window wall
    "flying": {
        "cells": [
            "##############",
            "##############",
            "##############",
            "#............#",
            "#...#........#",
            "#...#........#",
            "#...#.....#..#",
            "#.........#..#",
            "#.........#..#",
            "#............#",
            "#............#",
            "#.#..........#",
            "#.#..........#",
            "######..######",
            "######EE######",
        ],
        "rug": ("blue", 6, 3, 2), "leader": (6, 3), "spawn": (6, 13),
        "table": ("table", "blue"), "tables": [(1, 7), (4, 9), (11, 10)],
        "props": [("pot", 1, 3), ("pot", 12, 3), ("flowers", 11, 12), (("cushion", 3), 8, 6)],
    },
    # the forest: a dirt path to the leader, trees, flower patches
    "bug": {
        "cells": [
            "############",
            "############",
            "###.#..#...#",
            "##..#..#...#",
            "#...#..#..##",
            "#........###",
            "##.......###",
            "##.........#",
            "##.........#",
            "#..........#",
            "#####..#####",
            "#####EE#####",
        ],
        "leader": (5, 2), "spawn": (5, 10),
        "table": ("table", "green"), "tables": [(2, 6), (9, 2), (7, 8)],
        "props": [("glass_case_g", 10, 7), ("sprout", 3, 9)],
    },
    # the altar room: a raised floor with stairs, two lamps, a runner to the door
    "ghost": {
        "cells": [
            "############",
            "############",
            "##..####...#",
            "##..#.##...#",
            "##.........#",
            "#####..#####",
            "#...#..#...#",
            "#...#..#...#",
            "#..........#",
            "#..........#",
            "#####..#####",
            "#####EE#####",
        ],
        "leader": (5, 3), "spawn": (5, 10),
        "table": ("table_round", "magenta"), "tables": [(1, 6), (8, 6), (2, 2)],
        "props": [("candle", 9, 2), ("bear", 1, 9), ("bear2", 10, 9)],
    },
    # machines and a control desk, a runway up the middle with the author's Poke Ball mat
    "metal": {
        "cells": [
            "##############",
            "##############",
            "##############",
            "##############",
            "#...######...#",
            "#............#",
            "#............#",
            "#............#",
            "#............#",
            "#............#",
            "#............#",
            "#............#",
            "#............#",
            "#............#",
            "######..######",
            "######EE######",
        ],
        "leader": (6, 5), "spawn": (6, 14),
        "table": ("table_metal", "grey"), "tables": [(1, 6), (10, 6), (1, 10)],
        "props": [("rack", 12, 7), ("rack2", 12, 9), ("computer", 10, 12)],
    },
}


def build_author(name, spec):
    room = Image.open(os.path.join(OUT_MAPS, "%s club.png" % name)).convert("RGBA")
    cols, rows = room.width // T, room.height // T
    cells = spec["cells"]
    assert len(cells) == rows and all(len(r) == cols for r in cells), "%s: cell map is not %dx%d" % (name, cols, rows)
    if spec.get("runway"):
        # the mat in the middle of the runway was a ball: plain runway tiles instead
        blue = room.crop((4 * T, 7 * T, 5 * T, 8 * T))
        for ty in range(7, 12):
            for tx in range(5, 9):
                room.paste(blue, (tx * T, ty * T))
    exits = [(x, y) for y, r in enumerate(cells) for x, c in enumerate(r) if c == "E"]
    gap = (min(x for x, _ in exits) * T, (max(x for x, _ in exits) + 1) * T)
    frame(room, gap)
    blocked = {(x, y) for y, r in enumerate(cells) for x, c in enumerate(r) if c == "#"}
    if spec.get("rug"):
        colour, cx, cy, w = spec["rug"]
        room.alpha_composite(pure(rug(colour, w * T, 2 * T)), (cx * T, cy * T))
    for piece, cx, cy in spec["props"]:
        blocked |= place(room, pure(get(piece)), cx, cy)
    table_cells = []
    for cx, cy in spec["tables"]:
        table_cells.append(place(room, pure(get(spec["table"])), cx, cy))
        blocked |= table_cells[-1]
    return room, {"size": (cols, rows), "blocked": blocked, "exit": exits, "spawn": spec["spawn"],
                  "leader": spec["leader"], "tables": spec["tables"], "table_cells": table_cells}


ORDER = ["flying", "bug", "colorless", "ghost", "metal", "ice", "dark", "ground"]


def seat_members(info):
    """A spot beside each duel table for its club member, facing the table: the side of its lower
    row first, then below or above it. Every spot must leave the room walkable and be reachable."""
    cols, rows = info["size"]
    taken = {info["leader"], info["spawn"]} | set(info["exit"])
    taken |= {(info["spawn"][0], info["spawn"][1] - 1)}          # keep the doorway clear
    seats = []
    for cells in info["table_cells"]:
        x0, x1 = min(c[0] for c in cells), max(c[0] for c in cells)
        y0, y1 = min(c[1] for c in cells), max(c[1] for c in cells)
        options = [((x0 - 1, y), "right") for y in range(y1, y0 - 1, -1)]
        options += [((x1 + 1, y), "left") for y in range(y1, y0 - 1, -1)]
        options += [((x, y1 + 1), "up") for x in range(x0, x1 + 1)]
        options += [((x, y0 - 1), "down") for x in range(x0, x1 + 1)]
        for cell, facing in options:
            if cell in info["blocked"] or cell in taken or not (0 < cell[0] < cols - 1 and 0 < cell[1] < rows):
                continue
            npcs = {c for c, _f in seats} | {cell, info["leader"]}
            free, seen = reachable(info["blocked"] | npcs, cols, rows, info["spawn"])
            if seen != free:
                continue
            if all(any((n[0] + dx, n[1] + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) for n in npcs):
                seats.append((cell, facing))
                taken.add(cell)
                break
        else:
            raise AssertionError("no spot for a member at the table %s" % sorted(cells))
    return [(x, y, f) for (x, y), f in seats]


def main():
    os.makedirs(OUT_MOCK, exist_ok=True)
    rooms, cells = [], {}
    for name in ORDER:
        room, info = build_author(name, AUTHOR[name]) if name in AUTHOR else build(CLUBS[name])
        cols, rows = info["size"]
        for must in [info["spawn"], info["leader"]] + info["exit"]:
            assert must not in info["blocked"], "%s: %s is blocked" % (name, must)
        free, seen = reachable(info["blocked"], cols, rows, info["spawn"])
        assert seen == free, "%s: cells nobody can reach: %s" % (name, sorted(free - seen))
        room.convert("RGB").save(os.path.join(OUT_MAPS, "neo %s club.png" % name))
        rooms.append(room)
        info["seats"] = seat_members(info)
        del info["table_cells"]
        info["blocked"] = sorted(info["blocked"])
        cells[name] = info
    with open(OUT_CELLS, "w", encoding="utf-8", newline="\n") as f:
        f.write('"""Made by tools/neo_club_maps.py, do not edit. For each Neo club room, in 16px cells (x4 in\n'
                'the game): size, the cells you can\'t walk on, the way out, where you arrive, where the Club\n'
                'Leader stands, each duel table, and the spot (x, y, facing) of the member at each table."""\n\nCLUBS = {\n')
        for name, c in cells.items():
            f.write("    %r: {\n" % name)
            for k in ("size", "spawn", "leader", "exit", "tables", "seats", "blocked"):
                f.write("        %r: %r,\n" % (k, c[k]))
            f.write("    },\n")
        f.write("}\n")
    cw = max(r.width for r in rooms) + 10
    ch = max(r.height for r in rooms) + 10
    sheet_img = Image.new("RGB", (cw * 4, ch * 2), (20, 20, 30))
    for i, r in enumerate(rooms):
        sheet_img.paste(r.convert("RGB"), ((i % 4) * cw, (i // 4) * ch))
    sheet_img.resize((sheet_img.width * 2, sheet_img.height * 2), Image.NEAREST).save(os.path.join(OUT_MOCK, "neo_clubs.png"))
    print("wrote", len(rooms), "clubs")


if __name__ == "__main__":
    main()
