"""Headless regression for self-targeted animations and starting rewards."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / 'game')
sys.path.insert(0, os.getcwd())
os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='TCG3-starting-support-') as profile:
    os.environ['ANDROID_PRIVATE'] = profile
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((640, 576))
    import attack_fx as AFX
    import duel
    import difficulty
    import economy
    import overworld
    import player
    import tcg_decks
    from tcg.ai import AIController
    from tcg.cards import CARDS, BY_NAME, deck_list
    from tcg.engine import Game, Mon, make_card

    async def check():
        bill = BY_NAME['Bill']
        for level in difficulty.ORDER:
            pd = player.PlayerData(event_flags={'difficulty': level})
            assert economy.starting_coins(pd) == 1000
            original_rates = {"easy": (210, 150), "normal": (155, 120), "hard": (135, 100),
                              "veryhard": (160, 130), "imakooky": (150, 120)}
            def expected(role, rematch):
                i = int(rematch)
                base = original_rates[level][i]
                factor = economy.DUELLIST_MULTIPLIER[role][i]
                old = (base * factor + 50) // 100
                return (old * 120 + 50) // 100 if level in ('veryhard', 'imakooky') else old
            for role in economy.DUELLIST_MULTIPLIER:
                for rematch in (False, True):
                    assert economy.victory(role, rematch, pd) == expected(role, rematch)
            for cup, (roles, packs) in economy.TOURNAMENTS.items():
                for first in (False, True):
                    assert economy.tournament(cup, first, pd) == (sum(expected(r, not first) for r in roles), packs if first else 0)
            for kind in tcg_decks.STARTERS:
                _, spec = tcg_decks.starter_deck(kind, level)
                deck = deck_list(spec)
                original = dict(deck)
                pool = tcg_decks.starter_collection(deck, level)
                assert sum(deck.values()) == 60 and deck == original
                assert pool.get(bill, 0) == deck.get(bill, 0) + (2 if level in ('veryhard', 'imakooky') else 0)
            context = overworld.Context(screen, SimpleNamespace(game_phase='overworld'), fresh=True, difficulty=level)
            assert context.player_data.coins == 1000
        saved = player.PlayerData()
        saved.coins = 314
        saved.event_flags['opening_cutscene'] = True
        text = saved.to_json()
        player.read_save = lambda *args, **kwargs: text
        assert overworld.Context(screen, SimpleNamespace(game_phase='overworld')).player_data.coins == 314

        categorized = {}
        for c in CARDS.values():
            for atk in c.attacks or []:
                categorized[(c.name, atk.name)] = AFX.support_kind(atk)
        for names, verdict in [
            (('Recover', 'Nap Time', 'Healing Light', 'Sweet Scent', 'Milk Drink'), 'heal'),
            (('Harden', 'Deflector', 'Pulse Guard'), 'guard'),
            (('Recharge',), 'charge'),
            (('Call for Family', 'Helping Hand'), 'setup'),
            (('Life Drain', 'Sleep Powder', 'Sacred Fire', 'Psychic', 'Comet Punch', 'Metronome'), None),
        ]:
            for name in names:
                choices = [v for (c, n), v in categorized.items() if n == name]
                assert choices and all(v == verdict for v in choices), (name, choices)
        ctx = duel.Context(screen, SimpleNamespace(game_phase='duel'))
        canv = pygame.Surface((400, 320), pygame.SRCALPHA)
        rect = pygame.Rect(152, 97, 96, 126)
        for k in AFX.SUPPORT_COLORS:
            canv.fill((0, 0, 0, 0))
            AFX.draw_support(canv, rect, k, 0.4)
            bounds = canv.get_bounding_rect()
            assert bounds and (k == "draw" or bounds.collidepoint(rect.center))
            assert rect.inflate(112, 112).contains(bounds), (k, bounds)
        events = []
        async def banner(title, duration):
            assert not ctx.hero and ctx.fx is None
            events.append((title, ctx.support_fx['mon'], ctx.support_fx['kind']))
        ctx.show_banner = banner
        for attacker in (0, 1):
            g = Game([{}, {}], [AIController(2), AIController(2)], {'on_attack': ctx.on_attack})
            p, enemy = g.players[attacker], g.players[1-attacker]
            p.active = Mon(make_card(BY_NAME['Starmie']), 0)
            enemy.active = Mon(make_card(BY_NAME['Pikachu']), 0)
            p.active.damage = 30
            p.active.energy = [make_card(BY_NAME['Water Energy']) for _ in range(2)]
            enemy.active.damage = 10
            g.turn = 6
            g.current = p
            i = next(i for i, atk in enumerate(g.attacks_of(p.active)) if atk.name == 'Recover')
            await g.attack(p, i)
            assert not p.active.damage and enemy.active.damage == 10
            assert len(p.active.energy) == 1
            assert events[-1][1:] == (p.active.id, 'heal') and ctx.support_fx is None
        print('Verified: 5 difficulties, 15 starters, old save, 7 support cases, Recover from both sides.')

    asyncio.run(check())
