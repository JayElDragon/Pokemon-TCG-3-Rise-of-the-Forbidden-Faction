"""Reward animations (user, 2026-12-09):

    BoxOpening   buying a whole booster box: the box drops in, shakes, the lid flies off and the
                 packs burst out, then the usual pack opening (booster_fx) takes over.
    MedalFX      winning a club medal, the Challenge Cup or the Champion's crown: the medal rises
                 spinning out of the dark, lands with a flash and sparkles, and its name appears.

Both are overlays with render(event_list) / active(), like booster_fx.BoosterOpening. A, B or a tap
skips to the end; positions snap to whole Game Boy pixels (4 screen pixels).
"""
import math
import random

import pygame

import audio
from booster_fx import box_skip_rect, draw_box_skip
from fx_viewport import Viewport, reach
import board_gbc as B
import tcg_ui as U

PX = 4


def snap(v):
    return int(v) // PX * PX


def ease_out(f):
    f = max(0.0, min(1.0, f))
    return 1 - (1 - f) ** 3


def bounce(f):
    """0..1 with a small bounce at the end."""
    f = max(0.0, min(1.0, f))
    if f < 0.7:
        return (f / 0.7) ** 2
    g = (f - 0.7) / 0.3
    return 1 - 0.12 * math.sin(g * math.pi)


def star(s, x, y, size, col):
    x, y, size = snap(x), snap(y), max(PX, snap(size))
    pygame.draw.rect(s, col, (x - PX // 2, y - size, PX, size * 2))
    pygame.draw.rect(s, col, (x - size, y - PX // 2, size * 2, PX))


def dim(s, backdrop, alpha):
    s.blit(backdrop, (0, 0))
    shade = pygame.Surface(s.get_size())
    shade.fill((8, 8, 24))
    shade.set_alpha(int(alpha))
    s.blit(shade, (0, 0))


def label(s, text, center, col=B.GOLD):
    img = U.F24.render(text, False, col)
    box = pygame.Rect(0, 0, img.get_width() + 40, img.get_height() + 16)
    box.center = center
    pygame.draw.rect(s, (16, 16, 40), box)
    pygame.draw.rect(s, col, box, PX)
    s.blit(img, img.get_rect(center=box.center))


class _Skippable:
    def __init__(self, screen, *, fixed_canvas=False):
        self.screen = screen
        self.viewport = Viewport(screen, fixed_canvas=fixed_canvas)
        self.input = U.Input()
        self.backdrop = None
        self.t0 = None
        self.done = False

    def active(self):
        return not self.done

    def elapsed(self):
        return pygame.time.get_ticks() - self.t0

    def begin(self):
        if self.t0 is None:
            self.viewport.freeze(self.backdrop)
            self.t0 = pygame.time.get_ticks()


# ---------------------------------------------------------------- the booster box
class BoxOpening(_Skippable):
    T_DROP, T_SHAKE, T_LID, T_BURST, T_HOLD = 520, 300, 600, 1100, 500     # T_SHAKE: it settles

    def __init__(self, screen, set_id, opening):
        super().__init__(screen, fixed_canvas=opening.viewport.fixed_canvas)
        import pack_art
        packs = pack_art.set_pack_sprites(set_id, 1)
        self.box = pack_art.set_box_sprite(set_id) or pack_art.set_pack_sprites(set_id)[0]
        self.opening = opening          # booster_fx.BoosterOpening, shown after the intro
        self.intro = True
        rng = random.Random(7)
        n = 14
        self.flyers = [(packs[i % len(packs)], -150 + 300 * i / (n - 1) + rng.uniform(-12, 12),
                        rng.uniform(0.75, 1.0), rng.uniform(-30, 30), i * 40) for i in range(n)]
        self.played = set()

    # the pack opening's timings, for tools that wait on it (tools/box_gif.py)
    def times(self):
        return self.opening.times()

    def __getattr__(self, k):            # sel, cards, pack_i... come from the pack opening
        return getattr(self.__dict__["opening"], k)

    def total(self):
        return self.T_DROP + self.T_SHAKE + self.T_LID + self.T_BURST + self.T_HOLD

    def mark_box_opened(self):
        if getattr(self.opening, "achievement_pd", None) is not None:
            import achievements
            achievements.earn(22)
            achievements.flush()

    def hand_over(self):
        self.mark_box_opened()
        self.intro = False
        self.opening.viewport.freeze(self.viewport.source)
        self.opening.start_pack(0)

    def active(self):
        return self.intro or self.opening.active()

    def elapsed(self):
        return self.opening.elapsed() if not self.intro else super().elapsed()

    def render(self, event_list):
        if not self.intro:
            self.opening.render(event_list)
            return
        self.begin()
        presses, taps = self.input.read(event_list)
        t = super().elapsed()
        if "start" in presses or any(box_skip_rect(self.screen.get_height(), self.viewport.width()).collidepoint(pos) for pos in taps):
            # Skip the animation, not the earned trophy or awarded cards.
            self.mark_box_opened()
            audio.sfx("back")
            audio.end_jingle("booster")
            self.intro = False
            self.opening.done = True
            return
        if set(presses) & {"affirm", "cancel"} or taps or t >= self.total():
            self.hand_over()
            self.opening.render([])
            return
        self.sounds(t)
        self.draw(t)

    def once(self, key, sfx):
        if key not in self.played:
            self.played.add(key)
            audio.sfx(sfx)

    def sounds(self, t):
        if t >= self.T_DROP:
            self.once("land", "bump")
        if t >= self.T_DROP + self.T_SHAKE:
            self.once("lid", "open")
        if t >= self.T_DROP + self.T_SHAKE + self.T_LID:
            self.once("burst", "title_sparkle")

    def draw(self, t):
        s, backdrop = self.viewport.layer(self.backdrop)
        dim(s, backdrop, min(200, t / 2))
        cx, cy = s.get_width()//2, 330
        bw, bh = self.box.get_size()
        d1 = self.T_DROP
        d2 = d1 + self.T_SHAKE
        d3 = d2 + self.T_LID
        d4 = d3 + self.T_BURST
        # light rays once the lid is off
        if t >= d2:
            f = min(1, (t - d2) / 300)
            turn = t / 1400
            radius=reach(s,cx,cy-bh//3,420)
            classic = s.get_width() <= 640
            rays = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            for k in range(12):
                a = turn + k * math.pi / 6
                pts = [(cx, cy - bh // 3),
                       (cx + math.cos(a - 0.12) * radius, cy - bh // 3 + math.sin(a - 0.12) * radius),
                       (cx + math.cos(a + 0.12) * radius, cy - bh // 3 + math.sin(a + 0.12) * radius)]
                pygame.draw.polygon(rays, (248, 232, 120, int(40 * f)), pts)
                if classic:  # the original additive-looking overlap, particularly at the ray origin
                    s.blit(rays, (0, 0))
                    rays.fill((0, 0, 0, 0))
            if not classic:
                s.blit(rays, (0, 0))
        # the box: it drops in and settles, then its lid swings open on the back edge
        y = snap(cy - bh // 2)
        x = snap(cx - bw // 2)
        if t < d1:
            y = snap(-bh + (y + bh) * bounce(t / d1))
        lid_h = bh * 30 // 100
        lid = self.box.subsurface((0, 0, bw, lid_h))
        body = self.box.subsurface((0, lid_h, bw, bh - lid_h))
        f = 0.0 if t < d2 else min(1.0, (t - d2) / self.T_LID)
        # the inside of the lid, once it has swung past upright: a darker, upside-down copy above the box
        if f > 0.5:
            g = (f - 0.5) * 2
            h = max(PX, snap(lid_h * g))
            # plain cardboard inside, in the box's own colour, darker, with an outline
            base = tuple(body.get_at((bw // 2, body.get_height() * 85 // 100)))[:3]    # the box front colour
            inside = pygame.Surface((bw - PX * 2, h))
            inside.fill(tuple(c * 55 // 100 for c in base))
            pygame.draw.rect(inside, (16, 16, 32), inside.get_rect(), PX)
            pygame.draw.rect(inside, tuple(min(255, c * 80 // 100) for c in base),
                             (PX * 2, PX * 2, bw - PX * 6, max(0, h - PX * 4)), PX)
            x += PX
            s.blit(inside, (x, y + lid_h - h))      # standing up from the same hinge
            x -= PX
        # the packs rise out of the open top, behind the front of the box, and fan out
        if t >= d3:
            for img, dx, height, spin, delay in self.flyers:
                g = ease_out((t - d3 - delay) / (self.T_BURST - 200))
                if g <= 0:
                    continue
                px = cx + dx * g
                py = y + lid_h + img.get_height() // 2 - (lid_h + img.get_height() // 2 + 200 * height) * g
                im = pygame.transform.rotate(img, spin * g)
                s.blit(im, im.get_rect(center=(snap(px), snap(py))))
        # the opening: dark inside the box, then its front
        if f > 0:
            pygame.draw.rect(s, (20, 16, 32), (x + PX * 2, y + lid_h - PX * 3, bw - PX * 4, PX * 3))
        s.blit(body, (x, y + lid_h))
        if f < 0.5:
            # the front of the lid folds back towards the hinge at the top
            h = max(PX, snap(lid_h * (1 - f * 2)))
            s.blit(pygame.transform.scale(lid, (bw, h)) if h != lid_h else lid, (x, y + lid_h - h))
        if t >= d3:
            for k in range(10):
                a = k * math.pi / 5 + t / 300
                r = 60 + 160 * ease_out((t - d3) / self.T_BURST)
                star(s, cx + math.cos(a) * r, y + lid_h + math.sin(a) * r * 0.7, 8 + 4 * (k % 2),
                     (255, 255, 255) if k % 2 else B.GOLD)
        if t >= d4 - 200:
            label(s, "%d PACKS!" % len(self.opening.packs), (cx, 520))
        draw_box_skip(s)


# ---------------------------------------------------------------- medals, cup and crown
class MedalFX(_Skippable):
    T_DIM, T_RISE, T_LAND, T_SHOW = 300, 900, 250, 1700

    def __init__(self, screen, name, title):
        """name: a medal_art.icon name (a club, "Neo <club>", "Cup" or "Crown"); title: the words shown."""
        super().__init__(screen)
        import medal_art
        self.img = medal_art.icon(name, True, 8)
        self.title = title
        self.played = set()

    def total(self):
        return self.T_DIM + self.T_RISE + self.T_LAND + self.T_SHOW

    def render(self, event_list):
        if self.done:
            return
        self.begin()
        presses, taps = self.input.read(event_list)
        t = self.elapsed()
        land = self.T_DIM + self.T_RISE
        if set(presses) & {"affirm", "cancel", "start"} or taps:
            if t < land + self.T_LAND:
                self.t0 = pygame.time.get_ticks() - (land + self.T_LAND)     # straight to the landed medal
                t = self.elapsed()
            else:
                self.done = True
                return
        if t >= self.total():
            self.done = True
            return
        if t >= land and "land" not in self.played:
            self.played.add("land")
            audio.sfx("title_sparkle")
        self.draw(t)

    def draw(self, t):
        s, backdrop = self.viewport.layer(self.backdrop)
        dim(s, backdrop, min(210, t * 210 / self.T_DIM))
        cx, cy = s.get_width()//2, 236
        land = self.T_DIM + self.T_RISE
        w, h = self.img.get_size()
        if t < self.T_DIM:
            return
        if t < land:
            f = (t - self.T_DIM) / self.T_RISE
            y = 640 + (cy - 640) * ease_out(f)
            squash = abs(math.cos(f * math.pi * 4))          # spinning: the medal turns edge-on and back
            sw = max(PX, snap(w * squash))
            img = pygame.transform.scale(self.img, (sw, h))
            s.blit(img, img.get_rect(center=(cx, snap(y))))
            return
        f = (t - land) / self.T_LAND
        # rays and a ring of stars behind the landed medal
        turn = t / 1600
        rays = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        radius = reach(s,cx,cy,380)
        for k in range(10):
            a = turn + k * math.pi / 5
            pts = [(cx, cy), (cx + math.cos(a - 0.14) * radius, cy + math.sin(a - 0.14) * radius),
                   (cx + math.cos(a + 0.14) * radius, cy + math.sin(a + 0.14) * radius)]
            pygame.draw.polygon(rays, (248, 216, 96, 46), pts)
        s.blit(rays, (0, 0))
        r = 90 + 50 * ease_out(min(1, f))
        for k in range(8):
            a = k * math.pi / 4 + t / 500
            star(s, cx + math.cos(a) * r, cy + math.sin(a) * r, 8 if k % 2 else 12,
                 (255, 255, 255) if k % 2 else B.GOLD)
        bob = snap(math.sin(t / 260) * 6)
        s.blit(self.img, self.img.get_rect(center=(cx, cy + bob)))
        # a shine sweeping across the medal
        sweep = ((t - land) % 1400) / 1400
        if sweep < 0.35:
            g = sweep / 0.35
            mask = pygame.mask.from_surface(self.img)
            shine = pygame.Surface((w, h), pygame.SRCALPHA)
            sx = int(-w * 0.4 + g * w * 1.4)
            pygame.draw.polygon(shine, (255, 255, 255, 150), [(sx, 0), (sx + 24, 0), (sx - 24 + 24, h), (sx - 24, h)])
            out = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
            shine.blit(out, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            s.blit(shine, self.img.get_rect(center=(cx, cy + bob)))
        if f < 1:
            flash = pygame.Surface(s.get_size())
            flash.fill((255, 255, 255))
            flash.set_alpha(int(200 * (1 - f)))
            s.blit(flash, (0, 0))
        label(s, self.title, (cx, 420))


# ---------------------------------------------------------------- coins and a booster pack (user, 2026-12-16)
class RewardFX(_Skippable):
    """After a duel: a spinning gold coin, coins raining into a counter that ticks up to what you won, and
    the booster pack you got sliding in under it. The jingle is already playing (audio.jingle)."""
    T_IN, T_COUNT, T_PACK, T_HOLD = 300, 1100, 500, 1500

    def __init__(self, screen, coins, pack=None, pack_name=""):
        super().__init__(screen)
        self.coins = coins
        self.pack = pack
        self.pack_name = pack_name
        self.played = set()
        self.pack_img = None
        if pack:
            try:
                import pack_art
                import tcg_decks
                sprites = pack_art.set_pack_sprites(tcg_decks.pack_set(pack))
                self.pack_img = sprites[0] if sprites else None
            except Exception:
                self.pack_img = None

    def total(self):
        return self.T_IN + self.T_COUNT + (self.T_PACK if self.pack else 0) + self.T_HOLD

    def render(self, event_list):
        if self.done:
            return
        self.begin()
        presses, taps = self.input.read(event_list)
        t = self.elapsed()
        ready = self.T_IN + self.T_COUNT + (self.T_PACK if self.pack else 0)
        if (set(presses) & {"affirm", "cancel", "start"} or taps) and t > ready:
            self.done = True
            return
        if t >= self.total() + 2500:
            self.done = True
            return
        step = int(max(0, t - self.T_IN) / 70)
        if t > self.T_IN and step not in self.played and t < self.T_IN + self.T_COUNT:
            self.played.add(step)
            audio.sfx("coin", 0.5)
        if self.pack and t >= self.T_IN + self.T_COUNT and "pack" not in self.played:
            self.played.add("pack")
            audio.sfx("open")
        self.draw(t)

    def draw(self, t):
        import math
        import coin3d
        s, backdrop = self.viewport.layer(self.backdrop)
        dim(s, backdrop, min(200, t * 200 / self.T_IN))
        cx = s.get_width()//2
        has_pack = bool(self.pack)
        cy = 110 if has_pack else 230
        now = pygame.time.get_ticks()
        k = min(1.0, t / self.T_IN)
        # rays
        rays = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        radius = reach(s,cx,cy,420)
        for i in range(14):
            a = now / 1500.0 + i * math.tau / 14
            pts = [(cx, cy), (cx + radius * math.cos(a - 0.08), cy + radius * math.sin(a - 0.08)),
                   (cx + radius * math.cos(a + 0.08), cy + radius * math.sin(a + 0.08))]
            pygame.draw.polygon(rays, (255, 210, 80, int(45 * k)), pts)
        s.blit(rays, (0, 0))
        # coins raining in
        ct = t - self.T_IN
        if 0 < ct < self.T_COUNT + 300:
            for i in range(14):
                d = (ct - i * 70) / 400.0
                if 0 < d < 1:
                    x = cx + math.sin(i * 2.3) * 220 * (1 - d)
                    y = -40 + (cy + 30) * d
                    coin3d.draw(s, (int(x), int(y)), 16, d * 9 + i, glint=d)
        coin3d.draw(s, (cx, cy), int(60 * min(1.0, t / 250.0) + 1), now / 260.0, glint=(now / 1500.0) % 1)
        n = int(self.coins * min(1.0, max(0.0, ct / self.T_COUNT)))
        word = "+%d COINS" % n
        img = U.F40.render(word, False, (255, 230, 90))
        ink = U.F40.render(word, False, (60, 30, 0))
        img, ink = pygame.transform.scale2x(img), pygame.transform.scale2x(ink)
        r = img.get_rect(center=(cx, cy + 100))
        for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 5)):
            s.blit(ink, r.move(dx, dy))
        s.blit(img, r)
        if has_pack and t > self.T_IN + self.T_COUNT:
            pk = min(1.0, (t - self.T_IN - self.T_COUNT) / self.T_PACK)
            e = ease_out(pk)
            y = 576 - int((576 - 334) * e)
            if self.pack_img is not None:
                pic = self.pack_img
                h = 170
                w = int(pic.get_width() * h / pic.get_height())
                pic = pygame.transform.scale(pic, (w, h))
                wob = math.sin(now / 200.0) * 4
                pic = pygame.transform.rotate(pic, wob)
                s.blit(pic, pic.get_rect(midtop=(cx, y)))
            label(s, "BOOSTER PACK!", (cx, y - 26))
            if self.pack_name:
                U.text(s, U.fit(self.pack_name, U.F24, 560), (cx, 548), U.F24, (230, 232, 255), center=True,
                       shadow=(0, 0, 0))
        if t > self.T_IN + self.T_COUNT + (self.T_PACK if has_pack else 0) and (now // 500) % 2 == 0:
            U.text(s, "Tap to continue", (cx, 26), U.F24, (255, 220, 120), center=True, shadow=(0, 0, 0))
