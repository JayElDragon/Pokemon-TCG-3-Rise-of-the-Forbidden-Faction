"""Isolated V54 save migration and Jay reward regression tests (all difficulties).

Run from the repository with: python -B tools/save_upgrade_test.py
Requires the V54 commit in local git history. Never opens personal saves.
"""
import json, os, pathlib, subprocess, tempfile, sys, types
ROOT = pathlib.Path(__file__).resolve().parents[1]
os.chdir(ROOT / 'game')
from contextlib import ExitStack
from unittest.mock import patch
os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='TCG3-Profile-QA-') as temp:
 root=pathlib.Path(temp)
 os.environ['USERPROFILE']=os.environ['HOME']=temp
 os.environ['ANDROID_PRIVATE']=temp
 sys.path.insert(0,os.getcwd())
 import pygame
 pygame.init()
 screen=pygame.display.set_mode((640,576))
 import audio,player,achievements as A,overworld,mapinfo,map_npcs,start_menu,difficulty,tcg_decks as D,ff_base,neo_flight,hero,ui,tcg_ui,ending
 from tcg.cards import CARDS,deck_list,EX_CARD,JAY_GIFTS
 from gauntlet import Gauntlet
 from types import SimpleNamespace as NS

 # Capture previous shipped save code from V54, not from any personal save.
 old=types.ModuleType('v54_player')
 repo=str(pathlib.Path.cwd().parent).replace('\\','/')
 old_source=subprocess.check_output(['git','-c','safe.directory='+repo,'show','e06d2a102043fafb31bf76a45b693a6daa58d129:game/player.py']).decode('utf8')
 exec(compile(old_source,'v54_player.py','exec'),old.__dict__)
 c=0
 def check(x,*details):
  global c
  assert x, details
  c+=1
 def profile(p,mod=player):
  mod.SAVE_DIR=str(p)
  mod.SAVE_FILE=str(p/'.pokemon_tcg_gb3_save.json')
  mod.SLOT_FILE=str(p/'.pokemon_tcg_gb3_slot.txt')
  mod.SLOT=0
  if mod is player:
   A.STATE=None; A.PATH=None; A.DIRTY=False
   A.PENDING.clear()
 def scenario(label):
  p=root/label;p.mkdir()
  profile(p);profile(p,old)
  return p
 class Phase:
  def set_game_phase(self,s):self.game_phase=s
 def starter():
  return deck_list(D.starter_deck('fire','normal')[1])
 A_flags={'opening_cutscene':True,'midpoint':True,'neo_arrived':True,'credits_done':True,'unlimited':True,'m_beaten':True,
          'ff_mirror':True,'malinda_beaten':True,'ex_all':True,'ex_cards':8,'difficulty':'veryhard','starter_difficulty':'veryhard'}
 def legacy_slot(i,room):
  pd=old.PlayerData(event_flags=A_flags,player_name='Fixture '+str(i+1),current_map_class=room)
  pd.achievement_run=('c' if i==0 else 'b')*32
  pd.beaten={'Rolando':2,'Celeste':1}
  pd.card_pool={EX_CARD:8,'base1-74':1,'basep-41':1}
  pd.event_flags.update({k:True for k in JAY_GIFTS.values()})
  pd.deck_name='Main Deck'
  pd.deck_slot=2
  pd.coins=1931+i
  pd.x,pd.y,pd.facing=256,448,'up'
  pd.hero='girl'
  pd.deck=starter()
  pd.decks=[deck_list(D.starter_deck(k,'normal')[1]) for k in ('water','grass','fire')]+[{}]
  pd.deck_covers=['water','grass','fire','']
  pd.deck_names=['Alpha','Beta','Gamma','']
  pd.deck_marks=[[2,3],None,[3,5],None]
  old.write_save(pd,i)
  return json.loads(pd.to_json())
 def mount(npc):
  ow=overworld.Context(screen,Phase())
  ic=ow.inner_context
  x,y=npc.sprite.rect.topleft
  ic.player_character.rect.topleft=(x,y+64)
  ic.player_character.facing_direction='up'
  return ow
 key=pygame.event.Event(pygame.KEYDOWN,key=pygame.K_z)
 logs=[]
 old_dialogue=ui.Dialogue.__init__
 def capture(self,s,t,*a,**k):
  if t:logs.append(t)
  return old_dialogue(self,s,t,*a,**k)
 def drain(ic):
  for _ in range(140):
   if not ic.event_manager.event_queue:return
   ic.event_list[:]=[key]
   ic.event_manager.run_next_event()
  raise AssertionError('Dialogue did not finish')
 def speak(ow,npc):
  logs.clear()
  npc.interact_object(ow.inner_context);drain(ow.inner_context)
  return ' '.join(logs)
 def setmedal(pd,n):
  pd.beaten.update({name:1 for _,name in list(D.CLUBS.values())[:n]})
 with ExitStack() as stack:
  for fn in ('sfx','jingle'):
   stack.enter_context(patch.object(audio,fn,lambda *a,**k:None))
  stack.enter_context(patch.object(ui.Dialogue,'__init__',capture))
  import title_screen
  stack.enter_context(patch.object(title_screen,'_sfx',lambda *a,**k:None))
  for scope in ('windows_like','android_private_like'):
   p=scenario(scope)
   before = {i:legacy_slot(i,r) for i,r in [(0,ff_base.FfThroneRoom),(2,mapinfo.AirportNeo),(3,mapinfo.IshiharasHouse)]}
   (p/A.TROPHY_FILE).write_text(json.dumps({'earned':{'1':{'at':1710000000},'101':{'at':1710000001}},'runs':{}}),encoding='utf8')
   files={i:pathlib.Path(player.slot_path(i)).read_bytes() for i in before}
   for i,v in before.items():
    player.use_slot(i)
    ctx=overworld.Context(screen,Phase())
    current=json.loads(ctx.player_data.to_json())
    for field in ('name','pool','deck','decks','deck_slot','deck_name','covers','marks','flags','beaten','coins','map','x','y','facing','hero','achievement_run'):
     check(current[field]==v[field],scope,i,field,current[field],v[field])
    A.sync(ctx.player_data,notify=False)
    check({'1','101'}<=A.earned().keys(),scope,i,'earned')
   menu=start_menu.Context(screen,Phase(),None,player.PlayerData(),True)
   menu.open_slots('new');menu.take_slot(0)
   check(menu.mode=='confirm' and not menu.confirm_yes,scope,'overwrite guard')
   check(pathlib.Path(player.slot_path(0)).read_bytes()==files[0],scope,'before confirm')
   menu.open_slots('new');menu.take_slot(1)
   check(player.SLOT==1 and menu.mode=='difficulty',scope,'new empty slot')
   menu.hero_kind='girl';menu.hero_name='QA New';menu.name_key('END')
   check(menu.go_to=='new_game',scope,'new-game phase')
   ctx=overworld.Context(screen,Phase(),fresh=True,hero_kind=menu.hero_kind,hero_name=menu.hero_name,difficulty='hard')
   check(ctx.player_data.player_name=='QA New' and not ctx.player_data.deck and not ctx.player_data.beaten,scope,'fresh')
   player.write_save(ctx.player_data)
   check(player.slot_info(1)['name']=='QA New',scope,'new saved separately')
   for i,f in files.items():
    check(pathlib.Path(player.slot_path(i)).read_bytes()==f,scope,'older file byte for byte',i)
   A.STATE=None;A.PATH=None
   check({'1','101'}<=A.earned().keys(),scope,'profile survived reopen')
   print('PASS save and New Game',scope,flush=True)

  j=map_npcs.JayIshiharaGuest()
  for lev in difficulty.ORDER:
   for branch in ('normal_route','first_at_eight','first_after_flight','met_before_flight'):
    scenario('gift_'+lev+'_'+branch)
    initial=player.PlayerData(event_flags={'opening_cutscene':True,'difficulty':lev},current_map_class=mapinfo.IshiharasHouse)
    initial.deck=starter()
    player.write_save(initial)
    ow=mount(j);pd=ow.player_data
    if branch=='normal_route':
     speak(ow,j)
     check(not any(pd.card_pool.get(k) for k in JAY_GIFTS),lev,branch,'no gift before four')
     setmedal(pd,4)
     check('received' in speak(ow,j),lev,branch,'four-medal reward')
     check(pd.card_pool.get(j.four_card)==1 and '101' not in A.earned(),lev,branch,'single gift no trophy')
     setmedal(pd,8)
     speak(ow,j)
    elif branch=='first_at_eight':
     setmedal(pd,8)
     speak(ow,j)
     check(pd.card_pool.get(j.four_card)==1 and not pd.card_pool.get(j.eight_card),lev,branch)
     speak(ow,j)
    elif branch=='first_after_flight':
     setmedal(pd,8);pd.event_flags['neo_arrived']=True
     msgs=speak(ow,j)
     check('trophy' in msgs,lev,branch,'late line',msgs)
    else:
     speak(ow,j)
     setmedal(pd,8);pd.event_flags['nightmare_done']=True
     speak(ow,j)
    total_gifts=2 if branch in ('first_at_eight','normal_route') else 0 if branch=='first_after_flight' else 1
    for _ in range(2):speak(ow,j)
    got=[pd.card_pool.get(k,0) for k in JAY_GIFTS]
    check(sum(got)==total_gifts and max(got)<=1,lev,branch,got)
    check(('101' in A.earned())==(total_gifts==2),lev,branch,A.earned().keys())
    A.flush()
    # Only test that the production dialogue saved its own changes (no final forced save here).
    reread=player.PlayerData();reread.load_json(player.read_save())
    check([reread.card_pool.get(k,0) for k in JAY_GIFTS]==got,lev,branch,'production autosave',got,reread.card_pool)
    A.STATE=None;A.PATH=None
    check(('101' in A.earned())==(total_gifts==2),lev,branch,'trophy reload')
   print('PASS Jay',lev,flush=True)
  print('TOTAL',c,'assertions',flush=True)

  # Fail only the final file replace (i.e. after the complete JSON was staged).
  # The original slot must still exist and the finished profile must not award #101.
  scenario('jay_failed_save')
  initial=player.PlayerData(event_flags={'opening_cutscene':True,'difficulty':'normal'},current_map_class=mapinfo.IshiharasHouse)
  initial.deck=starter()
  setmedal(initial,8)
  player.write_save(initial)
  ow=mount(j)
  speak(ow,j)
  pd=ow.player_data
  first=pathlib.Path(player.slot_path(0)).read_bytes()
  repl=os.replace
  def fail_save(src,dst):
   if os.fspath(dst)==player.slot_path(0):
    raise PermissionError('simulated write failure')
   return repl(src,dst)
  with patch.object(os,'replace',fail_save):
   text=speak(ow,j)
  check('didn' in text and 'save' in text,'failure notification',text)
  check('101' not in A.earned() and not pd.event_flags.get(j.eight_flag) and not pd.card_pool.get(j.eight_card),'rollback')
  check(pathlib.Path(player.slot_path(0)).read_bytes()==first,'existing slot byte-for-byte')
  check(not list(pathlib.Path(player.SAVE_DIR).glob('.tcg3-slot-*')),'temporary files cleaned')
  text=speak(ow,j)
  check('Lucky Stadium' in text and '101' in A.earned(),'retry')
  rr=player.PlayerData();rr.load_json(player.read_save())
  check(rr.card_pool[j.four_card]==rr.card_pool[j.eight_card]==1,'restart after retry')
  print('PASS interrupted atomic save, player notice, retry and reload;',c,'assertions',flush=True)

