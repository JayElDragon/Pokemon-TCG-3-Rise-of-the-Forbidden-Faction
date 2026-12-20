"""Authored New Game+ boss lists. Call only after the save/ruleset opts into NG+.

These are full lists, not additions to existing lists. Nothing adjusts draws, Energy
attachments, or Prize outcomes. Identity comes from authored encounter tokens or the
exact original deck, so shared display names keep the right list. Mason Trophy memory
replays the same NG+ theme.
"""

from .cards import EX_CARD, deck_list


FIRE, WATER, GRASS = "base1-98", "base1-102", "base1-99"
LIGHTNING, FIGHTING, PSYCHIC = "base1-100", "base1-97", "base1-101"
DCE, RAINBOW = "base1-96", "base5-17"
BILL, ELM, TRADER = "base1-91", "neo1-96", "base4-106"
BREEDER, SWITCH, RETRIEVAL = "base1-76", "base1-95", "base1-81"
GOLD, BAND, GARBAGE = "neo1-93", "neo1-86", "base5-77"
DOUBLE_GUST = "neo1-100"
ENERGY_STADIUM, HEALING_FIELD = "neo4-99", "neo3-61"
NO_REMOVAL_GYM = "gym1-103"

# The original stolen ex Tool is preserved for the two encounters that already use it.
# Named Forbidden Trainers are never introduced here, even for Faction opponents.
BOSSES = {
    # Dome: Rocket's Zapdos leads a Lightning field. Movie Mewtwo turns a discarded
    # Psychic into pressure; Rainbow also lets a full-HP Hitmonchan open cleanly.
    "malinda_dome": {
        "gym2-15": 4, "base1-20": 4, "neo3-13": 2, "basep-3": 2, "gym1-11": 2,
        BILL: 4, ELM: 4, DOUBLE_GUST: 3, SWITCH: 3, GOLD: 3, GARBAGE: 2,
        "gym2-109": 2, NO_REMOVAL_GYM: 1,
        LIGHTNING: 12, PSYCHIC: 4, FIGHTING: 4, RAINBOW: 2, DCE: 2,
    },
    # Throne: Dark/Fighting pressure. Murkrow fills the Bench to feed Sneasel,
    # while Hitmonchan takes early KOs. No Removal Gym protects fragile setups.
    "malinda_final": {
        "neo1-25": 4, "neo3-46": 3, "base1-7": 4, "base2-10": 3,
        EX_CARD: 4, BILL: 4, ELM: 4, GOLD: 3, DOUBLE_GUST: 3, SWITCH: 3,
        NO_REMOVAL_GYM: 3, GARBAGE: 2,
        FIGHTING: 9, "neo1-104": 4, RAINBOW: 4, DCE: 3,
    },
    # Teacher: expose hand/Bench decisions, then keep one healthy attacker ready.
    # Sprout Tower isn't used here because it would turn off the Teacher's own Tauros.
    "malinda_teacher": {
        "base2-47": 3, "gym1-11": 3, "gym2-15": 4, "base1-20": 4, "neo3-13": 2,
        EX_CARD: 4, BILL: 4, ELM: 4, DOUBLE_GUST: 1, SWITCH: 2, "base1-84": 2,
        GOLD: 2, NO_REMOVAL_GYM: 4,
        LIGHTNING: 10, FIGHTING: 7, DCE: 4,
    },
    # Rival #1: two cheap, consistent evolution lines instead of multiple Stage 2s.
    "rolando_first": {
        "neo4-68": 4, "base1-23": 3, "neo4-85": 4, "neo1-32": 3,
        "base3-10": 3, "base3-39": 3,
        BILL: 4, ELM: 3, GOLD: 2, TRADER: 2, SWITCH: 2, ENERGY_STADIUM: 2,
        GARBAGE: 1, HEALING_FIELD: 1,
        FIRE: 10, WATER: 9, DCE: 2, RAINBOW: 2,
    },
    # Rival #2: original Rain Dance/Arcanine identity, one fewer line for the deck
    # to juggle, hard Water bench pressure and a Red-style counterattack.
    "rolando_second": {
        "base5-68": 4, "base1-42": 2, "base1-2": 3, "base3-10": 3,
        "neo4-68": 3, "base1-23": 2, "basep-48": 2,
        BILL: 4, ELM: 3, BREEDER: 3, TRADER: 2, SWITCH: 2, ENERGY_STADIUM: 1,
        GOLD: 2, RETRIEVAL: 2, GARBAGE: 1,
        WATER: 12, FIRE: 6, DCE: 2, RAINBOW: 1,
    },
    # Rival #3: keep Jay's Tauros and no Cleffa. Streamlined pivot board with
    # the same Rocket Zapdos opener and enough attachments for a second attacker.
    "rolando_classroom": {
        "gym2-15": 4, "base1-20": 4, "base2-10": 4, "base2-47": 2, "neo3-13": 3,
        BILL: 4, ELM: 4, DOUBLE_GUST: 3, SWITCH: 3, GOLD: 2, BAND: 2,
        NO_REMOVAL_GYM: 2, GARBAGE: 1, ENERGY_STADIUM: 1, RETRIEVAL: 1,
        LIGHTNING: 13, RAINBOW: 3, DCE: 4,
    },
    # Pink combines the three Troopers' colours, front-loaded with cheap swings;
    # the three matching legends are closers, not colour-screw opening draws.
    "pink_trooper": {
        "base3-39": 3, "base3-10": 4, "base1-20": 4, "gym2-15": 2,
        "neo3-6": 1, "basep-48": 1, "neo3-13": 1,
        BILL: 4, ELM: 3, DOUBLE_GUST: 2, SWITCH: 3, GOLD: 2, ENERGY_STADIUM: 2,
        RETRIEVAL: 2, GARBAGE: 1, NO_REMOVAL_GYM: 3,
        FIRE: 5, WATER: 5, LIGHTNING: 6, RAINBOW: 3, DCE: 3,
    },
    # Mason still brings the deck the player claimed to own in the opening.
    # Charizard keeps its named line; Typhlosion can rebuild spent Fire.
    "mason_fire": {
        "base5-50": 4, "base1-24": 2, "base1-4": 3, "neo1-57": 3,
        "neo1-46": 2, "neo1-17": 2, "base3-39": 3, "neo3-6": 2,
        BILL: 4, ELM: 3, BREEDER: 4, TRADER: 2, SWITCH: 2, ENERGY_STADIUM: 2,
        GARBAGE: 2, GOLD: 1,
        FIRE: 16, DCE: 3,
    },
    # Meganium's Wild Growth lets Venusaur's Grass pool reach the right target.
    "mason_grass": {
        "base1-44": 4, "si1-5": 2, "base1-15": 3, "neo1-54": 3, "neo1-28": 2,
        "neo1-11": 2, "base2-10": 3, "neo1-6": 2,
        BILL: 4, ELM: 3, BREEDER: 4, TRADER: 2, SWITCH: 2, HEALING_FIELD: 2,
        GARBAGE: 2, GOLD: 2, DOUBLE_GUST: 1,
        GRASS: 16, DCE: 1,
    },
    # Rain Dance and high-HP Articuno/Suicune rather than a second Stage 2 line.
    "mason_water": {
        "base5-68": 4, "si1-15": 2, "base1-2": 4, "base3-10": 4,
        "basep-48": 2, "basep-53": 2,
        BILL: 4, ELM: 3, BREEDER: 4, TRADER: 2, SWITCH: 2, HEALING_FIELD: 2,
        RETRIEVAL: 2, GARBAGE: 2, GOLD: 2,
        WATER: 17, DCE: 2,
    },
}

# Verify listing mistakes at development/test time without importing campaign settings
# or touching a player's save. Frozen copies are handed out by signature().
ALIAS = {
    "malinda (dome)": "malinda_dome",
    "malinda (teacher)": "malinda_teacher",
    "pink trooper": "pink_trooper",
}
MALINDA = {"malinda_dome", "malinda_final", "malinda_teacher"}
RIVAL = {"rolando_first", "rolando_second", "rolando_classroom"}


def signature(name, encounter, raw, *, level):
    """Return an isolated NG+ deck for a recognized authored encounter, else None.

    'encounter' may be the achievement encounter or the explicit speech profile
    (e.g. 'rolando_second' or 'malinda_dome'); raw authored equality is the fallback.
    The campaign selector owns the difficulty and applies AI/prize rules independently.
    """
    import tcg_decks as T

    name = (name or "").strip().casefold()
    token = (encounter or "").strip().casefold()
    if token == "reflection":
        return None

    def matches(original):
        if original is None:
            return False
        if raw == original:
            return True
        try:
            return deck_list(raw) == deck_list(original)
        except (AttributeError, KeyError, TypeError):
            return False

    key = ALIAS.get(name)
    if name == "malinda":
        if token in MALINDA:
            key = token
        else:
            for deck_name, tag in (("Malinda (Dome)", "malinda_dome"),
                                   ("Malinda (Teacher)", "malinda_teacher"),
                                   ("Malinda", "malinda_final")):
                if matches(T.NPC_DECKS[deck_name][1]):
                    key = tag
                    break
    elif name == "rolando":
        if token in RIVAL:
            key = token
        elif matches(T.RIVAL_CLASSROOM_DECK[1]):
            key = "rolando_classroom"
        elif matches(T.RIVAL_DECKS[0][1]):
            key = "rolando_first"
        elif matches(T.RIVAL_DECKS[1][1]) or matches(T.story_deck_override("Rolando", "veryhard", T.RIVAL_DECKS[1][1], "")):
            key = "rolando_second"
    elif token in {"mason_story", "mason_memory"}:
        for kind, (_title, original) in T.MASON_DECKS.items():
            if matches(original) or (kind == "water" and matches(T.story_deck_override(
                    name, "veryhard", original, "mason_story"))):
                key = "mason_" + kind
                break
    if key == "malinda_final":
        from .ng_plus_balance import throne_curve
        adjusted = throne_curve(level)
        if adjusted is not None:
            return adjusted
    return dict(BOSSES[key]) if key else None

