"""Regression for evolving from the selected printing rather than the first same-name card."""
import asyncio
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "game"))
os.chdir(ROOT / "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from tcg.cards import CARDS
from tcg.engine import Game, Mon, make_card
from tcg import extra_neo as XN
import pygame
pygame.font.init()
from duel import Context, plays


def board(parent, hand, turn=4, played_turn=1):
    g = Game([{}, {}], [None, None])
    p, o = g.players
    g.turn, g.current, g.phase = turn, p, "turn"
    p.active, o.active = Mon(make_card("base1-44"), 0), Mon(make_card("base1-44"), 0)
    m = Mon(make_card(parent), played_turn)
    p.bench = [m]
    p.hand = [make_card(cid) for cid in hand]
    return g, p, m


def evolutions(g, p, m):
    return [a for a in g.legal_actions(p) if a.kind == "evolve" and a.target is m]


async def original_report():
    first, second, promo = "base1-15", "base4-18", "basep-13"
    assert CARDS[first].name == CARDS[second].name == "Venusaur"
    for hand in ([first, second], [second, first], [first, second, promo]):
        for cid in hand:
            g, p, m = board("base1-30", hand)
            selected = next(c for c in p.hand if c.id == cid)
            assert {a.card.id for a in evolutions(g, p, m)} == set(hand), (
                "Evolution choices missing", hand, [a.card.id for a in evolutions(g, p, m)])
            ctx = Context.__new__(Context)
            ctx.game = g
            ctx.req = {"actions": g.legal_actions(p)}
            ctx.aim = None
            executed = []
            ctx.answer = executed.append
            with patch("duel.audio.sfx"):
                ctx.play_card(selected)
                assert ctx.aim is not None and ctx.aim["acts"][m.id].card is selected
                ctx.handle_turn(["affirm"], [])
            assert len(executed) == 1
            await g.perform(p, executed[0])
            assert m.stack[-1] is selected and selected not in p.hand
            assert {c.id for c in p.hand} == set(hand) - {cid}
            assert not evolutions(g, p, m)


async def regression():
    await original_report()
    a, b = "base1-15", "base4-18"
    for turn, played_turn in [(2, 1), (4, 4)]:
        g, p, m = board("base1-30", [a, b], turn, played_turn)
        assert not evolutions(g, p, m)
    g, p, m = board("base1-30", [a, b])
    m.effects.noEvolve = True
    assert not evolutions(g, p, m)
    g, p, m = board("base1-44", [a, b])
    assert not evolutions(g, p, m), "Cannot skip Ivysaur"
    g, p, m = board("base1-30", [a, a, b])
    acts = evolutions(g, p, m)
    assert len(acts) == 2 and any(plays(x, p.hand[1]) for x in acts)
    cases = 0
    for parent in CARDS.values():
        if parent.kind != "pokemon":
            continue
        sample = Mon(make_card(parent.id), 1)
        groups = {}
        for child in CARDS.values():
            if child.kind != "pokemon":
                continue
            if ((child.stage or 0) > 0 and child.evolvesFrom == parent.name) or (
                child.stage == 0 and XN.baby_evolves(sample, child)
            ):
                groups.setdefault(child.name, []).append(child.id)
        for ids in groups.values():
            if len(ids) < 2:
                continue
            for hand in (ids, ids[::-1]):
                g, p, m = board(parent.id, hand)
                acts = evolutions(g, p, m)
                assert len(acts) == len(hand) and {a.card.id for a in acts} == set(hand), (parent.id, hand)
                for card in p.hand:
                    assert sum(plays(action, card) for action in acts) == 1
            cases += 1
    assert cases > 30
    print(f"PASS: Base Set/Base Set 2/Promo Venusaur, actual duel hand selection and evolution, turn and stage restrictions, exact duplicates, and {cases} catalog parent/printing groups in both hand orders")


if __name__ == "__main__":
    asyncio.run(regression())

