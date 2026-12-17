"""Records the midpoint in the Pokemon Dome: a Grand Master's black card, then Malinda storms in,
duels (the duel itself is skipped: a win), runs off, and the black cards turn into ex. Headless.

The PC save is backed up first and put back afterwards.

    python tools/dome_gif.py  -> tools/shots/dome_midpoint.gif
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_domegif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import ff_base  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "dome_midpoint.gif")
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
    import dome_midpoint
    from gauntlet import Gauntlet
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    pd.player_name = "Mark"
    for club, (members, master) in tcg_decks.CLUBS.items():
        for m in members + (master,):
            pd.beaten[m] = 1
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    pc = ic.player_character

    async def step(events=()):
        if ph.game_phase == "duel":
            ph.last_duel_result = "win"
            ph.game_phase = "overworld"
        ow.update(list(events))
        grab()
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def talk(limit=900):
        n = 0
        while n < limit and (ic.map_input_lock or ic.event_manager.event_queue or ph.game_phase != "overworld"):
            n += 1
            await wait(30)
            await step([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])

    pc.rect.x, pc.rect.y = 9 * 64, 11 * 64
    pc.facing_direction = "up"
    map_helpers.reload_map(ic, mapinfo.PokemonDomeInterior)
    await wait(20)
    # the last Grand Master's black card, then the Champion is crowned and Malinda comes
    pd.event_flags["black_cards"] = ["Scarlet", "Ivy", "Gorman"]
    g = Gauntlet(ic)
    g.steps.append(g.say("...I lost. You've earned this.", "Silas"))
    g.steps.append(("call", lambda g2: dome_midpoint.black_card(g2, ic, "Silas")))
    g.steps.append(g.say("TCG Island has a new Champion!", "Herald"))
    pd.event_flags["champion"] = True
    g.steps += dome_midpoint.malinda_steps(g, ic)
    g.start()
    await talk()
    await wait(30)
    assert pd.event_flags.get("midpoint") and pd.event_flags.get("ex_cards") == 4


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
