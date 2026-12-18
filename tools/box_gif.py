"""Records the booster boxes as the game shows them, as GIFs in tools/shots/box_gifs/:

    cajas_tienda.gif          every set's box on Penny's shelf, one after the other
    caja_<set>.gif            buying that set's box: the shelf, then the first pack opening

No window: the shop runs headless in real time (its animations follow the clock). The PC save
and options are moved aside first and put back afterwards.

    python tools/box_gif.py [set ...]       (default: the six Neo-era sets)
"""
import asyncio
import os
import shutil
import sys
import time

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

SAVE_BACKUP = player.SAVE_FILE + ".bak_boxgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import options  # noqa: E402

OPT_BACKUP = options.OPTIONS_FILE + ".bak_boxgif"
if os.path.exists(options.OPTIONS_FILE):
    shutil.move(options.OPTIONS_FILE, OPT_BACKUP)

import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import shop  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "box_gifs")
FPS = 12
SHOPS = []
_init = shop.Shop.__init__


def _record(self, ic):
    _init(self, ic)
    SHOPS.append(self)


shop.Shop.__init__ = _record


class Held:
    def __getitem__(self, k):
        return False


pygame.key.get_pressed = lambda: Held()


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


def frame():
    """The whole 640x576 screen (the text is drawn at full size, so it is not halved)."""
    raw = pygame.image.tobytes(screen, "RGB")
    return Image.frombytes("RGB", screen.get_size(), raw)


def save_gif(frames, name):
    path = os.path.join(OUT, name)
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=255) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0, optimize=False)
    print(name, len(frames), "frames", os.path.getsize(path) // 1024, "KB")


async def main(sets):
    os.makedirs(OUT, exist_ok=True)
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.event_flags["met_penny"] = True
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
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def press(button, after=8):
        await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
        await wait(after)

    async def record(seconds, frames, until=None):
        """Real-time frames at FPS for `seconds` (or until `until()` is true)."""
        t_end = time.time() + seconds
        nxt = time.time()
        while time.time() < t_end and not (until and until()):
            await step()
            if time.time() >= nxt:
                frames.append(frame())
                nxt += 1.0 / FPS
            time.sleep(0.004)

    async def open_shop():
        n0 = len(SHOPS)
        pc.rect.x, pc.rect.y = 7 * 64, 5 * 64
        pc.facing_direction = "up"
        await press("affirm", 4)
        for _ in range(30):
            if len(SHOPS) > n0:
                await wait(6)
                return SHOPS[-1]
            await wait(20)
            await press("affirm", 12)
        raise AssertionError("the shop did not open")

    pc.rect.x, pc.rect.y = 5 * 64, 11 * 64
    map_helpers.reload_map(ic, mapinfo.AirportTcg)
    await wait(30)

    # 1. every box on the shelf
    sh = await open_shop()
    order = [e.value for e in sh.sets.entries]
    frames = []
    for i, sid in enumerate(order):
        if i:
            await press("down", 1)
        assert sh.set_id == sid, (sh.set_id, sid)
        await record(2.0, frames)
    save_gif(frames, "cajas_tienda.gif")

    # 2. buying each chosen set's box: shelf, confirm, first pack opening, START
    for sid in sets:
        while sh.set_id != sid:
            await press("up" if order.index(sh.set_id) > order.index(sid) else "down", 1)
        pd.coins = tcg_decks.box_price("base1")
        frames = []
        await record(1.2, frames)
        await press("affirm", 2)                      # the set: items
        await press("down", 2)                        # Booster box
        await record(1.2, frames)
        await press("affirm", 2)                      # confirm
        await record(0.8, frames)
        await press("affirm", 2)                      # yes: the opening starts
        assert sh.mode == "opening", sh.mode
        op = sh.opening
        browse = op.times()[2]
        await record(browse / 1000.0 + 1.5, frames, until=lambda: op.elapsed() > browse + 1500)
        await press("start", 4)                       # skip the other 35 packs
        await record(0.8, frames)
        save_gif(frames, "caja_%s.gif" % sid)
        for _ in range(4):                            # back to the set list
            if sh.mode == "sets":
                break
            await press("cancel", 4)


if __name__ == "__main__":
    chosen = sys.argv[1:] or ["neo1", "neo2", "neo3", "neo4", "si1", "basep"]
    try:
        asyncio.run(main(chosen))
    finally:
        for f, bak in ((player.SAVE_FILE, SAVE_BACKUP), (options.OPTIONS_FILE, OPT_BACKUP)):
            if os.path.exists(bak):
                shutil.move(bak, f)
            elif os.path.exists(f):
                os.remove(f)
