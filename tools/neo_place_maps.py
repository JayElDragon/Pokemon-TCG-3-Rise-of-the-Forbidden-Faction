"""Rooms for the Neo Continent's small places that the author didn't draw, made from his own
tiles (16px cells):

    gull pier.png   a beach with a wooden pier out into the sea; sea, sand, palm and beach
                    umbrella come from "water club.png", the pier planks use the colours of its
                    deck chairs.

    python -I tools/neo_place_maps.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "game", "assets", "maps")
T = 16


def cell(img, cx, cy, w=1, h=1):
    return img.crop((cx * T, cy * T, (cx + w) * T, (cy + h) * T))


def planks(left, right):
    """A pier cell: boards across, a dark post line down the pier's outer side."""
    light, mid, dark = (216, 160, 96), (176, 120, 64), (88, 48, 24)
    t = Image.new("RGB", (T, T), light)
    d = ImageDraw.Draw(t)
    for y in range(0, T, 4):
        d.line((0, y + 3, T - 1, y + 3), fill=mid)          # the gap under each board
        d.point((5 if y % 8 else 11, y + 1), fill=mid)      # a knot in the wood
    if left:
        d.line((0, 0, 0, T - 1), fill=dark)
    if right:
        d.line((T - 1, 0, T - 1, T - 1), fill=dark)
    return t


def gull_pier():
    src = Image.open(os.path.join(MAPS, "water club.png")).convert("RGB")
    W, H = 10, 9
    room = Image.new("RGB", (W * T, H * T))
    sea, shore, sand = cell(src, 3, 4), cell(src, 3, 8), cell(src, 6, 11)
    for cy in range(H):
        for cx in range(W):
            room.paste(sea if cy < 4 else shore if cy == 4 else sand, (cx * T, cy * T))
    for cy in range(0, 5):                      # the pier: columns 4-5, out to the top edge
        room.paste(planks(True, False), (4 * T, cy * T))
        room.paste(planks(False, True), (5 * T, cy * T))
    end = ImageDraw.Draw(room)                  # posts at the far end
    for x in (4 * T + 1, 6 * T - 3):
        end.rectangle((x, 0, x + 1, 3), fill=(88, 48, 24))
    room.paste(cell(src, 1, 11, 2, 3), (0, 5 * T))          # palm tree
    room.paste(cell(src, 3, 9, 1, 2), (8 * T, 5 * T))       # umbrella
    room.paste(cell(src, 4, 10), (7 * T, 6 * T))            # deck chair
    room.save(os.path.join(MAPS, "gull pier.png"))
    print("wrote gull pier.png")


if __name__ == "__main__":
    gull_pier()
