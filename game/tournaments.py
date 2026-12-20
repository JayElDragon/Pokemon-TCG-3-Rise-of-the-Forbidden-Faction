"""The Challenge Cup (Challenge Hall) and the Grand Masters challenge (Pokemon Dome).

Both are Gauntlets (gauntlet.py): duels back to back, and a loss sends you home. The NPCs in
map_npcs (StoryNPC) call the functions here by name.
"""
import random

import audio
import economy
import map_helpers
import map_npcs
import tcg_decks
from gauntlet import Gauntlet
from tcg.cards import CARDS



def portrait_of(name):
    """The duel portrait of any duellist with an NPC class."""
    cls = getattr(map_npcs, name.replace(" ", "").replace(".", ""), None)
    try:
        return cls().portrait if cls else None
    except Exception:
        return None


def booster_steps(g, ic, n, rng=random):
    """The steps that hand over n booster packs, each of one island set: a line, then the opening."""
    import booster_fx
    if not n:
        return []
    packs = [tcg_decks.random_set_booster(rng, ic.player_data.beaten) for _ in range(n)]
    head = "You received %s!" % tcg_decks.pack_label([tcg_decks.pack_set(p) for p in packs])
    return [g.say(head), ("overlay", booster_fx.reward_opening(ic, packs))]


def medal_count(ic):
    return len(tcg_decks.medals(ic.player_data.beaten))


def round_steps(g, title, name, opener, host, host_portrait, won=None, lost_host=None, difficulty=None, after_win=None):
    """Announcement, the opponent's line, the duel, and what happens after it."""
    portrait = portrait_of(name)
    diff, deck = tcg_decks.NPC_DECKS[name]

    def after(g2, result):
        if result == "win":
            steps = []
            if won:
                steps.append(g2.say(won, name, portrait))
            if after_win:
                steps.append(("call", after_win))
            g2.insert(steps)
        else:
            g2.stop()
            g2.insert([g2.say(lost_host or "That's the end of the road this time. Come back stronger!", host, host_portrait)])

    return [
        g.say(title, host, host_portrait),
        g.say(opener, name, portrait),
        ("duel", dict(name=name, deck=deck, difficulty=difficulty or diff, portrait=portrait, after=after)),
    ]


# ---------------------------------------------------------------- Challenge Hall
CUP_ROUND = ["Round one!", "Round two!", "The final!"]


def cup_host(npc, ic):
    g = Gauntlet(ic)
    host, hp = "Pip", npc.portrait
    pd = ic.player_data
    wins = pd.event_flags.get("cup_wins", 0)
    g.steps.append(g.say("Welcome, welcome, WELCOME to the Challenge Hall! I'm Pip, your host!", host, hp))
    if medal_count(ic) < tcg_decks.CUP_MEDALS:
        g.steps.append(g.say("The Challenge Cup is open to duellists with at least %d club medals. You have %d. "
                             "Go win some more and come right back!" % (tcg_decks.CUP_MEDALS, medal_count(ic)), host, hp))
        g.start(npc)
        return
    if not pd.deck:
        g.steps.append(g.say("Hm? You don't have a deck! Dr. Mason can lend you one.", host, hp))
        g.start(npc)
        return
    g.steps.append(g.say("The Challenge Cup: three duels in a row, no breaks, no second chances. Win all three "
                         "and the Cup is yours!" + (" (You've won it %d time%s already!)" % (wins, "" if wins == 1 else "s") if wins else ""),
                         host, hp))

    def answer(g2, yes):
        if not yes:
            g2.insert([g2.say("No pressure! The Cup will be right here.", host, hp)])
            return
        g2.data["achievement_tournament"]="cup"
        rivals = tcg_decks.cup_opponents()
        steps = []
        for i, name in enumerate(rivals):
            final = i == len(rivals) - 1
            if final:
                if wins:
                    opener = "I've had time to think about our last final. Let's see if I learned anything."
                    won = "You held on to the Cup. I'll be back for it."
                    title = "The final! Back for another shot at the Cup... VEGA!"
                else:
                    opener = ("So you're the one everybody's talking about. I've held this Cup for three years. "
                              "Let's see if you can take it from me!")
                    won = "...Unbelievable. The Cup is yours. Hold it high, you earned it!"
                    title = "The final! Defending the Cup for the fourth year... VEGA!"
            else:
                opener = "Good luck out there! But not too much luck, okay?"
                won = "You're really good! Win the whole thing!"
                title = "%s Your opponent: %s of the %s Club!" % (CUP_ROUND[i], name, tcg_decks.CLUB_OF[name])
            steps += round_steps(g2, title, name, opener, host, hp, won=won, difficulty="hard" if final else "standard",
                                 lost_host="Ohhh, so close! The Cup will wait for you. Come back anytime!")
        steps.append(("call", cup_won))
        g2.insert(steps)

    def cup_won(g2):
        import achievements
        achievements.tournament(pd,"cup",g2.data.get("achievement_rounds",[]),True)
        first = not pd.event_flags.get("cup_wins")
        pd.event_flags["cup_wins"] = pd.event_flags.get("cup_wins", 0) + 1
        audio.jingle("medal")
        steps = [g2.say("We have a WINNER! Ladies and gentlemen, your Challenge Cup champion!", host, hp)]
        if first:
            import reward_fx
            steps.append(("overlay", lambda: reward_fx.MedalFX(ic.screen, "Cup", "CHALLENGE CUP!")))
            steps.append(g2.say("You received the Challenge Cup trophy!"))
        coins, packs = economy.tournament("cup", first, pd)
        pd.coins += coins
        steps.append(g2.say("You received %d coins!" % coins))
        g2.insert(steps + booster_steps(g2, ic, packs))
        map_helpers.autosave(ic)

    g.steps.append(("choice", "Enter the Challenge Cup?", [("Enter!", True), ("Not now", False)], answer))
    g.start(npc)


def cup_champion(npc, ic):
    g = Gauntlet(ic)
    wins = ic.player_data.event_flags.get("cup_wins", 0)
    line = ("I'm Vega, three-time Challenge Cup champion. Talk to Pip to enter. If you win two rounds, "
            "I'll be waiting for you in the final." if not wins else
            "You beat me fair and square. I'm training every day for our next final!")
    g.steps.append(g.say(line, "Vega", npc.portrait))
    g.start(npc)


# ---------------------------------------------------------------- Pokemon Dome
GM_INFO = {
    "Scarlet": ("Scarlet of the Blazing Fist",
                "Fire and fists, that's all a deck needs. I'll burn through your defence and punch through what's left!",
                "Hah! You took the heat AND the hits. Go on, the next Grand Master is waiting.",
                "Fire and fists. Simple, and it works. Ask anyone I've beaten."),
    "Ivy": ("Ivy of the Whispering Garden",
            "Poison in the roots, nightmares in the leaves... My garden is lovely, isn't it? Stay a while.",
            "You walked right out of my garden. How rude... and how impressive.",
            "Shh. The plants are listening. They say you smell like a challenger."),
    "Gorman": ("Gorman the Thunder Mountain",
               "BWAHAHA! Rock that won't break and lightning that won't miss! Let's shake this Dome!",
               "BWAHA... ha. You cracked the mountain. Go on, you've earned it!",
               "BWAHAHA! Nobody gets past the mountain! ...Well, almost nobody."),
    "Silas": ("Silas of the Still Waters",
              "Water is calm until it isn't. My mind is calm too. Shall we see which one breaks first?",
              "Calm, and yet you broke through. The Champion will enjoy meeting you.",
              "Every duel is a river. You just have to read the current."),
}


def dome_guard(npc, ic, stopping=False):
    def face(direction):
        npc.sprite.manual_direction_change(direction)
        npc.sprite.map_exit_change_facing()

    g = Gauntlet(ic)
    if stopping:
        g.steps.append(("call", lambda _g: face("right")))
    n = medal_count(ic)
    total = len(tcg_decks.CLUBS)
    if n < total:
        line = ("This is the Pokemon Dome, home of the Grand Masters. Only duellists with all %d club medals "
                "may go in. You have %d. Keep at it!" % (total, n))
    else:
        line = "All %d medals... Welcome, challenger. The Grand Masters are waiting for you inside." % total
    g.steps.append(g.say(line, "Dome Guard"))
    if stopping:
        g.steps.append(("call", lambda _g: face("down")))
    g.start()  # Do not auto-face the player for this guard.


def dome_open(ic):
    return medal_count(ic) >= len(tcg_decks.CLUBS)


def grand_master(npc, ic):
    g = Gauntlet(ic)
    info = GM_INFO.get(npc.name)
    beaten = npc.name in ic.player_data.beaten
    line = info[3] if info else "..."
    if beaten:
        line += " Want a rematch? Ask the Herald."
    g.steps.append(g.say(line, npc.name, npc.portrait))
    g.start(npc)


def champion(npc, ic):
    g = Gauntlet(ic)
    pd = ic.player_data
    if pd.event_flags.get("champion"):
        line = "Champion! It's strange to call someone else that. Come and duel me again, through the Herald."
    else:
        line = ("I'm Celeste, Champion of TCG Island. If you beat all four Grand Masters in a row, "
                "I'll be right here at the top of the stairs.")
    g.steps.append(g.say(line, "Celeste", npc.portrait))
    g.start(npc)


def dome_herald(npc, ic):
    import dome_midpoint
    g = Gauntlet(ic)
    host, hp = "Herald", None
    pd = ic.player_data
    champ = pd.event_flags.get("champion")
    if dome_midpoint.due(ic):            # crowned, but Malinda hasn't come yet (an old save, or a quit)
        g.steps.append(g.say("Champion! Wait... someone is coming in. Who goes there?!", host, hp))
        g.steps += dome_midpoint.malinda_steps(g, ic)
        g.start(npc)
        return
    g.steps.append(g.say("Welcome to the Pokemon Dome. I am the Herald of the Grand Masters.", host, hp))
    if not dome_open(ic):
        g.steps.append(g.say("Only holders of every club medal may take the challenge.", host, hp))
        g.start(npc)
        return
    if not pd.deck:
        g.steps.append(g.say("You need a deck to take the challenge.", host, hp))
        g.start(npc)
        return
    g.steps.append(g.say("Four Grand Masters, one after another, and then the Champion. Lose once and you start "
                         "again from the first. Check your deck well before you begin." if not champ else
                         "The Grand Masters would be honoured to duel the Champion again. Same rules as before.",
                         host, hp))

    def answer(g2, yes):
        import dome_midpoint
        if not yes:
            g2.insert([g2.say("The Dome will wait for you.", host, hp)])
            return
        steps = []
        g2.data["achievement_tournament"]="dome"
        for i, name in enumerate(tcg_decks.GRAND_MASTERS):
            title, opener, won, _idle = GM_INFO[name]
            steps += round_steps(g2, "Grand Master %d of %d: %s!" % (i + 1, len(tcg_decks.GRAND_MASTERS), title),
                                 name, opener, host, hp, won=won,
                                 lost_host="The challenge ends here. Rest, rethink your deck, and come back to try again.",
                                 after_win=lambda g3, n=name: dome_midpoint.black_card(g3, ic, n))
        title = ("All four Grand Masters have fallen! One last challenger for the reigning Champion: CELESTE!"
                 if champ else
                 "All four Grand Masters have fallen! Now... the Champion of TCG Island, CELESTE!")
        opener = ("I know what it takes to hold that title. Let's see how you defend it." if champ else
                  "Four Grand Masters in a row. You're the real thing. I won't hold anything back. "
                  "Let's make this the duel of the year!")
        steps += round_steps(
            g2, title, tcg_decks.CHAMPION, opener, host, hp,
            won=("You defended the title. Next time, I'm taking it back." if champ else
                 "...I lost. And it felt wonderful. TCG Island has a new Champion!"),
            lost_host="So close to the top! The Grand Masters will be ready when you are.")
        steps.append(("call", crowned))
        g2.insert(steps)

    def crowned(g2):
        import achievements
        achievements.tournament(pd,"dome",g2.data.get("achievement_rounds",[]),True)
        first = not pd.event_flags.get("champion")
        pd.event_flags["champion"] = True
        pd.event_flags["champion_wins"] = pd.event_flags.get("champion_wins", 0) + 1
        audio.jingle("champion_win")
        line = ("Hear me, all of TCG Island! A new Champion stands in the Pokemon Dome!" if first else
                "The title stays where it belongs! TCG Island's Champion wins again!")
        steps = [g2.say(line, host, hp)]
        if first:
            import reward_fx
            steps.append(("overlay", lambda: reward_fx.MedalFX(ic.screen, "Crown", "CHAMPION!")))
        coins, packs = economy.tournament("dome", first, pd)
        pd.coins += coins
        steps.append(g2.say("You received %d coins!" % coins))
        steps += booster_steps(g2, ic, packs)
        map_helpers.autosave(ic)
        if first:
            # the midpoint of the story: Malinda storms the Dome (the credits now come at the very end)
            import dome_midpoint
            steps += dome_midpoint.malinda_steps(g2, ic)
        g2.insert(steps)

    if champ:
        g.steps.append(("choice", "Begin the Grand Masters challenge?", [("Begin!", True), ("Not yet", False)], answer))
    else:
        g.steps.append(("call", lambda gt: answer(gt, True)))
    g.start(npc)
