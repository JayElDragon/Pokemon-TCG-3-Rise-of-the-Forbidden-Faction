import asyncio,os,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if dest:
 dest.mkdir(parents=True,exist_ok=True)
profile=tempfile.TemporaryDirectory(prefix="TCG3-portrait-duel-")
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=profile.name)
os.chdir(ROOT/"game");sys.path.insert(0,os.getcwd())
import pygame
pygame.init()
import board_gbc as B
import pixel_font
pixel_font.set_size(1)
pixel_font.set_bold(True)
import duel,display,tcg_decks as decks,tcg_ui as U,duel_zoom as DZ
from types import SimpleNamespace
from tcg.engine import Mon,make_card
from tcg.cards import BY_NAME
logical=pygame.display.set_mode((1080,2400))
display._state.update(window=logical,surface=pygame.Surface((640,576)).convert())
def make(name):
 return Mon(make_card(BY_NAME[name]),1)
def check_rect(r,size):
 assert pygame.Rect((0,0),size).contains(B.R(r)),(r,size)
async def main():
 cases=[(True,2,(640,576)),(True,1,(640,576)),(True,0,(640,576)),(False,2,(1024,576)),(False,1,(1024,576)),(False,0,(1024,576))]
 for portrait,mode,size in cases:
  display.ANDROID=True
  display.VIEW=int(portrait)
  display.set_screen_mode(mode)
  display._layout()
  ph=SimpleNamespace(duel={'opponent_name':'Rolando','player_deck':decks.STARTERS['fire'][1],'opponent_deck':decks.RIVAL_DECKS[0][1]})
  ctx=duel.Context(display._state['surface'],ph)
  ctx.start()
  ctx.task.cancel()
  assert ctx.canvas.get_size()==size,(portrait,mode,ctx.canvas.get_size())
  ctx.intro=None
  g=ctx.game
  a,b=g.players
  g.turn,g.current,g.phase=6,a,'main'
  a.active,b.active=make("Charizard"),make("Pikachu")
  a.bench=[make(n) for n in ("Squirtle","Charmander","Growlithe","Clefairy","Rattata")]
  b.bench=[make(n) for n in ("Bulbasaur","Doduo","Jigglypuff","Ponyta","Mewtwo")]
  a.hand=[make_card(BY_NAME[n]) for n in ("Bill","Fire Energy","Water Energy","Charmeleon","Potion")]
  b.hand=[make_card(BY_NAME["Bill"])]*5
  a.prizes,b.prizes=[make_card(BY_NAME["Bill"])]*6,[make_card(BY_NAME["Bill"])]*6
  a.active.status.confused=True
  b.active.status.poisoned=True
  a.active.energy=[make_card(BY_NAME["Fire Energy"])]*3
  ctx.mode='turn';ctx.req={'actions':g.legal_actions(a)}
  ctx.cursor=('mon',a.active.id)
  ctx.ticker=["A duel on TCG Island. The board is ready."]
  pixel_font.set_size(1)
  pixel_font.set_bold(True)
  for _ in range(16):ctx.draw()
  display.set_canvas(ctx.canvas)
  if portrait:
   r=display.picture_rect()
   assert abs(r.w/r.h-size[0]/size[1])<.005,(r,size)
   assert r == display._state["rect"],(r,display._state["rect"])
  for key,r in ctx.targets():
   if key[0] in ('mon','discard','end','stadium'):check_rect(r,size)
  if ctx.layout.compact:
   for side,r in ((0,ctx.layout.YOU_PRIZES),(1,ctx.layout.OPP_PRIZES)):
    assert max(B.prize_slot(r,i).bottom for i in range(6))<=r.bottom
    for i in range(5):check_rect(ctx.bench_slot(side,i),size)
  r=display.picture_rect()
  end=B.R(ctx.layout.END_BTN).center
  xy=(r.x+round(end[0]*r.w/size[0]),r.y+round(end[1]*r.h/size[1]))
  back=display._to_game(xy)
  assert B.R(ctx.layout.END_BTN).collidepoint(back),(xy,back,end)
  v=asyncio.get_running_loop().create_future();ctx.future=v
  ctx.handle([], [back])
  if not v.done():ctx.handle(['affirm'], [])
  assert v.done() and v.result().kind=='end'
  ctx.future=None
  ctx.mode='turn'
  ctx.cursor=('mon',a.active.id)
  ctx.handle(['right'],[])
  assert ctx.cursor!=('mon',a.active.id)
  ctx.cursor=('mon',a.active.id)
  ctx.handle(['select'],[])
  assert ctx.stack and ctx.stack[-1][0]=='zoom'
  ctx.draw()
  if dest:
   view=ctx.stack[-1][1]
   if isinstance(view,DZ.CardView):
    view.select_section(1)
    view.t0=pygame.time.get_ticks()-1000
    ctx.draw()
   pygame.image.save(ctx.canvas,dest/f'large-reader-{portrait}-{mode}.png')
  ctx.stack.clear()
  ctx.mode='turn';ctx.req={'actions':g.legal_actions(a)}
  ctx.draw()
  if dest:pygame.image.save(ctx.canvas,dest/f'large-board-{portrait}-{mode}.png')
  # Verify real font fit and ink containment for the larger compact labels.
  if portrait:
   for label,rect,fonts,threshold in (
      ("POWER",pygame.Rect(5,5,50,18),(B.MID_FONT,B.SMALL_FONT),B.MID_FONT),
      ("PRIZES",pygame.Rect(5,5,116,18),(B.MID_FONT,B.SMALL_FONT),B.MID_FONT),
      ("Discard",pygame.Rect(5,5,56,29),(B.MID_FONT,B.COMPACT_FONT,B.SMALL_FONT),B.COMPACT_FONT),
      ("STADIUM",pygame.Rect(5,5,72,18),(B.MID_FONT,B.COMPACT_FONT,B.SMALL_FONT),B.MID_FONT)):
    ink=pygame.Surface((200,80),pygame.SRCALPHA)
    assert B.label_fit(ink,label,rect,fonts=fonts) is not None,(label,rect)
    assert rect.contains(ink.get_bounding_rect()),(label,ink.get_bounding_rect())
   for r in (ctx.layout.OPP_ACTIVE,ctx.layout.YOU_ACTIVE):
    stamp=B.power_badge_rect(r)
    assert B.R(r).contains(stamp)
    assert stamp.top >= B.R(r).top+31 # not on the active HP badge
  # A read-only log goes through the real check menu, and wraps without dropping words.
  msg="The opponent has attached a Lightning Energy to Pikachu and selected the Thunder Jolt attack."
  ctx.log=[(msg,"")]
  ctx.push("check",U.ListMenu([U.Entry("Duel log",("log",))],"Check"))
  ctx.handle_sub(ctx.top(),["affirm"],[])
  kind,menu,_=ctx.top()
  assert kind=="view" and menu.title=="Duel log"
  if portrait:
   assert menu.font is U.F32 and " ".join(e.label for e in menu.entries)==msg
   ctx.draw_overlay(menu,"view")
   assert menu.rect.w==600 and all(menu.rect.contains(r) for i,r in menu.rows)
  else:
   assert menu.font is U.F16 and menu.entries[0].label==msg
  ctx.stack.clear()
  # The original attack-picker layout remains tappable after portrait labels are reflowed.
  m=a.active
  picker=DZ.AttackPicker(m,[DZ.Row("attack","Fire Spin",cost=("Fire",)*4,right="100",help="Discard 2 Energy cards attached to Charizard in order to use this attack."),
                           DZ.Row("check","Read details"),
                           DZ.Row("attack","A surprisingly long action",note="Not enough Energy",enabled=False),
                           DZ.Row("power","Energy Burn")],ctx.mid_rect(ctx.layout.YOU_ACTIVE),m.card.type)
  for row in picker.rows:
   assert ctx.mid.get_rect().contains(row.rect)
  picker.draw(ctx.mid,pygame.time.get_ticks()+1200)
  if dest:pygame.image.save(ctx.canvas,dest/f'large-attack-{portrait}-{mode}.png')
  # Every card's full rules text must remain reachable and wrapped in Large.
  for c in BY_NAME.values():
   card=make_card(c)
   view=DZ.CardView([(card,None,"",None)],0)
   font, step, count=view.reader_style()
   assert font.point_size in (27,36)
   assert (232 if portrait else 228) + (count-1)*step+font.get_height() <= 440
   for section, (name, parts) in enumerate(view._sections):
    if not parts:continue
    view.section=section
    for heading, lines, cost, side in view.sheet_rows():
     assert len(lines) <= count
     assert all(font.size(line)[0] <= 328 for line in lines), (c.name,heading,lines)
  print('OK Large text',portrait,mode,size,'D-pad and real taps, complete board, SELECT card detail, font fit, log reflow, attack picker',flush=True)
asyncio.run(main())


