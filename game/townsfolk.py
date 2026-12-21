"""People and things to read around TCG Island that aren't part of a club or a tournament:
the airport staff, the keeper of Ishihara's card library, the bookshelves and the statue.

StoryNPCs call these by name ("townsfolk.pilot"); the map objects in map_objects.py call
read_shelf / read_plaque.
"""
import random

import audio
import tcg_decks
import tournaments
from gauntlet import Gauntlet


def talk(npc, ic, lines, name=None):
    g = Gauntlet(ic)
    for line in lines:
        g.steps.append(g.say(line, name or npc.name, npc.portrait))
    g.start(npc)
    return g


# ---------------------------------------------------------------- airport
def gate_agent(npc, ic):
    pd = ic.player_data
    import mapinfo
    if mapinfo.neo_open(ic):
        lines = ["Flights are running again! Nadia's plane to Neo Continent leaves from the gate on the right."]
    elif pd.event_flags.get("champion"):
        lines = ["Good news, Champion! The airline says flights will start again very soon.",
                 "Everyone wants to see the duellist who took the Pokemon Dome. Ready for your fans abroad?"]
    else:
        lines = ["Welcome to TCG Island Airport! ...I'm afraid all flights are grounded for now.",
                 "Strange people in hoods were seen near the runway. Until the island is safe, nobody flies.",
                 "If you want to help, become strong enough that nobody on this island is afraid of them!"]
    talk(npc, ic, lines)


def next_goal(ic):
    """What the player should do next, as the pilot says it."""
    pd = ic.player_data
    got = tcg_decks.medals(pd.beaten)
    total = len(tcg_decks.CLUBS)
    if not pd.deck:
        return "First things first: get a deck from Dr. Mason at the lab, north of here."
    if len(got) < tcg_decks.CUP_MEDALS:
        missing = [c for c in tcg_decks.CLUBS if c not in got]
        return ("Start with the clubs. Beat every member of a club and its master gives you a medal. "
                "How about the %s Club?" % missing[0])
    if len(got) < total:
        missing = [c for c in tcg_decks.CLUBS if c not in got]
        line = "%d of %d medals. Still to get: %s. Get them all and the Pokemon Dome opens." % (
            len(got), total, ", ".join(missing))
        if not pd.event_flags.get("cup_wins"):
            line += " If you want a break from the clubs, Pip's Challenge Cup is open now."
        return line
    if not pd.event_flags.get("champion"):
        return ("All %d medals! The Pokemon Dome is open to you. Four Grand Masters and the Champion "
                "are waiting at the top." % total)
    if not pd.event_flags.get("midpoint"):
        return "You're the Champion now! The Herald at the Pokemon Dome was looking for you, though."
    return "The runway's clear. My next flight is to the Neo Continent."


def pilot(npc, ic):
    import mapinfo
    if mapinfo.neo_open(ic):
        import neo_flight
        neo_flight.boarding(ic, npc.name, npc.portrait)
        return
    talk(npc, ic, [
        "I'm Nadia, a pilot. Or I was, until they grounded my plane. Now I just watch duellists come and go.",
        next_goal(ic),
    ])


# ---------------------------------------------------------------- Ishihara's house
def librarian(npc, ic):
    """Tammy gives one pack per new medal, or just one secret pack on Imakooky."""
    pd = ic.player_data
    n = len(tcg_decks.medals(pd.beaten))
    given = pd.event_flags.get("tamsin_gifts", 0)
    g = Gauntlet(ic)
    say = lambda text: g.steps.append(g.say(text, npc.name, npc.portrait))
    import difficulty
    flags = pd.event_flags
    ng_plus = bool(flags.get("ng_plus"))
    if difficulty.imakooky(pd):
        if given:
            if flags.get("neo_arrived") or flags.get("nightmare_done"):
                say("Back from Neo? Tell me everything. Well, not all at once. This is still a library.")
            elif flags.get("jay_eight_medal_gift"):
                say("Jay gave you both cards? Don't tell him I said this, but he likes helping, too.")
            elif n >= 8:
                say("Eight medals! Before you catch that flight, go see Jay. He still has a card for you.")
            elif n >= 4:
                say("Look at those medals! Kit's been practicing. His bugs are banned from the bookshelves.")
            else:
                say("Another pack? What pack? I don't know what you're talking about.")
                say("But the rule books are free. Jay hasn't found a way to put those on hard mode.")
        else:
            say("Oh, it's you! I saved you a seat. Jay said no booster packs this time, by the way."
                if ng_plus else "Oh, you're back! Jay told me not to give you any more booster packs this time.")
            say("But I saved you one. Just one, okay? Don't tell Jay!")
            say("Open it when the music gets loud. He won't hear the wrapper.")

            def secret_gift(g2):
                if not pd.event_flags.get("tamsin_gifts", 0):
                    steps = tournaments.booster_steps(g2, ic, 1)
                    pd.event_flags["tamsin_gifts"] = 1
                    pd.event_flags["met_tamsin"] = True
                    audio.jingle("booster")
                    g2.insert(steps)
                    __import__("map_helpers").autosave(ic)

            g.steps.append(("call", secret_gift))
        g.start(npc)
        return
    if not pd.event_flags.get("met_tamsin"):
        pd.event_flags["met_tamsin"] = True
        if ng_plus:
            say("You're back! I kept a chair for you by the window.")
            say("Jay's still here. If he tells you it's a different song, don't believe him.")
            say("Bring me your club medals from this run. One booster for each new one.")
        else:
            say("Oh! A visitor. Welcome to Ishihara's house. He's travelling abroad, collecting cards, "
                "so I look after his library while he's gone.")
            say("That's Jay over there. He said he'd stay for one song. That was three days ago.")
            say("I thought a new club medal deserved a little something. Jay had spare packs, so we made a deal.")
            say("One booster for each new medal. What do you say?")
    if n > given:
        pd.event_flags["tamsin_gifts"] = n
        new = n - given

        def gift(g2):
            audio.jingle("booster")
            g2.insert(tournaments.booster_steps(g2, ic, new))
            __import__("map_helpers").autosave(ic)

        say("%s Here, %s for your trouble." % (
            "A new medal! Wonderful." if new == 1 else "%d new medals! Wonderful." % new,
            "a booster" if new == 1 else "%d boosters" % new))
        g.steps.append(("call", gift))
    elif n < len(tcg_decks.CLUBS):
        say("The books here are free to read. The rule books are on the shelves by the door. "
            "Come back when you win another medal!")
    else:
        say("Every medal on the island! Ishihara will want to hear all about you when he's back.")
    g.start(npc)


TIPS = [
    "\"Retreating costs Energy, but a Pokemon about to be knocked out is worth more on the Bench.\"",
    "\"Weakness doubles the damage. Put the right type in front and the duel is half won.\"",
    "\"A deck with too few Basic Pokemon will mulligan again and again. Twelve or more is safest.\"",
    "\"Evolve early! A Stage 1 Pokemon hits harder and takes more hits than its Basic form.\"",
    "\"Poison and Burn tick between turns. Sometimes the best attack is the one that waits.\"",
    "\"Energy attached to the Bench is never wasted. Get your next attacker ready before you need it.\"",
    "\"Bill draws two cards. In a slow deck, that's the difference between waiting and winning.\"",
    "\"Take all your Prize cards, or leave your opponent with no Pokemon in play.\"",
]

BOOKS = {
    "top": ("Rows and rows of card catalogues. One volume is open:", TIPS),
    "left": ("A shelf of duelling guides. You flip one open:", TIPS),
    "right": ("Old island newspapers. One headline catches your eye:", [
        "\"CHALLENGE CUP: VALERIA WINS AGAIN! Three years in a row!\"",
        "\"POKEMON DOME GRAND MASTERS: Who can climb the Dome stairs?\"",
        "\"HOODED STRANGERS SEEN AT NIGHT. Card shops report missing rare cards.\"",
        "\"AIRPORT CLOSED UNTIL FURTHER NOTICE.\"",
    ]),
}


def read_shelf(ic, which):
    intro, pages = BOOKS[which]
    g = Gauntlet(ic)
    g.steps.append(g.say(intro))
    g.steps.append(g.say(random.choice(pages)))
    g.start()


def read_plaque(ic):
    g = Gauntlet(ic)
    g.steps.append(g.say("A statue of a Pokemon, its paw raised in welcome. The plaque reads:"))
    g.steps.append(g.say("\"To every duellist who lands on TCG Island: every great deck began with a single card.\""))
    g.start()


# ---------------------------------------------------------------- club lounges
# Three visitors in each club lounge, so the rooms feel lived in (user, 2026-12-15).
# name: (sprite row on the GB2 sheet, lines)
LOUNGE_VISITORS = {
    "Fighting": [
        ("Big Fan Bo", 27, ["I come here every day to watch the club train. One day I'll be strong enough to join!",
                              "Fighting decks hit hard and early. Don't let a Machop grow up in front of you!"]),
        ("Kendo Kay", 16, ["The ring over there? Only club members may step in. I polish it anyway."]),
        ("Old Sparring Sam", 74, ["In my day we duelled with Base Set only. Hitmonchan carried me through three summers!"]),
    ],
    "Fire": [
        ("Ember Em", 7, ["It's always warm in here. The torches never go out, not even at night."]),
        ("Charcoal Cole", 25, ["Fire decks burn through Energy fast. Bring plenty, or you'll run cold in the middle of a duel."]),
        ("Sizzle Sue", 26, ["I traded my whole Water deck for one shiny fire card. Worth it!"]),
    ],
    "Grass": [
        ("Bud", 13, ["Smell that? Fresh flowers every morning. The club's leader waters them herself."]),
        ("Clover", 19, ["Grass decks are patient. Heal a little, poison a little, and wait for the right moment."]),
        ("Old Gardener Moss", 73, ["Sit down, rest your legs. There's no hurry in a garden."]),
    ],
    "Lightning": [
        ("Volt Vic", 4, ["Look at those lights go! They say the club's generator could power the whole island."]),
        ("Static Stella", 28, ["Lightning decks are quick. If you're slow to set up, you'll be shocked before you know it!"]),
        ("Watt", 52, ["I touched the doorknob and my hair stood up. I think I'm a Lightning type now."]),
    ],
    "Psychic": [
        ("Mystic Mo", 33, ["...I knew you would come in. I always know. Mostly."]),
        ("Spoon Bender Sid", 6, ["I bent a spoon once! ...With my hands. But I was thinking really hard."]),
        ("Seer Selma", 80, ["Psychic decks love a long game. Watch out for tricks that move damage around."]),
    ],
    "Rock": [
        ("Gravel Pete", 2, ["Every rock in this club has a name. That one's called Gerald."]),
        ("Boulder Bea", 60, ["Rock and Fighting decks can take a hit and keep going. Hard as stone!"]),
        ("Old Miner Mac", 72, ["I dug up a fossil card once. Turned out to be a bookmark. Still kept it."]),
    ],
    "Science": [
        ("Lab Rat Lou", 53, ["Shh! They're running an experiment in the back. Something about Energy that never runs out."]),
        ("Professor's Pupil Pia", 19, ["I'm studying which Trainer cards come up most. Bill wins by a mile!"]),
        ("Beaker Ben", 14, ["Poison, sleep, confusion... a Science deck is a whole chemistry set."]),
    ],
    "Water": [
        ("Splash Sami", 12, ["The pool in here is great after a long duel. Don't run on the wet floor though!"]),
        ("Diver Dex", 81, ["Water decks are calm, then all at once the wave comes. Lapras, Blastoise, splash!"]),
        ("Surfer Rae", 28, ["I came for the beach, I stayed for the cards."]),
    ],
}


def lounge_visitor(npc, ic):
    lines = next((l for n, _, l in LOUNGE_VISITORS.get(npc.club, []) if n == npc.name), ["Nice day for a duel!"])
    if npc.name in LOUNGE_TRADES:
        return lounge_trader(npc, ic)
    import tcg_decks
    if npc.name in tcg_decks.LOUNGE_DUELLISTS:          # this one plays: a casual duel, coins and a pack
        import map_helpers
        map_helpers.dialogue_duel(npc, ic, list(lines) + ["Fancy a friendly duel while you're here?"],
                                  name_text=npc.name, profile_image=getattr(npc, "portrait", None),
                                  player_won_text="Good game! Come back for a rematch anytime.",
                                  player_lost_text="Ha! The lounge has its sharks too. Try again!")
        return
    talk(npc, ic, lines)


# ---------------------------------------------------------------- lounge trades (user, 2026-12-16)
# one regular in each lounge swaps a card of the club's type for a spare copy of a common (any set);
# once each. Spare: owned and not in the deck.
LOUNGE_TRADES = {
    "Kendo Kay": ("base3-7", "Machop", 1),
    "Sizzle Sue": ("base1-36", "Charmander", 1),
    "Old Gardener Moss": ("base2-10", "Bulbasaur", 1),
    "Watt": ("base1-20", "Pikachu", 1),
    "Seer Selma": ("base2-6", "Abra", 1),
    "Old Miner Mac": ("base3-50", "Geodude", 1),
    "Lab Rat Lou": ("base1-39", "Grimer", 1),
    "Surfer Rae": ("base3-10", "Squirtle", 1),
}


def _spare_named(pd, name):
    from tcg.cards import CARDS
    from tcg import text as TX
    out = {}
    for cid, n in pd.card_pool.items():
        c = CARDS.get(cid)
        if c is not None and TX.clean(c.name) == name:
            from economy import reserved
            left = n - reserved(pd, cid)
            if left > 0:
                out[cid] = left
    return out


def lounge_trader(npc, ic):
    from tcg.cards import CARDS
    from tcg import text as TX
    pd = ic.player_data
    get, want, count = LOUNGE_TRADES[npc.name]
    get_name = TX.clean(CARDS[get].name)
    done = pd.event_flags.setdefault("lounge_trades", {})
    g = Gauntlet(ic)
    say = lambda t: g.say(t, npc.name, npc.portrait)
    if done.get(npc.name):
        g.steps.append(say("That %s is in good hands with you. Thanks again for the trade!" % get_name))
        g.start(npc)
        return
    g.steps.append(say("I'm looking for a copy of %s. Will you trade it for my %s?" % (want, get_name)))

    def answer(gt, yes):
        if not yes:
            gt.insert([say("No worries. The offer stands!")])
            return
        have = _spare_named(pd, want)
        if sum(have.values()) < count:
            gt.insert([say("Oh, you don't have a %s to spare (one that isn't in your deck). Come back when you do!" % want)])
            return
        left = count
        for cid in sorted(have, key=lambda c: -have[c]):
            k = min(left, have[cid])
            pd.card_pool[cid] -= k
            if not pd.card_pool[cid]:
                del pd.card_pool[cid]
            left -= k
            if not left:
                break
        pd.add_cards([get])
        done[npc.name] = True
        import audio
        audio.jingle("booster")
        gt.insert([say("Pleasure doing business! Here's your %s." % get_name)])

    g.steps.append(("choice", "Trade?", [("Yes", True), ("No", False)], answer))
    g.start(npc)
