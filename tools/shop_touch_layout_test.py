"""The purchase flow must not reflow the canvas under a touch control."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-touch-shop-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0,str(ROOT/"game"))
    os.chdir(ROOT/"game")
    import pygame
    pygame.init()
    pygame.display.set_mode((640,576))
    import controls, display, player, shop
    display.ANDROID=True
    controls.set_mode(0)
    controls.install()

    def frame(s, events=()):
        s.render(display.handle(controls.handle(list(events))))
        display.set_canvas(display.take_canvas_request())

    def button(s,name):
        ww,wh=display.window_size()
        r=controls.layout()["pad" if name=="down" else name][1]
        pos=r.center if name!="down" else (r.centerx,r.centery+r.height//3)
        down=pygame.event.Event(pygame.FINGERDOWN,x=pos[0]/ww,y=pos[1]/wh,finger_id=1,touch_id=0)
        up=pygame.event.Event(pygame.FINGERUP,x=pos[0]/ww,y=pos[1]/wh,finger_id=1,touch_id=0)
        tap=pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=pos,button=1,touch=True)
        frame(s,[down,tap])
        assert display.picture_rect()==baseline and display._state["canvas"] is s.canvas, (name,s.mode,display.picture_rect(),baseline)
        frame(s,[up])
        assert display.picture_rect()==baseline and display._state["canvas"] is s.canvas, (name,s.mode)

    for orient, size, aspect in (
        (True,(1080,2400),2), (True,(1080,2400),1), (True,(1080,2400),0),
        (False,(2400,1080),2), (False,(2400,1080),1), (False,(2400,1080),0),
        (False,(1200,900),0),
    ):
        win=pygame.display.set_mode(size)
        screen=pygame.Surface((640,576)).convert()
        display._state.update(window=win,surface=screen)
        display.VIEW=int(orient)
        display.set_screen_mode(aspect)
        display.relayout()
        for product in ("pack","box"):
            pd=player.PlayerData()
            pd.coins=100000
            s=shop.Shop(SimpleNamespace(screen=screen,player_data=pd))
            frame(s)
            baseline=display.picture_rect().copy()
            button(s,"affirm")  # select Base Set
            if product=="box":
                button(s,"down")
            button(s,"affirm")  # confirm menu
            assert s.confirm_what==product,(s.confirm_what,product)
            with patch.object(shop.map_helpers,"autosave",lambda ic: None):
                button(s,"affirm")  # buy + enter pack or box
            assert s.mode=="opening"
            if product=="box":
                button(s,"affirm")  # enter first pack
                button(s,"start")   # skip the rest
                assert s.mode=="items"
            assert sum(pd.card_pool.values())==9*(shop.D.BOX_PACKS if product=="box" else 1)
        print("OK",orient,size,aspect)
    pygame.quit()

