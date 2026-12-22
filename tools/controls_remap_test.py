"""Controls remapping regression via actual title/field Options + SDL event simulation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json, os, sys
root=Path(__file__).resolve().parents[1]
profile=TemporaryDirectory(prefix='tcg-controls-layout-')
os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',ANDROID_PRIVATE=profile.name)
os.chdir(root/'game');sys.path.insert(0,os.getcwd())
import pygame
pygame.init();pygame.display.set_mode((1920,1080))
import display
screen=display.init();display._state['window']=pygame.display.set_mode((1920,1080));display._layout()
import key_mappings as K, controls, options, player, start_menu, title_screen, board_gbc as B
from pause_menu import PauseMenu
controls.install();options.load()
assert options.VALUES['gamepad_layout']==0 and options.VALUES['keyboard_layout']==0

def key(action):
    return pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[action][0],mod=0,unicode='',scancode=0)
def pad(raw,down=True):
    return pygame.event.Event(pygame.CONTROLLERBUTTONDOWN if down else pygame.CONTROLLERBUTTONUP,instance_id=44,button=raw)
def joy(raw,down=True):
    return pygame.event.Event(pygame.JOYBUTTONDOWN if down else pygame.JOYBUTTONUP,instance_id=77,button=raw)
def actions(events,kind=pygame.KEYDOWN):
    return [K.button_of(e.key) for e in controls.handle(events) if e.type==kind]
def tap(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=pos,button=1)

for n,layout in enumerate(K.FACE_LAYOUTS):
    assert len(set(layout))==4
    controls.set_button_layout(n,n)
    assert len(set(k for group in K.BUTTONS.values() for k in group))==sum(map(len,K.BUTTONS.values()))
    for i,action in enumerate(K.FACE_ACTIONS):
        physical=layout[i]
        assert K.button_of(K.KEY_GROUPS[physical][0])==action
        raw=getattr(pygame,'CONTROLLER_BUTTON_'+'ABXY'[physical])
        assert actions([pad(raw)])==[action]
        assert action in controls.held_buttons()
        assert actions([pad(raw,False)],pygame.KEYUP)==[action]
        assert action not in controls.held_buttons()
        assert actions([joy(physical)])==[action]
        actions([joy(physical,False)],pygame.KEYUP)
    for i in range(4):
        assert len(set(K.face_layout(K.swap_face(n,i,1))))==4
controls.set_button_layout(0,0)
# Actual start menu → Options → Controls.
ph=SimpleNamespace(game_phase='start_menu'); title=title_screen.Context(screen,ph)
top=start_menu.Context(screen,ph,title,player.PlayerData(),False)
while top.entries[top.index][0]!='options': top.update([key('down')])
top.update([key('affirm')]);assert top.mode=='options'
menu=top.opts;index=[k for k,_ in menu.OPTIONS].index('controls')
while menu.option_index<index: top.update([key('down')])
top.update([key('affirm')]);assert menu.controls_draft is not None
# Use keyboard nav to swap gamepad Confirm/Back; change keyboard Confirm by touch.
top.update([key('right')]);assert K.face_layout(menu.controls_draft['gamepad_layout'])[:2]==(1,0)
assert controls.PAD[pygame.CONTROLLER_BUTTON_A]=='affirm' # staged, not active
r=menu.control_row_rect(4);top.update([tap((r.right-5,r.centery))]);assert K.face_layout(menu.controls_draft['keyboard_layout'])[:2]==(1,0)
for label in (*K.KEY_GROUP_NAMES,*K.PAD_GROUP_NAMES):
    assert B.text_w(label)<124,(label,B.text_w(label))
menu.draw_controls()
r=menu.control_row_rect(10);top.update([tap(r.center)]);assert menu.controls_draft is None
assert K.button_of(pygame.K_x)=='affirm' and K.button_of(pygame.K_z)=='cancel'
assert actions([pad(pygame.CONTROLLER_BUTTON_B)])==['affirm'];actions([pad(pygame.CONTROLLER_BUTTON_B,False)],pygame.KEYUP)
assert actions([pad(pygame.CONTROLLER_BUTTON_A)])==['cancel'];actions([pad(pygame.CONTROLLER_BUTTON_A,False)],pygame.KEYUP)
# Logical touch A remains confirm under keyboard+pad remapping.
v=[];controls._press(('finger',123),'affirm',v);assert K.button_of(v[0].key)=='affirm'
controls._release(('finger',123),'affirm',[])
# Persisted and correctly loaded after defaults are active.
saved=json.loads(Path(options.OPTIONS_FILE).read_text());assert saved['keyboard_layout'] and saved['gamepad_layout']
options.VALUES.update(options.DEFAULTS);options.apply();assert K.button_of(pygame.K_z)=='affirm'
options.load();assert K.button_of(pygame.K_x)=='affirm'
top.update([key('cancel')]);assert top.mode=='menu'
# Actual field pause → Options → Controls; cancel staged reset, then apply reset.
pause=PauseMenu(screen,SimpleNamespace(player_data=player.PlayerData(),map_holder=object()))
for _ in range(3): pause.update([key('down')])
pause.update([key('affirm')]);assert pause.mode=='options'
idx=[k for k,_ in pause.OPTIONS].index('controls');pause.update([tap(pause.option_row_rect(idx).center)])
assert pause.controls_draft is not None
pause.update([tap(pause.control_row_rect(9).center)]);assert pause.controls_draft['gamepad_layout']==0
pause.update([key('cancel')]);assert pause.controls_draft is None and options.VALUES['gamepad_layout']!=0
pause.update([tap(pause.option_row_rect(idx).center)]);pause.update([tap(pause.control_row_rect(9).center)])
pause.update([tap(pause.control_row_rect(10).center)]);assert options.VALUES['gamepad_layout']==options.VALUES['keyboard_layout']==0
assert actions([pad(pygame.CONTROLLER_BUTTON_A)])==['affirm'];actions([pad(pygame.CONTROLLER_BUTTON_A,False)],pygame.KEYUP)
assert K.button_of(pygame.K_z)=='affirm' and K.button_of(pygame.K_x)=='cancel'
assert not Path(player.SAVE_FILE).exists()
pygame.quit();profile.cleanup()
print('PASS: all 24 collision-free layouts; title/field Controls; raw SDL controller/joystick down/up; keyboard aliases; logical touch; staging/cancel/reset/persistence; isolated profile.')
