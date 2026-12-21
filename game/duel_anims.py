"""Short board animations for duel events: a Knock Out, a Prize card taken, an evolution,
Energy attached, a Trainer played, a Pokemon put on the Bench and a retreat.

Each one is a dict in Context.anims with its kind, start time and length (ms) plus its own
data. draw() paints them over the board; slide_offsets() tells draw_board how far an Active
card still has to travel while it comes in from the Bench. Positions are screen pixels unless
the name says board units. Everything snaps to the 2x2 board grid so it stays pixel art.
"""
import math
import os
from functools import lru_cache

import pygame

import board_gbc as B

# where things sit on the board (screen pixels)
# the 16:9 board (duel.py's layout, board units 512 x 288)
OPP_BENCH = (96, 12, 146, 112)
YOU_BENCH = (270, 136, 146, 112)
OPP_PILES = (420, 2, 90, 70)
YOU_PILES = (420, 170, 90, 70)
HAND = {0: B.P(256, 280), 1: B.P(46, 42)}
BENCH_Y = {0: YOU_BENCH[1], 1: OPP_BENCH[1]}


def bench_slot(side, i):
    """Center of bench slot i (screen), matching board_gbc.bench."""
    r = B.bench_slot_rect(YOU_BENCH if side == 0 else OPP_BENCH, min(i, 4))
    return B.P(r.centerx, r.centery)


PRIZES = {0: B.P(46, 189), 1: B.P(46, 91)}
DISCARD = {0: B.P(*B.pile_rects(YOU_PILES)[1].center), 1: B.P(*B.pile_rects(OPP_PILES)[1].center)}


def ease_out(f):
    return 1 - (1 - f) ** 3


def smooth(f):
    return f * f * (3 - 2 * f)


def progress(a, now):
    return max(0.0, min(1.0, (now - a["t0"]) / a["dur"]))


def snap(v):
    return int(v) // 2 * 2


def lerp(a, b, f):
    return a + (b - a) * f


def arc(p0, p1, f, lift):
    return lerp(p0[0], p1[0], f), lerp(p0[1], p1[1], f) - math.sin(f * math.pi) * lift


def card_img(card, w, h):
    base = B.picture(card.img, (120, 168))
    return pygame.transform.smoothscale(base, (max(2, snap(w)), max(2, snap(h))))


def back_img(w, h):
    base = B.picture(os.path.join(B.A, "cardback.png"), (60, 84))
    return pygame.transform.smoothscale(base, (max(2, snap(w)), max(2, snap(h))))


def blit_center(s, img, center):
    s.blit(img, (snap(center[0] - img.get_width() / 2), snap(center[1] - img.get_height() / 2)))


def overlay(s, rect, col, alpha):
    if alpha <= 0:
        return
    o = pygame.Surface(rect.size, pygame.SRCALPHA)
    o.fill(col + (int(max(0, min(255, alpha))),))
    s.blit(o, rect.topleft)


def star(s, x, y, size, col):
    """A 4-point pixel twinkle: a plus with a bright middle."""
    x, y, size = snap(x), snap(y), max(2, snap(size))
    pygame.draw.rect(s, col, (x - size, y - 2, size * 2 + 2, 4))
    pygame.draw.rect(s, col, (x - 2, y - size, 4, size * 2 + 2))
    pygame.draw.rect(s, B.WHITE, (x - 2, y - 2, 4, 4))


def burst(s, center, f, n=8, radius=48, col=B.GOLD, turn=0.0):
    cx, cy = center
    r = radius * ease_out(f)
    size = 6 * (1 - f)
    if size < 2:
        return
    for i in range(n):
        ang = turn + i * 2 * math.pi / n
        star(s, cx + math.cos(ang) * r, cy + math.sin(ang) * r, size, col)


def shine(s, rect, f):
    """A pale band sweeping across a card, left to right."""
    if not 0 < f < 1:
        return
    band = pygame.Surface(rect.size, pygame.SRCALPHA)
    w, h = rect.size
    x = lerp(-w * 0.6, w * 1.2, f)
    pygame.draw.polygon(band, (255, 255, 255, 110), [(x, 0), (x + w * 0.25, 0), (x + w * 0.25 - h * 0.35, h), (x - h * 0.35, h)])
    s.blit(band, rect.topleft)


def label(s, txt, center, col=B.GOLD):
    img = B.FONT.render(txt, False, col)
    sh = B.FONT.render(txt, False, B.INK)
    x, y = snap(center[0] - img.get_width() / 2), snap(center[1] - img.get_height() / 2)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
        s.blit(sh, (x + dx, y + dy))
    s.blit(img, (x, y))


# ---------------------------------------------------------------- the animations
def draw_ko(s, a, f, now):
    r = a["rect"]
    if f < 0.4:
        # blinking hit: white, red, white...
        if ((now - a["t0"]) // 70) % 2 == 0:
            overlay(s, r, (255, 255, 255), 200)
        else:
            overlay(s, r, (220, 40, 40), 120)
        return
    g = (f - 0.4) / 0.6
    # the card goes dark from the top down
    h = snap(r.h * ease_out(min(1, g * 1.6)))
    overlay(s, pygame.Rect(r.x, r.y, r.w, h), B.INK, 200)
    burst(s, r.center, g, 8, 56, B.GOLD)
    burst(s, r.center, min(1, g * 1.3), 4, 30, B.WHITE, math.pi / 4)
    # below the middle, so the damage number floating up stays readable
    label(s, "KO!", (r.centerx, r.centery + 26 - 8 * g))


def draw_fly(s, a, f, now):
    """A card going from one place to another: a Prize to the hand, a Basic to the Bench."""
    w, h = a.get("size", (28, 40))
    x, y = arc(a["start"], a["end"], ease_out(f) if a.get("ease") else smooth(f), a.get("lift", 40))
    card = a.get("card")
    if a.get("flip") and card is not None:
        # face down until the last quarter, then it turns over
        if f < 0.75:
            img = back_img(w, h)
        elif f < 0.875:
            img = back_img(w * (1 - (f - 0.75) / 0.125), h)
        else:
            img = card_img(card, w * (f - 0.875) / 0.125, h)
    elif card is not None:
        img = card_img(card, w, h)
    else:
        img = back_img(w, h)
    # a short trail of twinkles behind it
    for k in (0.08, 0.16):
        if f - k > 0:
            tx, ty = arc(a["start"], a["end"], smooth(f - k), a.get("lift", 40))
            star(s, tx, ty, 4 * (1 - k * 4), B.GOLD)
    blit_center(s, img, (x, y))
    if f > 0.85 and a.get("land", True):
        burst(s, a["end"], (f - 0.85) / 0.15, 6, 28, B.WHITE)


ENERGY_COL = {"Fire": (255, 112, 48), "Water": (72, 152, 255), "Grass": (96, 208, 72), "Lightning": (255, 216, 40),
              "Psychic": (200, 96, 232), "Fighting": (224, 128, 64), "Darkness": (120, 96, 160),
              "Metal": (176, 184, 200), "Colorless": (240, 240, 232)}


_ORBS = {}
_ORB_STEPS = 24


def orb(typ, r, spin=0.0):
    """The Energy's own symbol (the PNG from assets/title) wrapped round a lit sphere that turns: a little 3D ball
    of that Energy, with a halo of its colour (user, 2026-12-16)."""
    step = int(round(spin / (2 * math.pi) * _ORB_STEPS)) % _ORB_STEPS
    key = (typ, r, step)
    img = _ORBS.get(key)
    if img is not None:
        return img
    import numpy as np
    import tcg_ui as U
    col = ENERGY_COL.get(typ, B.GOLD)
    tex_s = U.energy_icon(typ, 64)
    tex = pygame.surfarray.array3d(tex_s).astype(np.float32)          # (x, y, rgb)
    talpha = pygame.surfarray.array_alpha(tex_s).astype(np.float32) / 255.0
    tw, th = tex.shape[0], tex.shape[1]
    size = r * 2 + 1
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xs.T - r) / r                                               # (x, y) order, like surfarray
    ny = (ys.T - r) / r
    d2 = nx * nx + ny * ny
    inside = d2 <= 1.0
    nz = np.sqrt(np.clip(1.0 - d2, 0, 1))
    lon = np.arctan2(nx, nz) + step * 2 * math.pi / _ORB_STEPS
    lon = (lon + math.pi) % (2 * math.pi) - math.pi                   # -pi..pi, 0 = facing us
    u = 0.5 + lon / (math.pi * 0.9)                                   # the symbol wraps a bit over half the ball
    v = 0.5 + np.arcsin(np.clip(ny, -1, 1)) / (math.pi * 0.9)
    on_tex = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    ui = np.clip((u * tw).astype(np.int32), 0, tw - 1)
    vi = np.clip((v * th).astype(np.int32), 0, th - 1)
    base = np.empty((size, size, 3), np.float32)
    base[:] = np.array(col, np.float32) * 0.8
    a = np.where(on_tex, talpha[ui, vi], 0.0)[..., None]
    base = base * (1 - a) + tex[ui, vi] * a
    lx, ly, lz = -0.45, -0.55, 0.70                                   # light from the top left
    lam = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
    shade = 0.30 + 0.85 * lam
    spec = np.clip(nx * lx + ny * ly + nz * lz, 0, 1) ** 24 * 230
    rim = (1 - nz) ** 3 * 0.6                                          # a glow of its colour round the edge
    out = base * shade[..., None] + spec[..., None] + np.array(col, np.float32) * rim[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)
    ball = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.surfarray.blit_array(ball, out)
    al = pygame.surfarray.pixels_alpha(ball)
    al[...] = np.where(inside, 255, 0).astype(np.uint8)
    del al
    img = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
    c = r * 2
    for k in range(r * 2, r, -2):                                     # the halo
        pygame.draw.circle(img, col + (int(80 * (1 - (k - r) / float(r)) ** 2),), (c, c), k)
    img.blit(ball, (c - r, c - r))
    _ORBS[key] = img
    return img


def draw_energy(s, a, f, now):
    """The Energy rises out of the hand and grows, flies over with a trail of its colour, sinks into the Pokemon
    and the card glows in rings of that colour (user, 2026-12-16: slow enough to enjoy)."""
    end, start = a["end"], a["start"]
    col = ENERGY_COL.get(a["typ"], B.GOLD)
    if f < 0.18:                                   # it rises from the hand and grows, spinning
        g = f / 0.18
        x, y = start[0], start[1] - 40 * ease_out(g)
        r = 6 + int(16 * ease_out(g))
        blit_center(s, orb(a["typ"], r, now / 150.0), (x, y))
        return
    if f < 0.62:                                   # the flight: an arc, a trail of sparks in its colour
        g = smooth((f - 0.18) / 0.44)
        p0 = (start[0], start[1] - 40)
        for k in range(6, 0, -1):                  # the trail
            gx, gy = arc(p0, end, max(0.0, g - k * 0.035), 90)
            pygame.draw.circle(s, col, (snap(gx), snap(gy)), max(2, 9 - k))
        x, y = arc(p0, end, g, 90)
        pulse = int(2 * math.sin(now / 50.0))
        blit_center(s, orb(a["typ"], 22 + pulse, now / 150.0), (x, y))
        star(s, x + 16 * math.cos(now / 60.0), y + 16 * math.sin(now / 60.0), 3, B.WHITE)
        return
    g = (f - 0.62) / 0.38                          # it lands: sinks in, the card lights up, rings open
    if g < 0.25:
        blit_center(s, orb(a["typ"], max(3, int(22 * (1 - g / 0.25))), now / 150.0), end)
    if a.get("rect") is not None:
        overlay(s, a["rect"], col, 150 * (1 - g))
    for k in range(3):
        gk = g - k * 0.15
        if 0 < gk < 1:
            rad = snap(10 + 60 * ease_out(gk))
            pygame.draw.circle(s, col, end, rad, max(2, int(6 * (1 - gk))))
    burst(s, end, g, 10, 60, col, turn=g)
    if g < 0.85:
        label(s, "+1 ENERGY", (end[0], end[1] - 30 - 30 * ease_out(g)), col)


def draw_evolve(s, a, f, now):
    r = a["rect"]
    # faster and faster: old card and new card swap places, each time quicker
    n = int(f * f * 16)
    if f < 0.88:
        if n % 2:
            s.blit(card_img(a["card"], r.w, r.h), r.topleft)
            overlay(s, r, (255, 255, 255), 60)
        else:
            overlay(s, r, (255, 255, 255), 150)
    else:
        g = (f - 0.88) / 0.12
        s.blit(card_img(a["card"], r.w, r.h), r.topleft)
        overlay(s, r, (255, 255, 255), 255 * (1 - g))
        burst(s, r.center, g, 10, 70, B.GOLD)
    # rising twinkles around the card
    for i in range(6):
        ph = (f * 1.8 + i / 6) % 1
        x = r.x - 6 + (i * 37) % (r.w + 12)
        y = r.bottom - ph * (r.h + 20)
        star(s, x, y, 4 * (1 - ph) + 2, B.GOLD if i % 2 else B.WHITE)


def draw_trainer(s, a, f, now):
    """Your Trainer: up from the hand, shown for a moment, then into the discard pile."""
    card, mine = a["card"], a["side"] == 0
    big = (160, 224)
    center = B.P(160, 112)
    if f < 0.3:
        g = ease_out(f / 0.3)
        x, y = lerp(HAND[a["side"]][0], center[0], g), lerp(HAND[a["side"]][1], center[1], g)
        w, h = lerp(56, big[0], g), lerp(78, big[1], g)
        blit_center(s, card_img(card, w, h), (x, y))
    elif f < 0.72:
        g = (f - 0.3) / 0.42
        img = card_img(card, *big)
        r = img.get_rect(center=center)
        pygame.draw.rect(s, B.INK, r.inflate(8, 8))
        pygame.draw.rect(s, B.GOLD if mine else B.PANEL_EDGE, r.inflate(4, 4))
        s.blit(img, r.topleft)
        shine(s, r, g * 1.2)
        if g < 0.3:
            burst(s, center, g / 0.3, 8, 130, B.WHITE)
    else:
        g = smooth((f - 0.72) / 0.28)
        x, y = lerp(center[0], DISCARD[a["side"]][0], g), lerp(center[1], DISCARD[a["side"]][1], g)
        w, h = lerp(big[0], 30, g), lerp(big[1], 42, g)
        blit_center(s, card_img(card, w, h), (x, y))


def draw_retreat(s, a, f, now):
    # dust under the card as it settles
    if f < 0.6:
        return
    g = (f - 0.6) / 0.4
    r = a["rect"]
    for i, dx in enumerate((-1, 1)):
        for k in range(3):
            x = r.centerx + dx * (r.w / 2 - 4 + k * 10 * ease_out(g))
            y = r.bottom - 4 - k * 4 * g
            size = snap(8 * (1 - g)) or 0
            if size:
                pygame.draw.rect(s, (200, 200, 216), (snap(x) - size // 2, snap(y) - size // 2, size, size))


DRAW = {"ko": draw_ko, "fly": draw_fly, "energy": draw_energy, "evolve": draw_evolve,
        "trainer": draw_trainer, "retreat": draw_retreat}


def draw_retreat_pay(s, a, f, now):
    """A loose Energy card lifts from the Active and shrinks into its owner's discard."""
    w, h = a["size"]
    x, y = arc(a["start"], a["end"], smooth(f), a["lift"])
    color = ENERGY_COL.get(a["typ"], B.GOLD)
    for i in range(1, 6):
        k = f - i * .035
        if k > 0:
            xx, yy = arc(a["start"], a["end"], smooth(k), a["lift"])
            star(s, xx, yy, max(2, 8 - i), color)
    zoom = 1 + .30 * math.sin(math.pi * f) - .63 * f ** 2
    img = card_img(a["card"], w * zoom, h * zoom)
    focus = img.get_rect(center=(round(x), round(y))).inflate(6, 6)
    pygame.draw.rect(s, color, focus, 2, border_radius=5)
    blit_center(s, img, (x, y))
    if f > .84:
        burst(s, a["end"], (f - .84) / .16, 6, 24, color)


DRAW["retreat_pay"] = draw_retreat_pay


# Native 9x9 board glyphs. Shape and palette both distinguish the equipment.
BERRY = (".444..4..", "44...44..", "...444...", "..12221..", ".1233321.",
         ".1233221.", ".1222221.", "..12221..", "...111...")
TOOL_ART = {
    "goldBerry": ("#e99c32", "#ffe795", BERRY),
    "berry": ("#e05265", "#ffc1b7", BERRY),
    "miracleBerry": ("#a174e9", "#edd2ff", (".444..4..", "44...44..", "...444...", "..12221..",
                   ".1223221.", ".1233321.", ".1223221.", "..12221..", "...111...")),
    "balloonBerry": ("#70befa", "#d9f5ff", ("..11111..", ".1232221.", "123222221", "122222221",
                      "122222221", ".1222221.", "..11111..", "....4....", "...44....")),
    "focusBand": ("#e76a57", "#ffdb8c", (".........", ".1111111.", "122222221", "123434321",
                    "122222221", ".1111111.", "...44.4..", "..44..44.", ".........")),
    "expAll": ("#5ac9ab", "#e0ffb0", ("....3....", "...323...", "..32223..", "332222233",
                ".3223223.", "..23232..", "..32.23..", "..3...3..", ".........")),
    "counterClaws": ("#f49c68", "#fff2bb", ("......3.3", ".....32.2", "....32222", "....2222.",
                       "...3222..", "..3222...", ".32222...", ".2222....", "..11.....")),
    "pokemonEx": ("#db9df5", "#fff1ad", ("....3....", "...323...", "..32423..", ".3242423.",
                  "324444423", ".3242423.", "..32423..", "...323...", "....3....")),
    "magnifier": ("#70adff", "#d5ffff", ("..2222...", ".233332..", "23343332.", "23333332.",
                   "23333332.", ".233332..", "..222224.", "......244", ".......22")),
    "plusPower": ("#fa8a4f", "#ffe398", ("....32...", "...32....", "..322....", ".322222..",
                   "3222333..", "...32....", "..32.....", ".32......", "3........")),
    "defender": ("#6ca8f9", "#cceafd", ("111111111", "122242221", "123343321", "123343321",
                  ".1224221.", ".1222221.", "..12221..", "...121...", "....1....")),
    "charity": ("#ed7aaa", "#ffdeed", (".........", ".33...33.", "3233.3233", "322332223",
                 "322222223", ".3222223.", "..32223..", "...323...", "....3....")),
    "sabrinasEsp": ("#bd8ef7", "#f6ceff", ("....3....", "...323...", "..32.23..", ".32...23.",
                    "32..4..23", ".32...23.", "..32.23..", "...323...", "....3....")),
    "brocksProtection": ("#d19d71", "#fbe5ac", ("...333...", "..32223..", "..34223..", ".3242223.",
                         ".3242223.", "322222223", "322222223", ".3333333.", ".........")),
    "ninjaTrick": ("#9ba1dc", "#f2dcff", (".......3.", "......33.", ".....323.", "....323..",
                    "...323...", ".3323....", "..433....", ".44......", "44.......")),
}


def is_equipment(card):
    return getattr(card, "tkind", None) in TOOL_ART


def tool_slot(rect, index):
    size = 22 if rect.w >= 100 else 18
    r = pygame.Rect(0, 0, size, size)
    r.topright = (rect.right - 3 - (index % 2) * (size + 2),
                  rect.y + (30 if size == 22 else 18) + (index // 2) * (size + 2))
    return r


@lru_cache(maxsize=64)
def tool_stamp(kind, size):
    accent, flash, art = TOOL_ART.get(kind, TOOL_ART["defender"])
    tile = pygame.Surface((11, 11), pygame.SRCALPHA)
    tile.fill((23, 22, 54))
    pygame.draw.rect(tile, pygame.Color(accent), tile.get_rect(), 1)
    col = {"1": (106, 58, 100), "2": pygame.Color(accent), "3": pygame.Color(flash),
           "4": (182, 239, 146)}
    for y, row in enumerate(art):
        for x, pixel in enumerate(row):
            if pixel in col:
                tile.set_at((x + 1, y + 1), col[pixel])
    return pygame.transform.scale(tile, (size, size))


def draw_equipment(s, rect, tools, using):
    for i, item in enumerate(tools[:4]):
        r = tool_slot(rect, i)
        if i == 3 and len(tools) > 4:
            pygame.draw.rect(s, B.INK, r)
            pygame.draw.rect(s, B.GOLD, r, 1)
            count = B.SMALL_FONT.render("+" + str(len(tools) - 3), False, B.WHITE)
            s.blit(count, count.get_rect(center=r.center))
        elif id(item.card) not in using:
            s.blit(tool_stamp(item.card.tkind, r.w), r)


def draw_tool_equip(s, a, f, now):
    slot = a["slot"]
    card = a["card"]
    if f < .66:
        k = smooth(f / .66)
        x, y = arc(a["start"], slot.center, k, 45)
        w, h = lerp(72, slot.w, k), lerp(100, slot.h, k)
        if k < .82:
            img = card_img(card, w, h)
            pygame.draw.rect(s, B.GOLD, img.get_rect(center=(snap(x), snap(y))).inflate(4, 4), 2)
            blit_center(s, img, (x, y))
        else:
            blit_center(s, tool_stamp(card.tkind, max(slot.w, snap(w))), (x, y))
    else:
        k = (f - .66) / .34
        s.blit(tool_stamp(card.tkind, slot.w), slot)
        burst(s, slot.center, k, 5, 32, B.GOLD)
        pygame.draw.rect(s, B.WHITE if k < .18 else B.GOLD, slot.inflate(4, 4), 2)


def draw_tool_used(s, a, f, now):
    slot, rect, card = a["slot"], a["rect"], a["card"]
    fade = max(0.0, 1 - max(0.0, f - .27) / .73)
    col = (183, 250, 138)
    if fade:
        mark = tool_stamp(card.tkind, slot.w).copy()
        mark.set_alpha(round(255 * fade))
        s.blit(mark, slot)
    burst(s, slot.center, f, 7, 43, col)
    if f < .26:
        pygame.draw.rect(s, B.WHITE, slot.inflate(4, 4), 2)
    label(s, "+%d HP" % a["amount"] if a["amount"] else "CURED",
          (rect.centerx, rect.centery - round(37 * ease_out(f))), col)


DRAW.update(tool_equip=draw_tool_equip, tool_used=draw_tool_used)

def draw(s, anims, now):
    for a in list(anims):
        if now < a["t0"]:
            continue                      # a staggered one that hasn't started yet
        f = progress(a, now)
        if f >= 1 and now - a["t0"] > a["dur"] + 60:
            anims.remove(a)
            continue
        DRAW[a["kind"]](s, a, min(f, 0.999), now)


def slide_offsets(anims, now):
    """Board-unit offsets for Active cards still sliding in after a retreat or a switch."""
    out = {}
    for a in anims:
        if a["kind"] == "retreat":
            f = progress(a, now)
            out[a["side"]] = round(a["from"] * (1 - ease_out(f)))
    return out
