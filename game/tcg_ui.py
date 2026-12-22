"""Shared drawing and menu code for the duel screen, the deck editor and the menus.

Boxes use the author's dialogue style (white box, blue border); text uses the
Pokemon Emerald pixel font at multiples of 8 px so it stays crisp.
"""
import collections
import os
import pygame

import key_mappings
import pixel_font
from android_paths import image_exists

pygame.font.init()
FONT_PATH = os.path.join("assets", "pokemon-emerald.otf")
F16 = pixel_font.Font(FONT_PATH, 16)
F24 = pixel_font.Font(FONT_PATH, 24)
F32 = pixel_font.Font(FONT_PATH, 32)
F40 = pixel_font.Font(FONT_PATH, 40)

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREY = (140, 140, 140)
LIGHT = (225, 225, 235)
BLUE = (0, 0, 200)
LIGHT_BLUE = (125, 125, 255)
NAVY = (30, 30, 225)
RED = (210, 40, 40)
GREEN = (40, 170, 70)
GOLD = (240, 190, 40)
DARK = (24, 24, 40)

SCREEN_W, SCREEN_H = 640, 576


def box(surface, rect, fill=WHITE, border=BLUE, inner=LIGHT_BLUE, width=6):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surface, fill, rect.inflate(-8, -8))
    pygame.draw.rect(surface, border, rect, width=width)
    pygame.draw.rect(surface, inner, rect.inflate(-4, -4), width=2)
    return rect


def dark_box(surface, rect, alpha=210):
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    s.fill((16, 16, 32, alpha))
    surface.blit(s, rect.topleft)
    pygame.draw.rect(surface, LIGHT_BLUE, rect, width=2)
    return rect


PACK_SHADE_ALPHA = 200


def dim(surface, alpha=150):
    s = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    s.fill((0, 0, 0, alpha))
    surface.blit(s, (0, 0))


_text_cache = {}


def render(s, font=F24, color=BLACK):
    key = (s, id(font), color, pixel_font.BOLD, pixel_font.SIZE)
    img = _text_cache.get(key)
    if img is None:
        if len(_text_cache) > 2000:
            _text_cache.clear()
        img = font.render(s, False, color)
        _text_cache[key] = img
    return img


def text(surface, s, pos, font=F24, color=BLACK, center=False, right=False, shadow=None):
    img = render(s, font, color)
    x, y = pos
    if center:
        x -= img.get_width() // 2
    if right:
        x -= img.get_width()
    if shadow:
        surface.blit(render(s, font, shadow), (x + 2, y + 2))
    surface.blit(img, (x, y))
    return img.get_width()


def wrap(s, font, width):
    lines = []
    for para in str(s).split("\n"):
        cur = ""
        for word in para.split(" "):
            test = word if not cur else cur + " " + word
            if font.size(test)[0] <= width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def name_lines(name, fonts, width, max_lines=2, *, scale=1):
    """Keep the complete name, wrapping at spaces before shrinking the type.

    fonts lists pixel fonts largest first. Only a single unbreakable token
    wider than the smallest font gets broken at a character boundary.
    """
    clean = " ".join(str(name).split())
    if not clean:
        return fonts[0], [""]
    for font in fonts:
        lines = wrap(clean, font, width // scale)
        if len(lines) <= max_lines and all(font.size(line)[0] * scale <= width for line in lines):
            return font, lines
    # A very narrow layout or a long unbroken name: preserve every glyph.
    font = fonts[-1]
    lines, cur = [], ""
    for word in clean.split():
        candidate = (cur + " " + word).strip()
        if font.size(candidate)[0] * scale <= width:
            cur = candidate
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for ch in word:
            if cur and font.size(cur + ch)[0] * scale > width:
                lines.append(cur)
                cur = ""
            cur += ch
    if cur:
        lines.append(cur)
    return font, lines


def fit(s, font, width):
    """Cut a line to fit `width`, ending in '..' when cut."""
    if font.size(s)[0] <= width:
        return s
    while s and font.size(s + "..")[0] > width:
        s = s[:-1]
    return s + ".."


# ---------------------------------------------------------------- card images
_card_cache = {}
_raw_cache = {}
CARD_BACK = os.path.join("assets", "cardback.png")


_hd_cache = collections.OrderedDict()
_hd_raw = collections.OrderedDict()   # the full HD scans, for scaling again
HD_LOADS = [2]   # HD scans read from disk per frame (display._draw_hd refills it)


def card_image_hd(card, size, dim=False):
    """Card art at `size` from the HD scans (assets/cards_hd, 480x660) when there is one.
    Least-recently-used caches: the deck editor shows more cards at once than the old cache held,
    which emptied it and reloaded every card from disk each frame (lag, user 2026-12-17)."""
    path = card.img if card is not None else CARD_BACK
    key = (path, tuple(size), bool(dim))
    img = _hd_cache.get(key)
    if img is not None:
        _hd_cache.move_to_end(key)
        return img
    if dim:
        base = card_image_hd(card, size)
        img = base.copy()
        img.fill((130, 130, 130), special_flags=pygame.BLEND_MULT)
        if (path, tuple(size), False) not in _hd_cache:
            return img                     # still the small art this frame: don't keep it
    else:
        raw = _hd_raw.get(path)
        if raw is None and HD_LOADS[0] <= 0:
            return card_image(card, tuple(size))   # loaded on a later frame, so scrolling never stalls
        if raw is None:
            HD_LOADS[0] -= 1
            hd = path.replace("assets/cards/", "assets/cards_hd/")
            try:
                raw = pygame.image.load(hd if image_exists(hd) else path).convert()
            except (pygame.error, FileNotFoundError):
                return card_image(card, size)
            _hd_raw[path] = raw
            while len(_hd_raw) > 16:
                _hd_raw.popitem(last=False)
        else:
            _hd_raw.move_to_end(path)
        img = pygame.transform.smoothscale(raw, tuple(size))
    _hd_cache[key] = img
    while len(_hd_cache) > 160:
        _hd_cache.popitem(last=False)
    return img


def card_image(card, size):
    """Card art at `size` (w, h); card=None gives the card back."""
    path = card.img if card is not None else CARD_BACK
    key = (path, size)
    img = _card_cache.get(key)
    if img is None:
        raw = _raw_cache.get(path)
        if raw is None:
            try:
                raw = pygame.image.load(path).convert()
            except (pygame.error, FileNotFoundError):
                raw = pygame.Surface((240, 330))
                raw.fill(GREY)
            _raw_cache[path] = raw
        img = pygame.transform.smoothscale(raw, size)
        _card_cache[key] = img
    return img


# ---------------------------------------------------------------- energy icons
_ICON_FILES = {"Fire": "fire symbol.png", "Grass": "leaf symbol.png", "Water": "water symbol.png",
               "Lightning": "lightning symbol.png", "Psychic": "psychic symbol.png", "Fighting": "fighting symbol.png",
               "Darkness": "darkness symbol.png", "Metal": "metal symbol.png", "DCE": "double colorless symbol.png"}
_icon_cache = {}


# the energy symbols are the title screen's pixel coins (assets/title/energy_<type>_16.png, user 2026-12-16:
# "use the ones the intro uses"), blown up with whole pixels; Colorless is drawn here in the same style
_TITLE_ICON = {"Fire": "fire", "Grass": "leaf", "Water": "water", "Lightning": "lightning", "Psychic": "psychic",
               "Fighting": "fighting", "Darkness": "darkness", "Metal": "metal"}
_COLORLESS = [
    "......aaaa......",
    "....aabbbbaa....",
    "...abecccccba...",
    "..abcccddcccba..",
    ".abccccddccccba.",
    ".abccccddccccba.",
    "abcddddddddddcba",
    "abccddddddddccba",
    "abcccddddddcccba",
    "abccdddccdddccba",
    "abcddccccccddcba",
    ".abdccccccccdba.",
    ".abccccccccccba.",
    "..abccccccccba..",
    "...aabbbbbbaa...",
    "......aaaa......",
]
_COLORLESS_INK = {"a": (70, 72, 88), "b": (150, 152, 168), "c": (236, 236, 242), "d": (120, 122, 140),
                  "e": (255, 255, 255)}


def _colorless16():
    img = pygame.Surface((16, 16), pygame.SRCALPHA)
    for y, row in enumerate(_COLORLESS):
        for x, ch in enumerate(row):
            if ch in _COLORLESS_INK:
                img.set_at((x, y), _COLORLESS_INK[ch])
    return img


def energy_icon(typ, size=20):
    key = (typ, size)
    img = _icon_cache.get(key)
    if img is None:
        t = _TITLE_ICON.get(typ)
        try:
            base = pygame.image.load(os.path.join("assets", "title", "energy_%s_16.png" % t)).convert_alpha() \
                if t else _colorless16()
        except Exception:
            base = _colorless16()
        k = max(1, round(size / 16))
        img = pygame.transform.scale(base, (16 * k, 16 * k))
        if img.get_width() != size:
            img = pygame.transform.scale(base, (size, size))
        _icon_cache[key] = img
    return img


def energy_row(surface, types, pos, size=20, gap=2, max_w=None):
    x, y = pos
    for i, t in enumerate(types):
        if max_w and x + size > pos[0] + max_w:
            text(surface, "+%d" % (len(types) - i), (x, y + size // 2 - 8), F16, WHITE)
            break
        surface.blit(energy_icon(t, size), (x, y))
        x += size + gap
    return x


# ---------------------------------------------------------------- input
class Input:
    """Turns pygame events into button presses, with key repeat for the arrows
    (only the arrows: holding A must not repeat) and mouse/touch taps."""
    DELAY, RATE = 320, 80

    def __init__(self):
        self.held_since = {}
        self.last_repeat = {}

    def read(self, event_list):
        presses, taps, moves = [], [], []
        now = pygame.time.get_ticks()
        for e in event_list:
            if e.type == pygame.KEYDOWN:
                b = key_mappings.button_of(e.key)
                if b:
                    presses.append(b)
                    if b in ("up", "down", "left", "right"):
                        self.held_since[b] = now
                        self.last_repeat[b] = now
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                taps.append(e.pos)
            elif e.type == pygame.MOUSEMOTION and e.buttons and e.buttons[0]:
                moves.append(e.pos)
            elif e.type == pygame.MOUSEWHEEL:
                presses.append("up" if e.y > 0 else "down")
        keys = pygame.key.get_pressed()
        for b in ("up", "down", "left", "right"):
            if key_mappings.held(keys, b):
                t0 = self.held_since.get(b)
                if t0 is None:
                    self.held_since[b] = now
                    self.last_repeat[b] = now
                elif now - t0 > self.DELAY and now - self.last_repeat[b] > self.RATE:
                    self.last_repeat[b] = now
                    presses.append(b)
            else:
                self.held_since.pop(b, None)
        return presses, taps


class Entry:
    def __init__(self, label, value=None, enabled=True, card=None, mon=None, right="", icons=None, help="", color=None):
        self.label = label
        self.value = value
        self.enabled = enabled
        self.card = card
        self.mon = mon
        self.right = right
        self.icons = icons or []
        self.help = help
        self.color = color
        self.check = None   # True/False draws a tick box in front of the label


class ListMenu:
    """A vertical list with a cursor. handle() returns ("select", entry), ("cancel", None),
    ("left"/"right", entry) or None."""

    def __init__(self, entries, title="", cancel=True, row_h=34, font=F24, index=0, wrap=True):
        self.entries = entries
        self.wrap = wrap   # False: the cursor stops at the first and last rows
        self.title = title
        self.cancel = cancel
        self.row_h = row_h
        self.font = font
        self.index = max(0, min(index, len(entries) - 1)) if entries else 0
        self.top = 0
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.rows = []

    @property
    def current(self):
        return self.entries[self.index] if self.entries else None

    def move(self, d):
        """Move the cursor; True if it moved."""
        if not self.entries:
            return False
        old = self.index
        if self.wrap:
            self.index = (self.index + d) % len(self.entries)
        else:
            self.index = max(0, min(len(self.entries) - 1, self.index + d))
        return self.index != old

    def handle(self, presses, taps):
        r = self._handle(presses, taps)
        if r:
            import audio
            audio.sfx({"select": "select", "cancel": "back"}.get(r[0], "move"))
        return r

    def _handle(self, presses, taps):
        import audio
        for b in presses:
            if b in ("up", "down"):
                if self.move(-1 if b == "up" else 1):
                    audio.sfx("move")
            elif b in ("left", "right"):
                return (b, self.current)
            elif b == "affirm" and self.current:
                if self.current.enabled:
                    return ("select", self.current)
                audio.sfx("error")
            elif b == "cancel" and self.cancel:
                return ("cancel", None)
        for pos in taps:
            for i, r in self.rows:
                if r.collidepoint(pos):
                    if self.index == i and self.entries[i].enabled:
                        return ("select", self.entries[i])
                    self.index = i
                    audio.sfx("move")
                    if self.entries[i].enabled and len(self.entries) <= 1:
                        return ("select", self.entries[i])
            if self.cancel and self.rect.w and not self.rect.collidepoint(pos):
                return ("cancel", None)
        return None

    def draw(self, surface, rect, dark=False, style=None):
        if style == "gbc":
            return self.draw_gbc(surface, rect)
        rect = pygame.Rect(rect)
        self.rect = rect
        if dark:
            dark_box(surface, rect)
        else:
            box(surface, rect)
        fg = WHITE if dark else BLACK
        y = rect.y + 10
        if self.title:
            for line in wrap(self.title, F24, rect.w - 28)[:3]:
                text(surface, line, (rect.x + 14, y), F24, GOLD if dark else NAVY)
                y += max(26, F24.get_height() + 2) if pixel_font.SIZE else 26
            y += 4
        row_h = max(self.row_h, self.font.get_height() + 4) if pixel_font.SIZE else self.row_h
        visible = max(1, (rect.bottom - 10 - y) // row_h)
        if self.index < self.top:
            self.top = self.index
        if self.index >= self.top + visible:
            self.top = self.index - visible + 1
        self.rows = []
        for i in range(self.top, min(len(self.entries), self.top + visible)):
            e = self.entries[i]
            r = pygame.Rect(rect.x + 8, y, rect.w - 16, row_h)
            self.rows.append((i, r))
            col = e.color or (fg if e.enabled else GREY)
            if i == self.index:
                hl = pygame.Rect(r.x, r.y + 1, r.w, r.h - 2)
                pygame.draw.rect(surface, (60, 60, 140) if dark else (215, 220, 255), hl, border_radius=4)
                # the GB cursor: a small right-pointing triangle
                cx, cy = r.x + 6, r.y + r.h // 2
                pygame.draw.polygon(surface, GOLD if dark else BLACK, [(cx, cy - 7), (cx, cy + 7), (cx + 8, cy)])
            x = r.x + 20
            if e.check is not None:
                pygame.draw.rect(surface, fg, (x, r.y + (r.h - 16) // 2, 16, 16), 2)
                if e.check:
                    pygame.draw.rect(surface, fg, (x + 5, r.y + (r.h - 16) // 2 + 5, 6, 6))
                x += 24
            for ic in e.icons:
                surface.blit(energy_icon(ic, 18), (x, r.y + (r.h - 18) // 2))
                x += 20
            if e.icons:
                x += 4
            f = self.font
            if pixel_font.SIZE and hasattr(f, "at_most"):
                f = f.at_most(None, r.h - 2, e.label)
            right_w = f.size(e.right)[0] + 8 if e.right else 0
            if pixel_font.SIZE and hasattr(f, "fit_width") and f.size(e.label)[0] > r.right - x - right_w - 6:
                f = f.fit_width(e.label, r.right - x - right_w - 6)
                right_w = f.size(e.right)[0] + 8 if e.right else 0
            label = fit(e.label, f, r.right - x - right_w - 6)
            text(surface, label, (x, r.y + (r.h - f.get_height()) // 2), f, col)
            if e.right:
                text(surface, e.right, (r.right - 6, r.y + (r.h - f.get_height()) // 2), f, col, right=True)
            y += row_h
        # scroll marks
        if self.top > 0:
            pygame.draw.polygon(surface, fg, [(rect.right - 22, rect.y + 14), (rect.right - 12, rect.y + 14), (rect.right - 17, rect.y + 8)])
        if self.top + visible < len(self.entries):
            pygame.draw.polygon(surface, fg, [(rect.right - 22, rect.bottom - 14), (rect.right - 12, rect.bottom - 14), (rect.right - 17, rect.bottom - 8)])


    def gbc_height(self, width, most=360):
        """How tall draw_gbc needs to be to show every row (at most `most`)."""
        import board_gbc as B
        h = 16
        if self.title:
            title_lh = max(28, B.FONT.get_height()+2) if pixel_font.SIZE else 28
            h += len(wrap(self.title, B.FONT, width - 24)[:3]) * title_lh + 10
        f = B.SMALL_FONT if self.font is F16 else B.FONT
        h += len(self.entries) * max(self.row_h, 22 if self.font is F16 else 34,
                                     f.get_height() + 4 if pixel_font.SIZE else 0)
        return min(most, h + 4)

    def draw_gbc(self, surface, rect):
        """The duel board's look: dark panel with a lilac edge, gold title, the game's own
        cursor, and the pixel font at exactly 1x (16px) or 2x (32px) so it stays crisp."""
        import board_gbc as B
        rect = pygame.Rect(rect)
        rect.x, rect.y, rect.w, rect.h = rect.x // 2 * 2, rect.y // 2 * 2, rect.w // 2 * 2, rect.h // 2 * 2
        self.rect = rect
        br = pygame.Rect(rect.x // 2, rect.y // 2, rect.w // 2, rect.h // 2)
        B.panel(surface, br)
        small = self.font is F16
        font = B.SMALL_FONT if small else B.FONT
        y = rect.y + 8
        if self.title:
            for line in wrap(self.title, B.FONT, rect.w - 24)[:3]:
                surface.blit(B.FONT.render(line, False, B.INK), (rect.x + 14, y))
                surface.blit(B.FONT.render(line, False, B.GOLD), (rect.x + 12, y - 2))
                y += max(28, B.FONT.get_height()+2) if pixel_font.SIZE else 28
            y += 6
            pygame.draw.rect(surface, B.PANEL_EDGE, (rect.x + 8, y - 4, rect.w - 16, 2))
            y += 4
        row_h = max(self.row_h, 22 if small else 34, font.get_height()+4 if pixel_font.SIZE else 0)
        visible = max(1, (rect.bottom - 8 - y) // row_h)
        if self.index < self.top:
            self.top = self.index
        if self.index >= self.top + visible:
            self.top = self.index - visible + 1
        self.top = max(0, min(self.top, max(0, len(self.entries) - visible)))
        cur = B.picture(os.path.join("assets", "cursor.png"))
        self.rows = []
        for i in range(self.top, min(len(self.entries), self.top + visible)):
            e = self.entries[i]
            r = pygame.Rect(rect.x + 8, y, rect.w - 16, row_h)
            self.rows.append((i, r))
            if not e.enabled or e.color == GREY:
                col = (104, 104, 140)
            elif e.color is not None and sum(e.color) > 240:
                col = e.color
            else:
                col = B.WHITE
            if i == self.index:
                hl = r.inflate(0, -2)
                pygame.draw.rect(surface, B.GOLD, hl.inflate(-4, 0))
                pygame.draw.rect(surface, B.GOLD, hl.inflate(0, -4))
                pygame.draw.rect(surface, (56, 64, 128), hl.inflate(-4, -4))
                surface.blit(cur, (r.x + 6, r.y + (r.h - cur.get_height()) // 2))
            x = r.x + 22
            if e.check is not None:
                by = r.y + (r.h - 18) // 2
                pygame.draw.rect(surface, B.INK, (x, by, 18, 18))
                pygame.draw.rect(surface, B.LABEL, (x + 2, by + 2, 14, 14))
                pygame.draw.rect(surface, B.PANEL, (x + 4, by + 4, 10, 10))
                if e.check:
                    pygame.draw.rect(surface, B.GOLD, (x + 6, by + 6, 6, 6))
                x += 26
            for ic in e.icons:
                surface.blit(B.symbol(ic, 9), (x, r.y + (r.h - 18) // 2))
                x += 20
            if e.icons:
                x += 4
            f = font
            right_w = f.size(e.right)[0] + 10 if e.right else 0
            if pixel_font.SIZE and hasattr(f, "at_most"):
                f = f.at_most(r.right-x-right_w-6, r.h-4, e.label)
                right_w = f.size(e.right)[0] + 10 if e.right else 0
            ty = (r.y + (r.h - f.get_height()) // 2) if pixel_font.SIZE else (r.y + (r.h - 34) // 2 - 1 if not small else r.y + (r.h - 16) // 2)
            label = fit(e.label, f, r.right - x - right_w - 6)
            surface.blit(f.render(label, False, col), (x, ty))
            if e.right:
                img = f.render(e.right, False, B.GOLD if col == B.WHITE else col)
                surface.blit(img, (r.right - 8 - img.get_width(), ty))
            y += row_h
        # scroll marks, blinking like the GB ones
        on = (pygame.time.get_ticks() // 400) % 2 == 0
        if on and self.top > 0:
            cx = rect.right - 18
            pygame.draw.polygon(surface, B.GOLD, [(cx - 6, rect.y + 14), (cx + 6, rect.y + 14), (cx, rect.y + 7)])
        if on and self.top + visible < len(self.entries):
            cx = rect.right - 18
            pygame.draw.polygon(surface, B.GOLD, [(cx - 6, rect.bottom - 14), (cx + 6, rect.bottom - 14), (cx, rect.bottom - 7)])


def gbc_help(surface, s, rect):
    """Help text in the game's own dialogue box (white, blue frame), 2x pixel font if it fits."""
    import board_gbc as B
    rect = pygame.Rect(rect)
    B.game_box(surface, (rect.x // 2, rect.y // 2, rect.w // 2, rect.h // 2))
    inner = rect.w - 36
    # Prefer the largest readable pixel font that fits the whole help message.
    # The middle 24-point size avoids jumping straight from 32 to tiny 16.
    candidates = ((B.FONT, 30, 8), (F24, 23, 9), (B.SMALL_FONT, 17, 10))
    if pixel_font.SIZE:
        candidates = tuple(item for f, lh, top in candidates for item in
                           ((f, max(lh, f.get_height()+1), top), (f.fixed(), lh, top)))
    for i, (font, lh, top) in enumerate(candidates):
        lines = wrap(s, font, inner)
        if (len(lines) * lh <= rect.h - 16 and all(font.size(line)[0] <= inner for line in lines)) or i == len(candidates)-1:
            break
    y = rect.y + top
    for line in lines:
        if y + lh > rect.bottom - 4:
            break
        surface.blit(font.render(line, False, (24, 24, 40)), (rect.x + 18, y))
        y += lh


def gbc_card(surface, card, pos, size=(240, 330)):
    """A card picture in a pixel frame: ink line, lilac edge, ink line."""
    import board_gbc as B
    x, y = pos
    pygame.draw.rect(surface, B.INK, (x - 8, y - 8, size[0] + 16, size[1] + 16))
    pygame.draw.rect(surface, B.PANEL_EDGE, (x - 6, y - 6, size[0] + 12, size[1] + 12))
    pygame.draw.rect(surface, B.INK, (x - 2, y - 2, size[0] + 4, size[1] + 4))
    surface.blit(card_image(card, size), (x, y))


def card_panel(surface, card, pos, size=(240, 330)):
    """A big card picture with a thin frame."""
    x, y = pos
    pygame.draw.rect(surface, BLACK, (x - 3, y - 3, size[0] + 6, size[1] + 6), border_radius=6)
    surface.blit(card_image(card, size), (x, y))


def help_box(surface, s, rect, font=F24):
    rect = pygame.Rect(rect)
    box(surface, rect)
    y = rect.y + 10
    if pixel_font.SIZE and hasattr(font, "fixed"):
        for candidate in (font, font.fixed(), F24, F24.fixed(), F16, F16.fixed()):
            if len(wrap(s, candidate, rect.w-28))*(candidate.get_height()+2) <= rect.h-16:
                font = candidate
                break
        else:
            font = F16.fixed()
    lh = font.get_height() + 2
    for line in wrap(s, font, rect.w - 28):
        if y + lh > rect.bottom - 6:
            break
        text(surface, line, (rect.x + 14, y), font)
        y += lh
