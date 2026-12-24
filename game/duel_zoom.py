"""The duel's zoom views, after TCG Legacy (the user's own game):

- AttackPicker: tapping your Active Pokemon makes its card grow to the middle of the screen with its attacks
  beside it (cost, name, damage, greyed out when it can't be used), its Pokemon Powers, Retreat and Cancel.
- CardView: any other card in play zooms in so it can be read; left/right flips through the cards on the board.
- Hero: when a Pokemon attacks, its card leaves its spot and fills the screen in front of an engraved circle of
  its type's colour, with a holo shine and the attack's name, then goes back.

Both views work the same with a pad (up/down, A, B, left/right) and with a finger (tap a row, tap outside to close).
Interactive foregrounds use the centered popup coordinates; fullscreen effects use the duel canvas.
"""
import math
from functools import lru_cache
from fx_viewport import expanded

import pygame

import audio
import pixel_font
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


def power_notice(card, mon=None):
    """Name and activation hint for the power printed on the selected card."""
    power = getattr(card, "power", None)
    if not power or not power.name:
        return None
    import tcg.text as T
    from tcg.engine import ACTIVE_POWERS, XP, XPN
    kind = getattr(card, "powerKind", None)
    if mon and (mon.effects.noPower or (kind == "energyBurn" and
              (mon.status.asleep or mon.status.confused or mon.status.paralyzed))):
        state = "Blocked"
    elif kind in ACTIVE_POWERS or kind in XP.ACTIVE or kind in XPN.ACTIVE:
        state = "Manual"
    else:
        state = "Automatic"
    return T.clean(power.name), state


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
        # The extra Power row must not push Cancel under the help panel (starts at y=448).
        gap = 10 if len(rows) <= 4 else 6
        h = min(66 if len(rows) <= 4 else 52, (438 - 26 - 44 - 46) // max(1, len(rows)) - gap)
        total = 44 + len(rows) * (h + gap) + 46
        self.title_y = max(26, min(236 - total // 2, 438 - total))
        y = self.title_y + 44
        for r in rows:
            r.rect = pygame.Rect(x, y, w, h)
            y += h + gap
        cancel = self.rows[-1]
        cancel.rect = pygame.Rect(0, 0, 190, 42)
        cancel.rect.midtop = (x + w // 2, y + 4)

    def move(self, d):
        n = len(self.rows)
        i = self.index
        for _ in range(n):
            i = (i + d) % n
            if self.rows[i].enabled or self.rows[i].kind == "retreat":
                # Let pad users inspect the reason why Retreat is blocked.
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
        if r.kind == "use_power":
            actions = r.value
            return ("act", actions[0]) if len(actions) == 1 else ("power_choices", actions)
        return ("act", r.value)

    def draw(self, s, now):
        t = (now - self.t0) / 300.0
        dim_picker_backdrop(s, min(1.0, t * 2))
        light, mid, dark = pal(self.typ)
        cr = lerp_rect(self.start, self.card_rect, ease_back(t))
        tilt = -7 * ease_out(t)
        # Glow follows the same position and angle as the card. Pulse opacity
        # rather than regenerating a large blurred sprite with every animation tick.
        k = (math.sin(now / 300.0) + 1) / 2
        glow(s, cr, mid, 33, ease_out(t) * (0.70 + 0.20 * k), angle=tilt,
             shape=self.card_rect.size if t >= 1 else None)
        card = card_surface(self.mon.card)
        if t >= 1:
            if not hasattr(self, "_resting_card"):
                self._resting_card = pygame.transform.rotate(card, -7)
            rot = self._resting_card
        else:
            if cr.size != card.get_size():
                card = pygame.transform.scale(card, cr.size)
            rot = pygame.transform.rotate(card, tilt)
        s.blit(rot, rot.get_rect(center=cr.center))
        if t >= 2.2:          # still use the HD scan once the animation has settled
            hd_inner(s, self.mon.card, cr, angle=tilt)
        if 0.6 < t < 2.2:
            shine(s, rot.get_rect(center=cr.center), (t - 0.6) / 1.6)
        if self.mon.damage:
            U.text(s, "-%d" % self.mon.damage, (cr.right - 2, cr.y - 6), U.F32, (255, 90, 80), right=True, shadow=U.BLACK)
        fade = min(1.0, max(0.0, (t - 0.3) * 2.5))
        dx = int((1 - fade) * 40)
        # title pill: the energy badge in a ring, then the words in a dark pill with a gold edge
        title_font = U.F32.fit_width(self.title, 245, min_size=18) if pixel_font.SIZE else U.F32
        tr = pygame.Rect(0, 0, title_font.size(self.title)[0] + 72, 44)
        tr.midtop = (self.rows[0].rect.centerx + dx + 10, self.title_y)
        if pixel_font.SIZE:
            tr.x = min(tr.x, s.get_width()-tr.w-5)
        pill(s, tr.inflate(-20, 0).move(10, 0), (14, 18, 34), (232, 184, 60))
        pygame.draw.circle(s, (232, 184, 60), (tr.x + 22, tr.centery), 27)
        pygame.draw.circle(s, (14, 18, 34), (tr.x + 22, tr.centery), 23)
        s.blit(U.energy_icon(self.typ or "Colorless", 32), (tr.x + 6, tr.centery - 16))
        italic(s, self.title, (tr.x + 56, tr.centery - 16), title_font, (248, 248, 240))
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
                x += max(40, U.F24.size('Free')[0]+7) if pixel_font.SIZE else 40
            nx = x + 8 if r.cost or r.kind in ("attack", "retreat") else rr.x + 18
            label_w = rr.right - nx - (70 if r.right else 12)
            colr = (248, 248, 240) if r.enabled else (170, 170, 176)
            sub = ("Not enough Energy" if r.kind == "attack" and not r.enabled and "Energy" in r.note else r.note)
            sub_col = (210, 214, 220)
            if r.tag:                       # weakness / resistance: said under the name, in its colour
                sub = r.tag + ("  -  " + sub if sub else "")
                sub_col = r.tag_col
            import display
            if pixel_font.SIZE:
                # Slanted text needs extra width for the shadow and lean.
                w = max(1, label_w - 12)
                if sub:
                    f = U.F32.at_most(w, rr.h//2, r.label, min_size=14)
                    sf = U.F24.at_most(w+6, rr.h//2, sub, min_size=14)
                    italic(s, U.fit(r.label, f, w), (nx, rr.y+2), f, colr)
                    U.text(s, U.fit(sub, sf, w+6), (nx, rr.centery), sf, sub_col)
                else:
                    f = U.F32.at_most(w, rr.h-6, r.label, min_size=16)
                    italic(s, U.fit(r.label, f, w), (nx, rr.centery-f.get_height()//2), f, colr)
            elif display.eff_mode() == 3:
                # Fit one or two full printed-name lines when possible; use
                # larger pixel lettering for short actions and effects.
                line_fonts = (U.F32, U.F24) if rr.h >= 44 else (U.F24,)
                if not sub and rr.h >= 42:
                    font, labels = U.name_lines(r.label, line_fonts, max(1, label_w), max_lines=2)
                    if len(labels) > 2 or any(font.size(label)[0] > label_w for label in labels):
                        labels = [U.fit(r.label, U.F24, label_w)]
                        font = U.F24
                    step = 26 if font is U.F32 else 20
                    top = rr.centery - (step * (len(labels)-1) + font.get_height())//2
                    for row_i, label in enumerate(labels):
                        italic(s, label, (nx, top + step*row_i), font, colr)
                else:
                    font = next((f for f in line_fonts if f.size(r.label)[0] <= label_w
                                 and (not sub or rr.h >= 56 or f is U.F24)), U.F24)
                    if sub:
                        sub_font = U.F32 if rr.h >= 66 and U.F32.size(sub)[0] <= label_w else U.F24
                        step = 28 if font is U.F32 or sub_font is U.F32 else 19
                        ny = rr.centery - step
                        italic(s, U.fit(r.label, font, label_w), (nx, ny), font, colr)
                        U.text(s, U.fit(sub, sub_font, label_w), (nx, ny + step + 1), sub_font, sub_col)
                    else:
                        italic(s, U.fit(r.label, font, label_w), (nx, rr.centery-font.get_height()//2), font, colr)
            else:
                two_line = 19 if rr.h < 52 else 26
                ny = rr.centery - (two_line if sub else 13)
                italic(s, U.fit(r.label, U.F24, label_w), (nx, ny), U.F24, colr)
                if sub:
                    U.text(s, U.fit(sub, U.F24, label_w), (nx, ny + two_line + 1), U.F24, sub_col)
            if r.right:
                dcol = r.tag_col if r.tag else (248, 248, 240)
                df = U.F32.at_most(52, rr.h-6, r.right, min_size=16) if pixel_font.SIZE else U.F32
                italic(s, r.right, (rr.right - 14 - df.size(r.right)[0], rr.centery - 17), df,
                       dcol if r.enabled else (190, 190, 196))
            if sel and t > 1:          # a swoosh runs along the chosen row
                kk = ((now - self.t0) % 1300) / 1300.0
                sw = pygame.Surface((30, rr.h - 8), pygame.SRCALPHA)
                sw.fill((255, 255, 255, 40))
                s.blit(sw, (rr.x + int(kk * (rr.w - 30)), rr.y + 4))
        cur = self.rows[self.index]
        info_panel(s, cur.help or "What will you do?", self.mon)


def effect_canvas(s):
    """Return the canvas and origin of a centered popup's local coordinates."""
    if expanded() and s.get_parent() is not None:
        return s.get_abs_parent(), s.get_abs_offset()
    return s, (0, 0)


def dim_picker_backdrop(s, alpha=1.0):
    """One uniform pass on the whole visible board; don't distort or blur its pixels."""
    target, _ = effect_canvas(s)
    shade = 153 - int(38 * alpha)
    target.fill((shade,) * 3, special_flags=pygame.BLEND_RGB_MULT)


@lru_cache(maxsize=36)
def _halo(size, col, spread, angle):
    """A narrow rounded halo mask, generated once at low resolution."""
    step = 4
    w, h = (max(2, (n + step - 1) // step) for n in size)
    pad = max(4, (spread * 2 + step - 1) // step)
    rect = pygame.Rect(pad, pad, w, h)
    small = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
    for r in range(pad, -1, -1):
        strength = int(182 * (1 - r / pad) ** 1.9)
        if strength:
            pygame.draw.rect(small, col + (strength,), rect.inflate(r * 2, r * 2), border_radius=2 + r)
    full = pygame.transform.smoothscale(small, (small.get_width() * step, small.get_height() * step))
    return pygame.transform.rotate(full, angle) if angle else full


def glow(s, rect, col, spread, alpha=1.0, angle=0, shape=None):
    """Center the halo on the card; only the actual viewport can clip it."""
    if alpha <= 0:
        return
    rect = pygame.Rect(rect)
    colour = tuple(col)[:3]
    # During entry, quantize dimensions to the pixel grid; once settled
    # exactly match the framed card's dimensions.
    size = tuple(shape) if shape else tuple(max(8, (n + 4) // 8 * 8) for n in rect.size)
    # Keep angle steps small and avoid work when the card is at rest.
    halo = _halo(size, colour, int(spread), round(angle))
    halo.set_alpha(round(255 * min(alpha, 1)))
    target, (dx, dy) = effect_canvas(s)
    target.blit(halo, halo.get_rect(center=(rect.centerx + dx, rect.centery + dy)))


@lru_cache(maxsize=80)
def _pill_surface(size, fill, edge, width, alpha):
    w, h = size
    rad = min(h // 2, 22)
    surf = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(surf, fill + (alpha,), surf.get_rect(), border_radius=rad)
    pygame.draw.rect(surf, edge + (255,), surf.get_rect(), width, border_radius=rad)
    return surf


def pill(s, rect, fill, edge, width=2, alpha=255):
    rect = pygame.Rect(rect)
    s.blit(_pill_surface(rect.size, tuple(fill), tuple(edge), width, alpha), rect.topleft)


@lru_cache(maxsize=270)
def _italic_surface(txt, font, col, size, bold):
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
        out.blit(img, (off + 1, y), (0, y, w, 1))
    return out


def italic(s, txt, pos, font, col):
    """Draw the cached slanted label and shadow."""
    s.blit(_italic_surface(txt, font, tuple(col), pixel_font.SIZE, pixel_font.BOLD), pos)


class CardView:
    """A read-only card sheet: left/right changes tab; tap or swipe changes card."""
    zoomview = True
    card_rect = pygame.Rect(20, 104, 224, 310)
    panel_rect = pygame.Rect(258, 20, 364, 486)
    prev_rect = pygame.Rect(20, 435, 68, 42)
    next_rect = pygame.Rect(176, 435, 68, 42)
    back_rect = pygame.Rect(244, 520, 152, 38)

    use_rect = pygame.Rect(453, 520, 169, 38)

    def __init__(self, cards, index, start_rect=None, powers=(), show_power=False):
        self.cards, self.index = cards, index
        self.powers = powers
        self.t0 = pygame.time.get_ticks()
        self.start = pygame.Rect(start_rect) if start_rect else None
        self.swipe_from = None
        self.section = self.page = 0
        self._sections = self.sections()
        if show_power:
            self.section = next((i for i, (name, _) in enumerate(self._sections) if name == "Power"), 0)
        audio.sfx("select")

    def sections(self):
        import tcg.text as T
        c, mon, help_text, _r = self.cards[self.index]
        if not c or c.kind != "pokemon":
            return [("Details", [("", T.clean((c.text if c else "") or help_text), (), "")])]
        data = [("Stats", [])]
        if c.attacks:
            data.append(("Attacks", [(T.clean(a.name), T.clean(a.text or "No extra effect."),
                                      a.cost or (), T.clean(str(a.damage or ""))) for a in c.attacks]))
        notice = power_notice(c, mon)
        if notice:
            name, state = notice
            data.append(("Power", [(name, T.clean(c.power.text or "No description available."), (), state)]))
        if mon is not None:
            statuses = ", ".join(T.t("st." + st) for st in mon.conditions()) or "None"
            attached = ", ".join(T.clean(T.card_name(e)) for e in mon.energy) or "None"
            tools = ", ".join(T.clean(T.card_name(t.card)) for t in mon.tools) or "None"
            data.append(("In play", [("Status", statuses, (), ""), ("Attached Energy", attached, (), ""),
                                     ("Tools", tools, (), "")]))
        return data

    def tabs(self):
        w = (self.panel_rect.w - 24) // len(self._sections)
        return [pygame.Rect(270 + i * w, 83, w - 4, 42) for i in range(len(self._sections))]

    def flip(self, d):
        if len(self.cards) > 1:
            self.index = (self.index + d) % len(self.cards)
            current = self._sections[self.section][0]
            self._sections = self.sections()
            self.section = next((i for i,s in enumerate(self._sections) if s[0] == current), 0)
            self.page = 0
            self.start = None
            self.t0 = pygame.time.get_ticks() - 300
            audio.sfx("move")

    def select_section(self, index):
        if index != self.section:
            self.section, self.page = index, 0
            audio.sfx("move")

    @staticmethod
    def reader_style():
        # In portrait the card reader is a phone-sized 10:9 page, not a
        # miniature widescreen board. Keep the original pixel font and wrap
        # the complete effect into more pages instead of ever shrinking it.
        import display
        upright = display.eff_mode() == 3
        font, step, count = (U.F32, 36, 5) if upright else (U.F24, 29, 7)
        if pixel_font.SIZE:
            step = max(step, font.get_height() + 4)
            count = max(1, 1 + (440 - (232 if upright else 228) - font.get_height()) // step)
        return font, step, count

    def sheet_rows(self):
        rows = []
        font, _, page_lines = self.reader_style()
        for heading, text, cost, side in self._sections[self.section][1]:
            lines = []
            for line in U.wrap(text, font, 328):
                # A long unbroken card name/rule token must also fit the panel.
                while font.size(line)[0] > 328:
                    end = 1
                    while end < len(line) and font.size(line[:end + 1])[0] <= 328:
                        end += 1
                    lines.append(line[:end])
                    line = line[end:]
                lines.append(line)
            for off in range(0, max(1, len(lines)), page_lines):
                rows.append((heading + (" (cont.)" if off else "") if heading else "",
                             lines[off:off + page_lines], cost if not off else (), side if not off else ""))
        # Orientation may change live; retain a valid page after reflowing.
        self.page = max(0, min(self.page, len(rows) - 1))
        return rows

    def available_power(self):
        card, mon, _, _ = self.cards[self.index]
        if self._sections[self.section][0] != "Power" or mon is None:
            return ()
        return tuple(a for a in self.powers if a.target is mon and a.pkind == card.powerKind)

    def use_power(self, actions):
        audio.sfx("select")
        return ("act", actions[0]) if len(actions) == 1 else ("power_choices", actions)

    def handle(self, presses, taps, swipe=None):
        for b in presses:
            if b in ("left", "right"):
                self.select_section((self.section + (-1 if b == "left" else 1)) % len(self._sections))
            elif b in ("cancel", "start"):
                return ("cancel",)
            elif b == "affirm":
                pages = len(self.sheet_rows())
                actions = self.available_power()
                if pages > 1 and (not actions or self.page < pages - 1):
                    self.page = (self.page + 1) % pages
                elif actions:
                    return self.use_power(actions)
                else:
                    return ("cancel",)
        if swipe:
            self.flip(-1 if swipe > 0 else 1)
            return None
        for pos in taps:
            if self.back_rect.collidepoint(pos):
                return ("cancel",)
            actions = self.available_power()
            if actions and self.use_rect.collidepoint(pos):
                return self.use_power(actions)
            if len(self.cards) > 1 and self.prev_rect.collidepoint(pos):
                self.flip(-1)
            elif len(self.cards) > 1 and self.next_rect.collidepoint(pos):
                self.flip(1)
            else:
                for i, r in enumerate(self.tabs()):
                    if r.collidepoint(pos):
                        self.select_section(i)
                        break
                else:
                    pages = len(self.sheet_rows())
                    if pages > 1 and self.panel_rect.collidepoint(pos) and pos[1] >= 438:
                        self.page = (self.page + 1) % pages
        return None

    def draw(self, s, now):
        import tcg.text as T
        import display
        dim_picker_backdrop(s, 1.0)
        c, mon, _help, _r = self.cards[self.index]
        t = (now - self.t0) / 300.0
        cr = lerp_rect(self.start, self.card_rect, ease_out(t)) if self.start else self.card_rect
        color = pal(getattr(c, "type", None))[1]
        glow(s, cr, color, 16, min(0.7, ease_out(t)), shape=self.card_rect.size if t >= 1 else None)
        draw_card(s, c, cr, hd=t >= 1)
        gold, paper, muted = (244, 212, 115), (244, 244, 250), (174, 194, 222)
        if len(self.cards) > 1:
            for r, txt in ((self.prev_rect, "<"), (self.next_rect, ">")):
                pill(s, r, (28, 35, 70), gold)
                U.text(s, txt, (r.centerx, r.y + 3), U.F32, paper, center=True)
            U.text(s, "%d/%d" % (self.index + 1, len(self.cards)), (132, 443), U.F24, muted, center=True)
        pill(s, self.panel_rect, (17, 22, 43), gold, 3)
        name = T.clean(T.card_name(c)) if c else "Card"
        nf = U.F40.fit_width(name, 296, min_size=24) if pixel_font.SIZE else U.F40
        U.text(s, U.fit(name, nf, 296), (274, 29), nf, paper)
        if c and c.kind == "pokemon":
            s.blit(U.energy_icon(c.type, 32), (578, 36))
        for i, r in enumerate(self.tabs()):
            selected = i == self.section
            power_tab = self._sections[i][0] == "Power"
            fill = (52, 62, 132) if selected else (65, 39, 97) if power_tab else (26, 32, 59)
            pill(s, r, fill, gold if selected or power_tab else (73, 89, 125))
            tf = U.F24.at_most(r.w-8, r.h-10, self._sections[i][0], min_size=14) if pixel_font.SIZE else U.F24
            U.text(s, U.fit(self._sections[i][0], tf, r.w - 8), (r.centerx, r.y + 8),
                   tf, gold if power_tab and not selected else paper if selected else muted, center=True)
        if self._sections[self.section][0] == "Stats":
            stage = ("Basic", "Stage 1", "Stage 2")[max(0, min(2, c.stage or 0))]
            hp = ("%d/%d" % (mon.hp_left, mon.max_hp)) if mon else str(c.hp)
            rc = len(c.retreat) if isinstance(c.retreat, (tuple, list)) else c.retreat or 0
            stats = [("Type", c.type, c.type), ("Stage", stage, None), ("HP", hp, None),
                     ("Weakness", c.weakness or "None", c.weakness), ("Resistance", c.resistance or "None", c.resistance),
                     ("Retreat", str(rc) if rc else "Free", "Colorless" if rc else None)]
            for i, (key,value,typ) in enumerate(stats):
                r = pygame.Rect(273 + (i%2)*170, 142 + (i//2)*90, 160, 78)
                pill(s, r, (27, 35, 64), (70, 85, 122))
                U.text(s, key, (r.x + 10, r.y + 8), U.F24, muted)
                if typ:
                    s.blit(U.energy_icon(typ, 24), (r.x + 10, r.y + 44))
                vx = r.x + (40 if typ else 10)
                vf = U.F32.at_most(r.right-vx-6, r.h-41, value, min_size=16) if pixel_font.SIZE else U.F32
                U.text(s, U.fit(value, vf, r.right-vx-6), (vx, r.y + 39), vf, paper)
            if c.evolvesFrom:
                U.text(s, U.fit("Evolves from " + T.clean(c.evolvesFrom), U.F24, 328), (277, 423), U.F24, gold)
        else:
            rows = self.sheet_rows()
            if rows:
                heading, lines, cost, side = rows[self.page]
                font, line_h, page_lines = self.reader_style()
                upright = display.eff_mode() == 3
                if heading:
                    hfonts = (U.F32, U.F24, U.F24.fixed(), U.F16) if pixel_font.SIZE else (U.F32, U.F24)
                    hfont, hlines = U.name_lines(heading, hfonts, 328, max_lines=2)
                    if pixel_font.SIZE and len(hlines) > 2:
                        hfont = U.F24.fit_width(heading, 322, min_size=12)
                        hlines = [U.fit(heading, hfont, 322)]
                    if upright:
                        for i, line in enumerate(hlines):
                            U.text(s, line, (277, 137 + i * 32), hfont, gold)
                    else:
                        hf = U.F32.fit_width(heading, 322, min_size=16) if pixel_font.SIZE else U.F32
                        U.text(s, U.fit(heading, hf, 322), (277, 146), hf, gold)
                x = 277
                for typ in cost:
                    s.blit(U.energy_icon(typ, 24), (x, 205 if upright else 190))
                    x += 29
                if side:
                    U.text(s, side, (595, 203 if upright else 188), U.F24, muted, right=True)
                body_y = (232 if heading else 156) if upright else 228
                for i, line in enumerate(lines):
                    U.text(s, line, (277, body_y + i * line_h), font, paper)
                if len(rows) > 1:
                    r = pygame.Rect(276, 440, 330, 43)
                    pill(s, r, (42, 54, 105), gold)
                    U.text(s, "Next  %d/%d" % (self.page + 1, len(rows)), (r.centerx, 450), U.F24, paper, center=True)
        pill(s, self.back_rect, (39, 70, 156), gold)
        U.text(s, "Back", (self.back_rect.centerx, self.back_rect.y + 4), U.F24, paper, center=True)
        if self.available_power():
            pill(s, self.use_rect, (32, 98, 59), gold)
            U.text(s, "Use Power", (self.use_rect.centerx, self.use_rect.y + 4), U.F24, paper, center=True)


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
        full, (ox, oy) = effect_canvas(s)
        backdrop(full, 0.75 * a)
        center = (self.spot.centerx + ox, self.spot.centery + oy)
        energy_circle(full, center, 190, self.typ, now, int(255 * a))
        # Extend the rays past the viewport instead of cutting them at the popup's edges.
        light, mid, dark = pal(self.typ)
        if a > 0.1:
            rays = pygame.Surface(full.get_size(), pygame.SRCALPHA)
            cx, cy = center
            radius = (math.hypot(max(cx, full.get_width() - cx), max(cy, full.get_height() - cy))
                      if expanded() else 520)
            for i in range(16):
                ang = now / 3000.0 + i * math.tau / 16
                pts = [(cx, cy), (cx + math.cos(ang - 0.06) * radius, cy + math.sin(ang - 0.06) * radius),
                       (cx + math.cos(ang + 0.06) * radius, cy + math.sin(ang + 0.06) * radius)]
                pygame.draw.polygon(rays, light + (int(28 * a),), pts)
            full.blit(rays, (0, 0))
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
    """Prize cards fan out. Hidden cards flip on selection; revealed ones stay face up."""
    zoomview = True
    W, H = 96, 132
    RISE, FLIP, SHOW = 300, 420, 650

    def __init__(self, cards, ids, *, face_up=False):
        self.cards, self.ids = cards, ids          # the real cards (for the reveal) and the engine's option ids
        self.face_up = face_up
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
        dim_picker_backdrop(s, min(1.0, t * 2))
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
            img = U.card_image(self.cards[i], (self.W, self.H)) if self.face_up else back
            s.blit(img, rr.topleft)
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
            if self.face_up:
                face, sx = card, 1.0
            elif dt < self.RISE:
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
        if self.face_up and self.chosen is None:
            import tcg.text as T
            info_panel(s, T.clean(T.card_name(self.cards[self.index])) + " - select and confirm.")
        else:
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
    import display
    upright = display.eff_mode() == 3
    if mon is not None:
        left = pygame.Rect(rect.x + 18, rect.y + 10, 206 if upright else 300, rect.h - 20)
        mf = U.F32.at_most(left.w-12, 34 if upright else 44, T.clean(mon.name), min_size=18) if pixel_font.SIZE else U.F32
        italic(s, U.fit(T.clean(mon.name), mf, left.w-12 if pixel_font.SIZE else left.w), (left.x, left.y), mf, (248, 248, 240))
        frac = max(0.0, min(1.0, mon.hp_left / max(1, mon.max_hp)))
        col = (88, 208, 96) if frac > 0.5 else ((240, 200, 48) if frac > 0.2 else (232, 72, 64))
        bar = pygame.Rect(left.x, left.y + (34 if upright else 44), 98 if upright else 170, 16)
        pygame.draw.rect(s, (40, 44, 64), bar, border_radius=8)
        if frac > 0:
            pygame.draw.rect(s, col, (bar.x, bar.y, max(8, int(bar.w * frac)), bar.h), border_radius=8)
        pygame.draw.rect(s, (8, 16, 32), bar, 2, border_radius=8)
        hp_label = "%d/%d HP" % (mon.hp_left, mon.max_hp)
        hp_font = U.F32 if upright and U.F32.size(hp_label)[0] <= left.right-bar.right-10 else U.F24
        if pixel_font.SIZE:
            hp_font = hp_font.fit_width(hp_label, left.right-bar.right-8, min_size=14)
        U.text(s, hp_label, (bar.right + 8, bar.y - 6), hp_font, (230, 232, 244))
        ex = left.x
        types = list(getattr(mon, "energy_types", []) or [])
        if types:
            for typ in types[:8]:
                s.blit(U.energy_icon(typ, 20 if upright else 26), (ex, left.y + (55 if upright else 70)))
                ex += 23 if upright else 29
        else:
            U.text(s, "No Energy", (ex, left.y + (55 if upright else 70)), U.F24, (160, 164, 190))
        conds = [c.capitalize() for c in mon.conditions()]
        if conds:
            U.text(s, U.fit(", ".join(conds), U.F24, left.w) if upright else ", ".join(conds),
                   (left.x if upright else left.x + 140, left.y + (77 if upright else 70)), U.F24, (250, 130, 120))
        pygame.draw.line(s, (70, 76, 120), (left.right + 8, rect.y + 14), (left.right + 8, rect.bottom - 14), 2)
        tx = left.right + 24
    if pixel_font.SIZE:
        message = T.clean(text or "")
        width, height = rect.right - tx - 18, rect.h-18
        for f in (U.F32, U.F24, U.F24.fixed(), U.F16):
            step = f.get_height()+2
            lines = U.wrap(message, f, width)
            capacity = max(1, 1+(height-f.get_height())//step)
            if len(lines) <= capacity:
                break
        if len(lines) > capacity:
            lines = lines[:capacity]
            lines[-1] = U.fit(lines[-1]+" ...", f, width)
        for i, line in enumerate(lines):
            U.text(s, U.fit(line, f, width), (tx, rect.y+8+i*step), f, (236,238,248))
        return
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
        n = len(cards)
        self.index = n if bench else 0   # confirm the preselected Bench with one press
        self.t0 = pygame.time.get_ticks()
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
        dim_picker_backdrop(s, min(1.0, t * 2))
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
            if on:
                import board_gbc as B
                B.pointer(s, (self.done_rect.centerx, self.done_rect.top - 2), down=True, px=2)
        cur = self.cards[self.index] if self.index < len(self.cards) else None
        if cur is not None:
            help_ = T.clean(T.card_name(cur)) + (": tap to put it on or off the Bench." if self.bench else
                                                  ": tap it to make it your Active Pokemon.")
        else:
            help_ = "Start the duel with these Pokemon on your Bench."
        info_panel(s, help_)
