"""Turns the engine's (key, params) log lines and labels into English text."""
import json
import os
import re

from .cards import DATA

STRINGS = json.load(open(os.path.join(DATA, "strings.json"), encoding="utf8"))

# Names used in the log for the two sides; the duel screen sets the opponent's name.
NAMES = {0: "You", 1: "Opponent"}

# Characters the Pokemon Emerald font can't draw.
_FIX = {"×": "x", "—": "-", "–": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "…": "...",
        "→": "->", "é": "e", "★": "*", "−": "-", "©": "(c)", "∞": "--"}


def clean(s):
    return "".join(_FIX.get(ch, ch) for ch in s)


def card_name(c):
    if c.kind == "energy" and not c.special:
        return t("energy", {"t": t("type." + c.energyType)})
    return c.name


def resolve(v):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)) and not v:
        return ""
    if isinstance(v, list):
        return " (%s)" % ", ".join(t("note." + n["$note"]) for n in v)
    if isinstance(v, tuple):
        return t(v[0], v[1])
    if not isinstance(v, dict):
        return str(v)
    if "$card" in v:
        return card_name(v["$card"])
    if "$pl" in v:
        return NAMES[v["$pl"]]
    if "$st" in v:
        return t("st." + v["$st"])
    if "$coin" in v:
        return t("coin.h" if v["$coin"] else "coin.t")
    if "$type" in v:
        return t("type." + v["$type"])
    if "$slot" in v:
        s = v["$slot"]
        return t("slot." + s[0], {"n": s[1] if len(s) > 1 else ""})
    if "$hidden" in v:
        return t("hidden")
    return str(v)


def t(key, params=None):
    params = params or {}
    s = STRINGS.get(key, key)
    if "Gary" in s:                        # the engine's strings name its opponent Gary: use the real one
        s = s.replace("Gary", NAMES[1])
    if s.startswith("{P}: {m}"):
        s = "{P}'s {m}" + s[len("{P}: {m}"):]
    s = re.sub(r"\{(\w+)\}", lambda m: resolve(params.get(m.group(1))), s)
    s = s.replace("You:", "You").replace("You's", "Your")
    return clean(s)


def label(lbl):
    """An action label (key, params) as text."""
    return t(lbl[0], lbl[1])
