"""Deck progression for the post-credits portion of New Game+."""
from collections import Counter

from .cards import CARDS, EX_CARD, deck_list
from .ng_plus_decks import CORE, LEVELS, SUPPORT

FIRE, WATER, LIGHTNING, FIGHTING = (
    "base1-98", "base1-102", "base1-100", "base1-97"
)
DCE, RAINBOW = "base1-96", "base5-17"
BILL, ELM, GOLD, SWITCH, GUST, MASTER = (
    "base1-91", "neo1-96", "neo1-93", "base1-95", "neo1-100", "gym2-116"
)
NO_REMOVAL, ECOGYM, ENERGY_STADIUM, HEALING = "gym1-103", "neo1-84", "neo4-99", "neo3-61"

# (Pokemon, Trainer engine, extra Energy, main Energy, tier-specific legal tech).
# Encode each color separately. The three Troopers keep their existing Forbidden
# cards under the game's current Unlimited rules; this table adds none.
FEATURED = {
    "malinda_teacher": (
        {"base2-47": 2, "gym1-11": 3, "gym2-15": 4, "base1-20": 4,
         "neo3-13": 2, "gym2-65": 1},
        {EX_CARD: 4, BILL: 4, ELM: 4, GOLD: 3, SWITCH: 3, GUST: 2,
         NO_REMOVAL: 2, "base1-84": 1},
        {FIGHTING: 7, DCE: 3, RAINBOW: 1}, LIGHTNING,
        ((2, "gym2-126"), (3, "base1-84"), (4, GUST)),
    ),
    "rolando_classroom": (
        {"gym2-15": 4, "base1-20": 4, "base2-11": 2, "neo3-13": 3,
         "base2-10": 2, "neo1-76": 1},
        {BILL: 4, ELM: 4, GUST: 3, SWITCH: 3, GOLD: 3, "neo1-86": 1,
         NO_REMOVAL: 2, ENERGY_STADIUM: 1, "base1-81": 1, "base1-84": 2},
        {DCE: 4, RAINBOW: 2}, LIGHTNING,
        ((2, "neo3-13"), (3, "base1-84"), (4, GUST)),
    ),
    "Blue Trooper": (
        {"base3-10": 3, "neo1-82": 4, "neo1-45": 3, "neo4-74": 3,
         "basep-53": 2, "neo3-14": 1, "basep-48": 1},
        {BILL: 4, ELM: 2, GOLD: 2, SWITCH: 2, MASTER: 2, "base1-81": 1, HEALING: 2},
        {DCE: 2}, WATER,
        ((2, "neo4-74"), (3, GOLD), (4, "neo3-14")),
    ),
    "Yellow Trooper": (
        {"base1-20": 4, "gym2-15": 3, "neo3-13": 2, "base1-58": 3,
         "base3-29": 2, "gym1-6": 3},
        {BILL: 4, ELM: 2, GOLD: 2, SWITCH: 2, MASTER: 2, "base1-81": 1, ENERGY_STADIUM: 2},
        {DCE: 2}, LIGHTNING,
        ((2, "neo3-13"), (3, "gym2-15"), (4, GOLD)),
    ),
    "Pink Trooper": (
        {"base3-39": 4, "base3-10": 4, "base1-20": 4, "gym2-15": 2,
         "neo3-18": 2, "neo3-6": 1, "basep-53": 1},
        {BILL: 4, ELM: 3, GUST: 2, GOLD: 2, SWITCH: 3, "base1-81": 2,
         NO_REMOVAL: 2, MASTER: 1},
        {FIRE: 6, WATER: 5, DCE: 2, RAINBOW: 2}, LIGHTNING,
        ((2, GOLD), (3, "neo3-18"), (4, RAINBOW)),
    ),
}


# At the final tier, trade the second Raichu and the spare Colorless Energy
# for a more aggressive run of Rocket's Zapdos / Raikou.
_YELLOW_FINAL = (
    {"base1-20": 4, "gym2-15": 4, "neo3-13": 3, "base1-58": 2,
     "base3-29": 1, "neo1-20": 1, "gym1-6": 3},
    {BILL: 4, ELM: 3, GOLD: 2, SWITCH: 2, MASTER: 2,
     "base1-81": 1, ENERGY_STADIUM: 1, "base1-84": 2},
    {}, LIGHTNING, ((2, "base1-84"), (3, "gym2-126"), (4, GUST)),
)


_LEGENDARY = ("articuno", "zapdos", "moltres", "lugia", "ho-oh",
              "entei", "raikou", "suicune", "celebi", "mewtwo", "mew")
_WEAK_TRAINERS = {"potion", "fullHeal", "defender", "energySearch", "pokedex",
                  "superPotion", "recycle", "gambler"}


def _named(key, tier, source):
    from tcg_decks import FORBIDDEN
    roster, support, extra_energy, main_energy, variations = (
        _YELLOW_FINAL if key == "Yellow Trooper" and tier == 4 else FEATURED[key]
    )
    out = {**roster, **support, **extra_energy}
    if key in ("Blue Trooper", "Yellow Trooper"):
        out.update({cid: n for cid, n in source.items() if CARDS[cid].name in FORBIDDEN})
    for threshold, cid in variations:
        if tier >= threshold:
            out[cid] = out.get(cid, 0) + 1
    if tier == 0:
        out[GOLD] -= 1
    out[main_energy] = 60 - sum(out.values())
    assert out[main_energy] >= 5, (key, tier)
    return out


def _count(deck, name):
    return sum(n for cid, n in deck.items() if CARDS[cid].name == name)


def _tempo(card, supply):
    """Score early attacks a deck actually has the colors to pay for."""
    best = 0
    for attack in card.attacks or ():
        cost = attack.cost or ()
        typed = Counter(t for t in cost if t != "Colorless")
        if any(supply[t] < (3 if t in ("Metal", "Darkness") else 5) or supply[t] < n
               for t, n in typed.items()):
            continue
        best = max(best, attack.base / max(1, len(cost)) + max(0, 3-len(cost))*4
                   + (3 if attack.text else 0))
    return best + (card.hp or 0) / 8


def _rematch(name, tier, source):
    from tcg_decks import FORBIDDEN, copy_limit

    out = dict(source)
    supply = Counter()
    theme = Counter()
    parents = {CARDS[cid].evolvesFrom for cid in out if CARDS[cid].evolvesFrom}
    for cid, n in out.items():
        card = CARDS[cid]
        if card.kind == "energy":
            supply[card.energyType] += n
        elif card.kind == "pokemon" and card.type in CORE:
            theme[card.type] += n
    types = sorted((t for t in theme if t == "Colorless" or supply[t] >= 3),
                   key=lambda t: (-theme[t], t)) or ["Colorless"]
    typ = types[0]
    locked = set()

    def allowed(cid):
        card = CARDS[cid]
        cap = copy_limit(card)
        return card.name not in FORBIDDEN and (cap is None or _count(out, card.name) < cap)

    def swap(old, new):
        if not old or old == new or not allowed(new):
            return False
        out[old] -= 1
        if not out[old]:
            del out[old]
        out[new] = out.get(new, 0) + 1
        locked.add(new)
        if CARDS[old].kind == "energy":
            supply[CARDS[old].energyType] -= 1
        if CARDS[new].kind == "energy":
            supply[CARDS[new].energyType] += 1
        return True

    budget = (2, 3, 4, 5, 6)[tier]
    # Rotate one or two true substitutes into the active lane without removing
    # any evolution parent, signature legendary, or existing forbidden card.
    for _ in range(1 + (tier >= 3)):
        fast = [cid for cid in CORE[typ] if allowed(cid) and cid not in locked]
        weak = [cid for cid in out if CARDS[cid].kind == "pokemon"
                and not CARDS[cid].stage and CARDS[cid].type == typ
                and CARDS[cid].name not in parents and cid not in locked
                and not any(CARDS[cid].name.lower().endswith(s) for s in _LEGENDARY)]
        if fast and weak:
            old = min(weak, key=lambda cid: (_tempo(CARDS[cid], supply), cid))
            new = max(fast, key=lambda cid: (_tempo(CARDS[cid], supply), cid))
            if _tempo(CARDS[new], supply) > _tempo(CARDS[old], supply) + 3:
                if swap(old, new):
                    budget -= 1

    stadium = SUPPORT[typ][2]
    tempo_support = [SWITCH, MASTER, GOLD, GUST, "base1-81"]
    if tier < 2:
        tempo_support.remove(GUST)
    offset = sum(map(ord, name)) % len(tempo_support)
    tempo_support = tempo_support[offset:] + tempo_support[:offset]
    priorities = [(BILL, 3), (ELM, 2), (SWITCH, 2), (stadium, 1)]
    priorities += [(cid, 3 if tier >= 3 else 2) for cid in tempo_support]
    # One slot at a time: don't pull from a working draw engine or from energy
    # for a second color. Gym and support replacements depend on the deck's
    # own cards, not the player's live deck.
    for new, target in priorities:
        if not budget:
            break
        if new in locked or not allowed(new) or _count(out, CARDS[new].name) >= target:
            continue
        donors = [cid for cid in out if cid not in locked and CARDS[cid].tkind in _WEAK_TRAINERS]
        old = max(donors, key=lambda cid: (out[cid], cid), default=None)
        if old is None and sum(supply.values()) > 21:
            old = max((cid for cid in out if CARDS[cid].kind == "energy"
                       and not CARDS[cid].special and supply[CARDS[cid].energyType] >= 13),
                      key=lambda cid: (out[cid], cid), default=None)
        if old is None and not locked:
            # Polished lists with no weak Trainer: vary one of the redundant
            # generic search/utility slots rather than stripping an attacker.
            old = max((cid for cid,n in out.items() if cid not in locked and n >= 2
                       and CARDS[cid].tkind in ("switch", "masterBall", "pokemonTrader",
                                              "energyRetrieval", "warpPoint", "stadium")
                       and cid != new and CARDS[cid].name not in FORBIDDEN),
                      key=lambda cid: (out[cid], cid), default=None)
        if swap(old, new):
            budget -= 1
    return out



def _red_trooper(tier, source):
    # Keep the existing Charizard / Rapidash lines, including its Fire
    # legendary. The leaner tempo package beat a full replacement in testing.
    out = dict(source)
    for cid in ("base1-84", GUST, GOLD)[:1 + (tier >= 2) + (tier >= 3)]:
        if out.get(cid, 0) < 3 and out.get(FIRE, 0) > 14:
            out[FIRE] -= 1
            out[cid] = out.get(cid, 0) + 1
    return out if out != source else _rematch("Red Trooper", tier, source)


def apply(name, level, deck, role=None, encounter=None):
    """Called only for New Game+ after that save's credits have rolled."""
    # Mirror's menu promises an exact deck; the memory trophy is an exact
    # replay of that run's story Mason, not a new opponent for the same test.
    if encounter in ("reflection", "mason_story", "mason_memory"):
        return deck
    tier = LEVELS.index(level) if level in LEVELS else 1
    source = deck_list(deck)
    key = role if role in ("malinda_teacher", "rolando_classroom") else name
    if encounter == "classroom_rival":
        key = "rolando_classroom"
    elif name == "Malinda (Teacher)":
        key = "malinda_teacher"
    if name == "Red Trooper":
        return _red_trooper(tier, source)
    if key in FEATURED:
        return _named(key, tier, source)
    return _rematch(name, tier, source)
