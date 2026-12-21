"""Regression: only the first obtained copy gets NEW in pack and box reveals."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-pack-new-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(ROOT / "game"))
    os.chdir(ROOT / "game")

    import pygame

    pygame.init()
    screen = pygame.display.set_mode((1024, 576))
    import booster_fx as fx
    import player
    from tcg.cards import CARDS, JAY_GIFTS
    from tcg_decks import BOX_PACKS

    owned, new, later = [cid for cid in CARDS if cid.startswith("base1-")][:3]
    gift = next(iter(JAY_GIFTS))
    pd = player.PlayerData()
    pd.add_cards([owned])
    pd.card_pool[later] = 0
    ic = SimpleNamespace(screen=screen, player_data=pd)
    packs = [[owned, new, new] + [owned] * 6, [new, later, later] + [owned] * 6]
    packs += [[owned] * 7 + [new, later] for _ in range(BOX_PACKS - 2)]
    opening = fx.open_packs(ic, packs)
    assert sum(pd.card_pool.values()) == 1 + 9 * BOX_PACKS
    layout = []
    for i in range(BOX_PACKS):
        opening.start_pack(i)
        layout.append([opening.cards[k] for k in sorted(opening.new_slots)])
    assert layout == [[new], [later]] + [[] for _ in range(BOX_PACKS - 2)], layout
    opening.start_pack(0)
    assert [opening.cards[k] for k in opening.new_slots] == [new]  # Box intro restarts pack 0

    def rendered_tag(k, label):
        class Font:
            def __init__(self, real):
                self.real = real
            def size(self, *args):
                return self.real.size(*args)
            def render(self, text, *args):
                if text == label:
                    calls.append(text)
                return self.real.render(text, *args)
        calls = []
        cid = opening.cards[k]
        if label == "NEW":
            with patch.object(fx.U, "F24", Font(fx.U.F24)):
                opening.draw_thumb(screen, cid, CARDS[cid], 348, 52, 1.0, 0, k, False)
        else:
            opening.sel = k
            with patch.object(fx.B, "FONT", Font(fx.B.FONT)):
                opening.draw_browse(screen, opening.times()[2] + 220)
        return bool(calls)

    for k in range(len(opening.cards)):
        assert rendered_tag(k, "NEW") == (k in opening.new_slots)
        assert rendered_tag(k, "NEW!") == (k in opening.new_slots)

    restored = player.PlayerData()
    restored.load_json(pd.to_json())
    ic.player_data = restored
    assert not fx.open_packs(ic, [[owned, new, later]]).new_slots
    assert not fx.reward_opening(ic, [[gift]], count_as_pack=False)().new_slots
    assert gift not in restored.card_pool
    pygame.quit()
print("PASS: first copy only, 36 packs, thumbnail + preview, saved collection and protected gift")

