"""Plays every attack that has one of the effects written for the full sets, straight away, from
many board positions, then lets the opponent answer for one turn (so lasting effects like
counterattacks, half damage or dodging get used too).

The AI picks attacks by damage, so in whole duels (tools/new_cards_sim.py) some effects
hardly ever come up; this test makes each one happen.

    python tools/effects_test.py [positions per attack]
"""
import asyncio
import collections
import os
import random
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "game"))

from effects_extra import ATTACKS  # noqa: E402
from tcg import extra_fx as X  # noqa: E402
from tcg import text  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.cards import BASIC_ENERGY, CARDS, DECKS, MAX_BENCH  # noqa: E402
from tcg.engine import Game, Mon, make_card  # noqa: E402

missing = collections.Counter()


def on_log(key, params, kind, pl):
    if key not in text.STRINGS:
        missing[key] += 1
    if "{" in text.t(key, params):
        missing["unresolved:" + key] += 1


BASICS = [k for k, c in CARDS.items() if c.kind == "pokemon" and c.stage == 0]
TRAINERS = [k for k, c in CARDS.items() if c.kind == "trainer"]


def mon(cid, rng, turn=0):
    m = Mon(make_card(cid), turn)
    if rng.random() < 0.6:
        m.damage = 10 * rng.randint(0, max(0, m.max_hp // 10 - 1))
    for _ in range(rng.randint(0, 3)):
        m.energy.append(make_card(BASIC_ENERGY[rng.choice(list(BASIC_ENERGY))]))
    return m


async def position(cid, idx, rng):
    g = Game([rng.choice(list(DECKS)), rng.choice(list(DECKS))], [AIController(), AIController()], {"on_log": on_log})
    await g.setup()
    p, o = g.players
    g.turn, g.current = 3, p
    card = CARDS[cid]
    a = Mon(make_card(cid), 0)
    a.damage = 10 * rng.randint(0, max(0, card.hp // 10 - 2))
    atk = card.attacks[idx] if idx < len(card.attacks) else None
    for t in (atk.cost if atk else []):
        a.energy.append(make_card(BASIC_ENERGY[t if t in BASIC_ENERGY else card.type if card.type in BASIC_ENERGY else "Fire"]))
    for _ in range(rng.randint(0, 3)):
        a.energy.append(make_card(BASIC_ENERGY[rng.choice(["Fire", "Lightning", "Water", "Psychic", card.type if card.type in BASIC_ENERGY else "Grass"])]))
    if rng.random() < 0.3:
        a.status.poisoned = True
    p.active = a
    for q in (p, o):
        q.bench = q.bench[:rng.randint(0, MAX_BENCH)]
        while len(q.bench) < rng.choice([0, 1, 2, 3, 5]):
            q.bench.append(mon(rng.choice(BASICS), rng))
        q.active.damage = 10 * rng.randint(0, max(0, q.active.max_hp // 10 - 1)) if q is o else q.active.damage
        for _ in range(rng.randint(0, 4)):
            q.discard.append(make_card(rng.choice(BASICS + TRAINERS + [BASIC_ENERGY[t] for t in BASIC_ENERGY])))
        for name in (atk.fx.names if atk else None) or []:
            same = [k for k, c in CARDS.items() if c.name == name]
            if same:
                q.deck.append(make_card(same[0]))
    if rng.random() < 0.4:
        o.active.status.asleep = True
    return g, p, o


async def one(cid, idx, rng):
    g, p, o = await position(cid, idx, rng)
    atk = p.active.card.attacks[idx]
    if not X.usable(g, p, p.active, o.active, atk):
        return False
    await g.attack(p, idx)
    if g.winner:
        return True
    await g.checkup(p)
    if g.winner:
        return True
    g.current = o
    await g.start_turn(o)
    if g.winner:
        return True
    acts = [x for x in g.legal_actions(o) if x.kind == "attack"]
    if acts:
        await g.perform(o, rng.choice(acts))
    return True


def main():
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    todo = []
    for cid, c in CARDS.items():
        if c.kind != "pokemon":
            continue
        for i, a in enumerate(c.attacks):
            if a.text and a.text.replace(c.name, "{self}") in ATTACKS:
                todo.append((cid, i))
    played, unusable, errors = collections.Counter(), collections.Counter(), 0
    for n, (cid, i) in enumerate(todo):
        for k in range(per):
            rng = random.Random(n * 1000 + k)
            random.seed(n * 1000 + k)
            try:
                if asyncio.run(asyncio.wait_for(one(cid, i, rng), 20)):
                    played[(cid, i)] += 1
                else:
                    unusable[(cid, i)] += 1
            except Exception:
                errors += 1
                print("--- %s %s: %s" % (cid, CARDS[cid].name, CARDS[cid].attacks[i].name))
                traceback.print_exc(limit=-3)
    never = [k for k in todo if not played[k]]
    print("attacks", len(todo), "plays", sum(played.values()), "errors", errors, "never playable:", never)
    if missing:
        print("missing strings:", dict(missing))


if __name__ == "__main__":
    main()
