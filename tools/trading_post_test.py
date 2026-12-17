"""Plays the Trading Post in the real game, headless, checks it and records a GIF
(tools/shots/trading_post.gif): in from the Neo map, Charity's information, a trade with too few
spare cards, a real trade (pick a set, a card, then 5 cards to give), the 3-win wait, the album
not counting the traded card, Jumbo Stevo's duel and his promos, back out. Duels count as won.
The PC save is backed up first and put back.

    python tools/trading_post_test.py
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_tradingpost"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import audio  # noqa: E402
import key_mappings as K  # noqa: E402
import map_helpers  # noqa: E402
import mapinfo  # noqa: E402
import shop  # noqa: E402
import trading_post as TP  # noqa: E402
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
            out = os.path.join(ROOT, "tools", "shots", "trading_post%s.gif" % name)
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

    put(mapinfo.NeoContinent, TP.DOOR, "up")
    await wait(10)
    await press("affirm", 24)
    check(room() == "TradingPost", "Post: A on its cell goes in (%s)" % room())
    check(pos() == TP.ARRIVE, "Post: arrives by the door (%s)" % (pos(),))
    check(audio.wanted_track(ph, ow) == "trading_post", "Post: its own shop music")
    await walk("up", 4)
    check(pos() == (4, 5), "Post: walked up to the counter (%s)" % (pos(),))

    async def charity(*answers, gap=22):
        face((4, 5), "up")
        await wait(4)
        mark = len(SEEN)
        await press("affirm", 24)
        log = SEEN
        await press("affirm", 14)              # past the welcome, onto the menu
        for a in answers:
            await press(a, 8)
        n = 0
        while busy() and n < 40 and not ic_overlay():
            n += 1
            await press("affirm", gap)
        return [" ".join(SEEN[mark:])]

    def ic_overlay():
        for ev in ic.event_manager.event_queue:
            g = getattr(ev[0], "__self__", None)
            if g is not None and getattr(g, "steps", None) and g.i < len(g.steps) and g.steps[g.i][0] == "overlay":
                return g.data.get("screen")
        return None

    # Information (the second option)
    log = await charity("down", "affirm")
    check(any("1 tier lower" in t for t in log) and any("binder" in t for t in log), "Charity: the information")
    await through()
    # pick the set and card the player wants: the first uncommon Pokemon of the first set
    sid = list(tcg_decks.SET_NAMES)[0]
    ids = sorted((k for k, c in TP.CARDS.items() if c.set == sid), key=TP.card_sort)
    want = next(k for k in ids if TP.CARDS[k].rarity == "uncommon" and TP.CARDS[k].kind == "pokemon")
    async def choose_want():
        scr = ic_overlay()
        check(scr is not None and scr.stage == "set", "Charity: the trade screen opens on the sets")
        await press("affirm", 8)                    # the first set
        for _ in range(ids.index(want)):
            await press("down", 2)
        await wait(6)
        await press("affirm", 10)
        return scr
    # not enough spare commons yet
    pd.card_pool = dict(pd.deck)
    log = await charity("affirm")
    check(any("Excellent" in t for t in log), "Charity: Excellent!")
    await choose_want()
    log = [said()]
    await through(log=log)
    check(any("don't have enough common" in t for t in log), "Charity: not enough spare commons (%r)" % log[-2:])
    # five spare commons (not in the deck)
    common = next(k for k in ids if TP.CARDS[k].rarity == "common" and TP.CARDS[k].kind != "energy"
                  and k not in pd.deck)
    pd.card_pool[common] = pd.card_pool.get(common, 0) + 6
    had = pd.card_pool.get(want, 0)
    log = await charity("affirm")
    scr = await choose_want()
    check(scr.stage == "give", "Charity: now the 5 cards to give")
    shots = [said()]
    await wait(10)
    for _ in range(5):
        await press("affirm", 6)
    log = [said()]
    await through(log=log)
    check(pd.card_pool.get(want, 0) == had + 1 and pd.card_pool[common] == 1, "Charity: the trade (got the card, gave 5)")
    check(any("just as you requested" in t for t in log), "Charity: here you go")
    have, _total = shop.owned(pd, sid)
    check(not any(k == want for k in ids if pd.card_pool.get(k, 0) - pd.event_flags["traded"].get(k, 0) > 0),
          "Album: the traded card doesn't count")
    # the 3-win wait
    log = await charity("affirm")
    check(any("win 3 duels" in t for t in log), "Charity: 3 more wins first (%r)" % log)
    await through()
    pd.beaten["Fisher Ned"] = pd.beaten.get("Fisher Ned", 0) + 2
    log = await charity("affirm")
    check(any("win 1 duel " in t for t in log), "Charity: 1 more win (%r)" % log)
    await through()
    pd.beaten["Sailor Bea"] = pd.beaten.get("Sailor Bea", 0) + 1
    log = await charity("affirm")
    check(ic_overlay() is not None, "Charity: trades again after 3 wins")
    await press("cancel", 10)
    log = [said()]
    await through(log=log)
    check(any("Come back any time" in t for t in log), "Charity: backing out")
    # Jumbo Stevo on the sofa
    face((2, 6), "left")
    await wait(6)
    await press("affirm", 24)
    check("Jumbo promotional" in said(), "Jumbo: his line (%r)" % said())
    log = [said()]
    await through(log=log)
    check(all(pd.card_pool.get(c, 0) for c in TP.JUMBO_PROMOS), "Jumbo: one copy of each jumbo promo")
    check(any("each jumbo promotional card" in t for t in log), "Jumbo: here you go")
    face((4, 9), "down")
    await walk("down", 2)
    await wait(10)
    check(room() == "NeoContinent" and pos() == TP.DOOR, "Post: back out on the Neo map")
    save("")


try:
    asyncio.run(main())
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)

print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
