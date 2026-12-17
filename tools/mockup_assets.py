"""The TCG Legacy-style duel board mock-up, rebuilt with the game's own assets: the city
skyline duel background, the card back, real card images, the energy symbols, the cursor,
the health/damage markers, the duellist portraits and the dialogue box colours.

Panels and the pixel font are drawn on a 320x288 canvas and doubled (crisp pixels); every
picture (cards, symbols, card back, portraits, cursor, background) is drawn straight at
640x576, so nothing is shrunk and blown up again.

    python tools/mockup_assets.py      -> tools/mockups/assets_*.png
"""
import os

import pygame

import mockup_board as M
from mockup_board import W, H, INK, WHITE, GOLD, RED, PANEL, PANEL_EDGE, card, text, panel, empty_slot

A = "assets"
Z = 2  # canvas -> screen
GAME_BLUE, GAME_LIGHT = (0, 0, 200), (125, 125, 255)


class Frame:
    """Canvas drawing and full-resolution pictures, kept in painting order."""

    def __init__(self):
        self.out = pygame.Surface((W * Z, H * Z))
        self.cv = None
        self.new_canvas()

    def new_canvas(self):
        self.cv = pygame.Surface((W, H), pygame.SRCALPHA)
        self.dirty = False

    def flush(self):
        if self.dirty:
            self.out.blit(pygame.transform.scale(self.cv, (W * Z, H * Z)), (0, 0))
            self.new_canvas()

    @property
    def s(self):
        self.dirty = True
        return self.cv

    def img(self, surf, pos):
        """Blit a full-resolution picture at canvas position `pos` (may be fractional)."""
        self.flush()
        self.out.blit(surf, (round(pos[0] * Z), round(pos[1] * Z)))


F = None
_c = {}


def load(path, size=None, smooth=True):
    k = (path, size, smooth)
    if k not in _c:
        raw = pygame.image.load(path).convert_alpha()
        if size and size != raw.get_size():
            raw = (pygame.transform.smoothscale if smooth else pygame.transform.scale)(raw, size)
        _c[k] = raw
    return _c[k]


SYMBOL = {"Fire": "fire symbol.png", "Grass": "leaf symbol.png", "Water": "water symbol.png",
          "Lightning": "lightning symbol.png", "Psychic": "psychic symbol.png", "Fighting": "fighting symbol.png",
          "Darkness": "darkness symbol.png", "Metal": "metal symbol.png", "Colorless": "double colorless symbol.png"}


def round_symbol(path):
    """The symbol PNGs are squares with opaque white corners: keep only the disc."""
    k = ("disc", path)
    if k not in _c:
        raw = pygame.image.load(path).convert_alpha()
        w, h = raw.get_size()
        cx, cy, r = (w - 1) / 2, (h - 1) / 2, min(w, h) / 2 - 0.5
        for y in range(h):
            for x in range(w):
                if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
                    raw.set_at((x, y), (0, 0, 0, 0))
        _c[k] = raw
    return _c[k]


def symbol(typ, px):
    k = ("sym", typ, px)
    if k not in _c:
        _c[k] = pygame.transform.smoothscale(round_symbol(os.path.join(A, SYMBOL[typ])), (px, px))
    return _c[k]


def energy(typ, pos, d=9):
    F.img(symbol(typ, d * Z), pos)


def energy_counts(energies):
    """Attached Energy grouped by type, in first-seen order: [(type, count)]."""
    out = []
    for e in energies:
        for g in out:
            if g[0] == e:
                g[1] += 1
                break
        else:
            out.append([e, 1])
    return out


def energy_tags(x, y, energies, d=8):
    """One symbol per type with a count (x2, x3...) on a dark tag."""
    for typ, n in energy_counts(energies):
        label = "x%d" % n if n > 1 else ""
        w = d + 2 + (fw(label) + 1 if label else 0)
        pygame.draw.rect(F.s, INK, (x, y, w + 1, d + 5))
        energy(typ, (x + 1, y + 2), d)
        if label:
            text(F.s, label, (x + d + 2, y - 1), WHITE)
        x += w + 1


def card_back(r):
    r = pygame.Rect(r)
    F.img(load(os.path.join(A, "cardback.jpg"), (r.w * Z, r.h * Z)), r.topleft)


def face(r, c, selected=False, energies=()):
    r = pygame.Rect(r)
    F.img(load(c.img, (r.w * Z, r.h * Z)), r.topleft)
    if selected:
        pygame.draw.rect(F.s, GOLD, r.inflate(4, 4), 2)
    if energies:
        energy_tags(r.x, r.bottom - 13, energies)


def markers(pos, hp, maxhp, d=7):
    """HP as the game's markers: a ring per 10 HP left, a filled marker per damage counter."""
    x, y = pos
    for i in range(maxhp // 10):
        pygame.draw.circle(F.s, WHITE, (x + d // 2, y + d // 2), d // 2)
        name = "health marker flat.png" if i < hp // 10 else "damage marker flat.png"
        F.img(load(os.path.join(A, name), (d * Z, d * Z)), (x, y))
        x += d + 1
    return x


def fw(t):
    return M.FONT.size(t)[0]


def pill_bg(r):
    s = F.s
    pygame.draw.rect(s, INK, r.inflate(-2, 0))
    pygame.draw.rect(s, INK, r.inflate(0, -2))
    pygame.draw.rect(s, (40, 40, 64), r.inflate(-2, -2))


def hp_box(center, hp, maxhp):
    t = "%d/%d" % (hp, maxhp)
    r = pygame.Rect(0, 0, (maxhp // 10) * 8 + fw(t) + 12, 13)
    r.center = center
    pill_bg(r)
    x = markers((r.x + 4, r.y + 3), hp, maxhp)
    text(F.s, t, (x + 3, r.y - 2), WHITE)


def num_pill(center, hp):
    t = str(hp)
    r = pygame.Rect(0, 0, fw(t) + 8, 11)
    r.center = center
    pill_bg(r)
    text(F.s, t, (r.x + 4, r.y - 3), WHITE)


def game_box(r):
    """The game's own dialogue box: white, blue frame, light-blue inner line."""
    r = pygame.Rect(r)
    s = F.s
    pygame.draw.rect(s, GAME_BLUE, r)
    pygame.draw.rect(s, GAME_LIGHT, r.inflate(-4, -4))
    pygame.draw.rect(s, WHITE, r.inflate(-6, -6))


def cursor(pos):
    F.img(load(os.path.join(A, "cursor.png")), pos)  # native 11x19, already the right size on screen


def background():
    bg = pygame.image.load(os.path.join(A, "duel backgrounds", "city skyline.jpg")).convert()
    F.out.blit(bg, (0, 0))
    top = pygame.Surface((W * Z, 140 * Z))
    top.fill((255, 150, 160))
    F.out.blit(top, (0, 0), special_flags=pygame.BLEND_MULT)
    bot = pygame.Surface((W * Z, (H - 140) * Z))
    bot.fill((150, 175, 255))
    F.out.blit(bot, (0, 140 * Z), special_flags=pygame.BLEND_MULT)
    s = F.s
    pygame.draw.line(s, GOLD, (0, 140), (W, 140))


_portraits = {}


def portrait(who):
    """The whole 48x48 portrait at its native pixels (the game shows them at 4x on the map)."""
    if who not in _portraits:
        import characters
        import map_npcs
        big = map_npcs.Tyler().portrait if who == "tyler" else characters.load_portrait_from_sheet(characters.portrait_sheet_GB2, 0, 0)
        _portraits[who] = pygame.transform.scale(big, (48, 48))
    return _portraits[who]


def plate(r, who, name, title, col):
    r = pygame.Rect(r)
    panel(F.s, r)
    # 48 screen px = 24 canvas px, plus a 1px frame
    pygame.draw.rect(F.s, PANEL_EDGE, (r.x + 3, r.y + 3, 26, 26), 1)
    F.img(portrait(who), (r.x + 4, r.y + 4))
    x = r.x + 32
    text(F.s, name, (x, r.y), WHITE, INK)
    rib = pygame.Rect(x, r.y + 17, fw(title) + 6, 10)
    pygame.draw.rect(F.s, col, rib)
    pygame.draw.polygon(F.s, col, [(rib.right, rib.y), (rib.right + 4, rib.y), (rib.right, rib.bottom - 1)])
    text(F.s, title, (rib.x + 3, rib.y - 3), WHITE)


def prizes(r, left):
    r = pygame.Rect(r)
    panel(F.s, r, "PRIZES")
    for i in range(6):
        q = (r.x + 4 + i * 14, r.y + 13, 13, 18)
        if i < left:
            card_back(q)
        else:
            empty_slot(F.s, q)


def piles(r, deck, disc, disc_card):
    r = pygame.Rect(r)
    panel(F.s, r)
    d = pygame.Rect(r.x + 4, r.y + 17, 22, 31)   # 44x62 on screen: the card back's own size
    q = pygame.Rect(r.x + 32, r.y + 17, 22, 31)
    text(F.s, "Deck", (d.centerx, r.y + 2), (200, 200, 232), center=True)
    text(F.s, "Disc", (q.centerx, r.y + 2), (200, 200, 232), center=True)
    for i in (2, 1):
        pygame.draw.rect(F.s, INK, d.move(i, -i))
    F.img(load(os.path.join(A, "cardback.jpg")), d.topleft)
    text(F.s, str(deck), (d.centerx, d.bottom - 12), GOLD, INK, center=True)
    face(q, disc_card)
    text(F.s, str(disc), (q.centerx, q.bottom - 12), GOLD, INK, center=True)


def bench(r, cards):
    r = pygame.Rect(r)
    panel(F.s, r)
    for i in range(5):
        slot = pygame.Rect(r.x + 4 + i * 31, r.y + 12, 26, 36)
        c = cards[i] if i < len(cards) else None
        if c is None:
            empty_slot(F.s, slot)
            continue
        cd, hp, en = c
        face(slot, cd, energies=en)
        num_pill((slot.centerx, slot.y - 4), hp)
        M.green_bar(F.s, slot.x, slot.bottom + 1, slot.w, hp / cd.hp)


def buttons(x, y, sel, disabled=("Power",)):
    for i, b in enumerate(["Attack", "Power", "Retreat", "End turn"]):
        r = pygame.Rect(x, y + i * 18, 82, 16)
        on = i == sel
        s = F.s
        pygame.draw.rect(s, GOLD if on else PANEL_EDGE, r.inflate(-2, 0))
        pygame.draw.rect(s, GOLD if on else PANEL_EDGE, r.inflate(0, -2))
        pygame.draw.rect(s, (56, 64, 128) if on else PANEL, r.inflate(-2, -2))
        text(s, b, (r.x + 14, r.y - 1), (96, 96, 128) if b in disabled else WHITE)
        if on:
            cursor((r.x + 3, r.y + 3))


def board(sel=0, hand_sel=None, show_log=True, show_buttons=True):
    background()
    # opponent
    plate((2, 2, 88, 32), "tyler", "TYLER", "FIGHTING", (176, 40, 56))
    prizes((2, 37, 88, 34), 5)
    bench((94, 2, 163, 52), [(card("Machop"), 50, []), (card("Hitmonchan"), 70, ["Fighting"])])
    piles((260, 2, 58, 52), 42, 2, card("PlusPower"))
    oh = pygame.Rect(2, 74, 50, 13)
    panel(F.s, oh)
    for i in range(5):
        card_back((oh.x + 3 + i * 6, oh.y + 2, 7, 9))
    text(F.s, "5", (oh.right - 5, oh.y - 2), GOLD, right=True)
    # centre
    M.stadium_slot(F.s, (100, 104, 30, 40))
    oa = pygame.Rect(140, 84, 40, 55)
    face(oa, card("Machoke"), energies=["Fighting"] * 3)
    hp_box((oa.centerx, 70), 60, 80)
    ya = pygame.Rect(140, 142, 40, 55)
    face(ya, card("Charmeleon"), energies=["Fire", "Fire"], selected=hand_sel is None)
    hp_box((ya.x - 52, 172), 50, 80)
    M.turn_banner(F.s, 133, 3, "YOUR TURN")
    if show_buttons:
        buttons(236, 92, sel if hand_sel is None else -1)
    # you
    bench((94, 200, 163, 52), [(card("Charmander"), 50, ["Fire"]), (card("Vulpix"), 30, []), (card("Ponyta"), 40, [])])
    piles((260, 200, 58, 52), 38, 3, card("Potion"))
    prizes((2, 216, 88, 34), 6)
    hand = [card("Charmander"), card("Fire Energy"), card("Potion"), card("Bill"), card("PlusPower"), card("Fire Energy")]
    for i, c in enumerate(hand):
        up = 16 if i == hand_sel else 0
        face((98 + i * 21, 256 - up, 30, 42), c, selected=(i == hand_sel))
    if show_log:
        lg = pygame.Rect(2, 252, 92, 34)
        game_box(lg)
        text(F.s, "Machoke used", (lg.x + 5, lg.y + 2), INK)
        text(F.s, "Karate Chop!", (lg.x + 5, lg.y + 15), INK)
    plate((230, 254, 88, 32), "mark", "MARK", "YOU", (40, 80, 200))


def darken():
    """The GBC way to dim: every other pixel (on the 2x grid) goes dark."""
    F.flush()
    mask = pygame.Surface((W * Z, H * Z), pygame.SRCALPHA)
    for y in range(H):
        for x in range(y & 1, W, 2):
            mask.fill((0, 0, 0, 200), (x * Z, y * Z, Z, Z))
    F.out.blit(mask, (0, 0))


def attack():
    board()
    darken()
    c = card("Charmeleon")
    big = pygame.Rect(8, 22, 110, 152)
    face(big, c)
    p = pygame.Rect(124, 22, 192, 152)
    game_box(p)
    pygame.draw.rect(F.s, GAME_BLUE, (p.x, p.y, p.w, 16))
    text(F.s, "Choose an attack", (p.x + 6, p.y - 1), WHITE)
    rows = [("Slash", ["Colorless"] * 3, "30", True, "Machoke: 60 -> 30 HP"),
            ("Flamethrower", ["Fire", "Fire", "Colorless"], "50", False, "Needs 1 more Energy")]
    y = p.y + 22
    for i, (name, cost, dmg, ok, note) in enumerate(rows):
        r = pygame.Rect(p.x + 5, y, p.w - 10, 38)
        if i == 0:
            pygame.draw.rect(F.s, (215, 220, 255), r)
            cursor((r.x + 1, r.y + 3))
        ex = r.x + 11
        for e in cost:
            energy(e, (ex, r.y + 4), 10)
            ex += 11
        text(F.s, name, (ex + 3, r.y), INK if ok else (160, 160, 168))
        text(F.s, dmg, (r.right - 5, r.y), RED if ok else (200, 160, 160), right=True)
        text(F.s, note, (r.x + 11, r.y + 17), (64, 64, 80) if ok else RED)
        if ok:
            markers((r.right - 70, r.y + 29), 30, 80)
        y += 46
    text(F.s, "A: attack   B: back", (p.centerx, p.bottom - 18), GAME_BLUE, center=True)


def hand():
    board(hand_sel=2, show_log=False, show_buttons=False)
    big = pygame.Rect(238, 66, 66, 92)
    face(big, card("Potion"), selected=True)
    game_box((214, 162, 104, 34))
    text(F.s, "Potion", (221, 163), GAME_BLUE)
    text(F.s, "A:play B:back", (221, 177), INK)


def save(name, fn):
    global F
    F = Frame()
    fn()
    F.flush()
    pygame.image.save(F.out, os.path.join(M.OUT, name))


if __name__ == "__main__":
    save("assets_1_turn.png", board)
    save("assets_2_attack.png", attack)
    save("assets_3_hand.png", hand)
    print("saved to", M.OUT)
