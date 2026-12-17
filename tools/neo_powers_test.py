"""Checks by hand the Neo Pokemon Powers that need a special board (game/tcg/extra_powers_neo.py):
the Unown combos, Electromagnetic Power, Wild Growth, Miraculous Wind, the damage guards,
Time Travel, Deep Sleep, Spikes, Mind Games, Scare, Prehistoric Memory, Mimic, Zoom, Guard,
Aurora Veil, Neutral Shield, Conductivity, Hot Plate, Pure Body and Playful Punch.

    python tools/neo_powers_test.py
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


def with_power(k):
    for cid, c in CARDS.items():
        if c.kind == "pokemon" and c.powerKind == k:
            return cid
    raise KeyError(k)


def mon(cid):
    return Mon(make_card(cid), 0)


def named(name):
    return Mon(make_card(BY_NAME[name]), 0)


def energy(t, n=1):
    return [make_card(BASIC_ENERGY[t]) for _ in range(n)]


async def board():
    g, p, o = await T.position(next(iter(T.BASICS)), 0, random.Random(3))
    g.turn, g.current = 5, p
    for q in (p, o):
        q.bench = []
        q.active = named("Rattata")
        q.flags = Obj(energy=False, retreat=False, powers={})
    return g, p, o


async def main():
    # Unown [F] Find: needs [I], [N], [D] on the Bench
    g, p, o = await board()
    f = mon(with_power("unownCombo") if CARDS[with_power("unownCombo")].name == "Unown [F]" else
            next(k for k, c in CARDS.items() if c.name == "Unown [F]"))
    p.bench = [f]
    acts = [a for a in g.legal_actions(p) if a.kind == "power" and a.target is f]
    check(not acts, "Unown [F]: no Find without the other Unown")
    p.bench += [named(n) for n in ("Unown [I]", "Unown [N]", "Unown [D]") if n in BY_NAME]
    acts = [a for a in g.legal_actions(p) if a.kind == "power" and a.target is f]
    if len(p.bench) == 4:
        check(bool(acts), "Unown [F]: Find with [I], [N] and [D]")
        tr = next(c for c in CARDS.values() if c.kind == "trainer")
        p.deck.append(make_card(tr.id))
        n = len(p.hand)
        await g.perform(p, acts[0])
        check(len(p.hand) == n + 1, "Unown [F]: a Trainer card to the hand")

    # Electromagnetic Power
    g, p, o = await board()
    mag = mon(with_power("electromagnetic"))
    p.active = mag
    p.bench = [named("Magnemite")]
    p.bench[0].energy = energy("Lightning", 2)
    acts = [a for a in g.legal_actions(p) if a.kind == "power" and a.target is mag]
    check(bool(acts), "Electromagnetic Power is offered")
    if acts:
        await g.perform(p, acts[0])
        check(len(mag.energy) == 1, "Electromagnetic Power moved an Energy")

    # Wild Growth: Grass Energy on Grass Pokemon gives 2
    g, p, o = await board()
    mega = mon(with_power("wildGrowth"))
    p.bench = [mega]
    grass = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.type == "Grass" and c.stage == 0)
    p.active = mon(grass)
    p.active.energy = energy("Grass")
    check(len(p.active.energy_types) == 2, "Wild Growth: 1 Grass Energy = 2")

    # Miraculous Wind: Special Energy gives Colorless, Darkness Energy does nothing
    g, p, o = await board()
    p.active = mon(with_power("miraculousWind"))
    o.active.energy = [make_card(BY_NAME["Darkness Energy"])]
    check(o.active.energy_types == ["Colorless"], "Miraculous Wind: Special Energy is Colorless")
    g.attacking = o.active
    check(g.final_damage(o.active, p.active, 30)[0] == g.damage_calc(o.active, p.active, 30)[0],
          "Miraculous Wind: Darkness Energy adds nothing")
    g.attacking = None

    # Hard Shell and the Unown guards
    g, p, o = await board()
    sh = mon(with_power("hardShell"))
    o.active = sh
    check(g.final_damage(p.active, sh, 40)[0] == 10 and g.final_damage(p.active, sh, 60)[0] > 10, "Hard Shell: 40 or less becomes 10")
    g, p, o = await board()
    o.bench = [named("Unown [N]")] if "Unown [N]" in BY_NAME else []
    if o.bench and o.bench[0].card.powerKind == "unownGuard":
        base = g.damage_calc(p.active, o.active, 50)[0]
        check(g.final_damage(p.active, o.active, 50)[0] == base - 30, "Unown [N]: 30 less from a Colorless Pokemon")

    # Time Travel: shuffled into the deck instead of Knocked Out
    g, p, o = await board()
    cel = mon(with_power("timeTravel"))
    o.active, o.bench = cel, [named("Rattata")]
    p.active.energy = energy("Fire", 4) + energy("Water", 4)
    cel.damage = cel.max_hp - 10
    coins(True)
    atks = [i for i, a in enumerate(g.attacks_of(p.active)) if EN.can_pay(p.active.pay_types, a.cost) and a.base]
    if atks:
        n = len(o.deck)
        prizes = len(p.prizes)
        await g.attack(p, atks[0])
        check(cel not in g.all_mons(o) and len(o.deck) > n and len(p.prizes) == prizes, "Time Travel: back into the deck, no Prize")
    coins(None)

    # Deep Sleep: 2 heads to wake up
    g, p, o = await board()
    o.bench = [mon(with_power("deepSleep"))]
    p.active.status.asleep = True
    seq = iter([True, False])
    EN.coin = lambda: next(seq)
    await g.checkup(p)
    check(bool(p.active.status.asleep), "Deep Sleep: heads then tails stays Asleep")
    coins(None)

    # Spikes: the new Active Pokemon takes 10 during its owner's turn
    g, p, o = await board()
    o.bench = [mon(with_power("spikes"))]
    p.bench = [named("Rattata")]
    p.until.lastActive = p.active.id
    new = p.bench[0]
    sw = next((c for c in CARDS.values() if c.kind == "trainer" and c.tkind == "switch"), None)
    if sw:
        card = make_card(sw.id)
        p.hand.append(card)
        acts = [a for a in g.legal_actions(p) if a.kind == "trainer" and a.card.name == card.name]
        await g.perform(p, acts[0])
        check(p.active is new and new.damage == 10, "Spikes: 10 damage to the new Active Pokemon")

    # Mind Games stops a Trainer card on heads
    g, p, o = await board()
    o.bench = [mon(with_power("mindGames"))]
    bill = next(c for c in CARDS.values() if c.kind == "trainer" and c.tkind == "bill")
    card = make_card(bill.id)
    p.hand.append(card)
    coins(True)
    n = len(p.hand)
    acts = [a for a in g.legal_actions(p) if a.kind == "trainer" and a.card.name == card.name]
    card = acts[0].card
    await g.perform(p, acts[0])
    check(p.deck[-1] is card and len(p.hand) == n - 1, "Mind Games: Bill did nothing and went on top of the deck")
    coins(None)

    # Scare: the opponent's Baby Pokemon can't attack
    g, p, o = await board()
    o.active = mon(with_power("scare"))
    baby = next(k for k, c in CARDS.items() if c.baby and c.attacks)
    p.active = mon(baby)
    p.active.energy = energy("Psychic", 3) + energy("Fire", 3)
    check(not [a for a in g.legal_actions(p) if a.kind == "attack"], "Scare: the Baby Pokemon can't attack")

    # Prehistoric Memory and Mimic
    g, p, o = await board()
    o.bench = [mon(with_power("prehistoricMemory"))]
    evo = next(k for k, c in CARDS.items() if c.kind == "pokemon" and c.stage == 1 and c.evolvesFrom in BY_NAME
               and {a.name for a in CARDS[BY_NAME[c.evolvesFrom]].attacks} - {a.name for a in c.attacks})
    m = named(CARDS[evo].evolvesFrom)
    m.stack.append(make_card(evo))
    p.active = m
    names = {a.name for a in g.attacks_of(m)}
    check(any(a.name in names for a in CARDS[BY_NAME[CARDS[evo].evolvesFrom]].attacks), "Prehistoric Memory: %s keeps its Basic's attacks" % m.name)
    g, p, o = await board()
    p.active = mon(with_power("mimicAll"))
    o.active = named("Machop")
    check("Low Kick" in {a.name for a in g.attacks_of(p.active)}, "Mimic: Sudowoodo has Low Kick")

    # Zoom: Unown retreat for free; Guard: no retreat
    g, p, o = await board()
    u = named("Unown [A]") if "Unown [A]" in BY_NAME else None
    if u:
        p.active = u
        p.bench = [mon(with_power("zoom"))]
        check(g.retreat_cost(p, u) == 0, "Zoom: an Unown retreats for free")
    g, p, o = await board()
    o.active = mon(with_power("snorlaxGuard"))
    p.bench = [named("Rattata")]
    p.active.energy = energy("Fire", 3)
    check(not [a for a in g.legal_actions(p) if a.kind == "retreat"], "Guard: the Defending Pokemon can't retreat")

    # Aurora Veil and Neutral Shield
    g, p, o = await board()
    o.active = mon(with_power("auroraVeil"))
    o.bench = [named("Rattata")]
    g.attacking = p.active
    await g.spread(p.active, [(o.bench[0], 20)])
    check(o.bench[0].damage == 0, "Aurora Veil: no damage to the Bench")
    mew = mon(with_power("neutralShield"))
    o.bench = [mew]
    ev = named(CARDS[evo].evolvesFrom)
    ev.stack.append(make_card(evo))
    p.active = ev
    g.attacking = ev
    o.active = named("Rattata")
    await g.spread(ev, [(mew, 20)])
    check(mew.damage == 0, "Neutral Shield: nothing from an Evolved Pokemon")
    g.attacking = None

    # Conductivity, Hot Plate, Pure Body
    g, p, o = await board()
    o.bench = [mon(with_power("conductivity"))]
    en = energy("Fire")[0]
    p.hand.append(en)
    acts = [a for a in g.legal_actions(p) if a.kind == "energy" and a.card.name == en.name and a.target is p.active]
    await g.perform(p, acts[0])
    check(p.active.damage == 10, "Conductivity: 10 damage for attaching Energy")
    g, p, o = await board()
    o.active = mon(with_power("hotPlate"))
    b = make_card(BY_NAME["Rattata"])
    p.hand.append(b)
    acts = [a for a in g.legal_actions(p) if a.kind == "bench" and a.card.name == b.name]
    await g.perform(p, acts[0])
    check(p.bench and p.bench[-1].damage == 10, "Hot Plate: 10 damage to a new Benched Pokemon")
    g, p, o = await board()
    sui = mon(with_power("pureBody"))
    p.active = sui
    sui.energy = energy("Fire")
    w = energy("Water")[0]
    p.hand.append(w)
    acts = [a for a in g.legal_actions(p) if a.kind == "energy" and a.card.name == w.name and a.target is sui]
    await g.perform(p, acts[0])
    check([e.energyType for e in sui.energy] == ["Water"], "Pure Body: the old Energy is discarded")

    # Playful Punch ends the turn
    g, p, o = await board()
    el = mon(with_power("playfulPunch"))
    p.bench = [el]
    acts = [a for a in g.legal_actions(p) if a.kind == "power" and a.target is el]
    coins(True)
    if acts:
        done = await g.perform(p, acts[0])
        check(done is True, "Playful Punch ends the turn")
    coins(None)

    print("errors", len(errors))
    if T.missing:
        print("missing strings:", dict(T.missing))


if __name__ == "__main__":
    asyncio.run(main())
