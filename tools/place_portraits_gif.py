"""Records talking to Part B's people with their new portraits (tools/place_portraits.py), headless.

The PC save is backed up first and put back afterwards.

    python tools/place_portraits_gif.py  -> tools/shots/place_portraits.gif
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_portraitgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import map_npcs  # noqa: E402
import neo_clubs  # noqa: E402
import neo_places  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "place_portraits.gif")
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

    def free(cell):
        rooms = ic.map_holder.current_map
        r = pygame.Rect(cell[0] * 64, cell[1] * 64, 64, 64)
        w, h = rooms.bg_image.get_size()
        if not (0 <= r.x < w and 0 <= r.y < h):
            return False
        return not any(o.colliderect(r) for o in ic.collision_manager.obstacles)

    async def talk_to(cell, frames=70):
        """Stand next to the cell, face it, press A, show the first box, then clear the talk."""
        for (dx, dy), facing in (((0, 1), "up"), ((-1, 0), "right"), ((1, 0), "left"), ((0, -1), "down")):
            spot = (cell[0] + dx, cell[1] + dy)
            if free(spot):
                break
        pc.rect.x, pc.rect.y = spot[0] * 64, spot[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()
        await wait(8)
        await step([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])
        await wait(frames)
        ic.event_manager.event_queue.clear()
        ic.map_input_lock.unlock()
        ic.current_dialogue.__init__(screen, "")
        await wait(4)

    async def room(cls, people):
        pc.rect.x, pc.rect.y = 64, 64
        map_helpers.reload_map(ic, cls)
        await wait(6)
        for cell in people:
            await talk_to(cell)

    import mapinfo as M
    await room(M.AirportTcg, [map_npcs.Nadia.tile])
    await room(M.AirportNeo, [map_npcs.NeoGreeter.tile, map_npcs.StadiumFan.tile, map_npcs.Traveller.tile,
                              map_npcs.NeoNadia.tile])
    await room(neo_places.GullPier, [neo_places.FisherNed.tile, neo_places.SailorBea.tile])
    await room(neo_places.OldTemple, [neo_places.ScholarIngrid.tile])
    await room(neo_places.WanderingImakooky, [neo_places.IMAKOOKY_CELL])
    await room(M.NeoColorlessClub, [neo_clubs.extra_npcs("Colorless")[0].tile])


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
