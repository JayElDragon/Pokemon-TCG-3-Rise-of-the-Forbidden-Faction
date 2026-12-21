"""V66: actual overworld -> ProJerry -> duel, and real touch-to-deck menu dispatch."""
import asyncio, os, sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
temp=TemporaryDirectory(prefix="tcg66-qa-")
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=temp.name)
os.chdir(ROOT/"game")
sys.path.insert(0,str(ROOT/"game"))
import numpy as np
import pygame
pygame.init()
import display
screen=display.init()
import achievements, audio, board_gbc as B, controls, deck_slots, difficulty, duel, ff_base
import map_helpers, map_managers, mapinfo, overworld, pause_menu, pixel_font, postgame, projerry
import tcg_decks as TD
import tcg_ui as U
import ui
from tcg.cards import CARDS, deck_list
from tcg.ai import AIController
from tcg.engine import Game

ui.TEXT_CPS=0
def press(key=pygame.K_z):
    return pygame.event.Event(pygame.KEYDOWN,key=key,mod=0)
def tick(ic, *events):
    ic.event_list[:]=events
    ic.event_manager.run_next_event()
def route(ic, npc, pose):
    pc=ic.player_character
    pc.rect.topleft=(pose[0]*64,pose[1]*64)
    pc.facing_direction=pose[2]; pc.map_exit_change_facing()
    assert not any(r.colliderect(pc.rect) for r in ic.map_holder.current_map.obstacles), pose
    assert not any(other is not npc and other.rect.colliderect(pc.rect) for other in ic.current_npcs.current_npcs)
    ic.event_list[:]=[press()]
    map_managers.check_interact_with_object(ic)
    assert ic.map_input_lock and ic.event_manager.event_queue

def until(ic, predicate, key=pygame.K_z):
    for _ in range(100):
        if predicate(): return
        tick(ic,press(key))
    assert predicate(), ("timed out",ic.event_manager.event_queue)

def gauntlet(ic):
    for item in ic.event_manager.event_queue:
        owner=getattr(item[0],"__self__",None)
        if hasattr(owner, "waiting_duel"):
            return owner
    raise AssertionError("no gauntlet queued")

class Phase:
    last_duel_result=None
    game_phase="overworld"
    won_last_duel=False
    def set_duel_data(self,**d): self.duel=d
    def set_game_phase(self,p): self.game_phase=p

class HumanFixture:
    @staticmethod
    def set_up_pd(pd, level):
        pd.deck=dict(deck_list(TD.starter_deck("fire",level)[1]))
        pd.card_pool=dict(pd.deck)
        pd.decks[0]=dict(pd.deck)

GAME=ROOT/"game"
captures=Path(os.environ.get("TCG_QA_CAPTURE", ROOT/"capture"))
if "--capture" in sys.argv:
    captures.mkdir(exist_ok=True)

def render_checks(ctx,npc):
    all_names=set(TD.NPC_DECKS)|{"ProJerry","Professor's Pupil Pia"}
    for bold in (False,True):
        pixel_font.set_bold(bold)
        for layout in (duel.WIDE_LAYOUT,*duel.PORTRAIT_LAYOUTS.values()):
            ctx.layout=layout
            ctx.canvas=pygame.Surface(layout.CANVAS).convert()
            W,H=layout.CANVAS
            intro=pygame.time.get_ticks()-duel.INTRO_MS//2
            ctx.intro={"t0":intro}
            ctx.draw_intro()
            sx=W-330
            frame=pygame.Rect(sx+8,93,144,144)
            src=duel.vs_sprite_pose(npc.sprite.facing_down)
            assert src.get_size()==(128,128),src.get_size()
            mask=pygame.surfarray.array_alpha(src)>=128
            base=frame.bottom-16
            px=frame.centerx-src.get_width()//2
            py=base-src.get_height()
            got=pygame.surfarray.array3d(ctx.canvas)[px:px+src.get_width(),py:py+src.get_height()]
            expected=pygame.surfarray.array3d(src)
            assert np.array_equal(got[mask],expected[mask]),(bold,W,"Boulder Bea sprite")
            for name in all_names:
                label=duel.T.clean(name).upper()
                font,lines=U.name_lines(label,(U.F40,U.F32,U.F24,U.F16),(W-330)-40-22,scale=2)
                assert len(lines)<=2, (name,W,lines)
                assert "".join(lines).replace(" ","")==label.replace(" ",""),lines
                assert all(font.size(line)[0]*2<=(W-330)-62 for line in lines),lines
                font,lines=U.name_lines(label,(B.FONT,B.MID_FONT,B.SMALL_FONT),(layout.OPP_PLATE.w-36)*B.Z-2)
                assert len(lines)<=2,(name,W,lines)
                assert "".join(lines).replace(" ","")==label.replace(" ",""),lines
            if W==640:
                font,lines=U.name_lines("BOULDER BEA",(U.F40,U.F32,U.F24,U.F16),248,scale=2)
                assert lines==["BOULDER","BEA"],lines
                if bold and "--capture" in sys.argv:
                    pygame.image.save(ctx.canvas,str(captures/"V66 - Boulder Bea VS.png"))
    pixel_font.set_bold(True)

def touch_checks(ic):
    pd=ic.player_data
    pd.decks=[dict(pd.deck),dict(pd.deck),{},{}]
    pd.deck_names=["Current","Blue Build","",""]
    pm=pause_menu.PauseMenu(screen,ic)
    pm.open_deck()
    display.set_canvas(pm.slots.canvas)
    def tap(x,y,finger=1):
        rect=display.picture_rect()
        wx,wy=display.window_size()
        px=round(rect.x+(x+.5)*rect.w/pm.slots.canvas.get_width())
        py=round(rect.y+(y+.5)*rect.h/pm.slots.canvas.get_height())
        # SDL emits a finger and a synthesized mouse event for every touch.
        for t,m in ((pygame.FINGERDOWN,pygame.MOUSEBUTTONDOWN),(pygame.FINGERUP,pygame.MOUSEBUTTONUP)):
            events=[
                pygame.event.Event(t,x=px/wx,y=py/wy,finger_id=finger,touch_id=1),
                pygame.event.Event(m,pos=(px,py),button=1,touch=True),
            ]
            pm.update(display.handle(controls.handle(display.unrotate(events))))
    r=deck_slots.CARD_RECTS[1]
    pencil=deck_slots.button_rects(r)["edit"]
    # Render the live pause screen, never the unused alternative cream demo renderer.
    if "--capture" in sys.argv:
        pygame.image.save(pm.slots.draw(),str(captures/"Decks - original design.png"))
    tap(*pencil.center)
    assert pm.mode=="decks" and pm.slots.menu["slot"]==1
    assert pd.deck_slot==0 and not pm.slots.naming and pm.slots.part=="edit"
    assert pm.slots.menu_items(1)[pm.slots.menu["k"]]=="edit"
    assert {'use','edit','rename','type','copy','delete'}<=set(pm.slots.menu_items(1))
    if "--capture" in sys.argv:
        pygame.image.save(pm.slots.draw(),str(captures/"Decks - original style Edit menu.png"))
    menu=pm.slots.menu_rects()[1]
    tap(*menu[pm.slots.menu_items(1).index("edit")].center)
    assert pm.mode=="deck" and pm.editor.slot==1 and pd.deck_slot==0
    pm.open_deck()
    display.set_canvas(pm.slots.canvas)
    tap(*pencil.center)
    menu=pm.slots.menu_rects()[1]
    tap(*menu[pm.slots.menu_items(1).index("rename")].center)
    assert pm.mode=="decks" and pm.slots.naming["slot"]==1 and not pm.slots.menu
    pm.slots.stop_naming(False)
    tap(*deck_slots.button_rects(r)["copy"].center)
    assert pd.decks[2]==pd.decks[1] and not pm.slots.menu
    tap(*deck_slots.button_rects(r)["delete"].center)
    assert pm.slots.ask["slot"]==1 and not pm.slots.menu
    pm.update([press(pygame.K_x)])
    assert not pm.slots.ask and pd.decks[1]
    # The standalone Pencil on an empty slot still builds directly.
    empty=deck_slots.CARD_RECTS[3]
    tap(*deck_slots.button_rects(empty)["edit"].center)
    assert pm.mode=="deck" and pm.editor.slot==3 and not pd.decks[3]
    pm.open_deck()
    pm.update([press()])
    assert pm.mode=="decks" and pm.slots.menu["slot"]==0
    display.set_canvas(None)
    print("PASS Deck Slots: original design and shortcuts; live touch opens Edit/Rename actions, then editor or keyboard.",flush=True)

async def main():
    phase=Phase()
    ctx=overworld.Context(screen,phase,fresh=True)
    ic=ctx.inner_context
    pd=ctx.player_data
    HumanFixture.set_up_pd(pd,"normal")
    ic.event_manager.event_queue.clear(); ic.map_input_lock.unlock()
    phase.achievement_pd=pd
    phase.achievement_place="unused"
    assert "ProJerry" not in achievements.completionist_requirements()[0]
    expected_spawns=((mapinfo.ChallengeHall,projerry.HALL,(4,12,"left")),
                     (ff_base.FfMirrorRoom,projerry.MIRROR,(2,6,"up")),
                     (ff_base.FfThroneRoom,projerry.CLASSROOM,(3,6,"up")))
    assert projerry.ProJerryEarly in mapinfo.ChallengeHall().npcs
    assert projerry.ProJerry not in ff_base.FfMirrorRoom().npcs
    assert projerry.ProJerryClassroom not in ff_base.FfThroneRoom().npcs
    names=[c.name for c in postgame.CLASS]
    assert names.count("Pupil Timmy")==1 and names.count("ProJerry")==1

    for idx,(room,take,pose) in enumerate(expected_spawns):
        pd.event_flags.update(credits_done=(idx!=0),ff_mirror=(idx!=0),malinda_beaten=(idx!=0))
        assert (projerry.ProJerryEarly in mapinfo.ChallengeHall().npcs)==(idx==0)
        original_coins=pd.coins
        for n,level in enumerate(difficulty.ORDER):
            pd.event_flags.update(difficulty=level,ng_plus=(n%2==1))
            pd.event_flags.pop(take.tried,None)
            pd.event_flags.pop(take.clear,None)
            map_helpers.reload_map(ic,room,transition=False)
            npc=next(item for item in ic.current_npcs.current_npcs if getattr(item,"name",None)=="ProJerry")
            assert npc.take is take
            phase.achievement_place=room.__name__
            phase.game_phase="overworld"
            old_wins=pd.beaten.get("ProJerry",0)
            route(ic,npc,pose)
            gg=gauntlet(ic)
            assert any(step[0]=="say" for step in gg.steps)
            until(ic,lambda:phase.game_phase=="duel")
            d=phase.duel
            assert d["opponent_name"]=="ProJerry" and d["speech_profile"]==take.voice
            assert d["title"]==take.name.upper() and d["achievement_encounter"]=="optional"
            assert take.tried in pd.event_flags
            dc=duel.Context(screen,phase)
            dc.start()
            cards=Counter(c.id for c in dc.game.players[1].deck)
            assert cards==d["opponent_deck"],(take.stage,level,cards,d["opponent_deck"])
            assert dc.game.controllers[1].difficulty==level
            assert dc.game.prize_count==difficulty.duel_prize_count(level,3 if idx==0 else 4)
            assert sum(cards.values())==60 and not TD.deck_rule_errors(cards)
            mons={CARDS[k].name for k in cards if CARDS[k].kind=="pokemon"}
            assert all((not CARDS[k].evolvesFrom or CARDS[k].evolvesFrom in mons) for k in cards)
            assert sum(n for k,n in cards.items() if CARDS[k].kind=="pokemon" and CARDS[k].stage==0)>=12
            assert all(CARDS[k].name not in TD.FORBIDDEN for k in cards)
            dc.task.cancel()
            await asyncio.gather(dc.task,return_exceptions=True)
            # Test the real event handoff using each result, not a full playthrough.
            outcome=("win","lose","draw","win","win")[n]
            phase.last_duel_result=outcome
            phase.set_game_phase("overworld")
            until(ic,lambda:not ic.event_manager.event_queue)
            assert not ic.map_input_lock
            assert bool(pd.event_flags.get(take.clear))==(outcome=="win")
            assert pd.beaten.get("ProJerry",0)==old_wins+int(outcome=="win")
            assert any(step[0]=="say" and step[1]==getattr(take,outcome) for step in gg.steps)
        assert pd.coins>original_coins
        # Decline after the actual prompt; never begin a duel.
        phase.game_phase="overworld"
        route(ic,npc,pose)
        gg=gauntlet(ic)
        until(ic,lambda:gg.steps[gg.i][0]=="choice")
        tick(ic)
        assert gg.choice.active()
        tick(ic,press(pygame.K_DOWN))
        tick(ic,press())
        until(ic,lambda:not ic.event_manager.event_queue)
        assert phase.game_phase=="overworld" and any(s[0]=="say" and s[1]==take.later for s in gg.steps), (phase.game_phase, gg.steps)
        print("PASS ProJerry",room.__name__, "5 tiers, actual map interaction & duel classes, win/loss/draw/decline.",flush=True)

    # Boulder Bea's portrait really comes from the actor used in the Rock lounge.
    pd.event_flags.update(difficulty="normal",ng_plus=False)
    map_helpers.reload_map(ic,mapinfo.RockClubLounge,transition=False)
    npc=next(item for item in ic.current_npcs.current_npcs if item.name=="Boulder Bea")
    npc.interact_object(ic)
    until(ic,lambda:phase.game_phase=="duel")
    assert phase.duel["vs_sprite"] is npc.sprite.facing_down
    dc=duel.Context(screen,phase);dc.start()
    assert dc.intro_sprite is not None and dc.portrait is None
    dc.task.cancel()
    await asyncio.gather(dc.task,return_exceptions=True)
    render_checks(dc,npc)
    print("PASS Boulder Bea: pixel-exact original sprite; complete names at 1024/768/640 and with both weights.",flush=True)

    touch_checks(ic)
    print("PASS V66 ProJerry, VS and Deck Slots.",flush=True)

with patch.object(audio,"sfx"),patch.object(audio,"jingle"):
    asyncio.run(main())
