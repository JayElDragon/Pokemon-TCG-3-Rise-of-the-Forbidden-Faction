"""Exercise local guard and draw animations through the duel's real attack hook."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / "game")
sys.path.insert(0, os.getcwd())
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")

with tempfile.TemporaryDirectory(prefix="tcg3-support-fx-") as profile:
    os.environ["ANDROID_PRIVATE"] = profile
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((640, 576))
    import attack_fx
    import duel
    from tcg import engine
    from tcg.ai import AIController
    from tcg.cards import BY_NAME, CARDS

    async def check():
        ctx = duel.Context(screen, SimpleNamespace(game_phase="duel"))
        visuals, coins = [], []

        async def banner(title, duration):
            assert ctx.fx is None and ctx.hero is None
            assert ctx.support_fx is not None and duration > 0
            visuals.append((title, ctx.support_fx["mon"], ctx.support_fx["kind"]))

        async def on_coin(result, why, *_):
            coins.append((result, why))

        ctx.show_banner = banner
        printouts = [(c, a) for c in CARDS.values() for a in (c.attacks or [])
                     if (c.name in {"Squirtle", "Wartortle"} and a.name == "Withdraw")
                     or (c.name == "Kangaskhan" and a.name == "Fetch")]
        assert {c.name for c, _ in printouts} == {"Squirtle", "Wartortle", "Kangaskhan"}
        assert any(c.set == "base4" for c, _ in printouts)
        with patch.object(duel, "SPEED", 1), \
             patch.object(attack_fx.AttackFX, "for_attack", side_effect=AssertionError("enemy impact FX")), \
             patch.object(duel.audio, "sfx", wraps=duel.audio.sfx) as sfx:
            for c, a in printouts:
                for side in (0, 1):
                    for heads in ((False, True) if a.name == "Withdraw" else (False,)):
                        game = engine.Game([{}, {}], [AIController(2), AIController(2)],
                                           {"on_attack": ctx.on_attack, "on_coin": on_coin})
                        p, other = game.players[side], game.players[1 - side]
                        game.current, game.turn = p, 6
                        p.active = engine.Mon(engine.make_card(c.id), 0)
                        p.active.energy = [engine.make_card(BY_NAME["Water Energy"]) for _ in a.cost]
                        other.active = engine.Mon(engine.make_card(BY_NAME["Pikachu"]), 0)
                        other.active.damage = 10
                        givencard = engine.make_card(BY_NAME["Bill"])
                        p.deck = [givencard]
                        coins.clear()
                        i = next(i for i, atk in enumerate(game.attacks_of(p.active)) if atk.name == a.name)
                        with patch.object(engine, "coin", return_value=heads):
                            await game.attack(p, i)
                        assert visuals[-1][1:] == (p.active.id, "guard" if a.name == "Withdraw" else "draw")
                        assert a.name in visuals[-1][0]
                        assert ctx.support_fx is None and other.active.damage == 10
                        assert not other.active.effects.shield
                        if a.name == "Withdraw":
                            assert bool(p.active.effects.shield) == heads
                            assert coins == [(heads, "attack")]
                            assert p.deck == [givencard] and not p.hand
                        else:
                            assert not coins and not p.deck and p.hand == [givencard]
            assert not any(c.args[0] == "attack" or c.args[0].startswith("hit_") for c in sfx.call_args_list)
        for name in ("Bite", "Comet Punch", "Sleep Powder"):
            assert any(attack_fx.support_kind(a) is None for c in CARDS.values()
                       for a in (c.attacks or []) if a.name == name), name
        target = pygame.Rect(270, 50, 96, 120)
        caster = pygame.Rect(270, 300, 96, 120)
        for kind in ("guard", "draw"):
            surf = pygame.Surface((640, 576), pygame.SRCALPHA)
            attack_fx.draw_support(surf, caster, kind, 0.4)
            bounds = surf.get_bounding_rect()
            assert bounds and caster.inflate(112, 112).contains(bounds)
            assert not bounds.colliderect(target)
        print("PASS: %d published prints, both sides, Withdraw heads/tails, Fetch draw, no enemy impact."
              % len(printouts))

    asyncio.run(check())

