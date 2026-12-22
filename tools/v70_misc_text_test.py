import os, sys, time, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='tcg3-misc-v70-') as profile:
    os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',ANDROID_PRIVATE=profile)
    sys.path.insert(0,str(root/'game')); os.chdir(root/'game')
    import pygame
    pygame.init()
    pygame.display.set_mode((640,576))
    import display,pixel_font,player,title_screen,start_menu,achievement_ui,achievements,pause_art
    for shape,view in [((1920,1080),0),((1080,2400),1),((1080,1080),0)]:
        window=pygame.display.set_mode(shape)
        screen=pygame.Surface((640,576)).convert()
        display._state.update(window=window,surface=screen)
        display.ANDROID=True; display.VIEW=view; display.relayout()
        pd=player.PlayerData(); pd.coins=12345
        title=title_screen.Context(screen,lambda *a:None)
        menu=start_menu.Context(screen,lambda *a:None,title,pd,True)
        menu.t0=time.time()-1
        menu.infos=[dict(name='Alexandra',difficulty='veryhard',medals=16,cards=521,when='12/22',crown=True,cleared=True),None,None,None]
        menu.purpose='continue'
        ledger=achievement_ui.Ledger(pd)
        shots=root/'tools'/'shots'/'v70_misc'
        shots.mkdir(parents=True,exist_ok=True)
        for val in (0,1):
            pixel_font.set_size(val)
            for mode in ('menu','slots','slotmenu','confirm','difficulty','hero'):
                menu.mode=mode
                menu.draw()
                assert len(menu._large_labels)>0 if val else len(menu._large_labels)==0, (shape,val,mode)
                if val:
                    pygame.image.save(menu._menu_surface if menu._menu_width!=160 else screen, shots/f'{mode}-{shape[0]}-{shape[1]}.png')
            ledger.draw(screen)
            for i,a in enumerate(ledger.rows):
                ledger.detail=True; ledger.index=i; ledger.draw(screen)
                for words,x,y,col,w,h in ledger._detail_labels:
                    assert w>0 and h>0
            print('PASS',shape,'large' if val else 'normal','start/save/detail modes,',len(ledger.rows),'trophy records',flush=True)
            if val:
                ledger.index=0; ledger.detail=False; ledger.draw(screen)
                pygame.image.save(ledger.frame,shots/f'trophies-{shape[0]}-{shape[1]}.png')
                ledger.detail=True; ledger.draw(screen)
                pygame.image.save(ledger.frame,shots/f'trophy-{shape[0]}-{shape[1]}.png')
