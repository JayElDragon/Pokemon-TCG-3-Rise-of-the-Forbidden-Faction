"""Plays Part C (the ending and the post-game, game/design notes/ending_story.md) in the real game,
headless, and checks it:

    ending     the final Malinda duel and the mandatory Mason confrontation: lose once,
               win the rematch, see the flashback, Rolando, credits and the return to Neo Airport
    old save   ex_all from before Part C: Máson waits in the throne room and the scene runs from there
    glitch     a real duel against M̷áson: the prize notice box and the glitch noises
    postgame   Malinda's class in the old throne room (blackboard, desks, children, Vanillicci); her teacher
               deck; win (Vanillicci's day off, once), lose; the Lakeside Hall: Red, Blue walks in,
               Yellow Trooper, the Pink Trooper with the stairs; Imakooky?'s first line; the tent's border
    options    Unlimited mode (Off, Symmetric, Asymmetric), save difficulty, deck limits and boosters
    ng+        New Game+ in the start menu: a new game that keeps every card

Duels are not played (except "glitch"): each ends with the scripted result. All saves, trophies,
options and marks are written exclusively to a temporary test profile.

    python tools/part_c_test.py
"""
import asyncio
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)
PROFILE = tempfile.TemporaryDirectory(prefix="TCG3-part-c-")
# Set both homes as well as the explicit save directory before importing any game module.
os.environ.update(ANDROID_PRIVATE=PROFILE.name, USERPROFILE=PROFILE.name, HOME=PROFILE.name)

import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import player  # noqa: E402
import options  # noqa: E402

import audio  # noqa: E402
import credits  # noqa: E402
import credits_art  # noqa: E402
import ending  # noqa: E402
import ff_base  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import neo_places  # noqa: E402
import overworld  # noqa: E402
import postgame  # noqa: E402
import tcg_decks  # noqa: E402
from gauntlet import Gauntlet  # noqa: E402

FAILS = []
DUELS = []
RESULT = {"fn": lambda d: "win"}
SEEN = {"credits": 0, "names": set(), "grey": 0, "lines": [], "credit_phases": []}


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


class Held:
    def __init__(self):
        self.keys = set()

    def __getitem__(self, k):
        return k in self.keys


HELD = Held()
pygame.key.get_pressed = lambda: HELD


class PhaseHandler:
    def __init__(self):
        self.game_phase = "overworld"
        self.duel = {}
        self.won_last_duel = False
        self.last_duel_result = None

    def set_duel_data(self, **d):
        self.duel = d

    def set_game_phase(self, p):
        self.game_phase = p


def key(button):
    return getattr(K, button.upper())[0]


async def main():
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.event_flags["brought_deck"] = "water"
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    pd.player_name = "Mark"
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    pc = ic.player_character
    cr = credits.Context(screen, ph, pd)

    def gauntlet():
        for ev in ic.event_manager.event_queue:
            g = getattr(ev[0], "__self__", None)
            if isinstance(g, Gauntlet):
                return g
        return None

    def note_text():
        g = gauntlet()
        box = ic.current_dialogue
        if g and g.i < len(g.steps) and g.steps[g.i][0] == "overlay" and hasattr(getattr(g, "overlay", None), "box"):
            box = g.overlay.box
        return " ".join(box.lines), box.name_text

    async def step(events=()):
        if ph.game_phase == "duel":
            DUELS.append(dict(ph.duel))
            ph.last_duel_result = RESULT["fn"](ph.duel)
            ph.game_phase = "overworld"
        if ph.game_phase == "credits":
            SEEN["credits"] += 1
            cr.update(list(events))
            if cr.brendan is not None:
                phase = cr.brendan["phase"]
                if not SEEN["credit_phases"] or SEEN["credit_phases"][-1] != phase:
                    SEEN["credit_phases"].append(phase)
            await asyncio.sleep(0)
            return
        ow.update(list(events))
        if ending.GREY:
            SEEN["grey"] += 1
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def press(button, after=6):
        await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
        await wait(after)

    def busy():
        return bool(ic.map_input_lock) or bool(ic.event_manager.event_queue) or ph.game_phase != "overworld"

    async def drive(answers=(), limit=3000):
        """Press A through everything; a choice takes the next answer (an option index)."""
        answers = list(answers)
        n = 0
        while n < limit:
            n += 1
            if not busy():
                return
            if ph.game_phase == "credits":
                HELD.keys.add(key("affirm"))           # held: the pictures go faster
                if cr.started and cr.box is not None:
                    t = (" ".join(cr.box.lines), cr.box.name_text)
                    if not SEEN["lines"] or SEEN["lines"][-1] != t:
                        SEEN["lines"].append(t)
                await step()
                if cr.started and cr.beats[cr.index][0] == "brendan":
                    await press("affirm", 4)
                continue
            HELD.keys.discard(key("affirm"))
            g = gauntlet()
            if g and g.i < len(g.steps) and g.steps[g.i][0] == "choice" and g.entered and g.choice and g.choice.menu:
                k = answers.pop(0) if answers else 0
                await wait(4)
                for _ in range(k):
                    await press("down", 3)
                await press("affirm", 6)
                continue
            text, name = note_text()
            if text:
                if not SEEN["lines"] or SEEN["lines"][-1] != (text, name):
                    SEEN["lines"].append((text, name))
                if name:
                    SEEN["names"].add(name)
            await press("affirm", 5)
        HELD.keys.clear()
        raise AssertionError("did not end")

    def log():
        return " ".join(t for t, _n in SEEN["lines"])

    def put(room, cell, facing):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()
        map_helpers.reload_map(ic, room)

    def room():
        return type(ic.map_holder.current_map).__name__

    def npc_named(name):
        return next((n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == name), None)

    def talk_to(npc):
        pc.rect.x, pc.rect.y = npc.sprite.rect.x, npc.sprite.rect.y + 64
        pc.facing_direction = "up"
        pc.map_exit_change_facing()
        npc.interact_object(ic)

    # ------------------------------------------------------------ before the ending
    check(not postgame.done(pd) and not options.UNLOCKED, "Before: not beaten, no Unlimited mode")
    check(all(1 <= n <= 10 for n in credits_art.missing()), "Credits: missing art can use fallbacks")

    # ------------------------------------------------------------ the ending
    pd.event_flags.update(ex_cards=4, ff_mirror=True, malinda_talked=True)
    pd.beaten.update({n: 1 for n in tcg_decks.NEO_MASTERS})
    put(ff_base.FfThroneRoom, (5, 3), "up")
    await wait(10)
    npc_named("Malinda").interact_object(ic)
    SEEN["lines"].clear()
    RESULT["fn"] = lambda d: "lose" if d.get("opponent_name") == ending.M_DUEL else "win"
    await drive(answers=[0])                 # Mason immediately challenges after Malinda's win
    text = log()
    check(pd.event_flags.get("ex_all") and pd.event_flags.get("m_met"), "Ending: all cards and the Mason reveal")
    check("You found all eight Pokemon-ex cards." in text and "Hand them to me, please." in text,
          "Ending: his first lines")
    check(ending.M_NAME in SEEN["names"], "Ending: the broken name appears")
    check(SEEN["grey"] > 20 and not ending.GREY, "Flashback: grey, then colour (%d frames)" % SEEN["grey"])
    check([duel.get("opponent_name") for duel in DUELS] == ["Malinda", ending.M_DUEL],
          "Ending: Mason immediately follows the Malinda duel")
    check("The Unstoppable Blastoise Deck. You never did find it, did you?" in text and "taking good care of it" in text,
          "Glitch duel: the deck the player brought")
    d = DUELS[-1] if DUELS else {}
    check(d.get("opponent_deck") == tcg_decks.MASON_DECKS["water"][1],
          "Glitch duel: he plays the full Blastoise deck")
    check(d.get("glitch") and d.get("title") == "???" and list(d.get("prize_lines") or []) == ending.PRIZE_LINES,
          "Glitch duel: Mystery title and the current five prize lines")
    check(pd.event_flags.get("m_lost") and not pd.event_flags.get("m_beaten") and room() == "FfThroneRoom",
          "Glitch duel: a loss leaves the ending pending in the throne room")
    ph.duel = {"opponent_name": ending.M_DUEL}
    ph.game_phase = "duel"
    check(audio.wanted_track(ph, ow) == "mason_duel", "Glitch duel: the final duel's music")
    ph.game_phase = "overworld"
    # again: win
    SEEN["lines"].clear()
    RESULT["fn"] = lambda d: "win"
    m = next((n for n in ic.current_npcs.current_npcs if isinstance(n, ending.Mason)), None)
    check(m is not None, "Loss: Mason remains available for a rematch")
    assert m is not None, "Cannot exercise the mandatory Mason rematch"
    DUELS.clear()
    talk_to(m)
    credits_before = SEEN["credits"]
    await drive()
    text = log()
    check([duel.get("opponent_name") for duel in DUELS] == [ending.M_DUEL], "Rematch starts exactly one Mason duel")
    check(pd.event_flags.get("m_beaten"), "Win: Mason defeated")
    check("Rolando" in SEEN["names"] and pd.event_flags.get("rolando_seen"), "Rolando: speaks and his scene completes")
    check(SEEN["credits"] - credits_before > 200, "Credits: the roll played (%d frames)" % SEEN["credits"])
    check(SEEN["credit_phases"] == ["brendan", "bash", "jay"], "Credits: Jay interrupts Brendan before his goodbye")
    check("Unlimited mode unlocked!" in text, "Credits: Unlimited mode unlocked")
    check(pd.event_flags.get("credits_done") and pd.event_flags.get("unlimited") and options.UNLOCKED,
          "Credits: credits_done, unlimited")
    check(room() == "AirportNeo" and (pc.rect.x // 64, pc.rect.y // 64) == ending.AIRPORT_ARRIVE,
          "After: at the Neo Airport (%s)" % room())
    check(ending.MUSIC is None and not ending.GREY, "After: the music is back")
    saved = player.PlayerData()
    saved.load_json(player.read_save())
    check(saved.event_flags.get("credits_done") and saved.current_map_class.__name__ == "AirportNeo",
          "After: saved at the Neo Airport")
    forb = tcg_decks.BY_NAME["Gust of Wind"]
    check(pd.card_pool.get(forb, 0) >= 4 and options.VALUES["unlimited"] == 1,
          "After: four of each forbidden card, Unlimited on (Symmetric)")

    # the Sealed Stone
    put(neo_places.OldTemple, (6, 5), "up")
    await wait(6)
    SEEN["lines"].clear()
    neo_places.SealedStone().interact_object(ic)
    await drive()
    check("The cracked letter is gone" in log(), "Stone: quiet now (%r)" % log())

    # a save made in a room from any file loads back into that room (it used to fall back to the lab)
    import player as _player
    for n in ("FfBaseOutside", "FfMirrorRoom", "FfThroneRoom", "GullPier", "PlaneCabinDay", "WanderingImakooky",
              "NeoStadium", "OldTemple"):
        check(_player.find_map_class(n, None) is not None and _player.find_map_class(n, None).__name__ == n,
              "Load: %s comes back as itself" % n)

    # the credits by themselves: every beat, the pictures and the voice
    c2 = credits.Context(screen, ph, pd)
    c2.build()
    kinds = [k for k, _d in c2.beats]
    pics = {c2.picture_now()[0] for c2.frame in range(0, credits.PICTURES_END, 30)}
    check(kinds == ["roll", "brendan"] and pics == set(range(1, 11)), "Credits: the roll with ten pictures, then Brendan")
    names = " ".join(d for k, d in c2.column if k != "gap")
    check("A GAME BY" in names and "ayubhimdad" in names and "ORIGINAL IDEA" in names, "Credits: the names")
    c2.index = 0
    c2.frame = credits.FADE + 5
    c2.draw()
    check(c2.box is None, "Credits: no voice over the pictures (Rolando was taken out)")
    check(ph.game_phase == "overworld", "Credits: the phase is back")

    # ------------------------------------------------------------ an old save: ex_all, Part C not seen
    pd2 = pd.event_flags.copy()
    for f in ("m_met", "m_lost", "m_beaten", "rolando_seen", "credits_done"):
        pd.event_flags[f] = False
    put(ff_base.FfThroneRoom, (5, 4), "up")
    await wait(6)
    m = npc_named("Dr. Máson")
    check(m is not None, "Old save: he waits in the throne room")
    SEEN["lines"].clear()
    talk_to(m)
    RESULT["fn"] = lambda dd: "lose"
    await drive()
    check("You found all eight Pokemon-ex cards." in log() and pd.event_flags.get("m_met")
          and pd.event_flags.get("m_lost") and not pd.event_flags.get("m_beaten"),
          "Old save: the reveal and mandatory duel still run")
    pd.event_flags.clear()
    pd.event_flags.update(pd2)

    # ------------------------------------------------------------ a real glitch duel
    import duel
    d = duel.Context(screen, ph)
    RESULT["fn"] = lambda dd: "win"
    info = ending.duel_info(ic, lambda g, r: None)
    ph.duel = dict(player_deck=dict(pd.deck), opponent_deck=info["deck"], opponent_name=info["name"],
                   portrait=info["portrait"], difficulty="hard", **info["extra"])
    ph.game_phase = "duel"
    import random
    rnd = random.Random(2)
    errors = 0
    notice_seen = []
    duel.SPEED = 0.05
    for frame in range(900):
        ev = []
        if rnd.random() < 0.25:
            ev.append(pygame.event.Event(pygame.KEYDOWN, key=key(rnd.choice(["affirm", "affirm", "down"]))))
        if frame == 300 and d.game:
            d.glitch_at = 0
        if frame == 400 and d.game:               # as if the player took a prize card
            me = d.game.players[0]
            card = (me.hand or me.prizes or [None])[0]
            asyncio.get_event_loop().create_task(d.on_prize(me, card))
        d.update(ev)
        if d.notice:
            notice_seen.append(d.notice["text"])
        if d.result == "error":
            errors += 1
            print("DUEL ERROR", d.error)
            break
        await asyncio.sleep(0)
    duel.SPEED = 1.0
    check(not errors, "Glitch duel (real): no rules errors")
    check(d.opp_title == "???" and d.glitch, "Glitch duel (real): ??? on the plate")
    check(ending.PRIZE_LINES[0] in notice_seen, "Glitch duel (real): the first prize line shows (%s)"
          % (notice_seen[:1]))
    if d.task and not d.task.done():
        d.task.cancel()
    ph.game_phase = "overworld"

    # ------------------------------------------------------------ the post-game
    put(mapinfo.ChallengeHall, (5, 6), "up")
    await wait(4)
    names = [getattr(n, "name", "") for n in ic.current_npcs.current_npcs]
    check("Malinda" not in names and "Pip" in names, "Postgame: the Challenge Hall is as it was (%s)" % names)
    put(ff_base.FfThroneRoom, (5, 3), "up")
    await wait(6)
    names = [getattr(n, "name", "") for n in ic.current_npcs.current_npcs]
    check(audio.wanted_track(ph, ow) == "malinda_school", "Class: friendly music in the old throne room")
    check(all(n in names for n in ("Malinda", "King Vanillicci")) and
          sum(n.startswith("Pupil") for n in names) == 3, "Class: Malinda, three children, Vanillicci (%s)" % names)
    bg = ic.map_holder.current_map.bg_image
    x, y = postgame.BOARD_AT[0] * 4 + 20, postgame.BOARD_AT[1] * 4 + 20
    check(tuple(bg.get_at((x, y)))[:3] == credits_art.BOARD, "Class: the blackboard on the back wall")
    teacher = npc_named("Malinda")
    SEEN["lines"].clear()
    DUELS.clear()
    talk_to(teacher)
    await drive(answers=[0])
    text = log()
    check(any(name == "Malinda" for _, name in SEEN["lines"]), "Teacher: Malinda speaks before the match")
    check(DUELS and DUELS[-1]["opponent_deck"] == tcg_decks.NPC_DECKS["Malinda (Teacher)"][1]
          and DUELS[-1]["difficulty"] == "hard" and DUELS[-1].get("title") == "TEACHER", "Teacher: her deck, hard")
    check(pd.event_flags.get("malinda_rematch") and any(name == "King Vanillicci" for _, name in SEEN["lines"]),
          "Teacher: first win records the flag and Vanillicci's reaction")
    SEEN["lines"].clear()
    talk_to(teacher)
    await drive(answers=[0])
    check(not any(name == "King Vanillicci" for _, name in SEEN["lines"]), "Teacher: no first-win reaction on repeat")
    SEEN["lines"].clear()
    DUELS.clear()
    RESULT["fn"] = lambda dd: "lose"
    talk_to(teacher)
    await drive(answers=[0])
    check(len(DUELS) == 1 and pd.event_flags.get("malinda_rematch") and not ic.map_input_lock,
          "Teacher: loss resolves without resetting the recorded win or locking input")
    RESULT["fn"] = lambda dd: "win"
    v = npc_named("King Vanillicci")
    SEEN["lines"].clear()
    talk_to(v)
    await drive()
    check("used to be a king" in log(), "Class: Vanillicci talks")
    ph.duel = {"opponent_name": "Malinda"}
    ph.game_phase = "duel"
    check(audio.wanted_track(ph, ow) == "malinda_teacher", "Teacher: her duel music")
    ph.game_phase = "overworld"

    # the Lakeside Hall
    put(mapinfo.NeoContinent, postgame.HALL_DOOR, "down")
    await wait(4)
    mapinfo.NeoLakesideHallEntrance().interact_self(ic)
    await wait(6)
    check(room() == "LakesideHall", "Rangers: the Lakeside Hall is open (%s)" % room())
    check([n.name for n in ic.current_npcs.current_npcs] == ["Red Trooper"], "Rangers: Red alone")
    check(audio.wanted_track(ph, ow) == "dance", "Rangers: their music")
    for kind, nxt in (("Red", "Blue Trooper"), ("Blue", "Yellow Trooper"), ("Yellow", "Pink Trooper"),
                      ("God", None)):
        r = npc_named(postgame.RANGERS[kind]["name"])
        SEEN["lines"].clear()
        DUELS.clear()
        talk_to(r)
        await drive(answers=[0])
        text = log()
        check(DUELS and DUELS[-1]["opponent_name"] == postgame.RANGERS[kind]["name"], "Rangers: duel %s" % kind)
        check(pd.event_flags.get(postgame.RANGERS[kind]["flag"]), "Rangers: %s beaten" % kind)
        check(postgame.RANGERS[kind]["talk"][0][:30] in text, "Rangers: %s's lines" % kind)
        if nxt:
            n = npc_named(nxt)
            check(n is not None and (n.sprite.rect.x // 64, n.sprite.rect.y // 64) == postgame.SPOTS[n.kind],
                  "Rangers: %s comes in" % nxt)
            check(postgame.RANGERS[n.kind]["talk"][0][:30] in text, "Rangers: %s introduces themselves" % nxt)
            if postgame.RANGERS[n.kind]["talk"][0][:30] not in text:
                print("   log:", SEEN["lines"][-6:])
    check(pd.event_flags.get("god_imakooky"), "Rangers: the Pink Trooper beaten")
    SEEN["lines"].clear()
    talk_to(npc_named("Red Trooper"))
    await drive(answers=[1])
    check("Unfortunately, I don't have any of that" in log(), "Rangers: Red's later line")
    for k in ("Red Trooper", "Blue Trooper", "Yellow Trooper", "Pink Trooper"):
        dk = tcg_decks.NPC_DECKS[k][1]
        check(any(c in tcg_decks.FORBIDDEN for c in dk), "Rangers: %s plays forbidden cards" % k)
    # back in again: all four there
    put(postgame.LakesideHall, (4, 12), "up")
    await wait(4)
    check(len(ic.current_npcs.current_npcs) == 4, "Rangers: all four wait in the hall")

    # Imakooky?'s tent
    put(neo_places.WanderingImakooky, neo_places.DESERT_ARRIVE, "up")
    await wait(4)
    SEEN["lines"].clear()
    neo_places.imakooky_talk(ic)
    await drive(answers=[1])
    check("finally found my way back" in log() and "They do sound fun" in log(), "Imakooky?: back from his wanderings")
    SEEN["lines"].clear()
    neo_places.imakooky_talk(ic)
    await drive(answers=[1])
    check("magical, mystical" in log(), "Imakooky?: then as before")
    b1 = postgame.tent_border()
    check(b1 in postgame.CYCLE, "Tent: the name box border cycles")
    put(mapinfo.NeoContinent, postgame.HALL_DOOR, "down")
    await wait(2)
    mapinfo.NeoImakookyEntrance().step_on(ic)

    # ------------------------------------------------------------ options
    import pause_menu
    pm = pause_menu.PauseMenu(screen, ic)
    rows = [k for k, _n in pm.OPTIONS]
    check("unlimited" in rows and "difficulty" in rows and "level" not in rows,
          "Options: Unlimited and per-save difficulty; no legacy CPU level (%s)" % rows)
    gust, oak = tcg_decks.BY_NAME["Gust of Wind"], tcg_decks.BY_NAME["Professor Oak"]
    mine = {gust: 4, tcg_decks.BY_NAME["Fire Energy"]: 56}
    cpu = dict(mine)  # known forbidden card in the CPU deck as well
    options.VALUES.update(unlimited=1, level=0)
    p, o, dif = tcg_decks.duel_rules(mine, cpu, "standard")
    check(p == mine and o == cpu and dif == "standard", "Options: Symmetric keeps everything")
    options.VALUES.update(unlimited=2, level=1)
    p, o, dif = tcg_decks.duel_rules(mine, cpu, "standard")
    check(p == mine and gust not in o and sum(o.values()) == 60 and dif == "standard",
          "Options: Asymmetric filters only the CPU cards and preserves the requested difficulty")
    options.VALUES.update(unlimited=0, level=1)
    p, o, dif = tcg_decks.duel_rules(mine, cpu, "standard")
    check(gust not in p and sum(p.values()) == 60 and o == cpu and dif == "standard",
          "Options: Off: the player's forbidden cards sit out, no Grand Master")
    rows = [k for k, _n in pm.OPTIONS]
    check("unlimited" in rows and "difficulty" in rows and "level" not in rows,
          "Options: save difficulty is independent of the Unlimited setting")
    check(tcg_decks.player_copy_limit(tcg_decks.CARDS[oak]) == 0, "Deck editor: Off, no forbidden cards")
    options.VALUES["unlimited"] = 1
    check(tcg_decks.player_copy_limit(tcg_decks.CARDS[oak]) is None, "Deck editor: On, no limit")
    import random as R
    found = any(tcg_decks.CARDS[k].name in tcg_decks.FORBIDDEN for _ in range(60)
                for k in tcg_decks.set_booster("base1", R.Random(_)))
    check(found, "Boosters: forbidden cards come out with Unlimited on")
    options.VALUES["unlimited"] = 0
    options.UNLOCKED = False
    check(not any(tcg_decks.CARDS[k].name in tcg_decks.FORBIDDEN for _ in range(60)
                  for k in tcg_decks.set_booster("base1", R.Random(_))), "Boosters: none before it is unlocked")
    options.UNLOCKED = True
    pm.mode = "options"
    pm.update([])
    ow.update([])
    pm.draw_options()

    # ------------------------------------------------------------ New Game+
    import start_menu
    import title_screen
    map_helpers.autosave(ic)
    sm = start_menu.Context(screen, ph, title_screen.Context(screen, ph), pd, True)
    check([k for k, _l in sm.entries] == ["continue", "new", "plus", "options"], "NG+: in the start menu")
    sm.index = 2
    sm.update([])
    sm.choose()
    check(sm.plus and sm.mode == "slots", "NG+: opens the completed-save picker")
    source = player.SLOT
    original = player.read_save(source)
    sm.take_slot(source)
    check(sm.mode == "slots" and sm.purpose == "plus_target" and player.SLOT == source,
          "NG+: source selection opens destination without switching the active slot")
    sm.draw()
    sm.take_slot(source)
    check(sm.mode == "slots" and player.read_save(source) == original,
          "NG+: refuses to overwrite the source")
    target = next(i for i in range(player.SLOTS) if not player.slot_exists(i))
    sm.take_slot(target)
    check(sm.mode == "difficulty" and player.SLOT == source, "NG+: confirms an empty slot without overwriting anything")
    sm.hero_kind = "girl"
    sm.hero_name = "Ann"
    sm.name_key("END")
    check(player.SLOT == target and sm.go_to == "new_game", "NG+: selects the destination when the new game starts")
    ow2 = overworld.Context(screen, ph, fresh=True, hero_kind="girl", hero_name="Ann", carry=sm.carry)
    player.write_save(ow2.player_data)
    check(player.read_save(source) == original and player.slot_info(target)["name"] == "Ann",
          "NG+: saves in the selected empty slot and leaves the original unchanged")
    check(ow2.player_data.card_pool == pd.card_pool and not ow2.player_data.deck and
          ow2.player_data.event_flags.get("unlimited") and ow2.player_data.event_flags.get("ng_plus") == 1
          and not ow2.player_data.event_flags.get("credits_done"), "NG+: every card kept, story from the start")
    check(options.UNLOCKED, "NG+: Unlimited mode still there")
    sm2 = start_menu.Context(screen, ph, title_screen.Context(screen, ph), ow2.player_data, True)
    check(any(k == "plus" for k, _ in sm2.entries), "NG+: still offered if another slot is the completed game")


try:
    asyncio.run(main())
finally:
    pygame.quit()
    PROFILE.cleanup()

print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
sys.exit(1 if FAILS else 0)
