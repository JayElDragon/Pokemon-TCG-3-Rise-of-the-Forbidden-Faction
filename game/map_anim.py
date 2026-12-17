"""Small animations drawn over a map's picture, so the world looks alive: water that ripples, lights
that blink, flames that flicker, a fountain that sparkles (user, 2026-12-15).

Each map class name has a list of effects, in the picture's own pixels (the game shows maps x4):
  ("wave",  colours, rect)        every 16 px tile inside rect made only of these colours scrolls
                                  sideways, a tile at a time, like GB water
  ("cycle", [c0, c1, ...], rect, ticks)   the colours take each other's place in turn (flames, glows)
  ("swap",  [(a, b), ...], rect, ticks)   two colours trade places on and off (marquee lights)
  ("glow", rect, ticks, strength) everything in rect but its background colour brightens and dims (emblems, screens,
                                  orbs, tanks)
  ("twinkle", colour, rect, ticks)  pixels of that colour (the lawn's sparkles) blink, a few at a time
  ("autocycle", rect, ticks)      every bright colour in rect takes the next one's place in turn (a dance floor)
  ("flame", rect, ticks)          a fire that flickers: its reds, oranges and yellows (anything warm that is not
                                  the colour round the rect's edge) shimmer column by column and the tips
                                  rise and fall a pixel (user, 2026-12-16: the Fire Club's fire moves)
rect None = the whole picture. Frames are made once, when the map loads; drawing only blits the
current frame of what is on screen.
"""
import pygame

S = 4                      # the game shows map pictures x4
WAVE_TICKS = 10            # frames between two steps of the water

SEA = [(72, 24, 248), (248, 248, 248)]
POOL = [(40, 56, 248), (72, 168, 248), (248, 248, 248)]
POOL2 = POOL + [(0, 248, 240)]
FOUNTAIN = [(0, 192, 248), (192, 240, 248), (0, 96, 248), (248, 248, 248)]
TANK = [(80, 160, 248), (248, 248, 248), (0, 72, 248)]
FLAME = ((248, 0, 0), (248, 160, 0))
HEARTS = [((240, 0, 32), (248, 248, 8))]
GLOW = [(248, 248, 120), (248, 216, 32)]
ROD = [(248, 216, 32), (248, 240, 104)]

EFFECTS = {
    "TcgIsland": [("wave", SEA, None)],
    "NeoContinent": [("wave", SEA, None)],
    "WaterClub": [("wave", POOL, (16, 32, 144, 100))],     # below the pipes along the top (user, 2026-12-16)
    "CutsceneWaterClub": [("wave", POOL, None)],
    # the fountain: its blues take turns and the spray sparkles (a sideways wave tore the drawing apart)
    "GrassClub": [("cycle", [(192, 240, 248), (0, 96, 248), (248, 248, 248)], (88, 64, 64, 60), 6),   # the jet's rings ripple
                  ("twinkle", (248, 248, 248), (64, 80, 24, 42), 7), ("twinkle", (248, 248, 248), (152, 80, 24, 42), 8)],
    # the dais: two big braziers, two small flame stands each side; the banners' flame emblems
    "FireClub": [("flame", (64, 16, 16, 64), 5), ("flame", (144, 16, 16, 64), 6),
                 ("flame", (80, 26, 16, 54), 6), ("flame", (128, 26, 16, 54), 5),
                 ("flame", (64, 112, 16, 48), 7), ("flame", (144, 112, 16, 48), 7)],
    # the lights run round the club: down both columns of hearts, along the banner, and the stage glows
    "LightningClub": [("chase", HEARTS, (64, 112, 15, 80), 6, 8, "v"), ("chase", HEARTS, (144, 112, 15, 80), 6, 8, "v"),
                      ("chase", HEARTS, (64, 16, 96, 14), 6, 8, "h"), ("swap", HEARTS, (32, 32, 15, 15), 12),
                      ("swap", HEARTS, (176, 32, 15, 15), 12),
                      ("cycle", [(248, 248, 120), (248, 216, 32), (248, 160, 0)], (24, 24, 176, 96), 20),
                      ("cycle", [(248, 248, 120), (248, 216, 32), (248, 160, 0)], (104, 136, 31, 32), 14)],
    "WaterClubLounge": [],          # its corner pool scrolled its own edges: left still (user, 2026-12-16)
    "WaterClubLobby": [("wave", TANK, (16, 8, 128, 32))],
    "FireClubLounge": [("flame", (224, 76, 16, 36), 5), ("flame", (224, 124, 16, 36), 6)],
    "FireClubLobby": [("flame", (16, 12, 16, 22), 5), ("flame", (32, 12, 16, 22), 6),
                      ("flame", (112, 12, 16, 22), 6), ("flame", (128, 12, 16, 22), 5)],
    "LightningClubLobby": [("cycle", GLOW, (48, 32, 64, 64), 16),
                           ("chase", [((248, 0, 0), (248, 248, 0))], (8, 8, 48, 16), 6, 8, "h"),
                           ("chase", [((248, 0, 0), (248, 248, 0))], (104, 8, 48, 16), 6, 8, "h")],
    "LightningClubLounge": [("cycle", ROD, (208, 56, 40, 152), 10)],
}

LOUNGE_SCREEN = ("glow", (128, 18, 32, 12), 12, 70)       # the computer on every lounge's back wall
LOBBY_EMBLEM = ("glow", (64, 48, 32, 32), 9, 55)          # the club's emblem on every lobby floor


def _add(name, *effects):
    EFFECTS.setdefault(name, [])
    EFFECTS[name] = list(EFFECTS[name]) + list(effects)


for _club in ("Fighting", "Fire", "Grass", "Lightning", "Psychic", "Rock", "Science", "Water"):
    _add(_club + "ClubLounge", LOUNGE_SCREEN)
    if _club != "Lightning":                                  # its lobby already glows round the emblem
        _add(_club + "ClubLobby", LOBBY_EMBLEM)

# every club has something alive (user, 2026-12-16)
_add("FightingClub", ("glow", (64, 0, 96, 16), 16, 45), ("glow", (32, 16, 16, 16), 14, 50),
     ("glow", (144, 16, 16, 16), 15, 50))                       # the calligraphy banner and the two trophies
_add("FightingClubLobby", ("glow", (64, 32, 32, 32), 13, 60), ("glow", (160, 32, 32, 32), 14, 60),
     ("glow", (64, 80, 32, 32), 15, 60), ("glow", (160, 80, 32, 32), 12, 60))   # the kanji boards
_add("GrassClub", ("twinkle", (248, 248, 248), (32, 32, 32, 176), 10), ("twinkle", (248, 248, 248), (160, 32, 32, 176), 11))
_add("GrassClubLobby", ("glow", (32, 16, 32, 16), 12, 50), ("glow", (128, 16, 32, 16), 13, 50))   # the flower beds
_add("GrassClubLounge", ("glow", (224, 64, 16, 32), 12, 45), ("glow", (224, 128, 16, 48), 13, 45))
_add("PsychicClub", *[("glow", r, t, 80) for r, t in (((80, 32, 16, 48), 9), ((128, 32, 16, 48), 10),
                                                      ((32, 48, 16, 48), 11), ((176, 48, 16, 48), 9),
                                                      ((32, 112, 16, 48), 10), ((176, 112, 16, 48), 11),
                                                      ((80, 128, 16, 48), 9), ((128, 128, 16, 48), 10))],
     ("glow", (64, 80, 96, 48), 18, 35))                         # the crystal orbs, and the eye breathing
_add("PsychicClubLobby", ("glow", (48, 0, 16, 32), 9, 80), ("glow", (96, 0, 16, 32), 10, 80))
_add("PsychicClubLounge", ("glow", (224, 64, 16, 32), 9, 80), ("glow", (224, 112, 16, 32), 10, 80))
_add("RockClub", ("glow", (48, 32, 32, 32), 20, 30), ("glow", (144, 32, 32, 32), 21, 30),
     ("glow", (16, 144, 48, 32), 22, 30), ("glow", (144, 96, 48, 32), 19, 30))      # the raked rings round the rocks
_add("ScienceClub", ("glow", (64, 8, 64, 24), 7, 60), ("glow", (144, 8, 64, 24), 8, 60),   # the two big screens
     ("glow", (16, 64, 32, 32), 11, 50), ("glow", (32, 144, 64, 32), 13, 40), ("glow", (112, 144, 96, 32), 12, 40))
_add("ScienceClubLobby", ("glow", (16, 0, 32, 32), 11, 50), ("glow", (112, 0, 32, 32), 7, 60))
_add("ScienceClubLounge", ("glow", (192, 144, 48, 32), 11, 50))

# Neo Continent: one room each
_add("NeoFlyingClub", ("glow", (16, 16, 192, 32), 16, 40))                                   # the long window
_add("NeoBugClub", ("glow", (160, 32, 32, 32), 13, 45), ("glow", (48, 96, 32, 32), 14, 45),
     ("glow", (128, 128, 32, 32), 12, 45))                                                    # the pools
_add("NeoColorlessClub", ("glow", (32, 16, 16, 16), 10, 60), ("glow", (176, 16, 16, 16), 11, 60),
     ("glow", (128, 16, 32, 16), 14, 40))                                                     # clocks and the board
_add("NeoGhostClub", ("glow", (80, 0, 32, 32), 9, 90), ("glow", (64, 80, 16, 32), 10, 90),
     ("glow", (112, 80, 16, 32), 11, 90))                                                     # the candle orbs
_add("NeoMetalClub", ("glow", (64, 64, 112, 16), 6, 70), ("glow", (160, 192, 32, 32), 9, 60),
     ("glow", (192, 112, 16, 48), 7, 60))                                                     # panels and computer
_add("NeoIceClub", ("glow", (128, 48, 48, 32), 14, 50), ("glow", (32, 32, 48, 16), 16, 40),
     ("glow", (208, 32, 48, 16), 17, 40))                                                     # the pool, the windows
_add("NeoDarkClub", ("autocycle", (64, 128, 128, 96), 12), ("glow", (32, 16, 16, 16), 10, 60),
     ("glow", (208, 16, 16, 16), 11, 60))                                                     # the dance floor
_add("NeoGroundClub", ("glow", (16, 32, 32, 48), 20, 25), ("glow", (176, 32, 32, 48), 21, 25))

_cache = {"key": None, "parts": []}
_tick = [0]


def _region(bg, rect):
    if rect is None:
        return pygame.Rect(0, 0, bg.get_width(), bg.get_height())
    r = pygame.Rect(rect[0] * S, rect[1] * S, rect[2] * S, rect[3] * S)
    return r.clip(bg.get_rect())


def _recolour(surf, mapping):
    out = surf.copy()
    pa = pygame.PixelArray(out)
    tmp = [(a, b, (1, 2, 3 + i)) for i, (a, b) in enumerate(mapping)]   # through stand-ins, so swaps work
    for a, _, t in tmp:
        pa.replace(a, t)
    for _, b, t in tmp:
        pa.replace(t, b)
    del pa
    return out


def _warm(c):
    r, g, b = c[:3]
    return r >= 180 and b <= 110 and r >= g


def _flame_frames(bg, rect, n=6):
    """Frames of a flickering fire inside rect (picture pixels): built at 1x, shown x4."""
    r = _region(bg, rect)
    small = pygame.transform.scale(bg.subsurface(r), (r.width // S, r.height // S))
    w, h = small.get_size()
    px = [[tuple(small.get_at((x, y)))[:3] for x in range(w)] for y in range(h)]
    edge = [px[0][x] for x in range(w)] + [px[h - 1][x] for x in range(w)] + \
           [px[y][0] for y in range(h)] + [px[y][w - 1] for y in range(h)]
    back = max(set(edge), key=edge.count)
    # a colour that goes on past the rect's sides in the same row is a wall stripe, not fire
    full = pygame.transform.scale(bg, (bg.get_width() // S, bg.get_height() // S)) if "small_bg" not in _cache \
        or _cache["small_bg"][0] is not bg else _cache["small_bg"][1]
    _cache["small_bg"] = (bg, full)
    x0, y0 = r.x // S, r.y // S
    side = {}
    for y in range(h):
        cs = set()
        for xx in (x0 - 1, x0 - 2, x0 + w, x0 + w + 1):
            if 0 <= xx < full.get_width():
                cs.add(tuple(full.get_at((xx, y0 + y)))[:3])
        side[y] = cs
    flame = {(x, y) for y in range(h) for x in range(w)
             if _warm(px[y][x]) and px[y][x] != back and px[y][x] not in side[y]}
    if not flame:
        return None
    pal = sorted({px[y][x] for (x, y) in flame}, key=lambda c: c[0] * 3 + c[1] * 6 + c[2])
    idx = {c: i for i, c in enumerate(pal)}
    frames = []
    for k in range(n):
        f = small.copy()
        for (x, y) in flame:
            ph = (k + x * 2 + (x * 7) % 3) % 4
            d = (0, 1, 0, -1)[ph]
            f.set_at((x, y), pal[max(0, min(len(pal) - 1, idx[px[y][x]] + d))])
        # the tips: the top flame pixel of a column comes and goes, or one more rises above it
        for x in range(w):
            ys = [y for y in range(h) if (x, y) in flame]
            if not ys:
                continue
            top = ys[0]
            ph = (k + x) % 3
            if ph == 0 and top + 1 < h and (x, top + 1) in flame and top > 0:
                f.set_at((x, top), px[top - 1][x])              # the tip drops
            elif ph == 2 and top > 0 and px[top - 1][x] == back:
                f.set_at((x, top - 1), pal[-1])                 # a bright tip licks up
        frames.append(pygame.transform.scale(f, r.size))
    return r, frames


def _back(small):
    w, h = small.get_size()
    edge = [tuple(small.get_at((x, 0)))[:3] for x in range(w)] + [tuple(small.get_at((x, h - 1)))[:3] for x in range(w)] + \
           [tuple(small.get_at((0, y)))[:3] for y in range(h)] + [tuple(small.get_at((w - 1, y)))[:3] for y in range(h)]
    return max(set(edge), key=edge.count)


def _glow_frames(bg, rect, strength):
    """A light, not a lit rectangle (user, 2026-12-16: "change the rectangles to LIGHTS"): a round pool of light
    centred on the lamp, brightest in the middle and fading to nothing at the edge of the ellipse inside the
    rect, so its corners and sides never show. It breathes in and out. Drawn at the map's own pixel size."""
    r = _region(bg, rect)
    small_bg = _cache.get("glow_bg")
    if small_bg is None or small_bg.get_size() != (bg.get_width() // S, bg.get_height() // S):
        small_bg = _cache["glow_bg"] = pygame.transform.scale(bg, (bg.get_width() // S, bg.get_height() // S))
    x0, y0, w, h = r.x // S, r.y // S, r.width // S, r.height // S
    small = small_bg.subsurface((x0, y0, w, h)).copy()
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    rx, ry = max(1.0, w / 2.0), max(1.0, h / 2.0)
    lit = []
    for y in range(h):
        for x in range(w):
            d = (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** 0.5
            if d < 1.0:
                k = (1.0 - d) ** 1.6                      # soft falloff, zero at the rim
                lit.append((x, y, tuple(small.get_at((x, y)))[:3], k))
    frames = []
    for a in (strength // 4, strength // 2, 3 * strength // 4, strength, 3 * strength // 4, strength // 2):
        f = small.copy()
        for (x, y, c, k) in lit:
            aa = min(255, a * 1.6) * k / 255.0
            # warm white light added on top of what is there
            f.set_at((x, y), (min(255, int(c[0] + (255 - c[0]) * aa)), min(255, int(c[1] + (248 - c[1]) * aa)),
                              min(255, int(c[2] + (220 - c[2]) * aa * 0.9))))
        frames.append(pygame.transform.scale(f, r.size))
    return r, frames


def _twinkle_frames(bg, colour, rect, n=4):
    r = _region(bg, rect)
    small = pygame.transform.scale(bg.subsurface(r), (r.width // S, r.height // S))
    w, h = small.get_size()
    colour = tuple(colour)
    spots = [(x, y) for y in range(h) for x in range(w) if tuple(small.get_at((x, y)))[:3] == colour]
    if not spots:
        return None
    frames = []
    for k in range(n):
        f = small.copy()
        for (x, y) in spots:
            if (x * 7 + y * 13 + k * 5) % n == 0:          # one sparkle in n is out each frame
                nb = small.get_at((x - 1 if x else x + 1, y))
                f.set_at((x, y), nb)
        frames.append(pygame.transform.scale(f, r.size))
    return r, frames


def _build(bg, effects):
    parts = []        # (rect on the map, [frames], ticks per frame)
    for e in effects:
        kind = e[0]
        if kind == "wave":
            cols = set(tuple(c) for c in e[1])
            r = _region(bg, e[2])
            T = 16 * S
            patterns = {}
            for ty in range(r.top // T, r.bottom // T):
                for tx in range(r.left // T, r.right // T):
                    tile = bg.subsurface((tx * T, ty * T, T, T))
                    small = pygame.transform.scale(tile, (16, 16))
                    wet = [[tuple(small.get_at((x, y)))[:3] in cols for x in range(16)] for y in range(16)]
                    if sum(map(sum, wet)) < 128:          # mostly not water
                        continue
                    key = pygame.image.tobytes(small, "RGB")
                    if key not in patterns:
                        frames = []
                        for k in range(8):
                            f = small.copy()
                            d = k * 2
                            for y in range(16):
                                for x in range(16):
                                    sx = (x + d) % 16
                                    if wet[y][x] and wet[y][sx]:
                                        f.set_at((x, y), small.get_at((sx, y)))
                            frames.append(pygame.transform.scale(f, (T, T)))
                        patterns[key] = frames
                    parts.append((pygame.Rect(tx * T, ty * T, T, T), patterns[key], WAVE_TICKS, 0))
        elif kind == "chase":          # ("chase", [(a, b)], rect, ticks, band px, "v" or "h")
            r = _region(bg, e[2])
            band = e[4] * S
            n = max(1, (r.height if e[5] == "v" else r.width) // band)
            for i in range(n):
                br = (pygame.Rect(r.left, r.top + i * band, r.width, band) if e[5] == "v"
                      else pygame.Rect(r.left + i * band, r.top, band, r.height)).clip(r)
                base = bg.subsurface(br).copy()
                lit = _recolour(base, [(a, b) for a, b in e[1]] + [(b, a) for a, b in e[1]])
                frames = [lit] + [base] * 3          # one band in four is lit, and the light runs along
                parts.append((br, frames, e[3], i))
        elif kind == "autocycle":
            r = _region(bg, e[1])
            small = pygame.transform.scale(bg.subsurface(r), (r.width // S, r.height // S))
            cs = sorted({tuple(small.get_at((x, y)))[:3] for y in range(small.get_height())
                         for x in range(small.get_width())} , key=lambda c: (c[0], c[1], c[2]))
            cs = [c for c in cs if sum(c) > 300]
            if len(cs) >= 2:
                base = bg.subsurface(r).copy()
                frames = [_recolour(base, [(cs[i], cs[(i + k) % len(cs)]) for i in range(len(cs))])
                          for k in range(len(cs))]
                parts.append((r, frames, e[2], 0))
        elif kind == "glow":
            got = _glow_frames(bg, e[1], e[3] if len(e) > 3 else 70)
            parts.append((got[0], got[1], e[2], 0))
        elif kind == "twinkle":
            got = _twinkle_frames(bg, e[1], e[2])
            if got:
                parts.append((got[0], got[1], e[3], 0))
        elif kind == "flame":
            got = _flame_frames(bg, e[1])
            if got:
                parts.append((got[0], got[1], e[2], 0))
        elif kind in ("cycle", "swap"):
            r = _region(bg, e[2])
            base = bg.subsurface(r).copy()
            frames = []
            if kind == "cycle":
                cs = [tuple(c) for c in e[1]]
                for k in range(len(cs)):
                    frames.append(_recolour(base, [(cs[i], cs[(i + k) % len(cs)]) for i in range(len(cs))]))
            else:
                frames = [base, _recolour(base, [(a, b) for a, b in e[1]] + [(b, a) for a, b in e[1]])]
            parts.append((r, frames, e[3], 0))
    return parts


def draw(surface, current_map, ox, oy):
    """Draw the animated bits of the current map over its picture (ox, oy: where the picture is)."""
    _tick[0] += 1
    name = type(current_map).__name__
    effects = EFFECTS.get(name)
    if not effects:
        return
    bg = current_map.bg_image
    key = (name, id(bg))
    if _cache["key"] != key:
        try:
            _cache["parts"] = _build(bg, effects)
        except Exception as e:        # a bad entry must never stop the game
            print("map_anim:", name, e)
            _cache["parts"] = []
        _cache["key"] = key
    view = surface.get_rect()
    t = _tick[0]
    for r, frames, ticks, phase in _cache["parts"]:
        dst = r.move(ox, oy)
        if dst.colliderect(view):
            surface.blit(frames[(t // ticks - phase) % len(frames)], dst)
