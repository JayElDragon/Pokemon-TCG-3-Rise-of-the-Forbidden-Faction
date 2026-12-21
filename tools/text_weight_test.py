"""Text Weight regression, through the title and field Options screens."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import os
import sys

root=Path(__file__).resolve().parents[1]
game=root/'pc_input'
if not game.is_dir():
    game=root/'game'
profile=TemporaryDirectory(prefix='tcg-text-weight-')
os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', ANDROID_PRIVATE=profile.name)
os.chdir(game)
sys.path.insert(0,str(game))

import pygame
pygame.init()
pygame.display.set_mode((1920,1080))
import display
screen=display.init()
display._state['window']=pygame.display.set_mode((1920,1080))
display._layout()
import key_mappings
import options
import player
import pixel_font
import start_menu
import title_screen
import tcg_ui
import board_gbc as board
from pause_menu import PauseMenu

def key(action):
    return pygame.event.Event(pygame.KEYDOWN,key=key_mappings.BUTTONS[action][0],mod=0,unicode='',scancode=0)
def bitmap(surf):
    return pygame.image.tobytes(surf,'RGBA')
def row(menu):
    return [k for k,_ in menu.OPTIONS].index('bold_text')

options.load()
assert options.label('bold_text')=='Bold' and pixel_font.BOLD
assert options.DEFAULTS['bold_text']==1
title=title_screen.Context(screen,SimpleNamespace(game_phase='start_menu'))
top=start_menu.Context(screen,title.phase_handler,title,player.PlayerData(),False)
while top.entries[top.index][0]!='options':
    top.update([key('down')])
top.update([key('affirm')])
assert top.mode=='options' and top.opts.OPTIONS[row(top.opts)][1]=='Text Weight'
while top.opts.option_index!=row(top.opts):
    top.update([key('down')])
text='Draw a Pokemon card.'
top.update([key('left')])
assert options.label('bold_text')=='Normal' and not pixel_font.BOLD
classic=tcg_ui.render(text,color=(255,255,255))
assert bitmap(classic)==bitmap(tcg_ui.F24._font.render(text,False,(255,255,255)))
top.update([key('right')])
assert options.label('bold_text')=='Bold' and pixel_font.BOLD
bold=tcg_ui.render(text,color=(255,255,255))
assert bold.get_size()==classic.get_size() and bitmap(bold)!=bitmap(classic)
assert pygame.mask.from_surface(bold).count()>pygame.mask.from_surface(classic).count()
assert board.FONT.render(text,False,(255,255,255)).get_width()==board.FONT.size(text)[0]
top.update([key('cancel')])
assert top.mode=='menu'
assert json.loads(Path(options.OPTIONS_FILE).read_text())['bold_text']==1
options.VALUES.update(options.DEFAULTS)
options.load()
assert pixel_font.BOLD and options.label('bold_text')=='Bold'

pause=PauseMenu(screen,SimpleNamespace(player_data=player.PlayerData(),map_holder=object()))
for _ in range(3):
    pause.update([key('down')])
pause.update([key('affirm')])
assert pause.mode=='options'
idx=row(pause)
r=pause.option_row_rect(idx)
# The touch row divides the value area into left (decrease) and right (increase).
pause.update_options([], [(r.x+305,r.centery)])
assert options.label('bold_text')=='Normal' and not pixel_font.BOLD
assert bitmap(tcg_ui.render(text,color=(255,255,255)))==bitmap(classic)
pause.draw_options()
pause.update_options([], [(r.right-8,r.centery)])
assert options.label('bold_text')=='Bold' and pixel_font.BOLD
pause.update_options([], [(r.x+305,r.centery)])
pause.update([key('cancel')])
assert json.loads(Path(options.OPTIONS_FILE).read_text())['bold_text']==0
options.VALUES.update(options.DEFAULTS)
options.load()
assert not pixel_font.BOLD
Path(options.OPTIONS_FILE).write_text('{"music": 4, "wide16": 1}')
options.VALUES.update(options.DEFAULTS)
options.load()
assert options.label('bold_text')=='Bold' and options.VALUES['music']==4
assert not Path(player.SAVE_FILE).exists()
print('PASS: title Options, pause Options, live original/bold, width, touch, save and reload (isolated profile)')
