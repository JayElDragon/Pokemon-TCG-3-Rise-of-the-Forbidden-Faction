"""Plays the Wandering Imakooky? desert in the real game, headless, checks it and records a GIF
(tools/shots/imakooky.gif): in from the tent on the Neo map, his greeting, a loss (his line), two
wins (4 boosters each, a promo on the second), out over the edge. The PC save is backed up first
and put back.

    python tools/imakooky_test.py
"""
import asyncio
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import player  # noqa: E402

SAVE_BACKUP = player.SAVE_FILE + ".bak_imakooky"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import audio  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import neo_places as NP  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

EVERY = 3
FRAME_MS = 90
FAILS = []
DUELS = []
RESULT = ["win"]
SEEN = []          # every dialogue page shown, in order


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
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    pc = ic.player_character
    frames = []
    count = [0]

    def grab():
        count[0] += 1
        if count[0] % EVERY == 0:
            s = pygame.image.tobytes(screen, "RGB")
            frames.append(Image.frombytes("RGB", screen.get_size(), s).resize((320, 288), Image.NEAREST))

    async def step(events=()):
        if ph.game_phase == "duel":            # every duel is won on the spot
            DUELS.append(ph.duel.get("opponent_name"))
            ph.last_duel_result = RESULT[0]
            ph.won_last_duel = RESULT[0] == "win"
            ph.game_phase = "overworld"
        ow.update(list(events))
        try:
            t = " ".join(ic.current_dialogue.lines)
            if t and (not SEEN or SEEN[-1] != t):
                SEEN.append(t)
        except Exception:
            pass
        grab()
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def press(button, after=8):
        await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
        await wait(after)

    def busy():
        return bool(ic.map_input_lock) or bool(ic.event_manager.event_queue)

    def said():
        return " ".join(ic.current_dialogue.lines)

    async def walk(direction, tiles, limit=400):
        start = (pc.rect.x, pc.rect.y)
        dx, dy = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}[direction]
        goal = (start[0] + dx * 64 * tiles, start[1] + dy * 64 * tiles)
        HELD.keys.add(key(direction))
        here = ic.map_holder.current_map
        n = 0
        while n < limit:
            n += 1
            await step()
            if ic.map_holder.current_map is not here:
                HELD.keys.clear()          # a new room: stop at the arrival spot
                while pc.pixels_remaining:
                    await step()
                break
            if busy() or (dx and (pc.rect.x - goal[0]) * dx >= 0) or (dy and (pc.rect.y - goal[1]) * dy >= 0):
                break
        HELD.keys.clear()
        await wait(8)

    def put(room, cell, facing):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()
        map_helpers.reload_map(ic, room)

    def face(cell, facing):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()

    def room():
        return type(ic.map_holder.current_map).__name__

    def save(name):
        if frames:
            out = os.path.join(ROOT, "tools", "shots", "imakooky%s.gif" % name)
            frames[0].save(out, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=True)
            print("   %d frames -> %s" % (len(frames), out))
        frames.clear()

    async def through(limit=80, gap=22, log=None):
        """Press A until the player is free again (duels win on their own)."""
        n = 0
        while busy() and n < limit:
            n += 1
            await press("affirm", gap)
            if log is not None:
                log.append(said())
        await wait(10)

    def pos():
        return (pc.rect.x // 64, pc.rect.y // 64)

    put(mapinfo.NeoContinent, NP.DESERT_DOOR, "up")
    await wait(10)
    await press("affirm", 24)
    check(room() == "WanderingImakooky", "Desert: A on the tent goes in (%s)" % room())
    check(pos() == NP.DESERT_ARRIVE, "Desert: arrives below him (%s)" % (pos(),))
    check(audio.wanted_track(ph, ow) == "desert", "Desert: its own theme")
    await walk("up", 3)
    check(pos() == (6, 4), "Desert: he blocks the way (%s)" % (pos(),))

    async def talk():
        face((6, 4), "up")
        await wait(4)
        mark = len(SEEN)
        await press("affirm", 24)
        await through(gap=22)
        return " ".join(SEEN[mark:])

    RESULT[0] = "loss"
    log = await talk()
    check("magical, mystical" in log, "Imakooky?: his greeting")
    check("I won? That can't be right" in log, "Imakooky?: his line when he wins")
    RESULT[0] = "win"
    pool = sum(pd.card_pool.values())
    promos = sum(n for k, n in pd.card_pool.items() if k.startswith("basep"))
    log = await talk()
    check("making me the winner" in log and "how many booster packs" in log, "Imakooky?: his lines when he loses")
    check("4 booster packs" in log, "Imakooky?: 4 boosters (%r)" % log[-160:])
    check(sum(pd.card_pool.values()) - pool >= 4 * 9, "Imakooky?: the boosters are in the pool")
    check("Here's your prize" not in log, "Imakooky?: no card on the first win")
    log = await talk()
    check("Here's your prize" in log and "No need to thank me" in log, "Imakooky?: a card on the second win")
    check(sum(n for k, n in pd.card_pool.items() if k.startswith("basep")) > promos, "Imakooky?: the promo is in the pool")
    face((6, 4), "right")
    await walk("right", 6)
    await wait(10)
    check(room() == "NeoContinent" and pos() == NP.DESERT_DOOR, "Desert: the edge leads back to the tent (%s %s)" % (room(), pos()))
    save("")


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
