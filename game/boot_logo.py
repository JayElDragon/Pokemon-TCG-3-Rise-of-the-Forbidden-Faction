"""The short animation when the game starts, before the title (phase "boot"), about 3.5 s:

    0.0  black; Jay (the user's own character) runs in from the left, footsteps
    1.15 stops in the middle, turns to the player and hops
    1.35 "JayElDragon" drops from the top, lands as Jay lands: thump, a bright
         chime, sparkles round the name
    1.9  "PRESENTS" types itself out under it
    2.9  everything dithers to white, the colour the title starts on

All on the Game Boy Color grid, with a wider stage on wide screens. Scaled x4 nearest neighbour.
Any button, a click or a touch skips straight to the title.
"""
import os
import time

import pygame

W, H = 160, 144
FPS = 30
END = 3.5
NO_SKIP = 0.6                 # seconds at the start when a press does not skip
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
SKIP = (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN, pygame.JOYBUTTONDOWN,
        getattr(pygame, "CONTROLLERBUTTONDOWN", -1))


def _ease_out(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def _dither_mask(k, colour, width=W):
    """A layer of colour covering a fraction k of the stage in the 4x4 Bayer order."""
    s = pygame.Surface((width, H), pygame.SRCALPHA)
    n = int(k * 16 + 0.0001)
    if n <= 0:
        return s
    tile = pygame.Surface((4, 4), pygame.SRCALPHA)
    for y in range(4):
        for x in range(4):
            if BAYER[y][x] < n:
                tile.set_at((x, y), colour)
    for y in range(0, H, 4):
        for x in range(0, width, 4):
            s.blit(tile, (x, y))
    return s


class Context:
    def __init__(self, screen, phase_handler):
        self.screen = screen
        self.phase_handler = phase_handler
        self.canvas = pygame.Surface((W, H))
        self.t0 = None
        self.frame_no = -1
        self.played = set()
        self.done = False
        strip = pygame.image.load(os.path.join("assets", "npc sprites", "neo", "jay_hd.png")).convert_alpha()
        # the strip is drawn at x4: back to Game Boy pixels
        self.jay = [pygame.transform.scale(strip.subsurface((i * 68 + 4, 0, 64, strip.get_height())),
                                           (32, strip.get_height() // 2)) for i in range(10)]
        title = os.path.join("assets", "title")
        credit = pygame.image.load(os.path.join(title, "credit_jay.png")).convert_alpha()
        self.name = credit.subsurface((47, 0, credit.get_width() - 47, credit.get_height())).copy()   # "JayElDragon"
        self.sparkles = [pygame.image.load(os.path.join(title, "sparkle_gold_%d.png" % i)).convert_alpha()
                         for i in range(3)]
        font = pygame.font.Font(os.path.join("assets", "pokemon-emerald.otf"), 32)
        self.presents = font.render("PRESENTS", False, (200, 200, 220))       # drawn on the 640 screen
        self.masks = {}
        self.wide = None

    def sound(self, key, name):
        if key not in self.played:
            self.played.add(key)
            import audio
            audio.sfx(name)

    def mask(self, k, colour):
        n = int(k * 16 + 0.0001)
        width = self.canvas.get_width()
        if (n, colour, width) not in self.masks:
            self.masks[(n, colour, width)] = _dither_mask(n / 16.0, colour, width)
        return self.masks[(n, colour, width)]

    def finish(self):
        self.done = True
        self.phase_handler.set_game_phase("title")

    def draw(self, t):
        c = self.canvas
        c.fill((0, 0, 0))
        ground = 120
        stop = (c.get_width() - 32) // 2
        # ---- Jay: runs in, stops, turns, hops
        run_end = 1.15
        if t < run_end:
            x = -34 + (stop + 34) * _ease_out(t / run_end)
            img = self.jay[9 if int(t * 10) % 2 else 8]
            y = ground - img.get_height()
            step = int(t * 10)
            if step % 2 == 0 and step < 11:
                self.sound(("step", step), "boot_step")
        else:
            x = stop
            img = self.jay[1]
            hop = 0
            if 1.2 <= t < 1.6:
                k = (t - 1.2) / 0.4
                hop = int(16 * 4 * k * (1 - k))
                self.sound("jump", "boot_jump")
            y = ground - img.get_height() - hop
        c.blit(img, (int(x), int(y)))
        # a little shadow under him
        pygame.draw.ellipse(c, (40, 34, 60), (int(x) + 6, ground - 2, 20, 4))
        # ---- the name drops in and bounces
        nx = (c.get_width() - self.name.get_width()) // 2
        land = 1.6
        if t >= 1.35:
            if t < land:
                k = (t - 1.35) / (land - 1.35)
                ny = -12 + (30 - -12) * k * k
            else:
                self.sound("land", "boot_land")
                self.sound("chime", "boot_chime")
                b = t - land
                ny = 30 - max(0, int(6 * (1 - b / 0.25) * (b / 0.25) * 4)) if b < 0.25 else 30
            c.blit(self.name, (nx, int(ny)))
        # ---- sparkles round the name once it has landed
        if land <= t < 2.9:
            spots = [(nx - 8, 27), (nx + self.name.get_width() + 1, 29), (nx + 30, 21), (nx + 80, 40)]
            for i, (sx, sy) in enumerate(spots):
                p = int((t - land) * 12) - i * 2
                if 0 <= p < 6:
                    c.blit(self.sparkles[min(2, p // 2)], (sx, sy))
        # ---- to white, as the title begins
        if t >= 2.9:
            k = min(1.0, (t - 2.9) / (END - 2.9 - 0.1))
            c.blit(self.mask(k, (248, 248, 248)), (0, 0))

    def update(self, event_list):
        if self.done:
            return
        if self.t0 is None:
            self.t0 = time.time()
        t = time.time() - self.t0
        for e in event_list:
            # not in the first moments: a gamepad or the system can send a press as the game opens
            if e.type in SKIP and t > NO_SKIP:
                self.finish()
                return
        import display
        from opening_canvas import width
        chosen = width()
        if self.canvas.get_width() != chosen:
            self.canvas = pygame.Surface((chosen, H)).convert()
            self.frame_no = -1
        frame = int(t * FPS)
        if frame != self.frame_no:
            self.frame_no = frame
            self.draw(t)
        target = self.screen
        if chosen != W:
            size = (chosen * 4, H * 4)
            if self.wide is None or self.wide.get_size() != size:
                self.wide = pygame.Surface(size).convert()
            target = self.wide
        pygame.transform.scale(self.canvas, target.get_size(), target)
        if 1.9 <= t < 2.9:                         # PRESENTS, typed in a letter at a time
            n = min(8, int((t - 1.9) / 0.05) + 1)
            text = self.presents.subsurface((0, 0, self.presents.get_width() * n // 8, self.presents.get_height()))
            target.blit(text, ((target.get_width() - self.presents.get_width()) // 2, 46 * 4))
        elif t >= 2.9 and t < END:
            k = min(1.0, (t - 2.9) / (END - 2.9 - 0.1))
            if k < 0.5:
                target.blit(self.presents, ((target.get_width() - self.presents.get_width()) // 2, 46 * 4))
        if chosen != W:
            display.want_canvas(target)
        if t >= END:
            self.finish()
