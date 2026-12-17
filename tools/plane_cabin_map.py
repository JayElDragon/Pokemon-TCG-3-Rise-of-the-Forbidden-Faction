"""Builds the plane cabin for the flight to Neo Continent (neo_flight.py):
game/assets/maps/plane cabin.png (day) and plane cabin night.png (the nightmare).

Pieces come from "Pocket RPG Indoors" (itch.io, usable in games and modifiable, credit appreciated;
see game/design notes/credits.md): the corridor wall with its small windows, the floor, a door and
the side-view armchair as the seats. Every colour is swapped for one of the author's airport
palette (airport tcg side.png), so nothing pastel is left.

Layout, 13 x 9 cells of 16 px (neo_flight.CABIN matches it):
    row 0      outside
    rows 1-2   front wall: the door at the left end, windows, the open cockpit at the right end
    row 3      seats (the player's at column 5, Dr. Mason's at 6)
    row 4      aisle
    row 5      seats
    row 6      floor
    rows 7-8   outside

    python tools/plane_cabin_map.py [path to "Pocket RPG Indoors v3).zip"]
"""
import io
import os
import sys
import zipfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "game", "assets", "maps")
ZIP = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    r"~/Downloads/itch packs 2026-12-08/Pocket RPG Indoors v3).zip")
PACK = "Pocket RPG Indoors v2/"
W, H = 13, 9
T = 16

# the airport's own colours
BLACK, NAVY = (0, 0, 0), (0, 0, 48)
DGREY, LGREY, WHITE = (96, 96, 96), (168, 168, 168), (248, 248, 248)
SAND, BLUEG, LBLUE, ORANGE = (200, 184, 136), (128, 168, 184), (192, 224, 232), (248, 128, 0)

OUTLINE, TEAL, BLUE, CYAN, CREAM, BEIGE, PALE, PINK = (
    (54, 50, 94), (95, 163, 171), (117, 151, 213), (128, 223, 223), (255, 254, 230), (255, 229, 186),
    (198, 199, 184), (255, 173, 189))
COMMON = {OUTLINE: BLACK, CREAM: WHITE, BEIGE: SAND, PALE: LGREY}
RECOLOUR = {
    "wall": {**COMMON, TEAL: BLUEG, CYAN: LBLUE},
    "floor": {BLUE: DGREY, CYAN: LGREY},
    "chair": {**COMMON, BLUE: BLUEG, CYAN: LBLUE, TEAL: DGREY},
    "door": {**COMMON, BLUE: LGREY, CYAN: WHITE, PINK: SAND},
}


def recolour(im, table):
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            if (r, g, b) not in table:
                raise SystemExit("no airport colour for %r" % ((r, g, b),))
            px[x, y] = table[(r, g, b)] + (255,)
    return im


def load(zf, name):
    return Image.open(io.BytesIO(zf.read(PACK + name))).convert("RGBA")


def build():
    zf = zipfile.ZipFile(ZIP)
    corridor = load(zf, "Premade Rooms/Corridor horizontal2.png")
    furniture = load(zf, "furniture.png")
    doors = load(zf, "Windows doors and stairs.png")
    wall = recolour(corridor.crop((48, 16, 64, 32)), RECOLOUR["wall"])
    window = recolour(corridor.crop((32, 16, 48, 32)), RECOLOUR["wall"])
    floor = recolour(corridor.crop((16, 64, 32, 80)), RECOLOUR["floor"])
    chair = furniture.crop((576, 128, 592, 160))
    chair = recolour(chair.crop(chair.getbbox()), RECOLOUR["chair"])
    door = recolour(doors.crop((0, 208, 16, 240)), RECOLOUR["door"])
    door = door.crop(door.getbbox())

    day = Image.new("RGBA", (W * T, H * T), BLACK + (255,))
    for x in range(1, W - 1):
        day.alpha_composite(window if x in (3, 5, 7, 9) else wall, (x * T, T))      # windows up top
        day.alpha_composite(wall, (x * T, 2 * T))
        for y in range(3, 7):
            day.alpha_composite(floor, (x * T, y * T))
    # the frame round the cabin, like the corridor's
    for x in range(T - 2, (W - 1) * T + 2):
        for y in (T - 2, T - 1, 7 * T, 7 * T + 1):
            day.putpixel((x, y), BLUEG + (255,))
    for y in range(T - 2, 7 * T + 2):
        for x in (T - 2, T - 1, (W - 1) * T, (W - 1) * T + 1):
            day.putpixel((x, y), BLUEG + (255,))
    # the door at the left end, the open cockpit at the right end (the door's frame, nothing inside)
    day.alpha_composite(door, (T + (T - door.width) // 2, 3 * T - door.height))
    hole = door.copy()
    inner = Image.new("RGBA", (door.width - 4, door.height - 3), BLACK + (255,))
    hole.alpha_composite(inner, (2, 3))
    day.alpha_composite(hole, ((W - 2) * T + (T - door.width) // 2, 3 * T - door.height))
    # seats, bottom-aligned in their cells; the backs rise into the row above
    for y in (3, 5):
        for x in range(2, 11):
            day.alpha_composite(chair, (x * T + (T - chair.width) // 2, (y + 1) * T - chair.height))
    day = day.convert("RGB")
    day.save(os.path.join(OUT, "plane cabin.png"))

    # the nightmare: black windows, everything sunk into the dark
    night = day.copy()
    px = night.load()
    for y in range(night.height):
        for x in range(night.width):
            c = px[x, y]
            if T <= y < 2 * T and c == LBLUE:
                px[x, y] = BLACK
            elif c != BLACK:
                px[x, y] = {WHITE: LGREY, SAND: DGREY, LGREY: DGREY, LBLUE: BLUEG, ORANGE: DGREY}.get(c, NAVY)
    night.save(os.path.join(OUT, "plane cabin night.png"))
    print("wrote plane cabin.png and plane cabin night.png")


if __name__ == "__main__":
    build()
