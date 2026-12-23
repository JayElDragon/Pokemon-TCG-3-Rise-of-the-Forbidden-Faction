"""Neo Airport shop integration: real overworld input, dialogue and transaction."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-neo-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(root / "game"))
    os.chdir(root / "game")
    import pygame

    pygame.init()
    screen = pygame.display.set_mode((1024, 576))
    import mapinfo
    import overworld
    import player
    import shop
    import tcg_decks as D
    import ui

    ui.TEXT_CPS = 0
    island_medals = {leader: 1 for _, leader in D.CLUBS.values()}
    neo_leaders = [leader for _, leader in D.NEO_CLUBS.values()]

    for count, difficulty in ((0, "normal"), (2, "veryhard"), (8, "imakooky")):
        pd = player.PlayerData(current_map_class=mapinfo.AirportNeo)
        pd.x, pd.y, pd.facing = 1 * 64, 6 * 64, "right"
        pd.event_flags.update(opening_cutscene=True, coins_x10=True, midpoint=True, neo_arrived=True, greeter_gift=True, difficulty=difficulty)
        pd.beaten.update(island_medals)
        pd.beaten.update((leader, 1) for leader in neo_leaders[:count])
        pd.coins = 10000
        player.write_save(pd)
        world = overworld.Context(screen, SimpleNamespace(game_phase="overworld"))
        pd = world.player_data

        def press(k):
            event = pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)
            world.update([event], elapsed_ms=17)
            for _ in range(4):
                world.update([], elapsed_ms=17)

        class Held:
            def __init__(self, k):
                self.k = k

            def __getitem__(self, k):
                return k == self.k

        def walk(k, target):
            with patch.object(pygame.key, "get_pressed", return_value=Held(k)):
                for _ in range(200):
                    if world.player_character.rect.topleft == target:
                        return
                    world.update([], elapsed_ms=17)
            raise AssertionError((world.player_character.rect.topleft, target))

        walk(pygame.K_RIGHT, (4 * 64, 6 * 64))
        walk(pygame.K_UP, (4 * 64, 5 * 64))

        overlay = []
        make_shop = shop.Shop

        def capture(*args, **kwargs):
            result = make_shop(*args, **kwargs)
            overlay.append(result)
            return result

        with patch.object(shop, "Shop", capture):
            for _ in range(40):
                if overlay:
                    break
                press(pygame.K_z)
        assert overlay and pd.event_flags.get("met_polly"), "counter did not open"
        s = overlay[0]
        assert s.counter_label == "NEO AIRPORT COUNTER"
        assert s.clerk_name == "Polly"
        baseline = make_shop(world.inner_context)
        assert [(x.value, x.enabled) for x in s.sets.entries] == [
            (x.value, x.enabled) for x in baseline.sets.entries]
        if count == 0:
            for _ in range(list(shop.SHOP_SETS).index("neo1")):
                press(pygame.K_DOWN)
            assert s.set_id == "neo1"
            press(pygame.K_z)
            assert s.mode == "sets" and pd.coins == 10000
        else:
            target = "neo1" if count == 2 else "neo4"
            for _ in range(list(shop.SHOP_SETS).index(target)):
                press(pygame.K_DOWN)
            assert s.set_id == target
        if count == 0:
            for _ in range(list(shop.SHOP_SETS).index("neo1")):
                press(pygame.K_UP)
        cost = s.price("pack")
        assert cost == D.pack_price(s.set_id, pd)
        assert D.shop_discount("base1", pd)
        old = sum(pd.card_pool.values())
        if os.environ.get("NEO_QA_SHOT") and count == 2:
            pygame.image.save(screen, os.environ["NEO_QA_SHOT"])
        press(pygame.K_z)
        assert s.mode == "items"
        press(pygame.K_z)
        assert s.mode == "confirm"
        press(pygame.K_z)
        assert s.mode == "opening"
        assert pd.coins == 10000 - cost and sum(pd.card_pool.values()) == old + 9
        restored = player.PlayerData()
        restored.load_json(player.read_save())
        assert restored.coins == pd.coins and restored.card_pool == pd.card_pool
        print("PASS", count, difficulty, s.set_id, cost)
    pygame.quit()


