"""Records the game played with the touch buttons only, on a wide phone screen (2400x1080 drawn
at half size, the picture filling the height with more of the map on each side): walking with the d-pad (sliding the thumb across it), START for the menu, the
d-pad in the menu, B to close. The finger shows as a dot. Headless.

The PC save is backed up first and put back afterwards.

    python tools/touch_gif.py  -> tools/shots/touch.gif
"""
import asyncio
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["GB3_TOUCH"] = "1"
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

pygame.init()
WIN = (1200, 540)
pygame.display.set_mode(WIN)
import display  # noqa: E402

screen = display.init()
display._state["window"] = pygame.display.set_mode(WIN)
display._layout()

import player  # noqa: E402

SAVE_BACKUP = player.SAVE_FILE + ".bak_touchgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import controls  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

controls.install()

OUT = os.path.join(ROOT, "tools", "shots", "touch.gif")
EVERY = 2
FRAME_MS = 50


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


FRAMES = []
COUNT = [0]
FINGER = [None]


def grab():
    COUNT[0] += 1
    if COUNT[0] % EVERY:
        return
    win = display._state["window"]
    img = Image.frombytes("RGB", win.get_size(), pygame.image.tobytes(win, "RGB"))
    if FINGER[0]:
        x, y = FINGER[0]
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(255, 255, 255, 110), outline=(255, 255, 255, 220), width=3)
    FRAMES.append(img.resize((WIN[0] * 2 // 3, WIN[1] * 2 // 3), Image.LANCZOS))


def finger(t, pos):
    return pygame.event.Event(t, touch_id=1, finger_id=1, x=pos[0] / WIN[0], y=pos[1] / WIN[1], dx=0, dy=0,
                              pressure=1)


async def main():
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.event_flags["nightmare_done"] = True
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ow = overworld.Context(screen, PhaseHandler())
    ic = ow.inner_context
    pc = ic.player_character
    L = controls.layout()
    pad = L["pad"][1]

    def spot(name, d=None):
        if name == "pad":
            k = pad.w * 0.34
            dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[d]
            return (pad.centerx + dx * k, pad.centery + dy * k)
        return L[name][1].center

    async def step(events=()):
        evs = display.handle(controls.handle(list(events)))
        ow.update(evs)
        display.present()
        grab()
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def hold(pos, frames):
        FINGER[0] = pos
        await step([finger(pygame.FINGERDOWN, pos)])
        await wait(frames)
        await step([finger(pygame.FINGERUP, pos)])
        FINGER[0] = None

    async def slide(path, frames_each):
        """Thumb down on the d-pad, sliding from arm to arm without lifting."""
        FINGER[0] = path[0]
        await step([finger(pygame.FINGERDOWN, path[0])])
        await wait(frames_each)
        for p in path[1:]:
            FINGER[0] = p
            await step([finger(pygame.FINGERMOTION, p)])
            await wait(frames_each)
        await step([finger(pygame.FINGERUP, path[-1])])
        FINGER[0] = None

    pc.rect.x, pc.rect.y = 6 * 64, 12 * 64
    pc.facing_direction = "up"
    map_helpers.reload_map(ic, mapinfo.FireClub)
    await wait(30)
    await slide([spot("pad", "up"), spot("pad", "right"), spot("pad", "up")], 28)
    await wait(14)
    await slide([spot("pad", "left"), spot("pad", "down")], 24)
    await wait(16)
    await hold(spot("start"), 4)          # the menu
    await wait(20)
    for _ in range(2):
        await hold(spot("pad", "down"), 3)
        await wait(14)
    await hold(spot("pad", "up"), 3)
    await wait(16)
    await hold(spot("cancel"), 4)         # close it
    await wait(12)
    await hold(spot("pad", "down"), 70)   # out of the door, onto the island
    await wait(40)
    await hold(spot("pad", "left"), 3)
    await wait(60)


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
FRAMES[0].save(OUT, save_all=True, append_images=FRAMES[1:], duration=FRAME_MS * EVERY // 2, loop=0, optimize=True)
print(len(FRAMES), "frames ->", OUT, os.path.getsize(OUT) // 1024, "KB")
