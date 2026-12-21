"""PC regressions for viewing both discard piles and naming attack-block effects."""
import asyncio
from collections import defaultdict, deque
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
profile = tempfile.TemporaryDirectory(prefix="tcg3-discard-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile.name)
sys.path.insert(0, str(ROOT / "game"))
os.chdir(ROOT / "game")
import pygame

pygame.init()
screen = pygame.display.set_mode((1024, 576))
import board_gbc as B
import display
import duel
import tcg_decks as decks
from tcg import engine, text as T
from tcg.cards import BY_NAME, CARDS


def make(name):
    return engine.make_card(BY_NAME[name])


def down(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


KEYS = dict(up=pygame.K_UP, down=pygame.K_DOWN, left=pygame.K_LEFT, right=pygame.K_RIGHT)


def route(ctx, start, target):
    """Compute a keyboard route through the actual spatial cursor graph."""
    todo, tried = deque([(start, [])]), {start}
    while todo:
        at, seq = todo.popleft()
        if at == target:
            return seq
        for step, key in KEYS.items():
            ctx.cursor = at
            ctx.nav(step)
            if ctx.cursor not in tried:
                tried.add(ctx.cursor)
                todo.append((ctx.cursor, seq + [key]))
    raise AssertionError((start, target, tried))


async def board():
    with patch.object(pygame.key, "get_pressed", lambda: defaultdict(bool)):
        for portrait, mode in [(False, 2), (True, 2), (True, 1)]:
            display.ANDROID, display.VIEW = portrait, int(portrait)
            display.set_screen_mode(mode)
            ph = SimpleNamespace(duel={"opponent_name": "Rolando", "player_deck": decks.STARTERS["fire"][1],
                                      "opponent_deck": decks.RIVAL_DECKS[0][1]})
            ctx = duel.Context(screen, ph)
            ctx.start()
            ctx.task.cancel()
            ctx.intro = None
            g = ctx.game
            me, op = g.players
            g.turn, g.current, g.phase = 6, me, "main"
            me.active, op.active = [engine.Mon(make(n), 1) for n in ("Charizard", "Pikachu")]
            me.bench = [engine.Mon(make(n), 1) for n in ("Squirtle", "Charmander", "Growlithe", "Clefairy", "Rattata")]
            op.bench = [engine.Mon(make(n), 1) for n in ("Bulbasaur", "Doduo", "Jigglypuff", "Ponyta", "Mewtwo")]
            me.hand = [make(n) for n in ("Bill", "Fire Energy", "Water Energy", "Charmeleon", "Potion")]
            me.discard = [make("Bill"), make("Water Energy"), make("Potion")]
            op.discard = [make("Fire Energy"), make("Potion"), make("Bill")]
            ctx.mode, ctx.req = "turn", {"actions": g.legal_actions(me)}
            start = ("mon", me.active.id)
            for side, confirm in [(0, pygame.K_z), (1, pygame.K_TAB)]:
                target = ("discard", side)
                seq = route(ctx, start, target)
                ctx.cursor = start
                for key in seq:
                    ctx.update([down(key)])
                assert ctx.cursor == target
                ctx.update([down(confirm)])
                kind, menu, _ = ctx.top()
                assert kind == "discard" and len(menu.entries) == 3
                expected = g.players[side].discard[-2]
                ctx.update([down(pygame.K_DOWN)])
                assert menu.current.card is expected
                ctx.update([down(pygame.K_SPACE)])
                assert ctx.top()[0] == "zoom" and ctx.top()[1].cards[0][0] is expected
                ctx.update([down(pygame.K_x)])
                ctx.update([down(pygame.K_x)])
                assert not ctx.top()
                r = ctx.layout.YOU_PILES if side == 0 else ctx.layout.OPP_PILES
                for y in (r.y + 3, r.bottom - 3):
                    ctx.update([click(B.P(ctx.discard_slot(side).centerx, y))])
                    assert ctx.cursor == target and ctx.top()[1].entries[0].card is g.players[side].discard[-1]
                    ctx.update([down(pygame.K_x)])
            op.discard.clear()
            ctx.update([click(B.R(ctx.discard_slot(1)).center)])
            assert ctx.top()[1].entries[0].label == "(empty)"
            await asyncio.sleep(0)
            print("PASS discard", portrait, mode, ctx.canvas.get_size())


async def attacks():
    hooks, logs = [], []
    async def coin(heads, why, params, *_):
        hooks.append((heads, why, dict(params)))
    def log(key, params=None, *_):
        logs.append((key, dict(params or {})))
    variants = [(c, a) for c in CARDS.values() for a in (c.attacks or [])
                if (c.name == "Magmar" and a.name.lower() == "smokescreen")
                or (a.name.lower().replace("-", "") == "sandattack"
                    and a.effect and a.effect.get("sandAttack"))]
    assert any(c.name == "Magmar" for c, _ in variants), variants
    for printed, attack in variants:
        g = engine.Game([decks.STARTERS["fire"][1]] * 2, [None, None], {"on_coin": coin})
        g.log = log
        p, o = g.players
        p.active = engine.Mon(engine.make_card(printed.id), 1)
        o.active = engine.Mon(make("Snorlax"), 1)
        g.turn, g.phase, g.current = 6, "main", p
        await g.resolve_attack(p, next(a for a in g.attacks_of(p.active) if a.name == attack.name))
        assert o.active.effects.sandAttack.cause == attack.name, (printed.id, attack.name)
        g.turn, g.current = 7, o
        for heads in [False, True]:
            hooks.clear()
            logs.clear()
            damage = p.active.damage
            with patch.object(engine, "coin", lambda: heads):
                await g.resolve_attack(o, g.attacks_of(o.active)[0])
            assert hooks[0][0:2] == (heads, "sand") and hooks[0][2]["atk"] == attack.name, hooks
            if heads:
                assert all(key != "log.sandMiss" for key, _ in logs)
            else:
                msg = next(T.t(key, params) for key, params in logs if key == "log.sandMiss")
                assert attack.name in msg and p.active.damage == damage, msg
                if printed.name == "Magmar":
                    assert "sand-attack" not in msg.lower(), msg
    print("PASS named attack coin and miss log:", [(c.id, a.name) for c, a in variants])


async def main():
    await board()
    await attacks()

asyncio.run(main())

