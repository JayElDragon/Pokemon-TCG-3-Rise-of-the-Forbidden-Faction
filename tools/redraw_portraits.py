"""Redrawn portraits from the user's Gemini pictures (tools/art/redraw/<slug>_src.*, 1024px on a
48-cell grid), converted the same way as tools/gm_portraits.py and written over the old files
in game/assets/duellists.

    python -I tools/redraw_portraits.py
"""
import glob
import os

import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gm_portraits import convert  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "redraw")
OUT = os.path.join(ROOT, "game", "assets", "duellists")
TARGET = {  # slug: the portrait file the game already loads
    "samuraisin": "samurai.png", "jockpenton": "jack fenton.png", "mannypenton": "danny phantom.png",
    "chopper": "chopper.png", "tyra": "tyra.png", "anthonie": "Anthony.png", "gizelle": "giselle.png",
    "jumbostevo": "jumbo steve.png",
}

if __name__ == "__main__":
    for slug, target in TARGET.items():
        found = glob.glob(os.path.join(SRC, slug + "_src.*"))
        if found:
            convert(found[0]).save(os.path.join(OUT, target))
            print("wrote", target)
