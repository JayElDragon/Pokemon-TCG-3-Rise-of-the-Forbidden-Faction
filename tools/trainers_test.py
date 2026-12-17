"""Plays every Trainer written for the full sets (and the new Stadiums and Rainbow Energy) from
many board positions: the card goes in hand, one of its actions is played, then both players
play trainers, retreat, evolve and attack for a few turns so the lasting effects get used too.

    python tools/trainers_test.py [positions per card]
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
from tcg import extra_trainers as XT  # noqa: E402
from tcg.cards import BASIC_ENERGY, BY_NAME, CARDS  # noqa: E402
from tcg.engine import Mon, make_card  # noqa: E402

from tcg import extra_trainers_neo as XTN  # noqa: E402

STADIUMS = {"noRemoval", "trainingGym", "narrow", "chaos", "resistanceGym", "minefield"} | XTN.STADIUMS
EVOLVED = [k for k, c in CARDS.items() if c.kind == "pokemon" and c.stage]


def wanted(c):
    if c.kind == "trainer":
        return c.trainer in XT.HANDLERS or (c.stadium or None) in STADIUMS
    return c.kind == "energy" and c.special == "rainbow"


def line(rng):
    """A random Stage 1 or 2 Pokemon in play with the cards under it."""
    top = make_card(rng.choice(EVOLVED))
    stack = [top]
    while stack[0].evolvesFrom in BY_NAME:
        stack.insert(0, make_card(BY_NAME[stack[0].evolvesFrom]))
    m = T.mon(stack[0].id, rng)
    m.stack = stack
    return m


def owned(word, rng):
    pool = [k for k, c in CARDS.items() if c.kind == "pokemon" and word in c.name]
    return T.mon(rng.choice(pool), rng)


def prepare(g, p, o, c, rng):
    """Half the time, set the board up so the card's condition holds."""
    if rng.random() < 0.5:
        return
    tk = c.trainer
    if tk == "fossilEgg":
        p.deck.append(make_card(BY_NAME["Kabuto"]))
    elif tk == "ruinWall":
        p.deck.append(make_card(BY_NAME["Unown [A]"]))
    elif tk == "mailFromBill":
        p.hand = p.hand[:2]
    if tk in ("devolution", "recall", "hyperDevolution"):
        p.active = line(rng)
    elif tk == "breeder":
        two = [k for k, x in CARDS.items() if x.kind == "pokemon" and x.stage == 2
               and x.evolvesFrom in BY_NAME and CARDS[BY_NAME[x.evolvesFrom]].evolvesFrom in BY_NAME]
        top = CARDS[rng.choice(two)]
        base = BY_NAME[CARDS[BY_NAME[top.evolvesFrom]].evolvesFrom]
        p.bench = p.bench[:3] + [T.mon(base, rng)]
        p.hand.append(make_card(top.id))
    elif tk == "lastResortBlaine":
        p.hand.clear()
    elif tk == "erikasMaids":
        p.deck.append(make_card(owned("Erika", rng).stack[0].id))
    elif tk == "lastResortGiovanni":
        p.active = owned("Giovanni", rng)
        p.active.damage = 10 * rng.randint(1, 5)
    elif tk == "ninjaTrick":
        p.active = owned("Koga", rng)


def is_card(a, cid):
    return a.card is not None and a.card.id == cid


async def turn(g, p, rng, cid):
    """A short random turn that likes trainers, then maybe an attack."""
    for _ in range(12):
        if g.winner:
            return
        acts = g.legal_actions(p)
        mine = [a for a in acts if is_card(a, cid) or a.pkind == "xt.drop"]
        tr = [a for a in acts if a.kind in ("trainer", "stadium")]
        if mine and rng.random() < 0.7:
            a = rng.choice(mine)
        elif tr and rng.random() < 0.6:
            a = rng.choice(tr)
        else:
            a = rng.choice(acts)
        if await g.perform(p, a):
            return
    acts = [a for a in g.legal_actions(p) if a.kind == "attack"]
    if acts and not g.winner:
        await g.perform(p, rng.choice(acts))


async def one(cid, rng, played):
    g, p, o = await T.position(rng.choice(T.BASICS), 0, rng)
    if rng.random() < 0.5 and p.bench:
        p.bench[0] = T.mon(rng.choice(EVOLVED), rng)
    if rng.random() < 0.4:
        o.active = T.mon(rng.choice(EVOLVED), rng)
    for q in (p, o):
        for _ in range(rng.randint(0, 4)):
            q.hand.append(make_card(rng.choice(list(CARDS))))
        for _ in range(rng.randint(0, 3)):
            q.discard.append(make_card(BASIC_ENERGY[rng.choice(list(BASIC_ENERGY))]))
    prepare(g, p, o, CARDS[cid], rng)
    p.hand.append(make_card(cid))
    if rng.random() < 0.3:
        o.hand.append(make_card(cid))
    acts = [a for a in g.legal_actions(p) if is_card(a, cid)]
    if acts:
        played[cid] += 1
        if await g.perform(p, rng.choice(acts)):
            await g.checkup(p)
            g.current = o
            await g.start_turn(o)
    for k in range(6):
        if g.winner:
            break
        q = g.current
        await turn(g, q, rng, cid)
        if g.winner:
            break
        await g.checkup(q)
        if g.winner:
            break
        g.current = o if q is p else p
        await g.start_turn(g.current)


def main():
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    todo = [cid for cid, c in CARDS.items() if wanted(c)]
    played, errors = collections.Counter(), 0
    for n, cid in enumerate(todo):
        for k in range(per):
            seed = 9000 + n * 1000 + k
            rng = random.Random(seed)
            random.seed(seed)
            try:
                asyncio.run(asyncio.wait_for(one(cid, rng, played), 20))
            except Exception:
                errors += 1
                c = CARDS[cid]
                print("--- %s %s (%s) seed %d" % (cid, c.name, c.trainer or c.stadium or c.special, seed))
                traceback.print_exc(limit=-3)
    never = [(cid, CARDS[cid].name) for cid in todo if not played[cid]]
    print("cards", len(todo), "plays", sum(played.values()), "errors", errors, "never playable:", never)
    if T.missing:
        print("missing strings:", dict(T.missing))


if __name__ == "__main__":
    main()
