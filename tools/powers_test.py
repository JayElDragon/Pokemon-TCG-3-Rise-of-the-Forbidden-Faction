"""Uses every Pokemon Power written for the full sets from many board positions: the Pokemon
with the power is put in play (Active or on the Bench), each of its power actions is used, then
both players attack, retreat and evolve for a couple of turns so the passive powers get asked too.

    python tools/powers_test.py [positions per card]
"""
import asyncio
import collections
import os
import random
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import effects_test as T  # noqa: E402
from effects_extra import POWERS  # noqa: E402
from tcg.cards import BY_NAME, CARDS, MAX_BENCH  # noqa: E402
from tcg.engine import Mon, make_card  # noqa: E402

KINDS = {v["kind"] for v in POWERS.values()}


async def turn(g, p, rng, used):
    """A short random turn: powers first, then anything, then maybe an attack."""
    for _ in range(12):
        if g.winner:
            return
        acts = g.legal_actions(p)
        pw = [a for a in acts if a.kind == "power"]
        ev = [a for a in acts if a.kind == "evolve" and a.card.power and a.card.power.kind in KINDS]
        if ev:
            a = ev[0]
        elif pw and rng.random() < 0.8:
            a = rng.choice(pw)
            used[a.pkind] += 1
        else:
            a = rng.choice(acts)
        if await g.perform(p, a):
            return
    acts = [a for a in g.legal_actions(p) if a.kind == "attack"]
    if acts and not g.winner:
        await g.perform(p, rng.choice(acts))


async def one(cid, rng, used):
    g, p, o = await T.position(cid, 0, rng)
    c = CARDS[cid]
    if c.stage and c.evolvesFrom in BY_NAME and rng.random() < 0.5:
        m = Mon(make_card(BY_NAME[c.evolvesFrom]), 0)
        m.energy, m.damage = p.active.energy, 0
        p.active = m
        p.hand.append(make_card(cid))
    if rng.random() < 0.4 and p.bench:
        m = p.active
        p.active = p.bench[0]
        p.bench[0] = m
    for q in (p, o):
        for _ in range(rng.randint(0, 3)):
            q.hand.append(make_card(rng.choice(list(CARDS))))
    if rng.random() < 0.5:
        x = Mon(make_card(cid), 0)
        (o.bench.append(x) if len(o.bench) < MAX_BENCH else None)
    for k in range(6):
        q = p if k % 2 == 0 else o
        g.current = q
        if k:
            await g.start_turn(q)
        if g.winner:
            break
        await turn(g, q, rng, used)
        if g.winner:
            break
        await g.checkup(q)
        if g.winner:
            break


def main():
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    todo = [cid for cid, c in CARDS.items() if c.kind == "pokemon" and c.power and c.power.kind in KINDS]
    used, errors = collections.Counter(), 0
    for n, cid in enumerate(todo):
        for k in range(per):
            seed = 7000 + n * 1000 + k
            rng = random.Random(seed)
            random.seed(seed)
            try:
                asyncio.run(asyncio.wait_for(one(cid, rng, used), 20))
            except Exception:
                errors += 1
                print("--- %s %s (%s)" % (cid, CARDS[cid].name, CARDS[cid].power.kind))
                traceback.print_exc(limit=-3)
    from effects_extra import POWERS as P
    active = {v["kind"] for v in P.values()} & __import__("tcg.extra_powers", fromlist=["ACTIVE"]).ACTIVE
    print("cards", len(todo), "errors", errors, "active powers never used:", sorted(active - set(used)))
    if T.missing:
        print("missing strings:", dict(T.missing))


if __name__ == "__main__":
    main()
