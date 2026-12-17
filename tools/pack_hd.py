"""The user's fixed packs at the size the game shows them (2x the sprite), cut straight from the
image they sent, so the text and lines stay sharp (user, 2026-12-09: "don't blur my images").
pack_art.sprite / set_pack_art load game/assets/packs/hd/<name>.png when it exists.

    python tools/pack_hd.py 07_Gym_Challenge [more sheets...]
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_pack_fixes as A  # noqa: E402

HD = os.path.join(A.DST, "hd")


def main(sheets):
    os.makedirs(HD, exist_ok=True)
    packs = A.set_packs()
    for sheet in sheets:
        sid = A.SHEET_SETS[sheet]
        edit = Image.open(os.path.join(A.SRC, sheet + ".webp")).convert("RGB")
        k = edit.width / Image.open(os.path.join(A.SHOTS, sheet + ".png")).width
        x = 30
        for name in sorted(packs[sid].values()):
            orig = Image.open(os.path.join(A.ORIG, name + ".png")).convert("RGBA")
            cell, ox, oy = A.fit(edit, orig, x, A.TOP, k)
            box = (round(ox), round(oy), round(ox + orig.width * cell), round(oy + orig.height * cell))
            hd = edit.crop(box).resize((orig.width * 2, orig.height * 2), Image.LANCZOS).convert("RGBA")
            alpha = orig.getchannel("A").resize(hd.size, Image.NEAREST)
            hd.putalpha(alpha)
            hd.save(os.path.join(HD, name + ".png"))
            print(name, box, hd.size)
            x += orig.width * A.S + 30


if __name__ == "__main__":
    main(sys.argv[1:])
