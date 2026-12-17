"""Mock-up of a redesigned duel board: TCG Legacy's mirrored playmat layout, drawn as
a GBC game would (320x288 canvas, every pixel doubled; card art cut down to 4 colours).

    python tools/mockup_board.py      -> tools/mockups/*.png
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((640, 576))

from tcg.cards import CARDS, BY_NAME  # noqa: E402

OUT = os.path.join(ROOT, "tools", "mockups")
os.makedirs(OUT, exist_ok=True)
FONT = pygame.font.Font(os.path.join("assets", "pokemon-emerald.otf"), 16)

W, H = 320, 288
# GBC-style palette
INK = (8, 16, 32)
MAT0 = (16, 32, 72)
MAT1 = (24, 48, 104)
MAT2 = (48, 88, 160)
LINE = (88, 136, 208)
WHITE = (248, 248, 240)
PAPER = (232, 224, 200)
GOLD = (248, 200, 48)
RED = (216, 40, 40)
GREEN = (64, 192, 72)
YELLOW = (240, 208, 40)
GREY = (120, 128, 152)
BLUE_UI = (40, 80, 200)
LIGHT_UI = (136, 176, 248)
TYPE = {"Fire": (232, 88, 40), "Fighting": (176, 104, 48), "Water": (56, 136, 232), "Grass": (64, 168, 72),
        "Lightning": (240, 200, 32), "Psychic": (160, 80, 192), "Colorless": (200, 200, 200)}


def card(name):
    return CARDS[BY_NAME[name]]


# ------------------------------------------------------------------ pixel art helpers
def quantize(surf, k=4, iters=8):
    """Reduce a small surface to k colours (one GBC palette)."""
    a = pygame.surfarray.array3d(surf).astype(np.float32)
    px = a.reshape(-1, 3)
    lum = px @ np.array([0.3, 0.59, 0.11])
    cent = np.stack([px[np.argsort(lum)[int(q * (len(px) - 1))]] for q in np.linspace(0.05, 0.95, k)])
    for _ in range(iters):
        lab = ((px[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (lab == j).any():
                cent[j] = px[lab == j].mean(0)
    # snap to 15-bit colour like the GBC
    cent = (np.round(cent / 8) * 8).clip(0, 248)
    out = cent[lab].reshape(a.shape).astype(np.uint8)
    return pygame.surfarray.make_surface(out)


_art = {}


def art(c, size):
    """The card's illustration window, cut to `size` and 4 colours."""
    key = (c.img, size)
    if key not in _art:
        raw = pygame.image.load(c.img).convert()
        rw, rh = raw.get_size()
        box = pygame.Rect(int(rw * 0.095), int(rh * 0.11), int(rw * 0.81), int(rh * 0.355))
        # crop to the target aspect
        tw, th = size
        if box.w / box.h > tw / th:
            nw = int(box.h * tw / th)
            box.x += (box.w - nw) // 2
            box.w = nw
        else:
            nh = int(box.w * th / tw)
            box.y += (box.h - nh) // 2
            box.h = nh
        small = pygame.transform.smoothscale(raw.subsurface(box), size)
        _art[key] = quantize(small)
    return _art[key]


def text(s, txt, pos, col=WHITE, shadow=None, right=False, center=False):
    img = FONT.render(txt, False, col)
    x, y = pos
    if right:
        x -= img.get_width()
    if center:
        x -= img.get_width() // 2
    if shadow:
        s.blit(FONT.render(txt, False, shadow), (x + 1, y + 1))
    s.blit(img, (x, y))
    return img.get_width()


def frame(s, r, fill, border=INK, light=None):
    r = pygame.Rect(r)
    pygame.draw.rect(s, border, r)
    pygame.draw.rect(s, fill, r.inflate(-2, -2))
    if light:
        pygame.draw.line(s, light, (r.x + 1, r.y + 1), (r.right - 2, r.y + 1))
        pygame.draw.line(s, light, (r.x + 1, r.y + 1), (r.x + 1, r.bottom - 2))


def gb_box(s, r):
    """The author's dialogue box, in canvas pixels: white, blue frame, light inner line."""
    r = pygame.Rect(r)
    pygame.draw.rect(s, BLUE_UI, r)
    pygame.draw.rect(s, LIGHT_UI, r.inflate(-4, -4))
    pygame.draw.rect(s, WHITE, r.inflate(-6, -6))


def energy(s, typ, pos, d=9):
    x, y = pos
    col = TYPE.get(typ, GREY)
    pygame.draw.rect(s, INK, (x + 1, y, d - 2, d))
    pygame.draw.rect(s, INK, (x, y + 1, d, d - 2))
    pygame.draw.rect(s, col, (x + 1, y + 1, d - 2, d - 2))
    pygame.draw.rect(s, WHITE, (x + 2, y + 2, 2, 2))


def card_back(s, r):
    r = pygame.Rect(r)
    frame(s, r, (40, 72, 176), light=(88, 120, 224))
    cx, cy = r.center
    rad = max(2, min(r.w, r.h) // 4)
    pygame.draw.circle(s, INK, (cx, cy), rad + 1)
    pygame.draw.circle(s, WHITE, (cx, cy), rad)
    pygame.draw.rect(s, RED, (cx - rad, cy - rad, rad * 2 + 1, rad))
    pygame.draw.circle(s, INK, (cx, cy), max(1, rad // 3))


def mini_card(s, r, c, selected=False, damage=0, energies=()):
    """A card on the mat: type-coloured frame, 4-colour art, two 'text' bars."""
    r = pygame.Rect(r)
    col = TYPE.get(c.type, GREY) if c.kind == "pokemon" else PAPER
    frame(s, r, col)
    inner = r.inflate(-4, -4)
    art_h = int(inner.h * 0.58)
    s.blit(art(c, (inner.w, art_h)), inner.topleft)
    pygame.draw.rect(s, INK, (inner.x, inner.y, inner.w, art_h), 1)
    pygame.draw.rect(s, PAPER, (inner.x, inner.y + art_h, inner.w, inner.h - art_h))
    by = inner.y + art_h + 3
    while by + 2 < inner.bottom - 1:
        pygame.draw.line(s, (176, 160, 128), (inner.x + 2, by), (inner.right - 3, by))
        by += 4
    if selected:
        pygame.draw.rect(s, GOLD, r.inflate(4, 4), 2)
    if damage:
        badge = pygame.Rect(0, 0, FONT.size(str(damage))[0] + 6, 11)
        badge.topright = (r.right + 2, r.y - 3)
        pygame.draw.rect(s, INK, badge)
        pygame.draw.rect(s, RED, badge.inflate(-2, -2))
        text(s, str(damage), (badge.x + 3, badge.y - 1), WHITE)
    for i, e in enumerate(energies):
        energy(s, e, (r.x + 1 + i * 7, r.bottom - 4), 7)


def empty_slot(s, r):
    r = pygame.Rect(r)
    for x in range(r.x, r.right, 4):
        s.set_at((x, r.y), LINE)
        s.set_at((x, r.bottom - 1), LINE)
    for y in range(r.y, r.bottom, 4):
        s.set_at((r.x, y), LINE)
        s.set_at((r.right - 1, y), LINE)


def hp_bar(s, pos, w, hp, maxhp):
    x, y = pos
    pygame.draw.rect(s, INK, (x, y, w, 6))
    pygame.draw.rect(s, (48, 48, 64), (x + 1, y + 1, w - 2, 4))
    frac = hp / maxhp
    col = GREEN if frac > 0.5 else (YELLOW if frac > 0.2 else RED)
    pygame.draw.rect(s, col, (x + 1, y + 1, int((w - 2) * frac), 4))
    pygame.draw.line(s, WHITE, (x + 1, y + 1), (x + int((w - 2) * frac), y + 1))


def pile(s, r, n, label, face=None):
    r = pygame.Rect(r)
    for i in (2, 1):
        pygame.draw.rect(s, INK, r.move(i, i))
    if face:
        mini_card(s, r, face)
    else:
        card_back(s, r)
    text(s, label, (r.centerx, r.bottom + 3), WHITE, INK, center=True)
    text(s, str(n), (r.centerx, r.bottom + 12), GOLD, INK, center=True)


def prizes(s, x, y, left):
    for i in range(6):
        cx, cy = x + (i % 2) * 17, y + (i // 2) * 21
        if i < left:
            card_back(s, (cx, cy, 15, 19))
        else:
            empty_slot(s, (cx, cy, 15, 19))


# ------------------------------------------------------------------ TCG Legacy layout, GBC style
OPP_MAT = ((112, 24, 40), (144, 40, 56))
YOU_MAT = ((24, 40, 112), (40, 64, 152))
PANEL = (16, 16, 40)
PANEL_EDGE = (96, 96, 152)


def portraits():
    import characters
    import map_npcs
    t = map_npcs.Tyler().portrait
    tyler = quantize(pygame.transform.smoothscale(t, (20, 20)), k=6)
    pc = characters.load_sprites_from_sheet(characters.spritesheet_tcg2, 0)[1]
    mark = pygame.transform.scale(pc, (pc.get_width() // 4, pc.get_height() // 4))
    return tyler, mark


def panel(s, r, title=None, count=None):
    """Legacy's dark rounded panel, with pixel-cut corners."""
    r = pygame.Rect(r)
    pygame.draw.rect(s, PANEL_EDGE, r.inflate(-2, 0))
    pygame.draw.rect(s, PANEL_EDGE, r.inflate(0, -2))
    pygame.draw.rect(s, PANEL, r.inflate(-2, -2))
    if title:
        text(s, title, (r.x + 4, r.y - 1), (200, 200, 232))
    if count is not None:
        tag = "x%d" % count
        w = FONT.size(tag)[0] + 6
        pill = pygame.Rect(r.right - w - 3, r.y + 2, w, 10)
        pygame.draw.rect(s, INK, pill)
        text(s, tag, (pill.x + 3, pill.y - 3), GOLD)


def hp_pill(s, center, hp, maxhp, short=False):
    t = ("%d" % hp) if short else ("%d/%d HP" % (hp, maxhp))
    w = FONT.size(t)[0] + 8
    r = pygame.Rect(0, 0, w, 11)
    r.center = center
    pygame.draw.rect(s, INK, r.inflate(-2, 0))
    pygame.draw.rect(s, INK, r.inflate(0, -2))
    pygame.draw.rect(s, (40, 40, 64), r.inflate(-2, -2))
    text(s, t, (r.x + 4, r.y - 3), WHITE)


def green_bar(s, x, y, w, frac):
    pygame.draw.rect(s, INK, (x, y, w, 3))
    col = GREEN if frac > 0.5 else (YELLOW if frac > 0.2 else RED)
    pygame.draw.rect(s, col, (x, y + 1, max(1, int(w * frac)), 1))


def mat2(s):
    for y in range(H):
        a, b = OPP_MAT if y < 138 else YOU_MAT
        for x in range(W):
            s.set_at((x, y), b if (x + y) % 4 == 0 and (y // 2) % 2 == 0 else a)
    # the gold centre circle of the field
    pygame.draw.ellipse(s, (176, 128, 24), (6, 112, 308, 52), 1)
    pygame.draw.ellipse(s, GOLD, (8, 113, 304, 50), 1)
    pygame.draw.line(s, GOLD, (0, 138), (W, 138))


def prizes_panel(s, r, left):
    r = pygame.Rect(r)
    panel(s, r, "PRIZES")
    for i in range(left):
        x = r.x + 5 + (i % 3) * 16
        y = r.y + 13 + (i // 3) * 13
        card_back(s, (x, y, 14, 18))


def piles_panel(s, r, deck, disc, disc_card):
    r = pygame.Rect(r)
    panel(s, r)
    text(s, "Deck", (r.x + 4, r.y - 1), (200, 200, 232))
    text(s, "Disc", (r.x + 32, r.y - 1), (200, 200, 232))
    d = pygame.Rect(r.x + 5, r.y + 13, 22, 28)
    for i in (2, 1):
        pygame.draw.rect(s, INK, d.move(i, -i))
    card_back(s, d)
    text(s, str(deck), (d.centerx, d.bottom - 12), GOLD, INK, center=True)
    q = pygame.Rect(r.x + 33, r.y + 13, 22, 28)
    if disc_card:
        mini_card(s, q, disc_card)
    else:
        empty_slot(s, q)
    text(s, str(disc), (q.centerx, q.bottom - 12), GOLD, INK, center=True)


def bench_panel(s, r, cards):
    r = pygame.Rect(r)
    panel(s, r)
    for i in range(5):
        x = r.x + 6 + i * 36
        slot = pygame.Rect(x, r.y + 11, 26, 31)
        c = cards[i] if i < len(cards) else None
        if c is None:
            empty_slot(s, slot)
            continue
        card_, hp, en = c
        mini_card(s, slot, card_, energies=en)
        hp_pill(s, (slot.centerx, slot.y - 4), hp, card_.hp, short=True)
        green_bar(s, slot.x, slot.bottom + 1, slot.w, hp / card_.hp)


def plate(s, r, face, name, title, col):
    r = pygame.Rect(r)
    panel(s, r)
    pygame.draw.circle(s, INK, (r.x + 12, r.centery), 11)
    pygame.draw.circle(s, WHITE, (r.x + 12, r.centery), 10)
    s.blit(face, face.get_rect(center=(r.x + 12, r.centery)))
    text(s, name, (r.x + 26, r.y - 1), WHITE, INK)
    rib = pygame.Rect(r.x + 26, r.y + 13, FONT.size(title)[0] + 6, 9)
    pygame.draw.rect(s, col, rib)
    pygame.draw.polygon(s, col, [(rib.right, rib.y), (rib.right + 4, rib.y), (rib.right, rib.bottom)])
    text(s, title, (rib.x + 3, rib.y - 4), WHITE)


def turn_banner(s, y, n, msg):
    pygame.draw.rect(s, INK, (0, y, 88, 15))
    pygame.draw.rect(s, GOLD, (0, y + 1, 24, 13))
    text(s, "T%d" % n, (12, y - 1), INK, center=True)
    pygame.draw.rect(s, (40, 80, 200), (24, y + 1, 58, 13))
    pygame.draw.polygon(s, (40, 80, 200), [(82, y + 1), (88, y + 7), (82, y + 13)])
    text(s, msg, (54, y - 1), WHITE, center=True)


def action_buttons(s, x, y, sel, disabled=()):
    for i, b in enumerate(["Attack", "Power", "Retreat", "End turn"]):
        r = pygame.Rect(x, y + i * 18, 82, 16)
        on = i == sel
        pygame.draw.rect(s, GOLD if on else PANEL_EDGE, r.inflate(-2, 0))
        pygame.draw.rect(s, GOLD if on else PANEL_EDGE, r.inflate(0, -2))
        pygame.draw.rect(s, (56, 64, 128) if on else PANEL, r.inflate(-2, -2))
        col = (96, 96, 128) if b in disabled else WHITE
        text(s, b, (r.x + 14, r.y - 1), col)
        if on:
            pygame.draw.polygon(s, GOLD, [(r.x + 4, r.y + 4), (r.x + 4, r.y + 12), (r.x + 8, r.y + 8)])


def stadium_slot(s, r):
    r = pygame.Rect(r)
    empty_slot(s, r)
    tag = pygame.Rect(0, 0, 44, 10)
    tag.midtop = (r.centerx, r.y - 5)
    pygame.draw.rect(s, PANEL, tag)
    pygame.draw.rect(s, PANEL_EDGE, tag, 1)
    text(s, "STADIUM", (tag.centerx, tag.y - 3), (200, 200, 232), center=True)


def legacy_board(s, sel=0, hand_sel=None, show_log=True, buttons=True):
    tyler, mark = portraits()
    mat2(s)
    # opponent
    plate(s, (2, 2, 96, 24), tyler, "TYLER", "FIGHTING", (176, 40, 56))
    oh = pygame.Rect(136, 2, 48, 13)
    panel(s, oh)
    for i in range(5):
        card_back(s, (oh.x + 4 + i * 6, oh.y + 2, 8, 9))
    text(s, "5", (oh.right - 5, oh.y - 2), GOLD, right=True)
    prizes_panel(s, (2, 32, 58, 46), 5)
    bench_panel(s, (66, 32, 186, 48), [(card("Machop"), 50, []), (card("Hitmonchan"), 70, ["Fighting"])])
    piles_panel(s, (258, 32, 60, 46), 42, 2, card("PlusPower"))
    # centre
    stadium_slot(s, (98, 108, 30, 40))
    oa = pygame.Rect(140, 86, 40, 50)
    mini_card(s, oa, card("Machoke"), energies=["Fighting"] * 3)
    hp_pill(s, (oa.centerx, oa.y - 5), 60, 80)
    ya = pygame.Rect(140, 141, 40, 50)
    mini_card(s, ya, card("Charmeleon"), energies=["Fire", "Fire"], selected=hand_sel is None)
    hp_pill(s, (ya.x - 30, ya.y + 14), 50, 80)
    turn_banner(s, 131, 3, "YOUR TURN")
    if buttons:
        action_buttons(s, 236, 96, sel if hand_sel is None else -1, disabled=("Power",))
    # you
    prizes_panel(s, (2, 198, 58, 46), 6)
    bench_panel(s, (66, 198, 186, 48), [(card("Charmander"), 50, ["Fire"]), (card("Vulpix"), 30, []), (card("Ponyta"), 40, [])])
    piles_panel(s, (258, 198, 60, 46), 38, 3, card("Potion"))
    # hand, fanned at the bottom
    hand = [card("Charmander"), card("Fire Energy"), card("Potion"), card("Bill"), card("PlusPower"), card("Fire Energy")]
    for i, c in enumerate(hand):
        x = 104 + i * 20
        up = 16 if i == hand_sel else 0
        mini_card(s, (x, 254 - up, 26, 36), c, selected=(i == hand_sel))
    if show_log:
        lg = pygame.Rect(2, 248, 98, 38)
        panel(s, lg)
        text(s, "TYLER", (lg.x + 4, lg.y - 1), (248, 144, 120))
        text(s, "Machoke used", (lg.x + 4, lg.y + 11), WHITE)
        text(s, "Karate Chop!", (lg.x + 4, lg.y + 23), WHITE)
    plate(s, (230, 262, 88, 24), mark, "MARK", "YOU", (40, 80, 200))


def darken(s, y0=0, f=3):
    for y in range(y0, H):
        for x in range(y & 1, W, 2):
            r, g, b, _ = s.get_at((x, y))
            s.set_at((x, y), (r // f, g // f, b // f))


def legacy_attack(s):
    legacy_board(s, sel=0)
    darken(s)
    c = card("Charmeleon")
    big = pygame.Rect(10, 24, 108, 148)
    frame(s, big, TYPE["Fire"], light=(248, 160, 96))
    inner = big.inflate(-6, -6)
    text(s, c.name, (inner.x + 2, inner.y - 1), INK)
    text(s, "80", (inner.right - 12, inner.y - 1), RED, right=True)
    energy(s, "Fire", (inner.right - 10, inner.y + 3))
    a = pygame.Rect(inner.x, inner.y + 15, inner.w, 60)
    s.blit(art(c, a.size), a.topleft)
    pygame.draw.rect(s, INK, a, 1)
    pygame.draw.rect(s, PAPER, (inner.x, a.bottom + 2, inner.w, inner.bottom - a.bottom - 2))
    text(s, "Stage 1", (inner.x + 3, a.bottom + 2), (96, 80, 64))
    text(s, "Weak", (inner.x + 3, inner.bottom - 27), INK)
    energy(s, "Water", (inner.x + 34, inner.bottom - 23))
    text(s, "Retreat", (inner.x + 3, inner.bottom - 15), INK)
    energy(s, "Colorless", (inner.x + 48, inner.bottom - 11))
    p = pygame.Rect(124, 24, 192, 148)
    panel(s, p)
    pygame.draw.rect(s, GOLD, (p.x + 1, p.y + 1, p.w - 2, 13))
    text(s, "Choose an attack", (p.x + 6, p.y - 1), INK)
    rows = [("Slash", ["Colorless"] * 3, "30", True, "Machoke: 60 -> 30 HP"),
            ("Flamethrower", ["Fire", "Fire", "Colorless"], "50", False, "Needs 1 more Energy")]
    y = p.y + 20
    for i, (name, cost, dmg, ok, note) in enumerate(rows):
        r = pygame.Rect(p.x + 4, y, p.w - 8, 38)
        pygame.draw.rect(s, (56, 64, 128) if i == 0 else (24, 24, 56), r)
        if i == 0:
            pygame.draw.rect(s, GOLD, r, 1)
            pygame.draw.polygon(s, GOLD, [(r.x + 3, r.y + 5), (r.x + 3, r.y + 13), (r.x + 7, r.y + 9)])
        ex = r.x + 11
        for e in cost:
            energy(s, e, (ex, r.y + 5))
            ex += 10
        text(s, name, (ex + 3, r.y), WHITE if ok else (120, 120, 150))
        text(s, dmg, (r.right - 5, r.y), GOLD if ok else (120, 120, 150), right=True)
        text(s, note, (r.x + 11, r.y + 17), (168, 200, 248) if ok else (248, 120, 120))
        y += 44
    text(s, "A: attack   B: back", (p.centerx, p.bottom - 17), (200, 200, 232), center=True)


def legacy_hand(s):
    legacy_board(s, hand_sel=2, buttons=False)
    gb_box(s, (196, 90, 122, 100))
    text(s, "Potion", (204, 92), BLUE_UI)
    text(s, "Trainer", (312, 92), GREY, right=True)
    for i, line in enumerate(["Remove up to 2", "damage counters", "from 1 of your", "Pokemon.", "", "A: play  B: back"]):
        text(s, line, (204, 108 + i * 13), INK if i < 4 else BLUE_UI)


def save(name, fn):
    s = pygame.Surface((W, H))
    fn(s)
    big = pygame.transform.scale(s, (W * 2, H * 2))
    pygame.image.save(big, os.path.join(OUT, name))


if __name__ == "__main__":
    save("legacy_gbc_1_turn.png", legacy_board)
    save("legacy_gbc_2_attack.png", legacy_attack)
    save("legacy_gbc_3_hand.png", legacy_hand)
    print("saved to", OUT)
