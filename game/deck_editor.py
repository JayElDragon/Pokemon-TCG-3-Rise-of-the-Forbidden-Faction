"""The deck editor (user, 2026-12-16: 'a deck editor like Master Duel ... somewhere nice to edit and build a deck').

A 16:9 screen in three windows:
  left   - the chosen card, big, with its text, how many you own / have in the deck, and +1 / -1
  middle - your deck: every copy as a small card, grouped Pokemon / Trainers / Energy, with the count
  right  - your cards: a grid with filter tabs (All, Pokemon, Trainer, Energy), owned and in-deck counts

Pad: arrows move (Up from the first card row reaches types, tabs and search), A selects or edits,
SELECT changes the category, START saves, B leaves
(asks to save if changed). Touch: tap a card to look at it, tap it again to add / remove; the buttons do
the rest. The rules (copy limits, exactly 60, a Basic Pokemon) are the pause menu's own."""
import pygame

import audio
import pixel_font
import tcg_ui as U
import tcg_decks as D
import display as D2
from tcg import text as T
from tcg.cards import CARDS, DECK_SIZE

W, H = 1024, 576
F20 = pixel_font.Font(U.FONT_PATH, 20)      # the text a size up (user, 2026-12-16: it read too small)
F28 = pixel_font.Font(U.FONT_PATH, 28)
F32 = pixel_font.Font(U.FONT_PATH, 32)
BG = (16, 20, 38)
PANEL = (24, 30, 58)
EDGE = (232, 184, 60)
DIM = (120, 128, 170)
WHITE = (248, 248, 240)
GOLD = (255, 220, 90)
KIND_COL = {"pokemon": (232, 96, 72), "trainer": (96, 160, 232), "energy": (240, 200, 60)}

LEFT = pygame.Rect(8, 52, 300, 516)
MID = pygame.Rect(316, 52, 396, 516)
RIGHT = pygame.Rect(720, 52, 296, 516)
FILTERS = ("All", "Pokemon", "Trainer", "Energy")
TYPES = ("Fire", "Water", "Grass", "Lightning", "Psychic", "Fighting", "Darkness", "Metal", "Colorless")
LIST_TOP = 128             # where the card list starts in the right window (under the search, tabs and types)
MINI = (36, 50)            # a deck card in the middle
GRID = (84, 117)           # a card in the list
LIST_COLS, LIST_ROWS = 3, 3
ROW_H = GRID[1] + 26       # one row of the list, in pixels
ART = (284, 390)           # the focused card on the left, alone           # the focused card on the left
F24 = pixel_font.Font(U.FONT_PATH, 24)


def bounded(font, label, w, h):
    return font.at_most(w, h, label, min_size=14) if pixel_font.SIZE else font


def sort_key(cid):
    c = CARDS[cid]
    order = {"pokemon": 0, "trainer": 1, "energy": 2}[c.kind]
    return (order, c.type or c.energyType or "", c.stage or 0, c.name, cid)


def rounded(s, rect, fill, edge=None, width=2, r=10):
    pygame.draw.rect(s, fill, rect, border_radius=r)
    if edge:
        pygame.draw.rect(s, edge, rect, width, border_radius=r)


class DeckEditor:
    def __init__(self, pd):
        self.pd = pd
        slots = getattr(pd, "decks", None) or [{}, {}, {}, {}]
        self.active = getattr(pd, "deck_slot", 0)              # the slot the duels use
        self.works = [dict(x) for x in slots] + [{} for _ in range(4 - len(slots))]
        self.works[self.active] = dict(pd.deck)
        self.starts = [dict(x) for x in self.works]
        self.slot = self.active                               # the slot on screen
        self.work = self.works[self.slot]
        self.W, self.H = (768, 576) if D2.eff_mode() == 3 else (W, H)
        self.compact = self.W < W
        self.LEFT, self.MID, self.RIGHT = LEFT, MID, RIGHT
        self.MINI, self.GRID, self.ART = MINI, GRID, ART
        self.LIST_TOP, self.LIST_COLS, self.LIST_ROWS, self.ROW_H = LIST_TOP, LIST_COLS, LIST_ROWS, ROW_H
        self.deck_cols = 10
        if self.compact:
            self.LEFT = pygame.Rect(8, 52, 184, 516)
            self.MID = pygame.Rect(200, 52, 278, 516)
            self.RIGHT = pygame.Rect(486, 52, 274, 516)
            self.MINI, self.GRID, self.ART = (30, 41), (76, 105), (170, 234)
            self.ROW_H = self.GRID[1] + 26
            self.deck_cols = 8
        self.canvas = pygame.Surface((self.W, self.H)).convert()
        self.detail = None
        self.filter = 0
        self.tfilter = None          # the selected Pokemon type, independent of the Energy category
        self.win = "list"            # deck/list, types/tabs/search, or the top-right Save button
        self.fi = 0                  # focused category tab
        self.ti = 0                  # focused Pokemon type icon
        self.li = 0                  # list cursor
        self.di = 0                  # deck cursor
        self.scroll = 0.0            # list: the first row shown, in rows (fractions too: smooth scrolling)
        self.view = 0.0              # where the list is drawn now, easing to self.scroll
        self.fling = 0.0             # a swipe let go keeps the list moving a little (rows a frame)
        self.track = []              # the finger's last (time, y) while swiping, for the fling
        self.info_y = 0.0            # the card text on the left scrolls too (user, 2026-12-16)
        self.info_h = 0              # how tall that text is
        self.info_drag = None
        self.focus = None            # the card shown on the left
        self.message = ""
        self.msg_t = 0
        self.confirm = None          # leaving with changes: "Save" / "Discard" / "Keep editing"
        self.result = None           # "save" or "discard" when done
        self.saved_note = "Deck saved."
        self.drag = None             # {"src": "list"/"deck", "cid", "start", "pos", "live"}
        self.swipe = None            # swiping the list: (finger's first y, scroll then)
        self.slide = None            # dragging the slider: where on the handle it was grabbed
        self.query = ""              # the search bar over the Card List (user, 2026-12-16)
        self.typing = False          # the keyboard is up and letters go to the search bar
        self.refresh()

    # ------------------------------------------------------------ data
    def refresh(self):
        kinds = {0: None, 1: "pokemon", 2: "trainer", 3: "energy"}
        k = kinds[self.filter]
        q = self.query.strip().lower()
        t = self.tfilter
        self.list = [cid for cid in sorted(self.pd.card_pool, key=sort_key) if (k is None or CARDS[cid].kind == k)
                     and (not q or q in T.clean(CARDS[cid].name).lower())
                     and (t is None or (CARDS[cid].kind == "pokemon" and CARDS[cid].type == t))]
        self.deck = [cid for cid in sorted(self.work, key=sort_key) for _ in range(self.work[cid])]
        self.li = min(self.li, max(0, len(self.list) - 1))
        self.di = min(self.di, max(0, len(self.deck) - 1))
        if self.focus is None:
            self.focus = self.list[0] if self.list else (self.deck[0] if self.deck else None)

    def total(self):
        return sum(self.work.values())

    def say(self, text):
        self.message = text
        self.msg_t = pygame.time.get_ticks()

    def can_add(self, cid):
        c = CARDS[cid]
        n = self.work.get(cid, 0) + 1
        cap = D.player_copy_limit(c)
        owned = self.pd.card_pool.get(cid, 0)
        if self.total() >= DECK_SIZE:
            return "The deck already has %d cards." % DECK_SIZE
        if n > owned:
            return "You only own %d." % owned
        if cap is not None:
            same = sum(v for k, v in self.work.items() if CARDS[k].name == c.name and k != cid)
            if same + n > cap:
                return "Only %d copies of %s in a deck." % (cap, T.clean(c.name))
        return None

    def add(self, cid):
        why = self.can_add(cid)
        if why:
            audio.sfx("error")
            self.say(why)
            return
        self.work[cid] = self.work.get(cid, 0) + 1
        audio.sfx("select")
        self.refresh()

    def remove(self, cid):
        if not self.work.get(cid):
            audio.sfx("error")
            return
        self.work[cid] -= 1
        if not self.work[cid]:
            del self.work[cid]
        audio.sfx("move")
        self.refresh()

    def problem(self, work=None):
        work = self.work if work is None else work
        n = sum(work.values())
        if n != DECK_SIZE:
            return "A deck needs exactly %d cards (it has %d)." % (DECK_SIZE, n)
        if not any(CARDS[k].kind == "pokemon" and CARDS[k].stage == 0 for k in work):
            return "Your deck needs at least one Basic Pokemon."
        return None

    def save(self):
        self.stop_typing()
        why = self.problem()
        if why:
            # the deck on screen isn't ready: it is kept as a draft if the deck in use still is
            if self.slot != self.active and self.problem(self.works[self.active]) is None:
                audio.sfx("save")
                self.saved_note = "Deck %d saved as a draft. Deck %d is still in use." % (self.slot + 1, self.active + 1)
                self.result = "save"
                return True
            audio.sfx("error")
            self.say(why)
            return False
        audio.sfx("save")
        self.active = self.slot                               # the saved deck is the one you duel with
        self.saved_note = "Deck %d saved. You'll duel with it." % (self.slot + 1)
        self.result = "save"
        return True

    def set_slot(self, i):
        """Show another of the four deck slots."""
        if i == self.slot:
            return
        audio.sfx("move")
        self.slot = i
        self.work = self.works[i]
        self.di = 0
        self.refresh()

    def leave(self):
        self.stop_typing()
        if self.works == self.starts:
            self.result = "discard"
            return
        audio.sfx("select")
        self.confirm = 0

    # ------------------------------------------------------------ layout
    def list_rect(self, i):
        row, col = divmod(i, self.LIST_COLS) if i >= 0 else (0, 0)
        row -= self.scroll
        x0 = self.RIGHT.x + 8                         # left-aligned: the slider runs down the right edge
        return pygame.Rect(x0 + col * (self.GRID[0] + 8), self.RIGHT.y + self.LIST_TOP + round((row - self.view + self.scroll) * self.ROW_H), *self.GRID)

    def deck_rect(self, i):
        row, col = divmod(i, self.deck_cols)
        return pygame.Rect(self.MID.x + (10 if self.compact else 14) + col * (self.MINI[0] + 1), self.MID.y + 52 + row * (self.MINI[1] + 5), *self.MINI)

    def buttons(self):
        b = {"back": pygame.Rect(8, 6, 44, 38), "save": pygame.Rect(self.W - 128, 6, 120, 38),
             "clear": pygame.Rect(self.MID.right - (70 if self.compact else 92), self.MID.y + 8, 62 if self.compact else 80, 32),
             "plus": pygame.Rect(self.LEFT.x + 10, self.LEFT.bottom - 50, 76 if self.compact else 130, 40),
             "minus": pygame.Rect(self.LEFT.right - (86 if self.compact else 140), self.LEFT.bottom - 50, 76 if self.compact else 130, 40),
             "track": pygame.Rect(self.RIGHT.right - 14, self.RIGHT.y + self.LIST_TOP, 8, self.RIGHT.h - self.LIST_TOP - 10)}
        for i, _ in enumerate(TYPES):                         # the type row: an Energy each
            b["t%d" % i] = pygame.Rect(self.RIGHT.x + 8 + i * (28 if self.compact else 31), self.RIGHT.y + 88, 26 if self.compact else 29, 32)
        for i, _ in enumerate(FILTERS):
            b["f%d" % i] = pygame.Rect(self.RIGHT.x + 8 + i * (64 if self.compact else 70), self.RIGHT.y + 48, 61 if self.compact else 66, 34)
        b["search"] = pygame.Rect(self.RIGHT.x + 8, self.RIGHT.y + 8, self.RIGHT.w - 16, 34)
        for i in range(4):                                    # the deck slots
            b["slot%d" % i] = pygame.Rect(self.MID.x + 10 + i * (34 if self.compact else 46), self.MID.y + 8, 31 if self.compact else 42, 34)
        if self.compact:
            b["read"] = pygame.Rect(self.LEFT.x + 8, self.LEFT.y + 320, self.LEFT.w - 16, 50)
        if self.query:
            b["sclear"] = pygame.Rect(b["search"].right - 34, b["search"].y + 2, 30, 30)
        return b

    # ------------------------------------------------------------ search
    def start_typing(self):
        import audio
        audio.sfx("select")
        self.typing = True
        try:
            pygame.key.start_text_input()            # Android: the on-screen keyboard comes up
            pygame.key.set_text_input_rect(pygame.Rect(0, 0, 1, 1))
        except Exception:
            pass

    def stop_typing(self):
        if self.typing:
            self.typing = False
            try:
                pygame.key.stop_text_input()
            except Exception:
                pass

    def set_query(self, q):
        self.query = q[:24]
        self.li = 0
        self.scroll = self.view = 0.0
        self.refresh()
        if self.list:
            self.focus = self.list[0]

    def type_events(self, event_list):
        """While typing, the letters (and Backspace / Enter / Back) go to the search bar and nothing else."""
        if not self.typing:
            return event_list
        out = []
        for e in event_list:
            if e.type == pygame.TEXTINPUT:
                self.set_query(self.query + e.text)
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_BACKSPACE:
                    self.set_query(self.query[:-1])
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE, pygame.K_AC_BACK):
                    self.stop_typing()
            elif e.type == pygame.KEYUP:
                pass
            elif e.type == pygame.MOUSEBUTTONDOWN and not self.buttons()["search"].collidepoint(e.pos):
                self.stop_typing()                    # a tap anywhere else puts the keyboard away
                out.append(e)
            else:
                out.append(e)
        return out

    def max_scroll(self):
        rows = (len(self.list) + self.LIST_COLS - 1) // self.LIST_COLS
        return max(0.0, rows - (self.RIGHT.h - (self.LIST_TOP if self.compact else 100)) / self.ROW_H)

    def shown(self):
        """The list indexes on screen now (the rows the eased view shows, half-shown ones too)."""
        first = max(0, int(self.view)) * self.LIST_COLS
        return range(first, min(len(self.list), (int(self.view) + self.LIST_ROWS + 2) * self.LIST_COLS))

    def clamp(self, v):
        return max(0.0, min(self.max_scroll(), v))

    def thumb_rect(self):
        """The slider's handle on its track: its size is the share of the collection on screen."""
        tr = self.buttons()["track"]
        rows = max(1, (len(self.list) + self.LIST_COLS - 1) // self.LIST_COLS)
        h = max(36, int(tr.h * min(1.0, self.LIST_ROWS / rows)))
        top = self.max_scroll()
        y = tr.y + (int((tr.h - h) * min(1.0, max(0.0, self.view / top))) if top else 0)
        return pygame.Rect(tr.x - 4, y, tr.w + 8, h)

    def slide_to(self, y, grab):
        """Drag the slider: the handle's middle (less where it was grabbed) follows the finger."""
        tr = self.buttons()["track"]
        h = self.thumb_rect().h
        top = self.max_scroll()
        if top and tr.h > h:
            f = (y - grab - tr.y) / (tr.h - h)
            self.scroll = self.view = self.clamp(f * top)

    def keep_visible(self):
        row = self.li // self.LIST_COLS
        rows_seen = (self.RIGHT.h - (self.LIST_TOP if self.compact else 100)) / self.ROW_H
        if row < self.scroll:
            self.scroll = float(row)
        elif row + 1 > self.scroll + rows_seen:
            self.scroll = self.clamp(row + 1 - rows_seen)

    # ------------------------------------------------------------ input
    def open_detail(self):
        if self.focus:
            import duel_zoom as Z
            self.detail = Z.CardView([(CARDS[self.focus], None, "", None)], 0)

    def update(self, presses, taps):
        if self.detail is not None:
            off = (self.W - 640)//2
            if self.detail.handle(presses, [(x-off, y) for x, y in taps]):
                self.detail = None
                audio.sfx("back")
            return
        if self.confirm is not None:
            return self.update_confirm(presses, taps)
        for b in presses:
            if b == "cancel":
                self.leave()
            elif b == "start":
                self.save()
            elif b == "run" and self.compact:
                self.open_detail()
                return
            elif b == "select":
                self.set_filter((self.filter + 1) % len(FILTERS))
            elif b == "affirm":
                if self.win == "list" and self.list:
                    self.add(self.list[self.li])
                elif self.win == "deck" and self.deck:
                    self.remove(self.deck[self.di])
                elif self.win == "tabs":
                    self.set_filter(self.fi)
                elif self.win == "types":
                    self.toggle_type(self.ti)
                elif self.win == "search":
                    self.start_typing()
                    return
                elif self.win == "save":
                    self.save()
                    return
            elif b in ("up", "down", "left", "right"):
                self.move(b)
        btn = self.buttons()
        for pos in taps:
            hit = next((k for k in ("sclear", "search") if k in btn and btn[k].collidepoint(pos)), None) or \
                next((k for k, r in btn.items() if r.collidepoint(pos)), None)
            if hit == "sclear":
                self.set_query("")
                continue
            if hit == "search":
                self.win = "search"
                if not self.typing:
                    self.start_typing()
                continue
            if hit == "back":
                self.leave()
            elif hit == "save":
                self.save()
            elif hit == "read":
                self.open_detail()
                return
            elif hit == "clear":
                if self.work:
                    self.work.clear()
                    audio.sfx("move")
                    self.refresh()
            elif hit == "plus" and self.focus:
                self.add(self.focus)
            elif hit == "minus" and self.focus:
                self.remove(self.focus)
            elif hit and hit.startswith("slot"):
                self.set_slot(int(hit[4:]))
            elif hit and hit.startswith("f"):
                self.set_filter(int(hit[1:]))
            elif hit and hit[0] == "t" and hit[1:].isdigit():
                self.win = "list"
                self.toggle_type(int(hit[1:]))
            else:
                self.tap_card(pos)
        cur = (self.list[self.li] if self.win == "list" and self.list else
               self.deck[self.di] if self.win == "deck" and self.deck else None)
        if presses and cur:
            self.focus = cur

    def tap_card(self, pos):
        for i in self.shown():
            if self.list_rect(i).collidepoint(pos) and self.list_clip().collidepoint(pos):
                cid = self.list[i]
                if self.win == "list" and self.li == i and self.focus == cid:
                    self.add(cid)          # a second tap adds it
                else:
                    audio.sfx("move")
                self.win, self.li, self.focus = "list", i, cid
                return
        for i in range(len(self.deck)):
            if self.deck_rect(i).collidepoint(pos):
                cid = self.deck[i]
                if self.win == "deck" and self.di == i and self.focus == cid:
                    self.remove(cid)       # a second tap takes it out
                else:
                    audio.sfx("move")
                self.win, self.di, self.focus = "deck", min(i, max(0, len(self.deck) - 1)), cid
                return

    def card_at(self, pos):
        for i in self.shown():
            if self.list_rect(i).collidepoint(pos) and self.list_clip().collidepoint(pos):
                return "list", i, self.list[i]
        for i in range(len(self.deck)):
            if self.deck_rect(i).collidepoint(pos):
                return "deck", i, self.deck[i]
        return None

    def drag_events(self, event_list):
        """Master Duel's drag and drop: pick a card up from the list and drop it on the deck to add it, or pick
        one up from the deck and drop it outside to take it out. A press that doesn't move stays a tap."""
        if self.detail is not None or self.confirm is not None:
            self.drag = None
            return event_list
        event_list = self.type_events(event_list)
        out = []
        for e in event_list:
            # the slider beside the Card List: drag it (or tap its track) to look through the collection
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.max_scroll() and \
                    self.buttons()["track"].inflate(12 if self.compact else 36, 12).collidepoint(e.pos):
                th = self.thumb_rect()
                grab = e.pos[1] - th.y if th.inflate(12 if self.compact else 36, 0).collidepoint(e.pos) else th.h // 2
                self.slide = grab
                self.slide_to(e.pos[1], grab)
                continue
            if self.slide is not None:
                if e.type == pygame.MOUSEMOTION:
                    self.slide_to(e.pos[1], self.slide)
                    continue
                if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.slide = None
                    continue
            if e.type == pygame.MOUSEWHEEL:
                mp = pygame.mouse.get_pos()
                if not self.LEFT.collidepoint(mp):
                    self.scroll = self.clamp(self.scroll - e.y * 0.6)
                continue
            # the card text on the left: a finger moves it up and down
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.info_rect().collidepoint(e.pos) \
                    and self.info_h > self.info_rect().h:
                self.info_drag = (e.pos[1], self.info_y)
                continue
            if self.info_drag is not None:
                if e.type == pygame.MOUSEMOTION:
                    self.info_y = self.info_drag[1] - (e.pos[1] - self.info_drag[0])
                    continue
                if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.info_drag = None
                    continue
            if self.swipe is not None:               # a finger swiping the Card List up or down
                if e.type == pygame.MOUSEMOTION:
                    self.swipe_to(e.pos[1])
                    continue
                if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.end_swipe()
                    continue
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                hit = self.card_at(e.pos)
                if hit:
                    self.drag = {"src": hit[0], "i": hit[1], "cid": hit[2], "start": e.pos, "pos": e.pos,
                                 "live": False}
                    continue
                if self.list_clip().collidepoint(e.pos):
                    self.begin_swipe(e.pos[1])            # only the card list; the type buttons above it must get taps
                    continue
            elif e.type == pygame.MOUSEMOTION and self.drag:
                self.drag["pos"] = e.pos
                sx, sy = self.drag["start"]
                if not self.drag["live"] and self.drag["src"] == "list" and abs(e.pos[1] - sy) > 14 and \
                        abs(e.pos[1] - sy) > abs(e.pos[0] - sx):
                    self.begin_swipe(sy)                  # up or down on the list: a swipe, not a drag
                    self.drag = None
                    self.swipe_to(e.pos[1])
                    continue
                if not self.drag["live"] and abs(e.pos[0] - sx) + abs(e.pos[1] - sy) > 14:
                    self.drag["live"] = True
                    self.focus = self.drag["cid"]
                    audio.sfx("move")
                continue
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
                d, self.drag = self.drag, None
                if not d["live"]:
                    self.tap_card(d["start"])          # just a tap
                elif d["src"] == "list" and self.MID.collidepoint(e.pos):
                    self.win, self.focus = "list", d["cid"]
                    self.add(d["cid"])
                elif d["src"] == "deck" and not self.MID.collidepoint(e.pos):
                    self.win, self.focus = "deck", d["cid"]
                    self.remove(d["cid"])
                continue
            out.append(e)
        return out

    def begin_swipe(self, y):
        self.swipe = (y, self.scroll)
        self.fling = 0.0
        self.track = [(pygame.time.get_ticks(), y)]

    def swipe_to(self, y):
        y0, s0 = self.swipe
        self.scroll = self.view = self.clamp(s0 - (y - y0) / self.ROW_H)    # the list sticks to the finger
        self.track = (self.track + [(pygame.time.get_ticks(), y)])[-5:]

    def end_swipe(self):
        self.swipe = None
        (t0, y0), (t1, y1) = self.track[0], self.track[-1]
        if t1 - t0 > 0 and pygame.time.get_ticks() - t1 < 80:
            self.fling = -(y1 - y0) / max(1, t1 - t0) * 16 / self.ROW_H        # rows a frame, at 60 fps
        self.track = []

    def ease(self):
        """Each frame: a fling slows down, and the drawn list eases to where it should be."""
        if self.swipe is None and abs(self.fling) > 0.002:
            self.scroll = self.clamp(self.scroll + self.fling)
            self.view = self.scroll
            self.fling *= 0.92
            if self.scroll in (0.0, self.max_scroll()):
                self.fling = 0.0
        else:
            self.fling = 0.0
        self.scroll = self.clamp(self.scroll)
        self.view += (self.scroll - self.view) * 0.3
        if abs(self.scroll - self.view) < 0.003:
            self.view = self.scroll

    def list_clip(self):
        return pygame.Rect(self.RIGHT.x + 2, self.RIGHT.y + self.LIST_TOP - 6, self.RIGHT.w - 4, self.RIGHT.h - self.LIST_TOP + 2)

    def info_rect(self):
        return pygame.Rect(self.LEFT.x + 4, self.LEFT.y + self.ART[1] + 14, self.LEFT.w - 8, self.LEFT.h - self.ART[1] - 14 - 92)

    def set_filter(self, f):
        self.filter = f
        if f != 1:
            self.tfilter = None
        self.li = 0
        self.scroll = self.view = 0.0
        audio.sfx("move")
        self.refresh()
        if self.list:
            self.focus = self.list[0]

    def toggle_type(self, i):
        self.ti = i
        t = TYPES[i]
        self.tfilter = None if self.tfilter == t else t
        self.set_filter(1)  # icons filter Pokemon by type, not the Energy category

    def move(self, b):
        audio.sfx("move")
        if self.win == "save":
            if b in ("left", "down"):
                self.win = "search"
            return
        if self.win in ("types", "tabs", "search"):
            self.move_filter_cursor(b)
            return
        if self.win == "list":
            n = len(self.list)
            if b == "up" and self.li < self.LIST_COLS:
                btn = self.buttons()
                self.ti = self.nearest_control(btn, "t", len(TYPES), self.list_rect(self.li).centerx)
                self.win = "types"
                return
            if not n:
                if b == "left":
                    self.win = "deck"
                return
            col = self.li % self.LIST_COLS
            if b == "left" and col == 0:
                self.win = "deck"
                self.di = min(self.di, max(0, len(self.deck) - 1))
                return
            step = {"left": -1, "right": 1, "up": -self.LIST_COLS, "down": self.LIST_COLS}[b]
            if b == "right" and (col == self.LIST_COLS - 1 or self.li + 1 >= n):
                return
            self.li = max(0, min(n - 1, self.li + step))
            self.keep_visible()
        else:
            n = len(self.deck)
            if not n:
                self.win = "list"
                return
            col = self.di % self.deck_cols
            if b == "right" and (col == self.deck_cols-1 or self.di + 1 >= n):
                self.win = "list"
                return
            step = {"left": -1, "right": 1, "up": -self.deck_cols, "down": self.deck_cols}[b]
            self.di = max(0, min(n - 1, self.di + step))

    @staticmethod
    def nearest_control(btn, prefix, count, x):
        return min(range(count), key=lambda i: abs(btn[prefix + str(i)].centerx - x))

    def move_filter_cursor(self, b):
        btn = self.buttons()
        step = {"left": -1, "right": 1}.get(b, 0)
        if self.win == "types":
            if b == "up":
                self.fi = self.nearest_control(btn, "f", len(FILTERS), btn["t%d" % self.ti].centerx)
                self.win = "tabs"
            elif b == "down":
                x = btn["t%d" % self.ti].centerx
                n = min(len(self.list), self.LIST_COLS)
                self.li = min(range(n), key=lambda i: abs(self.list_rect(i).centerx - x)) if n else 0
                self.keep_visible()
                self.win = "list"
            else:
                self.ti = max(0, min(len(TYPES) - 1, self.ti + step))
        elif self.win == "tabs":
            if b == "up":
                self.win = "search"
            elif b == "down":
                self.ti = self.nearest_control(btn, "t", len(TYPES), btn["f%d" % self.fi].centerx)
                self.win = "types"
            else:
                self.fi = max(0, min(len(FILTERS) - 1, self.fi + step))
        elif b == "down":
            self.win = "tabs"
        elif b in ("up", "right"):
            self.win = "save"

    def update_confirm(self, presses, taps):
        opts = self.confirm_rects()
        for b in presses:
            if b in ("up", "left"):
                self.confirm = (self.confirm - 1) % 3
                audio.sfx("move")
            elif b in ("down", "right"):
                self.confirm = (self.confirm + 1) % 3
                audio.sfx("move")
            elif b == "affirm":
                return self.pick_confirm(self.confirm)
            elif b == "cancel":
                self.confirm = None
        for pos in taps:
            for i, r in enumerate(opts):
                if r.collidepoint(pos):
                    return self.pick_confirm(i)

    def pick_confirm(self, i):
        if i == 0:
            if not self.save():
                self.confirm = None
        elif i == 1:
            audio.sfx("move")
            self.result = "discard"
        else:
            self.confirm = None

    def confirm_rects(self):
        return [pygame.Rect(self.W // 2 - 130, 250 + i * 54, 260, 44) for i in range(3)]

    # ------------------------------------------------------------ drawing
    def covered(self):
        """Something is drawn over the big card (a question, a card being dragged): no HD card on top then."""
        return self.detail is not None or self.confirm is not None or bool(self.drag and self.drag.get("live"))

    def draw(self):
        s = self.canvas
        now = pygame.time.get_ticks()
        self.ease()
        if getattr(self, "_shown_focus", None) != self.focus:
            self._shown_focus = self.focus
            self.info_y = 0.0
        s.fill(BG)
        for y in range(0, self.H, 4):                       # a soft diagonal sheen, Master Duel's blue
            pygame.draw.line(s, (20, 26, 50) if (y // 4) % 2 else BG, (0, y), (self.W, y))
        btn = self.buttons()
        self.draw_top(s, btn)
        self.draw_left(s, btn)
        self.draw_mid(s, btn, now)
        self.draw_right(s, btn, now)
        if self.drag and self.drag["live"]:
            d = self.drag
            if d["src"] == "list":                        # the deck lights up where it will go
                glow = pygame.Surface(self.MID.size, pygame.SRCALPHA)
                glow.fill((255, 220, 90, 40))
                s.blit(glow, self.MID.topleft)
                pygame.draw.rect(s, GOLD, self.MID, 4, border_radius=10)
            elif not self.MID.collidepoint(d["pos"]):
                pygame.draw.rect(s, (240, 110, 100), self.MID, 4, border_radius=10)
            img = U.card_image(CARDS[d["cid"]], (84, 117))
            r = img.get_rect(center=(d["pos"][0], d["pos"][1] - 20))
            sh = pygame.Surface(r.size, pygame.SRCALPHA)
            sh.fill((0, 0, 0, 120))
            s.blit(sh, r.move(6, 8))
            s.blit(img, r)
            pygame.draw.rect(s, GOLD, r, 2)
        if self.message and now - self.msg_t < 2600:
            message = U.fit(self.message, F28, self.W - 60)
            r = pygame.Rect(0, 0, F28.size(message)[0] + 40, 44)
            r.midbottom = (self.W // 2, self.H - 12)
            rounded(s, r, (60, 20, 24), (240, 120, 100))
            U.text(s, message, (r.centerx, r.y + 8), F28, WHITE, center=True)
        if self.confirm is not None:
            self.draw_confirm(s)
        if self.detail is not None:
            D2._state["hd"] = []
            U.dim(s, 220)
            self.detail.draw(s.subsurface(((self.W-640)//2, 0, 640, 576)), now)
        return s

    def draw_top(self, s, btn):
        rounded(s, btn["back"], PANEL, EDGE)
        pygame.draw.polygon(s, GOLD, [(btn["back"].x + 12, btn["back"].centery),
                                      (btn["back"].x + 28, btn["back"].y + 8), (btn["back"].x + 28, btn["back"].bottom - 8)])
        U.text(s, "Deck Editor", (64, 10), bounded(U.F32,"Deck Editor",132 if self.compact else 230,38), WHITE, shadow=(0, 0, 0))
        counts = {k: sum(v for c, v in self.work.items() if CARDS[c].kind == k) for k in KIND_COL}
        x = 202 if self.compact else 300
        chip_w = 132 if self.compact else 140
        for k, label in (("pokemon", "Pokemon"), ("trainer", "Trainer"), ("energy", "Energy")):
            r = pygame.Rect(x, 8, chip_w, 34)
            rounded(s, r, PANEL, KIND_COL[k], r=16)
            U.text(s, "%s %d" % (label, counts[k]), (r.centerx, r.y + 6), bounded(U.F24,"%s %d" % (label,counts[k]),r.w-12,r.h-9), WHITE, center=True)
            x += chip_w + 8
        ok = self.problem() is None or (self.slot != self.active and self.problem(self.works[self.active]) is None)
        focused = self.win == "save"
        rounded(s, btn["save"], (56, 64, 128) if focused else (40, 120, 60) if ok else (50, 54, 80),
                GOLD if focused or ok else DIM)
        if focused:
            pygame.draw.rect(s, GOLD, btn["save"].inflate(4, 4), 3, border_radius=10)
        U.text(s, "SAVE", (btn["save"].centerx, btn["save"].y + 6), U.F24, WHITE if focused or ok else DIM, center=True)

    def draw_left(self, s, btn):
        rounded(s, self.LEFT, PANEL, EDGE)
        cid = self.focus
        if not cid:
            return
        c = CARDS[cid]
        # the card alone, as big as the window lets it be (user, 2026-12-16: "better the card alone")
        img = U.card_image(c, self.ART)
        ar = img.get_rect(midtop=(self.LEFT.centerx, self.LEFT.y + 10))
        sh = pygame.Surface(ar.size, pygame.SRCALPHA)
        sh.fill((0, 0, 0, 110))
        s.blit(sh, ar.move(5, 6))
        s.blit(img, ar)
        pygame.draw.rect(s, (8, 12, 24), ar, 2)
        if not self.covered():
            D2.hd_card(c, ar)
        owned, n = self.pd.card_pool.get(cid, 0), self.work.get(cid, 0)
        if self.compact:
            name = T.clean(c.name)
            name_font=U.F32
            if pixel_font.SIZE:
                for sz in range(U.F32.point_size,19,-1):
                    f=U.F32.at_size(sz)
                    if len(U.wrap(name,f,self.LEFT.w-12))<=2 and f.get_height()<=32:
                        name_font=f
                        break
            for i, line in enumerate(U.wrap(name, name_font, self.LEFT.w - 12)[:2]):
                U.text(s, line, (self.LEFT.centerx, ar.bottom + 8 + i*28), name_font, WHITE, center=True)
            read = btn["read"]
            rounded(s, read, (40, 70, 130), EDGE)
            U.text(s, "Read card", (read.centerx, read.y + 10), bounded(U.F32,"Read card",read.w-12,read.h-14), WHITE, center=True)
            U.text(s, "In deck %d" % n, (self.LEFT.centerx, self.LEFT.bottom - 112), bounded(U.F32,"In deck %d" % n,self.LEFT.w-12,29), GOLD, center=True)
            U.text(s, "Owned %d" % owned, (self.LEFT.centerx, self.LEFT.bottom - 82), bounded(U.F32,"Owned %d" % owned,self.LEFT.w-12,29), WHITE, center=True)
        else:
            U.text(s, "In deck %d  Owned %d" % (n, owned), (self.LEFT.centerx, self.LEFT.bottom - 84), F24, GOLD, center=True)
        for key, label, ok in (("plus", "+1", self.can_add(cid) is None), ("minus", "-1", n > 0)):
            r = btn[key]
            rounded(s, r, (40, 70, 130) if ok else (40, 44, 64), EDGE if ok else DIM)
            U.text(s, label, (r.centerx, r.y + 4), F28, WHITE if ok else DIM, center=True)

    def draw_info(self, s, c, y, width):
        """The focused card at a glance (user, 2026-12-16: "a lot of boring text"): its name and type, its
        stage and HP, each attack as energy icons, name and damage (its effect short, under it), and weakness,
        resistance and retreat as icons."""
        x0, w = 4, width - 14
        name = T.clean(c.name)
        icon_w = 30 if c.get("type") else 0
        U.text(s, U.fit(name, F32, w - icon_w - 4), (x0, y), F32, GOLD)
        if c.get("type"):
            s.blit(U.energy_icon(c["type"], 28), (x0 + w - 28, y + 3))
        y += 38

        def pill(label, x, col):
            r = pygame.Rect(x, y, F24.size(label)[0] + 16, 28)
            rounded(s, r, col, None, r=8)
            U.text(s, label, (r.centerx, r.y + 3), F24, WHITE, center=True)
            return r.right + 6

        def effect(text, yy, room=None, big=False):
            """An effect, whole and easy to read: the window scrolls when it is long."""
            text = T.clean(text or "")
            if not text:
                return yy
            for line in U.wrap(text, F24, w - 8):
                U.text(s, line, (x0 + 4, yy), F24, (210, 214, 236))
                yy += 25
            return yy

        if c.kind == "pokemon":
            stage = ("Basic", "Stage 1", "Stage 2")[min(2, c.stage or 0)]
            x = pill(stage, x0, (60, 90, 150))
            hp = "HP %s" % c.hp
            U.text(s, hp, (x0 + w - F32.size(hp)[0], y - 2), F32, (255, 120, 110))
            y += 36
            blocks = []
            if c.get("power"):
                blocks.append(("power", c["power"]))
            blocks += [("attack", a) for a in (c.get("attacks") or [])]
            for kind, a in blocks:
                if kind == "power":
                    U.text(s, U.fit("Power: " + T.clean(a.get("name", "")), F28, w - 8), (x0 + 4, y), F28,
                           (230, 140, 255))
                    y += 32
                else:
                    cost = a.get("cost") or []
                    xx = x0 + 2
                    isz = 26 if len(cost) <= 3 else 22
                    for t in cost:
                        s.blit(U.energy_icon(t, isz), (xx, y + 2 + (26 - isz) // 2))
                        xx += isz + 1
                    dmg = str(a.get("damage") or "")
                    dw = F32.size(dmg)[0] if dmg else 0
                    U.text(s, U.fit(T.clean(a.get("name", "")), F28, x0 + w - 6 - dw - 6 - (xx + 4)),
                           (xx + 4, y), F28, WHITE)
                    if dmg:
                        U.text(s, dmg, (x0 + w - 4 - dw, y - 2), F32, GOLD)
                    y += 34
                y = effect(a.get("text"), y)
                pygame.draw.line(s, (52, 60, 100), (x0, y + 4), (x0 + w, y + 4), 1)
                y += 10
            # the foot: three little icon slots
            fy = y + 2
            slots = (("Weak", [c["weakness"]] if c.get("weakness") else []),
                     ("Resist", [c["resistance"]] if c.get("resistance") else []),
                     ("Retreat", ["Colorless"] * int(c.get("retreat") or 0)))
            sw = w // 3
            for k, (label, icons) in enumerate(slots):
                cx = x0 + k * sw + sw // 2
                U.text(s, label, (cx, fy), F24, DIM, center=True)
                if icons:
                    size = 26 if len(icons) < 3 else 22 if len(icons) < 4 else 18
                    total = len(icons) * (size + 1) - 1
                    xx = cx - total // 2
                    for t in icons:
                        s.blit(U.energy_icon(t, size), (xx, fy + 26 + (26 - size) // 2))
                        xx += size + 1
                else:
                    U.text(s, "-", (cx, fy + 24), F24, DIM, center=True)
            return fy + 58
        else:
            col = (150, 110, 40) if c.kind == "trainer" else (60, 120, 80)
            pill(c.kind.title(), x0, col)
            y += 36
            text = c.get("text") or ""
            if c.kind == "energy":                      # a big energy symbol and what it gives
                nm = T.clean(c.name)
                if nm.startswith("Double Colorless"):
                    icons, text = ["Colorless", "Colorless"], "Gives 2 Colorless Energy."
                else:
                    t = c.get("type") or nm.split()[0]
                    icons, text = [t], text or "Gives 1 %s Energy." % t
                size = 48
                cx = width // 2
                xx = cx - (len(icons) * (size + 8) - 8) // 2
                for t in icons:
                    s.blit(U.energy_icon(t, size), (xx, y + 2))
                    xx += size + 8
                y += size + 10
                for line in U.wrap(text, F28, w - 8):
                    U.text(s, line, (cx, y), F28, WHITE, center=True)
                    y += 30
                return y
            for line in U.wrap(T.clean(text), F28, w - 8):
                U.text(s, line, (x0 + 4, y), F28, (220, 224, 244))
                y += 30
            return y

    def draw_mid(self, s, btn, now):
        rounded(s, self.MID, PANEL, EDGE)
        t = self.total()
        for i in range(4):                                    # the four deck slots, the one in use starred
            r = btn["slot%d" % i]
            on, empty = i == self.slot, not self.works[i]
            rounded(s, r, (200, 220, 60) if on else (34, 42, 78), WHITE if on else DIM, r=8)
            U.text(s, str(i + 1), (r.centerx, r.y + 2), bounded(F32,str(i+1),r.w-6,r.h-5), (20, 24, 40) if on else (DIM if empty else WHITE),
                   center=True)
            if i == self.active:
                pygame.draw.circle(s, GOLD, (r.right - 5, r.y + 5), 5)
                pygame.draw.circle(s, (20, 24, 40), (r.right - 5, r.y + 5), 5, 1)
        col = GOLD if t == DECK_SIZE else ((240, 120, 100) if t > DECK_SIZE else WHITE)
        count_x = self.MID.x + (142 if self.compact else 196)
        count = "%d/%d" % (t, DECK_SIZE)
        U.text(s, count, (count_x, self.MID.y + 8), bounded(F28 if self.compact else F32,count,btn["clear"].x-count_x-4,32), col)
        rounded(s, btn["clear"], (70, 30, 36), (220, 110, 100), r=8)
        U.text(s, "Clear", (btn["clear"].centerx, btn["clear"].y + 5), U.F24, WHITE, center=True)
        for i, cid in enumerate(self.deck):
            r = self.deck_rect(i)
            s.blit(U.card_image(CARDS[cid], self.MINI), r.topleft)
            if not self.covered():
                D2.hd_card(CARDS[cid], r, over=[pygame.Rect(r.x, r.bottom - 3, r.w, 3)])
            pygame.draw.rect(s, KIND_COL[CARDS[cid].kind], (r.x, r.bottom - 3, r.w, 3))
        for i in range(len(self.deck), DECK_SIZE):     # the empty places still to fill
            r = self.deck_rect(i)
            pygame.draw.rect(s, (40, 48, 84), r, 1, border_radius=3)
        if self.win == "deck" and self.deck:
            r = self.deck_rect(self.di).inflate(6, 6)
            pulse = 160 + int(80 * abs(((now // 4) % 200) / 100.0 - 1))
            pygame.draw.rect(s, (255, pulse, 60), r, 3, border_radius=4)
        hint = "A: remove   SELECT: filter   START: save" if self.win == "deck" else \
               "A: add   SELECT: filter   START: save"
        help_line = ("Up from cards: filters and search" if self.win in ("list", "deck") else
                     "A: choose   Arrows: move")
        if self.win == "save":
            help_line, hint = "A: save deck", "Down: back to search"
        elif self.win == "search":
            help_line, hint = "A: search   Up: Save", "START: save"
        elif self.compact:
            help_line, hint = "A: add/remove   X: read", "SELECT: filter   START: save"
        U.text(s, U.fit(help_line, F24, self.MID.w - 16), (self.MID.centerx, self.MID.bottom - 60), F24, DIM, center=True)
        U.text(s, U.fit(hint, F24, self.MID.w - 16), (self.MID.centerx, self.MID.bottom - 32), F24, DIM, center=True)

    def draw_right(self, s, btn, now):
        rounded(s, self.RIGHT, PANEL, EDGE)
        sb = btn["search"]                           # the search bar
        rounded(s, sb, (236, 238, 248) if self.typing else (34, 42, 78), GOLD if self.typing else DIM, r=8)
        if self.win == "search" and not self.typing:
            pygame.draw.rect(s, GOLD, sb.inflate(4, 4), 3, border_radius=8)
        ink = (20, 24, 40) if self.typing else WHITE
        cx, cy = sb.x + 17, sb.centery - 2           # a magnifying glass
        pygame.draw.circle(s, ink if self.typing else DIM, (cx, cy), 7, 2)
        pygame.draw.line(s, ink if self.typing else DIM, (cx + 5, cy + 5), (cx + 10, cy + 10), 3)
        room = sb.w - 40 - (36 if self.query else 0) - max(40,U.F24.size(str(len(self.list)))[0]+8)
        if self.query or self.typing:
            shown = self.query
            while shown and U.F24.size(shown)[0] > room:
                shown = shown[1:]
            U.text(s, shown, (sb.x + 32, sb.y + 5), U.F24, ink)
            if self.typing and int(now * 2) % 2 == 0:  # the caret
                x = sb.x + 32 + U.F24.size(shown)[0] + 2
                pygame.draw.line(s, ink, (x, sb.y + 5), (x, sb.bottom - 7), 2)
        else:
            U.text(s, "Search Card List", (sb.x + 32, sb.y + 5), bounded(U.F24,"Search Card List",room,sb.h-8), DIM)
        n = "%d" % len(self.list)
        U.text(s, n, (sb.right - (40 if self.query else 10) - U.F24.size(n)[0], sb.y + 5), U.F24, DIM if not self.typing else (90, 96, 120))
        if self.query:
            r = btn["sclear"]
            pygame.draw.line(s, ink, (r.x + 9, r.y + 9), (r.right - 9, r.bottom - 9), 3)
            pygame.draw.line(s, ink, (r.right - 9, r.y + 9), (r.x + 9, r.bottom - 9), 3)
        for i, name in enumerate(FILTERS):
            r = btn["f%d" % i]
            on = i == self.filter
            rounded(s, r, (200, 220, 60) if on else (34, 42, 78), WHITE if on else DIM, r=8)
            filter_font=bounded(F20,name,r.w-4,r.h-8)
            U.text(s,U.fit(name,filter_font,r.w-4),(r.centerx,r.y+7),filter_font, (20, 24, 40) if on else WHITE,
                   center=True)
            if self.win == "tabs" and self.fi == i:
                pygame.draw.rect(s, GOLD, r.inflate(4, 4), 3, border_radius=8)
        for i, t in enumerate(TYPES):                   # the type row
            r = btn["t%d" % i]
            on = t == self.tfilter
            if on:
                rounded(s, r.inflate(2, 2), (200, 220, 60), WHITE, r=8)
            ic = U.energy_icon(t, 24)
            if self.tfilter and not on:
                ic = ic.copy()
                ic.fill((110, 110, 120), special_flags=pygame.BLEND_MULT)
            s.blit(ic, ic.get_rect(center=r.center))
            if self.win == "types" and self.ti == i:
                pygame.draw.rect(s, GOLD, r.inflate(4, 4), 3, border_radius=8)
        s.set_clip(self.list_clip())
        for i in self.shown():
            cid = self.list[i]
            r = self.list_rect(i)
            owned, n = self.pd.card_pool.get(cid, 0), self.work.get(cid, 0)
            img = U.card_image(CARDS[cid], self.GRID)
            if n >= owned:
                img = img.copy()
                img.fill((130, 130, 130), special_flags=pygame.BLEND_MULT)
            s.blit(img, r.topleft)
            pygame.draw.rect(s, (8, 12, 24), r, 1)
            badge = pygame.Rect(r.right - 30, r.bottom - 24, 30, 24)
            if not self.covered():
                D2.hd_card(CARDS[cid], r, dim=n >= owned, over=[badge], clip=self.list_clip())
            pygame.draw.rect(s, (12, 14, 26), badge, border_radius=5)
            U.text(s, str(owned), (badge.centerx, badge.y + 2), bounded(F24,str(owned),badge.w-4,badge.h-4), WHITE, center=True)
            for k in range(min(n, 3 if n>4 and pixel_font.SIZE else 4)):                 # dots: how many are in the deck
                pygame.draw.circle(s, GOLD, (r.x + 8 + k * 14, r.bottom + 11), 5)
            if n > 4:
                count_font = bounded(F24,"x%d" % n,r.w-48,24)
                U.text(s, "x%d" % n, (r.right if pixel_font.SIZE else r.x+60, r.bottom + 1), count_font, GOLD, right=bool(pixel_font.SIZE))
            if self.win == "list" and i == self.li:
                pulse = 160 + int(80 * abs(((now // 4) % 200) / 100.0 - 1))
                pygame.draw.rect(s, (255, pulse, 60), r.inflate(6, 6), 3, border_radius=4)
        s.set_clip(None)
        tr = btn["track"]                            # the slider
        pygame.draw.rect(s, (20, 26, 52), tr, border_radius=4)
        if self.max_scroll():
            th = self.thumb_rect()
            rounded(s, th, GOLD if self.slide is not None else (150, 160, 210), WHITE, width=1, r=7)
            for k in (-6, 0, 6):                     # grip lines
                pygame.draw.line(s, (40, 46, 80), (th.x + 3, th.centery + k), (th.right - 4, th.centery + k), 1)

    def draw_confirm(self, s):
        sh = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        sh.fill((0, 0, 0, 160))
        s.blit(sh, (0, 0))
        box = pygame.Rect(self.W // 2 - 200, 170, 400, 250)
        rounded(s, box, PANEL, EDGE, 3, 14)
        U.text(s, "Save your changes?", (self.W // 2, box.y + 22), U.F32, WHITE, center=True)
        for i, (r, label) in enumerate(zip(self.confirm_rects(), ("Save", "Discard", "Keep editing"))):
            on = i == self.confirm
            rounded(s, r, (40, 70, 130) if on else (34, 42, 78), GOLD if on else DIM, r=10)
            U.text(s, label, (r.centerx, r.y + 9), U.F24, WHITE, center=True)
