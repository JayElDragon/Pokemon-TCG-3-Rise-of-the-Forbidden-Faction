"""Game difficulty, independent of each duellist's personality."""
from collections import Counter
from typing import NamedTuple

from .cards import BY_NAME, CARDS, deck_list


class Profile(NamedTuple):
    horizon: int
    slip: float
    candidates: int
    budget_ms: int
    support: int


PROFILES = {
    "easy": Profile(0, .25, 0, 4, 0),
    "normal": Profile(1, .12, 8, 7, 2),
    "hard": Profile(2, .05, 10, 10, 4),
    "veryhard": Profile(3, .01, 14, 14, 6),
    "imakooky": Profile(5, 0., 18, 18, 8),
}

NAMED_STYLE = {
    "Duke": "aggressive", "Marlow": "combo", "Blaise": "aggressive",
    "Rosalind": "defensive", "Thane": "aggressive", "Cassius": "control",
    "Old Shale": "defensive", "Dr. Helix": "control",
    "Mayor": "strategist", "Stella": "combo", "Garry": "balanced",
    "Manny Penton": "control", "Seemore": "defensive", "Gizelle": "control",
    "Midnight": "control", "J.A.": "aggressive",
    "Scarlet": "aggressive", "Ivy": "control", "Gorman": "defensive", "Silas": "combo",
    "Krona": "aggressive", "Merle": "defensive", "Lucky": "risk", "Maggus": "strategist",
    "Valeria": "strategist", "Celeste": "strategist", "Rolando": "balanced",
    "Imakooky?": "risk", "Jumbo Stevo": "defensive", "Pip": "risk", "Dome Master Pip": "risk",
}

CLUB_STYLE = {"Fire": "aggressive", "Fighting": "aggressive", "Rock": "defensive",
              "Water": "combo", "Grass": "defensive", "Lightning": "aggressive",
              "Psychic": "control", "Science": "control", "Flying": "strategist",
              "Bug": "combo", "Ghost": "control", "Metal": "defensive",
              "Ice": "control", "Dark": "control", "Ground": "aggressive"}

TECH = {
    "balanced": ("Switch", "PlusPower", "Gust of Wind"),
    "strategist": ("Computer Search", "Switch", "Gust of Wind"),
    "aggressive": ("PlusPower", "Gust of Wind", "Switch"),
    "defensive": ("Switch", "Potion", "Defender"),
    "control": ("Energy Removal", "Gust of Wind", "Switch"),
    "combo": ("Computer Search", "Switch", "Energy Retrieval"),
    "risk": ("Gust of Wind", "PlusPower", "Switch"),
}


def personality(name, club, authored_deck):
    if name.startswith("Malinda"):
        return "strategist" if "Teacher" in name else "control"
    if name in NAMED_STYLE:
        return NAMED_STYLE[name]
    if club in CLUB_STYLE:
        return CLUB_STYLE[club]
    if name.startswith("FF ") or "Trooper" in name:
        return "control"
    counts = deck_list(authored_deck)
    if sum(n for i, n in counts.items() if CARDS[i].stage in (1, 2)) >= 7:
        return "combo"
    return "balanced"


def opponent_variant(deck, level, style):
    """Fixed pre-duel variants from the authored NPC list, never from the player's cards.

    Keep all Pokemon, signature cards and special Energy. Reinvest surplus basic
    Energy in draw/search and style-specific tech without replacing off-type resources.
    Normal/Easy never add disruption; the authored list is the Easy baseline.
    """
    profile = PROFILES[level]
    counts = deck_list(deck)
    if not profile.support or sum(counts.values()) != 60:
        return deck
    names = Counter()
    for cid, n in counts.items():
        names[CARDS[cid].name] += n
    energy = [cid for cid in counts if CARDS[cid].kind == "energy" and not CARDS[cid].special]
    if not energy:
        return deck
    normal = [("Bill", 3), ("Switch", 2), ("Potion", 2)]
    tech = TECH.get(style, TECH["balanced"])
    caps = normal if level == "normal" else (
        [("Bill", 4), ("Professor Oak", 1 if level == "hard" else 2),
         (tech[0], 2 if level == "hard" else 3), (tech[1], 2), (tech[2], 2),
         ("Switch", 2), ("Computer Search", 1 if level == "hard" else 2),
         ("Gust of Wind", 2)] + ([("Energy Retrieval", 2), ("PlusPower", 3)] if level == "imakooky" else []))
    # Round-robin, so e.g. four Bills do not use all the slots. Short lists
    # already designed around low Energy, such as Malinda Teacher, are kept.
    left = profile.support
    while left and sum(counts[cid] for cid in energy) > (22 if len(energy) == 1 else 21):
        source = max(energy, key=counts.__getitem__)
        if counts[source] <= 7:
            break
        changed = False
        for name, cap in caps:
            if not left or sum(counts[cid] for cid in energy) <= (22 if len(energy) == 1 else 21):
                break
            cid = BY_NAME.get(name)
            source = max(energy, key=counts.__getitem__)
            if not cid or names[name] >= cap or counts[source] <= 7:
                continue
            names[name] += 1
            counts[cid] = counts.get(cid, 0) + 1
            counts[source] -= 1
            left -= 1
            changed = True
        if not changed:
            break
    return counts
