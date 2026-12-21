"""Opening booster packs: the pack drops in, shakes, tears open, the cards fly out face down
and turn over one by one; then you can look through them before the next pack.

    o = BoosterOpening(screen, packs, new_ids, typ)
    # in the event queue:  add_event(o.render, [event_list], persistent_condition=o.active)

packs: a list of packs (each a list of card ids); new_ids: ids the player didn't own before.
Rip the pack open (swipe, tap or A). Press A again during dealing to speed up while preserving the rare reveal. Then Left/Right/Up/Down pick a card; A goes on to
the next pack (B too); START skips the packs still to open. Taps: a card picks it, anywhere else goes on.
"""
import random

import pygame

import audio
from fx_viewport import Viewport, reach
import board_gbc as B
import tcg_ui as U
from tcg.cards import CARDS

# kept for older callers: the colours now live in pack_art.COLOURS
PACK_COLOURS = {k: v[1:] for k, v in __import__("pack_art").COLOURS.items()}
PX = 4                          # pack pixel size on screen (the pack is 192x256)
THUMB = (88, 121)               # small card on the table
BIG = (216, 297)                # the card you're looking at

T_DROP, T_SHAKE, T_TEAR = 520, 520, 420
T_DEAL, T_FLIP = 190, 620      # slow: each card has its moment (user, 2026-12-16)
T_GUARD = 450                   # a press this soon after a pack appears is the one that bought it
T_RARE = 1500                   # the build-up before the best card of a pack turns over
TIER_NAMES = {1: "RARE!", 2: "HOLO RARE!", 3: "ULTRA RARE!"}
TIER_COLOURS = {1: (200, 216, 248), 2: (248, 208, 64), 3: None}     # None: rainbow


def tier(cid):
    """0 nothing special, 1 rare, 2 holo rare, 3 ultra rare (Shining Pokemon, Pokemon-ex)."""
    c = CARDS[cid]
    if c.name.startswith("Shining") or c.name.startswith("Pok\u00e9mon-ex") or c.name.endswith(" ex"):
        return 3
    if holo(cid):
        return 2
    return 1 if getattr(c, "rarity", "") == "rare" else 0


def rarity_sound(cid):
    """Each rarity turns over with its own sound."""
    t = tier(cid)
    if t >= 3:
        return "title_logo"
    if t == 2:
        return "title_sparkle"
    if t == 1:
        return "heal"
    return "select" if getattr(CARDS[cid], "rarity", "") == "uncommon" else "place"


def rainbow(t, k=0):
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(((t / 900) + k * 0.13) % 1, 0.55, 1)
    return int(r * 255), int(g * 255), int(b * 255)


def pack_type(pack):
    """The type most of the pack's Pokemon share."""
    count = {}
    for cid in pack:
        c = CARDS[cid]
        if c.kind == "pokemon" and c.type != "Colorless":
            count[c.type] = count.get(c.type, 0) + 1
    return max(count, key=count.get) if count else "Colorless"


def holo(cid):
    """The numbered rares at the front of each set get a shine."""
    try:
        return int(cid.rsplit("-", 1)[1]) <= 16 and CARDS[cid].kind == "pokemon"
    except ValueError:
        return False


from pack_art import pack_art, pick_pack, set_pack_art  # noqa: E402
import tcg_decks  # noqa: E402


BOX_SKIP_LABEL = "Enter / START: Skip"

def box_skip_rect(height, canvas_width=None):
    from opening_canvas import width
    if canvas_width is None:
        canvas_width = width() * 4
    w = U.F24.size(BOX_SKIP_LABEL)[0] + 28
    return pygame.Rect(canvas_width - w - 12, height - 48, w, 36)


def draw_box_skip(s):
    r = box_skip_rect(s.get_height(), s.get_width())
    pygame.draw.rect(s, B.INK, r)
    pygame.draw.rect(s, B.GOLD, r, 2)
    label = U.F24.render(BOX_SKIP_LABEL, False, B.WHITE)
    s.blit(label, label.get_rect(center=r.center))


class BoosterOpening:
    def __init__(self, screen, packs, new_ids=(), typ=None, *, fixed_canvas=False):
        self.screen = screen
        self.viewport = Viewport(screen, fixed_canvas=fixed_canvas)
        self.packs = [list(p) for p in packs]
        # A box grants all packs together, but only the first copy is new.
        self.first_new_pack = {}
        new_ids = set(new_ids)
        for i, pack in enumerate(self.packs):
            for cid in pack:
                if cid in new_ids:
                    self.first_new_pack.setdefault(cid, i)
        self.fixed_type = typ
        self.input = U.Input()
        self.backdrop = None
        self.done = not self.packs
        self.rng = random.Random()
        self.start_pack(0)

    # ---------------------------------------------------------------- state
    def start_pack(self, i):
        self.pack_i = i
        if i >= len(self.packs):
            self.done = True
            audio.end_jingle("booster")          # leaving the packs stops their jingle too
            return
        self.cards = self.packs[i]
        # Pokemon first, the rare ones last: the best is turned over at the end
        self.cards.sort(key=lambda c: (CARDS[c].kind != "pokemon", holo(c)))
        self.cards.sort(key=lambda c: (tier(c), holo(c)))
        pending = {cid for cid in self.cards if self.first_new_pack.get(cid) == i}
        self.new_slots = set()
        for k, cid in enumerate(self.cards):
            if cid in pending:
                self.new_slots.add(k)
                pending.remove(cid)
        self.best = tier(self.cards[-1]) if self.cards else 0
        self.torn = False           # the player tears the top off: a swipe across it, a tap on it, or A
        self.tear = 0.0
        self.drag = None
        self.typ = self.fixed_type or pack_type(self.cards)
        self.set_id = tcg_decks.pack_set(self.cards)
        self.art = pick_pack(self.set_id, self.typ, sum(map(ord, "".join(self.cards))))
        self.t0 = pygame.time.get_ticks()
        self.shown_at = self.t0
        self.sel = 0
        self.played = set()
        self.sparks = []

    def active(self):
        return not self.done

    def times(self):
        """When each part starts (ms after the pack appears)."""
        deal = T_DROP + T_SHAKE + T_TEAR
        flip = deal + len(self.cards) * T_DEAL + 200
        browse = flip + len(self.cards) * T_FLIP + 250 + (T_RARE + 900 if self.best else 0)
        return deal, flip, browse

    def flip_at(self, k):
        """When card k turns over; the best card waits for its build-up."""
        at = self.times()[1] + k * T_FLIP
        if self.best and k == len(self.cards) - 1:
            at += T_RARE
        return at

    def rip(self):
        if not self.torn:
            self.torn = True
            self.tear = 1.0
            self.t0 = pygame.time.get_ticks() - (T_DROP + T_SHAKE)

    def tear_box(self):
        """The strip of screen a finger tears along: the top of the pack."""
        body = set_pack_art(self.art)[0] if self.art else pack_art(self.typ)[0]
        w, h = body.get_size()
        return pygame.Rect(self.pack_x() - w // 2 - 40, 250 - h // 2 - 70, w + 80, 150)

    def tearing(self, event_list, presses):
        """While the pack waits to be torn: follow the finger across its top."""
        if "affirm" in presses and pygame.time.get_ticks() - self.shown_at > T_GUARD:
            self.rip()
            return
        zone = self.tear_box()
        for e in event_list:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and zone.collidepoint(e.pos):
                self.drag = (e.pos[0], e.pos[0])
            elif e.type == pygame.MOUSEMOTION and self.drag and e.buttons and e.buttons[0]:
                x0, _ = self.drag
                self.drag = (x0, e.pos[0])
                was = self.tear
                self.tear = max(self.tear, min(1.0, abs(e.pos[0] - x0) / (zone.w - 80)))
                if int(self.tear * 6) > int(was * 6):
                    audio.sfx("crunch")
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
                x0, x1 = self.drag
                self.drag = None
                if abs(x1 - x0) < 12 or self.tear >= 0.55:      # a tap on it, or torn far enough
                    self.rip()
                else:
                    self.tear = 0.0                             # let go too soon: it springs back
        if self.tear >= 1.0:
            self.rip()

    def elapsed(self):
        return pygame.time.get_ticks() - self.t0

    def skip(self):
        self.t0 = pygame.time.get_ticks() - self.times()[2]

    COLS = 3

    def browse_count(self):
        """Every card in the pack can be inspected once the reveal is over."""
        return len(self.cards)

    def slot(self, k):
        row, col = divmod(k, self.COLS)
        return 344 + self._extra()*3//4 + col * (THUMB[0] + 8), 52 + row * (THUMB[1] + 12)

    def _extra(self):
        return self.viewport.width() - 640

    def pack_x(self):
        return 168 + self._extra()//4

    # ---------------------------------------------------------------- loop
    def render(self, event_list):
        if self.done:
            return
        self.viewport.freeze(self.backdrop)
        presses, taps = self.input.read(event_list)
        if len(self.packs) > 1 and ("start" in presses or
                any(box_skip_rect(self.screen.get_height(), self.viewport.width()).collidepoint(pos) for pos in taps)):
            # a whole box: START skips the packs still to open (their cards are already yours)
            audio.sfx("back")
            self.done = True
            audio.end_jingle("booster")
            return
        t = self.elapsed()
        _deal, _flip, browse = self.times()
        if not self.torn and t >= T_DROP + T_SHAKE:
            self.t0 = pygame.time.get_ticks() - (T_DROP + T_SHAKE)      # it waits to be torn
            self.tearing(event_list, presses)
            t = self.elapsed()
            if not self.torn:
                self.draw(t)
                return
            presses = ()  # the A that tears the pack must not also fast-forward it
        elif not self.torn and t < T_DROP + T_SHAKE:
            self.draw(self.elapsed())          # it can't be skipped: only ripped open (user, 2026-12-16)
            return
        if t < browse:
            if "affirm" in presses:
                # Jump to the last card's build-up, not over its reveal.
                target = self.flip_at(len(self.cards) - 1) - T_RARE if self.best else browse
                if t < target:
                    self.t0 -= target - t
                    t = target
        else:
            self.handle(presses, taps)
            if self.done:
                return
            t = self.elapsed()
        self.sounds(t)
        if t >= browse and getattr(self, "achievement_pd", None) is not None:
            seen = getattr(self, "_ach_seen", set())
            pack = self.pack_i
            if pack not in seen:
                seen.add(pack); self._ach_seen = seen
                import achievements
                achievements.packs_opened(self.achievement_pd, [self.cards], tier, getattr(self, "achievement_box", False))
        self.draw(t)

    def handle(self, presses, taps):
        n = self.browse_count()
        per_row = self.COLS
        sel = self.sel
        for b in presses:
            if b in ("affirm", "cancel", "start"):
                audio.sfx("select" if b == "affirm" else "back")
                self.start_pack(self.pack_i + 1)
                return
            if not n:
                continue
            if b == "left":
                sel = max(0, sel - 1)
            elif b == "right":
                sel = min(n - 1, sel + 1)
            elif b == "up" and sel >= per_row:
                sel -= per_row
            elif b == "down" and sel + per_row < n:
                sel += per_row
        for pos in taps:
            hit = None
            for k in range(n):
                if pygame.Rect(self.slot(k), THUMB).collidepoint(pos):
                    hit = k
            if hit is None:
                audio.sfx("select")
                self.start_pack(self.pack_i + 1)
                return
            sel = hit
        if sel != self.sel:
            audio.sfx("move")
        self.sel = sel

    def sounds(self, t):
        """Each sound once, when its moment comes."""
        deal, flip, browse = self.times()
        cues = [(T_DROP - 80, "place"), (T_DROP + 120, "bump"), (T_DROP + T_SHAKE, "open")]
        cues += [(deal + k * T_DEAL, "draw") for k in range(len(self.cards))]
        for k, cid in enumerate(self.cards):
            cues.append((self.flip_at(k), rarity_sound(cid)))
        if self.best:
            at = self.flip_at(len(self.cards) - 1)
            cues += [(at - T_RARE, "evolve"), (at, "title_sparkle")]
            if self.best == 3:
                cues.append((at + 120, "title_logo"))
        for at, name in cues:
            key = (at, name)
            if t >= at and key not in self.played:
                self.played.add(key)
                if t - at < 250:
                    audio.sfx(name)

    # ---------------------------------------------------------------- drawing
    def draw(self, t):
        s, backdrop = self.viewport.layer(self.backdrop)
        s.blit(backdrop, (0, 0))
        U.dim(s, U.PACK_SHADE_ALPHA)
        deal, flip, browse = self.times()
        # the set's own pack; a set without one yet gets the drawn type pack
        body, top = set_pack_art(self.art) if self.art else pack_art(self.typ)

        cx, cy = self.pack_x(), 250
        if t < deal + len(self.cards) * T_DEAL:
            # the pack: drops in with a bounce, shakes, loses its top
            if t < T_DROP:
                f = t / T_DROP
                y = -220 + (cy + 220) * (1 - (1 - f) ** 3)
                dx, rot = 0, 0
            elif t < T_DROP + T_SHAKE:
                f = (t - T_DROP) / T_SHAKE
                y = cy
                dx = int(6 * (1 - f) * ((t // 40) % 2 * 2 - 1))
                rot = 4 * (1 - f) * ((t // 60) % 2 * 2 - 1)
            else:
                y, dx, rot = cy, 0, 0
            fade = 255
            if t > deal:
                # once the cards are out, the empty pack slides away
                f = min(1, (t - deal) / (len(self.cards) * T_DEAL))
                y += 260 * f * f
                fade = int(255 * (1 - f))
            waiting = not self.torn and t >= T_DROP + T_SHAKE
            img = body if (t >= T_DROP + T_SHAKE and not waiting) else body.copy()
            if t < T_DROP + T_SHAKE:
                img.blit(top, (0, 0))
            elif waiting:
                # the top, torn along as far as the finger went: that part lifts and bends away
                w = top.get_width()
                cut = int(w * self.tear) // PX * PX
                if cut < w:
                    img.blit(top.subsurface((cut, 0, w - cut, top.get_height())), (cut, 0))
            if rot:
                img = pygame.transform.rotate(img, rot)
            img.set_alpha(fade)
            r = img.get_rect(center=(cx + dx, int(y)))
            s.blit(img, r)
            if waiting:
                self.draw_tear_hint(s, r, top, t)
            # the torn top strip flies up and spins away
            if self.torn and T_DROP + T_SHAKE <= t < deal + 400:
                f = (t - T_DROP - T_SHAKE) / (T_TEAR + 400)
                strip = pygame.transform.rotate(top, -40 * f)
                strip.set_alpha(int(255 * (1 - f)))
                top_y = cy - body.get_height() // 2 + top.get_height() // 2
                s.blit(strip, strip.get_rect(center=(cx + 120 * f, top_y - 220 * f + 160 * f * f)))
                if f < 0.25:   # a white flash from the tear
                    flash = pygame.Surface(s.get_size(), pygame.SRCALPHA)
                    flash.fill((255, 255, 255, int(180 * (1 - f / 0.25))))
                    s.blit(flash, (0, 0))

        # the cards: out of the pack to their places, face down, then turned over
        rare_showcase = self.best and self.rare_window()[0] <= t < self.rare_window()[1]
        thumb_w, _ = THUMB
        # The featured card lives in the showcase during the reveal. Only
        # once browsing starts does it occupy its original slot in the grid.
        count = self.browse_count() - int(bool(self.best) and t < browse)
        for k, cid in enumerate(self.cards[:count]):
            t_out = deal + k * T_DEAL
            if t < t_out:
                continue
            tx, ty = self.slot(k)
            f = min(1, (t - t_out) / 260)
            e = 1 - (1 - f) ** 2
            x = cx - thumb_w // 2 + (tx - cx + thumb_w // 2) * e
            y = cy - 60 + (ty - cy + 60) * e - 60 * (4 * f * (1 - f))
            t_flip = self.flip_at(k)
            if t < t_flip:
                face, w = None, 1.0
            else:
                g = min(1, (t - t_flip) / T_FLIP)
                face = None if g < 0.5 else CARDS[cid]
                w = abs(1 - 2 * g)
            self.draw_thumb(s, cid, face, int(x), int(y), max(0.08, w), t, k, t >= browse, allow_hd=not rare_showcase)

        if self.best:
            self.draw_rare(s, t)
        name = tcg_decks.SET_NAMES.get(self.set_id, "Booster pack").upper()
        title = name + (" %d/%d" % (self.pack_i + 1, len(self.packs)) if len(self.packs) > 1 else "")
        B.text(s, title, (s.get_width()//4, 6), B.GOLD, shadow=B.INK, center=True)
        if t >= browse:
            self.draw_browse(s, t)
        if len(self.packs) > 1:
            draw_box_skip(s)

    def draw_tear_hint(self, s, r, top, t):
        """The lifted part of the torn top, a dotted tear line, and a hand-drawn arrow sliding along."""
        w, h = top.get_size()
        cut = int(w * self.tear) // PX * PX
        if cut >= PX:
            flap = pygame.transform.rotate(top.subsurface((0, 0, cut, h)), 10 + 14 * self.tear)
            s.blit(flap, flap.get_rect(bottomright=(r.x + cut + 6, r.y + h + 4)))
        y = r.y + h
        for x in range(r.x + cut, r.right - PX, PX * 3):
            pygame.draw.rect(s, (255, 255, 255), (x, y - PX // 2, PX * 2, PX))
        if self.drag is None and self.tear == 0:
            f = (t % 1100) / 1100
            ax = r.x + int((r.w - 40) * f)
            col = (255, 255, 255) if (t // 150) % 2 else B.GOLD
            for i in range(3):              # a chunky pixel arrow: >>>
                x = ax + i * 14
                for d in range(4):
                    pygame.draw.rect(s, col, (x + d * PX, y - 28 - d * PX + 12, PX, PX))
                    pygame.draw.rect(s, col, (x + d * PX, y - 28 + d * PX + 12, PX, PX))

    def rare_window(self):
        at = self.flip_at(len(self.cards) - 1)
        return at - T_RARE, at + 1300

    def draw_rare(self, s, t):
        """The best card of the pack: it comes to the middle face down and glows, shakes harder and
        harder, then turns over with a flash, rays and its rarity: RARE, HOLO RARE or ULTRA RARE."""
        import math
        k = len(self.cards) - 1
        at = self.flip_at(k)
        start, end = self.rare_window()
        if not start <= t < end:
            return
        cid = self.cards[k]
        col = TIER_COLOURS[self.best] or rainbow(t)
        fade = 1.0 if t < end - 300 else (end - t) / 300
        shade = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        shade.fill((8, 8, 24, int(170 * fade * min(1, (t - start) / 250))))
        s.blit(shade, (0, 0))
        # Use the left display panel so nothing in the right grid overlaps the rare card.
        cx, cy = self.pack_x(), 220
        w, h = BIG
        if t < at:
            g = (t - start) / T_RARE
            # the glow behind the card grows
            for i in range(6, 0, -1):
                glow = pygame.Surface((w + 24 * i, h + 24 * i), pygame.SRCALPHA)
                c = col if TIER_COLOURS[self.best] else rainbow(t, i)
                glow.fill((*c, int(28 * g)))
                s.blit(glow, glow.get_rect(center=(cx, cy)))
            shake = int((2 + 10 * g * g) * math.sin(t / 22)) // PX * PX
            img = U.card_image(None, BIG)
            s.blit(img, img.get_rect(center=(cx + shake, cy)))
            return
        g = (t - at) / 1300
        turn = t / 1500
        rays = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        radius = reach(s,cx,cy,460)
        for i in range(14):
            a = turn + i * math.pi / 7
            c = col if TIER_COLOURS[self.best] else rainbow(t, i)
            pts = [(cx, cy), (cx + math.cos(a - 0.1) * radius, cy + math.sin(a - 0.1) * radius),
                   (cx + math.cos(a + 0.1) * radius, cy + math.sin(a + 0.1) * radius)]
            pygame.draw.polygon(rays, (*c, int(70 * fade)), pts)
        s.blit(rays, (0, 0))
        flip = min(1, (t - at) / T_FLIP)
        width = max(PX, int(w * abs(1 - 2 * min(1, flip * 2) if flip < 0.5 else 1)))
        img = U.card_image(CARDS[cid] if flip >= 0.25 else None, BIG)
        if width != w:
            img = pygame.transform.scale(img, (width, h))
        if fade < 1:
            # Fade only the showcase, never the cached art used for browsing.
            img = img.copy()
            img.set_alpha(int(255 * fade))
        s.blit(img, img.get_rect(center=(cx, cy)))
        if flip >= 1 and fade >= 1:                   # settled: the card in HD (user, 2026-12-16)
            import display
            display.hd_card(CARDS[cid], img.get_rect(center=(cx, cy)), surf=s)
        for i in range(10):
            a = i * math.pi / 5 + t / 400
            rad = 130 + 90 * min(1, g * 3)
            c = (255, 255, 255) if i % 2 else (col if TIER_COLOURS[self.best] else rainbow(t, i))
            x, y = int(cx + math.cos(a) * rad) // PX * PX, int(cy + math.sin(a) * rad * 0.9) // PX * PX
            size = 12 if i % 2 else 8
            pygame.draw.rect(s, c, (x - 2, y - size, PX, size * 2))
            pygame.draw.rect(s, c, (x - size, y - 2, size * 2, PX))
        if g < 0.2:
            flash = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            flash.fill((255, 255, 255, int(220 * (1 - g / 0.2))))
            s.blit(flash, (0, 0))
        word = B.FONT.render(TIER_NAMES[self.best], False, col)
        box = pygame.Rect(0, 0, word.get_width() + 40, word.get_height() + 16)
        box.center = (cx, cy + h // 2 + 44)
        pygame.draw.rect(s, (16, 16, 40), box)
        pygame.draw.rect(s, col, box, PX)
        s.blit(word, word.get_rect(center=box.center))

    def draw_thumb(self, s, cid, face, x, y, w, t, k, browsing, allow_hd=True):
        tw, th = THUMB
        width = max(2, int(tw * w))
        img = U.card_image(face, (tw, th))
        if width != tw:
            img = pygame.transform.scale(img, (width, th))
        x += (tw - width) // 2
        sel = browsing and k == self.sel
        if sel:
            y -= 6
        pygame.draw.rect(s, B.GOLD if sel else B.INK, (x - 4, y - 4, width + 8, th + 8))
        if sel:
            pygame.draw.rect(s, B.INK, (x - 2, y - 2, width + 4, th + 4))
        s.blit(img, (x, y))
        if face is None:
            return
        if allow_hd and width == tw and not holo(cid):          # turned over: HD (the shiny ones keep their sweep)
            import display
            over = []
            if k in self.new_slots:
                tag_w = U.F24.size("NEW")[0]
                over = [pygame.Rect(x + width - tag_w - 10, y - 12, tag_w + 8, 22).inflate(4, 4)]
            display.hd_card(face, pygame.Rect(x, y, width, th), surf=s, over=over)
        if holo(cid):
            # a band of light that sweeps across the rare cards
            p = ((t // 16) + k * 23) % 160 - 40
            band = pygame.Surface((width, th), pygame.SRCALPHA)
            for i in range(-12, 12):
                a = int(90 * (1 - abs(i) / 12))
                pygame.draw.line(band, (255, 255, 255, a), (p + i, 0), (p + i - 40, th))
            s.blit(band, (x, y))
            if (t // 120 + k) % 4 == 0:
                for sx, sy in ((x + 10, y + 14), (x + width - 16, y + th - 30)):
                    pygame.draw.line(s, (255, 255, 224), (sx - 5, sy), (sx + 5, sy), 2)
                    pygame.draw.line(s, (255, 255, 224), (sx, sy - 5), (sx, sy + 5), 2)
        if k in self.new_slots and width > tw * 0.7:
            tag = U.F24.render("NEW", False, B.INK)
            r = pygame.Rect(x + width - tag.get_width() - 10, y - 12, tag.get_width() + 8, 22)
            pygame.draw.rect(s, B.INK, r.inflate(4, 4))
            pygame.draw.rect(s, B.YELLOW, r)
            s.blit(tag, (r.x + 4, r.y - 1))

    def draw_browse(self, s, t):
        count = self.browse_count()
        if not count:
            B.text(s, "A: Continue", (s.get_width()//4, 240), B.WHITE, shadow=B.INK, center=True)
            return
        cid = self.cards[self.sel]
        c = CARDS[cid]
        # the chosen card, big, where the pack was; it rises in when the cards are all out
        f = min(1, (t - self.times()[2]) / 220)
        offset = self.pack_x()-168
        bx, by = self.pack_x() - BIG[0] // 2, int(56 + 40 * (1 - f) ** 2)
        U.gbc_card(s, c, (bx, by), BIG)
        if holo(cid):
            p = (t // 10) % 400 - 80
            band = pygame.Surface(BIG, pygame.SRCALPHA)
            for i in range(-26, 26):
                a = int(80 * (1 - abs(i) / 26))
                pygame.draw.line(band, (255, 255, 255, a), (p + i, 0), (p + i - 110, BIG[1]))
            s.blit(band, (bx, by))
        if self.sel in self.new_slots:
            tag = B.FONT.render("NEW!", False, B.INK)
            r = pygame.Rect(bx + BIG[0] - tag.get_width() - 4, by - 18, tag.get_width() + 16, 36)
            pygame.draw.rect(s, B.INK, r.inflate(4, 4))
            pygame.draw.rect(s, B.YELLOW, r)
            s.blit(tag, (r.x + 8, r.y + 2))
        if c.kind == "pokemon":
            what = "%s Pokemon  %d HP  %s" % (c.type, c.hp or 0, "Stage %d" % c.stage if c.stage else "Basic")
        elif c.kind == "trainer":
            what = "Trainer"
        else:
            what = "Energy"
        # Keep the info under the enlarged card, outside the thumbnail grid.
        B.game_box(s, (2+offset//2, 228, 156, 58))
        for label, y, colour in ((c.name, 468, (24, 24, 40)), (what, 504, (64, 64, 112))):
            font = next((f for f in (B.FONT, B.MID_FONT, B.SMALL_FONT) if f.size(label)[0] <= 284), B.SMALL_FONT)
            s.blit(font.render(label, False, colour), (22+offset, y))
        hint = U.F24.render("%d/%d" % (self.sel + 1, count), False, (72, 72, 120))
        s.blit(hint, (300 + offset - hint.get_width(), 538))  # inside the info panel, not over the last row


def reward_opening(ic, packs, *, count_as_pack=True, canvas=None):
    """Grant now, before the caller saves; the opening only reveals the reward."""
    pd = ic.player_data
    packs = [list(p) for p in packs]
    from tcg.cards import JAY_GIFTS
    new = {cid for p in packs for cid in p
           if pd.card_pool.get(cid, 0) <= 0 and cid not in JAY_GIFTS}
    for p in packs:
        pd.add_cards(p)
    def make():
        opening = BoosterOpening(ic.screen if canvas is None else canvas, packs, new,
                                 fixed_canvas=canvas is not None)
        if count_as_pack:
            opening.achievement_pd = pd
        return opening
    return make


def open_packs(ic, packs, *, canvas=None):
    """Grant and display a purchase."""
    return reward_opening(ic, packs, canvas=canvas)()
