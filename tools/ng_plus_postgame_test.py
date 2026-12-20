"""Post-credits New Game+ roster regression; uses an isolated profile."""

import asyncio,collections,os,sys,tempfile,pathlib
from types import SimpleNamespace as NS
from unittest.mock import patch
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "game")
sys.path.insert(0,os.getcwd())
with tempfile.TemporaryDirectory(prefix="DotNGPostRoster-") as tmp:
 os.environ.update(USERPROFILE=tmp,HOME=tmp,ANDROID_PRIVATE=tmp,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",PYGAME_HIDE_SUPPORT_PROMPT="1")
 import pygame
 pygame.init()
 screen=pygame.display.set_mode((640,576))
 import duel,player,difficulty,options,tcg_decks as D,achievements,audio
 from tcg.cards import CARDS,deck_list,EX_CARD
 from tcg.ai import AIController
 from tcg.engine import is_basic
 class Battle:
  event=lambda *a,**k:None
 async def no_game(self):pass
 def entries():
  for name,(lv,deck) in D.NPC_DECKS.items():
   if name in ("Malinda","Malinda (Dome)","Rolando"): continue
   if name=="Malinda (Teacher)":
    yield "Malinda",lv,deck,"malinda_teacher","malinda_teacher",name
   else:
    yield name,lv,deck,"optional",None,name
  lv,deck=D.RIVAL_CLASSROOM_DECK
  yield "Rolando",lv,deck,D.RIVAL_CLASSROOM_ENCOUNTER,"rolando_classroom","Rolando 3"
  for theme,(title,deck) in D.MASON_DECKS.items():
   yield "Mason","hard",deck,"mason_memory",None,"Mason "+theme
   yield "Mason","hard",deck,"mason_story",None,"Mason story "+theme
  for label,deck in list(D.STARTERS.values())+[("Your deck", D.RIVAL_CLASSROOM_DECK[1])]:
   yield "Mirror QA","hard",deck,"reflection",None,"Mirror "+label
 def deck(g,i):
  return dict(collections.Counter(x.id for x in g.players[i].deck))
 async def match(c,s,level,ng,pg,mode):
  name,lv,raw,enc,role,label=s
  pd=player.PlayerData(event_flags={"difficulty":level,"ng_plus":ng,"credits_done":pg,"unlimited":True})
  options.UNLOCKED=True
  options.VALUES["unlimited"]=mode
  difficulty.PD=pd
  c.phase_handler.achievement_pd=pd
  c.phase_handler.duel=dict(opponent_name=name,difficulty=lv,opponent_deck=raw,
                           player_deck=deck_list(D.RIVAL_CLASSROOM_DECK[1]),achievement_encounter=enc,speech_profile=role)
  c.start();await c.task
  return c.game
 async def main():
  c=duel.Context(screen,NS(duel={}))
  same=[];invalid=[];count=0;protected=0
  samples=list(entries())
  for level in difficulty.ORDER:
   for s in samples:
    name,lv,raw,enc,role,label=s
    before=await match(c,s,level,1,0,0)
    old=deck(before,1); old_prizes=before.prize_count; old_player=deck(before,0);old_profile=before.controllers[1].profile
    g=await match(c,s,level,1,1,0)
    new=deck(g,1)
    if enc in ("reflection","mason_story","mason_memory"):
     assert old==new,(level,label)
     protected+=1
    elif old==new:
     same.append((level,label,old))
    assert g.prize_count==old_prizes and deck(g,0)==old_player and g.controllers[1].profile==old_profile
    assert g.opening_basic_min=={1:2}
    names={CARDS[k].name for k in new}
    if sum(new.values())!=60 or D.deck_rule_errors(new) or any(CARDS[k].evolvesFrom and CARDS[k].evolvesFrom not in names for k in new if CARDS[k].kind=="pokemon"):
     invalid.append((level,label,"illegal",D.deck_rule_errors(new),[CARDS[k].name for k in new if CARDS[k].evolvesFrom and CARDS[k].evolvesFrom not in names]))
    if any(new.get(k,0)>old.get(k,0) for k in new if CARDS[k].name in D.FORBIDDEN):
     invalid.append((level,label,"Forbidden"))
    if sum(n for k,n in new.items() if is_basic(CARDS[k]))<10:
     invalid.append((level,label,"fewer than 10 basic"))
    if sum(n for k,n in new.items() if CARDS[k].kind=="energy")<16:
     invalid.append((level,label,"fewer than 16 energies"))
    if label in ("Malinda (Teacher)","Rolando 3","Red Trooper","Blue Trooper","Yellow Trooper","Pink Trooper"):
     for mode in (0,1,2):
      live=await match(c,s,level,1,1,mode);live.hooks={};live.controllers[0]=AIController("veryhard",think_ms=0)
      await live.setup()
      assert live.players[1].active and live.players[1].bench,(level,label,mode)
      a=await match(c,s,level,0,0,mode);old1=deck(a,1)
      b=await match(c,s,level,0,1,mode)
      assert old1==deck(b,1),(level,label,mode,"first run changed")
     if label=="Rolando 3":
      assert new.get("base2-11")==2 and not any(CARDS[k].name in {"Cleffa","Tauros"} for k in new),new
    count+=1
   print("LEVEL",level,"checked",len(samples),flush=True)
  print("PROTECTED",protected,"CHECKED",count,"SAME",len(same),"INVALID",len(invalid),flush=True)
  for r in invalid: print("BAD",r,flush=True)
  for r in same: print("SAME",r,flush=True)
  assert not invalid
  assert not same
 with patch.object(duel.Context,"run_game",no_game),patch.object(audio,"sfx",lambda *a,**k:None),patch.object(achievements,"Battle",lambda *a,**k:Battle()):
  asyncio.run(main())
