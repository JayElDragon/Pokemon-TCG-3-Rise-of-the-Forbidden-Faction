"""Checks by hand the Neo attack effects that need a special board (game/tcg/extra_fx_neo.py):
copying the last attack, Perish Song, Devolution Beam, the Char counter, the Lightning Rod,
and the lasting effects (more damage taken, guards, holding on with 10 HP, Bench shield,
condition guard, retreat and Energy traps, no evolving, Mean Look).

    python tools/neo_attacks_test.py
"""
import asyncio
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import effects_test as T  # noqa: E402
from tcg import engine as EN  # noqa: E402
from tcg import extra_fx as X  # noqa: E402
from tcg.cards import BASIC_ENERGY, BY_NAME, CARDS, Obj  # noqa: E402
from tcg.engine import Mon, make_card  # noqa: E402

errors = []
real_coin = EN.coin


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        errors.append(what)


def card_with(attack):
    for k, c in CARDS.items():
        if c.kind == "pokemon":
            for i, a in enumerate(c.attacks):
                if a.name == attack and a.fx and a.fx.x:
                    return k, i
    raise KeyError(attack)


def coins(value):
    EN.coin = (lambda: value) if value is not None else real_coin


async def board(cid, idx, seed=1):
    g, p, o = await T.position(cid, idx, random.Random(seed))
    a = p.active
    a.damage = 0
    a.status = Obj(on=True)
    a.energy = [make_card(BASIC_ENERGY[t if t in BASIC_ENERGY else "Psychic"]) for t in CARDS[cid].attacks[idx].cost] * 2
    o.active.status = Obj(on=True)
    o.active.damage = 0
    return g, p, o


def plain(name):
    return Mon(make_card(BY_NAME[name]), 0)


async def main():
    # Sketch: copies the attack the Defending Pokemon used last turn
    cid, i = card_with("Sketch")
    g, p, o = await board(cid, i)
    o.active = plain("Machop")
    o.active.effects.lastAtk = Obj(name="Low Kick", turn=g.turn - 1)
    check(X.usable(g, p, p.active, o.active, p.active.card.attacks[i]), "Sketch can be used after Low Kick")
    await g.attack(p, i)
    check(o.active.damage > 0, "Sketch copied Low Kick (%d damage)" % o.active.damage)
    o.active.effects.lastAtk = None
    check(not X.usable(g, p, p.active, o.active, p.active.card.attacks[i]), "Sketch can't be used if nothing attacked")

    # Perish Song: Night Eyes last turn + Asleep = Knocked Out
    cid, i = card_with("Perish Song")
    g, p, o = await board(cid, i)
    d = o.active
    d.status.asleep = True
    p.active.effects.lastAtk = Obj(name="Night Eyes", turn=g.turn - 2, expires=g.turn + 1)
    acts = [x for x in g.legal_actions(p) if x.kind == "attack" and x.index == i]
    check(bool(acts), "Perish Song is offered after Night Eyes")
    await g.attack(p, i)
    check(d not in g.all_mons(o), "Perish Song Knocked Out %s" % d.name)

    # Devolution Beam: the top Evolution card goes back to its owner's hand
    cid, i = card_with("Devolution Beam")
    g, p, o = await board(cid, i)
    evo = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.stage == 1 and c.evolvesFrom in BY_NAME)
    m = Mon(make_card(BY_NAME[CARDS[evo].evolvesFrom]), 0)
    top = make_card(evo)
    m.stack.append(top)
    o.bench = [m]
    for q in (p, o):
        for x in q.bench:
            if x is not m and len(x.stack) > 1:
                x.stack = x.stack[:1]
    if len(p.active.stack) > 1:
        p.active.stack = p.active.stack[:1]
    if len(o.active.stack) > 1:
        o.active.stack = o.active.stack[:1]
    await g.attack(p, i)
    check(top in o.hand and len(m.stack) == 1, "Devolution Beam: %s back to the hand" % top.name)

    # Char counter: heads puts it; at the end of a turn tails burns 20
    cid, i = card_with("Char")
    g, p, o = await board(cid, i)
    coins(True)
    await g.attack(p, i)
    d = o.active
    check(bool(d.effects.char), "Char counter on %s" % d.name)
    coins(False)
    hp = d.damage
    await g.checkup(p)
    check(d.damage >= hp + 20, "Char counter burned 20 on tails")
    coins(None)

    # Lightning Rod and Lightning Bolt
    cid, i = card_with("Lightning Rod")
    g, p, o = await board(cid, i)
    o.bench = [plain("Rattata")]
    await g.attack(p, i)
    marked = [m for m in g.all_mons(o) if m.effects.rod]
    check(len(marked) == 1, "Lightning Rod marker on %s" % (marked[0].name if marked else "-"))
    j = [k for k, a in enumerate(p.active.card.attacks) if a.name == "Lightning Bolt"][0]
    p.active.energy = [make_card(BASIC_ENERGY["Lightning"])] * 4
    before = marked[0].damage if marked else 0
    await g.attack(p, j)
    check(marked and marked[0].damage > before, "Lightning Bolt hit the marked Pokemon")

    # lasting damage effects
    g, p, o = await board(*card_with("Sketch"))
    a, d = plain("Pikachu"), plain("Rattata")
    p.active, o.active = a, d
    base = g.final_damage(a, d, 30)[0]
    d.effects.vuln = Obj(n=20)
    check(g.final_damage(a, d, 30)[0] == base + 20, "Screech: 20 more damage")
    d.effects.vuln = None
    d.effects.guard = Obj(lo=30)
    check(g.final_damage(a, d, 40)[0] == 0 and g.final_damage(a, d, 20)[0] == 20, "Pulse Guard: 30 or more is stopped")
    d.effects.guard = Obj(hi=20)
    check(g.final_damage(a, d, 20)[0] == 0 and g.final_damage(a, d, 40)[0] > 0, "20 or less is stopped")
    d.effects.guard = None
    d.effects.reduceBefore = Obj(n=20)
    check(g.final_damage(a, d, 30)[0] == g.damage_calc(a, d, 10)[0], "Snivel: 20 less before Weakness and Resistance")
    d.effects.reduceBefore = None
    a.effects.weaken = Obj(n=10)
    check(g.final_damage(a, d, 30)[0] == g.damage_calc(a, d, 20)[0], "Charm: the attacker does 10 less")
    a.effects.weaken = None

    # holding on with 10 HP
    g, p, o = await board(*card_with("Armor Up"))
    cid, i = card_with("Armor Up")
    coins(True)
    await g.attack(p, i)
    f = p.active
    check(bool(f.effects.endure), "Armor Up is set")
    g.current = o
    o.active.energy = [make_card(BASIC_ENERGY[t]) for t in ("Fire", "Water", "Grass", "Lightning", "Psychic", "Fighting")] * 2
    f.damage = f.max_hp - 10
    atks = [k for k, x in enumerate(g.attacks_of(o.active)) if EN.can_pay(o.active.pay_types, x.cost) and x.base]
    if atks:
        await g.attack(o, atks[0])
        check(f in g.all_mons(p) and f.hp_left == 10, "%s held on with 10 HP" % f.name)
    coins(None)

    # Bench shield, condition guard
    g, p, o = await board(*card_with("Sketch"))
    p.bench = [plain("Rattata")]
    p.active.effects.benchShield = Obj(on=True)
    g.attacking = o.active
    await g.spread(o.active, [(p.bench[0], 20)])
    g.attacking = None
    check(p.bench[0].damage == 0, "Ice Pillar: the Bench takes no damage")
    p.active.effects.statusGuard = Obj(on=True)
    g.apply_status(p.active, "paralyzed")
    check(not p.active.status.paralyzed, "Flash Touch / Light Wave: no Special Condition")

    # retreat trap, energy trap, no evolving
    g, p, o = await board(*card_with("Sketch"))
    p.bench = [plain("Rattata")]
    p.active.energy = [make_card(BASIC_ENERGY["Fire"])] * 4
    p.flags.retreat = False
    old = p.active
    old.effects.retreatTrap = Obj(on=True)
    g.turn = 5
    acts = [x for x in g.legal_actions(p) if x.kind == "retreat"]
    if acts:
        await g.perform(p, acts[0])
        check(old.damage == 10, "Retreat trap: 10 damage for retreating")
    p.flags.energy = False
    p.active.effects.energyTrap = Obj(on=True)
    en = make_card(BASIC_ENERGY["Fire"])
    p.hand.append(en)
    acts = [x for x in g.legal_actions(p) if x.kind == "energy" and x.card is en and x.target is p.active]
    if acts:
        await g.perform(p, acts[0])
        check(bool(p.active.status.poisoned), "Energy trap: Poisoned when Energy is attached")
    evo = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.stage == 1 and c.evolvesFrom == "Rattata")
    p.bench = [plain("Rattata")]
    for m in g.all_mons(p):
        m.effects.noEvolve = Obj(on=True)
    ev = make_card(evo)
    p.hand.append(ev)
    check(not [x for x in g.legal_actions(p) if x.kind == "evolve" and x.card is ev], "Dark Tentacle: can't evolve")

    # Mean Look ends when the holder leaves the Active spot
    cid, i = card_with("Mean Look")
    g, p, o = await board(cid, i)
    await g.attack(p, i)
    d = o.active
    check(bool(d.effects.noRetreat), "Mean Look: %s can't retreat" % d.name)
    await g.checkup(p)
    check(bool(d.effects.noRetreat), "Mean Look stays while the holder is Active")
    p.bench = [plain("Rattata")]
    g.swap_active(p, p.bench[0])
    await g.checkup(o)
    check(not d.effects.noRetreat, "Mean Look ends when the holder is Benched")

    print("errors", len(errors))
    if T.missing:
        print("missing strings:", dict(T.missing))


if __name__ == "__main__":
    asyncio.run(main())
