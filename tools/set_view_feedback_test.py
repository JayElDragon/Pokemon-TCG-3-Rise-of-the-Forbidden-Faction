"""Shop set catalog: real Shop.render input (mouse and mapped keys), no purchases/saves."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-set-catalog-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(ROOT / "game"))
    os.chdir(ROOT / "game")
    import pygame
    pygame.init()
    window = pygame.display.set_mode((1024, 576))
    import display, key_mappings as K, player, shop
    from tcg.cards import CARDS
    from tcg_decks import SET_NAMES, PACK_SLOTS

    picture = pygame.Surface((640, 576)).convert()
    display._state.update(window=window, surface=picture)
    display.relayout()
    pd = player.PlayerData()
    pd.coins = 0  # browsing must never require coins
    sh = shop.Shop(SimpleNamespace(screen=picture, player_data=pd))

    def render(events=()):
        sh.render(list(events))
        display.set_canvas(display.take_canvas_request())

    def key(name):
        render([pygame.event.Event(pygame.KEYDOWN, key=K.BUTTONS[name][0])])

    def tap(r):
        render([pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=r.center, button=1, touch=True)])

    def menu_row(m, value):
        return next(r for i, r in m.rows if m.entries[i].value == value)

    render()
    key("affirm")
    assert sh.mode == "items"
    tap(menu_row(sh.items, "catalog"))
    assert sh.mode == "items"
    tap(menu_row(sh.items, "catalog"))
    assert sh.mode == "catalog" and sh.catalog.sid == "base1"
    c = sh.catalog
    assert c.current and len(c.pack_ids) > 0
    before = (pd.coins, dict(pd.card_pool), dict(pd.event_flags))
    assert c.current in c.pack_ids
    with patch.object(shop.D, "set_booster", side_effect=AssertionError("catalog drew a booster")):
        key("right")
        assert c.index == c.VISIBLE
        key("down")
        assert c.index == c.VISIBLE + 1
        tap(c.PREV)
        assert c.index == 1
        tap(c.FILTER)
        assert c.all_cards and len(c.ids) > len(c.pack_ids)
        k = next(k for k in c.all_ids if k not in c.pack_ids)
        c.move(c.ids.index(k))
        render()
        assert c.current == k and pd.card_pool.get(k, 0) == 0
        tap(c.READ)
        assert c.detail is not None and not c.detail.available_power()
        key("down")
        key("cancel")
        assert c.detail is None
        key("select")
        assert not c.all_cards and c.current in c.pack_ids
        tap(c.NEXT)
        render()
        shots = ROOT / "tools" / "shots" / "set_catalog"
        shots.mkdir(parents=True, exist_ok=True)
        pygame.image.save(sh.canvas, shots / "pack_cards.png")
        key("affirm")
        assert c.detail is not None
        pygame.image.save(sh.canvas, shots / "read_card.png")
        key("cancel")
        tap(c.BACK)
        assert sh.mode == "items" and sh.items.current.value == "catalog"
        assert before == (pd.coins, dict(pd.card_pool), dict(pd.event_flags))
    key("cancel")
    assert sh.mode == "sets"
    locked = next((i for i, e in enumerate(sh.sets.entries) if not shop.D.set_open(e.value, pd.beaten)), None)
    assert locked is not None
    sh.sets.index = locked
    render()
    key("affirm")
    assert sh.mode == "sets" and sh.catalog is None

    # All 13 catalogs agree with the exact current pack generator restrictions.
    for unlimited in (0, 1, 2):
        with patch.object(shop.D, "unlimited", lambda: unlimited):
            for sid in SET_NAMES:
                c = shop.SetCatalog(pd, sid)
                actual = set(c.pack_ids)
                expected = {k for k, card in CARDS.items() if card.set == sid
                            and shop.D.in_boosters(card)
                            and shop.D.playable(card)
                            and not (card.kind == "energy" and not card.special)}
                assert actual == expected and set(c.all_ids) >= actual
                assert c.current in expected and len(c.all_ids) == len(set(c.all_ids))
                for i in range(12):
                    assert set(shop.D.set_booster(sid)) <= actual
    print("PASS: 39 catalogs across Unlimited settings, 468 generated boosters, touch/key browsing, read-only details, lock, no balance/inventory/event mutation.")
    pygame.quit()
