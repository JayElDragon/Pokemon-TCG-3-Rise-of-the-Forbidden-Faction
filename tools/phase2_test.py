"""Checks Phase 2 without a window: the Challenge Cup, the Dome gate, the Grand Masters run,
the credits and the medal case.

1. CPU-vs-CPU games for the new decks (Cup champion, Grand Masters, Champion).
2. The Challenge Cup: turned away with too few medals; then a full run (faked wins), and a
   run that ends with a loss in round two.
3. The Pokemon Dome: the gate sends you back without every medal; then the four Grand
   Masters and the Champion back to back, then Malinda's visit (the midpoint).
4. The medal case in the START menu, and a real duel against the Champion (name plate).

Screenshots go to tools/shots/phase2/. The PC save is backed up first and put back afterwards.

    python tools/phase2_test.py [games_per_deck]
"""
import asyncio
import json
import os
import random
import shutil
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import player  # noqa: E402

SAVE_BACKUP = player.SAVE_FILE + ".bak_phase2"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import duel  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import map_npcs  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.engine import Game  # noqa: E402

duel.SPEED = 0.15
SHOTS = os.path.join(ROOT, "tools", "shots", "phase2")
os.makedirs(SHOTS, exist_ok=True)
for f in os.listdir(SHOTS):
    os.remove(os.path.join(SHOTS, f))


def shot(name):
    pygame.image.save(screen, os.path.join(SHOTS, "%02d_%s.png" % (len(os.listdir(SHOTS)), name)))


# ------------------------------------------------------------------ 1. CPU games
async def cpu_game(d0, d1, diff0, diff1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController(diff0), AIController(diff1)])
    await asyncio.wait_for(g.run(), 60)
    return g


def cpu_games(per_deck):
    errors = 0
    master_wins = master_games = 0
    for club, (members, master) in tcg_decks.CLUBS.items():
        for name in members + (master,):
            diff, deck = tcg_decks.NPC_DECKS[name]
            for i in range(per_deck):
                rival = random.Random(i).choice(members) if name == master else random.Random(i).choice(list(tcg_decks.NPC_DECKS))
                rdiff, rdeck = tcg_decks.NPC_DECKS[rival]
                try:
                    g = asyncio.run(cpu_game(deck, rdeck, diff, rdiff, hash((name, i)) & 0xffff))
                except Exception:
                    errors += 1
                    print("--- ERROR", name, "vs", rival)
                    traceback.print_exc(limit=-3)
                    continue
                if name == master:
                    master_games += 1
                    master_wins += g.winner != "draw" and g.winner.idx == 0
    print("cpu games: errors", errors, "- masters won %d of %d against their members" % (master_wins, master_games))
    return errors


# ------------------------------------------------------------------ overworld helpers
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


# ------------------------------------------------------------------ 1. CPU games
async def cpu_game(d0, d1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController("hard"), AIController("hard")])
    await asyncio.wait_for(g.run(), 60)
    return g


def cpu_games(n):
    errors = 0
    new = [tcg_decks.CUP_CHAMPION, tcg_decks.CHAMPION] + list(tcg_decks.GRAND_MASTERS)
    wins = {}
    for name in new:
        for i in range(n):
            rival = random.Random(i).choice([m for _c, (_mm, m) in tcg_decks.CLUBS.items()])
            try:
                g = asyncio.run(cpu_game(tcg_decks.NPC_DECKS[name][1], tcg_decks.NPC_DECKS[rival][1], i))
                wins[name] = wins.get(name, 0) + (g.winner != "draw" and g.winner.idx == 0)
            except Exception:
                errors += 1
                print("--- ERROR", name, "vs", rival)
                traceback.print_exc(limit=-3)
    print("cpu games: errors", errors, "- wins against club masters:", wins)
    return errors


async def main():
    errors = CPU_ERRORS
    import credits
    import pause_menu
    import tournaments

    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    seen = {"duels": [], "credits": 0}

    async def step(events=()):
        if ph.game_phase == "overworld":
            ow.update(list(events))
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def press(button, after=8):
        await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
        await wait(after)

    def busy():
        return bool(ic.map_input_lock) or bool(ic.event_manager.event_queue)

    async def drive(result_for, shots=(), limit=400, answers=None):
        """Press A through a conversation; duels end with result_for(name)."""
        n = 0
        while n < limit:
            n += 1
            if ph.game_phase == "duel":
                name = ph.duel["opponent_name"]
                seen["duels"].append(name)
                ph.last_duel_result = result_for(name)
                ph.game_phase = "overworld"
                await wait(4)
                continue
            if ph.game_phase == "credits":
                seen["credits"] += 1
                ph.game_phase = "overworld"
                await wait(4)
                continue
            if not busy():
                return
            await wait(3)
            if n in shots:
                shot(shots[n])
            await press("affirm", 12)
        raise AssertionError("conversation did not end")

    def npc(name):
        return next(n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == name)

    def stand_below(n):
        pc = ic.player_character
        pc.rect.x, pc.rect.y = n.rect.x, n.rect.y + 64
        pc.facing_direction = "up"

    # 2. the Challenge Cup
    pc = ic.player_character
    pc.rect.x, pc.rect.y = 6 * 64, 13 * 64
    map_helpers.reload_map(ic, mapinfo.ChallengeHall)
    await wait(6)
    shot("challenge_hall")
    pip = npc("Pip")
    stand_below(pip)
    pip.interact_object(ic)
    await drive(lambda n: "win", shots={2: "cup_too_few_medals"})
    assert not seen["duels"], "the Cup started without medals"
    for club in ("Fire", "Water"):
        for m in tcg_decks.CLUBS[club][0] + (tcg_decks.CLUBS[club][1],):
            pd.beaten[m] = 1
    pip.interact_object(ic)
    await drive(lambda n: "win", shots={3: "cup_rules", 4: "cup_choice", 6: "cup_round1", 7: "cup_round1_rival",
                                         16: "cup_final", 17: "cup_vega", 20: "cup_won", 22: "cup_prize"})
    print("cup duels:", seen["duels"])
    assert len(seen["duels"]) == 3 and seen["duels"][-1] == "Valeria", seen["duels"]
    assert pd.event_flags.get("cup_wins") == 1
    seen["duels"].clear()
    pip.interact_object(ic)
    await drive(lambda n: "lose" if len(seen["duels"]) == 2 else "win", shots={12: "cup_lost"})
    assert len(seen["duels"]) == 2, seen["duels"]
    assert pd.event_flags.get("cup_wins") == 1
    valeria = npc("Valeria")
    pc.rect.x, pc.rect.y = valeria.rect.x - 64, valeria.rect.y
    valeria.interact_object(ic)
    await drive(lambda n: "win", shots={1: "vega_talk"})

    # 3. the Pokemon Dome
    pc.rect.x, pc.rect.y = 4 * 64, 7 * 64
    map_helpers.reload_map(ic, mapinfo.PokemonDomeEntrance)
    await wait(6)
    shot("dome_entrance")
    pc.rect.x, pc.rect.y = 4 * 64, 0
    mapinfo.PokemonDomeEntranceTopLeftExit().step_on(ic)
    await drive(lambda n: "win", shots={1: "dome_gate_closed"})
    assert type(ic.map_holder.current_map).__name__ == "PokemonDomeEntrance", "the gate let us in"
    assert pc.rect.y == 64, pc.rect.y
    for club, (members, master) in tcg_decks.CLUBS.items():
        for m in members + (master,):
            pd.beaten[m] = 1
    pc.rect.x, pc.rect.y = 4 * 64, 0
    mapinfo.PokemonDomeEntranceTopLeftExit().step_on(ic)
    await wait(6)
    assert type(ic.map_holder.current_map).__name__ == "PokemonDomeInterior"
    pc.rect.x, pc.rect.y = 7 * 64, 13 * 64
    await wait(4)
    shot("dome_interior")
    seen["duels"].clear()
    herald = npc("Herald")
    stand_below(herald)
    herald.interact_object(ic)
    await drive(lambda n: "lose" if n == "Gorman" else "win", shots={2: "herald_rules", 4: "gm1_title", 5: "gm1_scarlet"})
    assert seen["duels"] == ["Scarlet", "Ivy", "Gorman"], seen["duels"]
    assert not pd.event_flags.get("champion")
    seen["duels"].clear()
    herald.interact_object(ic)
    await drive(lambda n: "win", shots={22: "champion_title", 23: "celeste", 26: "celeste_lost", 27: "crowned"})
    print("dome duels:", seen["duels"])
    # the midpoint (dome_midpoint.py): black cards, then Malinda storms in; no credits any more
    assert seen["duels"] == list(tcg_decks.GRAND_MASTERS) + [tcg_decks.CHAMPION, "Malinda"], seen["duels"]
    assert pd.event_flags.get("champion") and seen["credits"] == 0
    assert sorted(pd.event_flags.get("black_cards") or []) == sorted(tcg_decks.GRAND_MASTERS)
    assert pd.event_flags.get("midpoint") and pd.event_flags.get("ex_cards") == 4
    assert mapinfo.neo_open(ic), "the flights did not open"
    assert not any(getattr(n, "name", "") == "Malinda" for n in ic.current_npcs.current_npcs), "Malinda stayed"
    shot("malinda_gone")
    # an old save: crowned before the midpoint existed. The Herald brings Malinda in; losing still counts
    pd.event_flags["midpoint"] = False
    pd.event_flags["ex_cards"] = 0
    seen["duels"].clear()
    stand_below(herald)
    herald.interact_object(ic)
    await drive(lambda n: "lose", shots={3: "malinda_old_save"})
    assert seen["duels"] == ["Malinda"], seen["duels"]
    assert pd.event_flags.get("midpoint") and pd.event_flags.get("ex_cards") == 4
    print("midpoint: ok")
    for name in ("Scarlet", "Celeste"):
        n = npc(name)
        pc.rect.x, pc.rect.y = n.rect.x, n.rect.y + 64
        n.interact_object(ic)
        await drive(lambda n: "win", shots={1: name.lower() + "_after"})

    # the credits themselves (credits.py): the roll beside the pictures, then Brendan; no player data, so the
    # Unlimited unlock (part_c_test.py covers it) leaves the options file alone
    c = credits.Context(screen, ph, None)
    c.build()
    for i, f in enumerate((credits.FADE + 40, 900, 2000, 3500)):
        c.index, c.frame = 0, f
        c.draw()
        shot("credits_%d" % i)
    total = sum(c.length(k) for k, _d in c.beats if k != "brendan")
    print("credits: %d beats, about %.0f s" % (len(c.beats), total / 60))
    ph.game_phase = "credits"
    c.jump_to_brendan()
    for _ in range(4000):
        c.update([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])
        if ph.game_phase != "credits":
            break
    assert ph.game_phase == "overworld", "the credits did not hand back"
    shot("credits_end")

    # 4. the medal case
    await wait(4)
    pm = pause_menu.PauseMenu(screen, ic)
    pm.update([])
    shot("start_menu")
    pm.mode = "medals"
    for k in (0, 2, 9):
        pm.medal_index = k
        ow.update([])
        pm.update([])
        shot("medals_%d" % k)
    pd.event_flags["cup_wins"] = 0
    pd.event_flags["champion"] = False
    for m in tcg_decks.CLUBS["Rock"][0][:1] + (tcg_decks.CLUBS["Psychic"][1],):
        pass
    del pd.beaten["Old Shale"]
    pm.medal_index = 6
    pm.update([])
    shot("medals_missing")

    # a real duel against the Champion and a Grand Master, for the name plate
    for who in ("Celeste", "Scarlet"):
        d = duel.Context(screen, ph)
        ph.game_phase = "duel"
        ph.duel = {"player_deck": tcg_decks.STARTERS["water"][1], "opponent_deck": tcg_decks.NPC_DECKS[who][1],
                   "opponent_name": who, "portrait": tournaments.portrait_of(who), "difficulty": "hard"}
        rnd = random.Random(1)
        for frame in range(1600):
            ev = []
            if rnd.random() < 0.2:
                ev.append(pygame.event.Event(pygame.KEYDOWN, key=key(rnd.choice(["affirm", "affirm", "down"]))))
            d.update(ev)
            if d.result == "error":
                print("DUEL ERROR", d.error)
                errors += 1
                break
            if frame == 900:
                shot("duel_vs_" + who.lower())
            await asyncio.sleep(0)
    print("done, errors:", errors)


try:
    CPU_ERRORS = cpu_games(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)
