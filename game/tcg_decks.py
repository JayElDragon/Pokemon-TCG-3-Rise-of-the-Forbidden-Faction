"""Decks for the story: the loaner starter decks from Dr. Mason's drawer, the club
duellists' decks, and the booster packs they hand out.

Cards come from TCG Island's sets (Base Set to Team Rocket). Decks are written by
card name; tcg.cards.deck_list turns them into card ids.
"""
import random

from tcg.cards import BY_NAME, CARDS, deck_list

# ---------------------------------------------------------------- starters
STARTERS = {
    # Dual-type starters (user's design, 2026-12-16): 14 of the main type, 6 of a second type that covers it,
    # 16 Trainers, 24 Energy. Chosen from the card data. Each starter line ends in one copy of its Stage 2
    # (Charizard / Venusaur / Blastoise; user, 2026-12-16).
    #  Fire + Colorless: Eevee->Flareon and Doduo/Dodrio (Retreat Aid) run on Fire and Double Colorless.
    #  Grass + Psychic: Oddish/Gloom/Bulbasaur sleep and poison; Haunter's Hypnosis + Dream Eater and
    #    Mr. Mime's Invisible Wall build on it; Psychic also hits the Fighting decks Grass struggles with.
    #  Water + Lightning: Pikachu, Electabuzz and Magnemite/Magneton hit the Water decks Water can't.
    "fire": ("Blazing Tail Deck", {
        "Charmander": 3, "Charmeleon": 2, "Charizard": 1, "Growlithe": 3, "Arcanine": 1, "Ponyta": 3, "Rapidash": 1,
        "Eevee": 2, "Flareon": 1, "Doduo": 2, "Dodrio": 1,
        "Bill": 4, "Potion": 3, "Energy Retrieval": 2, "PlusPower": 2, "Switch": 1, "Poké Ball": 2,
        "Professor Oak": 1, "Gust of Wind": 1,
        "Fire Energy": 20, "Double Colorless Energy": 4}),
    "grass": ("Dream Garden Deck", {
        "Bulbasaur": 3, "Ivysaur": 2, "Venusaur": 1, "Oddish": 3, "Gloom": 2, "Nidoran♂": 2, "Nidorino": 1,
        "Gastly": 2, "Haunter": 2, "Mr. Mime": 1, "Jynx": 1,
        "Bill": 4, "Potion": 2, "Super Potion": 1, "Energy Retrieval": 2, "Switch": 2, "Poké Ball": 1,
        "Defender": 2, "Pokémon Trader": 1, "Full Heal": 1,
        "Grass Energy": 15, "Psychic Energy": 7, "Double Colorless Energy": 2}),
    "water": ("Storm Surge Deck", {
        "Squirtle": 3, "Wartortle": 2, "Blastoise": 1, "Staryu": 3, "Starmie": 1, "Poliwag": 2, "Poliwhirl": 1, "Lapras": 1,
        "Pikachu": 2, "Electabuzz": 1, "Magnemite": 2, "Magneton": 1,
        "Bill": 4, "Potion": 2, "Energy Retrieval": 2, "PlusPower": 2, "Switch": 2, "Poké Ball": 2,
        "Full Heal": 1, "Scoop Up": 1,
        "Water Energy": 15, "Lightning Energy": 7, "Double Colorless Energy": 2}),
}

# New Game starter variants. Easy and Normal use STARTERS unchanged.
_STARTERS_BY_DIFFICULTY = {
    "hard": {
        "fire": {
            "Charmander": 3, "Charmeleon": 2, "Growlithe": 3, "Ponyta": 3, "Rapidash": 1,
            "Eevee": 2, "Doduo": 2, "Dodrio": 1, "Spearow": 1, "Dratini": 2,
            "Bill": 2, "Potion": 3, "Energy Retrieval": 3, "Pok\u00e9 Ball": 1, "Switch": 2,
            "Defender": 1, "Full Heal": 1, "Super Potion": 1, "Fire Energy": 26,
        },
        "grass": {
            "Bulbasaur": 3, "Ivysaur": 2, "Oddish": 3, "Gloom": 1, "Nidoran\u2642": 2,
            "Gastly": 2, "Haunter": 1, "Drowzee": 3, "Abra": 2, "Tangela": 1,
            "Bill": 2, "Potion": 3, "Energy Retrieval": 2, "Switch": 2, "Defender": 2,
            "Super Potion": 1, "Pok\u00e9 Ball": 1, "Full Heal": 1, "Grass Energy": 17, "Psychic Energy": 9,
        },
        "water": {
            "Squirtle": 3, "Wartortle": 2, "Staryu": 2, "Starmie": 1, "Poliwag": 2,
            "Poliwhirl": 1, "Pikachu": 2, "Magnemite": 2, "Seel": 1, "Voltorb": 1,
            "Krabby": 2, "Shellder": 1, "Bill": 2, "Potion": 3, "Energy Retrieval": 2,
            "Switch": 3, "Pok\u00e9 Ball": 1, "Full Heal": 1, "Defender": 1, "Super Potion": 1,
            "Water Energy": 17, "Lightning Energy": 9,
        },
    },
    "veryhard": {
        "fire": {
            "Charmander": 3, "Charmeleon": 1, "Charizard": 1, "Growlithe": 2, "Ponyta": 3, "Rapidash": 1, "Eevee": 2,
            "Doduo": 3, "Dodrio": 1, "Vulpix": 1, "Pidgey": 2, "Spearow": 1,
            "Bill": 1, "Potion": 3, "Energy Retrieval": 2, "Switch": 2,
            "Defender": 2, "Full Heal": 2, "Super Potion": 1, "Fire Energy": 26,
        },
        "grass": {
            "Bulbasaur": 3, "Ivysaur": 1, "Venusaur": 1, "Oddish": 3, "Gloom": 1, "Nidoran\u2642": 2,
            "Gastly": 2, "Drowzee": 2, "Abra": 2, "Kadabra": 2, "Tangela": 1, "Haunter": 1,
            "Bill": 1, "Potion": 3, "Energy Retrieval": 2, "Switch": 2,
            "Defender": 2, "Super Potion": 1, "Full Heal": 2, "Grass Energy": 17, "Psychic Energy": 9,
        },
        "water": {
            "Squirtle": 3, "Wartortle": 1, "Staryu": 2, "Starmie": 1, "Poliwag": 2,
            "Pikachu": 2, "Raichu": 2, "Electabuzz": 2, "Seel": 2, "Krabby": 2, "Lapras": 1,
            "Shellder": 1, "Bill": 1, "Potion": 3, "Energy Retrieval": 2, "Switch": 3,
            "Full Heal": 2, "Defender": 1, "Super Potion": 1, "Water Energy": 17, "Lightning Energy": 9,
        },
    },
    "imakooky": {
        "fire": {
            "Charmander": 2, "Charmeleon": 1, "Charizard": 1, "Growlithe": 2, "Ponyta": 2, "Rapidash": 1, "Eevee": 2,
            "Doduo": 3, "Vulpix": 3, "Pidgey": 1, "Spearow": 3,
            "Potion": 3, "Energy Retrieval": 2, "Switch": 2, "Defender": 2, "Full Heal": 2,
            "Super Potion": 1, "Fire Energy": 27,
        },
        "grass": {
            "Bulbasaur": 2, "Ivysaur": 1, "Venusaur": 1, "Oddish": 2, "Nidoran\u2642": 2, "Gastly": 2,
            "Drowzee": 2, "Abra": 2, "Kadabra": 2, "Tangela": 1, "Paras": 2, "Weedle": 2,
            "Potion": 3, "Energy Retrieval": 2, "Switch": 2, "Defender": 2,
            "Super Potion": 1, "Full Heal": 2, "Grass Energy": 18, "Psychic Energy": 9,
        },
        "water": {
            "Squirtle": 2, "Wartortle": 1, "Staryu": 1, "Poliwag": 2, "Pikachu": 2, "Raichu": 2, "Electabuzz": 3,
            "Seel": 1, "Krabby": 3, "Shellder": 2,
            "Goldeen": 2, "Potion": 3, "Energy Retrieval": 2, "Switch": 3, "Full Heal": 2,
            "Defender": 1, "Super Potion": 1, "Water Energy": 18, "Lightning Energy": 9,
        },
    },
}


def starter_deck(kind, difficulty):
    """Return a fresh copy of the selected New Game deck spec."""
    name, original = STARTERS[kind]
    return name, dict(_STARTERS_BY_DIFFICULTY.get(difficulty, {}).get(kind, original))


def starter_collection(deck, difficulty):
    """Starter cards and loose bonuses; the selected 60-card deck stays intact."""
    from tcg.cards import BASIC_ENERGY, BY_NAME
    pool = dict(deck)
    if difficulty in ("veryhard", "imakooky"):
        bill = BY_NAME["Bill"]
        pool[bill] = pool.get(bill, 0) + 2
    for cid in BASIC_ENERGY.values():
        pool[cid] = max(pool.get(cid, 0), 20)
    return pool


def starter_specs():
    """All unmodified starter lists, including New Game difficulty variants."""
    yield from (spec for _, spec in STARTERS.values())
    for decks in _STARTERS_BY_DIFFICULTY.values():
        yield from decks.values()


# The full versions of the three decks the player can say they brought (Dr. Mason's first question).
# The impostor "lost" the player's deck and plays it in the glitch duel of Part C (ending.py).
MASON_DECKS = {
    "fire": ("Ferocious Charizard Deck", {
        "Charmander": 4, "Charmeleon": 3, "Charizard": 2, "Growlithe": 3, "Arcanine": 2, "Magmar": 2, "Ponyta": 2,
        "Bill": 4, "Energy Retrieval": 3, "Super Potion": 2, "PlusPower": 2, "Switch": 2, "Pokémon Trader": 1,
        "Poké Ball": 2, "Fire Energy": 24, "Double Colorless Energy": 2}),
    "grass": ("Mighty Venusaur Deck", {
        "Bulbasaur": 4, "Ivysaur": 3, "Venusaur": 2, "Oddish": 3, "Gloom": 2, "Vileplume": 1, "Scyther": 2,
        "Bill": 4, "Energy Retrieval": 2, "Super Potion": 2, "PlusPower": 2, "Switch": 2, "Poké Ball": 2,
        "Grass Energy": 27, "Double Colorless Energy": 2}),
    "water": ("Unstoppable Blastoise Deck", {
        "Squirtle": 4, "Wartortle": 3, "Blastoise": 2, "Lapras": 2, "Staryu": 3, "Starmie": 2, "Seel": 2,
        "Bill": 4, "Energy Retrieval": 2, "Super Potion": 2, "PlusPower": 2, "Switch": 2, "Poké Ball": 2,
        "Water Energy": 26, "Double Colorless Energy": 2}),
}

# ---------------------------------------------------------------- club duellists
NPC_DECKS = {
    # Fighting Club
    "Tyler": ("standard", {
        "Machop": 4, "Machoke": 3, "Hitmonchan": 2, "Sandshrew": 3, "Kangaskhan": 1,
        "Potion": 2, "Bill": 3, "PlusPower": 3, "Switch": 1, "Energy Retrieval": 2, "Defender": 1,
        "Fighting Energy": 31, "Double Colorless Energy": 4}),
    "Norton": ("easy", {
        "Geodude": 4, "Graveler": 3, "Onix": 2, "Sandshrew": 3, "Doduo": 2,
        "Potion": 3, "Bill": 2, "Defender": 2, "Switch": 1, "Poké Ball": 2,
        "Fighting Energy": 32, "Double Colorless Energy": 4}),
    "Helena": ("standard", {
        "Rhyhorn": 4, "Rhydon": 2, "Machop": 3, "Machoke": 2, "Chansey": 1, "Meowth": 2,
        "Potion": 2, "Super Potion": 1, "Bill": 3, "PlusPower": 2, "Switch": 1, "Poké Ball": 2,
        "Fighting Energy": 31, "Double Colorless Energy": 4}),
    "Brad": ("standard", {
        "Hitmonchan": 3, "Onix": 2, "Machop": 3, "Machoke": 2, "Abra": 3, "Kadabra": 2, "Jynx": 1,
        "Bill": 3, "PlusPower": 2, "Potion": 2, "Switch": 1, "Energy Retrieval": 2,
        "Fighting Energy": 20, "Psychic Energy": 14}),
    # Water Club
    "Sara": ("standard", {
        "Magikarp": 4, "Gyarados": 2, "Poliwag": 4, "Poliwhirl": 2, "Poliwrath": 1, "Lapras": 1,
        "Bill": 3, "Potion": 2, "Super Potion": 1, "Switch": 2, "Energy Retrieval": 2, "PlusPower": 2,
        "Water Energy": 30, "Double Colorless Energy": 4}),
    "Joshua": ("easy", {
        "Squirtle": 4, "Wartortle": 3, "Seel": 3, "Krabby": 3, "Kingler": 2,
        "Bill": 2, "Potion": 3, "Switch": 1, "Full Heal": 2, "Defender": 2,
        "Water Energy": 35}),
    "Amanda": ("standard", {
        "Staryu": 4, "Starmie": 3, "Goldeen": 3, "Lapras": 1, "Psyduck": 3, "Golduck": 2,
        "Bill": 3, "Potion": 2, "Switch": 1, "PlusPower": 2, "Energy Retrieval": 2, "Poké Ball": 2,
        "Water Energy": 28, "Double Colorless Energy": 4}),
    "Amy": ("standard", {
        "Horsea": 4, "Seadra": 3, "Psyduck": 3, "Golduck": 2, "Lapras": 2, "Seel": 2,
        "Bill": 3, "Potion": 2, "Super Potion": 2, "Switch": 1, "Poké Ball": 1, "PlusPower": 2,
        "Water Energy": 29, "Double Colorless Energy": 4}),
    # Fighting Club master
    "Duke": ("hard", {
        "Machop": 4, "Machoke": 3, "Hitmonchan": 3, "Rhyhorn": 3, "Rhydon": 2, "Kangaskhan": 1,
        "Bill": 4, "PlusPower": 3, "Super Potion": 2, "Potion": 2, "Switch": 2, "Defender": 1, "Energy Retrieval": 2,
        "Fighting Energy": 26, "Double Colorless Energy": 2}),
    # Water Club master
    "Marlow": ("hard", {
        "Squirtle": 4, "Wartortle": 3, "Lapras": 2, "Magikarp": 3, "Gyarados": 2, "Staryu": 3, "Starmie": 2,
        "Bill": 4, "Super Potion": 2, "Potion": 1, "Energy Retrieval": 2, "Switch": 2, "PlusPower": 2,
        "Water Energy": 26, "Double Colorless Energy": 2}),
    # Fire Club
    "Rory": ("easy", {
        "Charmander": 4, "Charmeleon": 2, "Ponyta": 4, "Growlithe": 3, "Doduo": 2,
        "Potion": 3, "Bill": 2, "Switch": 1, "Defender": 2,
        "Fire Energy": 37}),
    "Hiro": ("standard", {
        "Vulpix": 4, "Ninetales": 2, "Growlithe": 4, "Arcanine": 2, "Magmar": 2, "Meowth": 2,
        "Bill": 3, "Potion": 2, "PlusPower": 2, "Energy Retrieval": 2, "Switch": 1,
        "Fire Energy": 30, "Double Colorless Energy": 4}),
    "Dex": ("standard", {
        "Magmar": 3, "Ponyta": 3, "Charmander": 3, "Charmeleon": 2, "Pidgey": 3, "Pidgeotto": 2,
        "Bill": 3, "Potion": 2, "Super Potion": 1, "PlusPower": 2, "Poké Ball": 2,
        "Fire Energy": 30, "Double Colorless Energy": 4}),
    "Blaise": ("hard", {
        "Charmander": 4, "Charmeleon": 3, "Charizard": 2, "Growlithe": 3, "Arcanine": 2, "Magmar": 2,
        "Bill": 4, "Energy Retrieval": 3, "Super Potion": 2, "PlusPower": 2, "Switch": 2, "Pokémon Trader": 1,
        "Poké Ball": 2,
        "Fire Energy": 26, "Double Colorless Energy": 2}),
    # Grass Club
    "Fern": ("easy", {
        "Caterpie": 4, "Metapod": 3, "Weedle": 4, "Kakuna": 3, "Bellsprout": 3,
        "Potion": 3, "Bill": 2, "Defender": 2,
        "Grass Energy": 36}),
    "Willow": ("standard", {
        "Oddish": 4, "Gloom": 3, "Tangela": 3, "Bellsprout": 4, "Weepinbell": 2,
        "Bill": 3, "Potion": 3, "Switch": 1, "Full Heal": 2, "PlusPower": 1,
        "Grass Energy": 34}),
    "Tobias": ("standard", {
        "Nidoran♂": 4, "Nidoran♀": 4, "Nidorina": 2, "Ekans": 3, "Zubat": 3, "Golbat": 1,
        "Bill": 3, "Potion": 2, "Switch": 1, "PlusPower": 2, "Poké Ball": 2,
        "Grass Energy": 30, "Double Colorless Energy": 3}),
    "Rosalind": ("hard", {
        "Bulbasaur": 4, "Ivysaur": 3, "Caterpie": 3, "Metapod": 2, "Butterfree": 2, "Oddish": 3, "Gloom": 2,
        "Bill": 4, "Super Potion": 2, "Potion": 2, "Energy Retrieval": 2, "Switch": 2, "Pokémon Center": 1,
        "Grass Energy": 28}),
    # Lightning Club
    "Ollie": ("easy", {
        "Pikachu": 4, "Raichu": 2, "Magnemite": 4, "Doduo": 3, "Meowth": 3,
        "Potion": 3, "Bill": 2, "Defender": 2, "Switch": 1,
        "Lightning Energy": 36}),
    "Wendell": ("standard", {
        "Magnemite": 4, "Electabuzz": 3, "Kangaskhan": 1, "Spearow": 4, "Fearow": 2,
        "Bill": 3, "PlusPower": 3, "Potion": 2, "Switch": 1, "Energy Retrieval": 2,
        "Lightning Energy": 31, "Double Colorless Energy": 4}),
    "Zeke": ("standard", {
        "Pikachu": 4, "Raichu": 3, "Electabuzz": 2, "Eevee": 3, "Jigglypuff": 2, "Wigglytuff": 1,
        "Bill": 3, "Potion": 2, "Super Potion": 1, "PlusPower": 2, "Poké Ball": 2,
        "Lightning Energy": 31, "Double Colorless Energy": 4}),
    "Thane": ("hard", {
        "Pikachu": 4, "Raichu": 3, "Electabuzz": 3, "Magnemite": 4, "Zapdos": 1, "Chansey": 1,
        "Bill": 4, "PlusPower": 3, "Super Potion": 2, "Energy Retrieval": 2, "Switch": 2, "Poké Ball": 2,
        "Lightning Energy": 27, "Double Colorless Energy": 2}),
    # Psychic Club
    "Orin": ("easy", {
        "Gastly": 4, "Haunter": 2, "Drowzee": 4, "Jigglypuff": 3, "Clefairy": 2,
        "Potion": 3, "Bill": 2, "Defender": 2, "Switch": 1,
        "Psychic Energy": 37}),
    "Luna": ("standard", {
        "Abra": 4, "Kadabra": 3, "Jynx": 2, "Clefairy": 3, "Jigglypuff": 2, "Wigglytuff": 1,
        "Bill": 3, "Potion": 2, "Super Potion": 1, "Switch": 2, "Full Heal": 1, "PlusPower": 1,
        "Psychic Energy": 31, "Double Colorless Energy": 4}),
    "Felix": ("standard", {
        "Gastly": 4, "Haunter": 3, "Abra": 3, "Dark Kadabra": 2, "Drowzee": 3,
        "Bill": 3, "PlusPower": 2, "Potion": 2, "Switch": 1, "Poké Ball": 2,
        "Psychic Energy": 35}),
    "Cassius": ("hard", {
        "Abra": 4, "Kadabra": 3, "Gastly": 3, "Haunter": 2, "Mewtwo": 2, "Jynx": 2,
        "Bill": 4, "Super Potion": 2, "Potion": 2, "Switch": 2, "Energy Retrieval": 2, "PlusPower": 2,
        "Pokémon Trader": 1,
        "Psychic Energy": 27, "Double Colorless Energy": 2}),
    # Rock Club
    "Gus": ("easy", {
        "Geodude": 4, "Graveler": 2, "Sandshrew": 4, "Onix": 3,
        "Potion": 3, "Bill": 2, "Defender": 3,
        "Fighting Energy": 39}),
    "Milo": ("standard", {
        "Rhyhorn": 4, "Rhydon": 2, "Onix": 3, "Kangaskhan": 2, "Chansey": 2,
        "Bill": 3, "Potion": 3, "Super Potion": 1, "PlusPower": 2, "Switch": 1, "Defender": 2,
        "Fighting Energy": 31, "Double Colorless Energy": 4}),
    "Dante": ("standard", {
        "Sandshrew": 4, "Geodude": 4, "Graveler": 3, "Doduo": 3, "Dodrio": 1,
        "Bill": 3, "PlusPower": 3, "Potion": 2, "Switch": 1, "Energy Retrieval": 1,
        "Fighting Energy": 31, "Double Colorless Energy": 4}),
    "Old Shale": ("hard", {
        "Geodude": 4, "Graveler": 3, "Rhyhorn": 4, "Rhydon": 2, "Onix": 2, "Kangaskhan": 1,
        "Bill": 4, "Super Potion": 2, "Potion": 2, "PlusPower": 3, "Defender": 2, "Switch": 2, "Energy Retrieval": 1,
        "Fighting Energy": 26, "Double Colorless Energy": 2}),
    # Science Club
    "Quentin": ("easy", {
        "Grimer": 4, "Muk": 2, "Koffing": 4, "Ekans": 3,
        "Potion": 3, "Bill": 2, "Full Heal": 2, "Switch": 1,
        "Grass Energy": 39}),
    "Theo": ("standard", {
        "Magnemite": 4, "Zubat": 4, "Golbat": 2, "Koffing": 3, "Electabuzz": 2,
        "Bill": 3, "Potion": 2, "PlusPower": 2, "Switch": 1, "Pokédex": 1, "Poké Ball": 1,
        "Grass Energy": 18, "Lightning Energy": 17}),
    "Calvin": ("standard", {
        "Ekans": 4, "Dark Arbok": 2, "Koffing": 4, "Dark Weezing": 2, "Meowth": 3, "Persian": 1,
        "Bill": 3, "Potion": 2, "Super Potion": 1, "Switch": 1, "PlusPower": 2, "Full Heal": 1,
        "Grass Energy": 30, "Double Colorless Energy": 4}),
    "Dr. Helix": ("hard", {
        "Grimer": 4, "Muk": 2, "Koffing": 4, "Dark Weezing": 2, "Zubat": 3, "Golbat": 2,
        "Bill": 4, "Super Potion": 2, "Potion": 2, "Switch": 2, "Energy Retrieval": 2, "Full Heal": 2, "Pokédex": 1,
        "Grass Energy": 26, "Double Colorless Energy": 2}),
}

# Rewards: each club hands out boosters of its own type plus Colorless and common trainers.
# Each club: its members (beat them all first) and its master, who hands out the club's medal.
CLUBS = {
    "Fighting": (("Tyler", "Norton", "Helena", "Brad"), "Duke"),
    "Water": (("Sara", "Joshua", "Amanda", "Amy"), "Marlow"),
    "Fire": (("Rory", "Hiro", "Dex"), "Blaise"),
    "Grass": (("Fern", "Willow", "Tobias"), "Rosalind"),
    "Lightning": (("Ollie", "Wendell", "Zeke"), "Thane"),
    "Psychic": (("Orin", "Luna", "Felix"), "Cassius"),
    "Rock": (("Gus", "Milo", "Dante"), "Old Shale"),
    "Science": (("Quentin", "Theo", "Calvin"), "Dr. Helix"),
}
# The type of booster each club hands out.
CLUB_TYPE = {"Fighting": "Fighting", "Water": "Water", "Fire": "Fire", "Grass": "Grass",
             "Lightning": "Lightning", "Psychic": "Psychic", "Rock": "Fighting", "Science": "Grass"}
CLUB_OF = {n: club for club, (members, master) in CLUBS.items() for n in members + (master,)}
MASTERS = {master: club for club, (_m, master) in CLUBS.items()}


# ---------------------------------------------------------------- Challenge Hall and Pokemon Dome
# The Challenge Cup: two rounds against club members, then the reigning Cup champion.
# The Pokemon Dome: four Grand Masters in a row, then the island's Champion.
NPC_DECKS.update({
    "Vega": ("hard", {
        "Eevee": 4, "Vaporeon": 2, "Pidgey": 3, "Pidgeotto": 2, "Kangaskhan": 2, "Chansey": 1, "Lapras": 2,
        "Bill": 4, "PlusPower": 2, "Super Potion": 2, "Switch": 2, "Energy Retrieval": 2, "Poké Ball": 2,
        "Water Energy": 26, "Double Colorless Energy": 4}),
    "Scarlet": ("hard", {
        "Charmander": 4, "Charmeleon": 3, "Charizard": 2, "Magmar": 2, "Machop": 4, "Machoke": 3, "Hitmonchan": 2,
        "Bill": 4, "PlusPower": 3, "Super Potion": 2, "Switch": 2, "Energy Retrieval": 2,
        "Fire Energy": 14, "Fighting Energy": 11, "Double Colorless Energy": 2}),
    "Ivy": ("hard", {
        "Bulbasaur": 4, "Ivysaur": 3, "Oddish": 3, "Gloom": 2, "Gastly": 3, "Haunter": 2, "Jynx": 2, "Mewtwo": 1,
        "Bill": 4, "Super Potion": 2, "Potion": 2, "Switch": 2, "Full Heal": 1, "Energy Retrieval": 2,
        "Grass Energy": 14, "Psychic Energy": 13}),
    "Gorman": ("hard", {
        "Rhyhorn": 4, "Rhydon": 2, "Onix": 2, "Geodude": 3, "Graveler": 2, "Electabuzz": 3, "Zapdos": 1, "Magnemite": 3,
        "Bill": 4, "PlusPower": 3, "Defender": 2, "Super Potion": 2, "Switch": 2,
        "Fighting Energy": 14, "Lightning Energy": 11, "Double Colorless Energy": 2}),
    "Silas": ("hard", {
        "Squirtle": 4, "Wartortle": 3, "Staryu": 3, "Starmie": 2, "Magikarp": 3, "Gyarados": 2, "Abra": 3, "Kadabra": 2,
        "Bill": 4, "Super Potion": 2, "Switch": 2, "Energy Retrieval": 2, "PlusPower": 2,
        "Water Energy": 18, "Psychic Energy": 6, "Double Colorless Energy": 2}),
    "Celeste": ("hard", {
        "Pikachu": 3, "Raichu": 2, "Electabuzz": 2, "Mewtwo": 2, "Jynx": 2, "Gastly": 3, "Haunter": 2, "Chansey": 1,
        "Kangaskhan": 2,
        "Bill": 4, "PlusPower": 3, "Super Potion": 3, "Switch": 2, "Energy Retrieval": 2, "Poké Ball": 2,
        "Lightning Energy": 11, "Psychic Energy": 11, "Double Colorless Energy": 3}),
})
# Duellists around the island who belong to no club (airport, Ishihara's house).
NPC_DECKS.update({
    "Rowan": ("standard", {
        "Pidgey": 4, "Pidgeotto": 2, "Meowth": 3, "Doduo": 3, "Dodrio": 2, "Farfetch'd": 2, "Kangaskhan": 2,
        "Bill": 3, "Potion": 3, "Switch": 2, "Poké Ball": 2, "PlusPower": 2,
        "Double Colorless Energy": 4, "Water Energy": 26}),
    # travellers stuck at the airport with decks from the Gym Heroes and Gym Challenge sets
    "Juno": ("standard", "lt-surge"),
    "Cyrus": ("standard", "blaine"),
    "Kit": ("easy", {
        "Caterpie": 4, "Metapod": 2, "Weedle": 4, "Kakuna": 2, "Bulbasaur": 3, "Ivysaur": 1, "Oddish": 3,
        "Potion": 4, "Bill": 2,
        "Grass Energy": 35}),
})
CUP_CHAMPION = "Vega"
CUP_MEDALS = 2          # medals needed to enter the Challenge Cup
GRAND_MASTERS = ("Scarlet", "Ivy", "Gorman", "Silas")
CHAMPION = "Celeste"
# duellists who get the master's duel music and title
BOSSES = set(MASTERS) | {CUP_CHAMPION, CHAMPION} | set(GRAND_MASTERS)
BOSS_TITLE = {CUP_CHAMPION: "CUP CHAMP", CHAMPION: "CHAMPION", **{n: "GRAND MASTER" for n in GRAND_MASTERS}}



# ---------------------------------------------------------------- the eight Neo clubs (part B)
# Three members and a Club Leader each, from the part B script (design notes/neo_continent_story.md).
# The Neo medals are their own set: the FF Base door wants all eight; the island's medals are apart.
NEO_TRAINERS = {
    "easy": {"Potion": 3, "Bill": 2, "Switch": 1},
    "standard": {"Bill": 3, "Potion": 2, "Switch": 1, "PlusPower": 2, "Energy Retrieval": 2, "Poké Ball": 1},
    "hard": {"Bill": 4, "Super Potion": 2, "Potion": 2, "PlusPower": 3, "Switch": 2, "Energy Retrieval": 2,
             "Poké Ball": 2},
}


def _neo(difficulty, pokemon, energy, special=None):
    """A Neo club deck: its Pokemon, the trainers for its difficulty, any special energy, and basic
    energy of the types given, shared out, to make 60 cards."""
    d = dict(pokemon)
    d.update(NEO_TRAINERS[difficulty])
    d.update(special or {})
    left = 60 - sum(d.values())
    for i, t in enumerate(energy):
        d[t + " Energy"] = left // len(energy) + (1 if i < left % len(energy) else 0)
    return difficulty, d


DCE = {"Double Colorless Energy": 4}
NPC_DECKS.update({
    # Flying Club
    "Melonie": _neo("easy", {"Pidgey": 4, "Pidgeotto": 3, "Hoothoot": 4, "Noctowl": 2, "Spearow": 3, "Fearow": 1},
                    ["Lightning"], DCE),
    "Hippie": _neo("standard", {"Hoppip": 4, "Skiploom": 3, "Jumpluff": 2, "Yanma": 2, "Natu": 3, "Xatu": 1},
                   ["Grass", "Psychic"]),
    "Florinda Flowers": _neo("standard", {"Scyther": 3, "Weedle": 4, "Kakuna": 3, "Beedrill": 2, "Doduo": 3, "Dodrio": 1},
                             ["Grass"], DCE),
    "Mayor": _neo("hard", {"Pidgey": 4, "Pidgeotto": 3, "Pidgeot": 2, "Togepi": 3, "Togetic": 2, "Farfetch'd": 2,
                           "Dratini": 3, "Dragonair": 2, "Dragonite": 1}, ["Lightning"], DCE),
    # Bug Club
    "Tad": _neo("easy", {"Caterpie": 4, "Metapod": 3, "Butterfree": 1, "Ledyba": 4, "Ledian": 2, "Weedle": 3, "Kakuna": 2}, ["Grass"]),
    "Cassandra": _neo("standard", {"Spinarak": 4, "Ariados": 2, "Venonat": 3, "Venomoth": 2, "Paras": 3, "Parasect": 1},
                      ["Grass"]),
    "Samuraisin": _neo("standard", {"Scyther": 4, "Pinsir": 2, "Heracross": 2, "Yanma": 2, "Shuckle": 2},
                       ["Grass"], DCE),
    "Stella": _neo("hard", {"Heracross": 2, "Scyther": 3, "Scizor": 2, "Pineco": 3, "Forretress": 2, "Ledyba": 3,
                            "Ledian": 2, "Pinsir": 1}, ["Grass"], {"Metal Energy": 4}),
    # Colorless Club
    "Jowey": _neo("easy", {"Rattata": 4, "Raticate": 3, "Sentret": 4, "Furret": 2, "Meowth": 3, "Persian": 1,
                          "Spearow": 2}, ["Fighting"], DCE),
    "Shorts Kid": _neo("easy", {"Doduo": 4, "Dodrio": 2, "Snubbull": 3, "Granbull": 2, "Aipom": 3, "Dunsparce": 2},
                       ["Fighting"], DCE),
    "Rocket Cosplayer": _neo("standard", {"Ekans": 4, "Dark Arbok": 2, "Koffing": 4, "Dark Weezing": 2, "Meowth": 3,
                                          "Persian": 1}, ["Grass"], DCE),
    "Garry": _neo("hard", {"Eevee": 4, "Flareon": 1, "Jolteon": 1, "Vaporeon": 1, "Pidgey": 3, "Pidgeotto": 2,
                           "Pidgeot": 1, "Kangaskhan": 2, "Snorlax": 1, "Chansey": 1},
                  ["Fire", "Lightning", "Water"], DCE),
    # Ghost Club
    "Razz Penton": _neo("standard", {"Misdreavus": 3, "Gastly": 4, "Haunter": 2, "Drowzee": 3, "Hypno": 1},
                        ["Psychic"]),
    "Baddie Penton": _neo("easy", {"Gastly": 4, "Haunter": 3, "Gengar": 1, "Jynx": 2, "Misdreavus": 3, "Drowzee": 3,
                                   "Hypno": 1}, ["Psychic"]),
    "Jock Penton": _neo("easy", {"Clefairy": 3, "Clefable": 1, "Jigglypuff": 3, "Wigglytuff": 1, "Cubone": 3,
                                 "Marowak": 1, "Snubbull": 3}, ["Fighting"], DCE),
    "Manny Penton": _neo("hard", {"Gastly": 4, "Haunter": 3, "Gengar": 2, "Misdreavus": 3, "Abra": 3, "Kadabra": 2,
                                  "Alakazam": 1, "Mr. Mime": 1}, ["Psychic"]),
    # Metal Club
    "Chopper": _neo("standard", {"Onix": 3, "Steelix": 2, "Shuckle": 3, "Pineco": 3, "Forretress": 2, "Sudowoodo": 2},
                    ["Fighting"], {"Metal Energy": 4, "Double Colorless Energy": 4}),
    "Kay": _neo("easy", {"Magnemite": 4, "Magneton": 2, "Voltorb": 3, "Electrode": 1, "Mareep": 3, "Flaaffy": 2,
                         "Pikachu": 2}, ["Lightning"]),
    "Tyra": _neo("standard", {"Skarmory": 3, "Scyther": 3, "Scizor": 2, "Onix": 3, "Steelix": 1, "Magnemite": 2},
                 ["Fighting", "Lightning"], {"Metal Energy": 4, "Double Colorless Energy": 4}),
    "Seemore": _neo("hard", {"Onix": 4, "Steelix": 2, "Skarmory": 3, "Scyther": 3, "Scizor": 2, "Magnemite": 3,
                             "Magneton": 2, "Pineco": 2, "Forretress": 1},
                    ["Lightning", "Fighting"], {"Metal Energy": 4, "Double Colorless Energy": 4}),
    # Ice Club (Water cards with frost on them)
    "Daymian": _neo("easy", {"Seel": 4, "Dewgong": 2, "Shellder": 4, "Cloyster": 2, "Horsea": 2, "Krabby": 3,
                                 "Kingler": 1}, ["Water"]),
    "Nastyna": _neo("standard", {"Swinub": 4, "Piloswine": 2, "Smoochum": 2, "Jynx": 2, "Delibird": 2, "Lapras": 1},
                    ["Water", "Psychic"]),
    "Brendan": _neo("standard", {"Sneasel": 2, "Lapras": 2, "Articuno": 1, "Seel": 3, "Dewgong": 2, "Swinub": 3,
                                 "Piloswine": 1}, ["Water"], DCE),
    "Gizelle": _neo("hard", {"Lapras": 2, "Articuno": 1, "Jynx": 2, "Smoochum": 2, "Seel": 3, "Dewgong": 2,
                             "Shellder": 3, "Cloyster": 2, "Swinub": 3, "Piloswine": 1}, ["Water"]),
    # Dark Club
    "Com Tardy Fan": _neo("standard", {"Murkrow": 3, "Sneasel": 3, "Jigglypuff": 3, "Wigglytuff": 2, "Igglybuff": 1},
                          ["Psychic"], {"Darkness Energy": 4, "Double Colorless Energy": 4}),
    "Craven": _neo("easy", {"Murkrow": 4, "Misdreavus": 3, "Zubat": 4, "Golbat": 2}, ["Psychic", "Grass"],
                   {"Darkness Energy": 4}),
    "Yusay": _neo("standard", {"Houndour": 4, "Houndoom": 2, "Ponyta": 3, "Rapidash": 2, "Magby": 1, "Magmar": 1},
                  ["Fire"], {"Darkness Energy": 4}),
    "Midnight": _neo("hard", {"Eevee": 3, "Umbreon": 2, "Sneasel": 3, "Murkrow": 2, "Houndour": 3, "Houndoom": 2,
                              "Larvitar": 3, "Pupitar": 2, "Tyranitar": 1},
                     ["Fire", "Fighting"], {"Darkness Energy": 4, "Double Colorless Energy": 4}),
    # Ground Club
    "Anthonie": _neo("easy", {"Diglett": 4, "Dugtrio": 2, "Sandshrew": 4, "Sandslash": 2, "Cubone": 2, "Geodude": 3,
                                   "Graveler": 1}, ["Fighting"]),
    "RedVelvetBite": _neo("standard", {"Rhyhorn": 3, "Rhydon": 2, "Phanpy": 4, "Donphan": 2, "Teddiursa": 3,
                                       "Ursaring": 1, "Dratini": 2}, ["Fighting"], DCE),
    "Tara Taramie": _neo("standard", {"Geodude": 4, "Graveler": 2, "Golem": 1, "Onix": 2, "Larvitar": 3, "Pupitar": 1,
                                      "Gligar": 2}, ["Fighting"]),
    "J.A.": _neo("hard", {"Sandshrew": 4, "Sandslash": 2, "Rattata": 3, "Raticate": 2, "Pidgey": 3, "Pidgeotto": 2,
                          "Pidgeot": 1, "Phanpy": 3, "Donphan": 2, "Hitmontop": 1}, ["Fighting"], DCE),
})
NEO_CLUBS = {
    "Flying": (("Melonie", "Hippie", "Florinda Flowers"), "Mayor"),
    "Bug": (("Tad", "Cassandra", "Samuraisin"), "Stella"),
    "Colorless": (("Jowey", "Shorts Kid", "Rocket Cosplayer"), "Garry"),
    "Ghost": (("Razz Penton", "Baddie Penton", "Jock Penton"), "Manny Penton"),
    "Metal": (("Chopper", "Kay", "Tyra"), "Seemore"),
    "Ice": (("Daymian", "Nastyna", "Brendan"), "Gizelle"),
    "Dark": (("Com Tardy Fan", "Craven", "Yusay"), "Midnight"),
    "Ground": (("Anthonie", "RedVelvetBite", "Tara Taramie"), "J.A."),
}
NEO_MASTERS = {leader: club for club, (_m, leader) in NEO_CLUBS.items()}
CLUB_OF.update({n: club for club, (members, leader) in NEO_CLUBS.items() for n in members + (leader,)})
BOSSES |= set(NEO_MASTERS)
BOSS_TITLE.update({n: "CLUB LEADER" for n in NEO_MASTERS})


# ---------------------------------------------------------------- FF Base (Part B, section 6)
# Team Rocket's "Dark" Pokemon plus the forbidden cards only the Forbidden Faction plays.
def _ff(difficulty, pokemon, energy, forbidden, special=None):
    extra = dict(forbidden)
    extra.update(special or {})
    return _neo(difficulty, pokemon, energy, extra)


FF_BASE = {
    # table 1
    "FF Fire": _ff("standard", {"Charmander": 4, "Dark Charmeleon": 2, "Dark Charizard": 1, "Ponyta": 3,
                                "Dark Rapidash": 2, "Vulpix": 3, "Magmar": 2}, ["Fire"],
                   {"Gust of Wind": 2, "Energy Removal": 2}),
    "FF Water": _ff("standard", {"Squirtle": 4, "Dark Wartortle": 2, "Dark Blastoise": 1, "Psyduck": 3,
                                 "Dark Golduck": 2, "Magikarp": 3, "Dark Gyarados": 1}, ["Water"],
                    {"Energy Removal": 2, "Super Energy Removal": 1}),
    "FF Flying": _ff("standard", {"Gastly": 4, "Dark Haunter": 2, "Dark Gengar": 1, "Zubat": 4, "Dark Golbat": 2,
                                  "Dark Crobat": 1}, ["Psychic", "Grass"], {"Gust of Wind": 2, "Lass": 1}),
    "FF Psychic": _ff("standard", {"Abra": 4, "Dark Kadabra": 2, "Dark Alakazam": 1, "Drowzee": 3, "Dark Hypno": 2,
                                   "Slowpoke": 3, "Dark Slowbro": 1}, ["Psychic"],
                      {"Computer Search": 1, "Imposter Oak's Revenge": 2}),
    # the one on a break
    "FF Normal": _ff("standard", {"Meowth": 4, "Dark Persian": 2, "Rattata": 4, "Dark Raticate": 2, "Jigglypuff": 3,
                                  "Dark Wigglytuff": 1}, ["Fighting"], {"Gust of Wind": 2, "Professor Oak": 1}, DCE),
    # table 2: the singers (the way on opens once all four are beaten)
    # "Sarah", not "Sara": that name is the Water Club member's (decks and wins are kept by name)
    "Sarah": _ff("hard", {"Pikachu": 4, "Dark Raichu": 2, "Mareep": 3, "Dark Flaaffy": 2, "Dark Ampharos": 1,
                         "Voltorb": 3, "Dark Electrode": 2}, ["Lightning"], {"Energy Removal": 2, "Gust of Wind": 1}),
    "Shar": _ff("hard", {"Oddish": 4, "Dark Gloom": 2, "Dark Vileplume": 1, "Exeggcute": 3, "Dark Exeggutor": 2,
                         "Scyther": 2, "Rocket's Scyther": 1}, ["Grass"],
                {"Super Energy Removal": 1, "Gust of Wind": 2}),
    "Cam": _ff("hard", {"Machop": 4, "Dark Machoke": 2, "Dark Machamp": 1, "Mankey": 3, "Dark Primeape": 2,
                        "Diglett": 3, "Dark Dugtrio": 1, "Rocket's Hitmonchan": 1}, ["Fighting"],
               {"Energy Removal": 2}),
    "Phil": _ff("hard", {"Ekans": 4, "Dark Arbok": 2, "Koffing": 3, "Dark Weezing": 2, "Grimer": 3, "Dark Muk": 1,
                         "Zubat": 2}, ["Grass"], {"Gust of Wind": 2, "Lass": 1}),
    # the final duel
    # the final duel. Malinda is the best duellist in the game (user, 2026-12-09): her decks are the
    # strongest of all, measured with tools/malinda_bench.py (Neo 81%, Dome 73%, Celeste 30%)
    # with the four Pokemon-ex she stole in the Dome (user, 2026-12-09): 490/600 = 81% in the bench
    # (tools/malinda_bench.py --try "Malinda + ex"), level with her teacher deck
    "Malinda": ("hard", {
        "Hitmonchan": 4, "Electabuzz": 4, "Scyther": 3, "Rocket's Hitmonchan": 1,
        "Computer Search": 2, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 3, "Energy Removal": 4,
        "Super Energy Removal": 2, "PlusPower": 3, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8, "The Rocket's Training Gym": 2}),
    # her first duel, in the Pokemon Dome (dome_midpoint.py)
    "Malinda (Dome)": ("hard", {
        "Zapdos": 2, "Mewtwo": 2, "Electabuzz": 4, "Hitmonchan": 3, "Scyther": 2, "Rocket's Zapdos": 1,
        "Computer Search": 2, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 3, "Energy Removal": 3,
        "Super Energy Removal": 2, "PlusPower": 3, "Switch": 1,
        "Double Colorless Energy": 4, "Lightning Energy": 11, "Fighting Energy": 6, "Psychic Energy": 3, "Resistance Gym": 2}),
}
# the Trading Post's Jumbo Stevo (trading_post.py): Black Star Promos only, by card id
NPC_DECKS["Jumbo Stevo"] = _neo("standard", {
    "basep-3": 2, "basep-12": 1, "basep-14": 1,            # Mewtwo
    "basep-2": 2, "basep-46": 2,                           # Electabuzz
    "basep-8": 2, "basep-9": 1, "basep-47": 1,             # Mew
    "basep-1": 2, "basep-4": 2,                            # Pikachu
    "basep-21": 1, "basep-22": 1, "basep-23": 1,           # Moltres, Articuno, Zapdos
    "basep-49": 2, "basep-34": 1, "basep-53": 1},          # Snorlax, Entei, Suicune
    ["Psychic", "Lightning"])

# Wandering Imakooky? (neo_places.py): the author's picks, Rocket's Snorlax, Dark Primeape, Dark Slowbro
# and Koga's Arbok with what they evolve from
NPC_DECKS["Imakooky?"] = _neo("standard", {"Rocket's Snorlax": 3, "Mankey": 4, "Dark Primeape": 3, "Slowpoke": 4,
                                          "Dark Slowbro": 2, "Koga's Ekans": 3, "Koga's Arbok": 2},
                              ["Fighting", "Psychic", "Grass"])

# the Old Temple's Scholar Ingrid (neo_places.py): Psychic, and Unown spelling LOCK and M
NPC_DECKS["Scholar Ingrid"] = _neo("standard", {"Natu": 4, "Xatu": 3, "Girafarig": 2, "Misdreavus": 2, "Smoochum": 2,
                                               "Jynx": 2, "Unown [L]": 1, "Unown [O]": 1, "Unown [C]": 1,
                                               "Unown [K]": 1, "Unown [M]": 1}, ["Psychic"])

# Gull Pier's optional duellists (neo_places.py)
NPC_DECKS.update({
    "Fisher Ned": _neo("standard", {"Magikarp": 4, "Gyarados": 2, "Goldeen": 3, "Seaking": 2, "Remoraid": 3,
                                    "Octillery": 2, "Qwilfish": 2}, ["Water"]),
    "Sailor Bea": _neo("standard", {"Lapras": 2, "Mantine": 2, "Tentacool": 3, "Tentacruel": 2, "Staryu": 3,
                                    "Starmie": 2, "Corsola": 2, "Marill": 2, "Azumarill": 1}, ["Water"]),
})

FF_TABLE_TWO = ("Sarah", "Shar", "Cam", "Phil")
NPC_DECKS.update(FF_BASE)
BOSSES |= {"Malinda"}
BOSS_TITLE["Malinda"] = "FF LEADER"

# ---------------------------------------------------------------- the post-game (postgame.py)
# Malinda's class in the Challenge Hall: she is the best duellist in the game (user, 2026-12-09), so
# her teacher deck is the strongest of all: her story haymaker, every forbidden card she likes, and the
# four Pokemon-ex she stole. tools/malinda_bench.py (hard, the 20 toughest duellists, both seats):
#   60 a side: Teacher 949/1200 = 79%, Malinda 943/1200 = 78%, Malinda (Dome) 71%, Celeste 39%
#   30 a side: Teacher 482/600 = 80% (497/600 = 82% under its --try seeds), Malinda 77%, Dome 70%
#   with 4 Pokemon-ex Malinda's story list reaches 490/600 = 81% (--try "Malinda + ex")
# Best of about 30 lists tried (more energy, Focus Band, Fire, Lass, Scoop Up, legends, past four copies
# of forbidden cards): all 69-82%, so the "hard" AI, not the list, is the ceiling.
NPC_DECKS["Malinda (Teacher)"] = ("hard", {
    "Hitmonchan": 4, "Electabuzz": 4, "Scyther": 3, "Rocket's Hitmonchan": 1,
    "Computer Search": 3, "Professor Oak": 2, "Bill": 3, "Gust of Wind": 4, "Energy Removal": 4,
    "Super Energy Removal": 2, "PlusPower": 2, "Pokémon-ex": 4,
    "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8, "Sprout Tower": 1, "Narrow Gym": 1})
BOSSES |= {"Malinda (Teacher)"}
# The Troopers in the Lakeside Hall: no limit on forbidden cards.
NPC_DECKS.update({
    "Red Trooper": _ff("hard", {"Charmander": 4, "Charmeleon": 2, "Charizard": 1, "Magmar": 3, "Moltres": 2,
                                  "Ponyta": 3, "Rapidash": 1}, ["Fire"],
                         {"Energy Removal": 2, "Gust of Wind": 2, "Professor Oak": 1, "Computer Search": 1}, DCE),
    "Blue Trooper": _ff("hard", {"Lapras": 3, "Articuno": 2, "Staryu": 4, "Starmie": 3, "Psyduck": 3,
                                   "Golduck": 2}, ["Water"],
                          {"Super Energy Removal": 2, "Gust of Wind": 2, "Professor Oak": 1, "Computer Search": 2,
                           "Lass": 1}, DCE),
    "Yellow Trooper": _ff("hard", {"Electabuzz": 4, "Zapdos": 2, "Pikachu": 4, "Raichu": 2, "Voltorb": 3,
                                     "Electrode": 1}, ["Lightning"],
                            {"Energy Removal": 3, "Gust of Wind": 2, "PlusPower": 2, "Imposter Oak's Revenge": 1},
                            DCE),
    # all three Rangers' powers (and weaknesses): strong, but Malinda's class is still the hardest duel
    "Pink Trooper": ("hard", {
        "Magmar": 3, "Moltres": 1, "Lapras": 2, "Articuno": 1, "Electabuzz": 4, "Zapdos": 1, "Scyther": 3,
        "Computer Search": 2, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 3, "Energy Removal": 3,
        "Super Energy Removal": 2, "PlusPower": 3, "Switch": 1,
        "Double Colorless Energy": 4, "Fire Energy": 7, "Water Energy": 6, "Lightning Energy": 8}),
})
BOSSES |= {"Red Trooper", "Blue Trooper", "Yellow Trooper", "Pink Trooper"}


# ---------------------------------------------------------------- Grandmaster Stadium (Part B, section 5)
# The four Neo Grandmasters and their legendaries; any order. The first win over each gives a pack
# with one copy of every card of their legendary (NEO_LEGENDS).
NEO_GRANDMASTERS = ("Krona", "Merle", "Lucky", "Maggus")
NEO_LEGENDS = {"Krona": ("Raikou",), "Merle": ("Suicune",), "Lucky": ("Entei",), "Maggus": ("Lugia", "Ho-oh")}
NPC_DECKS.update({
    "Krona": _neo("hard", {"Raikou": 2, "Pikachu": 4, "Raichu": 2, "Mareep": 4, "Flaaffy": 3, "Ampharos": 2,
                           "Elekid": 2, "Electabuzz": 2}, ["Lightning"], DCE),
    "Merle": _neo("hard", {"Suicune": 2, "Totodile": 4, "Croconaw": 3, "Feraligatr": 2, "Marill": 3,
                           "Azumarill": 2, "Lapras": 2}, ["Water"], DCE),
    "Lucky": _neo("hard", {"Entei": 2, "Cyndaquil": 4, "Quilava": 3, "Typhlosion": 2, "Houndour": 3, "Houndoom": 2,
                           "Unown [A]": 1, "Unown [E]": 1, "Unown [N]": 1, "Unown [T]": 1, "Unown [I]": 1},
                  ["Fire"]),
    "Maggus": _neo("hard", {"Lugia": 2, "Ho-oh": 2, "Natu": 3, "Xatu": 2, "Murkrow": 3, "Misdreavus": 3,
                            "Sneasel": 2}, ["Psychic", "Fire"], {"Darkness Energy": 4}),
})
BOSSES |= set(NEO_GRANDMASTERS)
BOSS_TITLE.update({n: "GRANDMASTER" for n in NEO_GRANDMASTERS})


def legend_pack(name):
    """Every card of a Grandmaster's legendary, one copy each (card ids)."""
    names = NEO_LEGENDS[name]
    return sorted(cid for cid, c in CARDS.items() if c.name in names)


def neo_medals(beaten):
    """Neo clubs whose Club Leader the player has beaten, in club order."""
    return [club for club, (_m, leader) in NEO_CLUBS.items() if leader in beaten]


def neo_members_left(club, beaten):
    return [n for n in NEO_CLUBS[club][0] if n not in beaten]

def cup_opponents(rng=random):
    """Two club members for the early rounds (never the same club twice), then the Cup champion."""
    clubs = rng.sample(list(CLUBS), 2)
    return [rng.choice(CLUBS[c][0]) for c in clubs] + [CUP_CHAMPION]


def medals(beaten):
    """Clubs whose master the player has beaten, in club order."""
    return [club for club, (_m, master) in CLUBS.items() if master in beaten]


def members_left(club, beaten):
    return [n for n in CLUBS[club][0] if n not in beaten]

# the sets on sale and in boosters around the island (Gym Heroes and Gym Challenge too since Phase 9)
TCG_ISLAND_SETS = ("base1", "base2", "base3", "base4", "base5", "gym1", "gym2",
                   "neo1", "neo2", "neo3", "neo4", "si1", "basep")
# Powerful cards only the Forbidden Faction uses; they never come out of the island's boosters.
FORBIDDEN = {"Energy Removal", "Super Energy Removal", "Computer Search", "Gust of Wind", "Professor Oak",
             "Imposter Oak's Revenge", "Lass"}


def unlimited():
    """Unlimited mode (options.py, after the credits): 0 Off, 1 Symmetric, 2 Asymmetric."""
    try:
        import options
        return options.unlimited_mode()
    except Exception:
        return 0


def in_boosters(card):
    """Whether a card can be offered by boosters and Charity."""
    from tcg.cards import JAY_GIFTS
    return card.id not in JAY_GIFTS and (card.name not in FORBIDDEN or bool(unlimited()))


def player_copy_limit(card):
    """What the deck editor allows of a card: forbidden cards none with Unlimited mode off, as many
    as you own with it on ("no limits"); anything else as copy_limit."""
    if card.name in FORBIDDEN:
        return None if unlimited() else 0
    return copy_limit(card)


def forbidden_sit_out(deck):
    """A deck {name or id: copies} with its forbidden cards swapped for basic energy of its main
    type (Unlimited mode: the player's with it off, the CPU's on Asymmetric)."""
    out, gone = {}, 0
    for k, n in (deck_list(deck) if isinstance(deck, str) else deck).items():
        c = CARDS.get(k) or CARDS.get(BY_NAME.get(k))
        if c is not None and c.name in FORBIDDEN:
            gone += n
        else:
            out[k] = out.get(k, 0) + n
    if gone:
        energy = {}
        for k, n in out.items():
            c = CARDS.get(k) or CARDS.get(BY_NAME.get(k))
            if c is not None and c.kind == "energy" and not c.special:
                energy[k] = energy.get(k, 0) + n
        main = max(energy, key=energy.get) if energy else "Colorless Energy"
        if main not in CARDS and main not in BY_NAME:
            main = "Fire Energy"
        out[main] = out.get(main, 0) + gone
    return out


def progress(beaten):
    """How far the player has come: medals from TCG Island and Neo Continent, 0 to 16."""
    return len(medals(beaten)) + len(neo_medals(beaten))


def duel_rules(player_deck, opponent_deck, difficulty):
    """The decks and the CPU's difficulty a duel really uses, after Unlimited mode and the Grand
    Master level (duel.Context.start)."""
    import options
    mode = unlimited()
    if mode == 0:
        player_deck = forbidden_sit_out(player_deck)
    elif mode == 2:
        opponent_deck = forbidden_sit_out(opponent_deck)
    return player_deck, opponent_deck, difficulty


def booster(typ, size=9, rng=random):
    """A booster pack of TCG Island cards leaning to `typ`: no doubles, no forbidden cards."""
    pool = [k for k, c in CARDS.items() if c.set in TCG_ISLAND_SETS and in_boosters(c) and c.kind != "energy"]
    by_name = {}
    for k in pool:
        by_name.setdefault(CARDS[k].name, k)
    pool = list(by_name.values())
    typed = [k for k in pool if CARDS[k].kind == "pokemon" and CARDS[k].type == typ]
    other = [k for k in pool if CARDS[k].kind == "pokemon" and CARDS[k].type == "Colorless"]
    trainers = [k for k in pool if CARDS[k].kind == "trainer"]
    picks = rng.sample(typed, min(5, len(typed))) + rng.sample(other, 2) + rng.sample(trainers, 2)
    return picks[:size]


# Economy rules are shared by the shop, NPCs, story rewards and tournaments.
import economy as _economy

BOX_PACKS = _economy.BOX_PACKS


def duel_role(name):
    if name == "Rolando":
        return "rival"
    if name in (CHAMPION, CUP_CHAMPION, "Malinda"):
        return "champion"
    if name in GRAND_MASTERS or name in NEO_GRANDMASTERS:
        return "grand_master"
    if name in MASTERS or name in NEO_MASTERS:
        return "club_master"
    if name in ("Imakooky?", "Jumbo Stevo", "Pink Trooper", "Mason", "Mirror Mark", "RedVelvetBite"):
        return "secret"
    return "standard"


def win_coins(name, rematch=False, pd=None, *, role=None):
    return _economy.victory(role or duel_role(name), rematch, pd)


def loss_coins(pd=None):
    return _economy.defeat(pd)


OLDER_SET_DISCOUNT = 20


def shop_discount(sid, pd=None):
    """Older unlocked groups go on sale once a newer group joins the shop."""
    if pd is None or sid not in SET_GROUP or not set_open(sid, pd.beaten):
        return 0
    group = SET_GROUP[sid]
    return OLDER_SET_DISCOUNT if any(
        set_open(other, pd.beaten) and other_group > group
        for other, other_group in SET_GROUP.items()
    ) else 0


def pack_price(sid, pd=None):
    return (_economy.pack_price(pd) * (100 - shop_discount(sid, pd)) + 50) // 100


def box_price(sid, pd=None):
    return (_economy.box_price(pd) * (100 - shop_discount(sid, pd)) + 50) // 100


SET_NAMES = {"base1": "Base Set", "base2": "Jungle", "base3": "Fossil", "base4": "Base Set 2",
             "base5": "Team Rocket", "gym1": "Gym Heroes", "gym2": "Gym Challenge", "neo1": "Neo Genesis",
             "neo2": "Neo Discovery", "neo3": "Neo Revelation", "neo4": "Neo Destiny", "si1": "Southern Islands",
             "basep": "Black Star Promos"}
# what a set's pack holds: 1 rare, 3 uncommons, 5 commons (a short rarity is made up from the next)
PACK_SLOTS = (("rare", 1), ("uncommon", 3), ("common", 5))


def playable(card):
    """False for a Pokemon whose earlier stage isn't in the game yet (it could never be played)."""
    while card.kind == "pokemon" and card.evolvesFrom:
        prev = BY_NAME.get(card.evolvesFrom)
        if prev is None:
            return False
        card = CARDS[prev]
    return True


def set_booster(set_id, rng=random):
    """A booster pack of one set: its rare, uncommons and commons; no doubles, no basic energy,
    no forbidden cards."""
    pool = [k for k, c in CARDS.items() if c.set == set_id and in_boosters(c)
            and not (c.kind == "energy" and not c.special)
            and playable(c)]
    by_rarity = {r: [k for k in pool if CARDS[k].rarity == r] for r, _n in PACK_SLOTS}
    picks, short = [], 0
    for r, n in PACK_SLOTS:
        left = [k for k in by_rarity[r] if k not in picks]
        take = rng.sample(left, min(n + short, len(left)))
        short = n + short - len(take)
        picks += take
    if short:      # a tiny set: whatever is left, any rarity
        left = [k for k in pool if k not in picks]
        picks += rng.sample(left, min(short, len(left)))
    return picks


def pack_set(pack):
    """The set a pack's cards come from (the most common one)."""
    count = {}
    for cid in pack:
        count[CARDS[cid].set] = count.get(CARDS[cid].set, 0) + 1
    return max(count, key=count.get) if count else None


# ---------------------------------------------------------------- sets opened by medals
# The better sets only come out once the player has earned enough medals, so the strong cards
# can't be had at the start. (which medals, how many, the sets it opens)
SET_UNLOCKS = (
    ("island", 0, ("base1", "base4")),
    ("island", 2, ("base2",)),
    ("island", 4, ("base3",)),
    ("island", 6, ("base5",)),
    ("island", 8, ("gym1", "gym2", "si1")),
    ("neo", 2, ("neo1",)),
    ("neo", 4, ("neo2",)),
    ("neo", 6, ("neo3",)),
    ("neo", 8, ("neo4", "basep")),
)
SET_NEEDS = {sid: (kind, n) for kind, n, sids in SET_UNLOCKS for sid in sids}
SET_GROUP = {sid: i for i, (_, _, sids) in enumerate(SET_UNLOCKS) for sid in sids}


def medal_counts(beaten):
    return len(medals(beaten)), len(neo_medals(beaten))


def set_open(set_id, beaten):
    kind, n = SET_NEEDS.get(set_id, ("island", 0))
    island, neo = medal_counts(beaten)
    return (island if kind == "island" else neo) >= n


def open_sets(beaten):
    """The sets the player can get packs of, in the shop's order. None: all of them (tools)."""
    if beaten is None:
        return list(TCG_ISLAND_SETS)
    return [sid for sid in TCG_ISLAND_SETS if set_open(sid, beaten)]


def needs_text(set_id):
    kind, n = SET_NEEDS.get(set_id, ("island", 0))
    return "%d %smedals" % (n, "Neo " if kind == "neo" else "")


def newly_opened(before, after):
    """Sets that the medal just won opened: open with `after` (beaten) but not with `before`."""
    return [sid for sid in TCG_ISLAND_SETS if set_open(sid, after) and not set_open(sid, before)]


def random_set_booster(rng=random, beaten=None):
    """A pack of one of the sets the player has opened (pd.beaten), any of them alike."""
    return set_booster(rng.choice(open_sets(beaten)), rng)


def pack_label(set_ids):
    """'a Fossil booster pack' / '3 booster packs (2 Base Set, 1 Jungle)' for the reward text."""
    if len(set_ids) == 1:
        name = SET_NAMES[set_ids[0]]
        return ("an " if name[0] in "AEIOU" else "a ") + name + " booster pack"
    count = {}
    for sid in set_ids:
        count[sid] = count.get(sid, 0) + 1
    if len(count) == 1:
        return "%d %s booster packs" % (len(set_ids), SET_NAMES[set_ids[0]])
    parts = ", ".join("%d %s" % (n, SET_NAMES[k]) for k, n in count.items())
    return "%d booster packs (%s)" % (len(set_ids), parts)


def copy_limit(card):
    """Most cards: 4 of a name. A Shining Pokemon and Miracle Energy: 1 per deck (Neo Revelation
    and Neo Destiny rules). Basic Energy: no limit (None)."""
    if card.kind == "energy" and not card.special:
        return None
    if card.name.startswith("Shining ") or card.name == "Miracle Energy":
        return 1
    return 4


def deck_rule_errors(ids):
    """Cards over their copy limit in a deck {card id: copies}."""
    count = {}
    for k, n in ids.items():
        count[CARDS[k].name] = count.get(CARDS[k].name, 0) + n
    return [name for name, n in count.items() if copy_limit(CARDS[BY_NAME[name]]) is not None and n > copy_limit(CARDS[BY_NAME[name]])]


def check():
    for name, (_t, d) in STARTERS.items():
        assert sum(deck_list(d).values()) == 60, (name, sum(deck_list(d).values()))
    for name, (_diff, d) in NPC_DECKS.items():
        assert sum(deck_list(d).values()) == 60, (name, sum(deck_list(d).values()))
        assert not deck_rule_errors(deck_list(d)), (name, deck_rule_errors(deck_list(d)))
    for name in CLUB_OF:
        assert name in NPC_DECKS, name
    for name, (_diff, d) in NPC_DECKS.items():
        for card, n in (d.items() if isinstance(d, dict) else ()):
            assert n > 0, (name, card)


check()


# lounge regulars who play a casual duel (user, 2026-12-16): easy decks of their club's type, a way to
# earn coins between the club members
LOUNGE_DUELLISTS = {
    "Old Sparring Sam": _neo("easy", {"Machop": 4, "Machoke": 2, "Mankey": 4, "Primeape": 2, "Hitmonchan": 2,
                                      "Onix": 2, "Rattata": 3}, ["Fighting"]),
    "Charcoal Cole": _neo("easy", {"Charmander": 4, "Charmeleon": 2, "Ponyta": 4, "Rapidash": 2, "Vulpix": 3,
                                   "Doduo": 3}, ["Fire"]),
    "Clover": _neo("easy", {"Bulbasaur": 4, "Ivysaur": 2, "Oddish": 4, "Gloom": 2, "Weedle": 3, "Kakuna": 2,
                          "Pidgey": 2}, ["Grass"]),
    "Static Stella": _neo("easy", {"Pikachu": 4, "Raichu": 1, "Voltorb": 4, "Electrode": 2, "Magnemite": 3,
                                   "Rattata": 3}, ["Lightning"]),
    "Spoon Bender Sid": _neo("easy", {"Abra": 4, "Kadabra": 2, "Drowzee": 4, "Jynx": 2, "Gastly": 3,
                                      "Meowth": 2}, ["Psychic"]),
    "Boulder Bea": _neo("easy", {"Geodude": 4, "Graveler": 2, "Onix": 3, "Sandshrew": 4, "Sandslash": 2,
                                 "Diglett": 2}, ["Fighting"]),
    "Beaker Ben": _neo("easy", {"Grimer": 4, "Koffing": 4, "Weezing": 2, "Magnemite": 3, "Porygon": 2,
                                "Voltorb": 2}, ["Grass", "Lightning"]),
    "Diver Dex": _neo("easy", {"Squirtle": 4, "Wartortle": 2, "Staryu": 4, "Starmie": 2, "Magikarp": 3,
                               "Psyduck": 2}, ["Water"]),
}
NPC_DECKS.update(LOUNGE_DUELLISTS)


# Rolando, the rival (user, 2026-12-16): a sudden challenge in a club lobby once you have 2 and then 5
# medals (rival.py), the second duel tougher. pd.beaten["Rolando"] counts the wins over him.
RIVAL_AT = (2, 5)
RIVAL_DECKS = [
    _neo("standard", {"Charmander": 4, "Charmeleon": 2, "Squirtle": 4, "Wartortle": 2, "Pidgey": 3,
                      "Pidgeotto": 2}, ["Fire", "Water"]),
    _neo("hard", {"Squirtle": 4, "Wartortle": 3, "Blastoise": 2, "Growlithe": 3, "Arcanine": 2, "Dratini": 2,
                  "Dragonair": 1, "Dragonite": 1, "Snorlax": 1}, ["Water", "Fire"],
         {"Double Colorless Energy": 4}),
]

# Validated Very Hard story lists. Card IDs keep the exact print tested.
_ROLANDO_2_VERY_HARD = {
    "base1-63": 4, "base1-42": 2, "base1-2": 2, "base1-28": 4, "base1-26": 1,
    "base1-91": 4, "base1-90": 1, "base1-94": 1, "base1-84": 3, "base1-95": 3,
    "base1-81": 2, "base4-121": 2, "base1-96": 2, "base1-102": 9, "base1-98": 7,
    "base3-10": 2, "base3-39": 1, "gym2-116": 3, "base4-106": 3, "neo1-96": 2, "neo1-93": 2,
}
_MASON_WATER_VERY_HARD = {
    "base1-63": 2, "base1-42": 2, "base1-2": 2, "base3-10": 4, "base1-65": 3,
    "base1-41": 3, "base1-91": 4, "base1-84": 1, "base1-95": 3, "base4-121": 2,
    "base1-102": 18, "base1-96": 2, "gym2-116": 3, "base4-106": 3,
    "neo1-96": 2, "neo1-93": 2, "base1-81": 2, "base3-59": 2,
}


def story_deck_override(name, level, raw, encounter):
    """Replace only the tested authored encounters, never a custom deck."""
    if level == "veryhard":
        if name == "Rolando" and raw == RIVAL_DECKS[1][1]:
            return dict(_ROLANDO_2_VERY_HARD)
        if encounter == "mason_story" and raw == MASON_DECKS["water"][1]:
            return dict(_MASON_WATER_VERY_HARD)
    return None


# Separate postgame list: it must never replace either mandatory rival deck.
RIVAL_CLASSROOM_ENCOUNTER = "rolando_classroom"
RIVAL_CLASSROOM_DECK = ("hard", {
    "gym2-15": 4, "base1-20": 4, "base2-10": 4, "base2-47": 2, "base1-91": 4,
    "neo1-96": 2, "base4-106": 2, "gym2-116": 2, "base1-84": 4, "neo1-93": 3,
    "base1-95": 3, "gym1-103": 3, "neo4-99": 1, "base1-100": 18, "base1-96": 4,
})

def rival_due(beaten):
    """Which of Rolando's duels is waiting (0, 1, 2), or None."""
    won = beaten.get("Rolando", 0)
    if won < len(RIVAL_AT) and len(medals(beaten)) >= RIVAL_AT[won]:
        return won
    return None
