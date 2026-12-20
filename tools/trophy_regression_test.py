"""Regression checks for trophies using an isolated, in-memory profile."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"
sys.path.insert(0, str(GAME))
os.chdir(GAME)
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")

with tempfile.TemporaryDirectory(prefix="TCG3-trophy-test-") as save_dir:
    os.environ["ANDROID_PRIVATE"] = save_dir
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((640, 576))
    import achievements
    import duel
    import ff_base
    import options
    import player
    import tcg_decks as D
    from tcg.cards import deck_list

    class Phase:
        def __init__(self, pd, place):
            self.achievement_pd = pd
            self.achievement_place = place

        def set_duel_data(self, **data):
            self.duel = data

        def set_game_phase(self, phase):
            self.game_phase = phase

    profile = {"earned": {}, "runs": {}}

    def has(n):
        return str(n) in profile["earned"]

    def campaign(name="Mark", level="normal", starter="fire"):
        profile["earned"].clear()
        profile["runs"].clear()
        pd = player.PlayerData()
        pd.player_name = name
        pd.event_flags["difficulty"] = level
        pd.deck = deck_list(D.starter_deck(starter, level)[1])
        achievements.start_campaign(pd)
        achievements.starter(pd)
        return pd

    async def no_animation(self):
        pass

    async def win(phase, evolved=False):
        context = duel.Context(screen, phase)
        context.start()
        await context.task
        context.game.winner = context.game.players[0]
        context.achievement_battle.evolved = evolved
        context.finish()
        assert phase.last_duel_result == "win"

    async def reflection(name, choice=None, evolved=False):
        pd = campaign(name)
        phase = Phase(pd, "FfMirrorRoom")
        ic = SimpleNamespace(player_data=pd, phase_handler=phase)
        captured = []
        with patch.object(ff_base, "player_portrait", return_value=None), \
             patch.object(ff_base.Gauntlet, "start", lambda self, *_: captured.append(self)):
            if choice is None:
                ff_base.mirror_duel(ic)
            else:
                ff_base.mirror_rematch(ic, None)
                g = captured[0]
                next(s for s in g.steps if s[0] == "choice")[3](g, choice)
        g = captured[0]
        g.enter(next(s for s in g.steps if s[0] == "duel"))
        assert phase.duel["achievement_encounter"] == "reflection"
        await win(phase, evolved=evolved)
        assert has(45) == (choice in (None, "mine"))
        assert has(88) == (not evolved)

    async def starter_wins(level, edited=False):
        pd = campaign(level=level)
        original = dict(pd.deck)
        assert D.forbidden_sit_out(pd.deck) != pd.deck
        if edited:
            # Even an edit invisible to the battle's legality filter must not count.
            pd.deck[D.BY_NAME["Professor Oak"]] -= 1
            pd.deck[D.BY_NAME["Fire Energy"]] += 1
            assert D.forbidden_sit_out(pd.deck) == D.forbidden_sit_out(original)
        phase = Phase(pd, "PokemonDomeInterior")
        for name in list(D.MASTERS) + [D.CHAMPION]:
            diff, deck = D.NPC_DECKS[name]
            phase.set_duel_data(player_deck=dict(pd.deck), opponent_deck=deck,
                                opponent_name=name, difficulty=diff, achievement_encounter="")
            await win(phase)
        assert has(66) == (not edited)
        assert has(93) == (not edited)
        assert bool(achievements.run(pd)["flags"].get("off_starter")) == edited

    def dome_return(legacy):
        pd = campaign()
        if legacy:
            pd.achievement_run = None
            pd.event_flags["champion"] = True
        def rounds(cards):
            return [{"deck": deck_list(cards), "given": 1, "deficit": 0, "difficulty": 1}] * 5
        first = {"Bulbasaur": 4, "Grass Energy": 56}
        second = {"Charmander": 4, "Fire Energy": 56}
        achievements.tournament(pd, "dome", rounds(first), True)
        assert not has(74)
        pd.event_flags["champion"] = True
        achievements.tournament(pd, "dome", rounds(first), True)
        assert not has(74)
        achievements.tournament(pd, "dome", rounds(second), True)
        assert has(74)

    async def main():
        for name in ("Mark", "Minty", "Jay"):
            await reflection(name)
        await reflection("Mira", "mine", evolved=True)
        await reflection("Mira", "grass")
        for level in ("easy", "normal"):
            await starter_wins(level)
        await starter_wins("normal", edited=True)
        dome_return(False)
        dome_return(True)

    with patch.object(achievements, "profile", return_value=profile), \
         patch.object(achievements, "flush"), \
         patch.object(options, "trophy_alerts_enabled", return_value=False), \
         patch.object(options, "unlimited_mode", return_value=0), \
         patch.object(duel.Context, "run_game", no_animation):
        asyncio.run(main())
    print("PASS: Reflection (including rematches), original Fire starters, and fresh/legacy Dome trophies.")
