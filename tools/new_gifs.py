"""GIFs of the 2026-12-16 additions that live outside the duel: the pack opening (rip, slow reveal), the
coins + booster reward screen, and the deck editor's smooth scrolling. Out: tools/shots/new_gifs/.

    python tools/new_gifs.py
"""
import os
import random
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
CLOCK = [10000]
pygame.time.get_ticks = lambda: CLOCK[0]

from PIL import Image  # noqa: E402
import booster_fx  # noqa: E402
import key_mappings as K  # noqa: E402
import reward_fx  # noqa: E402
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "new_gifs")
os.makedirs(OUT, exist_ok=True)
FPS = 20


def grab(surf, size=None):
    if size:
        surf = pygame.transform.smoothscale(surf, size)
    return Image.frombytes("RGB", surf.get_size(), pygame.image.tobytes(surf, "RGB")).quantize(160, dither=Image.Dither.NONE)


def save(frames, name):
    frames[0].save(os.path.join(OUT, name), save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0,
                   optimize=True)
    print(name, len(frames), "frames")


bg_path = os.path.join(ROOT, "tools", "shots", "phase3", "00_airport.png")
bg = pygame.image.load(bg_path) if os.path.exists(bg_path) else None

# ---- the pack: drops in, waits, ripped by a swipe across its top, the cards turn over one by one
rng = random.Random(7)
pack = tcg_decks.set_booster("base1", rng)
if not any(booster_fx.holo(c) for c in pack):
    pack[-1] = "base1-4"
if bg is not None:
    screen.blit(bg, (0, 0))
o = booster_fx.BoosterOpening(screen, [pack], set(pack[::2]))
frames = []
zone = None
for frame in range(1000):
    ev = []
    if frame == 26:
        zone = o.tear_box()
        ev.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(zone.x + 30, zone.centery)))
    if zone and 27 <= frame <= 36:
        x = zone.x + 30 + (frame - 26) * (zone.w - 60) // 10
        ev.append(pygame.event.Event(pygame.MOUSEMOTION, pos=(x, zone.centery), rel=(20, 0), buttons=(1, 0, 0)))
    if frame == 37:
        ev.append(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(zone.right - 30, zone.centery)))
    o.render(ev)
    frames.append(grab(screen))
    CLOCK[0] += 1000 // FPS
    if o.torn and o.elapsed() > o.times()[2] + 1500:
        break
save(frames, "pack_opening.gif")

# ---- the reward screen after a duel
if bg is not None:
    screen.blit(bg, (0, 0))
fx = reward_fx.RewardFX(screen, 150, pack, tcg_decks.pack_label([tcg_decks.pack_set(pack)]))
frames = []
for frame in range(int(fx.total() / 1000 * FPS)):
    fx.render([])
    frames.append(grab(screen))
    CLOCK[0] += 1000 // FPS
save(frames, "reward.gif")

# ---- the deck editor: a swipe flings the card list, it glides and slows down
import deck_editor as DE  # noqa: E402
import tcg.cards as TC  # noqa: E402


class PD:
    pass


pd = PD()
pd.deck = {}
for c in TC.deck_list(tcg_decks.STARTERS["fire"][1]):
    pd.deck[c] = pd.deck.get(c, 0) + 1
pd.card_pool = {cid: 2 for cid in list(TC.CARDS)[:300]}
pd.card_pool.update(pd.deck)
pd.decks, pd.deck_slot = [dict(pd.deck), {}, {}, {}], 0
ed = DE.DeckEditor(pd)
frames = []
x = DE.RIGHT.centerx
for frame in range(110):
    ev = []
    if frame in (10, 60):
        ev = [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x, 470))]
    elif 10 < frame <= 16 or 60 < frame <= 66:
        k = frame - (10 if frame < 40 else 60)
        ev = [pygame.event.Event(pygame.MOUSEMOTION, pos=(x, 470 - 45 * k), rel=(0, -45), buttons=(1, 0, 0))]
    elif frame in (17, 67):
        ev = [pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(x, 200))]
    ed.drag_events(ev)
    if frame % 20 == 5:
        ed.focus = ed.list[min(len(ed.list) - 1, int(ed.view) * DE.LIST_COLS + 1)]
    ed.draw()
    frames.append(grab(ed.canvas, (768, 432)))
    CLOCK[0] += 1000 // FPS
save(frames, "deck_editor_scroll.gif")
