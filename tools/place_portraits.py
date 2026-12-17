"""Portraits for Part B's people outside the clubs: the user's Gemini pictures (1024 px on a 48-cell
grid) turned into 48x48 PNGs in game/assets/duellists/neo/, the same way as tools/gm_portraits.py.

The pictures are copied into tools/art/place_portraits/ the first time, so the build doesn't need
the Desktop folder.

    python -I tools/place_portraits.py
"""
import os
from PIL import Image
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gm_portraits import median, convert  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "place_portraits")
OUT = os.path.join(ROOT, "game", "assets", "duellists", "neo")
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop", "nuevos portraits")

# game name -> the user's file
PICTURES = {
    "ned": "fisherman ned.jfif",
    "bea": "sailor bea.jfif",
    "ingrid": "scholar ingrid.jfif",
    "greeter": "greeter.jfif",
    "stadiumfan": "stadium fan.jfif",
    "traveller": "traveller.jfif",
    "nadia": "nadia.jfif",
    "clubguide": "club guide.jfif",
    # the airport travellers had none (user, 2026-12-09: every duellist shows a portrait); two spares
    "juno": "nuevo 1.jfif",        # yellow cap: her Gym Heroes deck is mostly Electric
    "cyrus": "nuevo 32.jfif",      # red hair: Blaine's Fire cards
    # the user's redraws, 2026-12-09: Celeste had Stella's face, Gorman Imakooky?'s, J.A. Kit's
    "celeste": "Celeste.jfif",     # blue hair, like her walking sprite
    "gorman": "gorman.jfif",
    "ja": "j.a",
    "malinda_teacher": "Malinda Teacher.jfif",   # post-game portrait; its source was replaced by the user's newer drawing
    # Malinda keeps her own portrait when she talks; in a duel she shows these (user, 2026-12-09)
    "malinda": "malinda.jfif",                  # her own portrait, redrawn by the user: replaces the old one
    "malinda_dome": "Malinda 1.jfif",           # the Dome, with the stolen ex cards
    "malinda_throne": "Malinda 2.jfif",         # the FF base, on her throne
    # Malinda's pupils in the post-game class (user, 2026-12-09)
    "benji": "pupil benji 2.jfif",
    "rosa": "pupil rosa.jfif",
    "timmy": "pupil timmy.jfif",
    "vanillicci": "king.jfif",
    "rolando": "rolando.jfif",                  # the rival, in the ending
    "jay": "Jay.jfif",                          # the user, who finished the game, at the end of the credits:
    "jay_talk": "jay 2.jfif",                   # four faces for the lines of their message
    "jay_wink": "jay 3.jfif",
    "jay_laugh": "jay 4.jfif",
    "jay_doubt": "jay 5.jfif",                  # unsure, for the line about Imakooky?
    # sent in the chat 2026-12-16 (kept in tools/art/place_portraits): shown exactly as given
    "kit": "kit.jpg",
    "tammy": "tammy.jpg",
}

# drawings with thin dark lines (thinner than one portrait pixel) that the plain conversion loses:
# Rosa's notebook lines
KEEP_DARK = set()
# drawings the user wants exactly as given: not converted, only brought to the 192x192 the
# portrait has on screen (nearest neighbour: no blur, no colour changes)
AS_GIVEN = {"rosa", "kit", "tammy"}


def keep_dark(src, out):
    """Any portrait pixel whose square in the drawing is at least 30% dark ink (never two added rows stacked, so the lines stay lines) becomes ink."""
    img = Image.open(src).convert("RGB")
    p = img.width / out.width
    px = out.load()
    added = set()
    for y in range(out.height):
        for x in range(out.width):
            block = img.crop((int(x * p), int(y * p), int((x + 1) * p), int((y + 1) * p)))
            dark = [c for c in block.get_flattened_data() if sum(c) < 3 * 70]
            if len(dark) >= 0.3 * block.width * block.height and sum(px[x, y]) >= 3 * 70                     and (x, y - 1) not in added:
                dark.sort(key=sum)
                px[x, y] = dark[len(dark) // 2]
                added.add((x, y))
    return out


def as_given(src, size=192):
    """The drawing at screen size: each screen pixel takes the colour most of its square of the
    drawing has (a colour from the drawing itself, so nothing is blurred or recoloured, and lines
    thinner than the old 48x48 grid survive)."""
    img = Image.open(src).convert("RGB")
    p = img.width / size
    out = Image.new("RGB", (size, size))
    px = out.load()
    for y in range(size):
        for x in range(size):
            block = img.crop((int(x * p), int(y * p), int((x + 1) * p), int((y + 1) * p)))
            px[x, y] = median(block)
    return out


if __name__ == "__main__":
    os.makedirs(SRC, exist_ok=True)
    for name, f in PICTURES.items():
        src = os.path.join(SRC, name + "_src.jpg")
        desk = os.path.join(DESKTOP, f)
        if not os.path.exists(src) or (os.path.exists(desk) and os.path.getmtime(desk) > os.path.getmtime(src)):
            shutil.copy(desk, src)          # a newer drawing on the Desktop replaces the copy
        if name in AS_GIVEN:
            as_given(src).save(os.path.join(OUT, name + ".png"))
            print("wrote", name, "as given")
            continue
        out = convert(src)
        if name in KEEP_DARK:
            out = keep_dark(src, out)
        out.save(os.path.join(OUT, name + ".png"))
        print("wrote", name)
