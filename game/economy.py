"""Prices and rewards for the campaign economy. Coins, never deck/AI rules."""

# (pack price, starting coins, first win, rematch win, loss)
DIFFICULTY = {
    "easy":      (200, 600, 210, 150, 40),
    "normal":    (300, 450, 155, 120, 20),
    "hard":      (400, 400, 135, 100, 10),
    "veryhard":  (450, 450, 160, 130, 0),
    "imakooky":  (600, 600, 150, 120, 0),
}

# Percentage, first win / rematch. Keeps coin rounding deterministic.
DUELLIST_MULTIPLIER = {
    "standard": (100, 100),
    "rival": (125, 115),
    "club_master": (150, 125),
    "grand_master": (200, 150),
    "champion": (300, 200),
    "secret": (250, 150),
}
BOX_PACKS = 36
# Target about 2 / 6 / 9 / 10 / 13 first NPC wins after the starting purse.
BOX_PRICES = {"easy": 1000, "normal": 1350, "hard": 1600, "veryhard": 2000, "imakooky": 2500}
TOURNAMENTS = {
    "cup": (("standard", "standard", "champion"), 2),
    "dome": (("grand_master",) * 4 + ("champion",), 3),
}
FIRST_CLEAR_BOOSTERS = {"imakooky": 1, "teacher": 3, "trooper": 2, "pink_trooper": 4}
TRADE_GIVE = 5
TRADE_WINS = 3
NEO_ENERGY_GIFT = 20  # one-time airport gift: 20 Metal and 20 Darkness


def rate(pd=None):
    import difficulty
    return DIFFICULTY[difficulty.current(pd)]


def starting_coins(pd=None):
    return rate(pd)[1]


def pack_price(pd=None):
    return rate(pd)[0]


def box_price(pd=None, packs=BOX_PACKS):
    import difficulty
    price = BOX_PRICES[difficulty.current(pd)]
    return (price * packs + BOX_PACKS // 2) // BOX_PACKS


def victory(role="standard", rematch=False, pd=None):
    base = rate(pd)[3 if rematch else 2]
    pct = DUELLIST_MULTIPLIER[role][int(bool(rematch))]
    return (base * pct + 50) // 100


def defeat(pd=None):
    return rate(pd)[4]


def tournament(kind, first, pd=None):
    roles, packs = TOURNAMENTS[kind]
    return sum(victory(role, not first, pd) for role in roles), (packs if first else 0)


def reserved(pd, cid):
    """Copies shared across saved decks: reserve the largest usage, not the sum."""
    decks = [getattr(pd, "deck", {}), *getattr(pd, "decks", [])]
    return max((deck.get(cid, 0) for deck in decks), default=0)
