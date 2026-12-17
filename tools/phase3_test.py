"""Checks Phase 3 without a window: the airport and Ishihara's house (NPCs, duels, signs,
Tamsin's medal gifts), and the options screen.

Screenshots go to tools/shots/phase3/. The PC save is backed up first and put back afterwards.

    python tools/phase3_test.py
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

pygame.init()
screen = pygame.display.set_mode((640, 576))

import player  # noqa: E402

SAVE_BACKUP = player.SAVE_FILE + ".bak_phase3"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import options  # noqa: E402

OPT_BACKUP = options.OPTIONS_FILE + ".bak_phase3"
if os.path.exists(options.OPTIONS_FILE):
    shutil.move(options.OPTIONS_FILE, OPT_BACKUP)

import audio  # noqa: E402
import duel  # noqa: E402
import key_mappings as K  # noqa: E402
import ui  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import overworld  # noqa: E402
import tcg_decks  # noqa: E402

SHOTS = os.path.join(ROOT, "tools", "shots", "phase3")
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


async def main():
    if os.environ.get("REAL_OPTIONS"):
        # as the game starts: default options, so the text comes out letter by letter
        options.load()
        print("text speed:", ui.TEXT_CPS, "duel speed:", duel.SPEED)
    pd = player.PlayerData()
    pd.event_flags["opening_cutscene"] = True
    pd.deck = dict(tcg_decks.STARTERS["fire"][1])
    pd.deck_name = "Test Deck"
    player.write_save(pd)

    ph = PhaseHandler()
    ow = overworld.Context(screen, ph)
    ic = ow.inner_context
    pd = ow.player_data
    seen = {"duels": [], "pages": []}

    async def step(events=()):
        if ph.game_phase == "overworld":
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

    async def drive(tag, result="win", limit=200):
        """Press A through a conversation, a screenshot of every page."""
        n = 0
        while n < limit:
            n += 1
            if ph.game_phase == "duel":
                seen["duels"].append(ph.duel["opponent_name"])
                ph.last_duel_result = result
                ph.game_phase = "overworld"
                await wait(4)
                continue
            if not busy():
                return n
            await wait(30)
            shot("%s_%d" % (tag, n))
            seen["pages"].append(tag)
            await press("affirm", 12)
        raise AssertionError("conversation did not end: " + tag)

    def npc(name):
        return next(n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == name)

    pc = ic.player_character

    async def talk_to(name, side, tag, result="win"):
        n = npc(name)
        dx, dy, face = {"below": (0, 64, "up"), "left": (-64, 0, "right"), "right": (64, 0, "left"),
                        "above": (0, -64, "down")}[side]
        pc.rect.x, pc.rect.y = n.rect.x + dx, n.rect.y + dy
        pc.facing_direction = face
        await press("affirm", 4)
        return await drive(tag, result)

    async def read(x, y, face, tag):
        pc.rect.x, pc.rect.y = x * 64, y * 64
        pc.facing_direction = face
        await press("affirm", 4)
        pages = await drive(tag)
        check(pages > 1, "nothing to read at " + tag)

    # ---------------------------------------------------------------- airport
    pc.rect.x, pc.rect.y = 5 * 64, 11 * 64
    map_helpers.reload_map(ic, mapinfo.AirportTcg)
    await wait(30)
    shot("airport")
    for name, side in (("Marisol", "left"), ("Nadia", "below"), ("Rowan", "right")):
        before = len(seen["duels"])
        pool = sum(pd.card_pool.values())
        await talk_to(name, side, name.lower())
        if name == "Rowan":
            check(seen["duels"][before:] == ["Rowan"], "Rowan did not duel")
            check(pd.beaten.get("Rowan") == 1, "Rowan's win not counted")
            check(sum(pd.card_pool.values()) == pool + 9, "Rowan's booster not added")
    await read(3, 2, "up", "statue")

    # ---------------------------------------------------------------- Ishihara's house
    pc.rect.x, pc.rect.y = 4 * 64, 11 * 64
    map_helpers.reload_map(ic, mapinfo.IshiharasHouse)
    await wait(30)
    shot("ishihara")
    cards = sum(pd.card_pool.values())
    await talk_to("Tammy", "below", "tamsin_first")
    check(pd.event_flags.get("met_tamsin"), "Tamsin did not introduce herself")
    for m in tcg_decks.CLUBS["Fire"][0] + (tcg_decks.CLUBS["Fire"][1],):
        pd.beaten[m] = 1
    await talk_to("Tammy", "below", "tamsin_gift")
    check(pd.event_flags.get("tamsin_gifts") == 1, "Tamsin's gift not counted")
    if cards is not None:
        check(sum(pd.card_pool.values()) > cards, "no booster from Tamsin")
    await talk_to("Tammy", "below", "tamsin_again")
    check(pd.event_flags.get("tamsin_gifts") == 1, "Tamsin gave twice")
    await talk_to("Kit", "left", "kit", result="lose")
    check("Kit" not in pd.beaten, "a loss counted as a win")
    await read(4, 2, "up", "shelf_top")
    await read(2, 9, "up", "shelf_left")
    await read(6, 9, "up", "shelf_right")

    # walk out through the door: the map should change back to the island
    pc.rect.x, pc.rect.y = 4 * 64, 12 * 64
    await wait(20)
    print("after the door:", type(ic.map_holder.current_map).__name__)

    # ---------------------------------------------------------------- options screen
    import pause_menu
    pm = pause_menu.PauseMenu(screen, ic)
    ow.update([])
    pm.update([])
    shot("start_menu")
    sel = [e.value for e in pm.main.entries].index("options")
    pm.main.index = sel
    pm.update([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])
    check(pm.mode == "options", "Options did not open")
    ow.update([])
    pm.update([])
    shot("options")

    def keys(*names):
        for n in names:
            ow.update([])
            pm.update([pygame.event.Event(pygame.KEYDOWN, key=key(n))])

    keys("left", "left", "left")                       # music 7 -> 4
    check(options.VALUES["music"] == 4 and abs(audio.VOLUME - 0.4) < 1e-6, "music volume")
    keys("down", "right", "right", "right")            # sfx 8 -> 10 (stops at the top)
    check(options.VALUES["sfx"] == 10 and abs(audio.SFX_VOLUME - 1.0) < 1e-6, "sfx volume")
    keys("down", "right")                              # text Normal -> Fast
    check(ui.TEXT_CPS == 120, "text speed")
    keys("down", "right", "right", "right")            # duel Normal -> Turbo
    check(abs(duel.SPEED - 0.35) < 1e-6, "duel speed")
    ow.update([])
    pm.update([])
    shot("options_changed")
    keys("down", "down", "down", "down", "affirm")     # past Screen, Touch pad and Edit touch pad to Done
    check(pm.mode == "main" and os.path.exists(options.OPTIONS_FILE), "Done did not save")
    options.VALUES.update(options.DEFAULTS)
    options.load()
    check(options.VALUES["duel"] == 3 and options.VALUES["music"] == 4, "options not read back")

    # the typewriter: half a page after a moment, A shows the rest, A again turns the page
    ui.TEXT_CPS = 60
    d = ui.Dialogue(screen, "One two three four five six seven eight nine ten eleven twelve. " * 6)
    first = list(d.lines)
    check(not d.page_done(), "page shown at once with the typewriter on")
    d.render([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])
    check(d.page_done() and d.lines == first, "A did not finish the page")
    ow.update([])
    d.page_t0 -= 0.4
    d.page_t0 += 0.4
    d.render([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])
    check(d.lines != first, "A did not turn the page")
    import time
    d.page_t0 = time.time() - 0.5
    ow.update([])
    d.display_text()
    shot("typewriter")
    ui.TEXT_CPS = 0

    print("pages read:", len(seen["pages"]), "duels:", seen["duels"])
    print("done, errors:", len(ERRORS), ERRORS)


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)
    if os.path.exists(options.OPTIONS_FILE):
        os.remove(options.OPTIONS_FILE)
    if os.path.exists(OPT_BACKUP):
        shutil.move(OPT_BACKUP, options.OPTIONS_FILE)
