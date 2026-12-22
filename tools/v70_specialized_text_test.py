"""Actual specialized screens, both layouts and both text size choices."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
landscape = "--landscape" in sys.argv
large = "--normal" not in sys.argv
layout = "landscape" if landscape else "portrait"
with tempfile.TemporaryDirectory(prefix="tcg3-specialized-portrait-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(ROOT/"game"))
    os.chdir(ROOT/"game")
    import pygame
    pygame.init()
    window = pygame.display.set_mode((1920,1080) if landscape else (1080,2400))
    import display, shop, album, deck_editor, deck_slots, player, tcg_decks, pixel_font, tcg_ui as U
    pixel_font.set_bold(True)
    pixel_font.set_size(int(large))
    assert U.F32.point_size == (36 if large else 32)
    from tcg.cards import CARDS, deck_list
    picture = pygame.Surface((640,576)).convert()
    display._state.update(window=window, surface=picture)
    display.ANDROID=True
    display.VIEW=0 if landscape else 1
    display.relayout()
    pd = player.PlayerData()
    pd.deck=deck_list(tcg_decks.STARTERS["fire"][1])
    pd.decks=[dict(pd.deck), dict(pd.deck), {}, {}]
    pd.card_pool={k:max(4,n) for k,n in pd.deck.items()}
    pd.card_pool.update({k:4 for k,c in list(CARDS.items())[:160] if k not in pd.card_pool})
    pd.coins=10000
    shots=ROOT/"tools"/"shots"/("v70_specialized_" + layout + ("_large" if large else "_normal"))
    shots.mkdir(parents=True,exist_ok=True)
    def shot(name,s):
        display.set_canvas(s)
        expected=(1024,576) if landscape else (768,576)
        assert s.get_size()==expected,(name,s.get_size())
        rr=display.picture_rect()
        assert abs(rr.w/rr.h-expected[0]/expected[1])<0.01, (name,rr)
        pygame.image.save(s,shots/(name+".png"))
    sh=shop.Shop(SimpleNamespace(screen=picture,player_data=pd))
    sh.render([])
    shot("shop_sets",sh.canvas)
    sh.render([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_z)])
    assert sh.mode=="items"
    shot("shop_items",sh.canvas)
    sh.render([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_DOWN)]*2)
    sh.render([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_z)])
    assert sh.mode=="catalog"
    shot("catalog",sh.canvas)
    sh.catalog.open_detail()
    sh.draw()
    shot("catalog_detail",sh.canvas)
    sl=deck_slots.DeckSlots(pd)
    shot("deck_slots",sl.draw())
    sl.update(["affirm"],[])
    assert sl.menu
    shot("deck_options",sl.draw())
    sl.update(["cancel"],[])
    sl.open_themes(0)
    shot("deck_theme",sl.draw())
    sl.update(["cancel"],[])
    if not landscape:
        sl.update([], [sl.CARD_RECTS[1].center])
        assert sl.menu
    ed=deck_editor.DeckEditor(pd)
    shot("deck_editor",ed.draw())
    assert all(ed.MID.contains(ed.deck_rect(i)) for i in range(60))
    assert all(ed.RIGHT.contains(ed.buttons()[f"t{i}"]) for i in range(9))
    n=ed.total()
    if not landscape:
        ed.update([], [ed.buttons()["read"].center])
        assert ed.detail is not None
        shot("deck_read",ed.draw())
        ed.update(["cancel"],[])
        assert ed.detail is None and ed.total()==n
    ed.update(["up"],[])
    assert ed.win=="types"
    ed.update(["affirm"],[])
    assert ed.filter==1
    ed.update([], [ed.buttons()["f3"].center])
    assert ed.filter==3
    ed.update([], [ed.buttons()["search"].center])
    assert ed.typing
    ed.stop_typing()
    ab=album.Album(pd)
    shot("album_sets",ab.draw())
    ab.update(["affirm"],[])
    assert ab.win=="binder"
    pd.card_pool[ab.chosen()] = 1
    shot("album_binder",ab.draw())
    assert all(ab.BINDER.contains(ab.card_rect(i)) for i in range(ab.COLS*ab.ROWS))
    ab.update(["affirm"],[])
    assert ab.big
    shot("album_big",ab.draw())
    ab.update(["cancel"],[])
    assert not ab.big
    if not landscape:
        ab.update([], [ab.arrows()["setnext"].center])
        assert ab.top == len(ab.sets) - ab.visible_sets()
        ab.update([], [ab.arrows()["setprev"].center])
        assert ab.top == 0
    # Real PauseMenu entry point: START menu -> Deck -> slot options -> editor -> back -> Album.
    from pause_menu import PauseMenu
    pm = PauseMenu(picture,SimpleNamespace(player_data=pd))
    def key(b):
        pm.update([pygame.event.Event(pygame.KEYDOWN,key=b)])
        display.set_canvas(display.take_canvas_request())
    key(pygame.K_z)
    assert pm.mode=="decks" and pm.slots.compact == (not landscape)
    key(pygame.K_z)
    assert pm.slots.menu
    key(pygame.K_z)
    assert pm.mode=="deck" and pm.editor.compact == (not landscape)
    if not landscape:
        key(pygame.K_c)
        assert pm.editor.detail
        key(pygame.K_x)
    key(pygame.K_x)
    assert pm.mode=="decks"
    key(pygame.K_x)
    assert pm.mode=="main"
    key(pygame.K_DOWN)
    key(pygame.K_z)
    assert pm.mode=="album" and pm.album.compact == (not landscape)
    pygame.quit()
print("PASS: selected text size, shop, catalog and detail; deck slots/options/themes; deck editor keyboard/touch/search/read; album binder/full card.")



