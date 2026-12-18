"""The title screen, built like a Game Boy Color title: a 160x144 canvas, separate sprites
(assets/title/, drawn by tools/title_art.py), integer positions, nearest-neighbour x4 to the
640x576 window, and the picture only changes 30 times a second.

The opening follows the bars of the title music (152 BPM, one bar = 1.58 s), so every hit
lands on the beat:

    bar 1   white screen, the sun rays dither in, the eight energies fly in from
            the edges on their own curved paths and slow down into their orbit
    bar 2   the ball drops from the top, lands on beat 2 (pixel flash, the energies jolt
            outward), one small bounce lands on beat 3
    bar 3   the POKEMON lettering peeks in, winds up, drops and lands on the downbeat; the
            TRADING CARD GAME plate opens from the middle; the 3 lands on beat 4 with a sparkle
    bar 4   "Rise of the Forbidden Faction" types itself out; under it the credits ("Made by
            JayElDragon", "Original work by BrendanRgb") take turns, dithering in and out
    then    PRESS START blinks every half second, the energies circle the ball for ever (the far
            side passes behind it and is drawn smaller), the background drifts, and now and then
            a glint runs over the letters, the ball's button or an energy

Any button, a click or a touch during the opening jumps to the finished screen. START or A
(or a touch) on the finished screen plays the confirm sound, blinks PRESS START and dithers to
white, then hands over to the overworld; pressing again does nothing.
"""
import math
import os
import time

import pygame

import key_mappings

W, H = 160, 144
FPS = 30
ART = os.path.join("assets", "title")
TYPES = ["fire", "water", "leaf", "lightning", "psychic", "fighting", "darkness", "metal"]

BAR = 4 * 60 / 152.0
STEP = BAR / 16
T_ENERGY = 4 * STEP                    # energies start (bar 1, beat 2)
T_BALL = BAR                           # the ball starts to fall
T_BALL_LAND = BAR + 4 * STEP           # beat 2 of bar 2
T_BOUNCE_LAND = BAR + 8 * STEP         # beat 3
T_LOGO = BAR + 12 * STEP               # the lettering peeks in
T_LOGO_LAND = 2 * BAR                  # bar 3 downbeat
T_PLATE = 2 * BAR + 4 * STEP
T_THREE_LAND = 2 * BAR + 12 * STEP     # bar 3, beat 4
T_SUB = 3 * BAR
T_FAN = 3 * BAR + 8 * STEP
T_READY = 4 * BAR                      # the loop of the music starts here

LOGO_POS = (25, 2)
BALL_C = (80, 62)
BALL_R = 27                            # half the ball sprite (54x54)
BUTTON = (20, 22)                      # the ball's button, inside the sprite
ORBIT_C = (80, 64)
RX, RY = 60, 15
ORBIT_PERIOD = 6.0                     # seconds for one full turn
RAYS = 16                              # sun rays (and as many gaps)
RAY_C = (80, 64)                       # where the rays start: between the ball and the ring's centre
RAY_TURN = 5.0                         # seconds for the rays to move on by one ray
PLATE_POS = (13, 88)
THREE_POS = (132, 89)
PRESS_Y, SUB_Y, FAN_Y = 109, 121, 132
CREDIT_HOLD = 4.0                      # seconds each credit line stays (with its dither in/out)

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
WHITE = (248, 248, 248)
# where the glints may run: the logo's yellow, the ball's bright red
def _is_yellow(c):
    return c.r > 200 and c.g > 150 and c.b < 100


def _is_red(c):
    return c.r > 200 and c.g < 80

# energies come from all round the screen: start point and how far their path bows sideways
ENTRIES = [(-24, 18, 30), (184, 4, -36), (-24, 120, -28), (184, 132, 34),
           (52, -24, 40), (110, 168, -40), (-24, 70, 22), (184, 64, -24)]


def _load(name):
    return pygame.image.load(os.path.join(ART, name + ".png")).convert_alpha()


def imakooky_face():
    """Imakooky?'s head, cut from his sprite on the Wandering Imakooky? map (18x13, the sand keyed out)."""
    img = pygame.image.load(os.path.join("assets", "maps", "wandering imakuni.png")).convert()
    head = img.subsurface((95, 46, 18, 13)).copy()
    sand = [img.get_at(p)[:3] for p in ((88, 38), (90, 44), (118, 40), (116, 60), (92, 62))]
    out = pygame.Surface(head.get_size(), pygame.SRCALPHA)
    for y in range(head.get_height()):
        for x in range(head.get_width()):
            c = head.get_at((x, y))[:3]
            if min(sum(abs(a - b) for a, b in zip(c, s)) for s in sand) > 60:
                out.set_at((x, y), (*c, 255))
    return out


def imakooky_credit():
    """The credit line "Made by Imakooky?" with his face, in the credits' cream-on-ink lettering."""
    import pause_art as A
    face = imakooky_face()
    words = "Made by Imakooky?"
    tw = A.text_w(words)
    s = pygame.Surface((tw + face.get_width() + 6, 13), pygame.SRCALPHA)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        A.text(s, words, 1 + dx, 3 + dy, (24, 24, 40))
    A.text(s, words, 1, 3, (240, 236, 208))
    s.blit(face, (tw + 5, 0))
    return s


def glitch(img, t, strength):
    """Rows of the picture shoved sideways, a few at a time: a broken screen."""
    import random
    rnd = random.Random(int(t * 24))
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for y in range(0, img.get_height(), 2):
        dx = rnd.randint(-4, 4) if rnd.random() < strength else 0
        out.blit(img, (dx, y), (0, y, img.get_width(), 2))
    return out


def _ease_out(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def _sfx(name):
    try:
        import audio
        audio.sfx(name)
    except Exception:
        pass


def _set_border(tile):
    try:
        import display
        display.set_border(tile)
    except Exception:
        pass


def _shine_pixels(img, wanted):
    """The pixels of `img` whose colour passes `wanted` (where a glint may run)."""
    out = []
    w, h = img.get_size()
    for y in range(h):
        for x in range(w):
            c = img.get_at((x, y))
            if c.a and wanted(c):
                out.append((x, y))
    return out


def _dither_veil(level, width=W):
    """A white veil with level/16 of the pixels on, in a 4x4 ordered pattern."""
    s = pygame.Surface((width, H), pygame.SRCALPHA)
    if level <= 0:
        return s
    tile = pygame.Surface((4, 4), pygame.SRCALPHA)
    for y in range(4):
        for x in range(4):
            if BAYER[y][x] < level:
                tile.set_at((x, y), WHITE + (255,))
    for y in range(0, H, 4):
        for x in range(0, width, 4):
            s.blit(tile, (x, y))
    return s


class Context:
    def __init__(self, screen, phase_handler):
        self.screen = screen
        self.phase_handler = phase_handler
        self.canvas = pygame.Surface((W, H))
        self.scaled = None
        self.wide = None
        self.wide_low = None
        self.wide_wings = {}
        self.wide_veils = {}
        self.wide_stamp = None
        self.frame_width = W
        self.wide_center_frame = None
        self.logo = _load("logo_pokemon")
        self.tcg = _load("logo_tcg")
        self.three = _load("three")
        self.ball = _load("pokeball")
        pal = _load("bg_palette")
        self.sky, self.ray, self.halo = (tuple(pal.get_at((x, 0)))[:3] for x in range(3))
        self.frame = _load("bg_frame")             # the user's frame: swirls, dots, ring
        self.press = _load("press_start")
        self.sub = _load("subtitle")
        self.credits = [_load("credit_jay"), _load("credit_brendan")]
        import difficulty
        m = difficulty.marks()
        self.star = m.get("veryhard")                 # finished on Very Hard (or harder): a gold star by the logo
        self.kooky = imakooky_credit() if m.get("imakooky") else None   # finished on Imakooky?: he takes over
        self.kooky_badge = None
        if self.kooky is not None:
            face = imakooky_face()
            self.kooky_badge = pygame.Surface((face.get_width() + 2, face.get_height() + 2), pygame.SRCALPHA)
            outline = pygame.mask.from_surface(face).to_surface(setcolor=(248, 230, 255, 255), unsetcolor=(0, 0, 0, 0))
            for x, y in ((0, 1), (1, 0), (2, 1), (1, 2)):
                self.kooky_badge.blit(outline, (x, y))
            self.kooky_badge.blit(face, (1, 1))
        import achievements
        self.completionist_badge = None
        if achievements.completionist_title_mark():
            from pause_art import trophy_icon
            self.completionist_badge = trophy_icon()
        self.border = _load("bg_border")             # fills the sides on wide or tall screens
        self.border_on = False
        self.energy = {d: [_load("energy_%s_%d" % (t, d)) for t in TYPES] for d in (16, 14, 12)}
        self.spark = {c: [_load("sparkle_%s_%d" % (c, i)) for i in range(3)] for c in ("white", "gold")}
        self.logo_shine = _shine_pixels(self.logo, _is_yellow)
        self.ball_shine = _shine_pixels(self.ball, _is_red)
        self.veils = [_dither_veil(k) for k in range(17)]
        self.sub_cols = self._letter_edges(self.sub)
        self.t0 = None
        self.frame_no = -1
        self.leaving = None
        self.done_cues = set()

    # ------------------------------------------------------------------ timing
    def clock(self):
        if self.t0 is None:
            self.t0 = time.time()
        return time.time() - self.t0

    def skip(self):
        self.t0 = time.time() - T_READY
        self.done_cues |= {"title_energy", "title_ball", "title_bounce", "title_logo", "title_three", "title_sparkle"}

    def cue(self, name, t, at):
        """Play a sound once, when the opening passes `at`."""
        if t >= at and name not in self.done_cues:
            self.done_cues.add(name)
            _sfx(name)

    @staticmethod
    def _letter_edges(img):
        """x positions where a letter ends (an empty column after ink)."""
        w, h = img.get_size()
        ink = [any(img.get_at((x, y)).a for y in range(h)) for x in range(w)]
        return [x for x in range(1, w) if ink[x - 1] and not ink[x]] + [w]

    # ------------------------------------------------------------------ pieces
    def orbit_spot(self, i, t, push=0.0):
        a = 2 * math.pi * (t / ORBIT_PERIOD + i / len(TYPES))
        depth = math.sin(a)
        x = ORBIT_C[0] + math.cos(a) * RX * (1 + push)
        y = ORBIT_C[1] + depth * RY * (1 + push)
        return depth, x, y

    def energy_spots(self, t):
        """(depth, x, y, size, index) for each energy now."""
        push = 0.0
        if t >= T_BALL_LAND:                       # the landing shoves the ring out for a moment
            k = (t - T_BALL_LAND) / 0.45
            if k < 1:
                push = 0.22 * math.sin(math.pi * k) * (1 - k)
        out = []
        for i in range(len(TYPES)):
            start = T_ENERGY + i * 0.05
            if t < start:
                continue
            depth, x, y = self.orbit_spot(i, t, push)
            k = (t - start) / 0.95
            if k < 1:                              # flying in: a bowed path that slows down
                e = _ease_out(k)
                sx, sy, bow = ENTRIES[i]
                mx, my = (sx + x) / 2, (sy + y) / 2
                dx, dy = x - sx, y - sy
                n = math.hypot(dx, dy) or 1
                cx, cy = mx - dy / n * bow, my + dx / n * bow
                x = (1 - e) ** 2 * sx + 2 * (1 - e) * e * cx + e * e * x
                y = (1 - e) ** 2 * sy + 2 * (1 - e) * e * cy + e * e * y
                size = 16
            else:
                size = 16 if depth > 0.35 else (14 if depth > -0.35 else 12)
            out.append((depth, round(x), round(y), size, i))
        return out

    def ball_y(self, t):
        top = -BALL_R - 4
        y = BALL_C[1]
        if t < T_BALL_LAND:
            k = (t - T_BALL) / (T_BALL_LAND - T_BALL)
            return round(top + (y - top) * k * k)
        if t < T_BOUNCE_LAND:
            k = (t - T_BALL_LAND) / (T_BOUNCE_LAND - T_BALL_LAND)
            return round(y - 7 * 4 * k * (1 - k))
        return y

    def logo_y(self, t):
        y0 = LOGO_POS[1]
        if t < T_LOGO + 0.15:                       # peeks in from the top
            k = _ease_out((t - T_LOGO) / 0.15)
            return round(-42 + 12 * k)
        if t < T_LOGO + 0.3:                        # winds up
            return -30 - round(3 * math.sin(math.pi * (t - T_LOGO - 0.15) / 0.15))
        if t < T_LOGO_LAND:                         # drops
            k = (t - T_LOGO - 0.3) / (T_LOGO_LAND - T_LOGO - 0.3)
            return round(-30 + (y0 + 30) * k * k)
        k = (t - T_LOGO_LAND) / 0.3                 # a small bounce and it settles
        if k < 1:
            return y0 - round(3 * 4 * k * (1 - k))
        return y0

    def draw_rays(self, t, frame=None):
        """Sun rays from behind the ball, turning slowly: hard pixel edges, no blending. They
        turn one ray-pair (an eighth of a circle) every RAY_TURN seconds, so the loop is seamless."""
        self._rays(self.canvas, t)
        self.canvas.blit(self.frame if frame is None else frame, (0, 0))

    def _rays(self, c, t):
        c.fill(self.sky)
        cx, cy = RAY_C
        offset = (c.get_width() - W) // 2
        cx += offset
        turn = 2 * math.pi * (t / RAY_TURN) / RAYS
        for k in range(RAYS):
            a0 = turn + 2 * math.pi * k / RAYS
            a1 = a0 + math.pi / RAYS
            pygame.draw.polygon(c, self.ray, [(cx, cy),
                                              (round(cx + 240 * math.cos(a0)), round(cy + 240 * math.sin(a0))),
                                              (round(cx + 240 * math.cos(a1)), round(cy + 240 * math.sin(a1)))])
        pygame.draw.circle(c, self.halo, (BALL_C[0] + offset, BALL_C[1]), BALL_R + 6)

    def draw_wide_rays(self, canvas, t):
        """Paint the wide title background at native pixel size, without UI or fades."""
        width = canvas.get_width()
        self._rays(canvas, t)
        if width not in self.wide_wings:
            self.wide_wings[width] = _load("bg_wings_%d" % width)
        canvas.blit(self.wide_wings[width], (0, 0))

    def wide_frame(self, width, t, stamp):
        """Animate a native wide background, then put the original title pixels in its center."""
        if self.wide_stamp == (width, stamp):
            return self.wide
        if self.wide_low is None or self.wide_low.get_width() != width:
            self.wide_low = pygame.Surface((width, H)).convert()
            self.wide = pygame.Surface((width * 4, H * 4)).convert()
        c = self.wide_low
        self.draw_wide_rays(c, t)
        # Extend the same dither into the extra width, with the same timing.
        level = 16 - int(16 * t / T_ENERGY) if t < T_ENERGY else 0
        if self.leaving is not None:
            k = (time.time() - self.leaving - 0.35) / 0.45
            if k > 0:
                level = min(16, int(k * 16) + 1)
        if level:
            key = (width, level)
            if key not in self.wide_veils:
                self.wide_veils[key] = _dither_veil(level, width)
            c.blit(self.wide_veils[key], (0, 0))
        c.blit(self.canvas, ((width - W) // 2, 0))
        self.draw_corner_marks(c, t)
        if level and t >= T_FAN:
            corner = pygame.Rect(width - 24, 0, 24, 54)
            c.blit(self.wide_veils[(width, level)], corner.topleft, corner)
        pygame.transform.scale(c, self.wide.get_size(), self.wide)
        self.wide_stamp = (width, stamp)
        return self.wide

    def draw_sparkle(self, colour, x, y, age, length=0.2):
        """A four-point star at (x, y) that grows and shrinks over `length` seconds."""
        if age < 0 or age >= length:
            return
        f = [0, 1, 2, 1, 0][min(4, int(age / length * 5))]
        self.canvas.blit(self.spark[colour][f], (x - 3, y - 3))

    def glint(self, pixels, ox, oy, phase, width=3, slope=2):
        """A white band that runs over `pixels` (offset by ox, oy); phase 0..1 across."""
        if not 0 <= phase <= 1 or not pixels:
            return
        span = max(x for x, _ in pixels) + 24
        pos = int(phase * span) - 12
        for x, y in pixels:
            d = x + y // slope - pos
            if 0 <= d < width:
                self.canvas.set_at((ox + x, oy + y), WHITE)

    # ------------------------------------------------------------------ the picture
    def draw(self, t, frame=None):
        c = self.canvas
        self.draw_rays(t, frame)
        if t < T_ENERGY:                            # it dithers in out of white
            c.blit(self.veils[16 - int(16 * t / T_ENERGY)], (0, 0))

        spots = sorted(self.energy_spots(t))
        ball_on = t >= T_BALL
        for depth, x, y, size, i in spots:          # the far side first, behind the ball
            if ball_on and depth < 0:
                c.blit(self.energy[size][i], (x - size // 2, y - size // 2))
        if ball_on:
            by = self.ball_y(t)
            c.blit(self.ball, (BALL_C[0] - BALL_R, by - BALL_R))
            land = t - T_BALL_LAND
            if 0 <= land < 0.3:                     # landing: a dithered ring and four stars
                r = BALL_R + 2 + int(land / 0.3 * 14)
                lvl = 16 - int(land / 0.3 * 16)
                ring = pygame.Surface((W, H), pygame.SRCALPHA)
                pygame.draw.circle(ring, WHITE, BALL_C, r, 2)
                ring.blit(self.veils[max(1, lvl)], (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                c.blit(ring, (0, 0))
                for dx, dy in ((-31, -8), (31, -12), (-24, 20), (25, 18)):
                    self.draw_sparkle("gold", BALL_C[0] + dx, BALL_C[1] + dy, land, 0.3)
        for depth, x, y, size, i in spots:          # the near side over the ball
            if not (ball_on and depth < 0):
                c.blit(self.energy[size][i], (x - size // 2, y - size // 2))

        if t >= T_LOGO:
            ly = self.logo_y(t)
            c.blit(self.logo, (LOGO_POS[0], ly))
            if T_LOGO_LAND + 0.3 <= t < T_LOGO_LAND + 0.9:     # the first glint, right after landing
                self.glint(self.logo_shine, LOGO_POS[0], ly, (t - T_LOGO_LAND - 0.3) / 0.6)

        if t >= T_PLATE:                            # the plate opens from the middle
            k = min(1.0, (t - T_PLATE) / (4 * STEP))
            half = int(self.tcg.get_width() / 2 * _ease_out(k))
            mid = self.tcg.get_width() // 2
            c.blit(self.tcg, (PLATE_POS[0] + mid - half, PLATE_POS[1]),
                   pygame.Rect(mid - half, 0, 2 * half, self.tcg.get_height()))
        if t >= T_THREE_LAND - 0.15:                # the 3 drops in on its own
            k = (t - (T_THREE_LAND - 0.15)) / 0.15
            ty = THREE_POS[1] - round(14 * (1 - min(1.0, k)) ** 2)
            if 0 <= t - T_THREE_LAND < 0.1:
                ty += 1                             # it sinks a pixel as it lands
            c.blit(self.three, (THREE_POS[0], ty))
            self.draw_sparkle("gold", THREE_POS[0] + 14, THREE_POS[1] + 1, t - T_THREE_LAND, 0.3)
            self.draw_sparkle("white", THREE_POS[0] + 1, THREE_POS[1] + 15, t - T_THREE_LAND - 0.1, 0.25)

        if t >= T_SUB:                              # the subtitle types itself out
            k = min(1.0, (t - T_SUB) / (T_FAN - T_SUB - 0.05))
            n = int(k * len(self.sub_cols))
            if n:
                wv = self.sub_cols[n - 1]
                c.blit(self.sub, ((W - self.sub.get_width()) // 2, SUB_Y), pygame.Rect(0, 0, wv, self.sub.get_height()))
        if t >= T_FAN:                              # the credits take turns, dithering in and out
            u = (t - T_FAN) % CREDIT_HOLD
            k = int((t - T_FAN) / CREDIT_HOLD)
            line = self.credits[k % len(self.credits)]
            if self.kooky is not None and k % 3 == 2:     # every third turn Imakooky? "takes over" the credits
                line = self.kooky
            lvl = min(16, int(u / 0.4 * 16) + 1, int((CREDIT_HOLD - u) / 0.4 * 16))
            if lvl > 0:
                img = line.copy()
                if line is self.kooky:                    # it glitches in and out, and twitches now and then
                    edge = min(u, CREDIT_HOLD - u)
                    img = glitch(img, t, 0.9 if edge < 0.5 else (0.35 if int(t * 3) % 5 == 0 else 0.0))
                veil = self.veils[lvl].subsurface((0, 0, img.get_width(), img.get_height()))
                img.blit(veil, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                c.blit(img, ((W - img.get_width()) // 2, FAN_Y))

        if self.frame_width == W:
            self.draw_corner_marks(c, t)

        if t >= T_READY:
            idle = t - T_READY
            blink = 0.0667 if self.leaving is not None else 0.5
            if int(idle / blink) % 2 == 0:
                c.blit(self.press, ((W - self.press.get_width()) // 2, PRESS_Y))
            self.idle_glints(idle)

        if self.leaving is not None:                # dither out to white
            k = (time.time() - self.leaving - 0.35) / 0.45
            if k > 0:
                c.blit(self.veils[min(16, int(k * 16) + 1)], (0, 0))

    def draw_corner_marks(self, c, t):
        """Measure from the active title canvas edge, rather than from the logo."""
        anchor = c.get_width() - 13
        if self.star and t >= T_FAN:                  # the Very Hard star, top right, twinkling now and then
            sx, sy = anchor, 7
            pygame.draw.polygon(c, (24, 24, 40), [(sx, sy - 1), (sx + 3, sy + 4), (sx + 9, sy + 4), (sx + 4, sy + 8),
                                                  (sx + 6, sy + 14), (sx, sy + 10), (sx - 6, sy + 14), (sx - 4, sy + 8),
                                                  (sx - 9, sy + 4), (sx - 3, sy + 4)])
            pygame.draw.polygon(c, (248, 200, 48), [(sx, sy + 1), (sx + 2, sy + 5), (sx + 7, sy + 5), (sx + 3, sy + 8),
                                                    (sx + 5, sy + 12), (sx, sy + 9), (sx - 5, sy + 12), (sx - 3, sy + 8),
                                                    (sx - 7, sy + 5), (sx - 2, sy + 5)])
            pygame.draw.rect(c, (255, 248, 200), (sx - 1, sy + 4, 2, 2))
            f = int(t * 8) % 24
            if f < 3:
                c.blit(self.spark["gold"][f], (sx + 2, sy - 4))
        if self.kooky_badge is not None and t >= T_FAN:
            c.blit(self.kooky_badge, (anchor - self.kooky_badge.get_width() // 2, 23))

        if self.completionist_badge is not None and t >= T_FAN:
            c.blit(self.completionist_badge, (anchor - self.completionist_badge.get_width() // 2, 41))

    def idle_glints(self, idle):
        """Small and rare, on a fixed schedule so the loop never jumps: a glint over the
        letters every 5 s, one over the ball, a star on the button, a twinkle on the nearest
        energy, a star on the corner of the 3."""
        ly = LOGO_POS[1]
        g = idle % 5.0
        if 1.0 <= g < 1.6:
            self.glint(self.logo_shine, LOGO_POS[0], ly, (g - 1.0) / 0.6)
        if 3.2 <= g < 3.6:
            self.glint(self.ball_shine, BALL_C[0] - BALL_R, BALL_C[1] - BALL_R, (g - 3.2) / 0.4, width=2, slope=1)
        self.draw_sparkle("white", BALL_C[0] - BALL_R + BUTTON[0] - 3, BALL_C[1] - BALL_R + BUTTON[1] - 4, idle % 3.0 - 2.2, 0.25)
        e = idle % 2.5
        if 0.6 <= e < 0.85:
            spots = [s for s in self.energy_spots(T_READY + idle) if s[0] > 0.5]
            if spots:
                _, x, y, size, _ = max(spots)
                self.draw_sparkle("white", x - size // 2 + 4, y - size // 2 + 3, e - 0.6, 0.25)
        self.draw_sparkle("gold", THREE_POS[0] + 14, THREE_POS[1] + 1, idle % 7.0 - 5.0, 0.3)

    # ------------------------------------------------------------------ the frame
    def pressed(self, event):
        if event.type == pygame.KEYDOWN:
            go = key_mappings.is_key(event.key, "start") or key_mappings.is_key(event.key, "affirm")
            return "go" if go else "any"
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN, pygame.JOYBUTTONDOWN,
                          getattr(pygame, "CONTROLLERBUTTONDOWN", -1)):
            return "go"
        return None

    def update(self, event_list):
        t = self.clock()
        for event in event_list:
            what = self.pressed(event)
            if what is None or self.leaving is not None:
                continue
            if t < T_READY:
                self.skip()
                t = self.clock()
            elif what == "go":
                _sfx("title_start")
                self.leaving = time.time()
        if t < T_READY:
            self.cue("title_energy", t, T_ENERGY)
            self.cue("title_ball", t, T_BALL_LAND)
            self.cue("title_bounce", t, T_BOUNCE_LAND)
            self.cue("title_logo", t, T_LOGO_LAND)
            self.cue("title_three", t, T_THREE_LAND)
            self.cue("title_sparkle", t, T_LOGO_LAND + 0.3)
        import display
        from opening_canvas import width
        chosen = width()
        frame = int(t * FPS)
        if (frame != self.frame_no or self.scaled is None or self.leaving is not None
                or self.frame_width != chosen):
            self.frame_no = frame
            self.frame_width = chosen
            if chosen != W and self.wide_center_frame is None:
                self.wide_center_frame = _load("bg_frame_wide_center")
            layer = self.wide_center_frame if chosen != W else self.frame
            self.draw(frame / FPS, layer)
            self.scaled = pygame.transform.scale(self.canvas, self.screen.get_size())
        self.screen.blit(self.scaled, (0, 0))
        if chosen != W:
            stamp = (frame, bool(self.leaving))
            display.want_canvas(self.wide_frame(chosen, frame / FPS, stamp))
        if not self.border_on:
            self.border_on = True
            _set_border(self.border)
        if self.leaving is not None and time.time() - self.leaving > 0.85:
            _set_border(None)
            self.phase_handler.set_game_phase("start_menu")
