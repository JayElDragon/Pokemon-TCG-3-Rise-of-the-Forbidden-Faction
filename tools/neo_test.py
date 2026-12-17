"""Checks the Neo rules (game/tcg/extra_neo.py) by hand: Darkness and Metal Energy damage, the
Darkness Energy damage counter, Recycle Energy, Miracle Energy, Baby Pokemon (the coin before an
attack, evolving into the Basic), and paying Darkness and Metal attack costs.

    python tools/neo_test.py
"""
import asyncio
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import effects_test as T  # noqa: E402
from tcg import engine as EN  # noqa: E402
from tcg.cards import BASIC_ENERGY, BY_NAME, CARDS  # noqa: E402
from tcg.engine import Mon, can_pay, make_card  # noqa: E402

errors = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        errors.append(what)


def energy(name):
    return make_card(BY_NAME[name])


def basic(typ):
    return make_card(BASIC_ENERGY[typ])


def plain(name, hp=None):
    """A Pokemon with no Weakness or Resistance tricks, for clean numbers."""
    m = Mon(make_card(BY_NAME[name]), 0)
    return m


async def board():
    g, p, o = await T.position(T.BASICS[0], 0, random.Random(1))
    g.attacking = None
    return g, p, o


async def main():
    g, p, o = await board()
    a, d = plain("Pikachu"), plain("Rattata")
    p.active, o.active = a, d
    d.card  # noqa: B018
    base = g.final_damage(a, d, 30)[0]

    # Darkness Energy: +10 against the Defending Pokemon while attacking
    a.energy = [energy("Darkness Energy")]
    g.attacking = a
    check(g.final_damage(a, d, 30)[0] == base + 10, "Darkness Energy: 10 more to the Defending Pokemon")
    a.energy.append(energy("Darkness Energy"))
    check(g.final_damage(a, d, 30)[0] == base + 20, "two Darkness Energy: 20 more")
    g.attacking = None
    check(g.final_damage(a, d, 30)[0] == base, "Darkness Energy: nothing when not attacking")

    # Metal Energy on the attacker (not Metal): 10 less; on the defender: 10 less
    a.energy = [energy("Metal Energy")]
    check(g.final_damage(a, d, 30)[0] == g.damage_calc(a, d, 20)[0], "Metal Energy on a non-Metal attacker: 10 less before W/R")
    a.energy = []
    d.energy = [energy("Metal Energy")]
    check(g.final_damage(a, d, 30)[0] == base - 10, "Metal Energy on the defender: 10 less")
    d.energy = []
    steel = [k for k, c in CARDS.items() if c.kind == "pokemon" and c.type == "Metal"]
    if steel:
        m = Mon(make_card(steel[0]), 0)
        m.energy = [energy("Metal Energy")]
        check(g.final_damage(m, d, 30)[0] == g.final_damage(Mon(make_card(steel[0]), 0), d, 30)[0],
              "Metal Energy on a Metal Pokemon: no penalty")

    # Darkness Energy counter at the end of the turn
    a.energy = [energy("Darkness Energy")]
    a.damage = 0
    await g.checkup(p)
    check(a.damage == 10, "Darkness Energy: 1 damage counter at the end of the turn (not Dark)")
    dark = [k for k, c in CARDS.items() if c.kind == "pokemon" and (c.type == "Darkness" or c.name.startswith("Dark "))]
    m = Mon(make_card(dark[0]), 0)
    m.energy = [energy("Darkness Energy")]
    p.bench = [m]
    await g.checkup(p)
    check(m.damage == 0, "Darkness Energy: no counter on %s" % m.name)

    # paying Darkness and Metal costs
    check(can_pay(["Darkness", "Fire"], ["Darkness", "Colorless"]), "Darkness Energy pays a Darkness cost")
    check(not can_pay(["Fire", "Fire"], ["Metal"]), "Fire can't pay a Metal cost")
    rainbow = energy("Rainbow Energy")
    check(can_pay([rainbow.energyType], ["Metal"]), "Rainbow Energy pays a Metal cost")

    # Recycle Energy: back to the hand from play, not from the hand
    g2, p2, o2 = await board()
    rec = energy("Recycle Energy")
    p2.hand.append(rec)
    acts = [x for x in g2.legal_actions(p2) if x.kind == "energy" and x.card is rec]
    check(bool(acts), "Recycle Energy can be attached")
    await g2.perform(p2, acts[0])
    m = acts[0].target
    m.energy.remove(rec)
    p2.discard.append(rec)
    EN.XN.recycle(g2)
    check(rec in p2.hand and rec not in p2.discard, "Recycle Energy goes back to the hand from play")
    p2.hand.remove(rec)
    p2.discard.append(rec)
    EN.XN.recycle(g2)
    check(rec in p2.discard, "Recycle Energy discarded from the hand stays in the discard pile")

    # Miracle Energy: only Shining / Light, 2 of any type, gone at the end of the turn
    g3, p3, o3 = await board()
    mir = energy("Miracle Energy")
    p3.hand.append(mir)
    light = [k for k, c in CARDS.items() if c.kind == "pokemon" and c.name.startswith(("Light ", "Shining ")) and c.stage == 0]
    targets = {x.target.name for x in g3.legal_actions(p3) if x.kind == "energy" and x.card is mir}
    check(not targets, "Miracle Energy can't go on an ordinary Pokemon")
    if light:
        lm = Mon(make_card(light[0]), 0)
    else:   # none in the game yet: a stand-in with a Light name
        lm = Mon(make_card(T.BASICS[0]), 0)
        lm.stack[0].name = "Light " + lm.stack[0].name
    if lm:
        p3.bench = p3.bench[:3] + [lm]
        acts = [x for x in g3.legal_actions(p3) if x.kind == "energy" and x.card is mir]
        check([x.target for x in acts] == [lm], "Miracle Energy goes on %s" % lm.name)
        await g3.perform(p3, acts[0])
        check(can_pay(lm.pay_types, ["Water", "Darkness"]) and not can_pay(lm.pay_types, ["Water", "Fire", "Grass"]),
              "Miracle Energy: any 2 types")
        await g3.checkup(p3)
        check(mir not in lm.energy and mir in p3.discard, "Miracle Energy discarded at the end of the turn")

    # Baby Pokemon: the coin before the attack; evolving into the Basic
    babies = [k for k, c in CARDS.items() if c.baby]
    check(bool(babies), "Baby Pokemon in the game: %d" % len(babies))
    stopped = went = 0
    for seed in range(40):
        random.seed(seed)
        g4, p4, o4 = await board()
        b = Mon(make_card(babies[0]), 0)
        o4.active = b
        p4.active.energy = [basic(t) for t in ("Fire", "Water", "Grass", "Lightning", "Psychic", "Fighting")] * 2
        atks = [i for i, x in enumerate(g4.attacks_of(p4.active)) if can_pay(p4.active.pay_types, x.cost)]
        if not atks:
            continue
        hp = b.damage
        before = len(g4.log_lines) if hasattr(g4, "log_lines") else 0
        await g4.attack(p4, atks[0])
        if b.damage == hp and o4.active is b:
            stopped += 1
        else:
            went += 1
    check(stopped > 0 and went > 0, "Baby Pokemon: some attacks stopped (%d), some went through (%d)" % (stopped, went))

    for cid in babies:
        c = CARDS[cid]
        grown = [BY_NAME[n] for n in (c.evolvesTo or []) if n in BY_NAME]
        if not grown:
            continue
        g5, p5, o5 = await board()
        b = Mon(make_card(cid), 0)
        p5.bench = [b]
        card = make_card(grown[0])
        p5.hand.append(card)
        acts = [x for x in g5.legal_actions(p5) if x.kind == "evolve" and x.card is card]
        check(any(x.target is b for x in acts), "%s evolves into %s" % (c.name, card.name))
        if acts:
            await g5.perform(p5, acts[0])
            check(b.name == card.name and not b.card.baby, "%s is now %s" % (c.name, b.name))
        break

    print("errors", len(errors))
    if T.missing:
        print("missing strings:", dict(T.missing))


if __name__ == "__main__":
    asyncio.run(main())
