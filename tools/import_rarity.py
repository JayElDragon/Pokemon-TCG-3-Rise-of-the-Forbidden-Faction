"""Writes game/tcg/data/rarity.json (card id -> common / uncommon / rare) for the per-set
booster packs, from the card catalogue of the Pokemon TCG Legacy Android port (and, for the
Neo sets, Southern Islands and the promos, from reference/pokemon-tcg-data).

    python tools/import_rarity.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "game", "tcg", "data")
SRC = os.path.expanduser(r"~/Documents/Codex/2026-11-24/met/work/pokemon-tcg-android/public/data/tcg-cards.json")

cards = json.load(open(os.path.join(OUT, "cards.json"), encoding="utf8"))
catalogue = json.load(open(SRC, encoding="utf8"))
rarity = {c["id"]: c["rarity"] for s in catalogue.values() for c in s}
# sets that catalogue lacks (Neo, Southern Islands, promos): the pokemon-tcg-data files
FULL = os.path.join(os.path.dirname(HERE), "reference", "pokemon-tcg-data")
PLAIN = {"Common": "common", "Uncommon": "uncommon"}
for set_id in ("neo1", "neo2", "neo3", "neo4", "si1", "basep"):
    for c in json.load(open(os.path.join(FULL, set_id + ".json"), encoding="utf8")):
        rarity.setdefault(c["id"], PLAIN.get(c.get("rarity"), "rare"))
out = {k: ("rare" if rarity[k] == "ultra" else rarity[k]) for k in sorted(cards)}
with open(os.path.join(OUT, "rarity.json"), "w", encoding="utf8", newline="\n") as f:
    json.dump(out, f, indent=0, sort_keys=True)
    f.write("\n")
print(len(out), "cards")
