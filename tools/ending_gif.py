"""Records the ending (Part C) in the real game, headless, as a GIF:

    Malinda's last line and the 4 ex cards, Dr. Máson walks in, the glitch and the step back, the
    greyscale flashback, the glitch duel (a moment of the real duel with a nonsense prize card; the rest
    is skipped as a win), M̷áson fading away, Rolando, the walk out, white, the credits (sped up, as
    with A held), Brendan's message, the Neo Airport; then the post-game: Malinda's class and the
    Troopers.

The PC save and the options file are backed up first and put back afterwards.

    python tools/ending_gif.py  -> tools/shots/ending.gif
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_endinggif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import options  # noqa: E402

OPTIONS_BACKUP = options.OPTIONS_FILE + ".bak_endinggif"
if os.path.exists(options.OPTIONS_FILE):
    shutil.copy(options.OPTIONS_FILE, OPTIONS_BACKUP)

import credits  # noqa: E402
import ff_base  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import postgame  # noqa: E402
import tcg_decks  # noqa: E402
import ui  # noqa: E402
from gauntlet import Gauntlet  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "ending.gif")
EVERY = 3
FRAME_MS = 50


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


def grab(force=False):
    COUNT[0] += 1
    if force or COUNT[0] % EVERY == 0:
        s = pygame.image.tobytes(screen, "RGB")
        FRAMES.append(Image.frombytes("RGB", screen.get_size(), s).resize((320, 288), Image.NEAREST))


async def main():
    ui.TEXT_CPS = 90
    pd = player.PlayerData()
    pd.event_flags.update(opening_cutscene=True, brought_deck="fire", ex_cards=4, ff_mirror=True,
                          malinda_talked=True, stranger=4)   # the stranger was seen long before
    pd.deck = dict(tcg_decks.STARTERS["water"][1])
    pd.deck_name = "Test Deck"
    pd.player_name = "Mark"
    pd.beaten.update({n: 1 for n in tcg_decks.NEO_MASTERS})
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    pc = ic.player_character
    cr = credits.Context(screen, ph, pd)
    show_duel = {"done": False}

    async def glitch_duel_moment():
        """A second or two of the real duel against M̷áson, with the first nonsense prize card."""
        import duel
        import ending
        d = duel.Context(screen, ph)
        duel.SPEED = 0.05
        for frame in range(260):
            ev = []
            if frame % 9 == 0:
                ev.append(pygame.event.Event(pygame.KEYDOWN, key=key("affirm")))
            if frame == 120 and d.game:
                asyncio.get_event_loop().create_task(d.show_notice(ph.duel["prize_lines"][0]))
            if frame == 200:
                d.glitch_at = 0
            if 120 <= frame < 200:
                ev = []
            d.update(ev)
            if frame >= 60:
                grab()
            await asyncio.sleep(0)
        if d.task and not d.task.done():
            d.task.cancel()
        duel.SPEED = 1.0
        _ = ending

    async def step(events=()):
        if ph.game_phase == "duel":
            if ph.duel.get("glitch") and not show_duel["done"]:
                show_duel["done"] = True
                await glitch_duel_moment()
            ph.last_duel_result = "win"
            ph.game_phase = "overworld"
        if ph.game_phase == "credits":
            cr.update(list(events))
            if cr.started and cr.beats[cr.index][0] != "brendan":
                COUNT[0] += 1                  # the pictures (sped up): one frame in four
                if COUNT[0] % 4 == 0:
                    grab(force=True)
            else:
                grab()
            await asyncio.sleep(0)
            return
        ow.update(list(events))
        grab()
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def press(button, after=6):
        await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
        await wait(after)

    def gauntlet():
        for ev in ic.event_manager.event_queue:
            g = getattr(ev[0], "__self__", None)
            if isinstance(g, Gauntlet):
                return g
        return None

    def busy():
        return bool(ic.map_input_lock) or bool(ic.event_manager.event_queue) or ph.game_phase != "overworld"

    async def drive(answers=(), gap=40, limit=4000):
        answers = list(answers)
        n = 0
        while busy() and n < limit:
            n += 1
            if ph.game_phase == "credits":
                brendan = cr.started and cr.beats[cr.index][0] == "brendan"
                if brendan:
                    HELD.keys.discard(key("affirm"))
                    await wait(gap)
                    await press("affirm", 2)
                else:
                    HELD.keys.add(key("affirm"))
                    await step()
                continue
            HELD.keys.discard(key("affirm"))
            g = gauntlet()
            if g and g.i < len(g.steps) and g.steps[g.i][0] == "choice" and g.entered and g.choice and g.choice.menu:
                await wait(20)
                for _ in range(answers.pop(0) if answers else 0):
                    await press("down", 8)
                await press("affirm", 4)
                continue
            if g and g.i < len(g.steps) and g.steps[g.i][0] == "overlay":
                await step()
                continue
            await wait(gap)
            await press("affirm", 2)

    def put(room, cell, facing):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()
        map_helpers.reload_map(ic, room)

    # the throne room: the last Malinda duel, then the ending
    put(ff_base.FfThroneRoom, (5, 3), "up")
    await wait(20)
    malinda = next(n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == "Malinda")
    malinda.interact_object(ic)
    await drive(answers=[0, 0])
    await wait(30)
    # the post-game: Malinda's class
    put(ff_base.FfThroneRoom, (5, 7), "up")
    await wait(30)
    teacher = next(n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == "Malinda")
    pc.rect.x, pc.rect.y = teacher.sprite.rect.x, teacher.sprite.rect.y + 64
    teacher.interact_object(ic)
    await drive(answers=[1])
    await wait(20)
    # and the Troopers
    put(mapinfo.NeoContinent, postgame.HALL_DOOR, "down")
    await wait(4)
    mapinfo.NeoLakesideHallEntrance().interact_self(ic)
    await wait(20)
    red = ic.current_npcs.current_npcs[0]
    pc.rect.x, pc.rect.y = red.sprite.rect.x, red.sprite.rect.y + 64
    red.interact_object(ic)
    await drive(answers=[0])
    await wait(30)


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)
    if os.path.exists(OPTIONS_BACKUP):
        shutil.move(OPTIONS_BACKUP, options.OPTIONS_FILE)
    elif os.path.exists(options.OPTIONS_FILE):
        os.remove(options.OPTIONS_FILE)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
FRAMES[0].save(OUT, save_all=True, append_images=FRAMES[1:], duration=FRAME_MS, loop=0, optimize=True)
print(len(FRAMES), "frames ->", OUT, os.path.getsize(OUT) // 1024, "KB")
