"""Hand-tuned New Game Plus decks for the first island's eight Club Masters."""
from collections import Counter

from .cards import CARDS

TIERS = ("hard", "veryhard", "imakooky")

# Each entry is a complete combat core, its dedicated trainer engine, and
# its principal energy. A few slots in each list scale with difficulty.
RECIPES = {
    # Quick Jab and Counter, with Machamp's retaliation against high-HP Basics.
    "Duke": (
        {"base1-7":4, "gym1-11":3, "base1-52":3, "base1-34":2, "base1-8":2,
         "neo1-59":2, "neo3-18":1, "neo2-66":1},
        {"base1-91":4, "neo1-96":2, "base1-84":4, "neo1-93":3, "base1-95":2,
         "gym2-116":2, "base1-76":1, "neo1-97":2, "base1-96":4},
        "base1-97", ("gym2-116", "neo1-100", "base1-76"),
    ),
    # A water rhythm deck whose frontline can pivot to Lightning-resistant
    # Wooper and Quagsire. Rain Dance supports the five heavy Water attackers.
    "Marlow": (
        {"neo1-82":4, "neo1-45":3, "neo4-74":4, "basep-53":1, "neo3-14":1,
         "base5-68":3, "base1-42":1, "base1-2":2},
        {"base1-91":4, "neo1-96":2, "base1-76":2, "base1-77":2, "gym2-116":2,
         "neo1-93":2, "base1-95":3, "neo4-99":1, "base1-84":2},
        "base1-102", ("neo1-93", "base1-76", "neo1-100"),
    ),
    # Magmar gets the first damage; Growlithe and Entei feed the long game.
    "Blaise": (
        {"basep-44":4, "gym1-12":2, "gym2-62":4, "gym2-1":3, "neo3-6":2,
         "neo3-7":1, "neo1-23":1},
        {"base1-91":4, "neo1-96":2, "base1-84":3, "base1-81":2, "neo1-93":3,
         "base1-95":3, "gym2-116":2, "neo1-84":2, "base1-96":4},
        "base1-98", ("neo1-96", "neo1-100", "base1-84"),
    ),
    # Scyther sets up a low-curve lane; Venusaur can shift grass to Venusaur
    # or retreating attackers, and the Swords Dance line can finish early.
    "Rosalind": (
        {"basep-45":3, "base2-10":1, "gym1-13":3, "base1-44":3,
         "base1-30":1, "base1-15":2, "neo1-6":2, "basep-50":1, "neo1-20":1},
        {"base1-91":4, "neo1-96":2, "base1-76":2, "base1-77":2, "gym2-116":2,
         "neo1-93":3, "base1-84":2, "base1-95":2, "neo3-61":2, "base1-96":3},
        "base1-99", ("neo1-96", "base1-76", "neo1-100"),
    ),
    # Zapdos recycles Lightning then trades up. Electabuzz backs it without
    # copying Rolando's Scyther/Tauros roster or his trainer package.
    "Thane": (
        {"gym2-15":3, "base3-15":1, "base1-20":3, "gym1-6":3, "neo3-13":2,
         "base1-58":2, "base3-29":1, "neo1-20":1},
        {"base1-91":4, "neo1-96":3, "base1-84":4, "neo1-93":3, "gym2-116":2,
         "base1-95":2, "neo1-84":2, "neo1-100":2, "base1-96":3},
        "base1-100", ("gym2-116", "base1-95", "neo1-100"),
    ),
    # Sabrina's Abra and Jynx can apply pressure immediately; Mewtwo
    # converts the midgame, and Haunter brings a different tactical line.
    "Cassius": (
        {"gym2-93":4, "gym2-58":2, "gym1-93":2, "gym2-55":1,
         "gym2-14":3, "basep-3":2, "base1-31":3, "neo3-20":1},
        {"base1-91":4, "neo1-96":3, "base1-84":4, "neo1-93":3, "base1-95":2,
         "gym2-116":2, "neo4-99":1, "neo1-100":1, "base1-96":3},
        "base1-101", ("neo1-93", "neo1-100", "gym2-116"),
    ),
    # Rocky retreat routes anchor the line. Rhydon and Rhyhorn resist
    # Lightning; the fossil-themed front line can choose quicker attackers.
    "Old Shale": (
        {"gym2-65":4, "gym1-22":3, "gym1-2":2, "base3-47":3, "base3-37":2,
         "neo1-77":2, "neo3-18":1, "neo1-59":1},
        {"base1-91":4, "neo1-96":2, "base1-84":4, "neo1-93":3, "base1-95":3,
         "gym2-116":2, "neo1-97":2, "base1-96":4},
        "base1-97", ("neo1-96", "neo1-100", "gym2-116"),
    ),
    # Poison and bench pressure are the point, not raw Grass copies. Tech
    # Scyther gives the lab a reliable clean hit when poison is too slow.
    "Dr. Helix": (
        {"gym2-48":4, "gym2-50":2, "gym2-78":3, "gym2-26":2,
         "basep-45":3, "basep-50":1, "neo1-6":2, "gym1-13":1},
        {"base1-91":4, "neo1-96":2, "base1-84":4, "neo1-93":3, "base1-95":2,
         "gym2-116":2, "neo1-100":2, "neo4-99":1, "base1-96":3},
        "base1-99", ("neo1-96", "gym2-116", "neo1-100"),
    ),
}


def signature(name, level):
    """Select the Hard+ Club Master package; let the general engine handle the lower tiers."""
    level = str(level).lower().replace(" ", "").rstrip("?")
    if name not in RECIPES or level not in TIERS:
        return None
    roster, trainers, energy, upgrades = RECIPES[name]
    out = dict(roster)
    out.update(trainers)
    for cid in upgrades[:TIERS.index(level) + 1]:
        card = CARDS[cid]
        if sum(n for k,n in out.items() if CARDS[k].name == card.name) < 4:
            out[cid] = out.get(cid, 0) + 1
    remaining = 60 - sum(out.values())
    if remaining <= 0:
        raise ValueError("invalid New Game Plus master deck: %s" % name)
    out[energy] = remaining
    return out


