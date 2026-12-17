"""Portraits and sprites for the Neo club duellists the original author didn't draw.

Each one starts from a portrait of the GB2 sheet or a sprite of the TCG2 sheet that no one else in
the game uses, and gets its colours changed so the portrait and the sprite are the same person
(hair, cap, hood, dress, skin) and fit the part B script. The GB2 portraits from the GR team get
their GR logo painted over. The source sheets are not changed.

Writes game/assets/duellists/neo/<name>.png (48x48, x4 in the game) and
game/assets/npc sprites/neo/<name>.png (one TCG2-style row of ten frames each).

    python -I tools/neo_npc_art.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "game", "assets")
GB2 = os.path.join(ASSETS, "duellists", "GB2 profiles.png")
TCG2 = os.path.join(ASSETS, "npc sprites", "pokemon tcg2 sprites.png")
OUT_PORTRAITS = os.path.join(ASSETS, "duellists", "neo")
OUT_SPRITES = os.path.join(ASSETS, "npc sprites", "neo")

SKIN = (241, 217, 195)          # TCG2 sprite colours: black outline, skin, one accent, white
YELLOW = (224, 192, 40)
BLUE = (48, 120, 200)
GREEN = (32, 152, 24)
RED = (240, 40, 72)
WHITE = (255, 255, 255)
DARK_SKIN = (176, 112, 64)

# name: (GB2 cell or a 48x48 picture in the repo, [ops]). Ops: ("map", {from: to}) on the whole picture, or
# ("box", (x0, y0, x1, y1), {from: to}) inside a box only, or ("fill", box, colour) (to paint a GR logo over).
NEO_PORTRAITS = {
    "Melonie": ("tools/art/melonie.png", []),     # GB2 (3, 15), GR logo erased by the user
    "Hippie": ((1, 12), []),
    "Florinda Flowers": ("tools/art/florindaflowers.png", []),     # drawn by the user (Gemini)
    "Mayor": ("tools/art/mayor.png", []),     # drawn by the user (Gemini)
    "Tad": ("tools/art/tad.png", []),     # drawn by the user (Gemini)
    "Cassandra": ((1, 24), [("map", {(112, 72, 40): (40, 152, 64)})]),
    "Jowey": ((1, 22), []),
    "Shorts Kid": ("tools/art/shortskid.png", []),     # GB2 (2, 16), GR logo erased by the user
    "Rocket Cosplayer": ("tools/art/rocketcosplayer.png", []),     # drawn by the user (Gemini)
    "Garry": ("tools/art/garry.png", []),     # GB2 (3, 17), GR logo erased by the user
    "Razz Penton": ("tools/art/razzpenton.png", []),     # drawn by the user (Gemini)
    "Baddie Penton": ("tools/art/baddiepenton.png", []),     # drawn by the user (Gemini)
    "Kay": ((2, 23), []),
    "Seemore": ("tools/art/seemore.png", []),     # drawn by the user (Gemini)
    "Daymian": ((1, 23), []),
    "Nastyna": ((0, 13), []),
    "Brendan": ("tools/art/brendan.png", []),     # drawn by the user (Gemini)
    "Com Tardy Fan": ("tools/art/comtardyfan.png", []),     # drawn by the user (Gemini)
    "Craven": ("tools/art/craven.png", []),     # drawn by the user (Gemini)
    "Yusay": ("tools/art/yusay.png", []),     # drawn by the user (Gemini)
    "Midnight": ("tools/art/midnight.png", []),     # drawn by the user (Gemini)
    "RedVelvetBite": ((0, 24), []),
    "Tara Taramie": ("tools/art/tara_taramie.png", []),     # GB2 (1, 18), GR logo erased by the user
}

# name: (TCG2 row, {from: to}) for the ones without a sprite by the author
NEO_SPRITES = {
    "Hippie": (23, {}),
    "Jowey": (11, {BLUE: (248, 176, 0)}),
    "Shorts Kid": (12, {SKIN: DARK_SKIN, GREEN: (24, 72, 24)}),
    "Rocket Cosplayer": (92, {}),
    "Garry": (21, {YELLOW: (208, 96, 32)}),
    "Razz Penton": (47, {RED: (232, 80, 40)}),
    "Kay": (81, {}),
    "Daymian": (72, {YELLOW: (112, 72, 40)}),
    "Nastyna": (63, {}),
    "Brendan": (11, {BLUE: (224, 32, 64)}),
    "Com Tardy Fan": (73, {SKIN: DARK_SKIN, WHITE: (248, 200, 0)}),
    "Craven": (90, {}),
    "Yusay": (30, {}),
    "Midnight": (96, {RED: (88, 32, 128)}),
    "RedVelvetBite": (65, {}),
    "Tara Taramie": (23, {YELLOW: (240, 208, 120)}),
}


def recolour(img, table, box=None):
    px = img.load()
    x0, y0, x1, y1 = box or (0, 0, img.width, img.height)
    for y in range(y0, min(y1, img.height)):
        for x in range(x0, min(x1, img.width)):
            p = px[x, y]
            q = table.get(p[:3])
            if q:
                px[x, y] = q + tuple(p[3:])


def main():
    os.makedirs(OUT_PORTRAITS, exist_ok=True)
    gb2 = Image.open(GB2).convert("RGB")
    for name, (cell, ops) in NEO_PORTRAITS.items():
        if isinstance(cell, str):
            img = Image.open(os.path.join(ROOT, cell)).convert("RGB")
        else:
            cx, cy = cell
            img = gb2.crop((cx * 48, cy * 48, cx * 48 + 48, cy * 48 + 48))
        for op in ops:
            if op[0] == "map":
                recolour(img, op[1])
            elif op[0] == "fill":
                img.paste(op[2], op[1])
            else:
                recolour(img, op[2], op[1])
        img.save(os.path.join(OUT_PORTRAITS, slug(name) + ".png"))
    tcg2 = Image.open(TCG2).convert("RGBA")
    os.makedirs(OUT_SPRITES, exist_ok=True)
    for name, (row, table) in NEO_SPRITES.items():
        strip = tcg2.crop((0, row * 17, tcg2.width, row * 17 + 17))
        recolour(strip, table)
        strip.save(os.path.join(OUT_SPRITES, slug(name) + ".png"))
    print("wrote", len(NEO_PORTRAITS), "portraits and", len(NEO_SPRITES), "sprites")


def slug(name):
    return "".join(c for c in name.lower() if c.isalnum())


if __name__ == "__main__":
    main()
