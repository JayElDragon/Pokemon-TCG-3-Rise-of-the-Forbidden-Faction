"""Plays the FF Base in the real game, headless, checks it and records a GIF of each part
(tools/shots/ff_base_<part>.gif). The parts follow on from each other:

    door     the steel door: shut with 0 medals, opens with all 8, the gate outside
    lounge   nine FF members; the back door stays locked until the four singers are beaten
    mirror   the reflection lags half a second; beat it and the mirror slides aside; a rematch
             with a starter deck
    malinda  the last duel: her speech, she walks out, the 4 ex cards

Duels are not played: each one counts as won. The PC save is backed up first and put back.

    python tools/ff_base_test.py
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_ffbase"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import audio  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import ff_base  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

EVERY = 3
FRAME_MS = 90
FAILS = []
DUELS = []
RESULT = ["win"]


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
    frames = []
    count = [0]

    def grab():
        count[0] += 1
        if count[0] % EVERY == 0:
            s = pygame.image.tobytes(screen, "RGB")
            frames.append(Image.frombytes("RGB", screen.get_size(), s).resize((320, 288), Image.NEAREST))

    async def step(events=()):
        if ph.game_phase == "duel":            # every duel is won on the spot
            DUELS.append(ph.duel.get("opponent_name"))
            ph.last_duel_result = RESULT[0]
            ph.won_last_duel = RESULT[0] == "win"
            ph.game_phase = "overworld"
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
        here = ic.map_holder.current_map
        n = 0
        while n < limit:
            n += 1
            await step()
            if ic.map_holder.current_map is not here:
                HELD.keys.clear()          # a new room: stop at the arrival spot
                while pc.pixels_remaining:
                    await step()
                break
            if busy() or (dx and (pc.rect.x - goal[0]) * dx >= 0) or (dy and (pc.rect.y - goal[1]) * dy >= 0):
                break
        HELD.keys.clear()
        await wait(8)

    def put(room, cell, facing):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()
        map_helpers.reload_map(ic, room)

    def face(cell, facing):
        pc.rect.x, pc.rect.y = cell[0] * 64, cell[1] * 64
        pc.facing_direction = facing
        pc.map_exit_change_facing()

    def room():
        return type(ic.map_holder.current_map).__name__

    def save(name):
        if frames:
            out = os.path.join(ROOT, "tools", "shots", "ff_base_%s.gif" % name)
            frames[0].save(out, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=True)
            print("   %d frames -> %s" % (len(frames), out))
        frames.clear()

    async def through(limit=80, gap=22, log=None):
        """Press A until the player is free again (duels win on their own)."""
        n = 0
        while busy() and n < limit:
            n += 1
            await press("affirm", gap)
            if log is not None:
                log.append(said())
        await wait(10)

    # ------------------------------------------------------------ door
    put(mapinfo.NeoContinent, (8, 6), "up")
    await wait(10)
    await press("affirm", 24)
    check("You have 0" in said(), "Door: shut with no medals (%r)" % said())
    await through()
    pd.beaten.update({n: 1 for n in tcg_decks.NEO_MASTERS})
    await press("affirm", 24)
    check("click into place" in said(), "Door: the medals open it (%r)" % said())
    await through()
    check(room() == "FfBaseOutside", "Door: the player is outside the base (%s)" % room())
    check(audio.wanted_track(ph, ow) == "ff_base", "Door: the base has its own music")
    await walk("up", 6)
    await wait(10)
    check(room() == "FfLounge", "Door: through the gate into the lounge (%s)" % room())
    save("door")

    # ------------------------------------------------------------ lounge
    names = [getattr(n, "name", "") for n in ic.current_npcs.current_npcs]
    check(len(names) == 9 and all(n in names for n in tcg_decks.FF_TABLE_TWO), "Lounge: nine members (%s)" % names)
    await walk("up", 4)
    await walk("right", 6)
    await walk("right", 1)
    await wait(20)
    check("locked" in said() and room() == "FfLounge", "Lounge: the back door is locked (%r)" % said())
    await through()
    face((11, 4), "up")
    face((11, 5), "up")
    await press("affirm", 24)
    log = [said()]
    await through(log=log)
    check(any("health plan" in t for t in log), "Lounge: the one on a break talks")
    for cell, facing in (((6, 9), "right"), ((11, 9), "left"), ((8, 6), "down"), ((9, 6), "down")):
        face(cell, facing)
        await wait(4)
        await press("affirm", 24)
        await through()
    check(all(n in pd.beaten for n in tcg_decks.FF_TABLE_TWO), "Lounge: all four singers beaten (%s)" % DUELS)
    face((12, 6), "right")
    await walk("right", 1)
    await wait(20)
    check(room() == "FfMirrorRoom", "Lounge: the back door opens on the mirror room (%s)" % room())
    save("lounge")

    # ------------------------------------------------------------ mirror
    refl = next(n for n in ic.current_npcs.current_npcs if isinstance(n, ff_base.Reflection))
    await wait(40)
    check((refl.rect.x, refl.rect.y) == (pc.rect.x, 8 * 64 - pc.rect.y), "Mirror: the reflection stands across the glass")
    HELD.keys.add(key("right"))
    for _ in range(20):
        await step()
    lag = pc.rect.x - refl.rect.x
    HELD.keys.clear()
    await wait(80)
    check(lag > 32 and refl.rect.x == pc.rect.x, "Mirror: the reflection follows half a second late (lag %d px)" % lag)
    await walk("left", 1)
    await walk("up", 2)
    await wait(40)
    await press("affirm", 24)
    check("Dare you challenge" in said(), "Mirror: the reflection talks (%r)" % said())
    check(ic.current_dialogue.name_text == "Mirror " + pd.player_name, "Mirror: its name is the player's")
    log = []
    await through(log=log)
    check(pd.event_flags.get("ff_mirror") and any("leader is waiting" in t for t in log), "Mirror: won, it steps aside")
    check(not any(isinstance(n, ff_base.Reflection) for n in ic.current_npcs.current_npcs), "Mirror: the glass is open")
    await wait(20)
    face((6, 5), "right")
    await wait(4)
    await press("affirm", 24)
    check("spice things up" in said(), "Mirror: the rematch offer (%r)" % said())
    await press("affirm", 24)
    await wait(10)
    await press("down", 8)
    await press("affirm", 24)
    log = [said()]
    await through(log=log)
    check(any("different" in t for t in log), "Mirror: a rematch with a starter deck")
    face((4, 6), "up")
    await walk("up", 2)
    await wait(20)
    check(room() == "FfThroneRoom", "Mirror: on into the throne room (%s)" % room())
    save("mirror")

    # ------------------------------------------------------------ malinda
    await walk("up", 4)
    await wait(10)
    await press("affirm", 24)
    check("finally arrived" in said(), "Malinda: the first line (%r)" % said())
    ph.duel = {"opponent_name": "Malinda"}
    ph.game_phase = "duel"
    check(audio.wanted_track(ph, ow) == "ff_leader", "Malinda: her duel has its own music")
    ph.game_phase = "overworld"
    log = []
    await through(limit=60, log=log)
    check(any("teaching degree" in t for t in log), "Malinda: her speech after losing")
    check(any("4 Pokemon-ex cards" in t for t in log), "Malinda: the 4 ex cards")
    check(pd.event_flags.get("malinda_beaten") and pd.event_flags.get("ex_cards") == 4, "Malinda: flags set")
    check(not any(getattr(n, "name", "") == "Malinda" for n in ic.current_npcs.current_npcs), "Malinda: she has left")
    await walk("down", 2)
    await walk("up", 2)
    save("malinda")
    # with the 4 ex cards from Part A she makes the set
    pd.event_flags["ex_cards"] = 4
    pd.event_flags["malinda_beaten"] = False
    put(ff_base.FfThroneRoom, (5, 3), "up")
    await wait(10)
    await press("affirm", 24)
    log = []
    await through(limit=60, log=log)
    check(pd.event_flags.get("ex_all") and any("all 8" in t for t in log), "Malinda: with Part A's four, ex_all")
    frames.clear()


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
