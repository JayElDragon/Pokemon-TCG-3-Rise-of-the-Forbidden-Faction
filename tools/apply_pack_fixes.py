"""Puts the user's hand-fixed booster packs into the game (user, 2026-12-09).

The user edited the review sheets from tools/shots/sobres_para_revisar (each pack drawn x5 at a
known spot) and sent them back, a little rescaled. For each pack this finds where it sits in the
edited sheet (scale and offset that best match the untouched original), reads one median colour per
sprite pixel, and keeps only the pixels the user really changed (the webp blur moves the rest a
little). It always starts from tools/art/pack_originals.

    python tools/apply_pack_fixes.py            -> game/assets/packs/*.png + a before/after sheet
"""
import glob
import os
import statistics as st

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, "tools", "art", "pack_originals")
SRC = os.path.join(ROOT, "tools", "art", "pack_fixes_src")
DST = os.path.join(ROOT, "game", "assets", "packs")
SHOTS = os.path.join(ROOT, "tools", "shots", "sobres_para_revisar")
S = 5                     # the review sheets drew each sprite pixel as 5x5
TOP = 55
THRESHOLD = 48            # a channel must move this much to count as the user's change


def set_packs():
    src = open(os.path.join(ROOT, "game", "pack_art.py"), encoding="utf-8").read()
    a = src.index("SET_PACKS = {")
    b = src.index("SPRITE_SCALE")
    ns = {}
    exec(src[a:b], ns)
    return ns["SET_PACKS"]


SHEET_SETS = {"01_Base_Set": "base1", "03_Fossil": "base3", "07_Gym_Challenge": "gym2", "08_Neo_Genesis": "neo1",
              "12_Southern_Islands": "si1", "13_Black_Star_Promos": "basep"}


def sample(img, x, y, cell):
    pts = [img.getpixel((min(img.width - 1, int(x + cell * a / 6)), min(img.height - 1, int(y + cell * b / 6))))
           for a in range(2, 5) for b in range(2, 5)]
    return tuple(int(st.median(p[i] for p in pts)) for i in range(3))


def fit(edit, orig, x0, y0, k):
    """Best (scale, ox, oy) in the edited sheet for a sprite drawn at (x0, y0) of the review sheet."""
    opaque = [(x, y) for y in range(0, orig.height, 3) for x in range(0, orig.width, 3) if orig.getpixel((x, y))[3] == 255]
    best = None
    for ds in (-0.02, -0.01, 0, 0.01, 0.02):
        cell = S * k * (1 + ds)
        for dy in range(-12, 13, 2):
            for dx in range(-12, 13, 2):
                ox, oy = x0 * k + dx, y0 * k + dy
                err = 0
                for x, y in opaque:
                    c = edit.getpixel((min(edit.width - 1, max(0, int(ox + (x + .5) * cell))),
                                       min(edit.height - 1, max(0, int(oy + (y + .5) * cell)))))
                    o = orig.getpixel((x, y))
                    err += sum(abs(c[i] - o[i]) for i in range(3))
                if best is None or err < best[0]:
                    best = (err, cell, ox, oy)
    # refine to one pixel
    err0, cell0, ox0, oy0 = best
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ox, oy = ox0 + dx, oy0 + dy
            err = 0
            for x, y in opaque:
                c = edit.getpixel((min(edit.width - 1, max(0, int(ox + (x + .5) * cell0))),
                                   min(edit.height - 1, max(0, int(oy + (y + .5) * cell0)))))
                o = orig.getpixel((x, y))
                err += sum(abs(c[i] - o[i]) for i in range(3))
            if err < best[0]:
                best = (err, cell0, ox, oy)
    return best[1:]


def main():
    packs = set_packs()
    report = []
    for f in sorted(glob.glob(os.path.join(SRC, "*.webp"))):
        sheet = os.path.basename(f)[:-5]
        sid = SHEET_SETS[sheet]
        edit = Image.open(f).convert("RGB")
        k = edit.width / Image.open(os.path.join(SHOTS, sheet + ".png")).width
        x = 30
        for name in sorted(packs[sid].values()):
            orig = Image.open(os.path.join(ORIG, name + ".png")).convert("RGBA")
            cell, ox, oy = fit(edit, orig, x, TOP, k)
            new = orig.copy()
            changed = 0
            for py in range(orig.height):
                for px in range(orig.width):
                    o = orig.getpixel((px, py))
                    if o[3] < 255:
                        continue
                    c = sample(edit, ox + px * cell, oy + py * cell, cell)
                    if max(abs(c[i] - o[i]) for i in range(3)) > THRESHOLD:
                        new.putpixel((px, py), c + (255,))
                        changed += 1
            new.save(os.path.join(DST, name + ".png"))
            report.append((name, changed, orig, new))
            print("%-32s %4d pixels changed" % (name, changed))
            x += orig.width * S + 30
    # before / after sheet
    sc = 4
    w = max(r[2].width for r in report) * sc
    h = max(r[2].height for r in report) * sc
    out = Image.new("RGBA", ((w * 2 + 30) * 3, (h + 20) * ((len(report) + 2) // 3)), (248, 248, 232, 255))
    for i, (_n, _c, o, n) in enumerate(report):
        x, y = (i % 3) * (w * 2 + 30), (i // 3) * (h + 20)
        out.alpha_composite(o.resize((o.width * sc, o.height * sc), Image.NEAREST), (x, y))
        out.alpha_composite(n.resize((n.width * sc, n.height * sc), Image.NEAREST), (x + w + 6, y))
    out.save(os.path.join(ROOT, "tools", "shots", "sobres_antes_despues.png"))


if __name__ == "__main__":
    main()
