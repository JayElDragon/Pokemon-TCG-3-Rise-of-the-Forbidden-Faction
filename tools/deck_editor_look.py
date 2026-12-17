"""Renders the deck editor with the fire starter and a full collection, a few cards focused, and a swipe
that flings the list: tools/shots/deck_editor/*.png (headless, no save touched).

    python tools/deck_editor_look.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1024, 576))

import deck_editor as DE  # noqa: E402
import tcg_decks  # noqa: E402
import tcg.cards as TC  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "deck_editor")
os.makedirs(OUT, exist_ok=True)


class PD:
    pass


pd = PD()
deck = tcg_decks.STARTERS["fire"][1]
pd.deck = {}
if True:
    for c in TC.deck_list(deck):
        pd.deck[c] = pd.deck.get(c, 0) + 1
pd.card_pool = {cid: 3 for cid in list(TC.CARDS)[:300]}
for cid, n in pd.deck.items():
    pd.card_pool[cid] = max(n, pd.card_pool.get(cid, 0))
pd.decks = [dict(pd.deck), {}, {}, {}]
pd.deck_slot = 0
ed = DE.DeckEditor(pd)
long_text = max((c for c in pd.card_pool if TC.CARDS[c].kind == "pokemon"),
                key=lambda c: sum(len(a.get("text") or "") for a in TC.CARDS[c].get("attacks") or []))
for name, focus in (("pokemon", next(c for c in ed.list if TC.CARDS[c].kind == "pokemon")), ("long", long_text),
                    ("trainer", next(c for c in pd.card_pool if TC.CARDS[c].kind == "trainer")),
                    ("energy", next(c for c in pd.card_pool if TC.CARDS[c].kind == "energy"))):
    ed.focus = focus
    for _ in range(3):
        ed.draw()
    pygame.image.save(ed.canvas, os.path.join(OUT, name + ".png"))
ed.focus = long_text
ed.draw()
ed.info_y = 9999
ed.draw()
pygame.image.save(ed.canvas, os.path.join(OUT, "long_scrolled.png"))
# a quick swipe up on the list, let go: it keeps going and slows down
x = DE.RIGHT.centerx
evs = [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x, 420))]
ed.drag_events(evs)
for k in range(6):
    pygame.time.wait(10)
    ed.drag_events([pygame.event.Event(pygame.MOUSEMOTION, pos=(x, 420 - 40 * (k + 1)), rel=(0, -40), buttons=(1, 0, 0))])
ed.drag_events([pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(x, 180))])
seq = []
for f in range(40):
    ed.draw()
    seq.append(round(ed.view, 2))
    pygame.time.wait(16)
pygame.image.save(ed.canvas, os.path.join(OUT, "flung.png"))
print("view after fling:", seq[::5], "max", round(ed.max_scroll(), 2))
