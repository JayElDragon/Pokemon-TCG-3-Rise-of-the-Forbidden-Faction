"""Records moving on the island maps from place to place, as in the original game, then the
rooms moved onto the walking grid (the Neo airport's gate carpet, the FF base gate). Headless.

The PC save is backed up first and put back afterwards.

    python tools/roads_gif.py  -> tools/shots/roads.gif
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_roadsgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import ff_base  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "roads.gif")
EVERY = 2
FRAME_MS = 66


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


FRAMES = []
COUNT = [0]


def grab():
    COUNT[0] += 1
    if COUNT[0] % EVERY == 0:
        s = pygame.image.tobytes(screen, "RGB")
        FRAMES.append(Image.frombytes("RGB", screen.get_size(), s).resize((320, 288), Image.NEAREST))


async def main():
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.event_flags["nightmare_done"] = True
    pd.event_flags["neo_greeted"] = True
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ow = overworld.Context(screen, PhaseHandler())
    ic = ow.inner_context
    pc = ic.player_character

    async def step(events=()):
        ow.update(list(events))
        grab()
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def walk(direction, tiles, limit=200):
        start = (pc.rect.x, pc.rect.y)
        dx, dy = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}[direction]
        goal = (start[0] + dx * 64 * tiles, start[1] + dy * 64 * tiles)
        HELD.keys.add(key(direction))
        n = 0
        while n < limit:
            n += 1
            await step()
            if (dx and (pc.rect.x - goal[0]) * dx >= 0) or (dy and (pc.rect.y - goal[1]) * dy >= 0):
                break
        HELD.keys.clear()
        await wait(6)

    async def go(room, cell, facing="down"):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        map_helpers.reload_map(ic, room)
        await wait(20)

    async def road(direction):
        """Tap a direction on an island map and wait until the player stands on the next place."""
        HELD.keys.add(key(direction))
        await step()
        HELD.keys.clear()
        n = 0
        while (getattr(ic, "road", None) or pc.pixels_remaining) and n < 400:
            n += 1
            await step()
        await wait(14)

    # TCG Island: from Mason's lab, place to place along the roads
    await go(mapinfo.TcgIsland, (1, 7))
    for d in ("right", "right", "up", "up", "right", "down", "down"):
        await road(d)

    # Neo Continent: from the airport round to the Old Temple, and over to the dark land
    await go(mapinfo.NeoContinent, (1, 2))
    for d in ("right", "right", "down", "down"):
        await road(d)
    await go(mapinfo.NeoContinent, (8, 2))
    for d in ("down", "down", "down"):
        await road(d)

    # the Neo airport: the gate's carpet is the two rows the player walks on
    await go(mapinfo.AirportNeo, (4, 7), "left")
    await walk("left", 3)
    await walk("up", 1)
    await walk("up", 1, limit=30)
    await walk("right", 2)
    await wait(10)

    # the FF base gate: the wall ends on the cell's edge
    await go(ff_base.FfBaseOutside, (1, 5), "up")
    await walk("up", 3)
    await walk("up", 1, limit=30)
    await walk("right", 2)
    await wait(20)


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
FRAMES[0].save(OUT, save_all=True, append_images=FRAMES[1:], duration=FRAME_MS, loop=0, optimize=True)
print(len(FRAMES), "frames ->", OUT, os.path.getsize(OUT) // 1024, "KB")
