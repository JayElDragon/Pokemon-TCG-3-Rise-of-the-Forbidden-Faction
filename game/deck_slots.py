"""The four deck slots, before the deck editor (user, 2026-12-16, after a reference picture of theirs: a card per
deck with its box, its main Energy types, how many cards, and Edit / Copy / Delete).

Draws on its own 1024x576 canvas like the editor and the album (display.want_canvas)."""
import math
from functools import lru_cache

import pygame

import audio
import pixel_font
import tcg_ui as U
import pause_art as P
from tcg.cards import CARDS, DECK_SIZE

W, H = 1024, 576
SLOTS = 4
INK = (8, 12, 24)              # outlines
BG = (16, 20, 38)
PANEL = (24, 30, 58)
PANEL_L = (34, 42, 78)
EDGE = (232, 184, 60)
DIM = (120, 128, 170)
WHITE = (248, 248, 240)
GOLD = (255, 220, 90)
CREAM = WHITE
TYPE_COL = {"Fire": (226, 84, 52), "Water": (56, 120, 222), "Grass": (72, 168, 64), "Lightning": (236, 196, 36),
            "Psychic": (168, 84, 200), "Fighting": (196, 112, 56), "Darkness": (84, 72, 112), "Metal": (140, 150, 170),
            "Colorless": (176, 176, 168)}
TYPE_WORD = {"Fire": "Blaze", "Water": "Tide", "Grass": "Leaf", "Lightning": "Volt", "Psychic": "Mind",
             "Fighting": "Brawl", "Darkness": "Shade", "Metal": "Steel", "Colorless": "Normal"}
CARD_RECTS = [pygame.Rect(24 + (i % 2) * 500, 104 + (i // 2) * 196, 476, 180) for i in range(SLOTS)]
BACK = pygame.Rect(24, 506, 190, 52)
BUTTONS = ("edit", "copy", "delete")



# The dark Decks layout uses the same native pixel glyphs as Trophies.
def slots_scale(font):
    return (4 if font is U.F32 else 3 if font is U.F24 else 2) * (1.125 if pixel_font.SIZE else 1)


def slots_width(value,font):
    return round(P.text_w(value)*slots_scale(font))


def slots_fit(value,font,max_width):
    return P.fit(value,int(max_width//slots_scale(font)))


@lru_cache(maxsize=256)
def slots_label(value,scale,color):
    glyph=pygame.Surface((max(1,P.text_w(value)),9),pygame.SRCALPHA)
    P.text(glyph,value,0,0,color)
    return pygame.transform.scale(glyph,(round(glyph.get_width()*scale),round(9*scale)))


def slots_text(surface,value,pos,font,color,center=False,width=None,height=None):
    scale=slots_scale(font)
    if pixel_font.SIZE:
        if width is not None: scale=min(scale,width/max(1,P.text_w(value)))
        if height is not None: scale=min(scale,height/9)
    img=slots_label(value,scale,color)
    x,y=pos
    surface.blit(img,(x-img.get_width()//2 if center else x,y))


def deck_types(deck):
    """The deck's main types, most cards first: its Pokemon, or its Energy when it has no Pokemon."""
    count = {}
    for cid, n in deck.items():
        c = CARDS.get(cid)
        if c is None:
            continue
        t = getattr(c, "type", None) if c.kind == "pokemon" else None
        if t:
            count[t] = count.get(t, 0) + n
    if not count:
        for cid, n in deck.items():
            c = CARDS.get(cid)
            t = getattr(c, "energyType", None) if c is not None and c.kind == "energy" else None
            if t:
                count[t] = count.get(t, 0) + n
    return [t for t, _ in sorted(count.items(), key=lambda kv: -kv[1])]


def stars(deck):
    """The deck's Pokemon, its strongest first (highest stage, then HP, then copies)."""
    mons = [cid for cid in deck if cid in CARDS and CARDS[cid].kind == "pokemon"]
    return sorted(mons, key=lambda cid: (-(CARDS[cid].stage or 0), -(CARDS[cid].hp or 0), -deck[cid], cid))


THEMES = ["Fire", "Water", "Grass", "Lightning", "Psychic", "Fighting", "Darkness", "Metal", "Colorless"]


_COVERS = {}


def cover_of(pd, i):
    """The Pokemon behind a deck's card: always one of its chosen type, from the deck, else the collection,
    else any card of that type (user, 2026-12-16)."""
    theme = theme_of(pd, i)
    pool_all = getattr(pd, "card_pool", {}) or {}
    key = (i, theme, tuple(sorted(pd.decks[i])), len(pool_all))
    if key in _COVERS:
        return _COVERS[key]
    _COVERS[key] = ""
    for pool in (pd.decks[i], pool_all, CARDS):
        same = [cid for cid in stars({c: 1 for c in pool}) if CARDS[cid].type == theme]
        if same:
            _COVERS[key] = same[0]
            break
    return _COVERS[key]


def emblems_of(pd, i):
    """The Energy types on a deck's box, up to 3, as the player chose them; the first one colours the box."""
    covers = getattr(pd, "deck_covers", None) or ["", "", "", ""]
    raw = covers[i] if i < len(covers) else ""
    got = [t for t in (raw or "").split(",") if t in THEMES][:3]
    if got:
        return got
    ts = deck_types(pd.decks[i])
    return [ts[0] if ts else "Colorless"]


def theme_of(pd, i):
    """The type the player chose for this deck's box (deck_covers), or the deck's own main type."""
    return emblems_of(pd, i)[0]


_ART = {}


def card_art(cid, size):
    """The picture window of a card (its Pokemon), cut out of the scan and fitted to size."""
    key = (cid, size)
    img = _ART.get(key)
    if img is None:
        full = U.card_image(CARDS[cid], (240, 330))
        crop = full.subsurface(pygame.Rect(22, 34, 196, 132)).copy()
        img = _ART[key] = pygame.transform.smoothscale(crop, size)
    return img


def deck_name(deck):
    ts = deck_types(deck)
    if not deck:
        return "Empty slot"
    return "%s Deck" % TYPE_WORD.get(ts[0], "Mixed") if ts else "Trainer Deck"


def checker(s, rect, col, step=4, alpha=60):
    """A dithered patch, the Game Boy's way of shading."""
    patch = pygame.Surface(rect.size, pygame.SRCALPHA)
    for y in range(0, rect.h, step):
        for x in range((y // step) % 2 * step, rect.w, step * 2):
            fade = 1 - x / float(rect.w)
            patch.fill(col + (int(alpha * (1 - fade)),), (x, y, step, step))
    s.blit(patch, rect.topleft)


_BOXES = {}


def _mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


MARK = (0.5, 0.42)          # the emblem's default place on the box's front
FRONT = (4, 18, 36, 50)     # the front face in the box art's own pixels (x, y, w, h)


def mark_point(mark):
    fx, fy, fw, fh = FRONT
    u, v = mark or MARK
    return (fx + 8 + u * (fw - 16), fy + 11 + v * (fh - 24))


def _box_art(col, typ, empty, cover="", mark=None):
    types = list(typ) if isinstance(typ, tuple) else [typ]
    """The deck box as Game Boy pixel art, drawn at half size and doubled: a lid with its flap, cards peeking
    out, an embossed front with the Energy emblem and a label band, a ribbed side, light from the top left."""
    W_, H_ = 62, 72
    a = pygame.Surface((W_, H_), pygame.SRCALPHA)
    if empty:
        col = (52, 60, 100)
    dark, darker = _mix(col, INK, 0.38), _mix(col, INK, 0.6)
    light, lighter = _mix(col, WHITE, 0.32), _mix(col, WHITE, 0.6)
    fx, fy, fw, fh, d = 4, 18, 36, 50, 12
    # the shadow on the floor
    pygame.draw.ellipse(a, (0, 0, 0, 90), (2, H_ - 8, fw + d + 6, 7))
    # cards peeking out of the open top
    if not empty:
        for k in range(3):
            pygame.draw.polygon(a, (232, 232, 224) if k != 1 else (80, 104, 200),
                                [(fx + 3 + k * 2, fy - 2 - k), (fx + 3 + d - 2 + k * 2, fy - d - k),
                                 (fx + fw - 4 + d - 2, fy - d - k), (fx + fw - 4, fy - 2 - k)])
    # the lid, seen from above, and its flap folded over the front
    lid = [(fx, fy), (fx + d, fy - d), (fx + fw + d, fy - d), (fx + fw, fy)]
    pygame.draw.polygon(a, light, lid)
    pygame.draw.line(a, lighter, (fx + 1, fy - 1), (fx + d, fy - d + 1))
    pygame.draw.line(a, lighter, (fx + d, fy - d + 1), (fx + fw + d - 1, fy - d + 1))
    # the side, ribbed
    side = [(fx + fw, fy), (fx + fw + d, fy - d), (fx + fw + d, fy + fh - d), (fx + fw, fy + fh)]
    pygame.draw.polygon(a, dark, side)
    for k in (3, 7):
        pygame.draw.line(a, darker, (fx + fw + k, fy - k + 1), (fx + fw + k, fy + fh - k - 1))
    # the front: shaded top to bottom
    for y in range(fh):
        t = y / float(fh - 1)
        a.fill(_mix(light, dark, t * 0.9) if t < 0.5 else _mix(col, dark, (t - 0.5) * 1.4), (fx, fy + y, fw, 1))
    pygame.draw.polygon(a, lighter, [(fx + 2, fy), (fx + fw - 2, fy), (fx + fw - 6, fy + 6), (fx + 6, fy + 6)])  # the flap
    pygame.draw.lines(a, darker, False, [(fx + 2, fy), (fx + 6, fy + 6), (fx + fw - 6, fy + 6), (fx + fw - 2, fy)])
    inner = pygame.Rect(fx + 3, fy + 9, fw - 6, fh - 13)                 # the embossed frame
    pygame.draw.rect(a, darker, inner, 1)
    pygame.draw.line(a, lighter, (inner.x + 1, inner.bottom), (inner.right, inner.bottom))
    pygame.draw.line(a, lighter, (inner.right, inner.y + 1), (inner.right, inner.bottom))
    band = pygame.Rect(fx, fy + fh - 12, fw, 6)                          # the label band, round the box
    pygame.draw.rect(a, darker, band)
    pygame.draw.polygon(a, _mix(darker, INK, 0.3), [(fx + fw, band.y), (fx + fw + d, band.y - d), (fx + fw + d, band.bottom - d),
                                                     (fx + fw, band.bottom)])
    # the cover: the deck's Pokemon in the frame, the chosen type's coin in its corner
    c = tuple(int(round(k)) for k in mark_point(mark))
    if empty:
        c = (fx + fw // 2, fy + 22)
        pygame.draw.line(a, lighter, (c[0] - 6, c[1]), (c[0] + 6, c[1]), 3)
        pygame.draw.line(a, lighter, (c[0], c[1] - 6), (c[0], c[1] + 6), 3)
    elif cover and False:
        win = pygame.Rect(inner.x + 1, inner.y + 1, inner.w - 1, inner.h - 9)
        a.blit(card_art(cover, win.size), win.topleft)
        pygame.draw.rect(a, INK, win.inflate(2, 2), 1)
        c = (fx + fw - 7, fy + fh - 17)
        pygame.draw.circle(a, INK, c, 7)
        pygame.draw.circle(a, WHITE, c, 6)
        ic = U.energy_icon(typ, 10)
        a.blit(ic, ic.get_rect(center=c))
    elif len(types) == 1:
        pygame.draw.circle(a, INK, c, 11)
        pygame.draw.circle(a, WHITE, c, 10)
        ic = U.energy_icon(types[0], 16)
        a.blit(ic, ic.get_rect(center=c))
    else:                                    # two or three Energies, side by side or in a triangle
        offs = [(-7, 0), (7, 0)] if len(types) == 2 else [(-7, -5), (7, -5), (0, 7)]
        for t, (dx, dy) in zip(types, offs):
            cc = (c[0] + dx, c[1] + dy)
            pygame.draw.circle(a, INK, cc, 8)
            pygame.draw.circle(a, WHITE, cc, 7)
            ic = U.energy_icon(t, 12)
            a.blit(ic, ic.get_rect(center=cc))
    # the shine down the front's left edge
    pygame.draw.line(a, lighter, (fx + 1, fy + 8), (fx + 1, fy + fh - 14))
    a.fill(WHITE, (fx + 1, fy + 8, 1, 3))
    # the outline, one pixel, all round
    for poly in (lid, side, [(fx, fy), (fx + fw, fy), (fx + fw, fy + fh), (fx, fy + fh)]):
        pygame.draw.lines(a, INK, True, poly)
    return pygame.transform.scale(a, (W_ * 2, H_ * 2))


def box_image(col, typ, empty=False, cover="", mark=None):
    key = (col, typ, empty, cover, tuple(mark) if mark else None)
    img = _BOXES.get(key)
    if img is None:
        if len(_BOXES) > 80:
            _BOXES.clear()
        img = _BOXES[key] = _box_art(col, typ, empty, cover, mark)
    return img


def deck_box(s, center, col, typ, empty=False, bob=0, cover="", mark=None):
    img = box_image(col, typ, empty, cover, mark)
    s.blit(img, img.get_rect(center=(center[0] + 6, center[1] + bob)))


def icon_button(s, rect, kind, sel, enabled=True):
    face = GOLD if sel else (PANEL_L if enabled else (28, 32, 52))
    pygame.draw.rect(s, INK, rect.move(0, 4), border_radius=10)
    pygame.draw.rect(s, face, rect, border_radius=10)
    pygame.draw.rect(s, GOLD if sel else (EDGE if enabled else (70, 74, 100)), rect, 2, border_radius=10)
    col = INK if sel else (WHITE if enabled else (80, 84, 110))
    cx, cy = rect.center
    if kind == "edit":                       # a pencil
        body = [(cx - 6, cy + 10), (cx - 10, cy + 6), (cx + 6, cy - 10), (cx + 10, cy - 6)]
        pygame.draw.polygon(s, col, [body[0], body[1], body[2], body[3]][::1], 0)
        pygame.draw.polygon(s, col, [(cx - 6, cy + 10), (cx - 10, cy + 6), (cx - 13, cy + 13)])   # the tip
        pygame.draw.line(s, face, (cx + 2, cy - 6), (cx + 6, cy - 2), 2)                          # the band
    elif kind == "copy":                     # two sheets
        pygame.draw.rect(s, col, (cx - 12, cy - 12, 16, 18), 3, border_radius=3)
        pygame.draw.rect(s, face, (cx - 4, cy - 4, 16, 18), border_radius=3)
        pygame.draw.rect(s, col, (cx - 4, cy - 4, 16, 18), 3, border_radius=3)
    else:                                    # a bin
        pygame.draw.rect(s, col, (cx - 9, cy - 6, 18, 18), 3, border_radius=2)
        pygame.draw.line(s, col, (cx - 13, cy - 9), (cx + 12, cy - 9), 3)
        pygame.draw.line(s, col, (cx - 4, cy - 13), (cx + 3, cy - 13), 3)
        for x in (cx - 3, cx + 3):
            pygame.draw.line(s, col, (x, cy - 2), (x, cy + 8), 2)


def button_rects(card):
    return {k: pygame.Rect(card.right - 196 + i * 62, card.bottom - 60, 54, 46) for i, k in enumerate(BUTTONS)}


class DeckSlots:
    def __init__(self, pd):
        self.pd = pd
        if not getattr(pd, "decks", None):
            pd.decks = [dict(pd.deck), {}, {}, {}]
        pd.decks = [dict(x) for x in pd.decks][:SLOTS] + [{} for _ in range(SLOTS - len(pd.decks))]
        pd.decks[getattr(pd, "deck_slot", 0)] = dict(pd.deck)
        import display
        self.W, self.H = (768, 576) if display.eff_mode() == 3 else (W, H)
        self.compact = self.W < W
        self.CARD_RECTS, self.BACK = CARD_RECTS, BACK
        if self.compact:
            self.CARD_RECTS = [pygame.Rect(12 + (i%2)*376, 104+(i//2)*196, 368, 180)
                               for i in range(SLOTS)]
            self.BACK = pygame.Rect(12, 506, 164, 52)
        self.canvas = pygame.Surface((self.W, self.H)).convert()
        self.i = getattr(pd, "deck_slot", 0)      # the slot under the cursor
        self.part = "card"                         # "card" or one of BUTTONS
        self.result = None                         # ("edit", slot) or "back"
        self.ask = None                            # {"slot": i, "yes": bool} while asking to delete
        self.pick = None                           # {"slot": i, "k": theme index} while choosing a box type
        self.naming = None                         # {"slot": i, "old": name} while the keyboard is up
        self.menu = None                           # {"slot": i, "k": row} while the pad's A menu is open
        if not getattr(pd, "deck_names", None):
            pd.deck_names = ["", "", "", ""]
        self.note = ""
        self.note_t = 0
        self.t0 = pygame.time.get_ticks()

    # ------------------------------------------------------------ actions
    def say(self, text):
        self.note, self.note_t = text, pygame.time.get_ticks()

    def use(self, i):
        deck = self.pd.decks[i]
        if not deck:
            self.result = ("edit", i)
            audio.sfx("select")
            return
        n = sum(deck.values())
        basic = any(CARDS[k].kind == "pokemon" and CARDS[k].stage == 0 for k in deck if k in CARDS)
        if n != DECK_SIZE or not basic:
            self.say("Deck %d isn't ready: it needs %d cards and a Basic Pokemon." % (i + 1, DECK_SIZE))
            audio.sfx("back")
            return
        self.pd.deck_slot = i
        self.pd.deck = dict(deck)
        self.say("You'll duel with %s." % self.name_of(i))
        audio.sfx("select")

    def act(self, i, kind):
        decks = self.pd.decks
        if kind == "edit":
            self.result = ("edit", i)
            audio.sfx("select")
        elif kind == "copy":
            if not decks[i]:
                return
            free = [k for k in range(SLOTS) if not decks[k]]
            if not free:
                self.say("No empty slot to copy into. Delete a deck first.")
                audio.sfx("back")
                return
            decks[free[0]] = dict(decks[i])
            if getattr(self.pd, "deck_covers", None):
                self.pd.deck_covers[free[0]] = self.pd.deck_covers[i]
            if self.pd.deck_names[i]:
                self.pd.deck_names[free[0]] = (self.pd.deck_names[i][:15] + " 2")
            self.say("Deck %d copied into slot %d." % (i + 1, free[0] + 1))
            audio.sfx("place")
        elif kind == "delete":
            if not decks[i]:
                return
            if i == self.pd.deck_slot:
                self.say("That's the deck you duel with. Choose another one first.")
                audio.sfx("back")
                return
            self.ask = {"slot": i, "yes": False}
            audio.sfx("select")

    # ------------------------------------------------------------ the pad's menu
    # (user, 2026-12-17: the cross moves between the decks only; A opens what you can do with one)
    MENU_LABELS = {"use": "Duel with this deck", "edit": "Edit Deck", "rename": "Rename Deck", "type": "Box & type",
                   "copy": "Copy", "delete": "Delete", "close": "Cancel"}

    def menu_items(self, i):
        deck = self.pd.decks[i]
        items = []
        if deck and i != self.pd.deck_slot:
            items.append("use")
        items.append("edit")
        if deck:
            items += ["rename", "type", "copy", "delete"]
        return items + ["close"]

    def open_menu(self, i):
        if not self.pd.decks[i]:                  # an empty slot: straight to building a deck
            self.act(i, "edit")
            return
        self.menu = {"slot": i, "k": 0}
        audio.sfx("select")

    def menu_rects(self):
        items = self.menu_items(self.menu["slot"])
        box = pygame.Rect(self.W // 2 - 210, 0, 420, 78 + len(items) * 50)
        box.centery = self.H // 2
        return box, [pygame.Rect(box.x + 20, box.y + 66 + n * 50, box.w - 40, 44) for n in range(len(items))]

    def menu_pick(self, kind):
        i = self.menu["slot"]
        self.menu = None
        if kind == "close":
            audio.sfx("back")
        elif kind == "use":
            self.use(i)
        elif kind == "rename":
            self.start_naming(i)
        elif kind == "type":
            self.open_themes(i)
        else:
            self.act(i, kind)

    def update_menu(self, presses, taps):
        items = self.menu_items(self.menu["slot"])
        for b in presses:
            if b in ("up", "down"):
                self.menu["k"] = (self.menu["k"] + (1 if b == "down" else -1)) % len(items)
                audio.sfx("move")
            elif b == "affirm":
                self.menu_pick(items[self.menu["k"]])
                return
            elif b in ("cancel", "start"):
                self.menu = None
                audio.sfx("back")
                return
        box, rows = self.menu_rects()
        for pos in taps:
            hit = next((n for n, r in enumerate(rows) if r.collidepoint(pos)), None)
            if hit is not None:
                self.menu["k"] = hit
                self.menu_pick(items[hit])
            elif not box.collidepoint(pos):
                self.menu = None
                audio.sfx("back")
            return

    # ------------------------------------------------------------ input
    def update(self, presses, taps):
        if self.naming:
            return
        if self.menu:
            return self.update_menu(presses, taps)
        if self.pick:
            p = self.pick
            i = p["slot"]
            for b in presses:
                if p["row"] == "types" and b in ("left", "right"):
                    p["k"] = (p["k"] + (1 if b == "right" else -1)) % len(THEMES)
                    audio.sfx("move")
                elif p["row"] == "types" and b == "affirm":
                    self.toggle(THEMES[p["k"]])
                elif p["row"] == "mark" and b in ("left", "right", "up", "down"):
                    u, v = self.mark_of(i) or MARK
                    du, dv = {"left": (-0.1, 0), "right": (0.1, 0), "up": (0, -0.1), "down": (0, 0.1)}[b]
                    self.set_mark(i, u + du, v + dv)
                    audio.sfx("move")
                elif b == "select" or (p["row"] == "types" and b in ("up", "down")):
                    p["row"] = "mark" if p["row"] == "types" else "types"     # the pad: types or the emblem
                    audio.sfx("move")
                elif b == "affirm" or b in ("cancel", "start"):
                    self.set_theme(i, ",".join(p["chosen"]))
                    self.pick = None
                    return
            pr = self.preview_rect()
            for pos in taps:
                for k, r in enumerate(self.theme_rects()):
                    if r.collidepoint(pos):
                        p["k"], p["row"] = k, "types"
                        self.toggle(THEMES[k])
                        return
                if pr.inflate(20, 20).collidepoint(pos):        # on the box: the emblem goes where you tap
                    fx, fy, fw, fh = FRONT
                    x = (pos[0] - pr.x) / (2.0 * self.PREVIEW_K)
                    y = (pos[1] - pr.y) / (2.0 * self.PREVIEW_K)
                    self.set_mark(i, (x - fx - 8) / (fw - 16), (y - fy - 11) / (fh - 24))
                    p["row"] = "mark"
                    audio.sfx("place")
                    return
                if self.done_rect().collidepoint(pos) or not self.pick_box().collidepoint(pos):
                    self.set_theme(i, ",".join(p["chosen"]))
                    self.pick = None
                    return
            return
        if self.ask:
            for b in presses:
                if b in ("left", "right", "up", "down"):
                    self.ask["yes"] = not self.ask["yes"]
                    audio.sfx("move")
                elif b == "affirm":
                    self.answer(self.ask["yes"])
                elif b in ("cancel", "start"):
                    self.answer(False)
            yes, no = self.ask_buttons()
            for pos in taps:
                if yes.collidepoint(pos):
                    self.answer(True)
                elif no.collidepoint(pos):
                    self.answer(False)
            return
        parts = ["card"] + list(BUTTONS)
        for b in presses:
            if b in ("cancel", "start"):
                self.result = "back"
                audio.sfx("back")
            elif b == "select":
                self.open_themes(self.i)
            elif b == "affirm":
                self.part = "card"
                self.open_menu(self.i)
                return
            elif b in ("left", "right"):                    # the cross: from deck to deck, nothing else
                self.part = "card"
                self.i ^= 1
                audio.sfx("move")
            elif b in ("up", "down"):
                self.part = "card"
                self.i = (self.i + 2) % SLOTS
                audio.sfx("move")
        for pos in taps:
            if self.BACK.collidepoint(pos):
                self.result = "back"
                audio.sfx("back")
                return
            for i, card in enumerate(self.CARD_RECTS):
                if not card.collidepoint(pos):
                    continue
                self.i = i
                for kind, r in self.card_buttons(card).items():
                    if r.inflate(6, 6).collidepoint(pos):
                        self.part = kind
                        if kind == "edit":
                            self.open_menu(i)
                            if self.menu:
                                self.menu["k"] = self.menu_items(i).index("edit")
                        else:
                            self.act(i, kind)
                        return
                self.part = "card"
                if self.compact:
                    self.open_menu(i)
                    return
                if self.name_rect(card).collidepoint(pos) and self.pd.decks[i]:
                    self.start_naming(i)                # the name: type a new one
                    return
                if pygame.Rect(card.x + 10, card.y + 10, 140, card.h - 20).collidepoint(pos) and self.pd.decks[i]:
                    self.open_themes(i)                 # the box: choose its type
                else:
                    self.use(i)
                return

    def answer(self, yes):
        i = self.ask["slot"]
        self.ask = None
        if yes:
            self.pd.decks[i] = {}
            self.pd.deck_names[i] = ""
            if getattr(self.pd, "deck_covers", None):
                self.pd.deck_covers[i] = ""
            self.say("Deck %d deleted." % (i + 1))
            audio.sfx("back")
        else:
            audio.sfx("move")

    def backdrop(self, theme, size):
        key = ("bd", theme, size)
        img = _ART.get(key)
        if img is None:
            w, h = size
            col = TYPE_COL.get(theme, DIM)
            img = pygame.Surface(size, pygame.SRCALPHA)
            for x in range(w):                               # the colour rises from the left
                t = max(0.0, min(1.0, (x - w * 0.25) / (w * 0.75)))
                pygame.draw.line(img, tuple(int(v * 0.55) for v in col) + (int(150 * t),), (x, 0), (x, h))
            mark = pygame.transform.scale(U.energy_icon(theme, 16), (h + 40, h + 40))   # the symbol, big and faint
            mark.set_alpha(60)
            img.blit(mark, (w - h - 10, -20))
            for k in range(6):                               # sparkles of its colour
                x, y = w - 40 - (k * 53) % (w // 2), 18 + (k * 37) % (h - 30)
                c = tuple(min(255, v + 90) for v in col) + (150,)
                pygame.draw.rect(img, c, (x - 1, y - 4, 2, 10))
                pygame.draw.rect(img, c, (x - 4, y - 1, 10, 2))
            mask = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=12)
            img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            _ART[key] = img
        return img

    def art_backdrop(self, cid, col, size):
        key = ("abd", cid, col, size)
        img = _ART.get(key)
        if img is None:
            w, h = size
            art = card_art(cid, (w * 2 // 3, h))
            img = pygame.Surface(size, pygame.SRCALPHA)
            img.blit(art, (w - art.get_width(), 0))
            tint = pygame.Surface(size, pygame.SRCALPHA)
            for x in range(w):                               # fades in from the left, darkened to read over
                t = max(0.0, min(1.0, (x - w / 3.0) / (w / 3.0)))
                pygame.draw.line(tint, tuple(int(v * 0.25) for v in col) + (int(255 - 150 * t),), (x, 0), (x, h))
            img.blit(tint, (0, 0))
            mask = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=12)
            img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            _ART[key] = img
        return img

    def mark_of(self, i):
        marks = getattr(self.pd, "deck_marks", None) or [None] * SLOTS
        return marks[i] if i < len(marks) else None

    def set_mark(self, i, u, v):
        if not getattr(self.pd, "deck_marks", None):
            self.pd.deck_marks = [None] * SLOTS
        self.pd.deck_marks[i] = [round(max(0.0, min(1.0, u)), 3), round(max(0.0, min(1.0, v)), 3)]

    PREVIEW_K = 2                                       # the preview: the box art doubled again

    def preview_rect(self):
        img = box_image((0, 0, 0), "Fire")
        w, h = img.get_width() * self.PREVIEW_K, img.get_height() * self.PREVIEW_K
        return pygame.Rect(self.W // 2 - w // 2 - 120, 196, w, h)

    def done_rect(self):
        return pygame.Rect(self.W // 2 + 130, 430, 180, 52)

    def open_themes(self, i):
        if not self.pd.decks[i]:
            return
        self.pick = {"slot": i, "k": THEMES.index(theme_of(self.pd, i)), "row": "types",
                     "chosen": list(emblems_of(self.pd, i))}
        audio.sfx("select")

    def pick_box(self):
        if self.compact:
            return pygame.Rect(12, 30, self.W-24, 474)
        return pygame.Rect(self.W // 2 - 9 * 44 - 20, 30, 9 * 88 + 40, 474)

    def toggle(self, t):
        """Pick or drop a type for the box: up to three; the first one picked colours it."""
        ch = self.pick["chosen"]
        if t in ch:
            if len(ch) > 1:
                ch.remove(t)
                audio.sfx("back")
        elif len(ch) < 3:
            ch.append(t)
            audio.sfx("place")
        else:
            self.say("Three Energies at most on a box.")
            audio.sfx("back")
        self.set_theme(self.pick["slot"], ",".join(ch), quiet=True)

    def set_theme(self, i, theme, quiet=False):
        if not getattr(self.pd, "deck_covers", None):
            self.pd.deck_covers = ["", "", "", ""]
        self.pd.deck_covers[i] = theme
        if quiet:
            return
        self.say("%s: its box is ready." % self.name_of(i))
        audio.sfx("place")

    def theme_rects(self):
        if self.compact:
            return [pygame.Rect(25+k*80, 96, 72, 72) for k in range(len(THEMES))]
        return [pygame.Rect(self.W // 2 - 9 * 44 + k * 88 + 4, 96, 80, 80) for k in range(len(THEMES))]

    # ------------------------------------------------------------ names
    def name_of(self, i):
        n = (getattr(self.pd, "deck_names", None) or ["", "", "", ""])[i]
        return n if n else "%s Deck" % TYPE_WORD.get(theme_of(self.pd, i), "Mixed")

    def name_rect(self, card):
        if self.compact:
            return pygame.Rect(card.x + 116, card.y + 10, card.w - 126, 44)
        return pygame.Rect(card.x + 156, card.y + 10, 250, 44)

    def start_naming(self, i):
        if not self.pd.decks[i]:
            return
        self.naming = {"slot": i, "old": self.pd.deck_names[i], "fresh": True}   # the first letter replaces it
        if not self.pd.deck_names[i]:
            self.pd.deck_names[i] = self.name_of(i)
        audio.sfx("select")
        try:
            pygame.key.start_text_input()                     # Android: the on-screen keyboard comes up
            pygame.key.set_text_input_rect(pygame.Rect(0, 0, 1, 1))
        except Exception:
            pass

    def stop_naming(self, keep=True):
        if not self.naming:
            return
        i = self.naming["slot"]
        if not keep:
            self.pd.deck_names[i] = self.naming["old"]
        self.pd.deck_names[i] = self.pd.deck_names[i].strip()[:18]
        self.naming = None
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass
        if keep:
            self.say("Deck %d is called %s." % (i + 1, self.name_of(i)))
            audio.sfx("place")

    def type_events(self, event_list):
        """While naming, the letters (and Backspace / Enter / Back) go to the name and nothing else."""
        if not self.naming:
            return event_list
        i = self.naming["slot"]
        out = []
        for e in event_list:
            if e.type == pygame.TEXTINPUT:
                if self.naming.get("fresh"):
                    self.pd.deck_names[i] = ""
                    self.naming["fresh"] = False
                self.pd.deck_names[i] = (self.pd.deck_names[i] + e.text)[:18]
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_BACKSPACE:
                    self.naming["fresh"] = False
                    self.pd.deck_names[i] = self.pd.deck_names[i][:-1]
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.stop_naming(True)
                elif e.key in (pygame.K_ESCAPE, pygame.K_AC_BACK):
                    self.stop_naming(False)
            elif e.type == pygame.MOUSEBUTTONDOWN:
                self.stop_naming(True)                        # a tap anywhere puts the keyboard away
            elif e.type not in (pygame.KEYUP, pygame.TEXTEDITING):
                out.append(e)
        return out

    def ask_buttons(self):
        return pygame.Rect(self.W // 2 - 170, 330, 150, 52), pygame.Rect(self.W // 2 + 20, 330, 150, 52)

    # ------------------------------------------------------------ drawing
    def card_buttons(self, card):
        return button_rects(card)

    def draw_compact_card(self, s, i, card, now):
        deck = self.pd.decks[i]
        theme = theme_of(self.pd, i)
        col = TYPE_COL.get(theme, DIM) if deck else DIM
        sel = i == self.i and not self.ask and not self.menu
        r = card.move(0, -3 if sel else 0)
        pygame.draw.rect(s, (10, 12, 26), r.move(0, 5), border_radius=14)
        pygame.draw.rect(s, PANEL, r, border_radius=14)
        if deck and cover_of(self.pd, i):
            s.blit(self.art_backdrop(cover_of(self.pd, i), col, (r.w-8, r.h-8)), (r.x+4,r.y+4))
        pygame.draw.rect(s, GOLD if sel else EDGE, r, 3 if sel else 2, border_radius=14)
        art = box_image(col, tuple(emblems_of(self.pd, i)), empty=not deck, mark=self.mark_of(i))
        f = min(106/art.get_width(), 144/art.get_height())
        art = pygame.transform.scale(art, (int(art.get_width()*f),int(art.get_height()*f)))
        s.blit(art, art.get_rect(center=(r.x+56, r.centery)))
        nr = self.name_rect(r)
        name = self.name_of(i) if deck else "Empty slot"
        if self.naming and self.naming["slot"] == i:
            name = self.pd.deck_names[i]
            pygame.draw.rect(s, INK, nr, border_radius=6)
            pygame.draw.rect(s, GOLD, nr, 2, border_radius=6)
        font = U.F32 if slots_width(name, U.F32) <= nr.w - 8 else U.F24
        slots_text(s, slots_fit(name,font,nr.w-8), (nr.x+4, nr.y+3), font, WHITE if deck else DIM)
        if deck:
            x = nr.x+4
            for t in deck_types(deck)[:3]:
                s.blit(U.energy_icon(t, 32), (x, r.y+52))
                x += 36
            n = sum(deck.values())
            slots_text(s, "%d/60" % n, (nr.x+4,r.y+89), U.F24, WHITE if n==DECK_SIZE else (240,110,90))
            if i == self.pd.deck_slot:
                badge = pygame.Rect(r.right-108,r.y+52,98,34)
                pygame.draw.rect(s,(52,150,76),badge,border_radius=8)
                slots_text(s,"In Use",(badge.centerx,badge.y+6),U.F16,WHITE,center=True)
        else:
            slots_text(s,"A: build",(nr.x+4,r.y+74),U.F24,DIM)
        for kind, br in self.card_buttons(r).items():
            icon_button(s, br, kind, sel and self.part==kind, enabled=bool(deck) or kind=="edit")

    def draw(self):
        s = self.canvas
        now = pygame.time.get_ticks()
        s.fill(BG)
        for y in range(0, self.H, 4):                             # the soft sheen of the editor and the album
            pygame.draw.line(s, (20, 26, 50) if (y // 4) % 2 else BG, (0, y), (self.W, y))
        # the top: card backs, the title, how many slots are used
        pygame.draw.rect(s, PANEL, (0, 0, self.W, 88))
        pygame.draw.line(s, EDGE, (0, 88), (self.W, 88), 3)
        for k in range(2):
            r = pygame.Rect(30 + k * 20, 16 + k * 2, 40, 56)
            img = U.card_image(None, r.size)
            s.blit(pygame.transform.rotate(img, 8 - k * 14), r.move(-4, -4).topleft)
        slots_text(s, "Decks", (100, 10), U.F32, GOLD)
        slots_text(s, "Choose a deck", (100, 52 if pixel_font.SIZE else 50), U.F16, DIM)
        used = sum(1 for d in self.pd.decks if d)
        tag = pygame.Rect(self.W - 230, 20, 206, 48)
        pygame.draw.rect(s, PANEL_L, tag, border_radius=12)
        pygame.draw.rect(s, EDGE, tag, 2, border_radius=12)
        slots_text(s, "%d/%d Slots" % (used, SLOTS), (tag.centerx, tag.y + 10), U.F24, WHITE, center=True)
        # the four decks
        for i, card in enumerate(self.CARD_RECTS):
            if self.compact:
                self.draw_compact_card(s, i, card, now)
                continue
            deck = self.pd.decks[i]
            ts = deck_types(deck)
            theme = theme_of(self.pd, i)
            col = TYPE_COL.get(theme, DIM) if deck else DIM
            sel = i == self.i and not self.ask and not self.menu
            r = card.move(0, -3 if sel else 0)
            if sel:                                          # a glow of the deck's colour round the chosen one
                k = 0.5 + 0.5 * math.sin(now / 260.0)
                glow = pygame.Surface((r.w + 40, r.h + 40), pygame.SRCALPHA)
                for g in range(10, 0, -2):
                    pygame.draw.rect(glow, col + (int((14 + 14 * k) * (1 - g / 12.0)),),
                                     (20 - g * 2, 20 - g * 2, r.w + g * 4, r.h + g * 4), border_radius=18)
                s.blit(glow, (r.x - 20, r.y - 20))
            pygame.draw.rect(s, (10, 12, 26), r.move(0, 5), border_radius=14)
            pygame.draw.rect(s, PANEL, r, border_radius=14)
            if deck and cover_of(self.pd, i):
                s.blit(self.art_backdrop(cover_of(self.pd, i), col, (r.w - 8, r.h - 8)), (r.x + 4, r.y + 4))
            checker(s, pygame.Rect(r.x + r.w // 3, r.y + 4, r.w * 2 // 3 - 4, r.h - 8), col, 4, 50)
            pygame.draw.rect(s, GOLD if sel else EDGE, r, 3 if sel else 2, border_radius=14)
            deck_box(s, (r.x + 82, r.centery + 2), col, tuple(emblems_of(self.pd, i)), empty=not deck,
                     bob=-int(3 * abs(math.sin(now / 300.0))) if sel else 0, mark=self.mark_of(i))                     # the box: its type's emblem (user, 2026-12-16)
            name = self.name_of(i) if deck else "Empty slot"
            nr = self.name_rect(r)
            if self.naming and self.naming["slot"] == i:          # typing: the name in a box with a caret
                pygame.draw.rect(s, (12, 16, 32), nr.inflate(10, 6), border_radius=8)
                pygame.draw.rect(s, GOLD, nr.inflate(10, 6), 2, border_radius=8)
                name = self.pd.deck_names[i]
                if (now // 400) % 2 == 0:
                    x = r.x + 160 + min(r.w-282 if i==self.pd.deck_slot else r.w-182, slots_width(name,U.F32))
                    pygame.draw.line(s, GOLD, (x, r.y + 16), (x, r.y + 46), 3)
            active = bool(deck) and i == self.pd.deck_slot
            name_room = r.w - (280 if active else 180)
            name_font = U.F32 if slots_width(name,U.F32) <= name_room else U.F24
            fitted_name = slots_fit(name, name_font, name_room)
            slots_text(s, fitted_name, (r.x + 160, r.y + (14 if name_font is U.F32 else 18)),
                       name_font, WHITE if deck else DIM,height=37 if name_font is U.F32 else 32)
            pygame.draw.line(s, col, (r.x + 160, r.y + 52),
                             (r.x + 160 + min(250, slots_width(fitted_name,name_font)), r.y + 52), 3)
            for k, t in enumerate(ts[:2]):
                c = (r.x + 178 + k * 46, r.y + 84)
                pygame.draw.circle(s, INK, c, 21)
                pygame.draw.circle(s, TYPE_COL.get(t, DIM), c, 19)
                ic = U.energy_icon(t, 24)
                s.blit(ic, ic.get_rect(center=c))
            n = sum(deck.values())
            if deck:                                        # Pokemon / Trainer / Energy, in the editor's colours
                kinds = {"pokemon": 0, "trainer": 0, "energy": 0}
                for cid, m in deck.items():
                    if cid in CARDS:
                        kinds[CARDS[cid].kind] += m
                x = r.x + 160 + max(1, len(ts[:2])) * 46 + 6
                for kind, letter, kc in (("pokemon", "P", (232, 96, 72)), ("trainer", "T", (96, 160, 232)),
                                         ("energy", "E", (240, 200, 60))):
                    pill = pygame.Rect(x, r.y + 70, 52, 28)
                    pygame.draw.rect(s, INK, pill.move(0, 2), border_radius=8)
                    pygame.draw.rect(s, kc, pill, border_radius=8)
                    slots_text(s, "%s%d" % (letter, kinds[kind]), (pill.centerx, pill.y + 5), U.F16, INK, center=True)
                    x += 58
            if deck:
                slots_text(s, "%d/60" % n, (r.x + 160, r.bottom - 50), U.F24, WHITE if n == DECK_SIZE else (240, 110, 90))
            else:
                slots_text(s, "Empty", (r.x + 160, r.bottom - 50), U.F24, DIM)
                slots_text(s, "Press A to build", (r.x + 160, r.y + 74), U.F16, DIM)
            if i == self.pd.deck_slot and deck:              # the deck you duel with
                badge = pygame.Rect(r.right - 112, r.y + 14, 98, 28)
                pygame.draw.rect(s, (52, 150, 76), badge, border_radius=8)
                pygame.draw.rect(s, (150, 230, 160), badge, 2, border_radius=8)
                slots_text(s, "In Use", (badge.centerx, badge.y + 5), U.F16, WHITE, center=True,width=badge.w-6,height=badge.h-7)
            for kind, br in self.card_buttons(r).items():
                icon_button(s, br, kind, sel and self.part == kind, enabled=bool(deck) or kind == "edit")
        # back, and the line of the moment
        pygame.draw.rect(s, PANEL_L, self.BACK, border_radius=12)
        pygame.draw.rect(s, EDGE, self.BACK, 2, border_radius=12)
        pygame.draw.polygon(s, GOLD, [(self.BACK.x + 22, self.BACK.centery), (self.BACK.x + 38, self.BACK.centery - 12),
                                      (self.BACK.x + 38, self.BACK.centery + 12)])
        slots_text(s, "Back", (self.BACK.x + 56, self.BACK.y + 12), U.F24, WHITE)
        if self.note and now - self.note_t < 3500:
            slots_text(s, slots_fit(self.note, U.F16, self.W - 280), (self.BACK.right + 24, self.BACK.y + 16), U.F16, GOLD)
        else:
            slots_text(s, slots_fit("D-Pad: Choose   A: Options   B: Back",U.F16,self.W-self.BACK.right-36), (self.BACK.right + 24, self.BACK.y + 16),
                   U.F16, DIM)
        if self.pick:
            dim = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            dim.fill((4, 6, 16, 180))
            s.blit(dim, (0, 0))
            box = self.pick_box()
            pygame.draw.rect(s, PANEL, box, border_radius=14)
            pygame.draw.rect(s, EDGE, box, 3, border_radius=14)
            slots_text(s, "Deck %d: its type and its box" % (self.pick["slot"] + 1), (box.centerx, box.y + 14), U.F32, WHITE,
                   center=True,width=box.w-30,height=42)
            chosen = self.pick["chosen"]
            for k, (t, r) in enumerate(zip(THEMES, self.theme_rects())):
                on = t in chosen
                cur = k == self.pick["k"] and self.pick["row"] == "types"
                rr = r.move(0, -6 if on else 0)
                tc = TYPE_COL[t]
                pygame.draw.rect(s, INK, rr.move(0, 4), border_radius=14)
                pygame.draw.rect(s, tuple(int(v * 0.5) for v in tc) if not on else tc, rr, border_radius=14)
                pygame.draw.rect(s, GOLD if on or cur else EDGE, rr, 4 if cur else (3 if on else 2), border_radius=14)
                ic = U.energy_icon(t, 48)
                s.blit(ic, ic.get_rect(center=rr.center))
                if on:                                        # its place on the box: 1, 2 or 3
                    b = pygame.Rect(rr.right - 24, rr.y - 8, 28, 28)
                    pygame.draw.circle(s, INK, b.center, 14)
                    pygame.draw.circle(s, GOLD, b.center, 12)
                    slots_text(s, str(chosen.index(t) + 1), (b.centerx, b.y + 4), U.F16, INK, center=True)
            # the box, big: tap it (or move with the pad) to put the Energy where you like
            i = self.pick["slot"]
            t = chosen[0]
            pr = self.preview_rect()
            img = box_image(TYPE_COL[t], tuple(chosen), mark=self.mark_of(i))
            big = pygame.transform.scale(img, pr.size)
            s.blit(big, pr.topleft)
            if self.pick["row"] == "mark":
                mx, my = mark_point(self.mark_of(i))
                c = (pr.x + int(mx * 2 * self.PREVIEW_K), pr.y + int(my * 2 * self.PREVIEW_K))
                k = 46 + int(4 * math.sin(now / 160.0))
                pygame.draw.circle(s, GOLD, c, k, 3)
            tx = pr.right + 40
            slots_text(s, TYPE_WORD[t] + " Deck", (tx, 210), U.F32, GOLD)
            for n, line in enumerate(("Pick up to 3 Energies for the box.",
                                      "The first one gives it its colour",
                                      "and the deck its name.",
                                      "Tap the box to move the Energies.",
                                      "Pad: A picks, SELECT moves them.")):
                slots_text(s, slots_fit(line, U.F16, self.W-tx-20), (tx, 262 + n * 28), U.F16, WHITE if n < 4 else DIM)
            d = self.done_rect()
            pygame.draw.rect(s, INK, d.move(0, 4), border_radius=12)
            pygame.draw.rect(s, (60, 110, 200), d, border_radius=12)
            pygame.draw.rect(s, GOLD, d, 2, border_radius=12)
            slots_text(s, "Done", (d.centerx, d.y + 12), U.F24, WHITE, center=True)
        if self.menu:
            dim = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            dim.fill((4, 6, 16, 170))
            s.blit(dim, (0, 0))
            i = self.menu["slot"]
            box, rows = self.menu_rects()
            pygame.draw.rect(s, (10, 12, 26), box.move(0, 6), border_radius=16)
            pygame.draw.rect(s, PANEL, box, border_radius=16)
            pygame.draw.rect(s, EDGE, box, 3, border_radius=16)
            col = TYPE_COL.get(theme_of(self.pd, i), DIM)
            slots_text(s, slots_fit(self.name_of(i), U.F32, box.w - 40), (box.centerx, box.y + 14), U.F32, WHITE, center=True)
            pygame.draw.line(s, col, (box.x + 30, box.y + 56), (box.right - 30, box.y + 56), 3)
            for n, (kind, r) in enumerate(zip(self.menu_items(i), rows)):
                on = n == self.menu["k"]
                fill = (60, 110, 200) if on else PANEL_L
                if on and kind == "delete":
                    fill = (200, 70, 60)
                pygame.draw.rect(s, fill, r, border_radius=10)
                pygame.draw.rect(s, GOLD if on else EDGE, r, 3 if on else 1, border_radius=10)
                if on:
                    pygame.draw.polygon(s, GOLD, [(r.x + 14, r.centery - 9), (r.x + 26, r.centery), (r.x + 14, r.centery + 9)])
                slots_text(s, self.MENU_LABELS[kind], (r.x + 40, r.y + 10), U.F24, WHITE if on else (210, 214, 236))
        if self.ask:
            dim = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            dim.fill((4, 6, 16, 170))
            s.blit(dim, (0, 0))
            box = pygame.Rect(self.W // 2 - 220, 200, 440, 200)
            pygame.draw.rect(s, PANEL, box, border_radius=14)
            pygame.draw.rect(s, EDGE, box, 3, border_radius=14)
            slots_text(s, "Delete Deck %d?" % (self.ask["slot"] + 1), (box.centerx, box.y + 26), U.F32, WHITE, center=True)
            slots_text(s, "Your cards stay in the album.", (box.centerx, box.y + 76), U.F16, DIM, center=True)
            for b, label, on in zip(self.ask_buttons(), ("Delete", "Keep"), (self.ask["yes"], not self.ask["yes"])):
                pygame.draw.rect(s, (200, 70, 60) if on and label == "Delete" else (PANEL_L if not on else (60, 110, 200)),
                                 b, border_radius=12)
                pygame.draw.rect(s, GOLD if on else EDGE, b, 3 if on else 2, border_radius=12)
                slots_text(s, label, (b.centerx, b.y + 12), U.F24, WHITE, center=True)
        return s
