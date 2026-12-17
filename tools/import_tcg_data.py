"""Import the classic-era card data, decks, log strings and card images from
Pokemon TCG Academy (MIT, Fatih Kadir Akin) into the GB3 game.

    python tools/import_tcg_data.py

Writes game/tcg/data/{cards,decks,strings}.json and game/assets/cards/<set>/<n>.jpg.
"""
import json
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAME = os.path.join(ROOT, "game")
SRC = os.path.expanduser(r"~/Desktop/proximos ports/pokemon tcg/pokemon-tcg-main/public")
# The Legacy port has every card image downloaded already.
IMG_SRC = os.path.expanduser(r"~/Documents/Codex/2026-11-24/met/work/pokemon-tcg-android/public")

CLASSIC_SETS = ("base1", "base2", "base3", "base4", "base5", "gym1", "gym2")


def load_decks():
    root = os.path.join(SRC, "data", "decks")
    index = json.load(open(os.path.join(root, "index.json"), encoding="utf8"))
    cards, decks = {}, {}
    for key in index["decks"]:
        d = json.load(open(os.path.join(root, key, "cards.json"), encoding="utf8"))
        if d.get("format", "classic") != "classic":
            continue
        lst = {}
        for c in d["cards"]:
            c = dict(c)
            lst[c["id"]] = c.pop("count")
            cards.setdefault(c["id"], c)
        decks[key] = {"name": d["name"], "group": d.get("group"), "types": d.get("types"), "list": lst}
    return cards, decks


def js_strings(path):
    """Parse the STRINGS object of an i18n/*.js file into a dict."""
    text = open(path, encoding="utf8").read()
    start = text.index("export const STRINGS = {")
    end = text.index("\n};", start)
    body = text[start + len("export const STRINGS = {"):end]
    lit = r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`(?:[^`\\]|\\.)*`"
    out = {}
    for m in re.finditer(r"(%s)\s*:\s*(%s)" % (lit, lit), body):
        k, v = (unquote(m.group(1)), unquote(m.group(2)))
        out[k] = v
    return out


def unquote(s):
    q = s[0]
    s = s[1:-1]
    s = s.replace("\\" + q, q).replace("\\n", "\n").replace("\\\\", "\\")
    return s


def convert_images(cards):
    done = 0
    for c in cards.values():
        rel = c["img"]  # img/cards/base1/4.webp
        src = os.path.join(IMG_SRC, rel)
        set_, n = rel.split("/")[2], os.path.splitext(rel.split("/")[3])[0]
        dst = os.path.join(GAME, "assets", "cards", set_, n + ".jpg")
        c["img"] = "assets/cards/%s/%s.jpg" % (set_, n)
        c.pop("imgLarge", None)
        if os.path.exists(dst):
            continue
        if not os.path.exists(src):
            print("missing image", src, file=sys.stderr)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.open(src).convert("RGB").save(dst, quality=88, optimize=True)
        done += 1
    print("converted", done, "images")


def main():
    cards, decks = load_decks()
    cards = {k: v for k, v in cards.items() if v["set"] in CLASSIC_SETS}
    for d in decks.values():
        assert all(k in cards for k in d["list"]), d["name"]
    convert_images(cards)
    out = os.path.join(GAME, "tcg", "data")
    os.makedirs(out, exist_ok=True)
    json.dump(cards, open(os.path.join(out, "cards.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    json.dump(decks, open(os.path.join(out, "decks.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    strings = js_strings(os.path.join(SRC, "i18n", "en.js"))
    json.dump(strings, open(os.path.join(out, "strings.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(len(cards), "cards,", len(decks), "decks,", len(strings), "strings")


if __name__ == "__main__":
    main()
