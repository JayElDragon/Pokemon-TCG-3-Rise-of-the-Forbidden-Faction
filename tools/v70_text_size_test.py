"""Live Text Size option, real controller/touch, persistence, dialogue wrapping."""
import json, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
root=Path(__file__).resolve().parents[1]
profile=tempfile.TemporaryDirectory(prefix="tcg3-v70-text-")
os.environ.update(ANDROID_PRIVATE=profile.name,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
os.chdir(root/"game");sys.path.insert(0,str(root/"game"))
import pygame
pygame.init();pygame.display.set_mode((1920,1080))
import display, options, pixel_font, tcg_ui, ui, start_menu, title_screen, player, key_mappings as K
from pause_menu import PauseMenu
screen=display.init()
out=Path(os.environ.get("V70_TEXT_CAPTURE",profile.name))
out.mkdir(parents=True,exist_ok=True)
def key(action):return pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[action][0])
def save(name):display.present();pygame.image.save(display._state["window"],str(out/(name+".png")))
def tap(pos):return pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)
options.VALUES.update(options.DEFAULTS)
Path(options.OPTIONS_FILE).write_text(json.dumps({"bold_text":0,"wide16":1}))
options.load()
assert options.label("text_size")=="Normal" and pixel_font.SIZE==0 and not pixel_font.BOLD
options.VALUES.update(options.DEFAULTS);options.apply()
for orient,sz in ((False,(1920,1080)),(True,(1080,2400))):
    for mode in range(3):
        display._state["window"]=pygame.display.set_mode(sz);display._layout()
        options.VALUES.update(options.DEFAULTS);options.VALUES["screen"]=mode;options.apply()
        ph=SimpleNamespace(game_phase="start_menu",set_game_phase=lambda p:None)
        title=title_screen.Context(screen,ph)
        start=start_menu.Context(screen,ph,title,player.PlayerData(),False)
        while start.entries[start.index][0]!="options":start.update([key("down")])
        start.update([key("affirm")]);assert start.mode=="options"
        P=start.opts
        row=[k for k,n in P.OPTIONS].index("text_size")
        while P.option_index!=row:start.update([key("down")])
        normal=tcg_ui.render("Pokemon card text",color=(255,255,255))
        save(f"options-normal-{orient}-{mode}")
        start.update([key("right")]);assert options.label("text_size")=="Large"
        large=tcg_ui.render("Pokemon card text",color=(255,255,255))
        assert large.get_width()>normal.get_width() and large.get_height()>normal.get_height()
        assert pixel_font.BOLD and P.option_paged()
        save(f"options-large-{orient}-{mode}")
        r=P.option_row_rect(row)
        start.update([tap((r.x+335,r.centery))]);assert not pixel_font.SIZE
        r=P.option_row_rect(row); start.update([tap((r.right-10,r.centery))]);assert pixel_font.SIZE
        start.update([key("cancel")])
        assert json.loads(Path(options.OPTIONS_FILE).read_text())["text_size"]==1
        options.VALUES.update(options.DEFAULTS);options.load();assert pixel_font.SIZE
        options.VALUES["text"]=3;options.apply()
        text="Welcome to the Pokemon Trading Card Game! " * 6 + "ExtraordinaryLongUnbrokenPokemonWord"*4
        d=ui.Dialogue(screen,text,name_text="Boulder Bea")
        count=0;pieces=[]
        while d:
            screen.fill((30,80,55))
            d.display_text()
            assert len(d.lines)<=max(1,(ui.box_height-2*ui.vert_margin)//d.line_height())
            assert all(ui.font.size(line)[0]<=d._wrap_w-2*ui.hor_margin for line in d.lines)
            if count==0:save(f"dialogue-large-{orient}-{mode}")
            pieces.append("".join(d.lines).replace(" ",""))
            d.render([key("affirm")]);count+=1;assert count<30
        assert "".join(pieces)==text.replace(" ","")
        pause=PauseMenu(screen,SimpleNamespace(player_data=player.PlayerData(),map_holder=object()))
        for _ in range(3):pause.update([key("down")])
        pause.update([key("affirm")]);assert pause.mode=="options"
        while pause.OPTIONS[pause.option_index][0]!="controls":pause.update([key("down")])
        pause.update([key("affirm")]);assert pause.controls_draft is not None
        save(f"controls-large-{orient}-{mode}")
        print("PASS real start/options and field controls, touch, persistence and dialogue",orient,mode,count)
print("PASS all six display configurations")

