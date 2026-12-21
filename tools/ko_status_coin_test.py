"""Regression tests: only status-only coin tosses are skipped after a knockout."""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game"))
from tcg import engine as E
from tcg.ai import AIController
from tcg.cards import BY_NAME, CARDS


async def use(card_id, attack, *, hp, flips, rolled, status=None, damage=None,
              side=0, recoil=0, bench_damage=0):
    events = []

    async def on_coin(heads, why, *_):
        events.append(("coin", why, heads))

    async def on_ko(_, mon):
        events.append(("ko", mon.id))

    g = E.Game([{}, {}], [AIController(2), AIController(2)],
               {"on_coin": on_coin, "on_ko": on_ko})
    p, o = g.players[side], g.players[1 - side]
    g.current, g.turn = p, 6
    a = p.active = E.Mon(E.make_card(card_id), 0)
    d = o.active = E.Mon(E.make_card(BY_NAME["Venusaur"]), 0)
    b = E.Mon(E.make_card(BY_NAME["Bulbasaur"]), 0)
    o.bench = [b]
    p.prizes = [E.make_card(BY_NAME["Bill"]), E.make_card(BY_NAME["Bill"])]
    o.prizes = [E.make_card(BY_NAME["Bill"]), E.make_card(BY_NAME["Bill"])]
    initial_damage = d.damage = d.max_hp - hp
    i = next(i for i, atk in enumerate(g.attacks_of(a)) if atk.name == attack)
    with patch.object(E, "coin", side_effect=flips) as rng:
        await g.attack(p, i)
        assert rng.call_count == rolled, (attack, hp, rng.call_count)
    assert sum(kind == "coin" for kind, *_ in events) == rolled
    assert a.damage == recoil and b.damage == bench_damage, (attack, hp, a.damage, b.damage)
    if damage is not None:
        assert d.damage - initial_damage == damage, (attack, hp, d.damage - initial_damage)
    if hp <= d.damage - initial_damage:
        assert ("ko", d.id) in events and not d.status, (attack, hp, events, d.status)
        assert o.active is b and len(p.prizes) == 1
    else:
        assert o.active is d and len(p.prizes) == 2
        assert (d.status.get(status) if status else not d.status), (attack, hp, d.status)


async def main():
    printouts = [
        ("base1-20", "Thundershock", 1, "paralyzed"),
        ("gym2-77", "Fast-Acting Poison", 2, "poisoned"),
        ("gym1-34", "Sonic Distortion", 2, "confused"),
        ("neo3-14", "Aurora Wave", 2, "paralyzed"),
        ("neo4-110", "Flashing Eyes", 3, "paralyzed"),
        ("neo2-18", "Triple Poison", 1, "poisoned"),
    ]
    for card_id, name, count, status in printouts:
        assert name in [atk.name for atk in CARDS[card_id].attacks]
        for side in (0, 1):
            await use(card_id, name, hp=10, flips=[], rolled=0, side=side)
            await use(card_id, name, hp=60, flips=[True] * count, rolled=count, status=status, side=side)
    # These coins decide damage, recoil or a hit on the Bench and must still happen.
    await use("gym2-42", "Headlock", hp=10, flips=[True], rolled=1, damage=40)
    await use("base5-38", "Thunder Attack", hp=10, flips=[False], rolled=1, damage=30, recoil=10)
    await use("neo1-1", "Gigaspark", hp=10, flips=[True], rolled=1, damage=40, bench_damage=10)
    print("OK: 6 status-only attacks, both sides, lethal and surviving targets; kept damage, recoil and Bench coins.")


if __name__ == "__main__":
    asyncio.run(main())

