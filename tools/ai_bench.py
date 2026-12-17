"""How strong is the "hard" CPU? Every club master's deck plays every member of its club,
once with the master on "standard" and once on "hard" (same seeds, members on their own
setting), and prints the win rates.

    python tools/ai_bench.py [games per pairing]
    python tools/ai_bench.py mirror [games per deck]   hard vs standard with the same deck, every NPC deck
"""
import asyncio
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game"))

import tcg_decks  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.engine import Game  # noqa: E402


async def play(d0, d1, diff0, diff1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController(diff0, think_ms=0), AIController(diff1, think_ms=0)])
    await asyncio.wait_for(g.run(), 60)
    return -1 if g.winner == "draw" or g.winner is None else g.winner.idx


def main(n):
    t = time.time()
    total = {"standard": [0, 0], "hard": [0, 0]}
    for club, (members, master) in tcg_decks.CLUBS.items():
        _d, mdeck = tcg_decks.NPC_DECKS[master]
        row = {}
        for level in ("standard", "hard"):
            w = g = 0
            for member in members:
                rdiff, rdeck = tcg_decks.NPC_DECKS[member]
                for i in range(n):
                    # the master sits in both seats so going first is fair
                    seed = hash((club, member, i)) & 0xffffff
                    if i % 2 == 0:
                        w += asyncio.run(play(mdeck, rdeck, level, rdiff, seed)) == 0
                    else:
                        w += asyncio.run(play(rdeck, mdeck, rdiff, level, seed)) == 1
                    g += 1
            row[level] = (w, g)
            total[level][0] += w
            total[level][1] += g
        print("%-10s %-12s standard %2d/%-3d  hard %2d/%-3d" % (club, master, *row["standard"], *row["hard"]))
    for level, (w, g) in total.items():
        print("%-8s masters won %d of %d (%.0f%%)" % (level, w, g, 100 * w / max(1, g)))
    print("%.0fs" % (time.time() - t))


def mirror(n):
    t = time.time()
    w = g = 0
    worst = []
    for name, (_d, deck) in sorted(tcg_decks.NPC_DECKS.items()):
        dw = 0
        for i in range(n):
            seed = hash((name, i)) & 0xffffff
            if i % 2 == 0:
                dw += asyncio.run(play(deck, deck, "hard", "standard", seed)) == 0
            else:
                dw += asyncio.run(play(deck, deck, "standard", "hard", seed)) == 1
        w += dw
        g += n
        worst.append((dw / n, name))
    worst.sort()
    print("hard beat standard in %d of %d mirror games (%.0f%%)" % (w, g, 100 * w / max(1, g)))
    print("weakest decks for hard:", ", ".join("%s %.0f%%" % (nm, 100 * r) for r, nm in worst[:6]))
    print("%.0fs" % (time.time() - t))


if len(sys.argv) > 1 and sys.argv[1] == "mirror":
    mirror(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
else:
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 6)
