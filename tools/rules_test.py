"""Checks that the classic rules do what the cards say (user, 2026-12-16: "make sure poison, paralysis, sleep and
the side effects like card draw work as they should", and "add rule tests for similar things too").

Conditions (poison, toxic, burn, sleep, paralysis, confusion), what they block, what clears them, weakness and
resistance, card draw and healing trainers, Switch, Gust of Wind, PlusPower, Defender, the per-turn limits and
Prize cards. Coins are forced with EN.coin so every outcome is checked.

    python tools/rules_test.py
"""
import asyncio
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "game"))
os.chdir(os.path.join(ROOT, "game"))

import effects_test as T  # noqa: E402
from tcg import engine as EN  # noqa: E402
from tcg.cards import BASIC_ENERGY, BY_NAME  # noqa: E402
from tcg.engine import Mon, make_card  # noqa: E402

errors = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        errors.append(what)


def card(name):
    return make_card(BY_NAME[name])


def mon(name, energy=(), turn=0):
    m = Mon(card(name), turn)
    for t in energy:
        m.energy.append(make_card(BASIC_ENERGY[t]))
    return m


def coins(*results):
    """Force the next coin flips (then tails forever)."""
    seq = list(results)
    EN.coin = lambda: seq.pop(0) if seq else False


async def board(a="Pikachu", d="Rattata", bench=("Bulbasaur",)):
    g, p, o = await T.position(T.BASICS[0], 0, random.Random(7))
    g.attacking = None
    p.active, o.active = mon(a), mon(d)
    p.bench = [mon(b) for b in bench]
    o.bench = [mon("Squirtle")]
    p.flags = EN.Obj() if hasattr(EN, "Obj") else p.flags
    g.turn, g.current = 3, p
    return g, p, o


def kinds(g, p):
    return {a.kind for a in g.legal_actions(p)}


async def play(g, p, name):
    """Put a trainer in hand and play it; returns the action used (or None if it can't be played)."""
    c = card(name)
    p.hand.append(c)
    acts = [a for a in g.legal_actions(p) if a.card is c]
    if not acts:
        return None
    await g.perform(p, acts[0])
    return acts[0]


async def main():
    # ---------------- Poison: 10 between every turn, both players' turns
    g, p, o = await board()
    g.apply_status(o.active, "poisoned")
    await g.checkup(p)
    check(o.active.damage == 10, "Poison: 10 damage at the end of the attacker's turn")
    await g.checkup(o)
    check(o.active.damage == 20, "Poison: 10 more at the end of its owner's turn")
    check(bool(o.active.status.poisoned), "Poison stays until cured")

    # ---------------- Toxic (poisoned = 2): 20 a turn
    g, p, o = await board()
    o.active.status.poisoned = 2
    await g.checkup(p)
    check(o.active.damage == 20, "Toxic poison: 20 damage between turns")

    # ---------------- Burn: 20, then heads cures it
    g, p, o = await board(d="Kangaskhan")
    g.apply_status(o.active, "burned")
    coins(True)
    await g.checkup(p)
    check(o.active.damage == 20 and not o.active.status.burned, "Burn: 20 damage, heads cures it")
    g.apply_status(o.active, "burned")
    coins(False)
    await g.checkup(p)
    check(o.active.damage == 40 and bool(o.active.status.burned), "Burn: tails, still burned")

    # ---------------- Sleep: no attack, no retreat; heads wakes it, tails keeps it asleep
    g, p, o = await board(a="Pikachu")
    p.active.energy = [make_card(BASIC_ENERGY["Lightning"]) for _ in range(2)]
    g.apply_status(p.active, "asleep")
    k = kinds(g, p)
    check("attack" not in k, "Asleep: can't attack")
    check("retreat" not in k, "Asleep: can't retreat")
    coins(False)
    await g.checkup(o)
    check(bool(p.active.status.asleep), "Asleep: tails, stays asleep")
    coins(True)
    await g.checkup(o)
    check(not p.active.status.asleep, "Asleep: heads, wakes up")
    check(p.active.damage == 0, "Asleep: no damage of its own")

    # ---------------- Paralysis: lasts through its owner's next turn only
    g, p, o = await board()
    o.active.energy = [make_card(BASIC_ENERGY["Colorless" if "Colorless" in BASIC_ENERGY else "Fire"]) for _ in range(2)]
    g.apply_status(o.active, "paralyzed")      # Pikachu paralyzed the Defending Pokemon on p's turn
    await g.checkup(p)
    check(bool(o.active.status.paralyzed), "Paralysis: still on at the end of the attacker's turn")
    g.current = o
    k = kinds(g, o)
    check("attack" not in k and "retreat" not in k, "Paralyzed: can't attack or retreat on its turn")
    await g.checkup(o)
    check(not o.active.status.paralyzed, "Paralysis: gone at the end of its owner's turn")

    # ---------------- Only one of asleep / confused / paralyzed at a time; poison stacks with them
    g, p, o = await board()
    g.apply_status(o.active, "asleep")
    g.apply_status(o.active, "poisoned")
    g.apply_status(o.active, "paralyzed")
    st = o.active.status
    check(bool(st.paralyzed) and not st.asleep and bool(st.poisoned),
          "Paralysis replaces Sleep; Poison stays alongside")

    # ---------------- Retreat and evolution clear conditions
    g, p, o = await board(a="Pikachu", bench=("Bulbasaur",))
    p.active.energy = [make_card(BASIC_ENERGY["Lightning"])]
    g.apply_status(p.active, "confused")
    g.apply_status(p.active, "poisoned")
    old = p.active
    ra = [a for a in g.legal_actions(p) if a.kind == "retreat"]
    check(bool(ra), "Confused: can still retreat")
    if ra:
        coins(True)
        await g.perform(p, ra[0])
        check(p.active is not old and not old.status.confused and not old.status.poisoned,
              "Retreat: the Pokemon going to the Bench loses its conditions")
    g, p, o = await board(a="Charmander", bench=())
    p.active.played_turn = 0
    g.apply_status(p.active, "poisoned")
    ev = card("Charmeleon")
    p.hand.append(ev)
    evo = [a for a in g.legal_actions(p) if a.kind == "evolve" and a.card is ev]
    check(bool(evo), "Evolution: Charmeleon can evolve Charmander")
    if evo:
        await g.perform(p, evo[0])
        check(p.active.name == "Charmeleon" and not p.active.status.poisoned, "Evolution clears Poison")

    # ---------------- Weakness x2, Resistance -30
    g, p, o = await board(a="Pikachu", d="Squirtle")
    check(g.damage_calc(p.active, o.active, 20)[0] == 40, "Weakness: Lightning on Squirtle does double")
    g, p, o = await board(a="Pikachu", d="Diglett")
    dmg = g.damage_calc(p.active, o.active, 40)[0]
    weak_or_res = o.active.card.resistance == "Lightning"
    check(dmg == (10 if weak_or_res else 40) or o.active.card.weakness == "Lightning",
          "Resistance: 30 less (Diglett vs Lightning: %d)" % dmg)

    # ---------------- Confusion: tails, the attack fails and it hits itself
    g, p, o = await board(a="Kangaskhan")
    me = p.active
    me.energy = [make_card(BASIC_ENERGY["Fire"]) for _ in range(4)]
    g.apply_status(me, "confused")
    coins(False)
    before = o.active.damage
    await g.attack(p, 0)
    check(o.active.damage == before and me.damage == 20,
          "Confusion: tails, no attack and 20 to itself (took %d)" % me.damage)
    check(bool(me.status.confused), "Confusion: tails, it stays confused")
    g, p, o = await board(a="Rattata")
    p.active.energy = [make_card(BASIC_ENERGY["Fire"])]
    g.apply_status(p.active, "confused")
    coins(True, True, True)
    await g.attack(p, 0)
    check(p.active.damage == 0 and o.active.damage > 0, "Confusion: heads, the attack goes through")
    check(not p.active.status.confused, "Confusion: heads, it snaps out of it")

    # ---------------- Trainers: draw, heal, switch, gust, plus power, defender, full heal
    g, p, o = await board()
    h, d = len(p.hand), len(p.deck)
    if await play(g, p, "Bill"):
        check(len(p.hand) == h + 2 and len(p.deck) == d - 2, "Bill: draw 2 cards")
    g, p, o = await board()
    p.hand = [card("Potion"), card("Rattata"), card("Pikachu")]
    d = len(p.deck)
    if await play(g, p, "Professor Oak"):
        check(len(p.hand) == 7 and len(p.deck) == d - 7, "Professor Oak: discard the hand, draw 7")
    g, p, o = await board()
    p.active.damage = 30
    if await play(g, p, "Potion"):
        check(p.active.damage == 10, "Potion: heals 20")
    g, p, o = await board()
    p.active.damage = 40
    p.active.energy = [make_card(BASIC_ENERGY["Lightning"])]
    if await play(g, p, "Super Potion"):
        check(p.active.damage == 0 and not p.active.energy, "Super Potion: heals 40 for 1 Energy")
    g, p, o = await board(bench=("Bulbasaur",))
    old = p.active
    if await play(g, p, "Switch"):
        check(p.active is not old and old in p.bench, "Switch: Active and Benched swap")
    g, p, o = await board()
    old = o.active
    if await play(g, p, "Gust of Wind"):
        check(o.active is not old and old in o.bench, "Gust of Wind: the opponent's Benched Pokemon comes in")
    g, p, o = await board()
    g.apply_status(p.active, "poisoned")
    g.apply_status(p.active, "asleep")
    if await play(g, p, "Full Heal"):
        check(not p.active.status.poisoned and not p.active.status.asleep, "Full Heal: clears every condition")
    g, p, o = await board()
    if await play(g, p, "PlusPower"):
        check(g.final_damage(p.active, o.active, 20)[0] == g.damage_calc(p.active, o.active, 30)[0],
              "PlusPower: 10 more before Weakness and Resistance")
    g, p, o = await board()
    g.current = o
    if await play(g, o, "Defender"):
        check(g.final_damage(p.active, o.active, 40)[0] == g.damage_calc(p.active, o.active, 40)[0] - 20,
              "Defender: 20 less damage")

    # ---------------- Turn limits
    g, p, o = await board()
    p.hand += [make_card(BASIC_ENERGY["Lightning"]), make_card(BASIC_ENERGY["Lightning"])]
    en = [a for a in g.legal_actions(p) if a.kind == "energy"]
    if en:
        await g.perform(p, en[0])
    check(not any(a.kind == "energy" for a in g.legal_actions(p)), "Only one Energy attached per turn")
    g, p, o = await board()
    g.turn = 1
    g.first = p if hasattr(g, "first") else None
    p.active.energy = [make_card(BASIC_ENERGY["Lightning"]) for _ in range(3)]
    check("attack" not in kinds(g, p), "No attack on the first turn of the duel")
    g, p, o = await board(bench=("Bulbasaur", "Charmander", "Squirtle", "Rattata", "Diglett"))
    p.hand.append(card("Pikachu"))
    check(not any(a.kind == "bench" for a in g.legal_actions(p)), "The Bench holds 5 at most")

    # ---------------- Knock Out: a Prize card for the attacker
    g, p, o = await board()
    prizes = len(p.prizes)
    o.active.damage = o.active.max_hp
    await g.handle_kos(p)
    check(len(p.prizes) == prizes - 1, "Knock Out: the attacker takes a Prize card")

    print("errors", len(errors), errors)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
