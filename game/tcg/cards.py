"""Card and deck data for the duel engine.

The card data (classic sets: Base, Jungle, Fossil, Base Set 2, Team Rocket, Gym Heroes,
Gym Challenge) comes from Pokemon TCG Academy by Fatih Kadir Akin (MIT licence),
imported by tools/import_tcg_data.py.
"""
import json
import os
import re

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

PRIZES = 6
HAND_SIZE = 7
MAX_BENCH = 5
DECK_SIZE = 60

# These specific printings are Jay's gifts, not normal booster or trade stock.
JAY_GIFTS = {
    "base1-74": "jay_four_medal_gift",    # Base Set Item Finder
    "basep-41": "jay_eight_medal_gift",  # promo Lucky Stadium
}


class Obj(dict):
    """A dict whose keys can also be read as attributes (missing ones read as None),
    so the engine reads like the JavaScript it was ported from."""
    __slots__ = ()

    def __getattr__(self, k):
        return self.get(k)

    def __setattr__(self, k, v):
        self[k] = v

    def __delattr__(self, k):
        self.pop(k, None)

    def __hash__(self):
        return id(self)

    def __eq__(self, other):
        return self is other

    def __ne__(self, other):
        return self is not other


def _obj(x):
    if isinstance(x, dict):
        return Obj({k: _obj(v) for k, v in x.items()})
    if isinstance(x, list):
        return [_obj(v) for v in x]
    return x


def _base(damage):
    m = re.match(r"\d+", str(damage or ""))
    return int(m.group(0)) if m else 0


def _prepare(c):
    c = _obj(c)
    if c.kind == "pokemon":
        for a in c.attacks:
            a.base = _base(a.damage)
            a.fx = a.effect or Obj()
        if c.power and c.power.kind:
            c.powerKind = c.power.kind
    if c.kind == "trainer":
        c.tkind = c.trainer
    return c


def _load():
    raw = json.load(open(os.path.join(DATA, "cards.json"), encoding="utf8"))
    cards = {k: _prepare(v) for k, v in raw.items()}
    # common / uncommon / rare, for the per-set booster packs (tools/import_rarity.py)
    rarity = json.load(open(os.path.join(DATA, "rarity.json"), encoding="utf8"))
    for k, c in cards.items():
        c.rarity = rarity.get(k, "common")
    decks = json.load(open(os.path.join(DATA, "decks.json"), encoding="utf8"))
    return cards, decks


CARDS, DECKS = _load()

# The Pokemon-ex card: the original author's own card for the story (game/design notes/plot.txt),
# in no real set. The four Grand Masters' black cards turn into these at the midpoint
# (dome_midpoint.py) and Malinda's four come at the FF Base (ff_base.py).
EX_CARD = "exc-1"
CARDS[EX_CARD] = _prepare({
    "id": EX_CARD, "set": "exc", "name": "Pokémon-ex", "img": "assets/cards/exc/1.png",
    "kind": "trainer", "trainer": "pokemonEx", "tool": True, "rarity": "rare",
    "text": "Attach Pokémon-ex to 1 of your Pokémon that doesn't have a Pokémon Tool attached to it. "
            "That Pokémon becomes a Pokémon-ex: its maximum HP is 20 more, and if its attack does 10 to "
            "50 damage to the Defending Pokémon (after Weakness, Resistance and everything else), it does 10 "
            "more. It can still evolve. When it is Knocked Out, your opponent takes 1 more Prize card.",
})

# Card ids by name, for writing decklists by name.
BY_NAME = {}
for _id, _c in CARDS.items():
    BY_NAME.setdefault(_c.name, _id)

TYPE_COLORS = {
    "Grass": (63, 155, 74), "Fire": (229, 86, 47), "Water": (58, 142, 224),
    "Lightning": (242, 193, 46), "Psychic": (156, 91, 192), "Fighting": (184, 100, 47),
    "Colorless": (189, 184, 170), "Darkness": (59, 74, 90), "Metal": (139, 152, 165),
}

BASIC_ENERGY = {t: BY_NAME[t + " Energy"] for t in ("Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting")}


def card_id(name_or_id):
    if name_or_id in CARDS:
        return name_or_id
    if name_or_id in BY_NAME:
        return BY_NAME[name_or_id]
    raise KeyError("unknown card " + repr(name_or_id))


def deck_list(spec):
    """A deck spec is either a TCG Academy deck key or a dict {card name or id: count}.
    Returns {card id: count}."""
    if isinstance(spec, str):
        return dict(DECKS[spec]["list"])
    out = {}
    for k, n in spec.items():
        cid = card_id(k)
        out[cid] = out.get(cid, 0) + n
    return out


def deck_size(spec):
    return sum(deck_list(spec).values())
