"""Checks the card shop without a window: coins from duels, Penny's counter at the airport,
buying a pack and a box of one set, the box's START skip, the album and coins in the save.

Screenshots go to tools/shots/shop/. The PC save is backed up first and put back afterwards.

    python tools/shop_test.py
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_shop"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import options  # noqa: E402

OPT_BACKUP = options.OPTIONS_FILE + ".bak_shop"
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
import shop  # noqa: E402
from tcg.cards import CARDS  # noqa: E402

SHOPS = []
_init = shop.Shop.__init__


def _record(self, ic, *a, **k):
    _init(self, ic, *a, **k)
    SHOPS.append(self)


shop.Shop.__init__ = _record

SHOTS = os.path.join(ROOT, "tools", "shots", "shop")
os.makedirs(SHOTS, exist_ok=True)
for f in os.listdir(SHOTS):
    os.remove(os.path.join(SHOTS, f))


def shot(name):
    # the shop draws on its own 16:9 canvas while its menus are up
    sh = SHOPS[-1] if SHOPS else None
    surf = sh.canvas if sh is not None and not sh.done and sh.mode != "opening" else screen
    pygame.image.save(surf, os.path.join(SHOTS, "%02d_%s.png" % (len(os.listdir(SHOTS)), name)))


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

    async def counter(tag):
        """Talk to Penny across the counter, A through her lines until the shop is up."""
        n0 = len(SHOPS)
        pc.rect.x, pc.rect.y = 7 * 64, 5 * 64
        pc.facing_direction = "up"
        await press("affirm", 4)
        for i in range(30):
            if len(SHOPS) > n0:
                await wait(6)
                shot(tag)
                return SHOPS[-1]
            await wait(20)
            shot("%s_talk_%d" % (tag, i))
            await press("affirm", 12)
        raise AssertionError("the shop did not open: " + tag)

    async def leave(sh, tag):
        for _ in range(4):
            if not sh.active():
                break
            await press("cancel", 6)
        check(not sh.active(), "the shop did not close")
        await drive(tag)

    def cards_of(set_id):
        return sum(n for k, n in pd.card_pool.items() if CARDS[k].set == set_id)

    # ---------------------------------------------------------------- airport
    pc.rect.x, pc.rect.y = 5 * 64, 11 * 64
    map_helpers.reload_map(ic, mapinfo.AirportTcg)
    await wait(30)
    shot("airport")
    check(any(getattr(n, "name", "") == "Penny" for n in ic.current_npcs.current_npcs), "Penny is not there")

    # coins from a duel
    coins = pd.coins
    await talk_to("Rowan", "right", "rowan")
    won = tcg_decks.win_coins("Rowan", pd=pd)
    check(pd.coins == coins + won, "duel coins: %d -> %d, expected +%d" % (coins, pd.coins, won))
    coins = pd.coins
    await talk_to("Rowan", "right", "rowan_lost", result="lose")
    check(pd.coins == coins + tcg_decks.loss_coins(pd), "no coins for a lost duel")

    # the two travellers duel with Gym decks
    for name, side in (("Juno", "below"), ("Cyrus", "left")):
        before = len(seen["duels"])
        await talk_to(name, side, name.lower())
        check(seen["duels"][before:] == [name], name + " did not duel")
    gym = [k for k, n in tcg_decks.deck_list(tcg_decks.NPC_DECKS["Juno"][1]).items() if CARDS[k].set.startswith("gym")]
    check(len(gym) > 5, "Juno's deck has no Gym cards")

    # first visit, too poor for anything
    pd.coins = tcg_decks.pack_price("base1", pd) - 10
    sh = await counter("first")
    check(pd.event_flags.get("met_penny"), "Penny did not introduce herself")
    await press("affirm")                           # Base Set
    check(sh.mode == "items", "picking a set did not show the items")
    shot("items")
    await press("affirm")                           # booster pack at the current save's price
    check(pd.coins == tcg_decks.pack_price("base1", pd) - 10 and "costs" in sh.message, "bought without the coins")
    shot("too_poor")
    await leave(sh, "bye_poor")

    # a Fossil pack: Fossil opens with 4 medals (tcg_decks.SET_UNLOCKS)
    for _club, (_m, _master) in list(tcg_decks.CLUBS.items()) + list(tcg_decks.NEO_CLUBS.items()):
        pd.beaten[_master] = 1        # every set open: this test is about buying, pack_unlock_test about locks
    pd.coins = tcg_decks.pack_price("base3", pd) + tcg_decks.box_price("base3", pd) + 100
    before = cards_of("base3")
    sh = await counter("second")
    await press("down")
    await press("down")
    check(sh.set_id == "base3", "the cursor is not on Fossil")
    shot("fossil")
    await press("affirm")
    await press("affirm")
    check(sh.mode == "confirm", "no confirmation")
    shot("confirm")
    await press("affirm", 20)
    check(sh.mode == "opening" and pd.coins == tcg_decks.box_price("base3", pd) + 100, "the pack was not bought")
    check(cards_of("base3") == before + 9, "the pack's cards are not all Fossil")
    shot("opening")
    for _ in range(10):
        if sh.mode != "opening":
            break
        await press("affirm", 40)
        shot("opening_more")
    check(sh.mode == "items", "the opening did not go back to the shop")
    shot("after_pack")

    # a Fossil box: 36 packs, START skips the rest
    await press("down")
    shot("box")
    await press("affirm")
    await press("affirm", 20)
    check(pd.coins == 100, "the box price: %d coins left" % pd.coins)
    check(cards_of("base3") == before + 9 + 9 * tcg_decks.BOX_PACKS, "the box did not hold 36 packs")
    check(len(sh.opening.packs) == tcg_decks.BOX_PACKS, "the opening does not have 36 packs")
    await wait(10)
    shot("box_opening")
    await press("start", 10)
    check(sh.mode == "items", "START did not skip the box")
    shot("after_box")

    # a Gym Heroes pack
    sets = [e.value for e in sh.sets.entries]
    check(sets[5:7] == ["gym1", "gym2"], "the Gym sets are not on sale")
    check(sets[7:] == ["neo1", "neo2", "neo3", "neo4", "si1", "basep"], "the Neo sets are not on sale")
    pd.coins += tcg_decks.pack_price("gym1", pd)
    gym_before = cards_of("gym1")
    await press("cancel")
    for _ in range(3):
        await press("down")
    check(sh.set_id == "gym1", "the cursor is not on Gym Heroes")
    shot("gym_heroes")
    await press("affirm")
    await press("affirm")
    await press("affirm", 20)
    check(cards_of("gym1") == gym_before + 9 and pd.coins == 100, "the Gym Heroes pack was not bought")
    await wait(30)
    shot("gym_opening")
    for _ in range(10):
        if sh.mode != "opening":
            break
        await press("affirm", 40)
    # a Neo Genesis pack, and its box on the shelf
    pd.coins += shop.D.pack_price("neo1", pd)
    neo_before = cards_of("neo1")
    await press("cancel")
    for _ in range(2):
        await press("down")
    check(sh.set_id == "neo1", "the cursor is not on Neo Genesis")
    shot("neo_genesis")
    await press("affirm")
    await press("down")
    shot("neo_genesis_box")
    await press("up")
    await press("affirm")
    await press("affirm", 20)
    check(cards_of("neo1") == neo_before + 9, "the Neo Genesis pack was not bought")
    await wait(30)
    shot("neo_opening")
    for _ in range(10):
        if sh.mode != "opening":
            break
        await press("affirm", 40)
    await leave(sh, "bye")

    # the album
    import pause_menu
    pm = pause_menu.PauseMenu(screen, ic)
    pm.main.index = [e.value for e in pm.main.entries].index("album")
    ow.update([])
    pm.update([pygame.event.Event(pygame.KEYDOWN, key=key("affirm"))])
    check(pm.mode == "album", "the album did not open")
    for _ in range(2):
        ow.update([])
        pm.update([pygame.event.Event(pygame.KEYDOWN, key=key("down"))])
    ow.update([])
    pm.update([])
    shot("album_fossil")
    have, total = shop.owned(pd, "base3")
    check(pm.album.sets[pm.album.si] == "base3" and have > 0, "the album count")
    ow.update([])
    pm.update([pygame.event.Event(pygame.KEYDOWN, key=key("cancel"))])
    check(pm.mode == "main", "B did not leave the album")
    ow.update([])
    pm.update([])
    shot("start_menu")

    # coins are saved
    player.write_save(pd)
    pd2 = player.PlayerData()
    pd2.load_json(player.read_save())
    check(pd2.coins == pd.coins, "coins not saved")

    print("coins left:", pd.coins, "Fossil cards:", cards_of("base3"), "pages:", len(seen["pages"]))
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
