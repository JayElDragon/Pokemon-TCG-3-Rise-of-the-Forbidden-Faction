"""Build stronger, themed opponent decks for New Game Plus only."""
from collections import Counter
from collections.abc import Mapping

from .cards import CARDS, BASIC_ENERGY, deck_list

LEVELS = ("easy", "normal", "hard", "veryhard", "imakooky")
NEO = {"neo1", "neo2", "neo3", "neo4"}

# The first rows are affordable, efficient basics; the other rows are aimed
# at late turns. Colorless is a fallback, not the default for typed decks.
CORE = {
    "Grass": ("basep-45", "neo4-55", "neo1-6", "neo4-41"),
    "Fire": ("basep-44", "neo1-40", "neo3-6"),
    "Water": ("neo4-74", "neo3-49", "neo3-14"),
    "Lightning": ("gym2-15", "neo1-33", "neo3-13"),
    "Psychic": ("basep-3", "gym2-14", "neo1-58"),
    "Fighting": ("base1-7", "neo1-77", "neo4-42", "neo1-59"),
    "Darkness": ("neo1-25", "neo3-24"),
    "Metal": ("neo1-13", "neo3-23"),
    "Colorless": ("neo1-76", "neo3-26", "neo1-41", "neo4-31"),
}
LEGENDS = {
    "Grass": ("basep-50", "neo3-16"), "Fire": ("neo3-6", "basep-21", "neo3-7"),
    "Water": ("basep-53", "neo3-14", "base3-2"),
    "Lightning": ("neo3-13", "gym2-15", "basep-23"),
    "Psychic": ("basep-3", "gym2-14", "neo3-20"),
    "Colorless": ("neo3-18",),
}
# Conservative picks: real draw, recovery, and tactical Support, not a
# universal set of disruptive Trainers. Add Stadiums that suit the roster.
SUPPORT = {
    "Grass": ("neo1-93", "base1-91", "neo3-61"), "Fire": ("neo1-96", "neo1-93", "neo1-84"),
    "Water": ("neo1-96", "base1-91", "neo3-61"), "Lightning": ("base1-91", "neo1-100", "neo1-84"),
    "Psychic": ("neo1-96", "neo1-86", "neo4-99"), "Fighting": ("base1-91", "neo1-93", "neo1-97"),
    "Darkness": ("neo1-96", "neo1-86", "neo1-84"), "Metal": ("base1-91", "neo1-93", "neo4-99"),
    "Colorless": ("neo1-96", "neo1-93", "neo3-61"),
}


def _basic(cid):
    c = CARDS[cid]
    return c.kind == "pokemon" and c.stage == 0


def _energy_supply(deck):
    out = Counter()
    for k, n in deck.items():
        c = CARDS[k]
        if c.kind == "energy" and c.energyType not in (None, "Colorless"):
            out[c.energyType] += n
    return out


def _attack_score(c, supply):
    scores = []
    for a in c.attacks or ():
        cost = list(a.cost or ())
        req = Counter(x for x in cost if x != "Colorless")
        if any(supply[typ] < max(q, 2) for typ, q in req.items()):
            continue
        if not a.base and not a.text:
            continue
        # Reward an opening attack and real damage. Expensive finishers
        # still contribute but cannot crowd out every cheap opener.
        scores.append(a.base / max(1, len(cost)) + max(0, 3 - len(cost)) * 5)
    return max(scores, default=0)


def select(name, level, spec, encounter=None, *, unlimited_mode=0, profile=None):
    """Upgrade an authored deck without replacing its core or changing duel rules.

    Return card-ID counts. Existing authored Forbidden cards are left to the
    game's normal rules filter; this constructor never introduces any.
    """
    import tcg_decks as rules

    opts = profile if isinstance(profile, Mapping) else {}
    if isinstance(level, str):
        tag = level.lower().replace(" ", "").rstrip("?")
        tier = LEVELS.index(tag) if tag in LEVELS else 1
    else:
        tier = max(0, min(4, level)) if isinstance(level, int) else 1
    source = deck_list(spec)
    if any(not isinstance(n, int) or n < 0 for n in source.values()):
        raise ValueError("invalid authored deck counts")
    deck = {k:n for k,n in source.items() if n > 0}
    if sum(deck.values()) != 60:
        raise ValueError("New Game Plus needs a 60-card authored deck")
    # Small deterministic variation across NPCs, without global RNG or save
    # order dependence. Suitable for cacheable or repeatable battles.
    bias = sum((i+1)*ord(ch) for i,ch in enumerate(str(name or "") + str(encounter or "")))
    supply = _energy_supply(deck)
    themes = Counter()
    for k,n in deck.items():
        c = CARDS[k]
        if c.kind == "pokemon" and c.type in CORE:
            themes[c.type] += n * (3 if c.stage else 2)
    if not themes:
        themes.update({t:n for t,n in supply.items() if t in CORE})
    if not themes:
        themes["Colorless"] = 1
    types = [t for t in opts.get("types", ()) if t in themes] or list(themes)
    types.sort(key=lambda t:(-themes[t], -(supply[t] > 2), t))
    primary = types[0]
    playable_types = [t for t in types if t == "Colorless" or supply[t] >= 2]
    if not playable_types:
        playable_types = ["Colorless"]
    protected = set(opts.get("protected", ()))
    min_basics = 12
    min_energy = 17
    added = set()

    def copies(cid):
        return sum(n for k,n in deck.items() if CARDS[k].name == CARDS[cid].name)

    def room(cid):
        c = CARDS[cid]
        cap = rules.copy_limit(c)
        return c.name not in rules.FORBIDDEN and (cap is None or copies(cid) < cap)

    def add(cid):
        deck[cid] = deck.get(cid, 0) + 1

    def take(cid):
        deck[cid] -= 1
        if not deck[cid]:
            del deck[cid]

    def seed_order(sequence, offset=0):
        seq = list(sequence)
        if len(seq) > 1:
            shift = (bias + offset) % len(seq)
            return seq[shift:] + seq[:shift]
        return seq

    def basic_quality(cid):
        c = CARDS[cid]
        return c.hp / 4 + _attack_score(c, supply) + (5 if c.power else 0)

    # Repair missing prerequisites, if any, without deleting an authored line
    # that actually works. Use the same printed name the evolution rules use.
    def orphan():
        names = {CARDS[k].name for k in deck}
        return next((k for k in deck if CARDS[k].kind == "pokemon"
            and CARDS[k].evolvesFrom and CARDS[k].evolvesFrom not in names), None)

    def abundance(kind):
        return sum(n for k,n in deck.items() if CARDS[k].kind == kind)

    def donor(incoming, allow_evolution=False):
        ic = CARDS[incoming]
        protected_names = protected | {CARDS[k].evolvesFrom for k in deck if CARDS[k].evolvesFrom}
        basic_count = sum(n for k,n in deck.items() if _basic(k))
        trainer_counts = Counter()
        for k,n in deck.items():
            c = CARDS[k]
            if c.kind == "trainer":
                trainer_counts[c.tkind] += n
        evolves = sum(n for k,n in deck.items() if CARDS[k].stage)
        stage_two = sum(n for k,n in deck.items() if CARDS[k].stage == 2)
        # Do not make a stronger name on paper by cutting the cards that
        # actually assemble the deck, or its ways to get out of the Active.
        staples = {"bill": 3, "masterBall": 2, "pokemonTrader": 2 if evolves >= 4 else 1,
                   "pokemonBreeder": min(3, stage_two), "professorElm": 2,
                   "switch": 1, "warpPoint": 1, "plusPower": 2, "goldBerry": 1}
        candidates = []
        for k,n in deck.items():
            c = CARDS[k]
            if k == incoming or k in added or k in protected or c.name in protected_names:
                continue
            if c.kind == "energy":
                # Keep special energy and enough of each established colour.
                if c.special or abundance("energy") <= min_energy or supply[c.energyType] <= 7:
                    continue
                value = 15 if abundance("energy") >= 26 else 37
            elif _basic(k):
                if basic_count <= min_basics and not _basic(incoming):
                    continue
                value = basic_quality(k)
                # Preserve low-cost attackers that put pressure on turn one,
                # especially when adding a three-Energy legendary finisher.
                if any(0 < len(a.cost or ()) <= 1 and a.base >= 20 for a in c.attacks or ()):
                    value += 19
            elif c.kind == "pokemon":
                if not allow_evolution or n <= 1:
                    continue
                value = 68
            elif c.kind == "trainer":
                if abundance("trainer") <= 7 and ic.kind != "trainer":
                    continue
                if trainer_counts[c.tkind] <= staples.get(c.tkind, 0):
                    continue
                if ic.kind == "trainer" and c.set in NEO and c.tkind in (
                    "professorElm","goldBerry","focusBand","doubleGust","stadium"):
                    continue
                value = 33 + (7 if c.tkind in ("bill","stadium","pokemonTrader","plusPower","superEnergyRetrieval") else 0)
            else:
                value = 0
            candidates.append((value, -n, k))
        return min(candidates)[2] if candidates else None

    def replace(old, new):
        if not old or not room(new):
            return False
        if CARDS[old].kind == "energy":
            supply[CARDS[old].energyType] -= 1
        take(old)
        add(new)
        return True

    for _ in range(60):
        missing = orphan()
        if not missing:
            break
        c = CARDS[missing]
        repair = next((k for k,v in CARDS.items() if v.kind == "pokemon"
                       and v.name == c.evolvesFrom and room(k)), None)
        if repair is not None:
            old = donor(repair, True)
            if old and old != missing and replace(old, repair):
                continue
        # Malformed/fictional imported lines only: no prerequisite is
        # available or there is no expendable slot to supply it.
        pool = [k for k in CORE[playable_types[0]] + CORE["Colorless"] if room(k)]
        if not pool or not replace(missing, pool[0]):
            break

    primary_core = seed_order(CORE[playable_types[0]])
    secondary_core = [k for t in playable_types[1:3] for k in seed_order(CORE[t], 1)]
    core = primary_core + secondary_core
    def earliest(k):
        attacks = CARDS[k].attacks or ()
        return min((len(a.cost or ()) for a in attacks if a.base >= 10 and all(
            supply[t] >= q for t,q in Counter(x for x in (a.cost or ()) if x != "Colorless").items())), default=9)

    core.sort(key=lambda k:(CARDS[k].type != playable_types[0], earliest(k), -basic_quality(k)))
    neo = [k for k in core if CARDS[k].set in NEO]
    legends = [k for t in playable_types[:2] for k in seed_order(LEGENDS.get(t, ()), 2)]
    core = list(dict.fromkeys(core + list(CORE["Colorless"])))
    while sum(n for k,n in deck.items() if _basic(k)) < min_basics:
        pick = next((k for k in core if room(k)), None)
        old = donor(pick, True) if pick else None
        if old and _basic(old):
            old = next((k for k,n in sorted(deck.items(),key=lambda kv:-kv[1])
                        if CARDS[k].kind=="trainer" and CARDS[k].name not in protected and k not in protected), None)
        if not pick or not replace(old, pick):
            break

    swaps = opts.get("budget", (5, 7, 9, 11, 13)[tier])
    swaps = max(0, min(20, swaps)) if isinstance(swaps, int) else (5, 7, 9, 11, 13)[tier]
    support = SUPPORT[primary]
    desired = []
    master_ball = rules.BY_NAME["Master Ball"]
    switch = rules.BY_NAME["Switch"]
    neo_options = list(dict.fromkeys(neo + ["neo1-87", "neo1-88", "neo1-93"]))
    desired.append((next((k for k in neo_options if copies(k) < 1), neo_options[0]), 1))
    if legends:
        desired.append((legends[0], 1 if tier < 3 else 2))
    desired.extend(((support[0], min(4, tier + 1)),
                    (support[1], min(4, 1 + tier // 2)), (support[2], 1)))
    if tier == 1:
        # Normal is not merely the Easy list with the same counts.
        reserve = "neo1-87" if support[0] == "neo1-96" else "neo1-96"
        desired.append((reserve, 1))
    # Higher levels lean harder into their existing game plan before
    # broadening the roster with a different supporting Trainer.
    if tier >= 2:
        extra = "neo1-87" if support[0] == "neo1-96" else "neo1-96"
        desired.extend((("base1-91", 4), ("neo1-96", 2 if tier == 2 else 3),
                        (master_ball, 2), (switch, 2), (extra, tier - 1)))
    if tier >= 3:
        extras = ("neo1-86", "neo1-93", "neo1-100")
        desired.append((extras[(bias + (tier - 3)) % len(extras)], tier - 2))
    if tier >= 2 and len(legends) > 1:
        desired.append((legends[1], 1))
    desired.extend((k, 1 if tier == 0 else min(3, tier + 1))
                   for k in (core[:2] if tier < 2 else core[:3]))
    for k, want in desired:
        max_theme_legend = 2 if tier < 3 else 3
        while swaps > 0 and copies(k) < want and room(k):
            if k in legends and sum(deck.get(x,0) for x in set(legends)) >= max_theme_legend:
                break
            old = donor(k, tier >= 3)
            if not old:
                break
            if not replace(old, k):
                break
            added.add(k)
            swaps -= 1
    # Double Colorless is a real speed upgrade where the deck can use it;
    # replace excess basic Energy, not a slot the deck needs to set up.
    dce = "base1-96"
    if (tier >= 3 and CARDS[dce].name == "Double Colorless Energy"
            and sum(n for k,n in deck.items() if CARDS[k].kind=="pokemon" and any(
                    (a.cost or ()).count("Colorless") >= 2 for a in CARDS[k].attacks or ())) >= 7):
        while copies(dce) < (2 if tier == 3 else 3) and room(dce):
            fuels = [(n,k) for k,n in deck.items() if CARDS[k].kind=="energy" and not CARDS[k].special
                     and k not in protected and CARDS[k].name not in protected
                     and supply[CARDS[k].energyType] >= 10]
            if not fuels or not replace(max(fuels)[1], dce):
                break
    return deck

