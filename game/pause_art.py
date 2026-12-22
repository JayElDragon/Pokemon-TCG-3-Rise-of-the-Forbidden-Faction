"""The START menu's main screen ("Duelist card"), drawn at Game Boy Color size (160x144) and shown
at x4 on the 640x576 surface, so it is as sharp as the title screen on any PC or Android screen.

- the map stays visible behind a plain dark tint;
- left: the player's stats as a trading card (gold border): name, sprite, medal case, cards;
- top: where you are, and your coins;
- right: the menu entries with icons, an energy as cursor;
- bottom: a text box explaining the entry under the cursor (or the last message).

pause_menu.PauseMenu does the logic; this module only draws, and says where the rows are
(row_rects) so taps work.
"""
import os

import pygame

SCALE = 4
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
GREEN_D = (40, 128, 56)
VEIL = (24, 16, 48)

# 5x7 pixel font (lowercase 4 wide, descenders down to 9 rows)
FONT = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###",
    "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".###.|#...#|#....|.###.|....#|#...#|.###.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "V": "#...#|#...#|#...#|#...#|.#.#.|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "a": "....|....|.##.|...#|.###|#..#|.###",
    "\u00e1": "..#.|.#..|.##.|...#|.###|#..#|.###",
    "b": "#...|#...|###.|#..#|#..#|#..#|###.",
    "c": "....|....|.##.|#..#|#...|#..#|.##.",
    "d": "...#|...#|.###|#..#|#..#|#..#|.###",
    "e": "....|....|.##.|#..#|####|#...|.###",
    "f": ".##|#..|###|#..|#..|#..|#..",
    "g": "....|....|.###|#..#|#..#|#..#|.###|...#|.##.",
    "h": "#...|#...|###.|#..#|#..#|#..#|#..#",
    "i": "#|.|#|#|#|#|#",
    "j": "..#|...|..#|..#|..#|..#|..#|#.#|.#.",
    "k": "#...|#...|#..#|#.#.|##..|#.#.|#..#",
    "l": "#.|#.|#.|#.|#.|#.|.#",
    "m": ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#",
    "n": "....|....|###.|#..#|#..#|#..#|#..#",
    "o": "....|....|.##.|#..#|#..#|#..#|.##.",
    "p": "....|....|###.|#..#|#..#|#..#|###.|#...|#...",
    "q": "....|....|.###|#..#|#..#|#..#|.###|...#|...#",
    "r": "...|...|#.#|##.|#..|#..|#..",
    "s": "....|....|.###|#...|.##.|...#|###.",
    "t": ".#.|.#.|###|.#.|.#.|.#.|..#",
    "u": "....|....|#..#|#..#|#..#|#..#|.###",
    "v": "....|....|#..#|#..#|#..#|.##.|.##.",
    "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.",
    "x": "....|....|#..#|#..#|.##.|#..#|#..#",
    "y": "....|....|#..#|#..#|#..#|#..#|.###|...#|.##.",
    "z": "....|....|####|...#|.##.|#...|####",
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
    "?": ".##.|#..#|...#|..#.|.#..|....|.#..",
    "-": "...|...|...|###|...|...|...",
    "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    ":": ".|.|#|.|.|#|.",
    "(": ".#|#.|#.|#.|#.|#.|.#",
    ")": "#.|.#|.#|.#|.#|.#|#.",
    " ": "..|..|..|..|..|..|..",
}
_GLYPHS = {c: g.split("|") for c, g in FONT.items()}


def _glyph(c):
    return _GLYPHS.get(c) or _GLYPHS.get(c.upper()) or _GLYPHS[" "]


def text_w(s):
    return sum(len(_glyph(c)[0]) + 1 for c in s) - 1 if s else 0


def text(surf, s, x, y, col):
    for c in s:
        rows = _glyph(c)
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    surf.set_at((x + xx, y + yy), col)
        x += len(rows[0]) + 1
    return x


def scaled_label(surf, words, x, y, col, zoom=1, width=None, height=None, align="left"):
    """Render the authored bitmap glyphs at final resolution, with a bounded Large option.

    Only text grows; UI geometry, hit boxes, sprites and outlines stay at their authored scale.
    Width/height are in logical glyph pixels, and alignment is retained when scaling.
    """
    import pixel_font
    size = text_w(words)
    if not size:
        return
    scale = zoom * (1.125 if pixel_font.SIZE else 1)
    if width is not None:
        scale = min(scale, width * zoom / size)
    if height is not None:
        scale = min(scale, height * zoom / 9)
    glyph = pygame.Surface((size, 9), pygame.SRCALPHA)
    text(glyph, words, 0, 0, col)
    image = pygame.transform.scale(glyph, (max(1, round(size * scale)), max(1, round(9 * scale))))
    offset = image.get_width() // 2 if align == "center" else image.get_width() if align == "right" else 0
    surf.blit(image, (round(x * zoom) - offset, round(y * zoom)))


def fit(s, width):
    if text_w(s) <= width:
        return s
    while s and text_w(s + ".") > width:
        s = s[:-1]
    return s + "."


def wrap(s, width):
    lines, line = [], ""
    for word in s.split():
        t = word if not line else line + " " + word
        if text_w(t) <= width:
            line = t
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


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


# --- 10x10 menu icons -----------------------------------------------------------------------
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
    "quit": ("""
        ..........
        ...gg.....
        ..ggg.....
        .gggggggg.
        gggggggggg
        .gggggggg.
        ..ggg.....
        ...gg.....
        ..........
        ..........""", {"g": NAVY}),
    "achievements": ("""
        .kkkkkkkk.
        kgkgggkgk.
        kgkgggkgk.
        .kkggkkk..
        ...kgk....
        ...kgk....
        ...kgk....
        ..kgggk...
        .kkkkkkk..
        ..........""", {"k": INK, "g": GOLD}),
}

# the cursor: a fire energy, two frames so it seems to spin
CURSOR = ["""
    ..kkkk..
    .kRRRRk.
    kRRwRRRk
    kRwwwRRk
    kRwwwwRk
    kRRwwRRk
    .kRRRRk.
    ..kkkk..""", """
    ...kk...
    ..kRRk..
    ..kwRk..
    .kRwwRk.
    .kwwwRk.
    ..kwRk..
    ..kRRk..
    ...kk..."""]
CURSOR_PAL = {"k": INK, "R": RED, "w": GOLD}

HELP = {
    "deck": "Build your deck and pick the cards to use.",
    "album": "Look at every card you have collected.",
    "medals": "The medals you won from the club masters.",
    "options": "Music, sound, text and duel speed.",
    "save": "Write your progress to the save file.",
    "quit": "Back to the title screen. Save first: unsaved progress is lost.",
    "achievements": "Review your earned trophies and find new challenges.",
}

PLACES = {
    "TcgIsland": "TCG Island", "CutsceneWaterClub": "Water Club", "MasonCenter": "Mason's Lab",
    "MasonLeft": "Mason's Lab", "MasonRight": "Mason's Lab", "AirportTcg": "Airport",
    "IshiharasHouse": "Ishihara's House", "PokemonDomeInterior": "Pokemon Dome",
    "TradingPost": "Trading Post", "ChallengeHall": "Challenge Hall",
    "NeoContinent": "Neo Continent", "AirportNeo": "Neo Airport",
    "NeoStadium": "Grandmaster Stadium", "GullPier": "Gull Pier", "WanderingImakooky": "Desert", "OldTemple": "Old Temple", "PlaneCabinNight": "???", "PlaneCabinDay": "Plane", "FfBaseOutside": "FF Base", "FfLounge": "FF Base", "FfMirrorRoom": "FF Base", "FfThroneRoom": "FF Base",
}
PLACES.update({"Neo%sClub" % k: "%s Club" % k
               for k in ("Flying", "Bug", "Colorless", "Ghost", "Metal", "Ice", "Dark", "Ground")})


def place_name(map_obj):
    if map_obj is None:
        name = ""
    elif isinstance(map_obj, type):
        name = map_obj.__name__
    else:
        name = type(map_obj).__name__
    if name in PLACES:
        return PLACES[name]
    if name.endswith("Club"):
        return name[:-4] + " Club"
    out = ""
    for c in name:
        out += (" " if c.isupper() and out else "") + c
    return out


MENU = (76, 19, 82, 92)          # the menu window, Game Boy pixels
ROW0, ROW_H = 23, 12           # 7 rows fit (Quit added 2026-12-16)


def row_rects(n):
    """Where each menu row is on the 640x576 surface (for taps)."""
    mx, my, mw, mh = MENU
    return [(i, pygame.Rect((mx + 3) * SCALE, (ROW0 - 1 + i * ROW_H) * SCALE, (mw - 6) * SCALE, 13 * SCALE))
            for i in range(n)]


def menu_rect():
    mx, my, mw, mh = MENU
    return pygame.Rect(0, 0, 160 * SCALE, 144 * SCALE)   # a tap anywhere outside the rows does nothing


TROPHY_PIXELS = ("..kkkkkkkk..","..khhgggsk..","kkkhgggsskkk","k.khgggssk.k","kgkggggssksk",".kkkggsskkk.","...kkgskk...","....kgsk....","....kgsk....","...khggsk...","..kggggssk..","..kkkkkkkk..",)
TROPHY_COLORS = {"k": INK, "h": (255, 245, 184), "g": GOLD, "s": (189, 100, 23)}


def trophy_icon():
    """Hand-pixeled at the actual 12x12 HUD size; transparent outside the cup."""
    icon = getattr(trophy_icon, "_surface", None)
    if icon is None:
        icon = pygame.Surface((12, 12), pygame.SRCALPHA)
        for y, row in enumerate(TROPHY_PIXELS):
            for x, pixel in enumerate(row):
                if pixel in TROPHY_COLORS:
                    icon.set_at((x, y), TROPHY_COLORS[pixel])
        trophy_icon._surface = icon
    return icon


def dim_background(s, brightness=180):
    """Uniform dimming: no texture, blur or resampling."""
    s.fill((brightness,) * 3, special_flags=pygame.BLEND_RGB_MULT)


def _card(s, x, y, pd):
    import medal_art
    import tcg_decks
    w, h = 68, 92
    pygame.draw.rect(s, INK, (x + 1, y, w - 2, h))
    pygame.draw.rect(s, INK, (x, y + 1, w, h - 2))
    pygame.draw.rect(s, GOLD, (x + 1, y + 1, w - 2, h - 2))
    pygame.draw.rect(s, GOLD_L, (x + 1, y + 1, w - 2, 1))
    pygame.draw.rect(s, GOLD_D, (x + 1, y + h - 2, w - 2, 1))
    pygame.draw.rect(s, PAPER, (x + 3, y + 3, w - 6, h - 6))
    name = fit(pd.player_name or "", w - 8)
    text(s, name, x + (w - text_w(name)) // 2, y + 5, INK)
    # the picture: sky with light stripes, the player on a little hill
    px, py, pw, ph = x + 5, y + 14, w - 10, 22
    pygame.draw.rect(s, INK, (px - 1, py - 1, pw + 2, ph + 2))
    pygame.draw.rect(s, SKY, (px, py, pw, ph))
    cx = px + pw // 2
    for i in range(0, pw, 6):
        pygame.draw.line(s, CREAM, (cx, py + ph - 5), (px + i, py), 1)
    pygame.draw.rect(s, GREEN, (px, py + ph - 5, pw, 5))
    pygame.draw.ellipse(s, GREEN_D, (cx - 9, py + ph - 6, 18, 4))
    import hero
    step = (0, 1, 0, 2)[pygame.time.get_ticks() // 220 % 4]          # walking in place (user, 2026-12-16)
    s.blit(hero.card_sprite(pd, step), (cx - 8, py + ph - 19 - (1 if step else 0)))
    # medal case: 2 rows of 4, an empty slot is a faint ring
    got = set(tcg_decks.medals(pd.beaten))
    clubs = list(tcg_decks.CLUBS)
    ly = py + ph + 3
    text(s, "Medals", x + 5, ly, INK)
    t = "%d/%d" % (len(got), len(clubs))
    text(s, t, x + w - 5 - text_w(t), ly, NAVY)
    for i, club in enumerate(clubs[:8]):
        ix = x + 4 + (i % 4) * 15
        iy = ly + 9 + (i // 4) * 15
        if club in got:
            s.blit(medal_art.icon(club, got=True, scale=1), (ix, iy))
        else:
            pygame.draw.circle(s, GREY, (ix + 7, iy + 7), 6, 1)
            s.set_at((ix + 7, iy + 7), GREY)
    by = y + h - 12
    pygame.draw.line(s, GOLD_D, (x + 5, by - 3), (x + w - 6, by - 3))
    text(s, "Cards", x + 5, by, INK)
    t = str(sum(pd.card_pool.values()))
    text(s, t, x + w - 5 - text_w(t), by, NAVY)


def shade_map(screen):
    """Use the booster shade on the entire map, including the widescreen edges."""
    import map_fx
    from tcg_ui import PACK_SHADE_ALPHA
    map_fx.veil(screen, (0, 0, 0), PACK_SHADE_ALPHA)


def draw(screen, pd, place, entries, selected, message="", t=0.0, *, modal=False):
    """entries: (key, label) pairs; message replaces the help text when set. Returns False when the
    message is too long for the box (the caller then shows it in the big help box)."""
    shade_map(screen)
    s = pygame.Surface((160, 144), pygame.SRCALPHA)

    # where you are, and your coins
    place = fit(place, 58)
    window(s, (2, 2, text_w(place) + 17, 14))
    grid(s, """
        .rrr.
        rrwrr
        rwwwr
        rrwrr
        .rrr.
        ..r..
        ..r..""", 6, 5, {"r": RED, "w": CREAM})
    text(s, place, 13, 5, INK)
    coins = str(pd.coins)
    cw = text_w(coins) + 18
    window(s, (158 - cw, 2, cw, 14))
    grid(s, """
        .kkkk.
        kggggk
        kgwggk
        kgwggk
        kggggk
        .kkkk.""", 162 - cw, 6, {"k": GOLD_D, "g": GOLD, "w": GOLD_L})
    text(s, coins, 154 - text_w(coins), 5, INK)

    _card(s, 4, 19, pd)

    mx, my, mw, mh = MENU
    window(s, MENU)
    for i, (key, label) in enumerate(entries):
        ry = ROW0 + i * ROW_H
        if i == selected:
            pygame.draw.rect(s, NAVY, (mx + 3, ry - 1, mw - 6, 13))
            pygame.draw.rect(s, BLUE, (mx + 3, ry - 1, mw - 6, 1))
        if key == "achievements":
            s.blit(trophy_icon(), (mx + 12, ry))
        elif key in ICONS:
            rows, pal = ICONS[key]
            grid(s, rows, mx + 13, ry + 1, pal)
        text(s, label, mx + 27, ry + 2, CREAM if i == selected else INK)
    grid(s, CURSOR[int(t * 4) % 2], mx + 3, ROW0 + selected * ROW_H + 2, CURSOR_PAL)

    # the text box
    window(s, (2, 114, 156, 28))
    key = entries[selected][0] if entries else ""
    lines = wrap(message or HELP.get(key, ""), 140)
    fits = len(lines) <= 2
    for k, line in enumerate(lines[:2]):
        text(s, line, 8, 118 + k * 11, INK)
    if int(t * 2) % 2 == 0:
        grid(s, """
            kkkkk
            .kkk.
            ..k..""", 149, 135, {"k": RED})
    if modal:
        dim_background(s, 135)  # dim the underlying menu, not the map a second time
    screen.blit(pygame.transform.scale(s, screen.get_size()), (0, 0))
    return fits
