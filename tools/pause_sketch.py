"""Sketch of a new START (pause) menu, drawn pixel by pixel at Game Boy Color size (160x144) and
saved at x4. Only a picture for the user to judge: the game's pause_menu.py is not touched.

Idea ("Duelist card"): the map stays visible behind a dark dither, the player's stats are shown
as a trading card on the left (gold border like a real card), the real menu entries (Deck, Album,
Medals, Options, Save, Close) are on the right with small icons and an energy as cursor, and a
text box at the bottom explains the entry under the cursor.

    python tools/pause_sketch.py      -> tools/mockups/pause_sketch.png (and _2.png with another entry)
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
sys.path.insert(0, GAME)
os.chdir(GAME)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))

import medal_art  # noqa: E402

OUT = os.path.join(ROOT, "tools", "mockups")
MAP = os.path.join(OUT, "pause_bg_map.png")   # an overworld frame (640x576) grabbed from the game

INK = (16, 20, 48)
NAVY = (32, 48, 136)
BLUE = (64, 112, 216)
SKY = (168, 200, 248)
CREAM = (252, 248, 232)
PAPER = (240, 232, 208)
GOLD = (248, 200, 48)
GOLD_D = (192, 128, 24)
GOLD_L = (255, 240, 160)
RED = (224, 48, 40)
RED_D = (144, 24, 32)
GREY = (176, 176, 192)
GREY_D = (104, 104, 128)
GREEN = (64, 176, 72)
VEIL = (24, 16, 48)

# 5x7 pixel font (lowercase 4 wide, descenders to 9 rows)
FONT = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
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
    "k": "#...|#...|#..#|#.#.|##..|#.#.|#..#",
    "l": "#.|#.|#.|#.|#.|#.|.#",
    "m": ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#",
    "n": "....|....|###.|#..#|#..#|#..#|#..#",
    "o": "....|....|.##.|#..#|#..#|#..#|.##.",
    "p": "....|....|###.|#..#|#..#|#..#|###.|#...|#...",
    "r": "...|...|#.#|##.|#..|#..|#..",
    "s": "....|....|.###|#...|.##.|...#|###.",
    "t": ".#.|.#.|###|.#.|.#.|.#.|..#",
    "u": "....|....|#..#|#..#|#..#|#..#|.###",
    "v": "....|....|#..#|#..#|#..#|.##.|.##.",
    "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.",
    "y": "....|....|#..#|#..#|#..#|#..#|.###|...#|.##.",
    "0": ".##.|#..#|#..#|#..#|#..#|#..#|.##.",
    "1": ".#.|##.|.#.|.#.|.#.|.#.|###",
    "2": ".##.|#..#|...#|..#.|.#..|#...|####",
    "3": "###.|...#|...#|.##.|...#|...#|###.",
    "4": "..#.|.##.|#.#.|#.#.|####|..#.|..#.",
    "5": "####|#...|###.|...#|...#|#..#|.##.",
    "6": ".##.|#...|###.|#..#|#..#|#..#|.##.",
    "7": "####|...#|..#.|..#.|.#..|.#..|.#..",
    "8": ".##.|#..#|#..#|.##.|#..#|#..#|.##.",
    "9": ".##.|#..#|#..#|.###|...#|...#|.##.",
    "/": "...#|...#|..#.|..#.|.#..|#...|#...",
    ".": ".|.|.|.|.|.|#",
    ",": "..|..|..|..|..|.#|.#|#.",
    "'": "#|#|.|.|.|.|.",
    "!": "#|#|#|#|#|.|#",
    " ": "..|..|..|..|..|..|..",
}


def text_w(s):
    return sum(len(FONT[c].split("|")[0]) + 1 for c in s) - 1


def text(surf, s, x, y, col):
    for c in s:
        rows = FONT[c].split("|")
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    surf.set_at((x + xx, y + yy), col)
        x += len(rows[0]) + 1
    return x


def grid(surf, rows, x0, y0, pal):
    for y, row in enumerate(rows.strip("\n").split("\n")):
        for x, ch in enumerate(row.strip()):
            if ch in pal:
                surf.set_at((x0 + x, y0 + y), pal[ch])


def window(surf, r, fill=CREAM, edge=NAVY, light=SKY):
    """A GBC window: dark outline, a light inner line, rounded corners."""
    x, y, w, h = r
    pygame.draw.rect(surf, edge, (x + 1, y, w - 2, h))
    pygame.draw.rect(surf, edge, (x, y + 1, w, h - 2))
    pygame.draw.rect(surf, light, (x + 1, y + 1, w - 2, h - 2))
    pygame.draw.rect(surf, fill, (x + 2, y + 2, w - 4, h - 4))
    for cx, cy in ((x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)):
        surf.set_at((cx, cy), edge)


# --- 10x10 menu icons --------------------------------------------------------------------
ICONS = {
    "deck": ("""
        ..kkkkkk..
        ..kbbbbk..
        .kkkkkkbk.
        .kwwwwkbk.
        kkkkkkkbk.
        kwrrrwkbk.
        kwrwrwkk..
        kwrrrwk...
        kwwwwwk...
        kkkkkkk...""", {"k": INK, "b": BLUE, "w": CREAM, "r": RED}),
    "album": ("""
        kkkkkkkkkk
        kbbbbbbbbk
        kbwwkwwwbk
        kbwwkwwwbk
        kbkkkwwwbk
        kbwwkwgwbk
        kbwwkwgwbk
        kbkkkwwwbk
        kbbbbbbbbk
        kkkkkkkkkk""", {"k": INK, "b": RED, "w": CREAM, "g": GOLD}),
    "medals": ("""
        .rr..rr...
        .rbbbbr...
        ..rbbr....
        ..kkkk....
        .kGGGGk...
        kGgggGGk..
        kGgwgGGk..
        kGgggGGk..
        .kGGGGk...
        ..kkkk....""", {"k": INK, "r": RED, "b": BLUE, "G": GOLD_D, "g": GOLD, "w": GOLD_L}),
    "options": ("""
        ...kk.....
        .k.kk.k...
        .kkggkk...
        kkg..gkk..
        ..g..g....
        kkg..gkk..
        .kkggkk...
        .k.kk.k...
        ...kk.....
        ..........""", {"k": GREY_D, "g": GREY}),
    "save": ("""
        kkkkkkkkk.
        kbwwwwwbk.
        kbwwwwwbk.
        kbwwwwwbk.
        kbbbbbbbk.
        kbkkkkkbk.
        kbkggkkbk.
        kbkggkkbk.
        kkkkkkkkk.
        ..........""", {"k": INK, "b": NAVY, "w": CREAM, "g": GREY}),
    "close": ("""
        ..........
        .rr....rr.
        .rrr..rrr.
        ..rrrrrr..
        ...rrrr...
        ...rrrr...
        ..rrrrrr..
        .rrr..rrr.
        .rr....rr.
        ..........""", {"r": RED_D}),
}

# the cursor: a small fire energy, two frames would spin it in the game
CURSOR = ("""
    ..kkkk..
    .kRRRRk.
    kRRwRRRk
    kRwwwRRk
    kRwwwwRk
    kRRwwRRk
    .kRRRRk.
    ..kkkk..""", {"k": INK, "R": RED, "w": GOLD})

ENTRIES = [
    ("deck", "Deck", ["Build your deck and", "pick the one to use."]),
    ("album", "Album", ["Look at every card", "you have collected."]),
    ("medals", "Medals", ["The medals you won", "from the club masters."]),
    ("options", "Options", ["Music, sound, text", "and duel speed."]),
    ("save", "Save", ["Write your progress", "to the save file."]),
    ("close", "Close", ["Back to the map.", ""]),
]


def dither_veil(surf, colour, level):
    """Bayer 4x4 dither: level 0..16 of the screen's pixels become `colour`."""
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    for y in range(surf.get_height()):
        for x in range(surf.get_width()):
            if bayer[y % 4][x % 4] < level:
                surf.set_at((x, y), colour)


def player_sprite():
    sheet = pygame.image.load(os.path.join("assets", "npc sprites", "pokemon tcg2 sprites.png")).convert_alpha()
    return sheet.subsurface(pygame.Rect(1, 1, 16, 16)).copy()


def duelist_card(s, x, y):
    w, h = 68, 92
    # gold border like a real trading card, rounded
    pygame.draw.rect(s, INK, (x + 1, y, w - 2, h))
    pygame.draw.rect(s, INK, (x, y + 1, w, h - 2))
    pygame.draw.rect(s, GOLD, (x + 1, y + 1, w - 2, h - 2))
    pygame.draw.rect(s, GOLD_L, (x + 1, y + 1, w - 2, 1))
    pygame.draw.rect(s, GOLD_D, (x + 1, y + h - 2, w - 2, 1))
    pygame.draw.rect(s, PAPER, (x + 3, y + 3, w - 6, h - 6))
    # name strip
    name = "JayElDragon"
    text(s, name, x + (w - text_w(name)) // 2, y + 5, INK)
    # picture box: sky with rays, the player standing on a little ground
    px, py, pw, ph = x + 5, y + 14, w - 10, 22
    pygame.draw.rect(s, INK, (px - 1, py - 1, pw + 2, ph + 2))
    pygame.draw.rect(s, SKY, (px, py, pw, ph))
    cx = px + pw // 2
    for i in range(0, pw, 6):                       # light stripes fanning out
        pygame.draw.line(s, CREAM, (cx, py + ph - 5), (px + i, py), 1)
    pygame.draw.rect(s, GREEN, (px, py + ph - 5, pw, 5))
    pygame.draw.ellipse(s, (40, 128, 56), (cx - 9, py + ph - 6, 18, 4))
    s.blit(player_sprite(), (cx - 8, py + ph - 19))
    # medal case: 2 rows of 4, empty slots are a faint ring
    ly = py + ph + 3
    text(s, "Medals", x + 5, ly, INK)
    got = 3
    t = "%d/8" % got
    text(s, t, x + w - 5 - text_w(t), ly, NAVY)
    clubs = list(medal_art.COLOURS)
    for i, club in enumerate(clubs):
        ix = x + 4 + (i % 4) * 15
        iy = ly + 9 + (i // 4) * 15
        if i < got:
            s.blit(medal_art.icon(club, got=True, scale=1), (ix, iy))
        else:
            pygame.draw.circle(s, GREY, (ix + 7, iy + 7), 6, 1)
            s.set_at((ix + 7, iy + 7), GREY)
    # bottom line: cards owned
    by = y + h - 12
    pygame.draw.line(s, GOLD_D, (x + 5, by - 3), (x + w - 6, by - 3))
    text(s, "Cards", x + 5, by, INK)
    t = "72"
    text(s, t, x + w - 5 - text_w(t), by, NAVY)


def draw(selected):
    s = pygame.Surface((160, 144))
    bg = pygame.image.load(MAP).convert()
    s.blit(pygame.transform.scale(bg, (160, 144)), (0, 0))
    dither_veil(s, VEIL, 10)

    # top: where you are + coins
    window(s, (2, 2, 74, 14))
    grid(s, """
        .rrr.
        rrwrr
        rwwwr
        rrwrr
        .rrr.
        ..r..
        ..r..""", 6, 5, {"r": RED, "w": CREAM})
    text(s, "Mason's Lab", 13, 5, INK)
    window(s, (110, 2, 48, 14))
    grid(s, """
        .kkkk.
        kggggk
        kgwggk
        kgwggk
        kggggk
        .kkkk.""", 114, 6, {"k": GOLD_D, "g": GOLD, "w": GOLD_L})
    t = "120"
    text(s, t, 154 - text_w(t), 5, INK)

    duelist_card(s, 4, 19)

    # the menu
    mx, my, mw, mh = 76, 19, 82, 92
    window(s, (mx, my, mw, mh))
    for i, (key, label, _) in enumerate(ENTRIES):
        ry = my + 4 + i * 14
        if i == selected:
            pygame.draw.rect(s, NAVY, (mx + 3, ry - 1, mw - 6, 13))
            pygame.draw.rect(s, BLUE, (mx + 3, ry - 1, mw - 6, 1))
        rows, pal = ICONS[key]
        grid(s, rows, mx + 13, ry + 1, pal)
        text(s, label, mx + 27, ry + 2, CREAM if i == selected else INK)
    rows, pal = CURSOR
    grid(s, rows, mx + 3, my + 4 + selected * 14 + 2, pal)
    # page marks under the list
    # help box
    window(s, (2, 114, 156, 28))
    lines = ENTRIES[selected][2]
    text(s, lines[0], 8, 118, INK)
    text(s, lines[1], 8, 129, INK)
    grid(s, """
        kkkkk
        .kkk.
        ..k..""", 149, 134, {"k": RED})
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    for sel, name in ((0, "pause_sketch.png"), (2, "pause_sketch_2.png")):
        s = draw(sel)
        pygame.image.save(pygame.transform.scale(s, (640, 576)), os.path.join(OUT, name))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
