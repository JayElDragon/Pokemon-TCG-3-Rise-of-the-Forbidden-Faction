"""The card album as a binder (user, 2026-12-16: 'redesign the albums, right now you can't see the cards we have').

16:9, three windows like the deck editor:
  left   - the sets, each with its completion bar
  middle - a binder page: 6 x 3 pockets in card-number order; cards you own show their art and how many,
           the missing ones stay as numbered empty pockets
  right  - the chosen card, big, with its name and copies
Pad: arrows move (left from the first column goes back to the sets), A on a set opens it, B goes back.
Touch: tap a set, a card, or the page arrows."""
import math

import pygame

import audio
import display
import tcg_ui as U
from tcg import text as T
from tcg.cards import CARDS

W, H = 1024, 576
BG = (16, 20, 38)
PANEL = (24, 30, 58)
EDGE = (232, 184, 60)
DIM = (120, 128, 170)
WHITE = (248, 248, 240)
GOLD = (255, 220, 90)
SETS = pygame.Rect(8, 52, 222, 516)
BINDER = pygame.Rect(238, 52, 548, 516)
VIEW = pygame.Rect(794, 52, 222, 516)
COLS, ROWS = 6, 3
CW, CH = 80, 112
SET_ROW = 46


def rounded(s, rect, fill, edge=None, width=2, r=10):
    pygame.draw.rect(s, fill, rect, border_radius=r)
    if edge:
        pygame.draw.rect(s, edge, rect, width, border_radius=r)


def number(cid):
    tail = cid.rsplit("-", 1)[-1]
    digits = "".join(ch for ch in tail if ch.isdigit())
    return (int(digits) if digits else 9999, tail)


class Album:
    def __init__(self, pd):
        import shop
        self.pd = pd
        self.sets = list(shop.SHOP_SETS)
        self.names = shop.D.SET_NAMES
        self.canvas = pygame.Surface((W, H)).convert()
        self.si = 0
        self.top = 0              # first set shown in the list
        self.win = "sets"
        self.ci = 0
        self.page = 0
        self.done = False
        self.big = False          # A on a card you have: the card on its own, as big as the screen allows
        self.open_set(0)

    def open_set(self, i):
        self.si = i
        sid = self.sets[i]
        self.cards = sorted((cid for cid, c in CARDS.items() if c.set == sid), key=number)
        self.page = self.ci = 0

    def pages(self):
        return max(1, (len(self.cards) + COLS * ROWS - 1) // (COLS * ROWS))

    def owned(self, cid):
        return self.pd.card_pool.get(cid, 0)

    # ------------------------------------------------------------ layout
    def set_rect(self, i):
        return pygame.Rect(SETS.x + 8, SETS.y + 44 + (i - self.top) * SET_ROW, SETS.w - 16, SET_ROW - 6)

    def visible_sets(self):
        return (SETS.h - 52) // SET_ROW

    def card_rect(self, k):
        row, col = divmod(k, COLS)
        x0 = BINDER.x + (BINDER.w - (COLS * CW + (COLS - 1) * 8)) // 2
        return pygame.Rect(x0 + col * (CW + 8), BINDER.y + 44 + row * (CH + 30), CW, CH)

    def arrows(self):
        return {"prev": pygame.Rect(BINDER.x + 10, BINDER.bottom - 44, 52, 36),
                "next": pygame.Rect(BINDER.right - 62, BINDER.bottom - 44, 52, 36),
                "back": pygame.Rect(8, 6, 44, 38)}

    # ------------------------------------------------------------ input
    def chosen(self):
        idx = self.page * COLS * ROWS + self.ci
        return self.cards[idx] if idx < len(self.cards) else None

    def open_big(self):
        cid = self.chosen()
        if cid and self.owned(cid):
            self.big = True
            audio.sfx("select")
        else:
            audio.sfx("error")

    def update(self, presses, taps):
        if self.big:                       # the big card: Left/Right turn the page of cards, anything else closes it
            for b in presses:
                if b in ("left", "right"):
                    start = (self.page, self.ci)
                    for _ in range(len(self.cards)):     # on to the next card you have
                        was = (self.page, self.ci)
                        self.move(b)
                        if (self.page, self.ci) == was or self.owned(self.chosen() or ""):
                            break
                    if not self.owned(self.chosen() or ""):
                        self.page, self.ci = start
                else:
                    self.big = False
                    audio.sfx("back")
                    return
            if taps:
                self.big = False
                audio.sfx("back")
            return
        for b in presses:
            if b in ("cancel", "start"):
                if self.win == "binder" and b == "cancel":
                    self.win = "sets"
                    audio.sfx("move")
                else:
                    self.done = True
            elif self.win == "sets":
                if b in ("up", "down"):
                    self.open_set((self.si + (1 if b == "down" else -1)) % len(self.sets))
                    self.scroll_sets()
                    audio.sfx("move")
                elif b in ("right", "affirm"):
                    self.win = "binder"
                    audio.sfx("select")
            elif b == "affirm":
                self.open_big()
            else:
                self.move(b)
        btn = self.arrows()
        for pos in taps:
            if btn["back"].collidepoint(pos):
                self.done = True
            elif btn["prev"].collidepoint(pos):
                self.flip(-1)
            elif btn["next"].collidepoint(pos):
                self.flip(1)
            else:
                for i in range(self.top, min(len(self.sets), self.top + self.visible_sets())):
                    if self.set_rect(i).collidepoint(pos):
                        self.open_set(i)
                        self.win = "sets"
                        audio.sfx("select")
                        break
                for k in range(COLS * ROWS):
                    idx = self.page * COLS * ROWS + k
                    if idx < len(self.cards) and self.card_rect(k).collidepoint(pos):
                        if (self.ci, self.win) == (k, "binder"):
                            self.open_big()        # a second tap on the chosen card: show it big
                        else:
                            self.ci, self.win = k, "binder"
                            audio.sfx("move")
                        break
                if VIEW.collidepoint(pos) and self.win == "binder":
                    self.open_big()

    def scroll_sets(self):
        n = self.visible_sets()
        if self.si < self.top:
            self.top = self.si
        elif self.si >= self.top + n:
            self.top = self.si - n + 1

    def flip(self, d):
        p = max(0, min(self.pages() - 1, self.page + d))
        if p != self.page:
            self.page = p
            self.ci = min(self.ci, self.on_page() - 1)
            audio.sfx("move")

    def on_page(self):
        return max(1, min(COLS * ROWS, len(self.cards) - self.page * COLS * ROWS))

    def move(self, b):
        row, col = divmod(self.ci, COLS)
        if b == "left":
            if col == 0:
                if self.page > 0:
                    self.flip(-1)
                    self.ci = min(row * COLS + COLS - 1, self.on_page() - 1)
                else:
                    self.win = "sets"
                    audio.sfx("move")
                return
            self.ci -= 1
        elif b == "right":
            if col == COLS - 1 or self.ci + 1 >= self.on_page():
                if self.page < self.pages() - 1:
                    self.flip(1)
                    self.ci = min(row * COLS, self.on_page() - 1)
                return
            self.ci += 1
        elif b == "up" and row > 0:
            self.ci -= COLS
        elif b == "down" and self.ci + COLS < self.on_page():
            self.ci += COLS
        else:
            return
        audio.sfx("move")

    # ------------------------------------------------------------ drawing
    def draw(self):
        import shop
        s = self.canvas
        now = pygame.time.get_ticks()
        s.fill(BG)
        for y in range(0, H, 4):
            pygame.draw.line(s, (20, 26, 50) if (y // 4) % 2 else BG, (0, y), (W, y))
        btn = self.arrows()
        rounded(s, btn["back"], PANEL, EDGE)
        b = btn["back"]
        pygame.draw.polygon(s, GOLD, [(b.x + 12, b.centery), (b.x + 28, b.y + 8), (b.x + 28, b.bottom - 8)])
        U.text(s, "Card Album", (64, 10), U.F32, WHITE, shadow=(0, 0, 0))
        total_have = sum(shop.owned(self.pd, sid)[0] for sid in self.sets)
        total_all = sum(shop.owned(self.pd, sid)[1] for sid in self.sets)
        txt = "Collected %d / %d" % (total_have, total_all)
        U.text(s, txt, (W - 16 - U.F24.size(txt)[0], 12), U.F24, GOLD)

        # sets
        rounded(s, SETS, PANEL, EDGE)
        U.text(s, "Sets", (SETS.x + 14, SETS.y + 10), U.F24, WHITE)
        for i in range(self.top, min(len(self.sets), self.top + self.visible_sets())):
            sid = self.sets[i]
            r = self.set_rect(i)
            on = i == self.si
            rounded(s, r, (44, 60, 110) if on else (30, 38, 70), GOLD if on and self.win == "sets" else
                    (DIM if on else None), r=8)
            have, total = shop.owned(self.pd, sid)
            U.text(s, U.fit(T.clean(self.names[sid]), U.F16, r.w - 60), (r.x + 8, r.y + 4), U.F16, WHITE)
            U.text(s, "%d/%d" % (have, total), (r.right - 8 - U.F16.size("%d/%d" % (have, total))[0], r.y + 4),
                   U.F16, GOLD if have == total else DIM)
            bar = pygame.Rect(r.x + 8, r.bottom - 12, r.w - 16, 6)
            pygame.draw.rect(s, (14, 18, 34), bar, border_radius=3)
            if have:
                pygame.draw.rect(s, (88, 208, 96) if have == total else (232, 184, 60),
                                 (bar.x, bar.y, max(4, bar.w * have // max(1, total)), bar.h), border_radius=3)

        # binder page
        rounded(s, BINDER, PANEL, EDGE)
        sid = self.sets[self.si]
        U.text(s, U.fit(T.clean(self.names[sid]), U.F24, BINDER.w - 160), (BINDER.x + 14, BINDER.y + 10), U.F24, WHITE)
        pg = "Page %d / %d" % (self.page + 1, self.pages())
        U.text(s, pg, (BINDER.right - 14 - U.F16.size(pg)[0], BINDER.y + 16), U.F16, DIM)
        for k in range(COLS * ROWS):
            idx = self.page * COLS * ROWS + k
            if idx >= len(self.cards):
                break
            cid = self.cards[idx]
            r = self.card_rect(k)
            n = self.owned(cid)
            if n:
                s.blit(U.card_image(CARDS[cid], (CW, CH)), r.topleft)
                pygame.draw.rect(s, (8, 12, 24), r, 1)
                badge = pygame.Rect(r.right - 26, r.bottom - 20, 26, 20)
                display.hd_card(CARDS[cid], r, over=[badge])
                pygame.draw.rect(s, (12, 14, 26), badge, border_radius=4)
                U.text(s, "x%d" % n, (badge.centerx, badge.y + 2), U.F16, GOLD, center=True)
            else:                                       # an empty pocket with the card's number
                pygame.draw.rect(s, (32, 40, 74), r, border_radius=6)
                pygame.draw.rect(s, (52, 62, 104), r, 2, border_radius=6)
                U.text(s, number(cid)[1], (r.centerx, r.centery - 10), U.F24, (70, 82, 130), center=True)
            U.text(s, U.fit(T.clean(CARDS[cid].name) if n else "???", U.F16, CW + 6), (r.centerx, r.bottom + 4),
                   U.F16, WHITE if n else (70, 82, 130), center=True)
            if self.win == "binder" and k == self.ci:
                pulse = 160 + int(80 * abs(((now // 4) % 200) / 100.0 - 1))
                pygame.draw.rect(s, (255, pulse, 60), r.inflate(8, 8), 3, border_radius=6)
        for key, d in (("prev", -1), ("next", 1)):
            r = btn[key]
            ok = 0 <= self.page + d < self.pages()
            rounded(s, r, (34, 42, 78), GOLD if ok else (50, 56, 90), r=16)
            cx, cy = r.center
            pts = [(cx - 9, cy), (cx + 6, cy - 9), (cx + 6, cy + 9)] if d < 0 else \
                  [(cx + 9, cy), (cx - 6, cy - 9), (cx - 6, cy + 9)]
            pygame.draw.polygon(s, GOLD if ok else (50, 56, 90), pts)
        U.text(s, "Tap a card again (or press A) to see it big", (BINDER.centerx, BINDER.bottom - 34), U.F16, DIM,
               center=True)

        # the chosen card
        rounded(s, VIEW, PANEL, EDGE)
        idx = self.page * COLS * ROWS + self.ci
        if self.win == "binder" and idx < len(self.cards):
            cid = self.cards[idx]
            c = CARDS[cid]
            n = self.owned(cid)
            r = pygame.Rect(VIEW.centerx - 95, VIEW.y + 14, 190, 262)
            if n:
                s.blit(U.card_image(c, r.size), r.topleft)
                pygame.draw.rect(s, (8, 12, 24), r, 2)
                display.hd_card(c, r)                  # drawn again at the screen's own resolution
            else:
                s.blit(U.card_image(None, r.size), r.topleft)
                sh = pygame.Surface(r.size, pygame.SRCALPHA)
                sh.fill((0, 0, 0, 110))
                s.blit(sh, r.topleft)
            y = r.bottom + 12
            name = T.clean(c.name) if n else "Not found yet"
            for line in U.wrap(name, U.F24, VIEW.w - 20)[:2]:
                U.text(s, line, (VIEW.centerx, y), U.F24, GOLD if n else DIM, center=True)
                y += 28
            U.text(s, "No. %s" % number(cid)[1], (VIEW.centerx, y + 4), U.F16, DIM, center=True)
            U.text(s, ("You have %d" % n) if n else "Find it in packs", (VIEW.centerx, y + 30), U.F24,
                   WHITE if n else DIM, center=True)
            if n:
                indeck = self.pd.deck.get(cid, 0)
                U.text(s, "In your deck: %d" % indeck, (VIEW.centerx, y + 60), U.F16, DIM, center=True)
        else:
            import pack_art
            art = pack_art.set_pack_sprites(sid)[0]
            f = min(190 / art.get_width(), 300 / art.get_height())
            art = pygame.transform.scale(art, (int(art.get_width() * f), int(art.get_height() * f)))
            s.blit(art, art.get_rect(midtop=(VIEW.centerx, VIEW.y + 16)))
            have, total = shop.owned(self.pd, sid)
            y = VIEW.y + 30 + art.get_height()
            U.text(s, "%d%% complete" % (100 * have // max(1, total)), (VIEW.centerx, y), U.F24, GOLD, center=True)
            for line in U.wrap("Buy its packs at the card shop, or win them in duels.", U.F16, VIEW.w - 24):
                y += 24
                U.text(s, line, (VIEW.centerx, y + 8), U.F16, DIM, center=True)
        if self.big and self.chosen():
            self.draw_big(s)
        return s

    def draw_big(self, s):
        """A on a card: the album dims and the card stands alone in the middle, in HD."""
        cid = self.chosen()
        shade = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        shade.fill((6, 8, 18, 215))
        s.blit(shade, (0, 0))
        h = H - 60
        r = pygame.Rect(0, 0, h * 240 // 330, h)
        r.center = (W // 2, H // 2 - 8)
        import duel_zoom as Z                      # the duel's halo, in the card's colour, breathing
        card = CARDS[cid]
        k = (math.sin(pygame.time.get_ticks() / 300.0) + 1) / 2
        Z.glow(s, r, Z.pal(getattr(card, "type", None) or getattr(card, "energyType", None))[1], 20 + int(k * 8))
        pygame.draw.rect(s, GOLD, r.inflate(10, 10), border_radius=6)
        pygame.draw.rect(s, (8, 12, 24), r.inflate(4, 4))
        s.blit(U.card_image(CARDS[cid], r.size), r.topleft)
        display._state["hd"] = []                  # the binder's HD cards are under the shade now
        display.hd_card(CARDS[cid], r)
        U.text(s, "Left/Right: next card   Any button: close", (W // 2, H - 20), U.F16, DIM, center=True)
