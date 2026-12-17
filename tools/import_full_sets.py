"""Completes the seven classic sets with the cards the TCG Academy decks didn't have.

Card stats come from the public pokemon-tcg-data files (reference/pokemon-tcg-data/<set>.json,
downloaded from github.com/PokemonTCG/pokemon-tcg-data); the pictures from the Pokemon TCG
Legacy Android port, already on this PC.

A new card is only added when the duel engine can already play all of it: every attack text,
Pokemon Power and trainer must match one the engine has (an attack with the same wording, the
numbers may differ; a trainer of the same name). The rest go to
reference/pokemon-tcg-data/pending.json, the list of effects still to write.

    python tools/import_full_sets.py          then: python tools/import_rarity.py
"""
import json
import os
import re
import sys

from PIL import Image

from effects_extra import ATTACKS as EXTRA_ATTACKS, ENERGY as EXTRA_ENERGY, POWERS as EXTRA_POWERS, TRAINERS as EXTRA_TRAINERS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAME = os.path.join(ROOT, "game")
DATA = os.path.join(GAME, "tcg", "data")
FULL = os.path.join(ROOT, "reference", "pokemon-tcg-data")
IMG_SRC = os.path.expanduser(r"~/Documents/Codex/2026-11-24/met/work/pokemon-tcg-android/public")
SETS = ("base1", "base2", "base3", "base4", "base5", "gym1", "gym2", "neo1", "neo2", "neo3", "neo4", "si1", "basep")
# the Neo sets, Southern Islands and the promos: pictures downloaded from images.pokemontcg.io
NEO_IMG = os.path.join(ROOT, "reference", "download_neo", "img")
CARD_SIZE = (240, 330)
NUM = re.compile(r"\d+")


def template(text, name):
    """The wording of an effect with the card's own name and every number taken out."""
    return NUM.sub("#", text.replace(name, "{self}")).strip()


def renumber(effect, old_text, new_text):
    """The effect of an attack worded like old_text, for one worded like new_text: numbers
    that changed are changed in the effect too. None if it can't be done safely."""
    old, new = NUM.findall(old_text), NUM.findall(new_text)
    if old == new:
        return effect
    if len(old) != len(new):
        return None
    swap = {}
    for o, n in zip(old, new):
        if o != n:
            if swap.get(int(o), int(n)) != int(n):
                return None       # the same number would have to become two different ones
            swap[int(o)] = int(n)

    def walk(v):
        if isinstance(v, bool):
            return v
        if isinstance(v, int):
            return swap.get(v, v)
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v
    return walk(effect)


def named(effect, name):
    """The effect with every "{self}" in its strings made the card's name."""
    if isinstance(effect, str):
        return effect.replace("{self}", name)
    if isinstance(effect, dict):
        return {k: named(v, name) for k, v in effect.items()}
    if isinstance(effect, list):
        return [named(v, name) for v in effect]
    return effect


def main():
    ours = json.load(open(os.path.join(DATA, "cards.json"), encoding="utf8"))
    full = {}
    for s in SETS:
        for c in json.load(open(os.path.join(FULL, s + ".json"), encoding="utf8")):
            full[c["id"]] = c

    attacks, powers, trainers, energies = {}, {}, {}, {}
    for c in ours.values():
        if c["kind"] == "pokemon":
            for a in c["attacks"]:
                if a.get("text"):
                    attacks.setdefault(template(a["text"], c["name"]), (a["text"], a.get("effect")))
            if c.get("power"):
                powers.setdefault(template(c["power"]["text"], c["name"]), c["power"])
        elif c["kind"] == "trainer":
            trainers.setdefault(c["name"], c)
        else:
            energies.setdefault(c["name"], c)

    added, pending = {}, {}
    for cid, c in full.items():
        if cid in ours:
            continue
        set_id, number = cid.split("-")
        out = {"id": cid, "set": set_id, "name": c["name"], "img": "assets/cards/%s/%s.jpg" % (set_id, number)}
        todo = []
        if c["supertype"] == "Energy":
            same = energies.get(c["name"])
            if same is None and c["name"] in EXTRA_ENERGY:
                same = dict(EXTRA_ENERGY[c["name"]], kind="energy")
            if same is None:
                todo.append("energy: " + c["name"])
            else:
                out.update({k: v for k, v in same.items() if k not in ("id", "set", "img")})
        elif c["supertype"] == "Trainer":
            same = trainers.get(c["name"])
            if same is None and c["name"] in EXTRA_TRAINERS:
                same = dict(EXTRA_TRAINERS[c["name"]], kind="trainer", text=" ".join(c.get("rules", [])))
            if same is None:
                todo.append("trainer: %s: %s" % (c["name"], " ".join(c.get("rules", []))))
            else:
                out.update({k: v for k, v in same.items() if k not in ("id", "set", "img")})
        else:
            subtypes = c.get("subtypes", [])
            stage = 2 if "Stage 2" in subtypes else 1 if "Stage 1" in subtypes else 0
            out.update({
                "kind": "pokemon", "stage": stage, "hp": int(c["hp"]), "type": c["types"][0],
                "evolvesFrom": c.get("evolvesFrom", "").replace(" ♂", "♂").replace(" ♀", "♀") if stage else None,
                "weakness": c["weaknesses"][0]["type"] if c.get("weaknesses") else None,
                "resistance": c["resistances"][0]["type"] if c.get("resistances") else None,
                "retreat": c.get("convertedRetreatCost", 0), "attacks": [],
            })
            if "Baby" in subtypes:
                out["baby"] = True
                out["evolvesTo"] = c.get("evolvesTo", [])
            for a in c.get("attacks", []):
                new = {"name": a["name"], "cost": a.get("cost", []), "damage": a.get("damage", "")}
                text = a.get("text", "")
                if text:
                    new["text"] = text
                    extra = EXTRA_ATTACKS.get(text.replace(c["name"], "{self}"))
                    known = attacks.get(template(text, c["name"]))
                    effect = renumber(known[1], known[0], text) if known else None
                    if extra is not None:
                        if extra:
                            new["effect"] = named(extra, c["name"])
                    elif known is None or (known[1] is not None and effect is None):
                        todo.append("attack: %s: %s" % (a["name"], text))
                    elif effect:
                        new["effect"] = effect
                out["attacks"].append(new)
            for ab in c.get("abilities", []):
                known = EXTRA_POWERS.get(ab["text"].replace(c["name"], "{self}")) or powers.get(template(ab["text"], c["name"]))
                if known is None:
                    todo.append("power: %s: %s" % (ab["name"], ab["text"]))
                else:
                    out["power"] = dict(known, name=ab["name"], text=ab["text"])
        if todo:
            pending[cid] = {"name": c["name"], "todo": todo}
        else:
            added[cid] = out

    # pictures, the size of the ones already in the game
    missing_img = 0
    for cid, c in added.items():
        set_id, number = cid.split("-")
        dst = os.path.join(GAME, c["img"])
        if os.path.exists(dst):
            continue
        src = os.path.join(IMG_SRC, "tcg", "cards", "low", set_id, number + ".webp")
        if not os.path.exists(src):
            src = os.path.join(NEO_IMG, set_id, number + ".png")
        if not os.path.exists(src):
            print("missing picture", src, file=sys.stderr)
            missing_img += 1
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.open(src).convert("RGB").resize(CARD_SIZE, Image.LANCZOS).save(dst, quality=88, optimize=True)

    ours.update(added)
    with open(os.path.join(DATA, "cards.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(ours, f, ensure_ascii=False, indent=0)
    with open(os.path.join(FULL, "pending.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(pending, f, ensure_ascii=False, indent=1)
    print("added", len(added), "cards; still to do", len(pending), "; missing pictures", missing_img)


if __name__ == "__main__":
    main()
