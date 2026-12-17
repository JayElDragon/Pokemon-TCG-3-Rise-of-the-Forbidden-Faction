"""Records the redrawn portraits in the real game, headless, to a GIF: in each Neo club, a word
with every character whose portrait was redrawn (tools/redraw_portraits.py).

The PC save is backed up first and put back afterwards.

    python tools/redraw_gif.py  -> tools/shots/redraw_portraits.gif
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_redrawgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "redraw_portraits.gif")
EVERY = 3          # keep one frame in two
FRAME_MS = 90      # a bit faster than the game (one frame in three)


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
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    pc = ic.player_character

    async def step(events=()):
        ow.update(list(events))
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

    async def read_all():
        n = 0
        while busy() and n < 10:
            n += 1
            await wait(28)
            await press("affirm", 6)

    async def walk(direction, tiles, limit=400):
        """Hold a direction until the player has gone that many tiles (or the map changed)."""
        start, room = (pc.rect.x, pc.rect.y), type(ic.map_holder.current_map)
        dx, dy = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}[direction]
        goal = (start[0] + dx * 64 * tiles, start[1] + dy * 64 * tiles)
        HELD.keys.add(key(direction))
        n = 0
        while n < limit:
            n += 1
            await step()
            if type(ic.map_holder.current_map) is not room:
                break
            if (dx and (pc.rect.x - goal[0]) * dx >= 0) or (dy and (pc.rect.y - goal[1]) * dy >= 0):
                break
        HELD.keys.clear()
        await wait(8)

    import neo_club_cells
    WHO = ("Samuraisin", "Jock Penton", "Manny Penton", "Chopper", "Tyra", "Anthonie", "Gizelle")
    for door_cls in mapinfo.NEO_CLUB_DOORS:
        door = door_cls()
        club = door.club_text.split()[0]
        members, leader = tcg_decks.NEO_CLUBS[club]
        if not any(n in WHO for n in tuple(members) + (leader,)):
            continue
        pc.rect.x, pc.rect.y = door.rect.x, door.rect.y
        pc.facing_direction = "down"
        map_helpers.reload_map(ic, mapinfo.NeoContinent)
        await wait(10)
        await press("affirm", 12)           # in
        data = neo_club_cells.CLUBS[club.lower()]
        busy_cells = set(map(tuple, data["blocked"])) | {(x, y) for x, y, _f in data["seats"]} | {tuple(data["leader"])}
        for npc in list(ic.current_npcs.current_npcs):
            if npc.name not in WHO:
                continue
            mx, my = npc.rect.x // 64, npc.rect.y // 64
            for nx, ny, f in ((mx, my + 1, "up"), (mx - 1, my, "right"), (mx + 1, my, "left"), (mx, my - 1, "down")):
                if (nx, ny) not in busy_cells:
                    break
            pc.rect.x, pc.rect.y = nx * 64, ny * 64
            pc.facing_direction = f
            await wait(8)
            npc.interact_object(ic)
            text = getattr(npc, "text", None)
            for _ in (text if isinstance(text, list) else [text]):
                await wait(36)              # the line, with the portrait
                await press("affirm", 4)
            await wait(16)
            for _ in range(3):
                await press("cancel", 14)
            n = 0
            while busy() and n < 12:
                n += 1
                await press("cancel", 10)
            await wait(6)
        sx, sy = data["spawn"]
        pc.rect.x, pc.rect.y = sx * 64, (sy - 1) * 64
        await walk("down", 4)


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
