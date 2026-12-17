"""The duel's zoom views, after TCG Legacy (the user's own game):

- AttackPicker: tapping your Active Pokemon makes its card grow to the middle of the screen with its attacks
  beside it (cost, name, damage, greyed out when it can't be used), its Pokemon Powers, Retreat and Cancel.
- CardView: any other card in play zooms in so it can be read; left/right flips through the cards on the board.
- Hero: when a Pokemon attacks, its card leaves its spot and fills the screen in front of an engraved circle of
  its type's colour, with a holo shine and the attack's name, then goes back.

Both views work the same with a pad (up/down, A, B, left/right) and with a finger (tap a row, tap outside to close).
All coordinates are on the 640x576 screen surface.
"""
import math

import pygame

import audio
import tcg_ui as U

CARD = (240, 330)
TYPE_PAL = {   # light, mid, dark
    "Fire": ((255, 243, 176), (255, 106, 31), (176, 32, 12)),
    "Water": ((191, 230, 255), (64, 150, 248), (24, 72, 200)),
    "Grass": ((234, 255, 192), (80, 190, 60), (24, 110, 40)),
    "Lightning": ((255, 250, 180), (255, 210, 31), (200, 130, 0)),
    "Psychic": ((255, 220, 255), (190, 100, 255), (110, 40, 200)),
    "Fighting": ((255, 236, 210), (220, 120, 50), (120, 52, 16)),
    "Darkness": ((216, 220, 255), (110, 116, 170), (40, 44, 80)),
    "Metal": ((255, 255, 255), (170, 182, 196), (90, 104, 120)),
    "Colorless": ((255, 255, 255), (220, 220, 232), (150, 150, 176)),
}
BACKDROP = (4, 8, 22, 220)


def pal(typ):
    return TYPE_PAL.get(typ or "Colorless", TYPE_PAL["Colorless"])


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = max(0.0, min(1.0, t))
    c = 1.4
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def lerp_rect(a, b, t):
    a, b = pygame.Rect(a), pygame.Rect(b)
    return pygame.Rect(round(a.x + (b.x - a.x) * t), round(a.y + (b.y - a.y) * t),
                       max(1, round(a.w + (b.w - a.w) * t)), max(1, round(a.h + (b.h - a.h) * t)))


_card_cache = {}


def card_surface(card):
    key = id(card)
    surf = _card_cache.get(key)
    if surf is None:
        surf = pygame.Surface((CARD[0] + 16, CARD[1] + 16), pygame.SRCALPHA)
        U.gbc_card(surf, card, (8, 8))
        if len(_card_cache) > 40:
            _card_cache.clear()
        _card_cache[key] = surf
    return surf


def hd_inner(s, card, rect, angle=0):
    """The card picture inside a card_surface frame, again in HD over the screen (display.hd_card)."""
    import display
    rect = pygame.Rect(rect)
    k = rect.w / float(CARD[0] + 16)
    inner = pygame.Rect(0, 0, round(CARD[0] * k), round(CARD[1] * k))
    inner.center = rect.center
    display.hd_card(card, inner, surf=s, angle=angle)


def draw_card(s, card, rect, hd=True):
    """The framed card scaled into rect (the frame included)."""
    surf = card_surface(card)
    rect = pygame.Rect(rect)
    if hd:
        hd_inner(s, card, rect)
    if rect.size != surf.get_size():
        surf = pygame.transform.scale(surf, rect.size)
    s.blit(surf, rect.topleft)


def shine(s, rect, t):
    """A holo stripe sweeping across the card, t from 0 to 1."""
    if not 0 <= t <= 1:
        return
    rect = pygame.Rect(rect)
    band = pygame.Surface(rect.size, pygame.SRCALPHA)
    x = int(-rect.h + t * (rect.w + rect.h * 2))
    for i, a in ((0, 60), (10, 110), (20, 60)):
        pygame.draw.polygon(band, (255, 255, 255, a), [(x + i, 0), (x + i + 12, 0), (x + i + 12 - rect.h, rect.h),
                                                         (x + i - rect.h, rect.h)])
    s.blit(band, rect.topleft)


def energy_circle(s, center, radius, typ, now, alpha=255):
    """Pixel take on Legacy's engraved circle: a glow, ticked rings turning opposite ways and a six-point star."""
    light, mid, dark = pal(typ)
    size = radius * 2 + 8
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    for r, a in ((radius, 40), (int(radius * 0.8), 50), (int(radius * 0.55), 60)):
        pygame.draw.circle(surf, mid + (a,), (c, c), r)
    pygame.draw.circle(surf, light + (230,), (c, c), radius, 3)
    pygame.draw.circle(surf, light + (200,), (c, c), int(radius * 0.88), 2)
    spin = now / 1400.0
    for i in range(48):                          # ticks on the outer band, turning one way
        ang = spin + i * math.tau / 48
        r1 = radius * (0.88 if i % 4 else 0.80)
        pygame.draw.line(surf, light + (220,), (c + math.cos(ang) * r1, c + math.sin(ang) * r1),
                         (c + math.cos(ang) * radius, c + math.sin(ang) * radius), 2)
    spin2 = -now / 1900.0
    for i in range(12):                          # runes on the middle ring, turning the other way
        ang = spin2 + i * math.tau / 12
        x, y = c + math.cos(ang) * radius * 0.7, c + math.sin(ang) * radius * 0.7
        pygame.draw.polygon(surf, light + (230,), [(x, y - 6), (x + 5, y), (x, y + 6), (x - 5, y)])
    pygame.draw.circle(surf, dark + (220,), (c, c), int(radius * 0.58), 3)
    pts = [(c + math.cos(spin * 0.6 + i * math.tau / 6 - math.pi / 2) * radius * 0.58,
            c + math.sin(spin * 0.6 + i * math.tau / 6 - math.pi / 2) * radius * 0.58) for i in range(6)]
    pygame.draw.polygon(surf, dark + (230,), pts[0::2], 3)
    pygame.draw.polygon(surf, dark + (230,), pts[1::2], 3)
    if alpha < 255:
        surf.set_alpha(alpha)
    s.blit(surf, (center[0] - c, center[1] - c))
    icon = U.energy_icon(typ or "Colorless", 40)
    s.blit(icon, (center[0] - 20, center[1] - 20))


def backdrop(s, alpha=1.0):
    d = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    d.fill(BACKDROP[:3] + (int(BACKDROP[3] * alpha),))
    s.blit(d, (0, 0))


def plate(s, rect, label, sel, enabled=True, col=None):
    """One button of the picker: dark plate, type-coloured edge when chosen."""
    rect = pygame.Rect(rect)
    edge = col if sel else (70, 76, 120)
    pygame.draw.rect(s, (8, 16, 32), rect.inflate(6, 6))
    pygame.draw.rect(s, edge, rect.inflate(4, 4))
    pygame.draw.rect(s, (30, 34, 70) if enabled else (24, 24, 36), rect)
    if sel:
        pygame.draw.rect(s, (255, 255, 255), rect.inflate(4, 4), 2)


class Row:
    def __init__(self, kind, label, value=None, cost=(), right="", help="", enabled=True, note=""):
        self.kind, self.label, self.value, self.cost = kind, label, value, list(cost)
        self.right, self.help, self.enabled, self.note = right, help, enabled, note
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.tag, self.tag_col = "", (255, 255, 255)     # "Weakness! x2" / "Resistance: -30"


class AttackPicker:
    """Your Active (or a Benched Pokemon with a Power) zoomed in with what it can do."""
    zoomview = True

    def __init__(self, mon, rows, start_rect, typ, title="Choose an attack"):
        self.mon, self.rows, self.typ, self.title = mon, rows, typ, title
        self.rows.append(Row("cancel", "Cancel"))
        self.index = next((i for i, r in enumerate(self.rows) if r.enabled and r.kind != "cancel"), len(self.rows) - 1)
        self.t0 = pygame.time.get_ticks()
        self.start = pygame.Rect(start_rect)
        self.card_rect = pygame.Rect(22, 58, CARD[0] + 16, CARD[1] + 16)
        self.layout()
        audio.sfx("select")

    def layout(self):
        """Legacy's layout: the card tilted on the left, the title pill and the rows centred on the right."""
        x, w = 292, 336
        rows = [r for r in self.rows if r.kind != "cancel"]
        h, gap = (66, 12) if len(rows) <= 4 else (52, 8)
        total = 52 + len(rows) * (h + gap) + 50
        y = max(40, 236 - total // 2) + 52
        for r in rows:
            r.rect = pygame.Rect(x, y, w, h)
            y += h + gap
        cancel = self.rows[-1]
        cancel.rect = pygame.Rect(0, 0, 190, 42)
        cancel.rect.midtop = (x + w // 2, y + 4)
        self.title_y = max(40, 236 - total // 2)

    def move(self, d):
        n = len(self.rows)
        i = self.index
        for _ in range(n):
            i = (i + d) % n
            if self.rows[i].enabled:
                break
        if i != self.index:
            self.index = i
            audio.sfx("move")

    def handle(self, presses, taps):
        for b in presses:
            if b in ("up", "left"):
                self.move(-1)
            elif b in ("down", "right"):
                self.move(1)
            elif b == "affirm":
                return self.choose(self.rows[self.index])
            elif b in ("cancel", "start"):
                return ("cancel",)
        for pos in taps:
            for i, r in enumerate(self.rows):
                if r.rect.inflate(6, 8).collidepoint(pos):
                    if not r.enabled:
                        self.index = i
                        audio.sfx("error")
                        return None
                    self.index = i
                    return self.choose(r)
            if self.card_rect.collidepoint(pos):
                return ("check", self.mon)
            return ("cancel",)          # outside everything: close, like Legacy
        return None

    def choose(self, r):
        if not r.enabled:
            audio.sfx("error")
            return None
        audio.sfx("select")
        if r.kind == "cancel":
            return ("cancel",)
        if r.kind == "retreat":
            return ("retreat",)
        if r.kind == "check":
            return ("check", self.mon)
        return ("act", r.value)

    def draw(self, s, now):
        t = (now - self.t0) / 300.0
        blur_backdrop(s, min(1.0, t * 2))
        light, mid, dark = pal(self.typ)
        cr = lerp_rect(self.start, self.card_rect, ease_back(t))
        tilt = -7 * ease_out(t)
        # a soft glow of the type's colour behind the card, breathing
        k = (math.sin(now / 300.0) + 1) / 2
        glow(s, cr, mid, 26 + int(k * 10), min(1.0, t))
        card = card_surface(self.mon.card)
        if cr.size != card.get_size():
            card = pygame.transform.scale(card, cr.size)
        rot = pygame.transform.rotate(card, tilt)
        s.blit(rot, rot.get_rect(center=cr.center))
        if t >= 2.2 and not self.mon.damage:          # settled: the picture in HD, turned the same way
            hd_inner(s, self.mon.card, cr, angle=tilt)
        if 0.6 < t < 2.2:
            shine(s, rot.get_rect(center=cr.center), (t - 0.6) / 1.6)
        if self.mon.damage:
            U.text(s, "-%d" % self.mon.damage, (cr.right - 2, cr.y - 6), U.F32, (255, 90, 80), right=True, shadow=U.BLACK)
        fade = min(1.0, max(0.0, (t - 0.3) * 2.5))
        dx = int((1 - fade) * 40)
        # title pill: the energy badge in a ring, then the words in a dark pill with a gold edge
        tr = pygame.Rect(0, 0, U.F32.size(self.title)[0] + 72, 44)
        tr.midtop = (self.rows[0].rect.centerx + dx + 10, self.title_y)
        pill(s, tr.inflate(-20, 0).move(10, 0), (14, 18, 34), (232, 184, 60))
        pygame.draw.circle(s, (232, 184, 60), (tr.x + 22, tr.centery), 27)
        pygame.draw.circle(s, (14, 18, 34), (tr.x + 22, tr.centery), 23)
        s.blit(U.energy_icon(self.typ or "Colorless", 32), (tr.x + 6, tr.centery - 16))
        italic(s, self.title, (tr.x + 56, tr.centery - 16), U.F32, (248, 248, 240))
        for i, r in enumerate(self.rows):
            sel = i == self.index
            rr = r.rect.move(dx, 0)
            if r.kind == "cancel":
                pill(s, rr, (36, 96, 220) if r.enabled else (60, 60, 90), (255, 255, 255) if sel else (180, 200, 255),
                     3 if sel else 2)
                cx, cy = rr.x + 34, rr.centery
                for d in (-1, 1):
                    pygame.draw.line(s, (255, 255, 255), (cx - 9, cy - 9 * d), (cx + 9, cy + 9 * d), 4)
                italic(s, "Cancel", (rr.x + 56, rr.centery - 13), U.F24, (255, 255, 255))
                continue
            fill = tuple(int(c * 0.45) for c in mid) if r.enabled else (40, 44, 52)
            pill(s, rr, fill, (248, 220, 120) if sel else ((200, 170, 70) if r.enabled else (110, 100, 70)), 3 if sel else 2,
                 alpha=230)
            x = rr.x + 14
            for typ in r.cost[:5]:
                ic = U.energy_icon(typ, 26)
                s.blit(ic, (x, rr.centery - 13))
                x += 28
            if not r.cost and r.kind in ("attack", "retreat"):
                U.text(s, "Free", (x, rr.centery - 9), U.F24, (200, 220, 230))
                x += 40
            nx = x + 8 if r.cost or r.kind in ("attack", "retreat") else rr.x + 18
            colr = (248, 248, 240) if r.enabled else (170, 170, 176)
            sub = r.note and ("Not enough Energy" if "Energy" in r.note else r.note)
            sub_col = (210, 214, 220)
            if r.tag:                       # weakness / resistance: said under the name, in its colour
                sub = r.tag + ("  -  " + sub if sub else "")
                sub_col = r.tag_col
            ny = rr.centery - (26 if sub else 13)
            italic(s, U.fit(r.label, U.F24, rr.right - nx - 70), (nx, ny), U.F24, colr)
            if sub:
                U.text(s, U.fit(sub, U.F24, rr.right - nx - 70), (nx, ny + 27), U.F24, sub_col)
            if r.right:
                dcol = r.tag_col if r.tag else (248, 248, 240)
                italic(s, r.right, (rr.right - 14 - U.F32.size(r.right)[0], rr.centery - 17), U.F32,
                       dcol if r.enabled else (190, 190, 196))
            if sel and t > 1:          # a swoosh runs along the chosen row
                kk = ((now - self.t0) % 1300) / 1300.0
                sw = pygame.Surface((30, rr.h - 8), pygame.SRCALPHA)
                sw.fill((255, 255, 255, 40))
                s.blit(sw, (rr.x + int(kk * (rr.w - 30)), rr.y + 4))
        cur = self.rows[self.index]
        info_panel(s, cur.help or "What will you do?", self.mon)


def blur_backdrop(s, alpha=1.0):
    """The board behind, blurred and darkened, like Legacy's backdrop."""
    small = pygame.transform.smoothscale(s, (s.get_width() // 10, s.get_height() // 10))
    small = pygame.transform.smoothscale(small, (s.get_width() // 4, s.get_height() // 4))
    s.blit(pygame.transform.smoothscale(small, s.get_size()), (0, 0))
    backdrop(s, 0.55 + 0.25 * alpha)


_GLOW = {}


def _blur_alpha(g, col, radius=3):
    """A box blur, three passes (close to a Gaussian), done by hand on the alpha only: the
    halo is one colour. For pygame builds without transform.gaussian_blur (the Android one:
    the album's big card crashed on it, 2026-12-17). The surface is small and the result cached."""
    w, h = g.get_size()
    a = [[g.get_at((x, y))[3] for x in range(w)] for y in range(h)]
    n = radius * 2 + 1
    for _ in range(3):
        a = [[sum(row[min(w - 1, max(0, x + k))] for k in range(-radius, radius + 1)) // n
              for x in range(w)] for row in a]
        a = [[sum(a[min(h - 1, max(0, y + k))][x] for k in range(-radius, radius + 1)) // n
              for x in range(w)] for y in range(h)]
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            if a[y][x]:
                out.set_at((x, y), col + (a[y][x],))
    return out


def glow(s, rect, col, spread, alpha=1.0):
    """A soft halo of `col` round rect: a small shape, blurred, scaled up.
    A Gaussian blur, and the halo placed by its centre, so it can't drift sideways
    (user, 2026-12-16: the halo sat off to the right)."""
    rect = pygame.Rect(rect)
    col = tuple(col)[:3]
    q = 8
    spread = int(spread) // 2 * 2              # a handful of sizes, so the cache holds them all
    slow = not hasattr(pygame.transform, "gaussian_blur")
    key = (rect.size, col, spread)
    g = _GLOW.get(key)
    if g is None and slow:                     # blur once per card; the pulse only rescales that halo
        base = next((v for k, v in _GLOW.items() if k[:2] == key[:2]), None)
        if base is not None:
            bs = next(k[2] for k, v in _GLOW.items() if v is base)
            d = (spread - bs) * 4
            g = pygame.transform.smoothscale(base, (max(8, base.get_width() + d), max(8, base.get_height() + d)))
            if len(_GLOW) > 60:
                _GLOW.clear()
            _GLOW[key] = base if bs == spread else g
    if g is None:
        def even8(n):
            return max(8, (int(n) + 7) // 8 * 8)
        gw, gh = even8((rect.w + spread * 4) / q), even8((rect.h + spread * 4) / q)
        g = pygame.Surface((gw, gh), pygame.SRCALPHA)
        iw, ih = (rect.w + spread * 2) // q // 2 * 2, (rect.h + spread * 2) // q // 2 * 2
        inner = pygame.Rect((gw - iw) // 2, (gh - ih) // 2, max(2, iw), max(2, ih))
        pygame.draw.rect(g, col + (235,), inner)
        if hasattr(pygame.transform, "gaussian_blur"):
            g = pygame.transform.gaussian_blur(g, 3)    # (shrinking and growing again drifted it 4px a pass)
        else:
            g = _blur_alpha(g, col, 2)
        g = pygame.transform.smoothscale(g, (gw * q, gh * q))
        if len(_GLOW) > 60:
            _GLOW.clear()
        _GLOW[key] = g
    if alpha < 1.0:
        g = g.copy()
        g.set_alpha(int(255 * max(0.0, alpha)))
    s.blit(g, g.get_rect(center=rect.center))


def pill(s, rect, fill, edge, width=2, alpha=255):
    rect = pygame.Rect(rect)
    rad = min(rect.h // 2, 22)
    surf = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(surf, fill + (alpha,), surf.get_rect(), border_radius=rad)
    pygame.draw.rect(surf, edge + (255,), surf.get_rect(), width, border_radius=rad)
    s.blit(surf, rect.topleft)


def italic(s, txt, pos, font, col):
    """Bold slanted text, like Legacy's titles: the letters sheared to the right, with a dark drop shadow."""
    img = font.render(txt, False, col)
    sh = font.render(txt, False, (0, 0, 0))
    w, h = img.get_size()
    out = pygame.Surface((w + h // 3 + 4, h + 3), pygame.SRCALPHA)
    for y in range(h):
        off = (h - y) // 3
        out.blit(sh, (off + 2, y + 2), (0, y, w, 1))
    for y in range(h):
        off = (h - y) // 3
        out.blit(img, (off, y), (0, y, w, 1))
        out.blit(img, (off + 1, y), (0, y, w, 1))      # a second pass one pixel over: bold
    s.blit(out, pos)


class CardView:
    """A card zoomed to the middle so it can be read. Left/right (or a swipe) flips through `cards`."""
    zoomview = True

    def __init__(self, cards, index, start_rect=None):
        self.cards = cards            # [(card, mon or None, help text, board rect or None)]
        self.index = index
        self.t0 = pygame.time.get_ticks()
        self.start = pygame.Rect(start_rect) if start_rect else None
        self.card_rect = pygame.Rect(320 - (CARD[0] + 16) // 2, 30, CARD[0] + 16, CARD[1] + 16)
        self.swipe_from = None
        audio.sfx("select")

    def flip(self, d):
        if len(self.cards) > 1:
            self.index = (self.index + d) % len(self.cards)
            self.start = None
            self.t0 = pygame.time.get_ticks() - 300
            audio.sfx("move")

    def handle(self, presses, taps, swipe=None):
        for b in presses:
            if b in ("left", "up"):
                self.flip(-1)
            elif b in ("right", "down"):
                self.flip(1)
            elif b in ("affirm", "cancel", "start"):
                return ("cancel",)
        if swipe:
            self.flip(-1 if swipe > 0 else 1)
            return None
        for pos in taps:
            if len(self.cards) > 1 and pos[1] < 400 and pos[0] < self.card_rect.x:
                self.flip(-1)
                return None
            if len(self.cards) > 1 and pos[1] < 400 and pos[0] > self.card_rect.right:
                self.flip(1)
                return None
            return ("cancel",)
        return None

    def draw(self, s, now):
        t = (now - self.t0) / 300.0
        blur_backdrop(s, min(1.0, t * 2))
        card, mon, help_text, _r = self.cards[self.index]
        cr = lerp_rect(self.start, self.card_rect, ease_back(t)) if self.start else self.card_rect
        k = (math.sin(now / 300.0) + 1) / 2
        glow(s, cr, pal(getattr(card, "type", None))[1], 20 + int(k * 8), min(1.0, t))
        draw_card(s, card, cr, hd=t >= 2)
        if 0.5 < t < 2:
            shine(s, cr, (t - 0.5) / 1.5)
        # the strip under the card: HP and conditions of a Pokemon in play
        y = 390
        if mon is not None:
            chips = ["%d/%d HP" % (mon.hp_left, mon.max_hp)] + [c.capitalize() for c in mon.conditions()]
            x = 320 - sum(U.F24.size(c)[0] + 26 for c in chips) // 2
            for i, c in enumerate(chips):
                w = U.F24.size(c)[0] + 18
                pygame.draw.rect(s, (40, 46, 90) if i == 0 else (120, 40, 60), (x, y, w, 30), border_radius=8)
                U.text(s, c, (x + 9, y + 3), U.F24, (248, 248, 240))
                x += w + 8
            if mon.energy_types:
                ex = 320 - len(mon.energy_types[:12]) * 11
                for typ in mon.energy_types[:12]:
                    s.blit(U.energy_icon(typ, 20), (ex, y + 36))
                    ex += 22
        if len(self.cards) > 1:                  # arrows: there are more cards to flip to
            bob = int(abs(math.sin(now / 200.0)) * 4)
            for side, x in ((-1, self.card_rect.x - 30 - bob), (1, self.card_rect.right + 14 + bob)):
                cy = self.card_rect.centery
                pts = [(x + (16 if side < 0 else 0), cy - 14), (x + (0 if side < 0 else 16), cy),
                       (x + (16 if side < 0 else 0), cy + 14)]
                pygame.draw.polygon(s, (248, 200, 48), pts)
                pygame.draw.polygon(s, (8, 16, 32), pts, 2)
            U.text(s, "%d/%d" % (self.index + 1, len(self.cards)), (self.card_rect.right + 4, 8), U.F24,
                   (200, 200, 220), right=True)
        info_panel(s, help_text or "", mon)


class Hero:
    """The attack cut-in: the attacker's card flies to the middle, swings in front of its energy circle with a
    holo shine and the attack's name, then flies back."""
    IN, HOLD, OUT = 420, 900, 360

    def __init__(self, card, typ, start_rect, title, sub="", hold_extra=0):
        self.card, self.typ, self.start = card, typ, pygame.Rect(start_rect)
        self.title, self.sub = title, sub
        self.t0 = pygame.time.get_ticks()
        self.hold = self.HOLD + hold_extra
        self.spot = pygame.Rect(320 - 104, 44, 208, 286)

    @property
    def duration(self):
        return self.IN + self.hold + self.OUT

    def draw(self, s, now):
        dt = now - self.t0
        if dt < self.IN:
            k = ease_back(dt / self.IN)
            r = lerp_rect(self.start, self.spot, k)
            a = dt / self.IN
        elif dt < self.IN + self.hold:
            r, a = self.spot, 1.0
        else:
            k = ease_out((dt - self.IN - self.hold) / self.OUT)
            r = lerp_rect(self.spot, self.start, k)
            a = 1 - k
        backdrop(s, 0.75 * a)
        energy_circle(s, self.spot.center, 190, self.typ, now, int(255 * a))
        # rays out of the circle
        light, mid, dark = pal(self.typ)
        if a > 0.1:
            rays = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            cx, cy = self.spot.center
            for i in range(16):
                ang = now / 3000.0 + i * math.tau / 16
                pts = [(cx, cy), (cx + math.cos(ang - 0.06) * 520, cy + math.sin(ang - 0.06) * 520),
                       (cx + math.cos(ang + 0.06) * 520, cy + math.sin(ang + 0.06) * 520)]
                pygame.draw.polygon(rays, light + (int(28 * a),), pts)
            s.blit(rays, (0, 0))
        # the swing: the card is squeezed sideways and comes back, a cheap 3D turn
        if self.IN <= dt < self.IN + 520:
            k = (dt - self.IN) / 520.0
            sx = 1 - 0.28 * math.sin(k * math.pi) * (1 - k)
            r = pygame.Rect(0, 0, int(r.w * sx), r.h)
            r.center = self.spot.center
        draw_card(s, self.card, r, hd=dt >= self.IN + 900)
        if self.IN < dt < self.IN + 900:
            shine(s, r, (dt - self.IN) / 900.0)
        if dt > self.IN * 0.7 and a > 0.3:
            tw = U.F32.size(self.title)[0] + 40
            sub = U.wrap(self.sub, U.F24, 580)[:3] if self.sub else []
            h = 50 + 26 * len(sub)
            pr = pygame.Rect(0, 0, min(620, max(tw, max([U.F24.size(x)[0] for x in sub] + [0]) + 40)), h)
            slide = ease_out((dt - self.IN * 0.7) / 250.0)
            pr.center = (320 + int((1 - slide) * 300), 360 + h // 2)
            U.box(s, pr)
            U.text(s, U.fit(self.title, U.F32, pr.w - 24), (pr.centerx, pr.y + 10), U.F32, U.BLACK, center=True)
            for i, line in enumerate(sub):
                U.text(s, line, (pr.centerx, pr.y + 46 + i * 26), U.F24, (40, 40, 110), center=True)


class PrizePicker:
    """TCG Legacy's prize stage: your face-down Prize cards fan out, you pick one (tap it, or arrows + A), it rises
    to the middle, flips to show itself, and then goes to your hand."""
    zoomview = True
    W, H = 96, 132
    RISE, FLIP, SHOW = 300, 420, 650

    def __init__(self, cards, ids):
        self.cards, self.ids = cards, ids          # the real cards (for the reveal) and the engine's option ids
        self.index = 0
        self.t0 = pygame.time.get_ticks()
        self.chosen = None
        self.t_pick = 0
        n = len(cards)
        gap = min(112, (600 - self.W) // max(1, n - 1)) if n > 1 else 0
        x0 = 320 - (gap * (n - 1) + self.W) // 2
        self.rects = [pygame.Rect(x0 + i * gap, 220, self.W, self.H) for i in range(n)]
        audio.sfx("select")

    def handle(self, presses, taps):
        if self.chosen is not None:
            if pygame.time.get_ticks() - self.t_pick > self.RISE + self.FLIP + self.SHOW:
                return ("pick", self.ids[self.chosen])
            return None
        for b in presses:
            if b in ("left", "up"):
                self.index = (self.index - 1) % len(self.cards)
                audio.sfx("move")
            elif b in ("right", "down"):
                self.index = (self.index + 1) % len(self.cards)
                audio.sfx("move")
            elif b == "affirm":
                self.pick(self.index)
        for pos in taps:
            for i in reversed(range(len(self.rects))):
                if self.rects[i].move(0, -14 if i == self.index else 0).collidepoint(pos):
                    self.index = i
                    self.pick(i)
                    break
        return None

    def pick(self, i):
        self.chosen = i
        self.t_pick = pygame.time.get_ticks()
        audio.sfx("prize")

    def draw(self, s, now):
        t = (now - self.t0) / 400.0
        blur_backdrop(s, min(1.0, t * 2))
        title = "Pick a Prize card!"
        tr = pygame.Rect(0, 0, U.F32.size(title)[0] + 60, 48)
        tr.midtop = (320, 90)
        pill(s, tr, (14, 18, 34), (232, 184, 60))
        italic(s, title, (tr.x + 28, tr.y + 8), U.F32, (248, 248, 240))
        U.text(s, "%d left" % len(self.cards), (320, 148), U.F24, (200, 204, 230), center=True, shadow=U.BLACK)
        back = U.card_image(None, (self.W, self.H))
        for i, r in enumerate(self.rects):
            if i == self.chosen:
                continue
            # the fan deals in one by one, and the card under the cursor floats up and bobs
            k = ease_back((now - self.t0 - i * 70) / 300.0)
            rr = r.move(0, int((1 - k) * 260))
            if i == self.index and self.chosen is None:
                rr = rr.move(0, -14 - int(abs(math.sin(now / 220.0)) * 4))
            s.blit(back, rr.topleft)
            pygame.draw.rect(s, (8, 16, 32), rr, 2)
            if i == self.index and self.chosen is None:
                pygame.draw.rect(s, (8, 16, 32), rr.inflate(14, 14), 3, border_radius=6)
                pygame.draw.rect(s, (255, 226, 110), rr.inflate(10, 10), 5, border_radius=5)
                import board_gbc as B          # the pointing hand, over the card it will take
                B.pointer(s, (rr.centerx, rr.y - 4 - int(abs(math.sin(now / 180.0)) * 6)), down=True)
        if self.chosen is not None:
            dt = now - self.t_pick
            big = pygame.Rect(0, 0, 192, 264)
            big.center = (320, 300)
            r = lerp_rect(self.rects[self.chosen], big, ease_out(dt / self.RISE))
            card = self.cards[self.chosen]
            if dt < self.RISE:
                face, sx = None, 1.0
            else:
                f = min(1.0, (dt - self.RISE) / self.FLIP)
                face = None if f < 0.5 else card
                sx = abs(math.cos(f * math.pi))
            img = U.card_image(face, r.size)
            w = max(2, int(r.w * sx))
            img = pygame.transform.scale(img, (w, r.h))
            if face is not None and sx > 0.6:
                glow(s, r, pal(getattr(card, "type", None))[1], 18)
            s.blit(img, img.get_rect(center=r.center))
            if face is not None and sx >= 0.99:
                import display
                display.hd_card(face, img.get_rect(center=r.center), surf=s)
            if dt < self.RISE + self.FLIP // 2:     # the hand holds the card by its top edge while it rises
                import board_gbc as B
                B.pointer(s, (r.centerx, r.y + 10), down=True)
            if face is not None and dt > self.RISE + self.FLIP:
                shine(s, r, (dt - self.RISE - self.FLIP) / 500.0)
                import tcg.text as T
                U.text(s, T.clean(T.card_name(card)), (320, r.bottom + 12), U.F32, (255, 230, 80), center=True,
                       shadow=U.BLACK)
        info_panel(s, "Tap a card, or move with the arrows and press A." if self.chosen is None else
                   "Your Prize card goes to your hand.")


def info_panel(s, text, mon=None, rect=None):
    """The strip under the zoom views: a dark rounded panel with a gold edge, as wide as the whole screen
    (the 16:9 duel draws the pop-ups on a 640-wide middle; the panel goes on its parent) and in big text
    (user, 2026-12-16). With a Pokemon: its name, an HP bar and its Energy on the left, the text on the right."""
    import tcg.text as T
    par = s.get_parent() if hasattr(s, "get_parent") else None
    if par is not None and rect is None:
        s = par
        rect = pygame.Rect(8, 448, par.get_width() - 16, 122)
    rect = pygame.Rect(rect or (6, 466, 628, 104))
    pill(s, rect, (14, 18, 34), (232, 184, 60), 3, alpha=240)
    tx = rect.x + 20
    if mon is not None:
        left = pygame.Rect(rect.x + 18, rect.y + 10, 300, rect.h - 20)
        italic(s, U.fit(T.clean(mon.name), U.F32, left.w), (left.x, left.y), U.F32, (248, 248, 240))
        frac = max(0.0, min(1.0, mon.hp_left / max(1, mon.max_hp)))
        col = (88, 208, 96) if frac > 0.5 else ((240, 200, 48) if frac > 0.2 else (232, 72, 64))
        bar = pygame.Rect(left.x, left.y + 44, 170, 16)
        pygame.draw.rect(s, (40, 44, 64), bar, border_radius=8)
        if frac > 0:
            pygame.draw.rect(s, col, (bar.x, bar.y, max(8, int(bar.w * frac)), bar.h), border_radius=8)
        pygame.draw.rect(s, (8, 16, 32), bar, 2, border_radius=8)
        U.text(s, "%d/%d HP" % (mon.hp_left, mon.max_hp), (bar.right + 10, bar.y - 6), U.F24, (230, 232, 244))
        ex = left.x
        types = list(getattr(mon, "energy_types", []) or [])
        if types:
            for typ in types[:8]:
                s.blit(U.energy_icon(typ, 26), (ex, left.y + 70))
                ex += 29
        else:
            U.text(s, "No Energy", (ex, left.y + 70), U.F24, (160, 164, 190))
        conds = [c.capitalize() for c in mon.conditions()]
        if conds:
            U.text(s, ", ".join(conds), (left.x + 140, left.y + 70), U.F24, (250, 130, 120))
        pygame.draw.line(s, (70, 76, 120), (left.right + 8, rect.y + 14), (left.right + 8, rect.bottom - 14), 2)
        tx = left.right + 24
    lines = U.wrap(T.clean(text or ""), U.F32, rect.right - tx - 18)
    if len(lines) > 3:                                    # long card text: the 24 font, four lines
        lines = U.wrap(T.clean(text or ""), U.F24, rect.right - tx - 18)[:4]
        for i, line in enumerate(lines):
            U.text(s, line, (tx, rect.y + 10 + i * 26), U.F24, (236, 238, 248))
        return
    for i, line in enumerate(lines):
        U.text(s, line, (tx, rect.y + 10 + i * 35), U.F32, (236, 238, 248))


class SetupPicker:
    """Setting up (user, 2026-12-16): your Basic Pokemon as big cards. Active: tap one (or arrows + A).
    Bench: tap cards to put them on or off the Bench (a tick and a lift), then Done."""
    zoomview = True
    W, H = 110, 152

    def __init__(self, cards, ids, bench=False, picked=None):
        self.cards, self.ids, self.bench = cards, ids, bench
        self.picked = set(picked or ())
        self.index = 0
        self.t0 = pygame.time.get_ticks()
        n = len(cards)
        gap = min(124, (600 - self.W) // max(1, n - 1)) if n > 1 else 0
        x0 = 320 - (gap * (n - 1) + self.W) // 2
        self.rects = [pygame.Rect(x0 + i * gap, 200, self.W, self.H) for i in range(n)]
        self.done_rect = pygame.Rect(0, 0, 200, 50)
        self.done_rect.midtop = (320, 380)
        self.count = n + (1 if bench else 0)            # the cursor also stops on Done
        audio.sfx("select")

    def handle(self, presses, taps):
        for b in presses:
            if b in ("left", "up"):
                self.index = (self.index - 1) % self.count
                audio.sfx("move")
            elif b in ("right", "down"):
                self.index = (self.index + 1) % self.count
                audio.sfx("move")
            elif b == "affirm":
                r = self.choose(self.index)
                if r:
                    return r
        for pos in taps:
            if self.bench and self.done_rect.collidepoint(pos):
                return self.choose(len(self.cards))
            for i in reversed(range(len(self.rects))):
                if self.rects[i].move(0, -16 if i == self.index else 0).collidepoint(pos):
                    self.index = i
                    r = self.choose(i)
                    if r:
                        return r
                    break
        return None

    def choose(self, i):
        if i >= len(self.cards):
            audio.sfx("select")
            return ("pick", [self.ids[k] for k in range(len(self.cards)) if self.ids[k] in self.picked][:5])
        if not self.bench:
            audio.sfx("select")
            return ("pick", self.ids[i])
        v = self.ids[i]
        if v in self.picked:
            self.picked.discard(v)
        elif len(self.picked) < 5:
            self.picked.add(v)
        audio.sfx("move")
        return None

    def draw(self, s, now):
        import tcg.text as T
        t = (now - self.t0) / 400.0
        blur_backdrop(s, min(1.0, t * 2))
        title = "Your Bench Pokemon" if self.bench else "Choose your Active Pokemon"
        tr = pygame.Rect(0, 0, U.F32.size(title)[0] + 60, 48)
        tr.midtop = (320, 70)
        pill(s, tr, (14, 18, 34), (232, 184, 60))
        italic(s, title, (tr.x + 28, tr.y + 8), U.F32, (248, 248, 240))
        sub = ("%d of 5 on the Bench" % len(self.picked)) if self.bench else "It starts the duel in front"
        U.text(s, sub, (320, 128), U.F24, (200, 204, 230), center=True, shadow=U.BLACK)
        for i, r in enumerate(self.rects):
            card = self.cards[i]
            k = ease_back((now - self.t0 - i * 70) / 300.0)
            rr = r.move(0, int((1 - k) * 260))
            on = self.bench and self.ids[i] in self.picked
            if on:
                rr = rr.move(0, -10)
            if i == self.index:
                rr = rr.move(0, -6 - int(abs(math.sin(now / 220.0)) * 4))
            img = U.card_image(card, rr.size)
            if self.bench and not on:
                img = img.copy()
                img.fill((120, 120, 120), special_flags=pygame.BLEND_MULT)
            s.blit(img, rr.topleft)
            pygame.draw.rect(s, (8, 16, 32), rr, 2)
            import display
            display.hd_card(card, rr, surf=s, dim=self.bench and not on,
                            over=[pygame.Rect(rr.right - 30, rr.y - 8, 34, 34)] if on else [])
            if on:                                     # a green tick in the corner
                c = pygame.Rect(rr.right - 30, rr.y - 8, 34, 34)
                pygame.draw.circle(s, (40, 160, 72), c.center, 17)
                pygame.draw.circle(s, (248, 248, 240), c.center, 17, 3)
                pygame.draw.lines(s, (248, 248, 240), False,
                                  [(c.x + 9, c.centery), (c.x + 15, c.bottom - 10), (c.right - 8, c.y + 10)], 4)
            if i == self.index:
                pygame.draw.rect(s, (8, 16, 32), rr.inflate(14, 14), 3, border_radius=6)
                pygame.draw.rect(s, (255, 226, 110), rr.inflate(10, 10), 5, border_radius=5)
                import board_gbc as B
                B.pointer(s, (rr.centerx, rr.y - 4 - int(abs(math.sin(now / 180.0)) * 6)), down=True)
        if self.bench:
            on = self.index == len(self.cards)
            pill(s, self.done_rect, (40, 120, 60) if on else (24, 60, 36), (248, 220, 120) if on else (120, 200, 140))
            U.text(s, "Done", (self.done_rect.centerx, self.done_rect.y + 8), U.F32, (248, 248, 240), center=True)
        cur = self.cards[self.index] if self.index < len(self.cards) else None
        if cur is not None:
            help_ = T.clean(T.card_name(cur)) + (": tap to put it on or off the Bench." if self.bench else
                                                  ": tap it to make it your Active Pokemon.")
        else:
            help_ = "Start the duel with these Pokemon on your Bench."
        info_panel(s, help_)
