"""PC shop regressions: correct counter header and a visible Skip for box openings."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-shop-pc-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(ROOT / "game"))
    os.chdir(ROOT / "game")
    import pygame

    pygame.init()
    screen = pygame.display.set_mode((1024, 576))
    import achievements
    import booster_fx as fx
    import player
    import shop

    class Context(SimpleNamespace):
        pass

    def key(code):
        return pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="", scancode=0)

    def tap(pos):
        return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)

    for use_key, intro in [(True, True), (False, True), (True, False), (False, False)]:
        pd = player.PlayerData()
        pd.coins = 10000
        ic = Context(screen=screen, player_data=pd)
        saves = []
        earned = []
        with patch.object(shop.map_helpers, "autosave", lambda ic: saves.append(ic.player_data.to_json())), \
             patch.object(achievements, "earn", side_effect=lambda i: earned.append(i)), \
             patch.object(achievements, "flush"):
            s = shop.Shop(ic, "Test Clerk", counter_label="CLUB COUNTER")
            paint = shop.U.text
            with patch.object(shop.U, "text", wraps=paint) as labels:
                s.draw_header(s.canvas)
                assert "CLUB COUNTER" in [c.args[1] for c in labels.call_args_list]
                labels.reset_mock()
                shop.Shop(ic).draw_header(s.canvas)
                assert "AIRPORT COUNTER" in [c.args[1] for c in labels.call_args_list]

            s.render([key(pygame.K_z)])  # Base Set -> items
            s.render([key(pygame.K_DOWN)])
            s.render([key(pygame.K_z)])  # box -> confirmation
            assert s.confirm_what == "box"
            cost = s.price("box")
            s.render([key(pygame.K_z)])  # buy it -> box intro
            assert s.mode == "opening" and s.opening.intro
            assert pd.coins == 10000 - cost
            assert sum(pd.card_pool.values()) == shop.D.BOX_PACKS * 9
            assert saves
            if not intro:
                s.render([key(pygame.K_z)])
                assert not s.opening.intro
            button = fx.box_skip_rect(screen.get_height(), s.canvas.get_width())
            layer, _ = (s.opening.viewport if intro else s.opening.opening.viewport).layer()
            assert tuple(layer.get_at(button.topleft))[:3] == fx.B.GOLD
            s.render([key(pygame.K_RETURN) if use_key else tap(button.center)])
            assert s.mode == "items"
            assert 22 in earned
            restored = player.PlayerData()
            restored.load_json(saves[-1])
            assert restored.card_pool == pd.card_pool and restored.coins == pd.coins
    pygame.quit()
print("PASS: airport/lobby header, visible box Skip, Enter and mouse, intro and packs, purchases preserved")

