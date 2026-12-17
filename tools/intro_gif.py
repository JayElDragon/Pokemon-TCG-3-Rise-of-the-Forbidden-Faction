"""Records the game's opening cutscene as GIFs in tools/shots/intro_gifs/, one per scene:

    intro_1_texto.gif       the opening text ("... Until one day...")
    intro_2_fuerte.gif      the Forbidden Faction marching out of their base
    intro_3_club.gif        Malinda's report at the Water Club
    intro_4_isla.gif        the player arriving on TCG Island
    intro_5_lab.gif         the professor's lab and the deck choice

No window: the overworld runs headless in real time with the "Normal" typewriter speed; every
page is held a moment once it is fully out, then turned. The PC save and options are moved aside
first and put back afterwards.

    python tools/intro_gif.py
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_introgif"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import options  # noqa: E402

OPT_BACKUP = options.OPTIONS_FILE + ".bak_introgif"
if os.path.exists(options.OPTIONS_FILE):
    shutil.move(options.OPTIONS_FILE, OPT_BACKUP)

import key_mappings as K  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import ui  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "intro_gifs")
FPS = 12
HOLD = 1.6          # seconds a finished page stays up before it is turned
SCENES = {
    None: "intro_1_texto",
    "CutsceneFfEntrance": "intro_2_fuerte",
    "CutsceneWaterClub": "intro_3_club",
    "TcgIsland": "intro_4_isla",
    "MasonCenter": "intro_5_lab",
}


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


def frame():
    raw = pygame.image.tobytes(screen, "RGB")
    return Image.frombytes("RGB", screen.get_size(), raw)


def save_gif(frames, name):
    if not frames:
        return
    path = os.path.join(OUT, name + ".gif")
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=255) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0, optimize=False)
    print(name, len(frames), "frames", os.path.getsize(path) // 1024, "KB")


async def main():
    os.makedirs(OUT, exist_ok=True)
    pd = player.PlayerData(current_map_class=mapinfo.MasonCenter)
    pd.event_flags["opening_cutscene"] = False
    player.write_save(pd)
    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ui.TEXT_CPS = options.TEXT_SPEEDS[1][1]        # "Normal": the typewriter is part of the look
    ic = ow.inner_context
    dlg = ic.current_dialogue

    affirm = pygame.event.Event(pygame.KEYDOWN, key=K.AFFIRM[0])
    scene, frames = None, []
    done_since = None
    nxt = time.time()
    t_end = time.time() + 600
    first_map = True
    while time.time() < t_end:
        name = type(ic.map_holder.current_map).__name__
        if first_map:                                # the save's map shows behind the opening text
            first_map = name == "MasonCenter" and scene is None
            name = None if first_map else name
        if name != scene and name in SCENES:
            save_gif(frames, SCENES[scene])
            scene, frames = name, []
        events = []
        if dlg and dlg.remaining_text:
            if dlg.page_done():
                done_since = done_since or time.time()
                if time.time() - done_since >= HOLD:
                    events = [affirm]
                    done_since = None
            else:
                done_since = None
        ow.update(events)
        await asyncio.sleep(0)
        if time.time() >= nxt:
            frames.append(frame())
            nxt += 1.0 / FPS
        if scene == "MasonCenter" and not ic.map_input_lock.locked and not dlg.remaining_text:
            break
        time.sleep(0.004)
    for _ in range(int(FPS * 1.5)):                  # a moment of the player free in the lab
        ow.update([])
        frames.append(frame())
        time.sleep(1.0 / FPS)
    save_gif(frames, SCENES[scene])


if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        for f, bak in ((player.SAVE_FILE, SAVE_BACKUP), (options.OPTIONS_FILE, OPT_BACKUP)):
            if os.path.exists(bak):
                shutil.move(bak, f)
            elif os.path.exists(f):
                os.remove(f)
