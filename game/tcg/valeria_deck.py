"""Valeria's authored Lightning/Darkness lists for the Challenge Cup."""
# Basic attackers and search come first; keep two-color Energy live on each level.
# Rows below follow the order of the matching card IDs above them.
LEVELS = ("easy", "normal", "hard", "veryhard", "imakooky")
POKEMON = (
    "base1-20",  # Electabuzz: Thundershock / Thunderpunch
    "neo2-39",   # Houndour: Bite / Plunder (Darkness, not Fire)
    "neo3-46",   # Murkrow: Call for Family / Flock Attack
    "base2-51",  # Eevee
    "base5-38",  # Dark Jolteon (a Lightning card)
    "neo2-32",   # Umbreon: Quick Attack / Pursuit
    "neo2-13",   # Umbreon: Bite / Feint Attack
    "neo3-24",   # Sneasel: Swipe / Quick Attack
    "neo1-25",   # Sneasel: Fury Swipes / Beat Up
    "gym2-15",   # Rocket's Zapdos: Plasma / Electroburn
)
ENERGY = ("base1-100", "neo1-104", "base5-17", "base1-96")  # Lightning, Darkness, Rainbow, DCE
TRAINERS = (
    "base1-91", "neo1-96", "neo1-87", "gym2-116", "base4-121", "base4-106",
    "base1-95", "base1-94", "base1-81", "neo1-100", "base5-77", "neo4-99",
)  # Bill, Elm, Mary, Master Ball, Poke Ball, Trader, Switch, Potion, Retrieval, Double Gust, Garbage Run, Stadium

ROWS = (
    ((3,3,2,3,1,1,0,2,0,0), (14,4,2,2), (3,1,0,2,4,2,3,2,2,0,2,2)),
    ((3,3,2,3,2,1,0,1,0,0), (13,4,2,3), (4,1,1,3,2,2,3,2,2,1,1,1)),
    ((3,2,2,3,2,1,0,0,1,1), (12,4,3,3), (4,2,2,3,0,2,3,1,2,2,1,1)),
    ((3,2,2,2,1,0,1,0,2,2), (11,4,4,3), (4,2,3,3,0,2,3,0,1,3,1,1)),
    ((3,2,2,2,1,0,1,0,2,3), (11,4,4,3), (4,2,3,3,0,2,2,0,1,3,1,1)),
)


def deck(level):
    p, e, t = ROWS[LEVELS.index(level) if level in LEVELS else 1]
    return {cid: copies for cid, copies in zip(POKEMON + ENERGY + TRAINERS, p + e + t) if copies}

