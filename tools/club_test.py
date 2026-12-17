"""Checks the club duellists without a window:

1. CPU-vs-CPU games for every club deck (masters against their own members).
2. Walks into each club map and saves a screenshot with the duellists in place.
3. Talks to a master before and after beating the members, fakes a win and checks the
   medal shows up in the reward text and in the START menu.
4. Starts a real duel against a master and saves a screenshot of the board.

Screenshots go to tools/shots/clubs/. The PC save is backed up first and put back afterwards.

    python tools/club_test.py [games_per_deck]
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_clubtest"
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
SHOTS = os.path.join(ROOT, "tools", "shots", "clubs")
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


async def main(per_deck):
    errors = CPU_ERRORS

    # a save that skips the opening and has a deck
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context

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

    # 2. every club with its people
    clubs = {"Fighting": mapinfo.FightingClub, "Water": mapinfo.WaterClub, "Fire": mapinfo.FireClub,
             "Grass": mapinfo.GrassClub, "Lightning": mapinfo.LightningClub, "Psychic": mapinfo.PsychicClub,
             "Rock": mapinfo.RockClub, "Science": mapinfo.ScienceClub}
    for club, cls in clubs.items():
        ic.player_character.rect.x, ic.player_character.rect.y = 6 * 64, 8 * 64
        map_helpers.reload_map(ic, cls)
        await wait(6)
        names = sorted(getattr(n, "name", "") or n.__class__.__name__ for n in ic.current_npcs.current_npcs)
        print(club, "club:", len(names), "duellists")
        shot("club_" + club.lower())

    # 3. a master before and after the members
    map_helpers.reload_map(ic, mapinfo.FireClub)
    await wait(4)
    blaise = next(n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == "Blaise")
    blaise.interact_object(ic)
    await wait(10)
    shot("blaise_locked")
    for _ in range(4):
        await press("affirm", 30)
    assert ph.game_phase == "overworld", "the master duelled before the members were beaten"
    for n in tcg_decks.CLUBS["Fire"][0]:
        ow.player_data.beaten[n] = 1
    blaise.interact_object(ic)
    for i in range(8):
        await press("affirm", 30)
        if i < 3:
            shot("blaise_talk")
        if ph.game_phase == "duel":
            break
    assert ph.game_phase == "duel", "the master's duel did not start"
    assert ph.duel["difficulty"] == "hard"
    # fake the result and go back to the island
    ph.last_duel_result = "win"
    ph.game_phase = "overworld"
    for i in range(6):
        await wait(20)
        shot("blaise_after")
        await press("affirm", 30)
    assert "Blaise" in ow.player_data.beaten
    assert tcg_decks.medals(ow.player_data.beaten) == ["Fire"], tcg_decks.medals(ow.player_data.beaten)
    await wait(20)
    await press("start", 10)
    shot("start_menu_medal")
    await press("cancel", 10)

    # 4. a real duel against a master, to see the board's name plate
    d = duel.Context(screen, ph)
    ph.game_phase = "duel"
    ph.duel = {"player_deck": tcg_decks.STARTERS["water"][1], "opponent_deck": tcg_decks.NPC_DECKS["Dr. Helix"][1],
               "opponent_name": "Dr. Helix", "portrait": map_npcs.DrHelix().portrait, "difficulty": "hard"}
    rnd = random.Random(1)
    for frame in range(2500):
        ev = []
        if rnd.random() < 0.2:
            ev.append(pygame.event.Event(pygame.KEYDOWN, key=key(rnd.choice(["affirm", "affirm", "down", "cancel"]))))
        d.update(ev)
        if d.result == "error":
            print("DUEL ERROR", d.error)
            errors += 1
            break
        if frame in (600, 1500):
            shot("duel_vs_master")
        await asyncio.sleep(0)
    print("done, errors:", errors)


try:
    CPU_ERRORS = cpu_games(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    asyncio.run(main(0))
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)
