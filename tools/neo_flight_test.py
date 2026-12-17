"""Plays the flight to Neo Continent in the real game, headless, checks it and records GIFs
(tools/shots/neo_flight*.gif): boarding with Nadia, the nightmare cabin (window, door, cockpit, the
dark closing in, the glitch), waking up next to Dr. Mason, the Neo Airport (Grass Land, the
greeter and his energy, the Stadium fan, the traveller, the statue, Nadia's medals), the flight
home and a plain second flight, the jittering stranger's three screens and the closed Lakeside
Hall. The PC save is backed up first and put back.

    python tools/neo_flight_test.py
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_neoflight"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import audio  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import neo_flight as NF  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

EVERY = 3
FRAME_MS = 90
FAILS = []
DUELS = []
RESULT = ["win"]
SEEN = []          # every dialogue page shown, in order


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
        try:
            t = " ".join(ic.current_dialogue.lines)
            if t and (not SEEN or SEEN[-1] != t):
                SEEN.append(t)
        except Exception:
            pass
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
            out = os.path.join(ROOT, "tools", "shots", "neo_flight%s.gif" % name)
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

    def pos():
        return (pc.rect.x // 64, pc.rect.y // 64)

    async def talk(cell, facing):
        face(cell, facing)
        await wait(4)
        mark = len(SEEN)
        await press("affirm", 24)
        await through(gap=22)
        return " ".join(SEEN[mark:])

    def on_choice():
        for ev in ic.event_manager.event_queue:
            g = getattr(ev[0], "__self__", None)
            if g is not None and getattr(g, "steps", None) and g.i < len(g.steps) and g.steps[g.i][0] == "choice":
                return True
        return False

    async def answer_no():
        n = 0
        while not on_choice() and n < 12:
            n += 1
            await press("affirm", 14)
        await press("down", 8)
        await through()

    for _club, (_m, master) in tcg_decks.CLUBS.items():
        pd.beaten[master] = 1
    check(not mapinfo.neo_open(ic), "Flights open before the midpoint")
    pd.event_flags["champion"] = pd.event_flags["midpoint"] = True   # Malinda's visit to the Dome: flights back
    check(mapinfo.neo_open(ic), "Flights closed after the midpoint")
    put(mapinfo.AirportTcg, (10, 6), "right")
    await wait(6)
    log = await talk((6, 10), "up")             # Nadia stands at 6, 9
    check("now boarding" in log and "Now boarding for Neo Continent!" in log and "SMB3" not in log, "Nadia: boarding (%r)" % log[-90:])
    check(room() == "PlaneCabinNight", "Cabin: the nightmare (%s)" % room())
    check(pos() == NF.SEAT, "Cabin: in the player's seat (%s)" % (pos(),))
    check(audio.wanted_track(ph, ow) is None, "Cabin: no music")
    check("every other seat is empty" in log, "Cabin: waking up in the dark")
    log = await talk(NF.SEAT, "up")
    check("endless void" in log and "step outside" in log, "Window: the void")
    log = await talk(NF.SEAT, "up")
    check(not log.strip(), "Window: only once (%r)" % log)
    await walk("down", 1)
    await walk("left", 4)
    log = await talk((1, 3), "up")
    check("nameless dread" in log, "Door: the dread")
    check(NF.STATE["dread"] is None, "Cabin: no dark yet with only the door seen")
    face((1, 4), "right")
    await walk("right", 10)
    log = await talk((11, 3), "up")
    check("No pilot" in log and "going to crash" in log, "Cockpit: nobody")
    await wait(2)
    check(NF.STATE["dread"] is not None, "Cabin: the dark starts once both ends are seen")
    face((11, 4), "left")
    await walk("left", 3)
    check(NF.STATE["steps"] >= 3, "Cabin: steps counted (%d)" % NF.STATE["steps"])
    n = 0
    while room() == "PlaneCabinNight" and n < 400:
        n += 1
        await step()
    check(room() == "PlaneCabinDay", "Glitch, then the cabin in daylight (%s)" % room())
    mark = len(SEEN)
    await through()
    log = " ".join(SEEN[mark:])
    check("bad dream" in log, "Dr. Mason: you were having a bad dream")
    check(not any(isinstance(n, NF.CabinMason) for n in ic.current_npcs.current_npcs), "Dr. Mason: walked off")
    check(pd.event_flags.get("nightmare_done"), "Flag: nightmare_done")
    log = await talk(NF.SEAT, "up")
    check("landing strip" in log, "Window: the landing strip")
    await walk("down", 1)
    await walk("left", 4)
    mark = len(SEEN)
    face((1, 3), "up")
    await wait(4)
    await press("affirm", 24)
    await through()
    log = " ".join(SEEN[mark:])
    check(room() == "AirportNeo" and pos() == NF.NEO_GATE_ARRIVE, "Door: out to the Neo Airport (%s %s)" % (room(), pos()))
    check("Grass Land" in log and "other name" in log, "Arrival: Grass Land?")
    save("_1_nightmare")
    metal = pd.card_pool.get(tcg_decks.BY_NAME["Metal Energy"], 0)
    face((5, 10), "down")
    mark = len(SEEN)
    await walk("down", 1)
    await through()
    log = " ".join(SEEN[mark:])
    check(pos() == (5, 10), "Greeter: stops the player at the exit (%s)" % (pos(),))
    check("complimentary energy" in log and "20 Darkness Energy" in log, "Greeter: his gift")
    check(pd.card_pool.get(tcg_decks.BY_NAME["Metal Energy"], 0) == metal + 20, "Greeter: 20 Metal Energy")
    log = await talk((6, 10), "right")
    check("All out" in log, "Greeter: all out")
    face((9, 3), "right")
    await wait(4)
    mark = len(SEEN)
    await press("affirm", 24)
    await answer_no()
    log = " ".join(SEEN[mark:])
    check("stays in play" in log and "one of your own" in log, "Stadium fan: explains Stadiums")
    log = await talk((5, 10), "left")
    check("haven't seen him" in log, "Traveller: he hasn't seen Dr. Mason")
    log = await talk((8, 2), "up")
    check("less popular ones" in log, "Statue: one of the less popular ones")
    face((4, 9), "up")
    await wait(4)
    mark = len(SEEN)
    await press("affirm", 24)
    await answer_no()
    log = " ".join(SEEN[mark:])
    check("Medals: 0 of 8" in log and "far southeast" in log, "Nadia (Neo): medals and the base")
    check(room() == "AirportNeo", "Nadia (Neo): No stays")
    face((1, 6), "left")
    await walk("left", 1)
    await through()
    check(room() == "AirportTcg" and pos() == NF.TCG_GATE_ARRIVE, "Gate: flies home (%s %s)" % (room(), pos()))
    face((10, 6), "right")
    await walk("right", 1)
    await through()
    check(room() == "AirportNeo" and pos() == NF.NEO_GATE_ARRIVE, "Second flight: straight to Neo (%s %s)" % (room(), pos()))
    save("_2_airport")
    # the stranger: two Neo medals, then three screens
    leaders = [leader for _m, leader in tcg_decks.NEO_CLUBS.values()]
    pd.beaten[leaders[0]] = pd.beaten[leaders[1]] = 1
    check(not NF.stranger_visible(pd), "Stranger: not before a map change")
    seen = []
    for room_cls, cell in ((mapinfo.NeoContinent, (1, 2)), (mapinfo.AirportNeo, (5, 10)),
                           (mapinfo.NeoContinent, (1, 2)), (mapinfo.AirportNeo, (5, 10))):
        put(room_cls, cell, "down")
        await wait(12)
        seen.append(NF.stranger_visible(pd))
    check(seen == [True, True, True, False], "Stranger: three screens, then gone (%r)" % seen)
    put(mapinfo.NeoContinent, (8, 4), "up")
    await wait(6)
    log = await talk((8, 4), "up")
    check("Lakeside Hall are locked" in log, "Lakeside Hall: closed (%r)" % log)
    save("_3_stranger")


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
