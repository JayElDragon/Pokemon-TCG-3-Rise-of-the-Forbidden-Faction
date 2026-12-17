"""Booster sets open with medals (tcg_decks.SET_UNLOCKS): rewards only come from open sets, the
shop shows the rest as ???, and winning the medal that opens a set says so.

    python tools/pack_unlock_test.py
"""
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, os.getcwd())

import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import tcg_decks as D  # noqa: E402
from tcg.cards import CARDS  # noqa: E402

FAILS = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def beaten_with(island=0, neo=0):
    b = {}
    for club in list(D.CLUBS)[:island]:
        b[D.CLUBS[club][1]] = 1
    for club in list(D.NEO_CLUBS)[:neo]:
        b[D.NEO_CLUBS[club][1]] = 1
    return b


# ---- every set is in the table once
listed = [s for _k, _n, sids in D.SET_UNLOCKS for s in sids]
check(sorted(listed) == sorted(D.TCG_ISLAND_SETS) and len(listed) == len(set(listed)),
      "every one of the 13 sets has its place in the table")

# ---- what is open at each step
want = [((0, 0), {"base1", "base4"}), ((1, 0), {"base1", "base4"}), ((2, 0), {"base1", "base4", "base2"}),
        ((4, 0), {"base1", "base4", "base2", "base3"}), ((6, 0), {"base1", "base4", "base2", "base3", "base5"}),
        ((8, 0), {"base1", "base4", "base2", "base3", "base5", "gym1", "gym2", "si1"}),
        ((8, 2), {"base1", "base4", "base2", "base3", "base5", "gym1", "gym2", "si1", "neo1"}),
        ((8, 4), {"base1", "base4", "base2", "base3", "base5", "gym1", "gym2", "si1", "neo1", "neo2"}),
        ((8, 6), {"base1", "base4", "base2", "base3", "base5", "gym1", "gym2", "si1", "neo1", "neo2", "neo3"}),
        ((8, 8), set(D.TCG_ISLAND_SETS))]
for (i, n), sets in want:
    got = set(D.open_sets(beaten_with(i, n)))
    check(got == sets, "%d island + %d Neo medals: %s" % (i, n, ", ".join(D.SET_NAMES[s] for s in D.open_sets(beaten_with(i, n)))))

# ---- rewards only come from open sets
rng = random.Random(1)
for i, n in ((0, 0), (4, 0), (8, 2)):
    b = beaten_with(i, n)
    seen = {D.pack_set(D.random_set_booster(rng, b)) for _ in range(300)}
    check(seen == set(D.open_sets(b)), "%d+%d medals: 300 reward packs, all from open sets, every open set seen" % (i, n))
check({D.pack_set(D.random_set_booster(rng)) for _ in range(400)} == set(D.TCG_ISLAND_SETS),
      "tools without a save still get every set")

# ---- a medal that opens a set says so
check(D.newly_opened(beaten_with(1), beaten_with(2)) == ["base2"], "the 2nd medal opens Jungle")
check(D.newly_opened(beaten_with(2), beaten_with(3)) == [], "the 3rd medal opens nothing")
check(set(D.newly_opened(beaten_with(7), beaten_with(8))) == {"gym1", "gym2", "si1"}, "the 8th medal opens the Gym sets")
check(D.needs_text("neo3") == "6 Neo medals" and D.needs_text("base3") == "4 medals", "the shop's 'needs' text")

# ---- the shop: locked sets are ??? and can't be bought
import key_mappings as K  # noqa: E402
import player  # noqa: E402
import shop  # noqa: E402


class IC:
    def __init__(self, pd):
        self.player_data = pd
        self.screen = screen


pd = player.PlayerData()
pd.beaten = beaten_with(2)
pd.coins = 10000
S = shop.Shop(IC(pd))
names = [(e.text if hasattr(e, "text") else e.label) for e in S.sets.entries]
check(names[:3] == ["Base Set", "Jungle", "???"], "shop with 2 medals: %s" % names[:5])
i = [e.value for e in S.sets.entries].index("base3")
S.sets.index = i
check("4 medals" in S.describe(), "a locked set tells you how many medals it needs: " + S.describe())


def key(b):
    return pygame.event.Event(pygame.KEYDOWN, key=K.BUTTONS[b][0], mod=0, unicode="", scancode=0)


S.render([key("affirm")])
check(S.mode == "sets" and pd.coins == 10000, "A on a locked set: nothing sold, stays on the list")
S.sets.index = [e.value for e in S.sets.entries].index("base2")
S.render([key("affirm")])
check(S.mode == "items", "A on an open set: the pack / box menu")

print()
print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
sys.exit(1 if FAILS else 0)
