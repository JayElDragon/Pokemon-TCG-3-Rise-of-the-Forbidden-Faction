"""Checks the Neo Continent overworld without a window: the plane gate (shut, then open with the
8 medals), both airports, every place cell on the map, walking into the sea, and the save.

Screenshots go to tools/shots/neo_map/. The PC save is backed up first and put back afterwards.

    python tools/neo_map_test.py
"""
import asyncio
import os
import shutil
import sys
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import player  # noqa: E402

SAVE_BACKUP = player.SAVE_FILE + ".bak_neomap"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import pause_art  # noqa: E402
import tcg_decks  # noqa: E402

SHOTS = os.path.join(ROOT, "tools", "shots", "neo_map")
os.makedirs(SHOTS, exist_ok=True)
for f in os.listdir(SHOTS):
    os.remove(os.path.join(SHOTS, f))


def shot(name):
    pygame.image.save(screen, os.path.join(SHOTS, "%02d_%s.png" % (len(os.listdir(SHOTS)), name)))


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


ERRORS = []


def check(cond, msg):
    if not cond:
        ERRORS.append(msg)
        print("FAIL:", msg)


def reachable():
    """Cells you can walk to from the Neo airport, by the map's obstacle rectangles."""
    blocked = mapinfo.NeoContinent().obstacles
    free = lambda gx, gy: 0 <= gx < 10 and 0 <= gy < 9 and not any(
        r.colliderect(pygame.Rect(gx * 64, gy * 64, 64, 64)) for r in blocked)
    seen, todo = {(1, 2)}, deque([(1, 2)])
    while todo:
        x, y = todo.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in seen and free(nx, ny):
                seen.add((nx, ny))
                todo.append((nx, ny))
    return seen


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
        await asyncio.sleep(0)

    async def wait(n):
        for _ in range(n):
            await step()

    async def press(button, after=8):
        await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
        await wait(after)

    def busy():
        return bool(ic.map_input_lock) or bool(ic.event_manager.event_queue)

    async def drive(tag, limit=40):
        n = 0
        while busy() and n < limit:
            n += 1
            await wait(20)
            shot("%s_%d" % (tag, n))
            await press("affirm", 10)
        return n

    def here():
        return type(ic.map_holder.current_map).__name__

    async def club_visit(door, cell):
        """A on a club cell goes in; the room is walkable; walking down the door strip comes back out."""
        name = door.club_text
        room_cls = door.replacement_map
        await press("affirm", 10)
        check(here() == room_cls.__name__, "A on %s did not go in (on %s)" % (name, here()))
        import neo_club_cells
        data = neo_club_cells.CLUBS[name.split()[0].lower()]
        sx, sy = data["spawn"]
        cols, rows = data["size"]
        check((pc.rect.x, pc.rect.y) == (sx * 64, sy * 64), "%s: wrong spot inside %s" % (name, (pc.rect.topleft,)))
        check(pause_art.place_name(ic.map_holder.current_map) == name, "%s: pause menu name" % name)
        room = ic.map_holder.current_map
        check(room.bg_image.get_size() == (cols * 64, rows * 64), "%s: room picture size %s" % (name, room.bg_image.get_size()))
        # every free cell of the room can be walked to from the door
        people = [n.sprite.rect for n in ic.current_npcs.current_npcs]   # the collisions add them in
        free = lambda gx, gy: 0 <= gx < cols and 0 <= gy < rows and not any(
            r.colliderect(pygame.Rect(gx * 64, gy * 64, 64, 64)) for r in room.obstacles if not any(r is p for p in people))
        allfree = {(x, y) for x in range(cols) for y in range(rows) if free(x, y)}
        seen, todo = {(sx, sy)}, deque([(sx, sy)])
        while todo:
            x, y = todo.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in allfree and n not in seen:
                    seen.add(n)
                    todo.append(n)
        check(seen == allfree, "%s: %d floor cells can't be reached" % (name, len(allfree - seen)))
        check(tuple(data["leader"]) in seen, "%s: the leader's spot can't be reached" % name)
        # its four duellists: three members at the tables, the Club Leader on his spot
        club = name.split()[0]
        members, leader = tcg_decks.NEO_CLUBS[club]
        everyone = ic.current_npcs.current_npcs
        npcs = [n for n in everyone if n.name in members + (leader,)]
        others = [n.name for n in everyone if n not in npcs]
        check(sorted(n.name for n in npcs) == sorted(members + (leader,)), "%s: duellists %s" % (name, [n.name for n in npcs]))
        check(set(others) <= {"Club Guide"}, "%s: someone unexpected in the room: %s" % (name, others))
        spots = {(n.rect.x // 64, n.rect.y // 64) for n in npcs}
        check(len(spots) == 4 and spots <= allfree, "%s: a duellist stands on a wall or on another one" % name)
        walk = allfree - {(n.rect.x // 64, n.rect.y // 64) for n in everyone}
        seen2, todo = {(sx, sy)}, deque([(sx, sy)])
        while todo:
            x, y = todo.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in walk and n not in seen2:
                    seen2.add(n)
                    todo.append(n)
        check(seen2 == walk, "%s: the duellists shut off %s" % (name, sorted(walk - seen2)))
        for x, y in spots:
            check(any(n in seen2 for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))),
                  "%s: nobody can walk up to the duellist at %s" % (name, (x, y)))
        await wait(4)
        shot("club_people_" + club)
        # the Club Leader waits for the members, then a win gives the Neo medal
        lead = next(n for n in npcs if n.name == leader)
        lead.interact_object(ic)
        for _ in range(5):
            await press("affirm", 30)
        check(ph.game_phase == "overworld", "%s: the leader duelled before the members were beaten" % name)
        for m in members:
            pd.beaten[m] = 1
        ph.last_duel_result = "win"         # the duel itself runs before the overworld picks up again
        lead.interact_object(ic)
        for _ in range(12):
            await press("affirm", 30)
            if ph.game_phase == "duel":
                break
        check(ph.game_phase == "duel", "%s: the leader's duel did not start" % name)
        check(ph.duel.get("opponent_name") == leader and ph.duel.get("difficulty") == "hard", "%s: duel data %s" % (name, ph.duel.get("opponent_name")))
        ph.game_phase = "overworld"
        for i in range(8):
            await wait(20)
            if i == 1:
                shot("club_medal_" + club)
            await press("affirm", 30)
        check(club in tcg_decks.neo_medals(pd.beaten), "%s: no Neo medal after beating %s (beaten: %s, phase %s)" % (name, leader, sorted(pd.beaten), ph.game_phase))
        check(not busy(), "%s: the leader's talk never ended" % name)
        ph.last_duel_result = None
        # walk up to the stage and look around
        HELD.keys.add(key("up"))
        await wait(70)
        HELD.keys.clear()
        await wait(6)
        for _ in range(6):                  # the Dark Club's dance floor asks for a dance: no thanks
            if not busy():
                break
            await press("cancel", 12)
        check(pc.rect.y < sy * 64, "%s: the player could not walk up into the room" % name)
        shot("club_" + "".join(c for c in name if c.isalnum()))
        # back to the door and out
        pc.rect.x, pc.rect.y = sx * 64, sy * 64
        await wait(4)
        HELD.keys.add(key("down"))
        for _ in range(30):
            await step()
            if here() == "NeoContinent":
                break
        HELD.keys.clear()
        await wait(6)
        check(here() == "NeoContinent", "%s: walking down the door did not leave (on %s)" % (name, here()))
        check((pc.rect.x // 64, pc.rect.y // 64) == cell, "%s: came out at %s, not %s" % (name, (pc.rect.x // 64, pc.rect.y // 64), cell))
        # the save remembers being inside
        pd.current_map_class = room_cls
        pd2 = player.PlayerData()
        pd2.load_json(pd.to_json())
        check(pd2.current_map_class is room_cls, "%s: the save lost the room" % name)

    # ---------------------------------------------------------------- the gate is shut before the midpoint
    pc.rect.x, pc.rect.y = 10 * 64, 6 * 64
    map_helpers.reload_map(ic, mapinfo.AirportTcg)
    await wait(10)
    pc.rect.x, pc.rect.y = 11 * 64, 6 * 64
    await wait(4)
    check(here() == "AirportTcg", "the plane gate let the player through without medals")
    check(pc.rect.x == 10 * 64, "the player was not turned back from the gate")
    pages = await drive("gate_shut")
    check(1 <= pages <= 3, "the shut gate's message took %d presses" % pages)

    # ---------------------------------------------------------------- after the midpoint the plane flies
    for club, (members, master) in tcg_decks.CLUBS.items():
        for n in members + (master,):
            pd.beaten[n] = 1
    pd.event_flags["nightmare_done"] = True     # the first flight's nightmare: tools/neo_flight_test.py
    pd.event_flags["champion"] = pd.event_flags["midpoint"] = True   # Malinda's visit (dome_midpoint.py)
    pc.rect.x, pc.rect.y = 11 * 64, 6 * 64
    await wait(6)
    for _ in range(12):                          # Nadia's boarding call: Yes
        if here() == "AirportNeo":
            break
        await press("affirm", 30)
    await wait(30)
    check(here() == "AirportNeo", "the open gate did not lead to the Neo airport (on %s)" % here())
    check((pc.rect.x, pc.rect.y) == (64, 384), "wrong arrival spot at the Neo airport: %s" % (pc.rect.topleft,))
    shot("airport_neo")
    check(pause_art.place_name(ic.map_holder.current_map) == "Neo Airport", "pause menu name for the Neo airport")

    # ---------------------------------------------------------------- out onto the continent
    pc.rect.x, pc.rect.y = 5 * 64, 12 * 64
    await wait(6)
    check(here() == "NeoContinent", "the Neo airport door did not lead outside (on %s)" % here())
    check((pc.rect.x, pc.rect.y) == (64, 128), "wrong spot on the continent: %s" % (pc.rect.topleft,))
    await wait(10)
    shot("continent_airport_cell")
    check(pause_art.place_name(ic.map_holder.current_map) == "Neo Continent", "pause menu name for the continent")

    # walking west from the airport runs into the sea
    HELD.keys.add(key("left"))
    await wait(40)
    HELD.keys.clear()
    await wait(10)
    check(pc.rect.x == 64, "walked into the sea west of the airport (x=%d)" % pc.rect.x)

    # ---------------------------------------------------------------- every place: a free cell, reachable
    cells = reachable()
    blocked = mapinfo.NeoContinent().obstacles
    for cls in mapinfo.NEO_PLACES:
        t = cls()
        cell = (t.rect.x // 64, t.rect.y // 64)
        check(not any(r.colliderect(t.rect) for r in blocked), "%s sits on an obstacle" % t.club_text)
        check(cell in cells, "%s can't be reached on foot" % t.club_text)
        pc.rect.x, pc.rect.y = t.rect.x, t.rect.y
        await wait(12)
        shot("place_" + "".join(c for c in t.club_text if c.isalnum()))
        if cls in mapinfo.NEO_CLUB_DOORS:
            await club_visit(t, cell)
            continue
        await press("affirm", 4)
        pages = await drive("door_" + "".join(c for c in t.club_text if c.isalnum()))
        check(here() != "NeoContinent" or 1 <= pages <= 3, "%s: the door message took %d presses" % (t.club_text, pages))
        if (cls, here()) in ((mapinfo.NeoFFBaseEntrance, "FfBaseOutside"), (mapinfo.NeoStadiumEntrance, "NeoStadium"),
                             (mapinfo.NeoGullPierEntrance, "GullPier"), (mapinfo.NeoTradingPostEntrance, "TradingPost"),
                             (mapinfo.NeoImakookyEntrance, "WanderingImakooky"),
                             (mapinfo.NeoOldTempleEntrance, "OldTemple")):
            # places with rooms: the FF door opens with the 8 medals from the club visits, the stadium, the
            # pier and the post are always open (their own tests go in)
            map_helpers.reload_map(ic, mapinfo.NeoContinent)
            pc.rect.x, pc.rect.y = t.rect.x, t.rect.y
            await wait(6)
            continue
        check(here() == "NeoContinent", "%s's door changed the map" % t.club_text)
    print("reachable cells:", len(cells))

    # ---------------------------------------------------------------- back in the airport and home
    pc.rect.x, pc.rect.y = 64, 128
    await wait(6)
    await press("affirm", 10)
    check(here() == "AirportNeo", "A on the airport cell did not go in (on %s)" % here())
    pc.rect.x, pc.rect.y = 0, 384
    await wait(6)
    for _ in range(6):                           # "Fly back to TCG Island?": Yes
        if here() == "AirportTcg":
            break
        await press("affirm", 30)
    await wait(30)
    check(here() == "AirportTcg", "the Neo plane gate did not fly home (on %s)" % here())
    check((pc.rect.x, pc.rect.y) == (640, 384), "wrong arrival spot at TCG airport: %s" % (pc.rect.topleft,))

    # ---------------------------------------------------------------- the save remembers the continent
    pd.current_map_class = mapinfo.NeoContinent
    pd2 = player.PlayerData()
    pd2.load_json(pd.to_json())
    check(pd2.current_map_class is mapinfo.NeoContinent, "the save lost the Neo map")


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

print("shots in", SHOTS)
if ERRORS:
    print("%d FAILED" % len(ERRORS))
    sys.exit(1)
print("ALL OK")
