"""Malinda's school: the FF throne room after the credits, redrawn as a cosy classroom on the same
layout (ff_base.THRONE, 11 x 9 cells of 16 px). The bookshelves, floor boards and walls are cut from
the game's own Ishihara's house; the blackboard, grandfather clock, rug and desks are drawn here in the same palette.

    python tools/school_map.py  -> game/assets/maps/malinda school.png
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "game", "assets", "maps")
OUT = os.path.join(MAPS, "malinda school.png")

FRAME = (88, 64, 40)
INK = (40, 24, 16)
WHITE = (248, 248, 248)
WALL = (248, 208, 152)
WALL_D = (216, 168, 112)
WOOD = (184, 136, 56)
WOOD_D = (104, 80, 16)
WOOD_L = (248, 232, 120)
RUG = (168, 56, 48)
RUG_D = (120, 32, 32)
RUG_L = (232, 184, 112)
BOARD = (40, 88, 64)
BOARD_EDGE = (120, 80, 40)
CHALK = (232, 236, 220)
GOLD = (232, 184, 72)
LEAF = (56, 136, 72)
LEAF_D = (24, 88, 48)
POT = (184, 88, 48)

# the same 3x5 chalk letters as credits_art
FONT = {
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##",
    "D": "##.|#.#|#.#|#.#|##.", "E": "###|#..|##.|#..|###", "F": "###|#..|##.|#..|#..",
    "I": "###|.#.|.#.|.#.|###", "L": "#..|#..|#..|#..|###", "N": "#.#|###|###|#.#|#.#",
    "O": ".#.|#.#|#.#|#.#|.#.", "R": "##.|#.#|##.|#.#|#.#", "S": ".##|#..|.#.|..#|##.",
    "1": ".#.|##.|.#.|.#.|###", ":": "...|.#.|...|.#.|...", " ": "...|...|...|...|...",
}
BOARD_AT = (48, 6, 80, 30)      # must match postgame.BOARD_AT
LINES = ["LESSON 1:", "FORBIDDEN CARDS", "ARE FORBIDDEN"]


def chalk(d, s, x, y):
    for ch in s:
        for yy, row in enumerate(FONT.get(ch, FONT[" "]).split("|")):
            for xx, c in enumerate(row):
                if c == "#":
                    d.point((x + xx, y + yy), CHALK)
        x += 4


def main():
    ish = Image.open(os.path.join(MAPS, "ishiharas house.png")).convert("RGB")
    shelf = ish.crop((48, 8, 64, 40))                   # one bookcase, 16 x 32
    planks = ish.crop((64, 128, 96, 160))               # floor boards, tiles every 32 px
    plant = ish.crop((128, 80, 144, 112))               # a potted plant, 16 x 32
    low = ish.crop((0, 176, 64, 208))                   # the front wall with its white rail

    im = Image.new("RGB", (176, 144), FRAME)
    d = ImageDraw.Draw(im)
    # floor: the room (x 16-160, y 8-112) and the doorway down the middle
    for x in range(16, 160, 32):
        for y in range(8, 144, 32):
            im.paste(planks, (x, y))
    d.rectangle((0, 0, 15, 143), FRAME); d.rectangle((160, 0, 175, 143), FRAME)
    d.rectangle((0, 0, 175, 7), FRAME)
    d.line((15, 8, 15, 111), WHITE); d.line((160, 8, 160, 111), WHITE); d.line((15, 7, 160, 7), WHITE)

    # the back wall: cream, with a skirting board
    d.rectangle((16, 8, 159, 39), WALL)
    d.rectangle((16, 36, 159, 39), WALL_D); d.line((16, 39, 159, 39), WOOD_D)
    for x in (16, 32, 128, 144):                        # bookcases on both sides
        im.paste(shelf, (x, 8))
    # the blackboard, framed in wood, with its lesson and a stick of chalk
    bx, by, bw, bh = BOARD_AT
    d.rectangle((bx, by, bx + bw - 1, by + bh - 1), BOARD_EDGE)
    d.rectangle((bx + 2, by + 2, bx + bw - 3, by + bh - 3), BOARD)
    y = by + (bh - len(LINES) * 7) // 2 + 1
    for line in LINES:
        chalk(d, line, bx + bw // 2 - (len(line) * 4 - 1) // 2, y)
        y += 7
    d.rectangle((bx + bw - 10, by + bh - 4, bx + bw - 5, by + bh - 3), WHITE)

    # cells (3, 2-3) and (7, 2-3) are walls in the layout: a bookcase and a grandfather clock
    im.paste(shelf, (48, 40))
    cx, cy = 113, 40
    d.rectangle((cx, cy, cx + 13, cy + 31), INK)
    d.rectangle((cx + 1, cy + 1, cx + 12, cy + 30), WOOD_D)
    d.rectangle((cx + 2, cy + 2, cx + 11, cy + 29), (136, 88, 40))
    d.ellipse((cx + 2, cy + 2, cx + 11, cy + 11), INK)
    d.ellipse((cx + 3, cy + 3, cx + 10, cy + 10), WHITE)
    d.line((cx + 6, cy + 6, cx + 6, cy + 4), INK); d.line((cx + 6, cy + 6, cx + 8, cy + 7), INK)
    d.rectangle((cx + 4, cy + 14, cx + 9, cy + 27), INK)
    d.rectangle((cx + 5, cy + 15, cx + 8, cy + 26), (72, 48, 24))
    d.line((cx + 6, cy + 15, cx + 6, cy + 22), GOLD); d.ellipse((cx + 5, cy + 21, cx + 8, cy + 24), GOLD)
    d.rectangle((cx, cy + 31, cx + 13, cy + 31), INK)

    # a warm rug under the desks
    rx0, ry0, rx1, ry1 = 36, 60, 139, 106
    d.rectangle((rx0, ry0, rx1, ry1), RUG_D)
    d.rectangle((rx0 + 1, ry0 + 1, rx1 - 1, ry1 - 1), RUG)
    d.rectangle((rx0 + 3, ry0 + 3, rx1 - 3, ry1 - 3), RUG_L)
    d.rectangle((rx0 + 4, ry0 + 4, rx1 - 4, ry1 - 4), RUG)
    for x in range(rx0 + 8, rx1 - 6, 8):                # a row of little diamonds along the border
        for y in (ry0 + 8, ry1 - 8):
            d.polygon([(x, y - 2), (x + 2, y), (x, y + 2), (x - 2, y)], RUG_L)

    # the desks (cells (2,4) (4,4) (6,4) (8,4)), each with an open book, and stools behind them
    for c in (2, 4, 6, 8):
        x, y = c * 16 + 1, 4 * 16 + 4
        d.rectangle((x, y, x + 13, y + 9), INK)
        d.rectangle((x + 1, y + 1, x + 12, y + 4), (200, 144, 80))
        d.line((x + 1, y + 1, x + 12, y + 1), (232, 184, 112))
        d.rectangle((x + 1, y + 5, x + 12, y + 8), (128, 80, 44))
        d.rectangle((x + 1, y + 10, x + 2, y + 12), INK); d.rectangle((x + 11, y + 10, x + 12, y + 12), INK)
        d.rectangle((x + 4, y + 1, x + 9, y + 3), (248, 244, 224)); d.line((x + 7, y + 1, x + 7, y + 3), INK)

    # the front wall (row 7) either side of the doorway, from Ishihara's house
    im.paste(low, (0, 112)); im.paste(low.transpose(Image.FLIP_LEFT_RIGHT), (112, 112))
    d.rectangle((0, 112, 63, 112), FRAME)
    # plants in the two front corners (postgame.PLANTS blocks their cells)
    im.paste(plant, (16, 80), _mask(plant)); im.paste(plant, (144, 80), _mask(plant))
    im.save(OUT)
    print(OUT)


def _mask(piece):
    """Everything but the floor-board colours behind the cut-out piece."""
    m = Image.new("L", piece.size, 255)
    for x in range(piece.width):
        for y in range(piece.height):
            if piece.getpixel((x, y)) in ((248, 232, 120), (184, 136, 56), (104, 80, 16)):
                m.putpixel((x, y), 0)
    return m


if __name__ == "__main__":
    main()
