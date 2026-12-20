"""Regression: Stadium rules don't depend on which player put the card in play."""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'game'))
from tcg import engine as en
from tcg.ai import AIController
from tcg.cards import CARDS, BY_NAME

def card(name):
    return en.make_card(BY_NAME[name])

def find(g, p, code):
    return [a for a in g.legal_actions(p) if a.kind == 'stadium' and a.stadium == code]

async def start(g, p):
    g.current = p
    await g.start_turn(p)

async def play(g, p, name):
    c = card(name)
    p.hand.append(c)
    a = next(a for a in g.legal_actions(p) if a.kind == 'trainer' and a.card is c)
    await g.perform(p, a)
    return c

def game(mon='Pikachu'):
    g = en.Game([{}, {}], [AIController(3), AIController(3)])
    for p in g.players:
        p.active = en.Mon(card(mon), 0)
        p.deck = [card('Pikachu') for _ in range(4)]
    g.pause = lambda *_: asyncio.sleep(0)
    return g

async def main():
    for owner in (0, 1):
        for name, code in [
            ('Lucky Stadium', 'luckyStadium'), ('Energy Stadium', 'energyStadium'),
            ('Healing Field', 'healingField'), ('Radio Tower', 'radioTower'),
            ('Celadon City Gym', 'celadon'), ('Saffron City Gym', 'saffron'),
            ('Fuchsia City Gym', 'fuchsia'),
        ]:
            token = {'celadon': 'Erika', 'saffron': 'Sabrina', 'fuchsia': 'Koga'}.get(code)
            mon = next((c.name for c in CARDS.values() if c.kind == 'pokemon'
                        and c.stage == 0 and token and token in c.name), 'Pikachu')
            g = game(mon)
            users = [g.players[owner], g.players[1-owner]]
            await start(g, users[0])
            stadium = await play(g, users[0], name)
            for i, p in enumerate(users):
                if i:
                    await start(g, p)
                basic = card('Fire Energy')
                p.active.damage = 20
                p.active.status.poisoned = True
                p.active.energy.append(card('Fire Energy'))
                p.discard.append(basic)
                p.bench = [en.Mon(card('Pikachu'), 0)]
                old_hand, old_damage, old_energy = len(p.hand), p.active.damage, len(p.active.energy)
                actions = find(g, p, code)
                assert actions and actions[0].stadium_card is stadium, (owner, p.idx, name)
                with patch.object(en, 'coin', return_value=True):
                    await g.perform(p, actions[0])
                if code in ('luckyStadium', 'energyStadium', 'saffron'):
                    assert len(p.hand) == old_hand + 1, (p.idx, name)
                if code == 'healingField':
                    assert p.active.damage == old_damage - 20
                if code == 'celadon':
                    assert not p.active.conditions() and len(p.active.energy) == old_energy - 1
                if code == 'saffron':
                    assert len(p.active.energy) == old_energy - 1
                if code == 'fuchsia':
                    assert p.active.name == 'Pikachu'
                assert not find(g, p, code), (p.idx, name)
            if code in ('luckyStadium', 'energyStadium', 'radioTower', 'healingField'):
                p = users[1]
                prior = await play(g, p, "The Rocket's Training Gym")
                assert stadium in users[0].discard and prior is g.stadium.card
                p.active.damage = 20
                p.discard.append(card('Fire Energy'))
                await play(g, p, name)
                assert find(g, p, code), ('new Stadium', owner, name)
        g = game()
        p, q = g.players[owner], g.players[1-owner]
        await start(g, p)
        for s in g.players:
            s.bench = [en.Mon(card('Pikachu'), 0) for _ in range(5)]
        await play(g, p, 'Narrow Gym')
        assert [len(s.bench) for s in g.players] == [4, 4]
        old = [g.retreat_cost(s, s.active) for s in g.players]
        await play(g, p, "The Rocket's Training Gym")
        assert [g.retreat_cost(s, s.active) for s in g.players] == [n+1 for n in old]
        await play(g, p, "Broken Ground Gym")
        assert [g.retreat_cost(s, s.active) for s in g.players] == [n+1 for n in old]
        g = game("Dark Raticate")
        p = g.players[owner]
        await start(g, p)
        old = [s.active.max_hp for s in g.players]
        await play(g, p, "Rocket's Hideout")
        assert [s.active.max_hp for s in g.players] == [n+20 for n in old]
    print('Shared Stadiums: both owners, both players, short decks, limits, replacement and global effects OK')

if __name__ == '__main__':
    asyncio.run(main())

