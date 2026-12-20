"""Targeted rematch-curve adjustments, called only for New Game+."""
from .cards import EX_CARD

# Hard: soften early damage/curative spikes without changing the Pokemon lines.
_HARD = {
    "Rory": ([["neo1-93",1],["neo1-96",1]],
                    [["base1-94",1],["base1-98",1]]),
    "Old Shale": ([["base1-84",2],["neo1-97",1]],
                    [["base1-95",1],["base1-97",2]]),
}

# Very Hard: improve the payoff of each club's own plan, not a global buff.
# Marlow and Rosalind get more reliable openings; Garry and Gizelle lose
# a redundant evolution line so their main attackers are easier to find.
_VERY_HARD = {
    "Marlow": ([["neo4-74",2],["base1-77",1]],
                    [["base3-10",1],["base5-68",1],["neo1-96",1]]),
    "Rosalind": ([["neo1-20",1],["base1-77",1]],
                    [["gym1-13",1],["neo1-100",1]]),
    "Garry": ([["base1-57",3],["base1-22",2],["base2-8",1]],
                    [["base2-12",1],["base2-3",1],["base2-4",1],["neo3-18",1],["base1-96",1],["neo1-93",1]]),
    "Gizelle": ([["base3-54",3],["base3-32",2]],
                    [["base3-10",2],["basep-48",1],["neo3-14",1],["base1-102",1]]),
}

# Preserve the story Tool. Fighting pressure and Sneasel's bench-dependent
# finisher give the throne duel two ways to win without modifying the shuffle.
_THRONE = {
    "veryhard": {
        "neo1-25": 4, "neo1-24": 2, "base1-7": 4, "gym1-11": 2, "gym2-65": 4,
        "base1-91": 4, "neo1-96": 4, "neo1-93": 3, "neo1-100": 3, "base1-95": 3,
        "base1-84": 3, "gym2-109": 1, "neo1-97": 1, "base1-97": 10, "neo1-104": 4,
        "base5-17": 4,
    },
    "imakooky": {
        "neo1-25": 4, "neo1-24": 2, "base1-7": 4, "gym1-11": 3, "gym2-65": 3, "neo1-20": 1,
        "base1-91": 4, "neo1-96": 4, "neo1-93": 3, "neo1-100": 3, "base1-95": 2,
        "base1-84": 3, "gym2-109": 2, "base1-97": 11, "neo1-104": 4, "base5-17": 3,
    },
}


def club_curve(name, level, deck):
    swaps = (_HARD if level == "hard" else _VERY_HARD if level == "veryhard" else {}).get(name)
    if not swaps:
        return deck
    remove, add = swaps
    if any(deck.get(card, 0) < count for card, count in remove):
        return deck
    out = dict(deck)
    for card, count in remove:
        out[card] -= count
        if not out[card]:
            del out[card]
    for card, count in add:
        out[card] = out.get(card, 0) + count
    return out


def throne_curve(level):
    if level not in _THRONE:
        return None
    out = dict(_THRONE[level])
    out[EX_CARD] = 4
    return out
