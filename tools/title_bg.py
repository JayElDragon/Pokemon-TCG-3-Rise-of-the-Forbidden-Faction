"""Turns the user's title background (reference/user_sprites/title/fondo_gbc_160x144.png, their
pixel-perfect 160x144 version, one picture pixel per screen pixel) into the two layers the
title screen uses:

    game/assets/title/bg_frame.png     160x144: the purple swirls, the dotted border, the ring
                                       with its balls and stars; the sun rays are see-through
    game/assets/title/bg_palette.png   the rays' two colours (and the halo) taken from the picture
    game/assets/title/bg_border.png    a 4x4 tile of darker purple dots, for the screen's sides

The rays are left out on purpose: game/title_screen.py draws them turning behind the frame.
The file holds a few thousand near-identical shades left over from its reduction (254,245,224
next to 254,245,225 ...); each pixel is snapped to the nearest of the picture's real colours.
No pixel moves.

    python tools/title_bg.py
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "reference", "user_sprites", "title", "fondo_gbc_160x144.png")
OUT = os.path.join(ROOT, "game", "assets", "title")
W, H = 160, 144

CREAM = (254, 245, 225)        # the light rays / sky
RAY = (210, 216, 234)          # the blue-grey rays
PALETTE = [CREAM, RAY,
           (201, 188, 224),    # the ring
           (224, 216, 240),    # pale lavender (ring highlights, swirl edges)
           (168, 140, 210),    # mid purple (dots, swirls)
           (112, 73, 149),     # dark purple
           (220, 222, 231),    # the ring's faint tint over a blue ray: counts as ray
           (239, 232, 229)]    # the soft edge of a cream ray: counts as ray
SEE_THROUGH = {CREAM, RAY, (220, 222, 231), (239, 232, 229)}


def main():
    src = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
    sh, sw = src.shape[:2]
    pal = np.array(PALETTE)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    flat = Image.new("RGB", (W, H))
    for y in range(H):
        for x in range(W):
            p = src[y * sh // H, x * sw // W]
            col = tuple(int(v) for v in pal[np.argmin(((pal - p) ** 2).sum(1))])
            flat.putpixel((x, y), col)
            if col not in SEE_THROUGH:
                frame.putpixel((x, y), col + (255,))
    # tidy: lone pixels inside the ring are leftovers of the picture's soft edges, not art
    cx, cy = W / 2, H / 2
    alpha = frame.load()
    for y in range(H):
        for x in range(W):
            if not alpha[x, y][3] or (x - cx) ** 2 + (y - cy) ** 2 > 44 ** 2:
                continue
            near = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if 0 <= x + dx < W and 0 <= y + dy < H and alpha[x + dx, y + dy][3])
            if near < 2:
                frame.putpixel((x, y), (0, 0, 0, 0))
    frame.save(os.path.join(OUT, "bg_frame.png"))
    flat.save(os.path.join(ROOT, "reference", "user_sprites", "title", "fondo_gbc_160x144_snapped.png"))
    # the border for wide and tall screens: the frame's own purple dots, as a 4x4 tile
    border = Image.new("RGBA", (4, 4))
    for y in range(4):
        for x in range(4):
            border.putpixel((x, y), (72, 44, 104, 255) if (x + y) % 2 else (112, 73, 149, 255))
    border.putpixel((1, 1), (72, 44, 104, 255))
    border.putpixel((3, 3), (72, 44, 104, 255))
    border.save(os.path.join(OUT, "bg_border.png"))
    p = Image.new("RGBA", (3, 1))
    for i, col in enumerate((CREAM, RAY, (252, 248, 236))):
        p.putpixel((i, 0), col + (255,))
    p.save(os.path.join(OUT, "bg_palette.png"))
    print("bg_frame.png: %d of %d pixels opaque" % (sum(1 for a in frame.getchannel("A").tobytes() if a), W * H))


if __name__ == "__main__":
    main()
