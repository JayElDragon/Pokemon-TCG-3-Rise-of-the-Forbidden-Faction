"""ProJerry's three optional matches: one recorded duel, one rematch, and a classroom review."""
from dataclasses import dataclass

import difficulty
from gauntlet import Gauntlet
import map_npcs
import tcg_decks
from tcg.cards import CARDS


@dataclass(frozen=True)
class Take:
    stage: str
    name: str
    hello: tuple
    later: str
    again: str
    ready: str
    win: str
    lose: str
    draw: str

    @property
    def voice(self):
        return "projerry_" + self.stage

    @property
    def clear(self):
        return self.voice + "_won"

    @property
    def tried(self):
        return self.voice + "_challenged"


HALL = Take("hall", "Static Take", (
    "I'm ProJerry. I film duels here. Watch your step; the tripod has a better seat than I do.",
    "Want to be in one? I've got three Prizes and enough battery for at least two of them."),
    "No pressure. I'll film the floor until you get back.",
    "Back for a second take? This time I won't put my thumb over the lens.",
    "Camera's rolling. If my Pikachu jumps the cue, just keep playing.",
    "Good duel. I caught your winning play and, for once, my own mistake.",
    "That's the first ending I've filmed without running out of battery.",
    "A draw. The battery icon and I both wanted an ending.")
MIRROR = Take("mirror", "After Images", (
    "This mirror makes one camera look like two. Finally, a setup I can afford.",
    "I brought the deck I used against Timmy. Don't ask him how the shoot went."),
    "Fair. I'll get a shot where the mirror isn't just filming me.",
    "I've watched the last take enough times. Let's shoot a new one.",
    "No countdown. Last time I said 'action,' I forgot to draw.",
    "You spotted the turn I was banking on. That one's staying in the edit.",
    "That's how I meant to play it against Timmy. He'll want to see the footage.",
    "A draw. We'll need a better ending than a shot of the mirror.")
CLASSROOM = Take("classroom", "Final Cut", (
    "Timmy asked me to leave his winning play in the video. I did. All three times.",
    "I'm filming a lesson now. Malinda says I have to show both players' turns, even the ones I wish I could skip.",
    "Want to give the class a fresh duel to take apart?"),
    "Sure. Timmy's got notes on my last match that I haven't finished reading.",
    "One more for the class? Nobody gets to say 'that turn doesn't count.'",
    "I'm keeping the camera behind the class today. Timmy's running it.",
    "Pause it there, Timmy. See what they did two turns before I lost? That's the part I want to remember.",
    "I got the last Prize, but we're watching your opening on replay. You almost had me before I saw it.",
    "A tie. Good. The class gets to argue about both sides of the same turn.")
VOICES = frozenset(t.voice for t in (HALL, MIRROR, CLASSROOM))

# Exact printings: early camera gimmicks use Base-era cards. Later takes bring
# the Mareep line and eventually Ampharos's Attract Current and Rocket's Zapdos.
POKEMON = {
    "hall": {"base1-58": 4, "base5-69": 3, "base1-21": 2, "base1-14": 2,
             "base1-20": 3, "base1-48": 3, "base2-34": 2},
    "mirror": {"neo2-58": 4, "neo3-28": 3, "neo1-1": 2, "base1-20": 3,
               "neo2-26": 2, "base1-27": 2, "neo1-26": 3},
    "classroom": {"neo1-65": 4, "neo3-28": 3, "neo3-1": 2, "base1-20": 4,
                  "neo1-70": 2, "neo3-41": 2, "basep-23": 2},
}

TRAINERS = {
    "easy": {"base1-91": 3, "base2-64": 3, "base1-95": 2, "base1-94": 3,
             "base1-80": 2, "base3-59": 2, "base1-90": 2, "base3-61": 1, "base1-77": 2},
    "normal": {"base1-91": 4, "base2-64": 3, "base1-95": 3, "base1-94": 2,
               "base1-80": 1, "base1-84": 3, "base1-81": 2, "base1-77": 2},
    "hard": {"base1-91": 4, "base2-64": 3, "base1-95": 3, "base1-94": 1,
             "base1-84": 3, "base1-81": 2, "base1-77": 3, "base1-90": 2},
    "veryhard": {"base1-91": 4, "base2-64": 3, "base1-95": 3, "base1-84": 4,
                 "base1-81": 2, "base1-77": 3, "base1-90": 2, "base3-61": 1},
    "imakooky": {"base1-91": 4, "base2-64": 3, "base1-95": 3, "base1-84": 4,
                 "base1-81": 2, "base1-77": 4, "base1-90": 2, "base3-61": 1},
}


def deck(take, level):
    """Fifteen authored 60-card decks. Increase draw/search, not just damage."""
    mons = POKEMON[take.stage].copy()
    trainers = TRAINERS[level].copy()
    if take is HALL and level == "easy":
        mons["base1-20"], mons["base1-48"] = 2, 4
    elif take is HALL and level == "imakooky":
        mons["base2-2"] = mons.pop("base1-21")  # bench pressure instead of self-damage
        mons["base1-20"], mons["base1-48"] = 4, 2
    if take is not HALL:
        # Let Game 1 stay approachable. The postgame lists can support a real
        # evolution chain on every tier without relying on illegal trainers.
        trainers["neo1-96"] = (2 if level in ("easy", "normal") else 3)
        trainers["base1-91"] -= 1
        trainers["gym2-116"] = trainers.pop("base2-64")
        for key in ("base1-94", "base1-90", "base3-61"):
            if key in trainers:
                trainers[key] -= 1
                if trainers[key] == 0:
                    del trainers[key]
                break
        trainers["neo1-93"] = 1 if level in ("easy", "normal") else 2
        if take is MIRROR and level in ("veryhard", "imakooky"):
            mons["neo3-1"] = mons.pop("neo1-1")
            mons["base1-20"], mons["base1-27"] = 4, 1
        if take is CLASSROOM:
            trainers["base1-84"] = max(0, trainers.get("base1-84", 0) - 1)
            trainers["neo4-99"] = 1
            if level in ("hard", "veryhard", "imakooky"):
                mons["gym2-15"] = mons.pop("basep-23")
                trainers["neo3-62"] = 1
            if level == "imakooky":
                mons["neo3-1"], mons["neo3-41"] = 3, 1
    if take is not HALL and level in ("veryhard", "imakooky"):
        if take is MIRROR:
            trainers["base1-77"] -= 1
        # Gold Berry displaces the heavier healing cards; Ampharos and
        # Zapdos need enough real Lightning, not more double colorless.
        trainers.pop("base1-90", None)
        if level == "imakooky":
            trainers.pop("base3-61", None)
    if take is CLASSROOM and level in ("hard", "veryhard", "imakooky"):
        if level == "hard":
            trainers.pop("base1-90", None)
        else:
            trainers["base1-95"] -= 1
            if level == "imakooky":
                trainers["base1-77"] -= 1
            elif level == "veryhard":
                trainers["base1-81"] -= 1
    cards = mons | {key:n for key,n in trainers.items() if n}
    cards["base1-96"] = {"easy": 2, "normal": 3, "hard": 3, "veryhard": 4, "imakooky": 4}[level]
    cards["base1-100"] = 60 - sum(cards.values())
    return cards


def _check():
    for take in (HALL, MIRROR, CLASSROOM):
        for level in difficulty.ORDER:
            cards = deck(take, level)
            assert sum(cards.values()) == 60 and min(cards.values()) > 0
            assert cards["base1-100"] >= 14 and not tcg_decks.deck_rule_errors(cards)
            assert all(CARDS[c].name not in tcg_decks.FORBIDDEN for c in cards)


_check()


class ProJerry(map_npcs.ClubDuellist):
    """The post-credits Mirror Room scene."""
    name = "ProJerry"
    sprite_row = 64
    portrait_file = "projerry.png"
    tile = (2, 5)
    facing = "right"
    take = MIRROR

    def interact_object(self, inner_context):
        pd, take = inner_context.player_data, self.take
        g = Gauntlet(inner_context)
        say = lambda line: g.say(line, self.name, self.portrait)
        if pd.event_flags.get(take.tried):
            g.steps.append(say(take.again))
        else:
            if take is MIRROR and not pd.event_flags.get(HALL.tried):
                g.steps.append(say("Hey, I'm ProJerry. I make duel videos. The camera's just out of shot."))
            for line in take.hello:
                if take is HALL:
                    prizes = difficulty.duel_prize_count(difficulty.current(pd), 3)
                    line = line.replace("three Prizes", {3: "three", 5: "five", 6: "six"}[prizes] + " Prizes")
                g.steps.append(say(line))

        if not pd.deck:
            g.steps.append(g.say("(You don't have a deck yet!)"))
            g.start(self)
            return

        def after(gt, result):
            if result == "win":
                rematch = bool(pd.event_flags.get(take.clear))
                pd.event_flags[take.clear] = True
                coins = tcg_decks.win_coins(self.name, rematch=rematch, pd=pd)
                steps = [say(take.win)]
            elif result == "draw":
                coins = 0
                steps = [say(take.draw)]
            else:
                coins = tcg_decks.loss_coins(pd)
                steps = [say(take.lose)]
            pd.coins += coins
            if coins:
                steps.append(gt.say("You received %d coins." % coins))
            gt.insert(steps)

        def answer(gt, accepted):
            if not accepted:
                gt.insert([say(take.later)])
                return
            pd.event_flags[take.tried] = True
            gt.insert([say(take.ready), ("duel", dict(
                name=self.name, deck=deck(take, difficulty.current(pd)),
                difficulty={"hall": "easy", "mirror": "standard", "classroom": "hard"}[take.stage],
                portrait=self.portrait, after=after, achievement_encounter="optional",
                extra=dict(title=take.name.upper(), speech_profile=take.voice,
                           encounter_prizes=3 if take is HALL else 4)))])

        g.steps.append(("choice", "Duel ProJerry?", [("Duel!", True), ("Not now", False)], answer))
        g.start(self)


class ProJerryEarly(ProJerry):
    """An optional friendly duel at the Challenge Hall."""
    tile = (3, 12)
    take = HALL


class ProJerryClassroom(ProJerry):
    """The playable follow-up to the Timmy duel shown during the credits."""
    tile = (3, 5)
    facing = "left"
    take = CLASSROOM
