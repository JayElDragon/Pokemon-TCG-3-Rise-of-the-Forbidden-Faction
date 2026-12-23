"""V69 controller navigation and direct opening selection; real game contexts."""
import asyncio, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
profile=tempfile.TemporaryDirectory(prefix="TCG3-v69-controller-")
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=profile.name)
os.chdir(ROOT/"game");sys.path.insert(0,str(ROOT/"game"))
import pygame
pygame.init();pygame.display.set_mode((1024,576))
import options,display,controls,key_mappings as K,duel,board_gbc as B,tcg_decks,player
from pause_menu import PauseMenu
from tcg.cards import BY_NAME,CARDS,deck_list
from tcg.engine import Game,Mon,make_card
duel.SPEED=0;controls.set_mode(2)
def settings(portrait,mode):
    display.ANDROID=False
    w=pygame.display.set_mode((720,1280) if portrait else (1280,720))
    display._state.update(window=w,surface=pygame.Surface((640,576)).convert())
    display.set_screen_mode(mode);display._layout()
    return display._state["surface"]
def key(ctx,b,controller=False):
    if controller:
        c=next(k for k,v in controls.PAD.items() if v==b)
        ctx.update(controls.handle([pygame.event.Event(pygame.CONTROLLERBUTTONDOWN,button=c,instance_id=1976)]))
        ctx.update(controls.handle([pygame.event.Event(pygame.CONTROLLERBUTTONUP,button=c,instance_id=1976)]))
    else:ctx.update([pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[b][0])])
def tap(ctx,pos):
    ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos),
                pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=pos)])
def midtap(ctx,r):tap(ctx,r.move(ctx.layout.MID_X,0).center)
def card(n):return make_card(BY_NAME[n])
def deck_test(portrait,mode):
    picture=settings(portrait,mode)
    pd=player.PlayerData();pd.deck=deck_list(tcg_decks.STARTERS["fire"][1])
    pd.decks=[dict(pd.deck),{}, {}, {}];pd.card_pool={cid:max(n,4) for cid,n in pd.deck.items()}
    pd.card_pool.update({cid:4 for cid in list(CARDS)[:60] if cid not in pd.card_pool})
    for controller in (False,True):
        pm=PauseMenu(picture,SimpleNamespace(player_data=pd))
        for _ in range(3):key(pm,"affirm",controller)
        assert pm.mode=="deck"
        ed=pm.editor
        for b in ("up","up","up","up"):key(pm,b,controller)
        assert ed.win=="save"
        ed.draw()
        key(pm,"down",controller);assert ed.win=="search"
        key(pm,"right",controller);assert ed.win=="save"
        key(pm,"affirm",controller)
        assert pm.mode=="decks" and ed.result=="save"
    # START and direct touch Save keep working.
    for path in ("start","touch"):
        pm=PauseMenu(picture,SimpleNamespace(player_data=pd))
        for _ in range(3):key(pm,"affirm")
        ed=pm.editor
        if path=="start":key(pm,"start")
        else:tap(pm,ed.buttons()["save"].center)
        assert pm.mode=="decks" and ed.result=="save"
class Opp:
    async def choose(self,g,p,prompt):return prompt.options[0].id
    async def setup_bench(self,g,p,basics):return []
async def ready(ctx,mode,kind=None):
    for _ in range(100):
        if ctx.mode==mode and (kind is None or ctx.req["prompt"].kind==kind):return
        await asyncio.sleep(0)
    raise AssertionError((ctx.mode,mode,kind))
async def opening(portrait,mode,method):
    picture=settings(portrait,mode);td=tcg_decks.STARTERS
    phase=SimpleNamespace(duel={"player_deck":td["grass"][1],"opponent_deck":td["fire"][1],"opponent_name":"Tyler"})
    ctx=duel.Context(picture,phase);ctx.start();ctx.task.cancel()
    try:await ctx.task
    except asyncio.CancelledError:pass
    ctx.intro=ctx.coin=ctx.banner=ctx.outro=None
    g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),Opp()])
    me,opp=g.players
    # Legal Basics, Trainer, Energy, an Evolution and duplicate Basic.
    cards=[card(n) for n in ("Bulbasaur","Potion","Fire Energy","Ivysaur","Charmander","Water Energy","Bulbasaur")]
    me.deck[-7:]=list(reversed(cards))
    opp.deck[-7:]=[card(n) for n in reversed(["Pikachu","Potion","Fire Energy","Eevee","Bill","Water Energy","Pikachu"])]
    task=asyncio.create_task(g.setup())
    await ready(ctx,"call");key(ctx,"affirm",True)
    await ready(ctx,"prompt","setup-active");assert ctx.selection_review=="hand"
    picker=ctx.menu;future=ctx.future
    # B/START remain review-only and preserve picker.
    key(ctx,"cancel",True);assert ctx.menu is picker and not future.done()
    key(ctx,"start",True);assert ctx.selection_review=="hand"
    # Neither Trainer, Energy nor evolution may be selected as Active.
    for i in (1,2,3):
        ctx.review_menu.index=i;key(ctx,"affirm",True)
        assert not future.done() and ctx.selection_review=="hand"
    # Actual legal card selected directly, no return to old picker.
    target=6 if method=="duplicate" else 4
    if method=="touch":
        ctx.draw();r=dict(ctx.review_menu.rows)[target]
        midtap(ctx,r);assert ctx.review_menu.index==target and not future.done()
        midtap(ctx,duel.SELECTION_REVIEW_RECT)
    elif method=="touch-row":
        ctx.draw();r=dict(ctx.review_menu.rows)[target]
        midtap(ctx,r);assert not future.done()
        midtap(ctx,r)
    else:
        ctx.review_menu.index=target
        key(ctx,"affirm",method=="controller" or method=="duplicate")
    assert future.done() and future.result()==str(cards[target].uid)
    await ready(ctx,"bench");assert me.active.card.uid==cards[target].uid
    assert ctx.selection_review=="hand"
    remaining=list(me.hand)
    assert [e.card.uid for e in ctx.review_menu.entries if e.card]==[c.uid for c in remaining]
    old=set(ctx.menu.picked)
    for j,c in enumerate(remaining):
        if c.kind!="pokemon":
            ctx.review_menu.index=j;key(ctx,"affirm",True)
            assert ctx.menu.picked==old and not ctx.future.done()
    eligible=next(c for c in remaining if c.uid in old)
    ctx.review_menu.index=remaining.index(eligible);key(ctx,"affirm",True)
    assert eligible.uid not in ctx.menu.picked
    # B leaves the underlying Basic picker with selections intact.
    key(ctx,"cancel",True);assert ctx.menu.picked==old-{eligible.uid}
    key(ctx,"start",True);ctx.review_menu.index=remaining.index(eligible)
    key(ctx,"affirm",True);assert ctx.menu.picked==old
    if os.environ.get("V71_CAPTURE") and method=="touch":
        ctx.draw();pygame.image.save(ctx.canvas,os.path.join(os.environ["V71_CAPTURE"],f"opening-bench-{portrait}-{mode}.png"))
    if mode==0:midtap(ctx,duel.SELECTION_REVIEW_RECT)
    else:
        ctx.review_menu.index=len(ctx.review_menu.entries)-1;key(ctx,"affirm",True)
    await task
    assert [mon.card.uid for mon in me.bench]==[c.uid for c in remaining if c.uid in old]
    return ctx,g,me,opp


async def trainers(ctx,g,me,opp,portrait,mode):
    g.phase="main";g.current=me;g.turn=7
    me.hand=[card("Bill"),card("Potion"),card("Water Energy")]
    me.active.damage=20
    g.update()
    for control in (False,True):
        options.VALUES["confirm_item_use"]=1
        f=ctx.ask("turn",actions=g.legal_actions(me))
        ctx.cursor=("hand",0)
        key(ctx,"affirm",control);assert ctx.touch_confirmation and not f.done()
        key(ctx,"cancel",control);assert not f.done() and len(me.hand)==3
        key(ctx,"affirm",control);assert ctx.touch_confirmation and not f.done()
        if os.environ.get("V71_CAPTURE") and control:
            ctx.draw();pygame.image.save(ctx.canvas,os.path.join(os.environ["V71_CAPTURE"],f"trainer-confirm-{portrait}-{mode}.png"))
        key(ctx,"affirm",control);assert f.done() and f.result().card.name=="Bill"
    # Engine consumes only after explicit confirmation.
    await g.perform(me,f.result());assert not any(c.name=="Bill" for c in me.hand)
    assert any(c.name=="Bill" for c in me.discard)
    f=ctx.ask("turn",actions=g.legal_actions(me));ctx.cursor=("hand",0)
    key(ctx,"affirm",True);assert ctx.aim and not f.done()
    key(ctx,"affirm",True);assert ctx.touch_confirmation and not f.done()
    key(ctx,"cancel",True);assert ctx.aim and not f.done() and me.active.damage==20
    key(ctx,"affirm",True);key(ctx,"affirm",True)
    assert f.done() and f.result().card.name=="Potion"
    await g.perform(me,f.result());assert me.active.damage==0
    # Option off sends an ordinary legal action immediately.
    options.VALUES["confirm_item_use"]=0
    me.hand=[card("Bill")];g.update()
    f=ctx.ask("turn",actions=g.legal_actions(me));ctx.cursor=("hand",0)
    key(ctx,"affirm",True);assert f.done() and not ctx.touch_confirmation
    options.VALUES["confirm_item_use"]=1
    # Option OFF preserves Basic picker while allowing explicit View Hand.
    g.phase="setup"
    opts=[SimpleNamespace(id=me.active.card.uid, card=me.active.card)]
    options.VALUES["review_opening_hand"]=0
    hand=[card("Pikachu"),card("Fire Energy")]
    me.hand=hand
    f=ctx.ask("bench",basics=[hand[0]])
    assert ctx.selection_review is None and isinstance(ctx.menu,duel.DZ.SetupPicker)
    key(ctx,"start",True);assert ctx.selection_review=="hand"
    key(ctx,"cancel",True);assert ctx.selection_review is None
    key(ctx,"affirm",True);assert f.done()
    options.VALUES["review_opening_hand"]=1
    print("PASS V71",portrait,mode,"full hand Active/Bench; nonbasic rejection; Trainer confirm/cancel; target item; OFF flow",flush=True)

async def main():
    for portrait in (False,True):
        for mode in (0,1,2):
            ctx,g,me,opp=await opening(portrait,mode,"touch")
            await trainers(ctx,g,me,opp,portrait,mode)
    options.VALUES["confirm_item_use"]=0
    options.VALUES["review_opening_hand"]=0
    options.save()
    options.VALUES.update(options.DEFAULTS);options.load()
    assert options.VALUES["confirm_item_use"]==0 and options.VALUES["review_opening_hand"]==0
    print("PASS saved independent choices reload")
asyncio.run(main())
