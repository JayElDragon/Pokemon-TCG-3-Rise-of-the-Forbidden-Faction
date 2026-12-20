"""New Game Plus runtime roster and opening regression. Uses a temporary profile."""
import asyncio,collections,os,random,statistics,sys,tempfile
from types import SimpleNamespace as NS
from unittest.mock import patch
os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
from pathlib import Path
GAME = Path(__file__).resolve().parents[1] / 'game'
os.chdir(GAME)
sys.path.insert(0,str(GAME))
with tempfile.TemporaryDirectory(prefix='TCG3-PLUS-') as temp:
 os.environ['ANDROID_PRIVATE']=temp
 import pygame
 pygame.init()
 screen=pygame.display.set_mode((640,576))
 import duel,player,difficulty,options,tcg_decks as D,achievements,audio
 from tcg.cards import CARDS,deck_list
 from tcg.ai import AIController
 from tcg.ai_profiles import PROFILES
 from tcg.engine import is_basic
 from tcg.ng_plus_bosses import signature
 from tcg.ng_plus_decks import select
 class Battle:
  event=lambda *a,**k:None
 async def no_game(self): pass
 def desc(g,i):
  return dict(collections.Counter(x.id for x in g.players[i].deck))
 def variants():
  for name,(diff,spec) in D.NPC_DECKS.items():
   enc=sp=None
   if name=='Malinda (Dome)':enc,sp='malinda_dome','malinda_dome'
   if name=='Malinda':enc,sp='malinda_final','malinda_final'
   if name=='Malinda (Teacher)':enc,sp='malinda_teacher','malinda_teacher'
   # Some production display names omit the role suffix.
   display_name='Malinda' if name.startswith('Malinda') else name
   yield display_name,diff,spec,enc,sp,name
  for i,(diff,spec) in enumerate(D.RIVAL_DECKS):
   sp=('rolando_first','rolando_second')[i]
   yield 'Rolando',diff,spec,None,sp,sp
  diff,spec=D.RIVAL_CLASSROOM_DECK
  yield 'Rolando',diff,spec,D.RIVAL_CLASSROOM_ENCOUNTER,'rolando_classroom','rolando_classroom'
  for theme,(_,spec) in D.MASON_DECKS.items():
   yield 'Mason','hard',spec,'mason_story',None,'mason_'+theme
 async def prepare(c,levels,ng,mode,scenario,pdeck):
  name,df,spec,enc,sp,label=scenario
  pd=player.PlayerData(event_flags={'difficulty':levels,'ng_plus':ng},player_name='QA')
  options.UNLOCKED=bool(ng)
  options.VALUES['unlimited']=mode
  difficulty.PD=pd
  c.phase_handler.duel=dict(opponent_name=name,difficulty=df,opponent_deck=spec,
                           player_deck=pdeck,achievement_encounter=enc,speech_profile=sp)
  c.phase_handler.achievement_pd=pd
  c.start()
  await c.task
  return c.game
 async def main():
  phase=NS(duel={})
  c=duel.Context(screen,phase)
  cases=list(variants())
  core=deck_list(D.starter_deck('water','normal')[1])
  changed=neo=legmix=0
  total=[]
  legnames={'articuno','zapdos','moltres','lugia','ho-oh','entei','raikou','suicune','celebi','mew','mewtwo'}
  for level in difficulty.ORDER:
   upgraded=[]
   for s in cases:
    a=await prepare(c,level,0,0,s,core)
    orig=desc(a,1);normal_ctl=a.controllers[1]
    assert not hasattr(a,'opening_basic_min')
    assert normal_ctl.profile==PROFILES[level]
    b=await prepare(c,level,1,0,s,core)
    up=desc(b,1); ctl=b.controllers[1]
    assert b.opening_basic_min=={1:2},s
    assert desc(a,0)==desc(b,0) and a.prize_count==b.prize_count,(level,s[5],'player/prizes altered')
    assert ctl.profile.candidates>normal_ctl.profile.candidates
    assert sum(up.values())==60 and not D.deck_rule_errors(up),(level,s[5],sum(up.values()),D.deck_rule_errors(up))
    assert sum(n for i,n in up.items() if is_basic(CARDS[i]))>=8,(level,s[5],'low basics')
    assert up!=orig,(level,s[5],'no change')
    assert any(CARDS[k].set in ('neo1','neo2','neo3','neo4') for k in up),(level,s[5],'no neo')
    forbidden_before={k for k,n in deck_list(s[2]).items() if CARDS[k].name in D.FORBIDDEN}
    assert not {k for k in up if CARDS[k].name in D.FORBIDDEN and k not in forbidden_before and k not in orig},(level,s[5],'forbidden stock')
    legendary = any(any(name in CARDS[k].name.casefold() for name in legnames) for k in up)
    legmix += legendary
    if level in ("easy", "imakooky") and s[0] in D.MASTERS:
     assert legendary,(level,s[5],'TCG Island master has no legendary')
    upgraded.append(tuple(sorted(up.items())))
    changed+=1
    b.hooks={}
    b.controllers[0]=AIController('veryhard',think_ms=0,rng=random.Random(changed))
    await b.setup()
    opp=b.players[1]
    assert opp.active is not None and opp.bench,(level,s[5],'no initial bench')
   print('ROSTER',level,len(cases),'legal and guaranteed opening; unique',len(set(upgraded)),flush=True)
  for level in difficulty.ORDER:
   for mode in (0,1,2):
    s=('Mark','hard',core,'reflection',None,'reflection')
    g=await prepare(c,level,1,mode,s,core)
    assert desc(g,1)==deck_list(D.duel_rules(core,core,'hard')[1]) and g.opening_basic_min=={1:2}
  print('Total upgraded',changed,'legendary variants',legmix, 'reflection preserves selected deck at all difficulties and modes.',flush=True)
 with patch.object(duel.Context,'run_game',no_game),patch.object(audio,'sfx',lambda *a,**k:None),patch.object(achievements,'Battle',lambda *a,**k:Battle()):
  asyncio.run(main())

