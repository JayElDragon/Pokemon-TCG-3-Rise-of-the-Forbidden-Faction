"""Portraits for the nine FF members in the base: the author drew the hooded member in red, yellow,
green and grey (gb3 profile images.png). The script wants each portrait the colour of its cloak,
so the red one is recoloured for the types he didn't draw. Writes game/assets/duellists/ff/<type>.png
(60x60, like the GB3 portraits).

    python -I tools/ff_npc_art.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, "game", "assets", "duellists", "gb3 profile images.png")
OUT = os.path.join(ROOT, "game", "assets", "duellists", "ff")

# the red member's cloak and flame colours
RED = {"main": (219, 26, 62), "hi": (233, 32, 59), "dark": (116, 16, 73), "flame": (231, 101, 73)}

# type: the author's own cell, or a recolour of the red one (main, highlight, dark, flame)
FF = {
    "fire": (1, 0),
    "lightning": (2, 0),
    "grass": (3, 0),
    "normal": (0, 1),
    "water": ((40, 96, 216), (56, 112, 232), (16, 32, 112), (96, 168, 240)),
    "fighting": ((176, 104, 48), (192, 120, 56), (88, 48, 24), (224, 168, 96)),
    "poison": ((144, 48, 184), (160, 64, 200), (64, 16, 96), (200, 128, 224)),
    "flying": ((112, 136, 208), (128, 152, 224), (48, 56, 120), (176, 200, 248)),
    "psychic": ((224, 72, 168), (240, 88, 184), (112, 24, 88), (248, 160, 208)),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.open(SHEET).convert("RGB")
    crop = lambda cx, cy: sheet.crop((cx * 60, cy * 60, cx * 60 + 60, cy * 60 + 60))
    red = crop(1, 0)
    for name, spec in FF.items():
        if isinstance(spec[0], int):
            img = crop(*spec)
        else:
            m = dict(zip((RED["main"], RED["hi"], RED["dark"], RED["flame"]), spec))
            img = red.copy()
            img.putdata([m.get(p, p) for p in red.get_flattened_data()])
        img.save(os.path.join(OUT, name + ".png"))
    print("wrote", len(FF), "FF portraits")


if __name__ == "__main__":
    main()
