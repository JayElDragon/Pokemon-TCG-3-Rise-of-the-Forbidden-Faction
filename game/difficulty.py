"""The game's difficulty, picked on New Game (user, 2026-12-16): Easy, Normal, Hard, Very Hard and Imakooky?.

It lives in the save (event_flags["difficulty"]) and changes:
- the coins a duel pays (tcg_decks.win_coins and friends) and the shop's prices (tcg_decks.pack_price);
- how often the CPU slips and when it starts playing its "hard" game (tcg_decks.ai_slip);
- Imakooky? only: the CPU needs one Prize card less, a lost duel pays nothing and a rematch pays nothing.

Options can lower it, never raise it. Imakooky? is locked until the game has been finished once.
Finishing on Very Hard or Imakooky? leaves a mark on the title screen (marks file, any save slot).
"""
import json
import os

ORDER = ["easy", "normal", "hard", "veryhard", "imakooky"]
NAMES = {"easy": "Easy", "normal": "Normal", "hard": "Hard", "veryhard": "Very Hard", "imakooky": "Imakooky?"}
HELP = {
    "easy": "Duellists go easy. Duels pay more, cards cost less.",
    "normal": "The game as it was made to be played.",
    "hard": "Duellists learn fast. Less pay, dearer cards.",
    "veryhard": "Every duellist plays their best. Coins are tight.",
    "imakooky": "CPU needs 1 less Prize. Losses and rematches pay 0!",
    "locked": "Finish the game once to unlock it.",
}
COINS = {"easy": 1.5, "normal": 1.0, "hard": 0.8, "veryhard": 0.6, "imakooky": 0.5}
PRICES = {"easy": 0.8, "normal": 1.0, "hard": 1.1, "veryhard": 1.25, "imakooky": 1.5}

PD = None          # the player data in play (overworld.Context sets it)


def current(pd=None):
    pd = pd or PD
    d = (pd.event_flags.get("difficulty") if pd is not None else None) or "normal"
    return d if d in ORDER else "normal"


def name(pd=None):
    return NAMES[current(pd)]


def coins(n, pd=None):
    """A coin reward at this difficulty, rounded to tens."""
    return int(round(n * COINS[current(pd)] / 10.0)) * 10


def price(n, pd=None):
    return int(round(n * PRICES[current(pd)] / 10.0)) * 10


def imakooky(pd=None):
    return current(pd) == "imakooky"


def lower(pd, d=-1):
    """Options: one step easier (never harder). True if it changed."""
    k = ORDER.index(current(pd))
    if d != -1 or k == 0:            # one step left at a time; Right or A never raise it
        return False
    pd.event_flags["difficulty"] = ORDER[k - 1]
    return True


def ai_slip(difficulty, prog, pd=None):
    """(CPU level, how often it plays a decent move that isn't its best) for a duellist of this level, after
    `prog` medals. Normal is the old curve (user, 2026-12-15); the others move it."""
    d = current(pd)
    leader = difficulty == "hard"
    if d in ("veryhard", "imakooky"):
        return "hard", 0.0
    if prog is None:
        if d == "easy":
            return ("hard", 0.3) if leader else ("standard", 0.5)
        return difficulty, (0.3 if difficulty == "easy" else 0.0)
    if d == "easy":
        if leader:
            return "hard", 0.30
        return "standard", max(0.2, 0.60 - 0.03 * prog)
    if d == "hard":
        if leader or prog >= 6:
            return "hard", 0.0
        return "standard", max(0.0, 0.25 - 0.05 * prog)
    if leader:
        return "hard", max(0.0, 0.18 - 0.04 * prog)
    if prog >= 12:
        return "hard", 0.0
    return "standard", max(0.0, 0.45 - 0.05 * prog)


# ---------------------------------------------------------------- title screen marks (every save slot)
def _marks_file():
    import player
    return os.path.join(os.path.dirname(player.SAVE_FILE), ".pokemon_tcg_gb3_marks.json")


def marks():
    try:
        with open(_marks_file(), encoding="utf8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError):
        return {}


def unlocked_imakooky():
    """Imakooky? opens once the game has been finished, on any slot (saves from before the marks count too)."""
    if marks().get("cleared"):
        return True
    import player
    for i in range(player.SLOTS):
        s = player.slot_info(i)
        if s and s["cleared"]:
            return True
    return False


def finished(pd):
    """The credits are over: remember it for the title screen."""
    m = marks()
    m["cleared"] = True
    d = current(pd)
    if d in ("veryhard", "imakooky"):
        m["veryhard"] = True
    if d == "imakooky":
        m["imakooky"] = True
    pd.event_flags["cleared_" + d] = True
    try:
        with open(_marks_file(), "w", encoding="utf8") as f:
            json.dump(m, f)
    except OSError:
        pass
