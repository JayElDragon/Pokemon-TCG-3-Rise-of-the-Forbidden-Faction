"""Checks by hand the Neo Trainer cards that need a special board (game/tcg/extra_trainers_neo.py):
the Pokemon Tools (Focus Band, the Berries, EXP.ALL, Counterattack Claws, Magnifier), the
Stadiums (Rocket's Hideout, Broken Ground Gym, Sprout Tower, Healing Field, Ecogym, Pokemon
Tower) and the cards that stop the turn or the Trainers (Professor Elm, Thought Wave Machine,
Computer Error), Mail from Bill, Hyper Devolution Spray and Fossil Egg.

    python tools/neo_trainers_test.py
"""
import asyncio
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import effects_test as T  # noqa: E402
from tcg import engine as EN  # noqa: E402
from tcg.cards import BASIC_ENERGY, BY_NAME, CARDS, Obj  # noqa: E402
from tcg.engine import Mon, make_card  # noqa: E402

errors = []
real_coin = EN.coin


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        errors.append(what)


def coins(value):
    EN.coin = (lambda: value) if value is not None else real_coin


def named(name):
    return Mon(make_card(BY_NAME[name]), 0)


def card(name):
    return make_card(BY_NAME[name])


def energy(t, n=1):
    return [make_card(BASIC_ENERGY[t]) for _ in range(n)]


async def board():
    g, p, o = await T.position(next(iter(T.BASICS)), 0, random.Random(5))
    g.turn, g.current = 5, p
    for q in (p, o):
        q.bench = []
        q.active = named("Rattata")
        q.flags = Obj(energy=False, retreat=False, powers={})
        q.until = Obj()
    g.stadium = None
    return g, p, o


def acts_for(g, p, c, target=None):
    return [a for a in g.legal_actions(p) if a.kind == "trainer" and a.card.name == c.name
            and (target is None or a.target is target)]


async def play(g, p, c, target=None):
    p.hand.append(c)
    acts = acts_for(g, p, c, target)
    if not acts:
        return None
    return await g.perform(p, acts[0])


async def stadium(g, p, name):
    await play(g, p, card(name))
    return g.stadium is not None and g.stadium.card.name == name


async def attack_with(g, p, a, dmg_min=1):
    """p's Active Pokemon a attacks with its first attack that does damage."""
    a.energy = energy("Fire", 4) + energy("Water", 4) + energy("Fighting", 4)
    i = next(k for k, x in enumerate(g.attacks_of(a)) if EN.can_pay(a.pay_types, x.cost) and x.base >= dmg_min)
    await g.attack(p, i)


async def main():
    # Focus Band: holds on with 10 HP on heads
    g, p, o = await board()
    d = o.active
    o.bench = [named("Rattata")]
    d.tools.append(Obj(card=card("Focus Band"), expires=1 << 30))
    d.damage = d.max_hp - 10
    coins(True)
    await attack_with(g, p, p.active)
    check(d in g.all_mons(o) and d.hp_left == 10 and not d.tools, "Focus Band: 10 HP left, then discarded")
    coins(None)

    # attaching a Tool: only one Pokemon Tool per Pokemon
    g, p, o = await board()
    await play(g, p, card("Berry"), p.active)
    check(p.active.tool_count("berry") == 1, "Berry attaches to the Active Pokemon")
    check(not acts_for(g, p, card("Gold Berry"), p.active), "a second Pokemon Tool can't be attached")

    # Berry and Gold Berry at the start of the turn
    g, p, o = await board()
    p.active.damage = 30
    p.active.tools.append(Obj(card=card("Berry"), expires=1 << 30))
    o.active.damage = 50
    o.active.tools.append(Obj(card=card("Gold Berry"), expires=1 << 30))
    await g.start_turn(o)
    check(p.active.damage == 10 and not p.active.tools, "Berry removes 2 damage counters")
    check(o.active.damage == 10 and not o.active.tools, "Gold Berry removes 4 damage counters")

    # Miracle Berry
    g, p, o = await board()
    p.active.status.poisoned = True
    p.active.status.confused = True
    p.active.tools.append(Obj(card=card("Miracle Berry"), expires=1 << 30))
    await g.start_turn(o)
    check(not p.active.conditions() and not p.active.tools, "Miracle Berry cures every condition")

    # Balloon Berry: retreat without Energy
    g, p, o = await board()
    big = named("Snorlax")
    p.active = big
    p.bench = [named("Rattata")]
    big.tools.append(Obj(card=card("Balloon Berry"), expires=1 << 30))
    big.energy = energy("Fire", 1)
    r = [a for a in g.legal_actions(p) if a.kind == "retreat"]
    check(bool(r), "Balloon Berry: Snorlax may retreat with 1 Energy")
    if r:
        await g.perform(p, r[0])
        check(len(big.energy) == 1 and not big.tools and p.active is not big, "Balloon Berry is discarded instead of Energy")

    # EXP.ALL: the Energy moves to the Benched holder
    g, p, o = await board()
    d = o.active
    holder = named("Rattata")
    o.bench = [holder]
    holder.tools.append(Obj(card=card("EXP.ALL"), expires=1 << 30))
    d.energy = energy("Water", 1)
    d.damage = d.max_hp - 10
    await attack_with(g, p, p.active)
    check(len(holder.energy) == 1 and not holder.tools, "EXP.ALL: a basic Energy moved before the Knock Out")

    # Counterattack Claws
    g, p, o = await board()
    o.active.tools.append(Obj(card=card("Counterattack Claws"), expires=1 << 30))
    o.bench = [named("Rattata")]
    coins(True)
    a = p.active
    await attack_with(g, p, a)
    check(a.damage >= 20 and not o.active.tools if o.active else a.damage >= 20, "Counterattack Claws: 2 damage counters on the attacker")
    coins(None)

    # Magnifier: no Resistance for that attack
    g, p, o = await board()
    a = named("Machop")
    p.active = a
    res = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.resistance == a.card.type and c.stage == 0)
    o.active = Mon(make_card(res), 0)
    with_res = g.final_damage(a, o.active, 40)[0]
    await play(g, p, card("Magnifier"), a)
    check(a.tool_count("magnifier") == 1 and g.final_damage(a, o.active, 40)[0] > with_res, "Magnifier: Resistance is not applied")
    await g.checkup(p)
    check(not a.tools, "Magnifier is discarded at the end of the turn")

    # Rocket's Hideout: +20 HP for Dark Pokemon
    g, p, o = await board()
    dark = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.name.startswith("Dark "))
    m = Mon(make_card(dark), 0)
    hp = m.max_hp
    check(await stadium(g, p, "Rocket's Hideout"), "Rocket's Hideout comes into play")
    check(m.max_hp == hp + 20 and p.active.max_hp == p.active.card.hp, "Rocket's Hideout: +20 HP only for Dark Pokemon")

    # Broken Ground Gym: Basic Pokemon pay one more
    g, p, o = await board()
    n = g.retreat_cost(p, p.active)
    await stadium(g, p, "Broken Ground Gym")
    check(g.retreat_cost(p, p.active) == n + 1, "Broken Ground Gym: a Basic Pokemon pays 1 more to retreat")

    # Sprout Tower: Colorless Pokemon do 30 less
    g, p, o = await board()
    before = g.final_damage(p.active, o.active, 40)[0]
    await stadium(g, p, "Sprout Tower")
    check(g.final_damage(p.active, o.active, 40)[0] == max(0, before - 30), "Sprout Tower: Rattata does 30 less")

    # Healing Field: once a turn
    g, p, o = await board()
    await stadium(g, p, "Healing Field")
    p.active.damage = 30
    s = [a for a in g.legal_actions(p) if a.kind == "stadium"]
    check(len(s) == 1, "Healing Field is offered")
    coins(True)
    if s:
        await g.perform(p, s[0])
        check(p.active.damage == 10, "Healing Field heals 20")
        check(not [a for a in g.legal_actions(p) if a.kind == "stadium"], "Healing Field only once a turn")
    coins(None)

    # Ecogym: Energy Removal sends the Energy back to the hand
    g, p, o = await board()
    await stadium(g, p, "Ecogym")
    o.active.energy = energy("Water", 1)
    er = next(c for c in CARDS.values() if c.kind == "trainer" and c.tkind == "energyRemoval")
    await play(g, p, make_card(er.id), o.active)
    check(not o.active.energy and any(x.name == "Water Energy" for x in o.hand), "Ecogym: the Energy goes back to the hand")

    # Pokemon Tower: nothing comes back from the discard pile
    g, p, o = await board()
    await stadium(g, p, "Pokémon Tower")
    p.discard = [card("Rattata"), card("Pidgey") if "Pidgey" in BY_NAME else card("Rattata")]
    coins(False)
    n = len(p.hand)
    await play(g, p, card("Super Rod"))
    check(len(p.hand) == n and any(x.name == "Rattata" for x in p.discard), "Pokemon Tower: Super Rod gets nothing back")
    coins(None)

    # Professor Elm: no more Trainers this turn
    g, p, o = await board()
    p.deck += [card("Bill's Teleporter") for _ in range(10)]
    await play(g, p, card("Professor Elm"))
    check(len(p.hand) == 7, "Professor Elm draws 7")
    check(not [a for a in g.legal_actions(p) if a.kind == "trainer"], "Professor Elm: no more Trainers this turn")

    # Thought Wave Machine and Computer Error end the turn
    g, p, o = await board()
    o.active.energy = energy("Water", 3)
    seq = iter([True, True, False])
    EN.coin = lambda: next(seq)
    done = await play(g, p, card("Thought Wave Machine"))
    check(done is True and len(o.active.energy) == 1, "Thought Wave Machine: 2 Energy back, the turn ends")
    coins(None)
    g, p, o = await board()
    done = await play(g, p, card("Computer Error"))
    check(done is True, "Computer Error ends the turn")

    # Mail from Bill: draw up to 4
    g, p, o = await board()
    p.hand = [card("Rattata")]
    await play(g, p, card("Mail from Bill"))
    check(len(p.hand) == 4, "Mail from Bill: 4 cards in hand")
    p.hand = [card("Rattata") for _ in range(4)]
    check(not acts_for(g, p, card("Mail from Bill")), "Mail from Bill can't be played with 5 cards")

    # Hyper Devolution Spray
    g, p, o = await board()
    p.active.stack.append(card("Raticate"))
    await play(g, p, card("Hyper Devolution Spray"), p.active)
    check(p.active.name == "Rattata" and any(x.name == "Raticate" for x in p.hand), "Hyper Devolution Spray: Raticate back to the hand")
    check(not [a for a in g.legal_actions(p) if a.kind == "evolve"], "Hyper Devolution Spray: no evolving this turn")

    # Fossil Egg
    g, p, o = await board()
    fossil = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.evolvesFrom == "Mysterious Fossil")
    p.deck.append(make_card(fossil))
    coins(True)
    await play(g, p, card("Fossil Egg"))
    check(any(m.name == CARDS[fossil].name for m in p.bench), "Fossil Egg: %s onto the Bench" % CARDS[fossil].name)
    coins(None)

    print("errors", len(errors))
    if T.missing:
        print("missing strings:", dict(T.missing))


if __name__ == "__main__":
    asyncio.run(main())
