"""Draws the jittering stranger (neo_flight.py): an original 16x16 figure in the game's sprite
rule (black, skin and one accent): a long grey coat and a face with nothing on it.
Writes game/assets/npc sprites/neo/stranger.png as a 170x17 strip, the same frame in every slot.

    python tools/stranger_sprite.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOURS = {"K": (0, 0, 0, 255), "S": (240, 216, 192, 255), "A": (136, 136, 144, 255), ".": (0, 0, 0, 0)}
FRONT = [
    "................",
    ".....KKKKKK.....",
    "....KKKKKKKK....",
    "...KKSSSSSSKK...",
    "...KSSSSSSSSK...",
    "...KSSSSSSSSK...",
    "...KSSSSSSSSK...",
    "....KSSSSSSK....",
    ".....KKKKKK.....",
    "....KAAAAAAK....",
    "...KAAAAAAAAK...",
    "...KAKAAAAKAK...",
    "...KSKAAAAKSK...",
    "....KAAAAAAK....",
    "....KAAKKAAK....",
    "....KKK..KKK....",
]


def main():
    strip = Image.new("RGBA", (170, 17), (0, 0, 0, 0))
    frame = Image.new("RGBA", (16, 16))
    for y, row in enumerate(FRONT):
        for x, c in enumerate(row):
            frame.putpixel((x, y), COLOURS[c])
    for i in range(10):
        strip.paste(frame, (i * 17 + 1, 1))
    out = os.path.join(ROOT, "game", "assets", "npc sprites", "neo", "stranger.png")
    strip.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
