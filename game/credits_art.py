"""The ten pictures of the credits (ending_story.md, section 6), 160x144 like the Game Boy Color
screen, shown at x4.

If assets/credits/credits_<n>.png exists (n = 1..10, 160x144) it is used as it is: that is where the
real art goes. Until then each picture is a simple stand-in put together here from the game's own
sprites and flat shapes, so the credits run from start to end (the list of missing art and the
prompts for it are in ending_story.md).

Also the blackboard of Malinda's class ("Lesson 1: Forbidden cards are FORBIDDEN"), used by the
picture and by the Challenge Hall in the post-game (postgame.py).
"""
import os

import pygame

import characters

W, H = 160, 144
INK = (24, 24, 40)
WHITE = (248, 248, 240)
CHALK = (232, 236, 220)
BOARD = (40, 88, 64)
BOARD_EDGE = (120, 80, 40)
FLOOR = (200, 176, 136)
FLOOR_D = (168, 144, 104)
WALL = (224, 216, 192)
WALL_D = (184, 176, 152)
SAND = (232, 208, 144)
SEA = (72, 136, 200)
SEA_L = (128, 184, 232)
SKY = (168, 208, 240)
SUN = (248, 216, 88)
FIRE = (240, 120, 32)
FIRE_L = (248, 208, 72)
RED = (200, 56, 48)
GREEN_T = (56, 136, 72)
CARD = (248, 244, 224)
NIGHT = (40, 32, 72)

# a 3x5 chalk font: just the letters the pictures and the blackboard need
CHALK_FONT = {
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##",
    "D": "##.|#.#|#.#|#.#|##.", "E": "###|#..|##.|#..|###", "F": "###|#..|##.|#..|#..",
    "I": "###|.#.|.#.|.#.|###", "L": "#..|#..|#..|#..|###", "N": "#.#|###|###|#.#|#.#",
    "O": ".#.|#.#|#.#|#.#|.#.", "R": "##.|#.#|##.|#.#|#.#", "S": ".##|#..|.#.|..#|##.",
    "1": ".#.|##.|.#.|.#.|###", "0": ".#.|#.#|#.#|#.#|.#.", "2": "##.|..#|.#.|#..|###",
    "3": "##.|..#|.#.|..#|##.", "4": "#.#|#.#|###|..#|..#", ":": "...|.#.|...|.#.|...", " ": "...|...|...|...|...",
    "5": "###|#..|##.|..#|##.", "6": ".##|#..|##.|#.#|.#.", "7": "###|..#|.#.|.#.|.#.",
    "8": ".#.|#.#|.#.|#.#|.#.", "9": ".#.|#.#|.##|..#|##.",
}
BOARD_LINES = ["LESSON 1:", "FORBIDDEN CARDS", "ARE FORBIDDEN"]


def chalk(surf, s, x, y, col=CHALK):
    for c in s:
        rows = CHALK_FONT.get(c.upper(), CHALK_FONT[" "]).split("|")
        for yy, row in enumerate(rows):
            for xx, ch in enumerate(row):
                if ch == "#":
                    surf.set_at((x + xx, y + yy), col)
        x += 4
    return x


def blackboard(surf, rect):
    """The board with the lesson on it, at native size."""
    r = pygame.Rect(rect)
    surf.fill(BOARD_EDGE, r)
    surf.fill(BOARD, r.inflate(-4, -4))
    y = r.y + (r.h - len(BOARD_LINES) * 7) // 2 + 1
    for line in BOARD_LINES:
        chalk(surf, line, r.centerx - (len(line) * 4 - 1) // 2, y)
        y += 7
    surf.fill(WHITE, (r.right - 9, r.bottom - 4, 5, 2))       # a stick of chalk on the ledge


# ---------------------------------------------------------------- sprites
_sheets = {}


def _sheet(name):
    if name not in _sheets:
        path = {"tcg2": "pokemon tcg2 sprites.png", "gb3": "GB3 sprites.png"}.get(name)
        img = pygame.image.load(os.path.join("assets", "npc sprites", path or name))
        _sheets[name] = img.convert_alpha() if pygame.display.get_surface() else img
    return _sheets[name]


FRAMES = {"down": 1, "up": 4, "left": 6, "right": 8, "walk_left": 7, "walk_right": 9,
          "walk_down": 0, "walk_up": 3}


def sprite(surf, sheet, row, facing, x, y, flip=False, rot=0):
    """A 16x16 overworld sprite at native size (row of the sheet, facing as in characters.py)."""
    i = FRAMES[facing]
    img = _sheet(sheet).subsurface(pygame.Rect(i * 17 + 1, row * 17 + 1, 16, 16))
    if flip:
        img = pygame.transform.flip(img, True, False)
    if rot:
        img = pygame.transform.rotate(img, rot)
    surf.blit(img, (x, y))


def walk(t, facing, every=8):
    """The facing frame and its walking frame, by turns."""
    return ("walk_" + facing) if (t // every) % 2 and facing in ("left", "right") else facing


def neo_sprite(surf, name, facing, x, y):
    strip = _sheet(os.path.join("neo", name + ".png"))
    i = FRAMES[facing]
    surf.blit(strip.subsurface(pygame.Rect(i * 17 + 1, 1, 16, 16)), (x, y))


def room(c, floor=FLOOR, wall=WALL, wall_h=48):
    c.fill(wall, (0, 0, W, wall_h))
    c.fill(WALL_D, (0, wall_h - 4, W, 4))
    c.fill(floor, (0, wall_h, W, H - wall_h))
    for y in range(wall_h + 8, H, 16):
        c.fill(FLOOR_D, (0, y, W, 1))


def mark(c, x, y, col=INK):
    """A little "!" over someone's head."""
    c.fill(col, (x, y, 2, 5))
    c.fill(col, (x, y + 6, 2, 2))


# ---------------------------------------------------------------- the pictures
# Each picture is a 160x144 piece of one of the game's own rooms (assets/maps, the same scale as the
# screen), with the game's sprites posed on it and a few small props drawn on top.
_maps = {}


def bg(c, name, x, y):
    """A screen-sized piece of the room picture assets/maps/<name>.png, from (x, y)."""
    if name not in _maps:
        img = pygame.image.load(os.path.join("assets", "maps", name + ".png"))
        _maps[name] = img.convert() if pygame.display.get_surface() else img
    c.blit(_maps[name], (0, 0), pygame.Rect(x, y, W, H))


def hd_sprite(surf, name, frame, x, y):
    """A frame of one of the HD strips (assets/npc sprites/neo/<name>.png) at native size."""
    strip = _sheet(os.path.join("neo", name + ".png"))
    img = strip.subsurface(pygame.Rect(frame * 68 + 4, 0, 64, strip.get_height()))
    img = pygame.transform.scale(img, (16, strip.get_height() // 4))
    surf.blit(img, (x, y + 16 - img.get_height()))


def shadow(c, x, y, w=12):
    s = pygame.Surface((w, 3), pygame.SRCALPHA)
    s.fill((0, 0, 0, 70))
    c.blit(s, (x + (16 - w) // 2, y + 14))


def sweat(c, x, y):
    c.fill((96, 168, 232), (x, y, 2, 3))
    c.set_at((x, y), (200, 232, 248))


def card(c, x, y, face=False, tilt=False):
    w, h = (6, 4) if tilt else (4, 6)
    c.fill(INK, (x - 1, y - 1, w + 2, h + 2))
    c.fill(CARD if face else (56, 80, 168), (x, y, w, h))
    c.fill(RED if not face else SUN, (x + w // 2 - 1, y + h // 2 - 1, 2, 2))


def flame(c, x, y, h):
    for i, hh in enumerate((h - 2, h, h - 3)):
        c.fill(FIRE, (x + i * 2, y - hh, 2, hh))
        c.fill(FIRE_L, (x + i * 2, y - hh // 2, 2, hh // 2))


def note(c, x, y):
    c.fill(WHITE, (x, y, 1, 6))
    c.fill(WHITE, (x - 2, y + 5, 3, 2))
    c.fill(WHITE, (x + 1, y, 2, 1))


def lines(c, x, y, n=3, col=WHITE, length=5):
    for i in range(n):
        c.fill(col, (x, y + i * 3, length, 1))


def _drink(c, x, y):
    c.fill(SEA_L, (x, y, 4, 6))
    c.fill(SUN, (x, y + 3, 4, 3))
    c.fill(RED, (x + 3, y - 4, 1, 4))
    c.fill(RED, (x + 1, y - 5, 5, 1))                   # the little umbrella


def pic1(c, t=0):     # the Grass Club garden: two club kids play the oldest prank on an FF member
    bg(c, "grass club", 32, 96)
    gx, gy = 72, 88                                     # in the middle of the path
    fell = t >= 170
    shadow(c, gx - 18, gy); shadow(c, gx + 16, gy)
    if not fell:                                        # he wobbles, then topples over the kid
        shadow(c, gx, gy)
        wob = (t // 6) % 2
        sprite(c, "gb3", 5, "left", gx + (wob if t > 110 else 0), gy - 2, rot=(8 if wob and t > 110 else 0))
        if (t // 10) % 2:
            sweat(c, gx + 14, gy - 6 - (t // 10) % 3); sweat(c, gx - 2, gy - 8)
        if t > 60:
            mark(c, gx + 7, gy - 14)
    else:
        sprite(c, "gb3", 5, "left", gx + 4, gy + 4, rot=-90)
        for i in range(4):                              # little stars round his head
            k = (t // 4 + i * 5) % 20
            c.fill(SUN, (gx + 12 + (k - 10) // 2 + i * 3, gy - 2 - (k % 6), 2, 2))
    hop = 1 if fell and (t // 6) % 2 else 0
    sprite(c, "tcg2", 45, "left", gx + 16, gy - hop)        # crouched behind his legs, level with her
    push = 2 if 100 <= t < 170 else 0
    sprite(c, "tcg2", 26, "right", gx - 18 + push, gy - hop) # pulls a face, then pushes
    if (t // 12) % 2 or fell:
        c.fill(RED, (gx - 6 + push, gy + 9 - hop, 2, 2))    # the tongue
    for x, y in ((gx - 22, gy - 6), (gx + 34, gy + 2)):
        if (t // 9) % 2:
            c.fill(SUN, (x, y, 2, 2))


def sprite_top(surf, sheet, row, facing, x, y, h):
    """Only the top h rows of a sprite: someone kneeling, legs out of sight."""
    i = FRAMES[facing]
    surf.blit(_sheet(sheet).subsurface(pygame.Rect(i * 17 + 1, row * 17 + 1, 16, h)), (x, y))


# where the thrown deck lands, in the order he picks the cards up again
SPILL = [(116, 70, 0), (124, 84, 1), (108, 92, 0), (94, 80, 1), (84, 96, 0), (70, 86, 1), (62, 100, 0),
         (100, 104, 1), (122, 100, 0)]


def pic2(c, t=0):     # the Fighting Club dojo: an FF member cheats, gets a whole deck thrown at him, then
    t = int(t)        # has to pick every card up while the club kid taps her foot (52 card pickup)
    bg(c, "fighting club", 16, 24)
    GX, GY = 40, 62                                     # the club kid (a girl, tcg2 row 11)
    FX, FY = 100, 62                                    # the FF member (gb3 row 2)

    # the duel on the mat between them, until the deck flies
    if t < 90:
        for k, (x, face) in enumerate(((58, True), (66, False), (82, False), (90, True))):
            card(c, x, 74 + (k % 2), face=face)
    # the cards on the floor, once thrown; the ones he has picked up are gone
    picked = max(0, (t - 176) // 18) if t >= 176 else 0
    if t >= 150:
        for k, (x, y, tilt) in enumerate(SPILL):
            if k >= picked:
                card(c, x, y, face=k % 3 == 0, tilt=bool(tilt))

    # the girl: watches, spots the trick, throws, then stands with arms crossed tapping her foot
    shadow(c, GX, GY + 2)
    if 90 <= t < 150:
        sprite(c, "tcg2", 11, walk(t, "right", 4), GX, GY)
    elif t >= 176:
        sprite(c, "tcg2", 11, "down" if t < 200 else "right", GX, GY)
        c.fill(INK, (GX + 4, GY + 10, 8, 2))            # arms crossed
        if (t // 8) % 2:
            c.fill(INK, (GX + 10, GY + 14, 3, 2))       # tap, tap
    else:
        sprite(c, "tcg2", 11, "right", GX, GY)
    if 64 <= t < 96:
        mark(c, GX + 7, GY - 10, RED)

    # the FF member: slips a card out of his sleeve, flinches under the deck, then kneels to pick up
    if t < 150:
        flinch = (t // 4) % 2 if t >= 96 else 0
        shadow(c, FX, FY + 2)
        sprite(c, "gb3", 2, "left", FX + flinch, FY)
        if 36 <= t < 90:                                # a forbidden card slides out of his sleeve, glowing
            k = min(8, (t - 36) // 3)
            cx, cy = FX - 3, FY + 12 - k
            glow = (168, 64, 200) if (t // 4) % 2 else (120, 32, 152)
            c.fill(glow, (cx - 2, cy - 2, 8, 10))
            card(c, cx, cy, face=True)
            c.fill((120, 32, 104), (cx + 1, cy + 2, 2, 2))
            if (t // 4) % 2:
                for sx, sy in ((cx - 4, cy - 3), (cx + 7, cy + 1), (cx - 3, cy + 7)):
                    c.fill(SUN, (sx, sy, 1, 1))
        if t >= 96:
            c.fill(INK, (FX - 1 + flinch, FY + 4, 5, 5))  # arms over his face
            if (t // 8) % 2:
                sweat(c, FX + 14, FY - 2)
    else:
        if t < 176:                                     # he looks at the mess
            sprite(c, "gb3", 2, "down", FX, FY)
            sweat(c, FX + 14, FY - 2 - (t // 6) % 3)
        else:                                           # on his knees, card to card
            k = min(picked, len(SPILL) - 1)
            prev = SPILL[k - 1] if k else (FX, FY + 8, 0)
            tx, ty, _ = SPILL[k]
            u = min(1.0, ((t - 176) % 18) / 10) if picked < len(SPILL) else 1.0
            x = int(prev[0] + (tx - prev[0]) * u) - 4
            y = int(prev[1] + (ty - prev[1]) * u) - 10
            if picked >= len(SPILL):
                x, y = SPILL[-1][0] - 4, SPILL[-1][1] - 10
            facing = "left" if tx < prev[0] else "right"
            sprite_top(c, "gb3", 2, facing, x, y + 3, 13)
            n = min(picked, len(SPILL))                 # the stack in his hand grows
            c.fill(INK, (x + (2 if facing == "left" else 10), y + 9 - n // 3, 5, 3 + n // 3))
            c.fill((56, 80, 168), (x + (3 if facing == "left" else 11), y + 10 - n // 3, 3, 1 + n // 3))
            if (t // 7) % 2:
                sweat(c, x + 14, y)

    # the deck flying, card after card, in an arc at his face
    if 96 <= t < 150:
        for i in range(12):
            u = ((t - 96) / 30.0 + i / 12.0) % 1.0
            x = GX + 14 + u * (FX - GX - 12)
            y = GY + 8 - 30 * 4 * u * (1 - u)
            card(c, int(x), int(y), face=i % 3 == 0, tilt=(int(u * 10) + i) % 2 == 1)
            if u > 0.93:
                c.fill(SUN, (FX - 2, int(y) - 2, 3, 1)); c.fill(SUN, (FX - 1, int(y) - 3, 1, 3))


WATER = (88, 160, 232)
WATER_L = (176, 216, 248)
BUCKET = (136, 144, 160)


def _bucket(c, x, y, tipped=False):
    if tipped:
        c.fill(INK, (x - 1, y - 1, 7, 6)); c.fill(BUCKET, (x, y, 5, 4)); c.fill(INK, (x, y + 1, 1, 2))
    else:
        c.fill(INK, (x - 1, y - 1, 6, 7)); c.fill(BUCKET, (x, y, 4, 5)); c.fill(WATER, (x, y, 4, 1))


def pic3(c, t=0):     # the Fire Club: a kid gazes at a burning card; Blaise puts it out with a bucket
    bg(c, "fire club", 32, 96)
    KX, KY = 72, 106                                    # the kid, facing us, on the carpet
    BX = 100                                            # where Blaise stops, clear of the pillar
    wet = t >= 205
    shadow(c, KX, KY)
    if wet:                                             # a puddle round his feet
        pygame.draw.ellipse(c, WATER, (KX - 4, KY + 13, 24, 5))
        pygame.draw.ellipse(c, WATER_L, (KX, KY + 14, 10, 2))
    tiptoe = 1 if not wet and (t // 12) % 2 else 0
    sprite(c, "tcg2", 45, "down", KX, KY - tiptoe)
    cx, cy = KX + 6, KY - 12 - tiptoe                   # the card, held high over his head
    if not wet:
        card(c, cx, cy, face=True)
        flame(c, cx, cy, 7 + (t // 5) % 3)
        for i in range(4):                              # embers rising
            k = (t + i * 23) % 60
            c.set_at((cx + 1 + ((i * 7 + k // 10) % 5) - 2, cy - 8 - k // 3), FIRE_L if i % 2 else FIRE)
        if (t // 10) % 2:                               # starry eyes: he loves it
            c.fill(SUN, (KX - 3, KY + 2, 2, 2)); c.fill(SUN, (KX + 17, KY + 2, 2, 2))
    else:
        c.fill(INK, (cx - 1, cy - 1, 6, 8)); c.fill((72, 64, 64), (cx, cy, 4, 6))   # a charred card
        for i in range(3):                              # smoke curling up
            k = (t + i * 20) % 60
            c.fill((200, 200, 208), (cx + 1 + (k // 12) % 2, cy - 3 - k // 3 - i, 2, 2))
        for i in range(3):                              # dripping
            k = (t + i * 9) % 27
            c.fill(WATER, (KX + 2 + i * 6, KY + 4 + k // 3, 1, 2))
        if (t // 30) % 2:
            for i in range(3):                          # "..."
                c.fill(INK, (KX + 3 + i * 4, KY - 20, 2, 2))
    # Blaise runs in with a bucket, stops amazed, throws the water
    bx = max(BX, 176 - t)
    shadow(c, bx, KY)
    if bx > BX:
        sprite(c, "tcg2", 14, walk("left", "left") if False else walk(t, "left", 5), bx, KY)
        _bucket(c, bx - 2, KY + 8)
        lines(c, bx + 18, KY + 4, 3, (248, 232, 200))
    elif t < 172:                                       # amazed: jumps, "!", sweat
        hop = 3 if (t // 6) % 2 else 0
        sprite(c, "tcg2", 14, "left", bx, KY - hop)
        _bucket(c, bx - 2, KY + 8 - hop)
        mark(c, bx + 7, KY - 14 - hop, RED)
        if (t // 8) % 2:
            sweat(c, bx - 1, KY - 4); sweat(c, bx + 15, KY - 2)
    elif t < 205:                                       # the throw: a wave of water arcs over the kid
        sprite(c, "tcg2", 14, "walk_left", bx, KY)
        _bucket(c, bx - 4, KY + 2, tipped=True)
        u = (t - 172) / 33.0
        for i in range(10):
            v = u - i * 0.04
            if 0 <= v <= 1:
                x = bx - 4 - v * (bx - KX - 4)
                y = KY + 2 - 22 * 4 * v * (1 - v)
                c.fill(WATER if i % 2 else WATER_L, (int(x), int(y), 3, 2))
    else:                                               # done: relieved, the bucket upside down
        sprite(c, "tcg2", 14, "left", bx, KY)
        _bucket(c, bx - 4, KY + 10, tipped=True)
        if t < 230:                                     # the splash and a puff of steam
            for i in range(8):
                ang = i * 0.785
                r = (t - 205) // 2
                c.fill(WATER_L, (int(cx + 2 + r * 1.2 * __import__("math").cos(ang)),
                                 int(cy + 2 + r * __import__("math").sin(ang)), 2, 2))
        if 205 <= t < 260:
            k = t - 205
            pygame.draw.circle(c, (232, 232, 240), (cx + 2, cy - 4 - k // 4), 3 + k // 12)


def pic4(c, t=0):     # Malinda's school (the old FF throne room, tools/school_map.py): her class, at
    bg(c, "malinda school", 8, 0)                       # their desks, King Vanillicci bouncing in his seat
    k = t % 120                                         # she faces the class, then turns to rap the board
    mx, my = 72, 32                                     # her place in front of the board, as in the game
    if 70 <= k < 100:
        hd_sprite(c, "malinda_teacher_hd", 4, mx, my)   # her back to us, at the board
        hit = (k // 6) % 2 == 0
        c.fill(WHITE, (mx + 6, 30 if hit else 28, 2, 2))    # the chalk on the board
        if hit:
            for dx, dy in ((-3, -2), (3, -2), (0, -4)):
                c.set_at((mx + 7 + dx, 30 + dy), SUN)   # tap!
    else:
        hd_sprite(c, "malinda_teacher_hd", 1, mx, my)   # facing the class
        c.fill(WHITE, (mx + 14, my + 10, 2, 1))         # chalk in her hand
    # the pupils at their desks, backs to us, where they sit in the game
    Y = 80
    hd_sprite(c, "timmy_hd", 4, 24, Y)
    bounce = (t // 7) % 2                               # Vanillicci can't sit still
    hd_sprite(c, "vanillicci_hd", 4, 56, Y - bounce)
    if (t // 30) % 2:                                   # and keeps putting his hand up
        c.fill((248, 200, 160), (67, Y - 4 - bounce, 2, 3)); c.fill((120, 56, 168), (67, Y - 1 - bounce, 2, 4))
    hd_sprite(c, "rosa_hd", 4, 88, Y)
    hd_sprite(c, "benji_hd", 4, 120, Y)
    for i, (x, y) in enumerate(((52, Y - 6), (70, Y - 10), (54, Y + 4))):
        if (t // 8 + i) % 3 == 0:
            c.fill(SUN, (x, y, 2, 2))


def pic5(c, t=0):     # "Let's Play": ProJerry films himself duelling Timmy in Malinda's classroom, full
    t = int(t)        # of himself... and Timmy wins in one move. The picture is what his camera sees,
    out = c           # zoomed in twice on the table
    c = pygame.Surface((W, H))
    bg(c, "malinda school", 8, 0)
    TX, TY = 64, 86                                     # the duel table: a green mat on a desk
    c.fill(INK, (TX - 1, TY - 1, 34, 18))
    c.fill((56, 136, 72), (TX, TY, 32, 16))
    c.fill((88, 168, 96), (TX + 15, TY, 2, 16))
    PX, PY, KX, KY = 44, 84, 100, 84                    # ProJerry on the left, Timmy on the right
    won = t >= 205
    # ProJerry's cards on his half of the mat, one more every 30 frames while he shows off
    mine = 0 if t < 70 else min(4, (t - 70) // 30 + 1)
    if won:
        mine = 0
    for i in range(mine):
        c.fill(WHITE, (TX + 2 + (i % 2) * 6, TY + 2 + (i // 2) * 7, 5, 6))
        c.fill((200, 64, 64), (TX + 3 + (i % 2) * 6, TY + 3 + (i // 2) * 7, 3, 2))
    if t >= 190:                                        # Timmy's single card
        c.fill(WHITE, (TX + 22, TY + 5, 5, 6))
        c.fill(SUN, (TX + 23, TY + 6, 3, 2))
    if won and t < 260:                                 # ...and ProJerry's cards fly off the table
        k = t - 205
        for i in range(4):
            x = TX + 4 + i * 4 - k * (1 + i % 2)
            y = TY + 2 - k * 2 + (k * k) // 12 + i * 3
            c.fill(WHITE, (x, y, 5, 6))
    # ProJerry: to the camera first ("hey guys!"), then turns to play; after the loss, frozen
    if t < 70 or won:
        face = "down"
    else:
        face = "right"
    hop = 1 if (t < 70 and (t // 10) % 2) else 0
    shadow(c, PX, PY + 2)
    sprite(c, "tcg2", 64, face, PX, PY - hop)
    if t < 70 and (t // 15) % 2:                        # he talks to his viewers
        for i in range(1 + (t // 15) % 3):
            c.fill(WHITE, (PX - 6 + i * 3, PY - 6, 2, 2))
    if 70 <= t < 190 and (t // 20) % 2:                 # so sure of himself
        note(c, PX + 2, PY - 10 - (t // 10) % 3)
    if won:
        mark(c, PX + 5, PY - 12)                        # !
        c.fill(INK, (PX + 7, PY + 10, 2, 2))            # his jaw drops
        if (t // 8) % 2:
            sweat(c, PX - 3, PY - 2)
            sweat(c, PX + 15, PY)
    # Timmy, calm the whole time; one bounce of joy at the end
    jump = 2 if won and (t // 8) % 2 else 0
    shadow(c, KX, KY + 2)
    hd_sprite(c, "timmy_hd", 1 if won else 6, KX, KY - jump)
    if won:
        for i, (x, y) in enumerate(((KX - 4, KY - 6), (KX + 16, KY - 4), (KX + 6, KY - 12))):
            if (t // 6 + i) % 3 == 0:
                c.fill(SUN, (x, y, 2, 2))
    out.blit(pygame.transform.scale(c.subsurface((40, 44, 80, 72)), (W, H)), (0, 0))
    c = out
    if 200 <= t < 206:                                  # the flash of the winning play
        flash = pygame.Surface((W, H))
        flash.fill(WHITE)
        flash.set_alpha(200 - (t - 200) * 30)
        c.blit(flash, (0, 0))
    # the camera's view: corner marks, REC blinking, the timer
    for x, y, dx, dy in ((3, 3, 1, 1), (W - 4, 3, -1, 1), (3, H - 4, 1, -1), (W - 4, H - 4, -1, -1)):
        c.fill(WHITE, (min(x, x + 8 * dx), y, 9, 1))
        c.fill(WHITE, (x, min(y, y + 8 * dy), 1, 9))
    c.fill(INK, (6, 7, 30, 11))
    c.fill(INK, (W - 31, 7, 25, 11))
    if (t // 30) % 2 == 0:
        pygame.draw.circle(c, (232, 40, 40), (11, 12), 3)
    chalk(c, "REC", 17, 10, (248, 248, 248))
    secs = 12 + t // 60
    chalk(c, "00:%02d" % secs, W - 28, 10, (248, 248, 248))


def pic6(c, t=0):     # the lab's numbered tables: a lab tech plays ping-pong on his own
    bg(c, "mason left", 16, 16)
    c.fill(WHITE, (79, 30, 2, 30))                      # a net across tables 3 and 4
    c.fill(RED, (44, 40, 4, 4)); c.fill(INK, (46, 44, 1, 3))   # the other paddle: nobody to play with
    period = 70
    u = (t % period) / period                           # the ball: out to the far end and back
    k = 1 - abs(2 * u - 1)
    bx = 124 - k * 80
    by = 36 - 14 * 4 * (k % 0.5) * (0.5 - k % 0.5) * 2
    swing = u < 0.12 or u > 0.9
    jump = 2 if swing else 0
    shadow(c, 130, 38)
    sprite(c, "tcg2", 4, "walk_left" if swing else "left", 130, 34 - jump)
    if swing:
        c.fill(RED, (124, 34 - jump, 4, 4)); c.fill(INK, (126, 38 - jump, 1, 3))
    else:
        c.fill(RED, (128, 40, 4, 4)); c.fill(INK, (130, 44, 1, 3))
    c.fill(WHITE, (int(bx), int(by), 3, 3))
    c.set_at((int(bx) + (3 if u < 0.5 else -2), int(by) + 1), (200, 200, 200))
    if swing:
        for x, y in ((126, 28), (148, 32)):
            c.fill(SUN, (x, y, 2, 2))


_KAIBO_CARD = {}


def kaibo_card(w, h):
    """The game's own Charizard card (base set 4/102), shrunk to w x h."""
    img = _KAIBO_CARD.get((w, h))
    if img is None:
        try:
            raw = pygame.image.load(os.path.join("assets", "cards", "base1", "4.jpg")).convert()
        except (pygame.error, FileNotFoundError):
            raw = pygame.Surface((240, 330)); raw.fill((200, 120, 40))
        img = _KAIBO_CARD[(w, h)] = pygame.transform.smoothscale(raw, (w, h))
    return img


def pic7(c, t=0):     # the Pokemon Dome: Seto Kaibo slams down his ace and blows his opponent off his feet
    t = int(t)
    shake = (2 if (t // 2) % 2 else -2) if 96 <= t < 112 else 0
    bg(c, "pokemon dome interior", 88 + shake, 40)
    TX, TY = 87, 66                                     # the middle of the duel table
    KX, KY = 105, 53                                    # Kaibo, sat on the chair at the right of the table
    OX, OY = 58, 53                                     # his opponent, an FF member, on the left chair

    def chair_front(x):                                 # the chair's front, redrawn over the sitter's legs
        c.blit(_maps["pokemon dome interior"], (x, 66), pygame.Rect(88 + shake + x, 40 + 66, 13, 7))

    # the fire: a pillar of flame out of the card on the table, from the slam until it burns out
    power = 0.0
    if 100 <= t < 200:
        power = min(1.0, (t - 100) / 12)
    elif 200 <= t < 236:
        power = 1 - (t - 200) / 36
    if power > 0:
        glow = pygame.Surface((160, 144)); glow.fill((int(60 * power), int(24 * power), 0))
        c.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.ellipse(c, FIRE, (TX - 14, TY - 4, 28, 9))
        pygame.draw.ellipse(c, FIRE_L, (TX - 9, TY - 2, 18, 5))
        for i in range(34):
            ph = (t * 3 + i * 17) % 64
            if ph > 64 * power:
                continue
            x = TX + (1 if i % 2 else -1) * ((i * 5) % 7) * (0.4 + ph / 36)
            y = TY - ph
            r = max(1, int(9 - ph / 8))
            pygame.draw.circle(c, (176, 40, 24), (int(x), int(y)), r + 1)
            pygame.draw.circle(c, FIRE if ph > 20 else FIRE_L, (int(x), int(y)), r)
        for i in range(5):                              # embers drifting up
            ph = (t * 2 + i * 31) % 70
            c.set_at((TX - 20 + i * 10 + (ph // 7) % 3, TY - 10 - ph), FIRE_L)
    elif t >= 236:                                      # only smoke and the card are left
        for i in range(3):
            ph = (t + i * 20) % 60
            c.fill((176, 176, 184), (TX - 3 + i * 3 + (ph // 10) % 2, TY - 6 - ph // 2, 2, 2))
    if t >= 222:                                        # the fire dies down: the card shows through
        c.fill(INK, (TX - 4, TY - 5, 9, 12))
        c.blit(kaibo_card(7, 10), (TX - 3, TY - 4))

    # the opponent: sweats, is blown off his feet, and lands in a heap with his cards everywhere
    if t < 112:
        sprite(c, "gb3", 5, "right", OX, OY)
        chair_front(59)
        if t > 40 and (t // 10) % 2:
            sweat(c, OX + 14, OY - 2 - (t // 10) % 3)
        if 90 <= t < 112:
            mark(c, OX + 6, OY - 12)
    else:
        k = min(1.0, (t - 112) / 26)
        x = OX - 30 * k
        y = OY - 10 * (4 * k * (1 - k)) + 8 * k
        sprite(c, "gb3", 5, "right", int(x), int(y), rot=int(90 * k))
        for i in range(6):                              # his hand of cards, scattered
            kk = min(1.0, (t - 112) / (22 + i * 4))
            cx = OX + 6 - (10 + i * 7) * kk
            cy = OY + 4 - 18 * (4 * kk * (1 - kk)) + (i % 3) * 6 * kk
            card(c, int(cx), int(cy), face=i % 2 == 0, tilt=i % 2 == 1)
        if t > 140:
            for i in range(3):                          # stars round his head
                ang = (t // 4 + i * 4) % 12
                c.fill(SUN, (int(x) + 2 + (ang % 6) * 2, int(y) - 3 - (ang // 6) * 2 + i, 2, 2))

    # Kaibo: draws his ace high, slams it down, then laughs at the camera
    face = "down" if t >= 236 else "left"
    hop = 1 if t >= 236 and (t // 5) % 2 else 0
    sprite(c, "tcg2", 33, face, KX, KY - hop)
    chair_front(107)
    if 30 <= t < 96:                                    # the card held up, catching the light
        lift = min(6, (t - 30) // 4)
        c.fill((248, 200, 160), (KX + 3, KY - 3 - lift, 3, 3))
        c.fill(INK, (KX - 1, KY - 14 - lift, 9, 12))
        c.blit(kaibo_card(7, 10), (KX, KY - 13 - lift))
        if (t // 6) % 3 == 0:
            c.fill(WHITE, (KX + 8, KY - 16 - lift, 1, 5)); c.fill(WHITE, (KX + 6, KY - 14 - lift, 5, 1))
    elif 96 <= t < 104:                                 # the slam: the card whips down to the table
        k = (t - 96) / 8
        cx = KX + 2 + (TX - 3 - KX - 2) * k
        cy = KY - 24 + (TY - 4 - KY + 24) * k
        c.blit(kaibo_card(7, 10), (int(cx), int(cy)))
        for i in range(3):
            c.fill(WHITE, (int(cx) + 9 + i * 3, int(cy) - 2 - i * 2, 4, 1))
    if 100 <= t < 108:                                  # the impact flash
        fl = pygame.Surface((160, 144)); fl.fill(WHITE); fl.set_alpha(200 - (t - 100) * 25)
        c.blit(fl, (0, 0))
    if t >= 236:                                        # "HA HA HA!"
        for i in range(3):
            ph = (t - 236 - i * 14) % 42
            if 0 <= ph < 30:
                chalk(c, "HA", KX - 4 + i * 8, KY - 8 - ph // 2, RED)


def pic8(c, t=0):     # the Lightning Club stage: three FF members sing karaoke, can-can style
    bg(c, "lightning club", 32, 16)
    dark = pygame.Surface((W, H), pygame.SRCALPHA)
    dark.fill((16, 8, 48, 90))
    c.blit(dark, (0, 0))
    # one steady spotlight: a lamp under the sign, a beam that widens and fades, a pool on the stage
    light = pygame.Surface((W, H), pygame.SRCALPHA)
    top, floor = 22, 80
    for y in range(top, floor):
        f = (y - top) / (floor - top)
        half = 4 + f * 34
        light.fill((255, 248, 200, int(70 - 40 * f)), (int(80 - half), y, int(2 * half), 1))
    pygame.draw.ellipse(light, (255, 248, 200, 60), (40, floor - 6, 80, 12))
    pygame.draw.ellipse(light, (255, 248, 200, 40), (34, floor - 8, 92, 16))
    c.blit(light, (0, 0))
    c.fill(INK, (74, 16, 12, 6))                                 # the lamp
    c.fill((96, 96, 112), (75, 17, 10, 4))
    c.fill((255, 248, 200), (76, 21, 8, 1))
    beat = (t // 15) % 2
    for i, row in enumerate((4, 3, 5)):                 # red, yellow, blue robes, kicking in turn
        x = 52 + i * 20
        up = (i + beat) % 2
        shadow(c, x, 66)
        sprite(c, "gb3", row, "down", x, 64 - up * 2 - (1 if i == 1 else 0))
        if up:
            c.fill(INK, (x + (13 if i % 2 == 0 else 0), 75, 4, 2))     # a leg kicked high
    c.fill(INK, (78, 70 - beat, 1, 4)); c.fill((96, 96, 112), (77, 68 - beat, 3, 2))   # the microphone
    for i in range(5):                                  # notes float up
        k = (t + i * 17) % 80
        note(c, 42 + i * 20 + (k // 10) % 3, 56 - k // 2)
    for i, col in enumerate(((248, 120, 160), (120, 232, 248), SUN, (248, 120, 160), (120, 232, 248))):
        if (t // 20 + i) % 2:                               # the disco dots twinkle where they are
            c.fill(col, (30 + i * 29, 100 + (i * 7) % 24, 2, 2))


def _drink(c, x, y):
    c.fill(SEA_L, (x, y, 4, 6))
    c.fill(SUN, (x, y + 3, 4, 3))
    c.fill(RED, (x + 3, y - 4, 1, 4))
    c.fill(RED, (x + 1, y - 5, 5, 1))                   # the little umbrella


def _waves(c, t):
    for i in range(6):                                  # the surf moves along the shore
        x = (i * 31 + t // 3) % W
        if not 60 <= x <= 98:
            c.fill(WHITE, (x, 73 + (i % 2), 6, 1))


SHADES = (40, 40, 64)


def holiday_mason(c, facing, x, y):
    """Dr. Mason's own sprite with his white coat swapped for a holiday shirt (orange, yellow dots),
    and his round glasses darkened into sunglasses (only the lenses, so he still looks like himself)."""
    i = FRAMES[facing]
    img = _sheet("gb3").subsurface(pygame.Rect(i * 17 + 1, 1, 16, 16)).copy()
    for py in range(9, 16):
        for px in range(16):
            r, g, b, a = img.get_at((px, py))
            if a and r > 200 and g > 200 and b > 200:
                img.set_at((px, py), SUN if (px + py) % 4 == 0 else (232, 112, 64))
    lenses = {"down": [(5, 6), (6, 6), (5, 7), (6, 7), (9, 6), (10, 6), (9, 7), (10, 7)],
              "left": [(5, 7), (6, 7), (5, 8), (6, 8)]}.get(facing, [])
    for px, py in lenses:
        img.set_at((px, py), SHADES)
    if lenses:
        img.set_at(lenses[0], (136, 168, 232))           # a glint on the left lens
    c.blit(img, (x, y))


def pic9(c, t=0):     # Gull Pier beach: the real Dr. Mason on holiday
    bg(c, "gull pier", 0, 0)
    _waves(c, t)
    sip = (t // 60) % 3 == 2
    holiday_mason(c, "down", 112, 90)                   # in the deck chair, in a holiday shirt
    _drink(c, 126 if sip else 128, 96 if sip else 98)
    k = t % 90                                          # he hums a little tune
    if k < 60:
        note(c, 104 - k // 12, 80 - k // 4)


def pic10(c, t=0):    # the same beach: a second Dr. Mason comes down the pier, worn out; the first offers him the drink
    bg(c, "gull pier", 0, 0)
    _waves(c, t)
    # down the pier, then across the sand to the deck chair
    down = min(t * 0.6, 112)
    mx, my = 72, int(-16 + down)
    if down >= 112:
        mx = min(92, 72 + int((t * 0.6 - 112)))
    arrived = mx == 92
    if my > 76:                                         # his footprints in the sand
        for y in range(80, my, 8):
            c.fill((200, 176, 120), (76 + (y // 8) % 2 * 4, y + 12, 2, 1))
    took = t >= 285                                     # the newcomer takes the drink
    holiday_mason(c, "down" if took else ("left" if arrived else "down"), 112, 90)
    if arrived and not took:
        mark(c, 119, 78)
        _drink(c, 108 - min(2, (t - 250) // 12 if t > 250 else 0), 98)
    elif not arrived:
        _drink(c, 128, 98)
    if took:                                            # and the first one goes back to his humming
        k = t % 90
        if k < 60:
            note(c, 104 - k // 12, 80 - k // 4)
    shadow(c, mx, my)
    facing = "right" if arrived else ("down" if down < 112 else "right")
    frame = walk(t, facing, 10) if not arrived else facing
    if facing == "down" and not arrived and (t // 10) % 2:
        frame = "walk_down"
    sprite(c, "gb3", 0, frame, mx, my + ((t // 10) % 2 if not arrived else 0),
           rot=(-6 if (t // 20) % 2 and not arrived else 0))
    c.fill((200, 192, 176), (mx + 10, my + 10, 3, 3))   # a torn, dusty coat
    if not took:
        for i, (x, y) in enumerate(((mx - 2, my - 4), (mx + 16, my - 2), (mx + 14, my - 8))):
            if (t // 8 + i) % 2:
                sweat(c, x, y - (t // 8) % 3)
    else:                                               # he sips it, and is much better for it
        sip = (t // 30) % 2 == 1
        _drink(c, mx + 12, my + (5 if sip else 8))
        if t >= 300:
            for i in range(3):                          # a little sparkle of relief
                if (t // 6 + i) % 3 == 0:
                    c.fill(SUN, (mx - 3 + i * 9, my - 4 - (i % 2) * 3, 2, 2))


PICTURES = [pic1, pic2, pic3, pic4, pic5, pic6, pic7, pic8, pic9, pic10]
_made = {}


def missing():
    """The pictures that are still stand-ins (no file in assets/credits)."""
    return [n for n in range(1, 11) if not os.path.exists(os.path.join("assets", "credits", "credits_%d.png" % n))]


def picture(n, scale=4, t=0):
    """Picture n (1..10) at x4, frame t of its little animation: a drawn file in assets/credits stays
    as it is; otherwise the scene is put together from the game's rooms and sprites, frame by frame."""
    path = os.path.join("assets", "credits", "credits_%d.png" % n)
    if os.path.exists(path):
        if n not in _made:
            _made[n] = pygame.transform.scale(pygame.image.load(path), (W * scale, H * scale))
        return _made[n]
    c = pygame.Surface((W, H))
    c.fill(WHITE)
    PICTURES[n - 1](c, int(t))
    return pygame.transform.scale(c, (W * scale, H * scale))
