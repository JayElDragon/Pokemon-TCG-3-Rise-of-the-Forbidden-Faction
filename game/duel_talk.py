"""Mid-duel talking: club leaders, Grand Masters, Neo leaders, the champions and Malinda say a line at the turning
points of the duel (start, when they lose a Pokemon, when they knock one of yours out, when they are about to win
or lose). Ordinary duellists stay quiet. Lines are short, all-ages, and in English (the game's language).

who(name) -> a key into LINES, or None for a duellist who doesn't talk.
line(key, moment, rnd) -> a line, or None.
"""
import random

import tcg_decks

LINES = {
    "malinda": {
        "start": ["The Forbidden Faction will own every card on this island!", "Let's see what Mason taught you."],
        "lost_mon": ["This isn't over yet!", "Hmph. A lucky draw.", "You'll pay for that one!"],
        "took_mon": ["Ha! Is that all you've got?", "One more for the Faction!"],
        "near_win": ["Just one more card and it's mine!"],
        "near_loss": ["No... the Faction can't lose to a kid!", "I'm not finished!"],
    },
    "grand": {
        "start": ["Show me the duelist who beat every club.", "A Grand Master doesn't hold back."],
        "lost_mon": ["Impressive. But this isn't over yet!", "So you can hit back. Good."],
        "took_mon": ["Read the board better than that.", "That's the gap between us."],
        "near_win": ["The last Prize is calling my name."],
        "near_loss": ["You've earned my respect... but I won't give up!"],
    },
    "leader": {
        "start": ["Welcome to my club! Show me your best deck!", "A medal duel! Let's make it a good one."],
        "lost_mon": ["This isn't over yet!", "Not bad! But I've got more!", "Ouch! You're good."],
        "took_mon": ["That's how we duel in my club!", "Got you!"],
        "near_win": ["One more Prize and the medal stays here!"],
        "near_loss": ["Hang on, I can still turn this around!", "Whoa, you're really pushing me!"],
    },
    "boss": {
        "start": ["So you made it this far. Let's duel!"],
        "lost_mon": ["This isn't over yet!", "Hmm, not bad."],
        "took_mon": ["Too slow!", "Down it goes!"],
        "near_win": ["The end is near for you!"],
        "near_loss": ["I won't go down that easily!"],
    },
}


def who(name):
    name = name or ""
    if name.startswith("Malinda"):
        return "malinda"
    if name in tcg_decks.GRAND_MASTERS or name in getattr(tcg_decks, "NEO_GRANDMASTERS", ()):
        return "grand"
    if name in tcg_decks.MASTERS or name in getattr(tcg_decks, "NEO_MASTERS", {}):
        return "leader"
    if name in tcg_decks.BOSSES:
        return "boss"
    return None


def line(key, moment, rnd=random):
    opts = LINES.get(key, {}).get(moment)
    return rnd.choice(opts) if opts else None
