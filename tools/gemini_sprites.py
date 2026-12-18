"""Walking sprites the user made with Gemini: one strip of 10 frames on flat magenta (about 2816x352,
each pixel of the art a square of roughly 14 px, saved as JPEG). Each one becomes an HD strip like
tools/user_sprites.py writes: frames 64 px wide at screen size (4x), 68 px apart, feet at the bottom,
as map_npcs loads with sprite_sheet = ("hd", name).

The art's pixel size is measured from the picture (where the colour changes line up with a grid from
each frame's corner), each grid cell takes its most common colour, the colours are snapped to the strip's own few colours, and
the magenta becomes transparent. Sources are copied to tools/art/gemini_sprites/ the first time.

    python -I tools/gemini_sprites.py
"""
import os
import shutil

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "gemini_sprites")
OUT = os.path.join(ROOT, "game", "assets", "npc sprites", "neo")
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop", "Sprites")

# game strip -> the user's file
SPRITES = {
    "benji_hd": "pupil benjj.jfif",
    "rosa_hd": "pupil rosa.jfif",
    "vanillicci_hd": "king.jfif",
    "rolando_hd": "rolando.jfif",        # this one was in Desktop/sprite malinda maestra
    "jay_hd": "jay.jpg",                 # the user as themself, for the end of the credits (sent in chat)
}
COLOURS = 14
# the art's pixel size where the measurement picks a wrong one (checked by eye against 12-17)
PIXEL = {"jay_hd": 12.0, "benji_hd": 13.0, "vanillicci_hd": 13.0, "rolando_hd": 14.0}


HEIGHTS = {"benji_hd": 72, "vanillicci_hd": 76}

def benji_sheet(path=None):
    """Import Jay's ten-frame PNG without letting the keyed backdrop enter the game."""
    with Image.open(path or os.path.join(SRC, "benji_approved.png")) as source:
        source = source.convert("RGB")
        if source.width * 20 != source.height * 160:
            raise ValueError("Benji source must be a 160x20 grid at uniform scale")
        # Sampling each block's center avoids compression ringing and magenta edge pixels.
        pixels = source.load()
        sample = lambda x,y: pixels[int((x+.5)*source.width/160), int((y+.5)*source.height/20)]
        palette = ((0,0,0), (39,39,39), (255,119,1), (255,200,156),
                   (87,176,57), (61,124,40), (144,80,28))
        strip = Image.new("RGBA", (680,72))
        for pose in range(10):
            frame = Image.new("RGBA", (16,20))
            for y in range(20):
                for x in range(16):
                    rgb = sample(16*pose+x,y)
                    r,g,b = rgb
                    if r>150 and g<115 and b>135:
                        continue
                    clean = min(palette, key=lambda p: sum((a-b)**2 for a,b in zip(rgb,p)))
                    frame.putpixel((x,y),clean+(255,))
            # Only remove one repeated hair/sweater row from the taller poses.
            # Keep the original faces, shoes, and distinct foot motions intact.
            skip = {1:4, 3:7, 4:7, 5:7, 6:14, 8:14}.get(pose)
            top = frame.getbbox()[1]
            rows = [y for y in range(top,20) if y!=skip]
            assert len(rows)==18 and frame.getbbox()[3]==20
            out = Image.new("RGBA",(16,18))
            for dst,y in enumerate(rows):
                out.paste(frame.crop((0,y,16,y+1)),(0,dst))
            strip.paste(out.resize((64,72),Image.Resampling.NEAREST),(4+pose*68,0))
        return strip



def rolando_sheet(path=None):
    """Keep the ten approved poses on Benji's 18-pixel, foot-aligned scale."""
    with Image.open(path or os.path.join(SRC, "rolando_approved.png")) as source:
        im = source.convert("RGB")
    if im.width * 20 != im.height * 160:
        raise ValueError("Rolando source must be a 160x20 grid at uniform scale")
    palette = ((26, 25, 27), (141, 71, 22), (250, 183, 133), (205, 18, 20),
               (130, 15, 17), (33, 46, 78), (233, 235, 235))
    out = Image.new("RGBA", (680, 72))
    for pose in range(10):
        frame = Image.new("RGBA", (16, 20))
        for y in range(20):
            for x in range(16):
                rgb = im.getpixel((int((pose * 16 + x + .5) * im.width / 160),
                                   int((y + .5) * im.height / 20)))
                r, g, b = rgb
                if r > 150 and g < 115 and b > 135:
                    continue
                p = min(palette, key=lambda p: sum((a-b)**2 for a,b in zip(p,rgb)))
                frame.putpixel((x, y), p + (255,))
        # Remove a repeated torso/hair row where needed. Never cut the face or boots.
        skip = {1: 14, 3: 7, 4: 8, 5: 8, 6: 14, 8: 14}.get(pose)
        box = frame.getbbox()
        rows = [y for y in range(box[1], box[3]) if y != skip]
        if len(rows) != 18 or box[3] != 20:
            raise ValueError("Unexpected Rolando silhouette in pose %d" % pose)
        cell = Image.new("RGBA", (16, 18))
        for dst, y in enumerate(rows):
            cell.paste(frame.crop((0, y, 16, y+1)), (0, dst))
        out.paste(cell.resize((64, 72), Image.Resampling.NEAREST), (4 + 68*pose, 0))
    return out



SMALL_APPROVED = {
    "kit_hd": ("kit_approved.png",
               ((26,25,27), (42,40,43), (44,159,50), (36,126,45), (249,183,133),
                (235,213,173), (112,60,26), (216,26,18)),
               {1:5, 3:7, 4:8, 5:8, 6:15, 8:15}),
    "stadiumfan_hd": ("stadiumfan_approved.png",
                      ((25,24,28), (43,41,50), (251,191,9), (255,219,20),
                       (245,181,133), (217,148,100)),
                      {1:17, 3:7, 4:8, 5:8, 6:15, 8:15}),
}


def small_approved_sheet(name, path=None):
    """Import ten keyed 16x20 poses, then align their feet on an 18px canvas."""
    filename, palette, skip_rows = SMALL_APPROVED[name]
    with Image.open(path or os.path.join(SRC, filename)) as source:
        im = source.convert("RGB")
    if im.width * 20 != im.height * 160:
        raise ValueError("Expected a uniformly enlarged 160x20 source")
    frames = []
    for i in range(10):
        cell = Image.new("RGBA", (16,20))
        for y in range(20):
            for x in range(16):
                rgb = im.getpixel((int((i * 16 + x + .5) * im.width / 160),
                                   int((y + .5) * im.height / 20)))
                r,g,b = rgb
                if r > 150 and g < 115 and b > 130:
                    continue
                p = min(palette, key=lambda p: sum((a-b)**2 for a,b in zip(rgb,p)))
                cell.putpixel((x,y),p+(255,))
        frames.append(cell)
    if name == "stadiumfan_hd":
        # The supplied third front pose had the pennant in the opposite hand.
        # Keep the first pose's arm/flag above the waist and preserve the other foot.
        frames[2].paste(frames[0].crop((0,10,16,16)), (0,10))
    out = Image.new("RGBA", (680,72))
    for i, frame in enumerate(frames):
        bbox = frame.getbbox()
        rows = [y for y in range(bbox[1], bbox[3]) if y != skip_rows.get(i)]
        if len(rows) != 18 or bbox[3] != 20:
            raise ValueError("Unexpected silhouette in %s frame %d" % (name,i))
        cell = Image.new("RGBA", (16,18))
        for d,y in enumerate(rows):
            cell.paste(frame.crop((0,y,16,y+1)), (0,d))
        out.paste(cell.resize((64,72),Image.Resampling.NEAREST), (4+i*68,0))
    return out


def polish_classroom(strip, name):
    """Keep all ten poses, the same tile-sized canvas and a shared foot baseline."""
    if name == "benji_hd":
        return benji_sheet()
    h = HEIGHTS[name]
    result = Image.new("RGBA", (680, h))
    for pose in range(10):
        x = pose * 68 + 4
        frame = strip.crop((x, 0, x + 64, strip.height))
        art = frame.crop(frame.getbbox())
        k = h / strip.height
        w, rows = (max(1, round(v * k / 4)) for v in art.size)
        art = art.resize((w, rows), Image.Resampling.NEAREST)
        art = art.crop((0, 0, w, art.getbbox()[3]))
        cell = Image.new("RGBA", (16, h // 4))
        # Some centered cells start on a half pixel in the original strip.
        # Use whole logical pixels in every pose so the edges never shimmer.
        cell.paste(art, ((16 - w) // 2, cell.height - art.height))
        _retouch(cell, name, pose)
        result.paste(cell.resize((64, h), Image.Resampling.NEAREST), (x, 0))
    return result

INK = (14, 5, 7, 255)
HAIR = (211, 149, 83, 255)
SKIN = (252, 204, 163, 255)
GOLD = (244, 207, 119, 255)
GOLD_SHADE = (194, 150, 122, 255)

def _retouch(cell, name, pose):
    px = cell.load()
    # Collapse near-identical source colors where JPEG sampling made checkerboard flecks.
    for y in range(cell.height):
        for x in range(cell.width):
            r,g,b,a = px[x,y]
            if not a:
                continue
            if max(r,g,b) < 20:
                px[x,y] = INK
            elif name == "benji_hd":
                if (r,g,b) in ((214,146,89),(170,156,90)) or ((r,g,b)==(165,183,120) and y<7):
                    px[x,y] = HAIR
            elif (r,g,b) in ((251,242,207),(251,241,204),(250,239,205)):
                px[x,y] = (252,243,206,255)
    if name == "vanillicci_hd":
        # Gold prongs and a continuous base read as a crown even at 19 pixels.
        # The side profiles keep the crown facing the same direction as the head.
        if pose < 3:
            x,y = 6, 0 if pose == 1 else 1
            pattern = ("#.#.#", "#G#G#", "#GGG#", ".ggg.")
        elif pose < 6:
            x,y = 4, 0 if pose == 4 else 1
            pattern = ("#.#", "#G#", ".gg")
        elif pose < 8:
            x,y = 8, 1 if pose == 6 else 2
            pattern = ("#.#", "#G#", "gg.")
        else:
            x,y = 5, 1 if pose == 8 else 2
            pattern = ("#.#", "#G#", ".gg")
        colors = {"#": INK, "G": GOLD, "g": GOLD_SHADE}
        for j,row in enumerate(pattern):
            for i,mark in enumerate(row):
                if mark != ".":
                    px[x+i,y+j] = colors[mark]
    # Fill only an isolated transparent pinhole surrounded on four sides.
    holes = []
    for y in range(1,cell.height-1):
        for x in range(1,15):
            if not px[x,y][3]:
                around = [px[x-1,y],px[x+1,y],px[x,y-1],px[x,y+1]]
                if all(p[3] for p in around):
                    holes.append((x,y,max(around,key=around.count)))
    for x,y,color in holes:
        px[x,y] = color


def is_bg(p):
    return p[0] > 170 and p[2] > 170 and p[1] < 110


def diff(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def frame_boxes(im):
    """The 10 frames' boxes round their art (rows/columns with a few non-magenta pixels)."""
    W, H = im.size
    px = im.load()
    boxes = []
    for k in range(10):
        x0, x1 = int(k * W / 10), int((k + 1) * W / 10)
        cols = [x for x in range(x0, x1) if sum(1 for y in range(0, H, 2) if not is_bg(px[x, y])) >= 3]
        rows = [y for y in range(H) if sum(1 for x in range(x0, x1, 2) if not is_bg(px[x, y])) >= 3]
        boxes.append((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1))
    return boxes


def grid(im, boxes):
    """The art's pixel size: the one (13-17.5 px) that lines the colour changes up best with a grid
    starting at each frame's top-left corner."""
    px = im.load()
    edges = []                                          # (distance from the frame's left/top, axis)
    for x0, y0, x1, y1 in boxes:
        for j in range(y0, y1, 3):
            for i in range(x0, x1 - 1):
                if diff(px[i, j], px[i + 1, j]) > 120:
                    edges.append(i + 1 - x0)
        for i in range(x0, x1, 3):
            for j in range(y0, y1 - 1):
                if diff(px[i, j], px[i, j + 1]) > 120:
                    edges.append(j + 1 - y0)
    scores = []
    for c10 in range(130, 176):
        c = c10 / 10
        hit = sum(1 for e in edges if min(e % c, c - e % c) < 2.0)
        scores.append((hit / len(edges), c))
    top = max(scores)[0]
    return max(c for sc, c in scores if sc >= top * 0.97)


def cell_colour(im, x0, y0, c):
    px = im.load()
    W, H = im.size
    ps = [px[x, y] for x in range(int(x0 + c * 0.25), int(x0 + c * 0.75))
          for y in range(int(y0 + c * 0.25), int(y0 + c * 0.75)) if 0 <= x < W and 0 <= y < H]
    if not ps:
        return None
    bg = sum(1 for p in ps if is_bg(p))
    if bg * 2 > len(ps):
        return None
    ps = sorted((p for p in ps if not is_bg(p)), key=sum)
    return ps[len(ps) // 2]


def convert(path, pixel=None):
    im = Image.open(path).convert("RGB")
    boxes = frame_boxes(im)
    c = pixel or grid(im, boxes)
    frames = []
    for x0, y0, x1, y1 in boxes:
        cols, rows = max(1, round((x1 - x0) / c)), max(1, round((y1 - y0) / c))
        cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
        cells = [[cell_colour(im, x0 + i * cw, y0 + j * ch, min(cw, ch)) for i in range(cols)] for j in range(rows)]
        frames.append(cells)
    # snap every frame to the strip's own colours
    allc = [p for f in frames for row in f for p in row if p is not None]
    sample = Image.new("RGB", (len(allc), 1))
    sample.putdata(allc)
    pal = sample.quantize(COLOURS, method=Image.Quantize.MEDIANCUT)
    colours = [tuple(pal.getpalette()[i * 3:i * 3 + 3]) for i in range(COLOURS)]
    snapped = []
    for cells in frames:
        f = Image.new("RGBA", (len(cells[0]), len(cells)), (0, 0, 0, 0))
        for j, row in enumerate(cells):
            for i, p in enumerate(row):
                if p is not None:
                    f.putpixel((i, j), min(colours, key=lambda q: diff(q, p)) + (255,))
        snapped.append(f)
    h = max(f.height for f in snapped)
    out = Image.new("RGBA", (680, h * 4), (0, 0, 0, 0))
    for k, f in enumerate(snapped):
        f = f.resize((f.width * 4, f.height * 4), Image.NEAREST)
        out.paste(f, (k * 68 + 4 + (64 - f.width) // 2, h * 4 - f.height), f)
    name = os.path.basename(path).removesuffix("_src.jpg")
    if name in HEIGHTS:
        out = polish_classroom(out, name)
    return out, c, [f.size for f in snapped]


if __name__ == "__main__":
    os.makedirs(SRC, exist_ok=True)
    for name in SMALL_APPROVED:
        small_approved_sheet(name).save(os.path.join(OUT,name+".png"))
        print("wrote", name, "from approved art")
    for name, f in SPRITES.items():
        if name == "rolando_hd":
            rolando_sheet().save(os.path.join(OUT, name + ".png"))
            print("wrote", name, "from approved art")
            continue
        src = os.path.join(SRC, name + "_src.jpg")
        if not os.path.exists(src):
            shutil.copy(os.path.join(DESKTOP, f), src)
        strip, c, sizes = convert(src, PIXEL.get(name))
        strip.save(os.path.join(OUT, name + ".png"))
        print("wrote", name, "pixel %.1f" % c, sizes)
