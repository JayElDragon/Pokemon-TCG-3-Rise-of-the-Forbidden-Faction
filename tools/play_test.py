"""Scripted playthrough of the prototype without a window: walk to Dr. Mason, take a
starter deck, duel Tyler, open the START menu and the deck editor. Screenshots go to
tools/shots/play/. The PC save is backed up first and put back afterwards.

    python tools/play_test.py [seed]
"""
import asyncio
import os
import random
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

SAVE_BACKUP = player.SAVE_FILE + ".bak_playtest"
if os.path.exists(player.SAVE_FILE):
    shutil.move(player.SAVE_FILE, SAVE_BACKUP)

import key_mappings as K  # noqa: E402
import duel  # noqa: E402
import overworld  # noqa: E402
import map_npcs  # noqa: E402

duel.SPEED = 0.15
SHOTS = os.path.join(ROOT, "tools", "shots", "play")
os.makedirs(SHOTS, exist_ok=True)
for f in os.listdir(SHOTS):
    os.remove(os.path.join(SHOTS, f))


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


ph = PhaseHandler()
ow = overworld.Context(screen, ph)
dc = duel.Context(screen, ph)
frame = 0


def key(button):
    return getattr(K, button.upper())[0]


async def step(events=()):
    global frame
    ev = list(events)
    if ph.game_phase == "overworld":
        ow.update(ev)
    else:
        dc.update(ev)
        if dc.result == "error":
            raise RuntimeError("duel error: %s" % dc.error)
    frame += 1
    await asyncio.sleep(0)


async def wait(n):
    for _ in range(n):
        await step()


async def press(button, after=8):
    await step([pygame.event.Event(pygame.KEYDOWN, key=key(button))])
    await wait(after)


async def hold(button, frames):
    HELD.keys.add(key(button))
    await wait(frames)
    HELD.keys.discard(key(button))


def shot(name):
    pygame.image.save(screen, os.path.join(SHOTS, "%02d_%s.png" % (len(os.listdir(SHOTS)), name)))


async def main(seed):
    rnd = random.Random(seed)
    await wait(10)
    shot("start_lab")
    # walk up to Dr. Mason (he stands at y=192, the player starts at y=832)
    await hold("up", 16 * 9 + 4)
    await wait(10)
    shot("next_to_mason")
    await press("affirm", 20)
    shot("mason_talks")
    for _ in range(3):
        await press("affirm", 40)
    shot("brought_which_deck")
    await press("affirm", 20)   # Charizard deck (lost anyway)
    await press("affirm", 40)
    shot("pick_starter")
    await press("down", 6)
    await press("affirm", 30)  # Wimpy Grass Deck
    shot("got_deck")
    for _ in range(3):
        await press("affirm", 40)
    assert ow.player_data.deck_name, "no deck"

    # duel Tyler (Fighting Club) by talking to him directly
    tyler = map_npcs.Tyler()
    tyler.interact_object(ow.inner_context)
    for _ in range(6):
        await press("affirm", 30)
        if ph.game_phase == "duel":
            break
        shot("tyler_talk")
    assert ph.game_phase == "duel", "duel did not start"
    shots_taken = 0
    n = 0
    while ph.game_phase == "duel":
        events = []
        if rnd.random() < 0.25:
            b = rnd.choices(["affirm", "down", "right", "up", "left", "cancel"], [40, 20, 12, 8, 6, 8])[0]
            events.append(pygame.event.Event(pygame.KEYDOWN, key=key(b)))
        await step(events)
        n += 1
        if n % 900 == 0 and shots_taken < 8:
            shot("duel")
            shots_taken += 1
        if n > 400_000:
            raise RuntimeError("duel too long")
    print("duel result:", ph.last_duel_result, "frames", n)
    await wait(10)
    for _ in range(6):
        shot("after_duel")
        await press("affirm", 40)
    await wait(20)
    await press("start", 10)
    shot("start_menu")
    await press("affirm", 10)
    shot("deck_editor")
    await press("down", 4)
    await press("down", 4)
    await press("right", 6)
    shot("deck_editor_changed")
    await press("cancel", 10)
    shot("deck_closed")
    await press("cancel", 10)
    print("pool", sum(ow.player_data.card_pool.values()), "beaten", ow.player_data.beaten, "frames", frame)


try:
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3))
finally:
    if os.path.exists(player.SAVE_FILE):
        os.remove(player.SAVE_FILE)
    if os.path.exists(SAVE_BACKUP):
        shutil.move(SAVE_BACKUP, player.SAVE_FILE)
