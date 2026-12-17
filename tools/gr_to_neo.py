"""Team GR rooms of the original GB2 maps as references for Neo Continent: the GR on the floors and rugs
becomes NEO (user, 2026-12-15). Sources in tools/art_sources/gr_fort_maps, results next to them in neo/."""
import os, sys
from collections import Counter
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "art_sources", "gr_fort_maps")
OUT = os.path.join(SRC, "neo")

# file: (search window for the letters, letters' red, how to clear them, outline?)
JOBS = {
    "TCG2_GR_Challenge_Hall_Lobby": ((36, 46, 124, 90), "rug", False),
    "TCG2_GR_Challenge_Hall_Lounge": ((60, 70, 160, 132), "rug", False),
    "TCG2_GR_Castle_Lobby": ((60, 76, 116, 106), "floor", False),
    "TCG_GB2_GR_GR_Psychic_Stronghold_Lobby": ((24, 52, 136, 84), "floor", True),
    "TCG_GB2_GR_GR_Psychic_Stronghold_Lounge": ((56, 76, 172, 126), "floor", True),
}


def is_red(c):
    return c[0] > 150 and c[1] < 60 and c[2] < 60


def glyphs(h):
    """Masks of N, E, O as heavy rounded block letters, h pixels high."""
    w = int(h * 0.82); t = max(2, round(h * 0.24))
    out = {}
    wn = max(w, int(h * 0.95))                 # the N needs room for its slant
    m = Image.new("1", (wn, h)); d = ImageDraw.Draw(m)
    d.rectangle((0, 0, t - 1, h - 1), fill=1); d.rectangle((wn - t, 0, wn - 1, h - 1), fill=1)
    for y in range(h):                         # the slant, t pixels wide, top-left to bottom-right
        x = round((wn - t) * y / max(1, h - 1))
        d.line((x, y, x + t - 1, y), fill=1)
    out["N"] = m
    m = Image.new("1", (w, h)); d = ImageDraw.Draw(m)
    bar = max(2, int(h * 0.26))
    d.rectangle((0, 0, t - 1, h - 1), fill=1); d.rectangle((0, 0, w - 1, bar - 1), fill=1)
    d.rectangle((0, h - bar, w - 1, h - 1), fill=1); d.rectangle((0, (h - bar) // 2, int(w * 0.8), (h + bar) // 2 - 1), fill=1)
    out["E"] = m
    m = Image.new("1", (w, h)); d = ImageDraw.Draw(m)
    r = max(2, h // 3)
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=1)
    d.rounded_rectangle((t, bar, w - 1 - t, h - 1 - bar), max(1, r - t), fill=0)
    out["O"] = m
    return out


def word(text, h, gap):
    g = glyphs(h)
    w = sum(g[c].width for c in text) + gap * (len(text) - 1)
    m = Image.new("1", (w, h)); x = 0
    for c in text:
        m.paste(g[c], (x, 0), g[c]); x += g[c].width + gap
    return m


def best_shifts(px, W, H, box, mask):
    """The floor's repeat: the shifts that copy the floor round the letters best, best first."""
    cands = [(dx, dy) for dx in range(-32, 33, 4) for dy in range(-32, 33, 4) if (dx, dy) != (0, 0)]
    x0, y0, x1, y1 = box
    ring = [(x, y) for y in range(max(0, y0 - 12), min(H, y1 + 12)) for x in range(max(0, x0 - 12), min(W, x1 + 12))
            if not (x0 <= x < x1 and y0 <= y < y1) and (x, y) not in mask]
    score = []
    for dx, dy in cands:
        ok = n = 0
        for (x, y) in ring[::3]:
            X, Y = x + dx, y + dy
            if 0 <= X < W and 0 <= Y < H and (X, Y) not in mask:
                n += 1; ok += px[x, y] == px[X, Y]
        if n > 30:
            score.append((ok / n, dx, dy))
    score.sort(reverse=True)
    return [(dx, dy) for _, dx, dy in score[:6]]


def vote(px, W, H, x, y, mask, shifts, floor=None):
    c = Counter()
    for k in (1, 2, 3, 4):
        for dx, dy in shifts:
            X, Y = x + dx * k, y + dy * k
            if 0 <= X < W and 0 <= Y < H and (X, Y) not in mask and (floor is None or px[X, Y] in floor):
                c[px[X, Y]] += 1
    return c.most_common(1)[0][0] if c else px[x, y]


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def paint(im, m, ox, oy, red, texture):
    """The letters in the game's pixel style: a dark lower-right edge, a light upper-left one, and on a
    floor its own lines and stripes running through them in a darker red."""
    px = im.load(); W, H = im.size
    dark, light = shade(red, 0.62), tuple(min(255, v + 56) for v in red)
    inside = {(x, y) for y in range(m.height) for x in range(m.width) if m.getpixel((x, y))}
    for (x, y) in inside:
        X, Y = ox + x, oy + y
        if not (0 <= X < W and 0 <= Y < H):
            continue
        c = red
        if (x + 1, y) not in inside or (x, y + 1) not in inside:
            c = dark
        elif (x - 1, y) not in inside or (x, y - 1) not in inside:
            c = light
        elif texture is not None and px[X, Y] == texture:
            c = shade(red, 0.8)
        px[X, Y] = c


def convert(name, win, how, outline):
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGB"); W, H = im.size
    px = im.load(); src = im.copy(); sp = src.load()
    x0, y0, x1, y1 = win
    reds = [(x, y) for y in range(y0, y1) for x in range(x0, x1) if is_red(sp[x, y])]
    bx0, by0 = min(p[0] for p in reds), min(p[1] for p in reds)
    bx1, by1 = max(p[0] for p in reds) + 1, max(p[1] for p in reds) + 1
    red = Counter(sp[p] for p in reds).most_common(1)[0][0]
    mask = set(reds)
    if outline:                       # the light rim round each letter goes too
        rim = Counter()
        for (x, y) in reds:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in mask and 0 <= q[0] < W and 0 <= q[1] < H:
                        rim[sp[q]] += 1
        rim_col = rim.most_common(1)[0][0]
        for (x, y) in list(mask):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if 0 <= q[0] < W and 0 <= q[1] < H and sp[q] == rim_col:
                        mask.add(q)
    if how == "rug":
        rug = Counter(sp[x, y] for y in range(by0, by1) for x in range(bx0, bx1) if (x, y) not in mask).most_common(1)[0][0]
        for q in mask:
            px[q] = rug
    else:
        shifts = best_shifts(sp, W, H, (bx0, by0, bx1, by1), mask)
        ring = Counter()
        for (x, y) in mask:                    # the floor right round the letters, nothing further
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    q = (x + dx, y + dy)
                    if q not in mask and 0 <= q[0] < W and 0 <= q[1] < H:
                        ring[sp[q]] += 1
        floor = {c for c, _ in ring.most_common(3)}
        for q in mask:
            px[q] = vote(sp, W, H, q[0], q[1], mask, shifts, floor)
    # NEO in the letters' place: as tall as they were, centred where they were
    if name.endswith("Psychic_Stronghold_Lobby"):     # G and R stood each side of the carpet
        parts = [("NEO", bx0 - 4, bx0 + 34), ("NEO", bx1 - 34, bx1 + 4)]
        h = 11
    else:
        parts = [("NEO", bx0, bx1)]
        h = int((by1 - by0) * (0.68 if how == "rug" else 0.5))   # smaller than GR was: the word is longer
    for text, a, b in parts:
        gap = max(1, h // 8)
        m = word(text, h, gap)
        room = int((b - a) * 0.85)                # some floor shows round the word
        if m.width > room:
            h2 = int(h * room / m.width)
            m = word(text, h2, max(1, h2 // 8))
        ox, oy = a + (b - a - m.width) // 2, by0 + (by1 - by0 - m.height) // 2
        if outline:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    im.paste(rim_col, (ox + dx, oy + dy), m)
        ring2 = Counter(im.getpixel((x, y)) for y in range(max(0, oy), min(H, oy + m.height))
                        for x in range(max(0, ox), min(W, ox + m.width)))
        texture = None if how == "rug" else (ring2.most_common(2)[1][0] if len(ring2) > 1 else None)
        paint(im, m, ox, oy, red, texture)
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name.replace("GR_GR_", "GR_") + ".png"))
    return im


if __name__ == "__main__":
    for n, (win, how, ol) in JOBS.items():
        convert(n, win, how, ol); print("done", n)
