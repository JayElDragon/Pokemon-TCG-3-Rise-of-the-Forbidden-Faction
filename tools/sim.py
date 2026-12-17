"""Headless CPU-vs-CPU duels over every deck, to shake out engine errors.

    python tools/sim.py [games]
"""
import asyncio
import collections
import os
import random
import sys
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game"))

from tcg.cards import DECKS  # noqa: E402
from tcg.engine import Game  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg import text  # noqa: E402

missing = collections.Counter()


def on_log(key, params, kind, pl):
    if key not in text.STRINGS:
        missing[key] += 1
    s = text.t(key, params)
    if "{" in s:
        missing["unresolved:" + key] += 1


async def one(d0, d1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController(), AIController("easy")], {"on_log": on_log})
    await asyncio.wait_for(g.run(), 30)
    return g


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    keys = list(DECKS)
    wins, errors, turns = collections.Counter(), 0, []
    for i in range(n):
        d0, d1 = keys[i % len(keys)], random.Random(i).choice(keys)
        try:
            g = asyncio.run(one(d0, d1, i))
            wins["draw" if g.winner == "draw" else g.winner.idx] += 1
            turns.append(g.turn)
        except Exception:
            errors += 1
            print("--- game", i, d0, "vs", d1)
            traceback.print_exc(limit=-3)
            if errors > 5:
                break
    print("games", n, "errors", errors, "wins", dict(wins), "avg turns", sum(turns) / max(1, len(turns)))
    if missing:
        print("missing strings:", dict(missing))


if __name__ == "__main__":
    main()
