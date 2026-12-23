"""The duel board in the TCG Legacy layout, drawn GBC-style.

Positions are in board units (a 320x288 grid); every unit is 2x2 screen pixels. Panels
and the pixel font use that grid (the font at 32px is the 16px font doubled), while
pictures (cards, symbols, card back, portraits) are drawn straight at screen resolution
from their files, so nothing is shrunk and blown up again.
"""
import os

import pygame

from pixel_font import Font
import pixel_font

Z = 2
A = "assets"
FONT = Font(os.path.join(A, "pokemon-emerald.otf"), 32)
SMALL_FONT = Font(os.path.join(A, "pokemon-emerald.otf"), 16)
MID_FONT = Font(os.path.join(A, "pokemon-emerald.otf"), 24)    # the duel's messages
COMPACT_FONT = Font(os.path.join(A, "pokemon-emerald.otf"), 20)

INK = (8, 16, 32)
WHITE = (248, 248, 240)
GOLD = (248, 200, 48)
RED = (216, 40, 40)
GREEN = (64, 192, 72)
YELLOW = (240, 208, 40)
PANEL = (16, 16, 40)
PANEL_EDGE = (96, 96, 152)
LABEL = (200, 200, 232)
GAME_BLUE, GAME_LIGHT = (0, 0, 200), (125, 125, 255)
OPP_TINT, YOU_TINT = (255, 150, 160), (150, 175, 255)
MID = 132  # board row where the two halves of the field meet (16:9 duel, 512 x 288 units)

SYMBOL = {"Fire": "fire symbol.png", "Grass": "leaf symbol.png", "Water": "water symbol.png",
          "Lightning": "lightning symbol.png", "Psychic": "psychic symbol.png", "Fighting": "fighting symbol.png",
          "Darkness": "darkness symbol.png", "Metal": "metal symbol.png", "Colorless": "double colorless symbol.png"}
STATUS = {"poisoned": ("POISON", (150, 60, 190)), "asleep": ("ASLEEP", (64, 80, 200)), "paralyzed": ("PARALYZED", (200, 160, 20)),
          "confused": ("CONFUSED", (220, 80, 150)), "burned": ("BURNED", (220, 70, 40))}

_cache = {}


def R(r):
    """Board rect -> screen rect."""
    r = pygame.Rect(r)
    return pygame.Rect(r.x * Z, r.y * Z, r.w * Z, r.h * Z)


def P(x, y):
    return round(x * Z), round(y * Z)


# ---------------------------------------------------------------- pictures
def picture(path, size=None):
    key = (path, size)
    img = _cache.get(key)
    if img is None:
        try:
            raw = pygame.image.load(path).convert_alpha()
        except (pygame.error, FileNotFoundError):
            raw = pygame.Surface((240, 330))
            raw.fill((120, 120, 140))
        img = pygame.transform.smoothscale(raw, size) if size and size != raw.get_size() else raw
        _cache[key] = img
    return img


def disc(path):
    """The symbol PNGs are squares with opaque white corners: keep only the disc."""
    key = ("disc", path)
    img = _cache.get(key)
    if img is None:
        img = pygame.image.load(path).convert_alpha()
        w, h = img.get_size()
        cx, cy, rad = (w - 1) / 2, (h - 1) / 2, min(w, h) / 2 - 0.5
        for y in range(h):
            for x in range(w):
                if (x - cx) ** 2 + (y - cy) ** 2 > rad * rad:
                    img.set_at((x, y), (0, 0, 0, 0))
        _cache[key] = img
    return img


def symbol(typ, d):
    key = ("sym", typ, d)
    img = _cache.get(key)
    if img is None:
        img = pygame.transform.smoothscale(disc(os.path.join(A, SYMBOL.get(typ, SYMBOL["Colorless"]))), (d * Z, d * Z))
        _cache[key] = img
    return img


def native_portrait(portrait):
    """Portraits come blown up 4x for the map: bring them back to their own 48x48 pixels."""
    if portrait is None:
        return None
    key = ("portrait", id(portrait))
    img = _cache.get(key)
    if img is None:
        w, h = portrait.get_size()
        if w % 48 == 0 and h % 48 == 0 and w >= 48:
            img = pygame.transform.scale(portrait, (48, 48))
        else:
            img = pygame.transform.smoothscale(portrait, (48, 48))
        _cache[key] = (portrait, img)  # keep the source alive so id() stays unique
        return img
    return img[1]


# ---------------------------------------------------------------- primitives
def text(s, txt, pos, col=WHITE, shadow=None, right=False, center=False, small=False):
    f = SMALL_FONT if small else FONT
    img = f.render(txt, False, col)
    x, y = P(*pos)
    if right:
        x -= img.get_width()
    if center:
        x -= img.get_width() // 2
    if shadow:
        s.blit(f.render(txt, False, shadow), (x + Z, y + Z))
    s.blit(img, (x, y))
    return img.get_width() / Z


def portrait_ui():
    import display
    return display.eff_mode() == 3


def label_fit(s, label, rect, *, fonts=(FONT, MID_FONT, COMPACT_FONT, SMALL_FONT), color=LABEL):
    """Center the actual visible pixel glyphs, preferring the largest size that fits."""
    r = pygame.Rect(rect)
    choices = list(fonts)
    if pixel_font.SIZE:
        choices = [candidate for f in fonts for candidate in (f, f.fixed())]
    for font in choices:
        img = font.render(label, False, color)
        ink = img.get_bounding_rect()
        if ink.w <= r.w and ink.h <= r.h:
            s.blit(img, (r.centerx - ink.centerx, r.centery - ink.centery))
            return font
    if pixel_font.SIZE and choices and r.w > 0 and r.h > 0:
        # Rare, crowded status and numeric chips: prevent ink from going
        # beyond the chip without ever stretching the glyph bitmap.
        font = choices[-1].at_most(r.w, r.h+4, label, min_size=8)
        img = font.render(label, False, color)
        ink = img.get_bounding_rect()
        if ink.w <= r.w and ink.h <= r.h:
            s.blit(img, (r.centerx - ink.centerx, r.centery - ink.centery))
            return font
    return None


def text_w(txt):
    return FONT.size(txt)[0] / Z


def fill(s, r, col):
    pygame.draw.rect(s, col, R(r))


def panel(s, r, title=None):
    r = pygame.Rect(r)
    fill(s, r.inflate(-2, 0), PANEL_EDGE)
    fill(s, r.inflate(0, -2), PANEL_EDGE)
    fill(s, r.inflate(-2, -2), PANEL)
    if title:
        text(s, title, (r.x + 4, r.y - 1), LABEL)


def game_box(s, r):
    """The game's own dialogue box: white, blue frame, light-blue inner line."""
    r = pygame.Rect(r)
    fill(s, r, GAME_BLUE)
    fill(s, r.inflate(-4, -4), GAME_LIGHT)
    fill(s, r.inflate(-6, -6), (255, 255, 255))


def dotted(s, r, col=(88, 136, 208)):
    r = pygame.Rect(r)
    for x in range(r.x, r.right, 4):
        fill(s, (x, r.y, 1, 1), col)
        fill(s, (x, r.bottom - 1, 1, 1), col)
    for y in range(r.y, r.bottom, 4):
        fill(s, (r.x, y, 1, 1), col)
        fill(s, (r.right - 1, y, 1, 1), col)


def pill(s, r):
    r = pygame.Rect(r)
    fill(s, r.inflate(-2, 0), INK)
    fill(s, r.inflate(0, -2), INK)
    fill(s, r.inflate(-2, -2), (40, 40, 64))


# ---------------------------------------------------------------- pieces
_BG = {}


def background(s, bg):
    if bg.get_size() != s.get_size():          # the 16:9 board: the picture scaled to cover it
        key = (id(bg), s.get_size())
        big = _BG.get(key)
        if big is None:
            k = max(s.get_width() / bg.get_width(), s.get_height() / bg.get_height())
            big = pygame.transform.smoothscale(bg, (int(bg.get_width() * k) + 1, int(bg.get_height() * k) + 1))
            _BG.clear()
            _BG[key] = big
        bg = big
    s.blit(bg, ((s.get_width() - bg.get_width()) // 2, (s.get_height() - bg.get_height()) // 2))
    top = pygame.Surface((s.get_width(), MID * Z))
    top.fill(OPP_TINT)
    s.blit(top, (0, 0), special_flags=pygame.BLEND_MULT)
    bot = pygame.Surface((s.get_width(), s.get_height() - MID * Z))
    bot.fill(YOU_TINT)
    s.blit(bot, (0, MID * Z), special_flags=pygame.BLEND_MULT)
    fill(s, (0, MID, s.get_width() // Z, 1), GOLD)


def card_back(s, r):
    r = R(r)
    s.blit(picture(os.path.join(A, "cardback.png"), r.size), r.topleft)


RAINBOW = [(248, 56, 56), (248, 152, 32), (248, 232, 48), (72, 216, 72), (56, 160, 248), (152, 88, 232)]


def ex_aura(s, sr):
    """The Pokemon-ex rainbow aura: a frame whose colours run round the card."""
    t = pygame.time.get_ticks() // 90
    box = sr.inflate(8, 8)
    step = 8
    pts = ([(x, box.top) for x in range(box.left, box.right, step)] +
           [(box.right - 4, y) for y in range(box.top, box.bottom, step)] +
           [(x, box.bottom - 4) for x in range(box.right - 4, box.left - 1, -step)] +
           [(box.left, y) for y in range(box.bottom - 4, box.top - 1, -step)])
    for i, (x, y) in enumerate(pts):
        pygame.draw.rect(s, RAINBOW[(i + t) % len(RAINBOW)], (x, y, step if y in (box.top, box.bottom - 4) else 4,
                                                             step if x in (box.left, box.right - 4) else 4))


def face(s, r, card, selected=False, energies=(), ex=False):
    sr = R(r)
    if ex:
        ex_aura(s, sr)
    s.blit(picture(card.img, sr.size), sr.topleft)
    if selected:
        pygame.draw.rect(s, GOLD, sr.inflate(8, 8), 4)
    if energies:
        r = pygame.Rect(r)
        energy_tags(s, r.x, r.bottom - 13, energies)


def power_badge_rect(rect):
    box = R(rect)
    if portrait_ui() and box.w >= 58:
        # Active's HP badge occupies the top-right; put POWER just beneath it.
        y = box.top + (34 if box.w >= 108 else 3)
        return pygame.Rect(box.left + 3, y, 54, 20)
    return pygame.Rect(box.left + 3, box.top + 3, 34, 15)


def power_badge(s, rect, card, ready=False):
    """Purple marks a printed power; green marks a currently legal manual action."""
    p = getattr(card, "power", None)
    if not p or not p.name:
        return
    stamp = power_badge_rect(rect)
    pygame.draw.rect(s, (17, 74, 48) if ready else (49, 24, 89), stamp, border_radius=3)
    pygame.draw.rect(s, (126, 237, 136) if ready else GOLD, stamp, 1, border_radius=3)
    label_fit(s, "POWER", stamp.inflate(-4, -2), fonts=(MID_FONT, SMALL_FONT),
              color=(224, 255, 206) if ready else (255, 236, 173))


def energy(s, typ, pos, d=9):
    s.blit(symbol(typ, d), P(*pos))


def energy_counts(types):
    out = []
    for e in types:
        for g in out:
            if g[0] == e:
                g[1] += 1
                break
        else:
            out.append([e, 1])
    return out


def energy_tags(s, x, y, types, d=8):
    """One symbol per type with a count (x2, x3...) on a dark tag."""
    for typ, n in energy_counts(types):
        label = "x%d" % n if n > 1 else ""
        w = d + 2 + (text_w(label) + 1 if label else 0)
        fill(s, (x, y, w + 1, d + 5), INK)
        energy(s, typ, (x + 1, y + 2), d)
        if label:
            if pixel_font.SIZE:
                label_fit(s, label, R((x + d + 2, y + 1, max(1, w-d-2), d+3)),
                          fonts=(FONT, MID_FONT, SMALL_FONT), color=WHITE)
            else:
                text(s, label, (x + d + 2, y - 1))
        x += w + 2


def markers(s, pos, hp, maxhp, d=7, step=8):
    """HP as the game's markers: a ring per 10 HP left, a filled marker per 10 damage."""
    x, y = pos
    ring = picture(os.path.join(A, "health marker flat.png"), (d * Z, d * Z))
    dot = picture(os.path.join(A, "damage marker flat.png"), (d * Z, d * Z))
    for i in range(max(1, maxhp // 10)):
        pygame.draw.circle(s, (255, 255, 255), P(x + d / 2, y + d / 2), d * Z // 2)
        s.blit(ring if i < (hp + 9) // 10 else dot, P(x, y))
        x += step
    return x


def hp_box(s, hp, maxhp, center=None, right=None, y=None, left=None, *, max_w=None):
    n = max(1, maxhp // 10)
    d, step = (7, 8) if n <= 9 else (6, 7)
    t = "%d/%d" % (hp, maxhp)
    hp_font = FONT
    if pixel_font.SIZE and max_w is not None:
        hp_font = FONT.fit_width(t, max(12, int((max_w - 12 - n*2)*Z)), min_size=12)
    tw = hp_font.size(t)[0] / Z
    if max_w is not None:
        step = max(2, min(step, int((max_w - tw - 12) / n)))
        d = min(d, step - 1)
    w = n * step + tw + 12
    r = pygame.Rect(0, 0, round(w), 13)
    if center:
        r.center = center
    elif left is not None:
        r.x, r.y = left, y
    else:
        r.right, r.y = right, y
    pill(s, r)
    x = markers(s, (r.x + 4, r.y + 3 + (7 - d) // 2), hp, maxhp, d, step)
    if pixel_font.SIZE:
        label_fit(s, t, R((x + 1, r.y + 1, max(1, r.right-x-3), r.h - 2)),
                  fonts=(hp_font, MID_FONT, SMALL_FONT), color=WHITE)
    else:
        text(s, t, (x + 3, r.y - 2))
    return r


def num_pill(s, center, n):
    t = str(n)
    r = pygame.Rect(0, 0, round(text_w(t)) + 8, 11)
    r.center = center
    pill(s, r)
    if pixel_font.SIZE:
        label_fit(s, t, R(r).inflate(-7, -3), fonts=(FONT, MID_FONT, SMALL_FONT), color=WHITE)
    else:
        text(s, t, (r.x + 4, r.y - 3))


def status_tags(s, x, y, conds):
    for st in conds:
        name, col = STATUS.get(st, (st.upper(), (120, 120, 140)))
        w = round(text_w(name)) + 8
        fill(s, (x, y, w, 12), INK)
        fill(s, (x + 1, y + 1, w - 2, 10), col)
        if pixel_font.SIZE:
            label_fit(s, name, R((x + 1, y + 1, w - 2, 10)).inflate(-4, -1),
                      fonts=(FONT, MID_FONT, SMALL_FONT), color=WHITE)
        else:
            text(s, name, (x + 4, y - 2))
        x += w + 2


def green_bar(s, x, y, w, frac):
    fill(s, (x, y, w, 3), INK)
    col = GREEN if frac > 0.5 else (YELLOW if frac > 0.2 else RED)
    fill(s, (x, y + 1, max(1, int(w * frac)), 1), col)


def plate(s, r, portrait, name, title, col):
    r = pygame.Rect(r)
    panel(s, r)
    fill(s, (r.x + 3, r.y + 3, 26, 26), PANEL_EDGE)
    fill(s, (r.x + 4, r.y + 4, 24, 24), INK)
    img = native_portrait(portrait)
    if img is not None:
        s.blit(img, P(r.x + 4, r.y + 4))
    # The complete name belongs in the plate, not in a fixed ten-character slice.
    import tcg_ui as U
    x = r.x + 32
    width = (r.right - x - 4) * Z
    if pixel_font.SIZE:
        name_r = R((x, r.y+1, r.right-x-3, r.h-2 if not title else 15))
        area = name_r.inflate(-2, -2)
        for font in (FONT, MID_FONT, FONT.fixed(), COMPACT_FONT, MID_FONT.fixed(), SMALL_FONT):
            lines = U.wrap(name, font, area.w)
            if len(lines) <= 2 and all(font.size(line)[0] <= area.w for line in lines):
                imgs = [font.render(line, False, WHITE) for line in lines]
                bounds = [im.get_bounding_rect() for im in imgs]
                heights = sum(b.h for b in bounds) + 2*(len(lines)-1)
                if heights <= area.h:
                    y0 = area.centery - heights // 2
                    for im, b in zip(imgs, bounds):
                        s.blit(im, (area.x-b.x, y0-b.y))
                        y0 += b.h+2
                    break
        else:
            font = SMALL_FONT.fit_width(name, area.w, min_size=8)
            label_fit(s, name, area, fonts=(font,), color=WHITE)
        if title:
            rib = pygame.Rect(x, r.y + 17, r.right-x-6, 11)
            fill(s, rib, col)
            pygame.draw.polygon(s, col, [P(rib.right, rib.y), P(rib.right + 4, rib.y),
                                         P(rib.right, rib.bottom)])
            label_fit(s, title, R(rib).inflate(-5,-2), fonts=(FONT,MID_FONT,COMPACT_FONT,SMALL_FONT),
                      color=WHITE)
        return
    font, lines = U.name_lines(name, (FONT, MID_FONT, SMALL_FONT), width - 2)
    if len(lines) == 1 and font is FONT:
        text(s, lines[0], (x, r.y), WHITE, INK)
    else:
        step = 20 if len(lines) <= 2 else 12
        for i, line in enumerate(lines):
            U.text(s, line, (P(x, r.y)[0], P(x, r.y)[1] + 1 + i * step), font, WHITE, shadow=INK)
    if title:
        if len(lines) == 1:
            # Keep the existing ribbon style for short names.
            small = text_w(title) > r.right - x - 10
            if portrait_ui():
                # Preserve the portrait border and full title; medium type first.
                tw = max(0, width - 14)
                font = next((f for f in (FONT, MID_FONT, COMPACT_FONT, SMALL_FONT)
                             if f.size(title)[0] <= tw), SMALL_FONT)
                label = U.fit(title, font, tw)
                rib = pygame.Rect(x, r.y + 17, min((tw + 6)//2 + 4, font.size(label)[0]//2 + 6), 11)
                fill(s, rib, col)
                pygame.draw.polygon(s, col, [P(rib.right, rib.y), P(rib.right + 4, rib.y),
                                             P(rib.right, rib.bottom)])
                label_fit(s, label, R(rib).inflate(-5, -2), fonts=(font,), color=WHITE)
            else:
                w = text_w(title) / 2 if small else text_w(title)
                rib = pygame.Rect(x, r.y + 17, round(w) + 6, 10)
                fill(s, rib, col)
                pygame.draw.polygon(s, col, [P(rib.right, rib.y), P(rib.right + 4, rib.y),
                                             P(rib.right, rib.bottom)])
                text(s, title, (rib.x + 3, rib.y + 1 if small else rib.y - 3), small=small)
        else:
            # A small title under the second line keeps both words and the role visible.
            label = U.fit(title, SMALL_FONT, width - 7)
            w = (SMALL_FONT.size(label)[0] + 1) // 2 + 5
            rib = pygame.Rect(x, r.bottom - 9, w, 7)
            fill(s, rib, col)
            text(s, label, (x + 2, rib.y - 1), small=True)


def prizes(s, r, left, total=6, *, revealed=()):
    """Prize slots show backs unless the caller supplies public face-up cards."""
    r = pygame.Rect(r)
    panel(s, r)
    sr = R(r)
    if portrait_ui() or pixel_font.SIZE:
        label_fit(s, "PRIZES", pygame.Rect(sr.x + 4, sr.y + 2, sr.w - 8, 18), fonts=(MID_FONT, SMALL_FONT))
    else:
        lab = SMALL_FONT.render("PRIZES", False, LABEL)
        s.blit(lab, (sr.centerx - lab.get_width() // 2, sr.y + 3))
    for i in range(total):
        q = prize_slot(r, i)
        if i < left:
            if i < len(revealed):
                face(s, q, revealed[i])
            else:
                card_back(s, q)
        else:
            dotted(s, q)


def prize_slot(r, i):
    r = pygame.Rect(r)
    if r.w < 88 or r.h < 78:
        step = (r.w - 8) // 3
        row = (r.h - 13) // 2
        return pygame.Rect(r.x + 4 + (i % 3) * step, r.y + 11 + (i // 3) * row, step - 2, row - 2)
    return pygame.Rect(r.x + 4 + (i % 3) * 28, r.y + 11 + (i // 3) * 33, 24, 31)


def pile_rects(r):
    r = pygame.Rect(r)
    # label on top, the card, the count on a strip underneath: nothing overlaps (user, 2026-12-16)
    ch = r.h - 19 - 19
    cw = min((r.w - 12) // 2, int(ch * 0.72))      # card-shaped, not wide (user, 2026-12-16)
    half = r.w // 2
    return (pygame.Rect(r.x + (half - cw) // 2, r.y + 19, cw, ch),
            pygame.Rect(r.x + half + (half - cw) // 2, r.y + 19, cw, ch))


def bench_slot_rect(r, i):
    """Bench slot i of a bench panel r (board units)."""
    r = pygame.Rect(r)
    if r.h > 80:                     # a 3 + 2 grid beside the Active Pokemon (the 16:9 board)
        w, h = min(40, (r.w - 12) // 3), (50 if r.h >= 112 else (r.h - 16) // 2)
        sx = (r.w - 3 * w) // 4
        return pygame.Rect(r.x + sx + (i % 3) * (w + sx), r.y + 6 + (i // 3) * (h + 6), w, h)
    w, h, step = 28, 40, 46
    return pygame.Rect(r.x + (r.w - (4 * step + w)) // 2 + i * step, r.y + 9, w, h)


def piles(s, r, deck, discard):
    r = pygame.Rect(r)
    panel(s, r)
    d, q = pile_rects(r)
    # Narrow portrait piles still fit the full label without touching the deck label.
    small = text_w("Discard") > r.w / 2 - 2
    y = r.y + (4 if small else 1)
    if portrait_ui() or pixel_font.SIZE:
        sr = R(r)
        half = sr.w // 2
        for label, x in (("Deck", sr.x), ("Discard", sr.x + half)):
            label_fit(s, label, pygame.Rect(x + 4, sr.y + 4, half - 8, 29),
                      fonts=(MID_FONT, COMPACT_FONT, SMALL_FONT))
    else:
        text(s, "Deck", (d.centerx, y), LABEL, center=True, small=small)
        text(s, "Discard", (q.centerx, y), LABEL, center=True, small=small)
    if deck:
        for i in (2, 1):
            fill(s, d.move(i, -i), INK)
        card_back(s, d)
    else:
        dotted(s, d)
    fill(s, pygame.Rect(d.x, d.bottom + 1, d.w, 17), INK)
    if pixel_font.SIZE:
        label_fit(s, str(deck), R((d.x,d.bottom+1,d.w,17)).inflate(-2,-2), color=GOLD)
    else:
        text(s, str(deck), (d.centerx, d.bottom + 1), GOLD, center=True)
    if discard:
        face(s, q, discard[-1])
    else:
        dotted(s, q)
    fill(s, pygame.Rect(q.x, q.bottom + 1, q.w, 17), INK)
    if pixel_font.SIZE:
        label_fit(s, str(len(discard)), R((q.x,q.bottom+1,q.w,17)).inflate(-2,-2), color=GOLD)
    else:
        text(s, str(len(discard)), (q.centerx, q.bottom + 1), GOLD, center=True)


def bench(s, r, mons, rects, offsets=None, ready_powers=()):
    """Five bench slots; `rects` gets mon id -> screen rect for taps and effects."""
    r = pygame.Rect(r)
    panel(s, r)
    for i in range(5):
        slot = bench_slot_rect(r, i)
        m = mons[i] if i < len(mons) else None
        if m is None:
            dotted(s, slot)
            continue
        dx, dy = (offsets or {}).get(m.id, (0, 0))
        slot = slot.move(dx, dy)
        face(s, slot, m.card, energies=m.energy_types, ex=bool(m.tool_count("pokemonEx")))
        power_badge(s, slot, m.card, m.id in ready_powers)
        num_pill(s, (slot.centerx, slot.y - 4), m.hp_left)
        green_bar(s, slot.x, slot.bottom + 1, slot.w, m.hp_left / max(1, m.max_hp))
        rects[m.id] = slot


def buttons(s, x, y, options, sel, active=True):
    """The action buttons on the right; returns their board rects."""
    cur = picture(os.path.join(A, "cursor.png"))
    rects = []
    for i, (name, ok) in enumerate(options):
        r = pygame.Rect(x, y + i * 18, 82, 16)
        rects.append(r)
        on = active and i == sel
        edge = GOLD if on else PANEL_EDGE
        fill(s, r.inflate(-2, 0), edge)
        fill(s, r.inflate(0, -2), edge)
        fill(s, r.inflate(-2, -2), (56, 64, 128) if on else PANEL)
        if pixel_font.SIZE:
            label_fit(s, name, R((r.x+12,r.y+1,r.w-14,r.h-2)), color=WHITE if ok else (96,96,128))
        else:
            text(s, name, (r.x + 14, r.y - 1), WHITE if ok else (96, 96, 128))
        if on:
            s.blit(cur, P(r.x + 3, r.y + 3))
    return rects


def turn_banner(s, y, n, msg, mine):
    col = (40, 80, 200) if mine else (176, 40, 56)
    import tcg_ui as U
    font, lines = U.name_lines(msg, (FONT, MID_FONT, SMALL_FONT), 330)
    w = max(58, round(max(font.size(line)[0] for line in lines) / Z) + 8)
    fill(s, (0, y, 30 + w, 15), INK)
    fill(s, (0, y + 1, 24, 13), GOLD)
    if pixel_font.SIZE:
        label_fit(s, "T%d"%n, R((1,y+1,22,13)), color=INK)
    else:
        text(s, "T%d" % n, (12, y - 1), INK, center=True)
    fill(s, (24, y + 1, w, 13), col)
    pygame.draw.polygon(s, col, [P(24 + w, y + 1), P(30 + w, y + 7), P(24 + w, y + 14)])
    if pixel_font.SIZE:
        label_fit(s, msg, R((25,y+1,w-2,13)), color=WHITE)
    elif font is FONT and len(lines) == 1:
        text(s, msg, (24 + w / 2, y - 1), WHITE, center=True)
    else:
        if len(lines) > 1:
            font = SMALL_FONT
        cx, cy = P(24 + w / 2, y + (1 if len(lines) > 1 else 0))
        for i, line in enumerate(lines):
            U.text(s, line, (cx, cy + i * 12), font, WHITE, center=True)


def stadium(s, r, card=None, *, compact=False):
    r = pygame.Rect(r)
    if card is not None:
        face(s, r, card)
    else:
        dotted(s, r)
    tag = pygame.Rect(0, 0, max(39, r.w) if compact else 44, 11 if compact else 10)
    tag.midtop = (r.centerx, r.y - (12 if compact else 5))
    fill(s, tag, PANEL_EDGE)
    fill(s, tag.inflate(-2, -2), PANEL)
    if compact or pixel_font.SIZE:
        label_fit(s, "STADIUM", R(tag).inflate(-6, -4), fonts=(MID_FONT, COMPACT_FONT, SMALL_FONT))
    else:
        text(s, "STADIUM", (tag.centerx, tag.y - 3), LABEL, center=True)


def log_box(s, r, lines, col=INK):
    """Latest messages, in a font big enough to read on a handheld."""
    r = pygame.Rect(r)
    game_box(s, r)
    sr = R(r)
    y = sr.y + 6
    for line in lines[-3:]:
        if pixel_font.SIZE:
            label_fit(s, line, pygame.Rect(sr.x+8,y,sr.w-16,21),
                      fonts=(MID_FONT, COMPACT_FONT, SMALL_FONT), color=col)
        else:
            s.blit(MID_FONT.render(line, False, col), (sr.x + 8, y))
        y += 21


def wrap_mid(txt, width_units):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if MID_FONT.size(t)[0] <= width_units * Z:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# the pointing hand that picks cards on the board (finger up; flipped to point down)
_HAND = [
    "....XX......",
    "...XWWX.....",
    "...XWWX.....",
    "...XWWXXX...",
    "...XWWXWWXX.",
    "XX.XWWXWWXWX",
    "XWXXWWWWWXWX",
    "XWWXWWWWWWWX",
    ".XWWWWWWWWWX",
    "..XWWWWWWWX.",
    "...XWWWWWX..",
    "....XSSSX...",
]
_hand_img = {}


def pointer(s, tip, down=True, px=3):
    """Draw the pointing hand with its fingertip at `tip` (screen pixels)."""
    key = (down, px)
    img = _hand_img.get(key)
    if img is None:
        img = pygame.Surface((12 * px, 12 * px), pygame.SRCALPHA)
        cols = {"X": INK, "W": (255, 255, 255), "S": (120, 168, 232)}
        for y, row in enumerate(_HAND):
            for x, ch in enumerate(row):
                if ch in cols:
                    img.fill(cols[ch], (x * px, y * px, px, px))
        if down:
            img = pygame.transform.flip(img, False, True)
        _hand_img[key] = img
    x = tip[0] - int(4.5 * px)
    y = tip[1] - img.get_height() if down else tip[1]
    s.blit(img, (x, y))


def wrap_small(txt, width_units):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if SMALL_FONT.size(t)[0] <= width_units * Z:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
