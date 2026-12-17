"""Records a tour of the eight Neo Continent clubs in the real game, headless, to a GIF:
for each club, its name on the map, A to go in, a walk up to the stage and back out the door.

The PC save is backed up first and put back afterwards.

    python tools/neo_map_gif.py  -> tools/shots/neo_map.gif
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_neoclubgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "neo_clubs%s.gif" % "".join("_" + a.lower() for a in sys.argv[1:]))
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

    only = [a.lower() for a in sys.argv[1:]]     # e.g. "metal": just that club
    for door_cls in mapinfo.NEO_CLUB_DOORS:
        door = door_cls()
        if only and door.club_text.split()[0].lower() not in only:
            continue
        pc.rect.x, pc.rect.y = door.rect.x, door.rect.y
        pc.facing_direction = "down"
        map_helpers.reload_map(ic, mapinfo.NeoContinent)
        await wait(24)                      # the club's name on the map
        await press("affirm", 12)           # in
        await walk("up", 3)
        # step up to the Club Leader and talk: he sends you to his members first
        import neo_club_cells
        data = neo_club_cells.CLUBS[door.club_text.split()[0].lower()]
        busy_cells = set(map(tuple, data["blocked"])) | {(x, y) for x, y, _f in data["seats"]}
        lx, ly = data["leader"]
        for nx, ny in ((lx, ly + 1), (lx - 1, ly), (lx + 1, ly), (lx, ly - 1)):
            if (nx, ny) not in busy_cells:
                break
        await wait(6)
        pc.rect.x, pc.rect.y = nx * 64, ny * 64
        await wait(10)
        lead = next(n for n in ic.current_npcs.current_npcs if n.name == tcg_decks.NEO_CLUBS[door.club_text.split()[0]][1])
        lead.interact_object(ic)
        await read_all()
        await wait(10)
        # and to the first member, saying "Not now" to the duel
        pick = int(os.environ.get("NEO_GIF_MEMBER", "0"))     # which member to talk to (0-2)
        mx, my, _f = data["seats"][pick]
        for nx, ny in ((mx, my + 1), (mx - 1, my), (mx + 1, my), (mx, my - 1)):
            if (nx, ny) not in busy_cells and (nx, ny) != (lx, ly):
                break
        pc.rect.x, pc.rect.y = nx * 64, ny * 64
        await wait(8)
        member = next(n for n in ic.current_npcs.current_npcs if n.name == tcg_decks.NEO_CLUBS[door.club_text.split()[0]][0][pick])
        member.interact_object(ic)
        lines = member.text if isinstance(member.text, list) else [member.text]
        for _ in lines:
            await wait(28)
            await press("affirm", 6)
        await wait(14)
        for _ in range(3):
            await press("cancel", 16)
        await read_all()
        await wait(8)
        sx, sy = data["spawn"]
        pc.rect.x, pc.rect.y = sx * 64, (sy - 1) * 64
        await wait(6)
        await walk("down", 4)               # out the door
        await wait(16)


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
