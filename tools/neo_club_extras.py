"""Plays the extras of the Neo clubs in the real game, headless, checks them and records a GIF
of each (tools/shots/neo_extras_<part>.gif):

    flying     read a wind vane
    metal      the control panel beeps
    colorless  the room is grey, the man at the door talks, a member shouts "!" and comes over
    dark       the dance floor: "Shake your groove thing?", Yes, the routine to its own music
    medals     the START menu medal case, both pages

The PC save is backed up first and put back afterwards.

    python tools/neo_club_extras.py            # all of them
    python tools/neo_club_extras.py dark       # just one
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_neoextras"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import audio  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import neo_clubs  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

EVERY = 3
FRAME_MS = 90
FAILS = []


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


async def main(parts):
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

    def said():
        return " ".join(ic.current_dialogue.lines)

    async def walk(direction, tiles, limit=400):
        start = (pc.rect.x, pc.rect.y)
        dx, dy = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}[direction]
        goal = (start[0] + dx * 64 * tiles, start[1] + dy * 64 * tiles)
        HELD.keys.add(key(direction))
        n = 0
        while n < limit:
            n += 1
            await step()
            if busy() or (dx and (pc.rect.x - goal[0]) * dx >= 0) or (dy and (pc.rect.y - goal[1]) * dy >= 0):
                break
        HELD.keys.clear()
        await wait(8)

    def enter(club, cell, facing="up"):
        room = getattr(mapinfo, "Neo%sClub" % club)
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()
        map_helpers.reload_map(ic, room)

    def save(name):
        if frames:
            out = os.path.join(ROOT, "tools", "shots", "neo_extras_%s.gif" % name)
            frames[0].save(out, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=True)
            print("   %d frames -> %s" % (len(frames), out))
        frames.clear()

    if "flying" in parts:
        enter("Flying", (4, 8))          # under the first vane's pole, at (4, 6)... one cell below it
        await wait(10)
        await walk("up", 1)
        await press("affirm", 20)
        check("wind is blowing" in said(), "Flying: the vane talks (%r)" % said())
        texts = []
        for _ in range(6):
            if not busy():
                break
            await press("affirm", 20)
            texts.append(said())
        check(any("indoors" in t for t in texts) and any("AC" in t for t in texts), "Flying: all three vane lines")
        await wait(20)
        check(not busy(), "Flying: the player is free again")
        save("flying")

    if "metal" in parts:
        enter("Metal", (5, 7))
        await wait(10)
        await walk("up", 2)
        await press("affirm", 24)
        check("Beep boop" in said(), "Metal: the control panel beeps (%r)" % said())
        await press("affirm", 20)
        await wait(6)
        check(not busy(), "Metal: the player is free again")
        save("metal")

    if "colorless" in parts:
        enter("Colorless", (6, 16))
        await wait(12)
        arr = pygame.surfarray.array3d(screen)
        grey = (abs(arr[:, :, 0].astype(int) - arr[:, :, 1]) + abs(arr[:, :, 1].astype(int) - arr[:, :, 2])).max() == 0
        check(grey, "Colorless: the screen is greyscale")
        names = [getattr(n, "name", "") for n in ic.current_npcs.current_npcs]
        check("Club Guide" in names, "Colorless: the man at the door is there")
        await walk("up", 1)
        pc.facing_direction = "left"
        pc.map_exit_change_facing()
        await press("affirm", 24)
        check("Champ in the making" in said(), "Colorless: the man at the door talks (%r)" % said())
        for _ in range(4):
            if not busy():
                break
            await press("affirm", 20)
        # up the stone walk: a member spots the player
        await walk("up", 9)
        check(busy() and pc.rect.y > 2 * 64, "Colorless: a member spotted the player on the way up (at %s)"
              % ((pc.rect.x // 64, pc.rect.y // 64),))
        await wait(80)
        who = ic.current_dialogue.name_text
        check(who in tcg_decks.NEO_CLUBS["Colorless"][0], "Colorless: the one talking is a member (%r)" % who)
        # read through, then say "Not now" to the duel
        import ui
        for _ in range(12):
            if not busy():
                break
            head = ic.event_manager.event_queue[0][0] if ic.event_manager.event_queue else None
            if isinstance(getattr(head, "__self__", None), ui.OverworldChoice):
                await wait(10)
                await press("cancel", 20)
            else:
                await press("affirm", 24)
        check(not busy(), "Colorless: the player is free after saying no")
        ph.duel = {"opponent_name": "Rocket Cosplayer"}
        ph.game_phase = "duel"
        check(audio.wanted_track(ph, ow) == "retro_duel", "Colorless: members duel to the retro theme")
        ph.duel = {"opponent_name": "Garry"}
        check(audio.wanted_track(ph, ow) == "retro_master", "Colorless: Garry duels to the retro leader theme")
        ph.duel = {"opponent_name": "Jowey"}
        ph.game_phase = "overworld"
        check(audio.wanted_track(ph, ow) == "neo_club", "Colorless: Neo club music in the room")
        save("colorless")

    if "dark" in parts:
        enter("Dark", (7, 14))
        await wait(10)
        await walk("up", 2)                 # (7, 12) is the front row of the floor
        await wait(6)
        check(busy(), "Dark: stepping on the floor asks something")
        await wait(20)
        await press("affirm", 4)            # Yes
        n, peak = 0, None
        while busy() and n < 1500:
            n += 1
            await step()
            if neo_clubs.DANCE_TRACK:
                peak = audio.wanted_track(ph, ow)
        check(peak == "dance_dark", "Dark: the dance music played (%r)" % peak)
        check((pc.rect.x // 64, pc.rect.y // 64) == neo_clubs.CENTRE and pc.rect.x % 64 == 0 and pc.rect.y % 64 == 0,
              "Dark: the dance ends in the middle of the floor (%s)" % ((pc.rect.x, pc.rect.y),))
        check(audio.wanted_track(ph, ow) == "neo_club", "Dark: the club music comes back")
        await wait(20)
        await walk("left", 1)
        await wait(10)
        check(not busy(), "Dark: moving on the floor doesn't ask again")
        save("dark")

    if "medals" in parts:
        pd.beaten.update({"Mayor": 1, "Garry": 1, "Midnight": 1, "Melonie": 1})
        enter("Ground", (6, 11))
        await wait(10)
        await press("start", 12)
        # the medals entry is third
        await press("down", 4)
        await press("down", 4)
        await press("affirm", 20)
        check(ow.pause_menu and ow.pause_menu.mode == "medals", "Medals: the medal case is open")
        await press("left", 24)
        check(ow.pause_menu.medal_page == 1, "Medals: left turns to the Neo page")
        for b in ("left", "left", "down"):
            await press(b, 14)
        text = ow.pause_menu.medal_text(*ow.pause_menu.medal_slots()[ow.pause_menu.medal_index][:2])
        print("   ", text)
        for b in ("right", "right"):
            await press(b, 14)
        await press("right", 24)
        check(ow.pause_menu.medal_page == 0, "Medals: right from the last column goes back")
        await press("cancel", 6)
        await press("cancel", 6)
        save("medals")


try:
    want = [a.lower() for a in sys.argv[1:]] or ["flying", "metal", "colorless", "dark", "medals"]
    asyncio.run(main(want))
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
