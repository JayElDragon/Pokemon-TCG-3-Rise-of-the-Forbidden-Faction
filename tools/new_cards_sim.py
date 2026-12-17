"""CPU-vs-CPU duels built around the cards no TCG Academy deck uses (the ones
tools/import_full_sets.py added), so every one of them gets played.

For each such card: a deck of its type with 4 copies of it (and what it evolves from), Bill and
Potion, filled up with Pokemon and Energy of the type, against a random Academy deck.

    python tools/new_cards_sim.py [games per card]
"""
import asyncio
import collections
import os
import random
import sys
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game"))

from tcg import text  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.cards import BASIC_ENERGY, BY_NAME, CARDS, DECKS  # noqa: E402
from tcg.engine import Game  # noqa: E402

missing = collections.Counter()


def on_log(key, params, kind, pl):
    if key not in text.STRINGS:
        missing[key] += 1
    if "{" in text.t(key, params):
        missing["unresolved:" + key] += 1


def line(cid):
    """The card and every card it evolves from, Basic first."""
    out = [cid]
    while CARDS[out[0]].kind == "pokemon" and CARDS[out[0]].evolvesFrom:
        prev = BY_NAME.get(CARDS[out[0]].evolvesFrom)
        if prev is None:
            return None
        out.insert(0, prev)
    return out


def deck_for(cid, rng):
    c = CARDS[cid]
    typ = c.type if c.kind == "pokemon" and c.type != "Colorless" else rng.choice(list(BASIC_ENERGY))
    deck = collections.Counter()
    chain = line(cid) if c.kind == "pokemon" else [cid]
    if chain is None:
        return None
    for k in chain:
        deck[k] = 4 if c.kind != "energy" else 10
    basics = [k for k, x in CARDS.items() if x.kind == "pokemon" and x.stage == 0 and x.type in (typ, "Colorless")]
    for k in rng.sample(basics, min(3, len(basics))):
        deck[k] = max(deck[k], 3)
    for name in ("Bill", "Potion"):
        deck[BY_NAME[name]] += 3
    # Darkness and Metal have no basic Energy: their special Energy cards stand in
    deck[BASIC_ENERGY.get(typ) or BY_NAME[typ + " Energy"]] += 60 - sum(deck.values())
    return dict(deck)


async def one(d0, d1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController(), AIController("easy")], {"on_log": on_log})
    await asyncio.wait_for(g.run(), 30)
    return g


def main():
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    in_decks = {k for d in DECKS.values() for k in d["list"]}
    new = [k for k in CARDS if k not in in_decks]
    keys = list(DECKS)
    errors, games, skipped = 0, 0, []
    for i, cid in enumerate(new):
        for j in range(per):
            rng = random.Random(i * 31 + j)
            d0 = deck_for(cid, rng)
            if d0 is None:
                skipped.append(cid)
                break
            try:
                asyncio.run(one(d0, rng.choice(keys), i * 31 + j))
                games += 1
            except Exception:
                errors += 1
                print("--- %s (%s)" % (cid, CARDS[cid].name))
                traceback.print_exc(limit=-3)
    print("cards", len(new), "games", games, "errors", errors, "no pre-evolution:", len(skipped), skipped[:20])
    if missing:
        print("missing strings:", dict(missing))


if __name__ == "__main__":
    main()
