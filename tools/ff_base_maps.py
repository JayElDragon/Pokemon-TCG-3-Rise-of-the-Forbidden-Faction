"""The FF Base rooms that the author didn't draw, made from his own tiles (16px cells):

    ff lounge.png            FF lobby.png with a door cut into the bottom wall (the way in)
    ff mirror room.png       the mirror room: the bottom half is the floor, the top half is the
                             same floor seen through a big mirror, a silver ledge between them
    ff mirror room open.png  the same once the mirror has slid aside: a dark passage up the middle

The throne room is the author's "ex cards lobby.png" as it is.

    python -I tools/ff_base_maps.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "game", "assets", "maps")
T = 16


def cell(img, cx, cy):
    return img.crop((cx * T, cy * T, cx * T + T, cy * T + T))


def tint(tile, colour, amount):
    out = tile.convert("RGB")
    over = Image.new("RGB", out.size, colour)
    return Image.blend(out, over, amount)


def lounge():
    room = Image.open(os.path.join(MAPS, "FF lobby.png")).convert("RGB")
    # the bottom wall is two cells tall (rows 11 and 12); open columns 6 and 7 with the floor
    for cx in (6, 7):
        floor = cell(room, cx, 10)
        for cy in (11, 12):
            room.paste(floor, (cx * T, cy * T))
    d = ImageDraw.Draw(room)
    # door posts: the blue wall edge turned down either side of the gap
    for x in (6 * T - 3, 8 * T):
        d.rectangle((x, 11 * T - 4, x + 2, 13 * T), fill=(24, 72, 168))
    room.save(os.path.join(MAPS, "ff lounge.png"))


def mirror_rooms():
    src = Image.open(os.path.join(MAPS, "ex cards lobby.png")).convert("RGB")
    W, H = 10, 9
    floor = cell(src, 2, 5)
    floor2 = cell(src, 8, 5)
    arch = cell(src, 1, 1)
    arch_low = cell(src, 1, 7)
    arch_low2 = cell(src, 1, 8)
    side = cell(src, 0, 4)
    room = Image.new("RGB", (W * T, H * T))
    for cy in range(H):
        for cx in range(W):
            if cy == 0:
                t = arch
            elif cx in (0, W - 1):
                t = side
            elif cy == H - 1:
                t = arch_low2 if cx not in (4, 5) else floor
            elif 1 <= cy <= 3:
                # the reflected floor: upside down and behind cold glass
                t = tint((floor if (cx + cy) % 2 else floor2).transpose(Image.FLIP_TOP_BOTTOM), (120, 170, 232), 0.38)
            else:
                t = floor if (cx + cy) % 2 else floor2
            room.paste(t, (cx * T, cy * T))
    d = ImageDraw.Draw(room)
    # glints on the glass
    for x0 in (2 * T + 4, 6 * T + 10):
        for k in range(3):
            d.line((x0 + k * 3, 1 * T + 2, x0 + k * 3 + 20, 3 * T + 12), fill=(214, 232, 255) if k == 1 else (168, 200, 240))
    # the silver frame round the glass and the ledge under it (row 4)
    d.rectangle((T - 1, T, (W - 1) * T, T + 1), fill=(232, 236, 248))
    d.rectangle((T - 1, T, T, 4 * T), fill=(232, 236, 248))
    d.rectangle(((W - 1) * T - 1, T, (W - 1) * T, 4 * T), fill=(232, 236, 248))
    d.rectangle((T, 4 * T, (W - 1) * T - 1, 5 * T - 1), fill=(176, 184, 208))
    d.rectangle((T, 4 * T, (W - 1) * T - 1, 4 * T + 3), fill=(240, 244, 255))
    d.rectangle((T, 5 * T - 3, (W - 1) * T - 1, 5 * T - 1), fill=(72, 80, 112))
    for x in range(T + 6, (W - 1) * T, 16):
        d.rectangle((x, 4 * T + 7, x + 3, 4 * T + 9), fill=(112, 120, 152))
    room.save(os.path.join(MAPS, "ff mirror room.png"))

    # open: the middle two columns of glass are gone, a dark passage runs up to the top wall
    open_room = room.copy()
    dark = tint(floor, (8, 8, 24), 0.55)
    for cy in range(0, 5):
        for cx in (4, 5):
            open_room.paste(dark, (cx * T, cy * T))
    d = ImageDraw.Draw(open_room)
    for x in (4 * T - 2, 6 * T):
        d.rectangle((x, 0, x + 1, 5 * T - 1), fill=(232, 236, 248))
    d.rectangle((4 * T, 0, 6 * T - 1, 3), fill=(0, 0, 8))
    open_room.save(os.path.join(MAPS, "ff mirror room open.png"))


if __name__ == "__main__":
    lounge()
    mirror_rooms()
    print("wrote ff lounge.png, ff mirror room.png, ff mirror room open.png")
