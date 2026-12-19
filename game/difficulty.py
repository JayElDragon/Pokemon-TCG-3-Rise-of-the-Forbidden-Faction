"""The game's difficulty, picked on New Game (user, 2026-12-16): Easy, Normal, Hard, Very Hard and Imakooky?.

It lives in the save (event_flags["difficulty"]) and changes:
- the coins a duel pays and the shop prices (economy.py);
- CPU planning, its chance of a reasonable slip per turn, and deck consistency.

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
    "hard": "Smarter duellists. At least 5 Prize cards per duel.",
    "veryhard": "Tougher decks. At least 5 Prize cards per duel.",
    "imakooky": "The strongest opponents. Every duel has 6 Prize cards.",
    "locked": "Finish the game once to unlock it.",
}

PD = None          # the player data in play (overworld.Context sets it)


def current(pd=None):
    pd = pd or PD
    d = (pd.event_flags.get("difficulty") if pd is not None else None) or "normal"
    return d if d in ORDER else "normal"


def duel_prize_count(level, encounter_count):
    """Preserve six-prize bosses and raise shorter matches on harder settings."""
    if level == "imakooky":
        return 6
    if level in ("hard", "veryhard"):
        return max(5, encounter_count)
    return encounter_count


def name(pd=None):
    return NAMES[current(pd)]


def imakooky(pd=None):
    return current(pd) == "imakooky"


def lower(pd, d=-1):
    """Options: one step easier (never harder). True if it changed."""
    k = ORDER.index(current(pd))
    if d != -1 or k == 0:            # one step left at a time; Right or A never raise it
        return False
    pd.event_flags["difficulty"] = ORDER[k - 1]
    import achievements
    achievements.lower_difficulty(pd)
    return True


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
    import achievements
    achievements.cleared(pd)
    try:
        with open(_marks_file(), "w", encoding="utf8") as f:
            json.dump(m, f)
    except OSError:
        pass
