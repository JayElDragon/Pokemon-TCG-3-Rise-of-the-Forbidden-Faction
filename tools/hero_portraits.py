"""The two protagonists' portraits, cut from the TCG2 portrait sheet the user gave (the "Player"
box at its top left: the boy in the red cap, the girl in the blue bandana). Writes
game/assets/duellists/player/boy.png and girl.png (48x48).

    python -I tools/hero_portraits.py "<path to ...Characters (Portraits).png>"
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "game", "assets", "duellists", "player")
BOXES = {"boy": (8, 24, 56, 72), "girl": (58, 24, 106, 72)}


def main(sheet_path):
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.open(sheet_path).convert("RGB")
    for name, box in BOXES.items():
        sheet.crop(box).save(os.path.join(OUT, name + ".png"))
    print("wrote", ", ".join(BOXES))


if __name__ == "__main__":
    main(sys.argv[1])
