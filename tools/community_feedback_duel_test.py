"""Real pygame duel/engine regression for V68 touch safety and visible mulligans."""
import asyncio, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("ANDROID_PRIVATE", tempfile.mkdtemp(prefix="TCG3-v68-"))
os.chdir(ROOT/"game")
sys.path.insert(0,str(ROOT/"game"))
import pygame
pygame.init()
screen=pygame.display.set_mode((640,576))
import duel, duel_zoom as DZ, tcg_decks, board_gbc as B, key_mappings as K
from tcg.cards import BY_NAME, Obj
from tcg.engine import Game, Mon, make_card
from tcg import engine
duel.SPEED=0
def card(n):return make_card(BY_NAME[n])
def key(ctx,name):ctx.update([pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[name][0])])
def tap(ctx,pos):ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos),
                             pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=pos)])
def midtap(ctx,rect):tap(ctx,rect.move(ctx.layout.MID_X,0).center)
def capture(ctx,name):
    folder=os.environ.get("COMMUNITY_CAPTURE")
    if folder:
        path=Path(folder);path.mkdir(exist_ok=True,parents=True)
        ctx.draw()
        pygame.image.save(ctx.canvas,str(path/f"{name}-{ctx.layout.CANVAS[0]}.png"))
class Opp:
    async def choose(self,g,p,prompt):return prompt.options[0].id
    async def setup_bench(self,g,p,basics):return [c.uid for c in basics[:5]]
async def ready(ctx,mode,kind=None):
    for i in range(150):
        if ctx.mode==mode and (kind is None or ctx.req["prompt"].kind==kind):return
        await asyncio.sleep(0)
    raise AssertionError((ctx.mode,mode,kind))
async def context(layout):
    td=tcg_decks.STARTERS
    data=SimpleNamespace(duel={"player_deck":td["grass"][1],"opponent_deck":td["fire"][1],"opponent_name":"Tyler"})
    ctx=duel.Context(screen,data)
    ctx.start();ctx.task.cancel()
    try:await ctx.task
    except asyncio.CancelledError:pass
    ctx.intro=ctx.outro=ctx.banner=ctx.coin=None
    ctx.layout=layout;ctx.canvas=ctx.screen=pygame.Surface(layout.CANVAS).convert()
    ctx.mid=ctx.canvas.subsurface((layout.MID_X,0,640,576))
    return ctx
async def touch(layout):
    ctx=await context(layout)
    td=tcg_decks.STARTERS
    g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),Opp()])
    me,opp=g.players;g.phase="main";g.current=me;g.turn=7
    me.active=Mon(card("Pikachu"),1);opp.active=Mon(card("Eevee"),1)
    me.bench=[Mon(card("Bulbasaur"),1)]
    me.hand=[card("Bill"),card("Lightning Energy"),card("Charmander")]
    g.update()
    future=ctx.ask("turn",actions=g.legal_actions(me))
    assert not future.done()
    # FIRST tap on Bill always opens full read-only CardView, not the engine.
    tap(ctx,B.R(ctx.hand_rect(0,len(me.hand))).center)
    assert isinstance(ctx.top()[1],DZ.CardView) and not future.done()
    menu=ctx.top()[1]
    assert menu.cards[menu.index][0].name=="Bill"
    capture(ctx,"tap-reads-bill")
    midtap(ctx,menu.panel_rect);assert not future.done()
    midtap(ctx,menu.back_rect);assert ctx.top() is None and not future.done()
    tap(ctx,B.R(ctx.hand_rect(0,len(me.hand))).center)
    midtap(ctx,ctx.top()[1].use_rect)
    assert ctx.touch_confirmation and not future.done()
    midtap(ctx,duel.TOUCH_CANCEL_RECT);assert not future.done() and me.hand[0].name=="Bill"
    tap(ctx,B.R(ctx.hand_rect(0,len(me.hand))).center);midtap(ctx,ctx.top()[1].use_rect)
    midtap(ctx,duel.TOUCH_CONFIRM_RECT)
    assert future.done() and future.result().card.name=="Bill"
    # Touch Energy: read first; then choose target; confirm remains explicit.
    future=ctx.ask("turn",actions=g.legal_actions(me))
    ctx.cursor=("hand",1)
    tap(ctx,B.R(ctx.hand_rect(1,len(me.hand))).center)
    assert isinstance(ctx.top()[1],DZ.CardView)
    midtap(ctx,ctx.top()[1].use_rect)
    assert ctx.aim and not future.done()
    tap(ctx,B.R(ctx.layout.YOU_ACTIVE).center)
    assert ctx.touch_confirmation and not future.done()
    capture(ctx,"touch-confirm-energy")
    midtap(ctx,duel.TOUCH_CANCEL_RECT)
    assert not future.done() and ctx.aim and not ctx.touch_confirmation
    tap(ctx,B.R(ctx.layout.YOU_ACTIVE).center)
    midtap(ctx,duel.TOUCH_CONFIRM_RECT)
    assert future.done() and future.result().card.name=="Lightning Energy"
    # Keyboard controller mappings still commit exactly as before.
    future=ctx.ask("turn",actions=g.legal_actions(me))
    ctx.cursor=("hand",0)
    key(ctx,"affirm");assert ctx.touch_confirmation and not future.done()
    key(ctx,"cancel");assert not future.done()
    key(ctx,"affirm");key(ctx,"affirm");assert future.done() and future.result().card.name=="Bill"
    # Selection list first row and repeated taps should never answer directly.
    p=Obj(kind="target", title="prompt.gen.title", text="", options=[
        Obj(id="1",card=me.hand[0]),Obj(id="2",card=me.hand[1])])
    future=ctx.ask("prompt",prompt=p)
    ctx.draw();r=ctx.menu.rows[0][1]
    midtap(ctx,r);midtap(ctx,r)
    assert not future.done()
    midtap(ctx,duel.LIST_CONFIRM_RECT);assert future.result()=="1"
    print("PASS read-only first touch, explicit play, target confirm/cancel, list selection, mapped controller",layout.CANVAS)
async def mulligan(layout):
    ctx=await context(layout)
    td=tcg_decks.STARTERS
    g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),Opp()],
                    hooks={"on_mulligan":ctx.on_mulligan})
    me,opp=g.players
    me.deck=[card("Bulbasaur")]+[card("Potion") for _ in range(59)]
    opp.deck=[card("Pikachu")]+[card("Potion") for _ in range(59)]
    saved_shuffle=engine.shuffle
    # Force each failed hand to get a Basic on its next seven-card draw;
    # test fixture only. The actual engine performs its normal shuffle path.
    calls=[]
    def deterministic_shuffle(deck):
        calls.append(deck)
        i=next(i for i,c in enumerate(deck) if engine.is_basic(c))
        deck.append(deck.pop(i));return deck
    engine.shuffle=deterministic_shuffle
    try:
        setup=asyncio.create_task(g.setup())
        await ready(ctx,"call");key(ctx,"affirm")
        await ready(ctx,"mulligan")
        assert ctx.req["side"]==0 and len(ctx.req["cards"])==7
        assert not any(engine.is_basic(c) for c in ctx.req["cards"])
        ctx.draw();midtap(ctx,ctx.menu.rows[0][1]);assert not setup.done() and ctx.mode=="mulligan"
        capture(ctx,"no-basic-mulligan")
        midtap(ctx,duel.MULLIGAN_RECT)
        await ready(ctx,"mulligan")
        assert ctx.req["side"]==1
        midtap(ctx,duel.MULLIGAN_RECT)
        await ready(ctx,"prompt","setup-active")
        assert len(calls)==2 and len(me.hand)==len(opp.hand)==7
        # Tap active card selects only; explicit Confirm advances setup.
        key(ctx,"start");picker=ctx.menu
        midtap(ctx,picker.rects[0]);assert ctx.mode=="prompt" and not setup.done()
        midtap(ctx,picker.done_rect)
        await setup
        assert me.active.card.name=="Bulbasaur" and opp.active.card.name=="Pikachu"
        assert len(me.prizes)==len(opp.prizes)==6
        print("PASS matched no-Basic hands show mulligan; no bonus; player confirms legal Active",layout.CANVAS)
        # A valid player hand and two failed opponent hands: choose exactly one extra.
        ctx=await context(layout)
        g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),Opp()],
                        hooks={"on_mulligan":ctx.on_mulligan})
        me,opp=g.players
        me.deck=[card("Potion") for _ in range(59)]+[card("Bulbasaur")]
        opp.deck=[card("Pikachu")]+[card("Potion") for _ in range(59)]
        calls.clear()
        def two_fail(deck):
            calls.append(deck)
            if len(calls)==2: return deterministic_shuffle(deck)
            return deck
        engine.shuffle=two_fail
        setup=asyncio.create_task(g.setup())
        await ready(ctx,"call");key(ctx,"affirm")
        await ready(ctx,"mulligan");assert ctx.req["side"]==1
        midtap(ctx,duel.MULLIGAN_RECT)
        await ready(ctx,"mulligan");assert ctx.req["side"]==1
        midtap(ctx,duel.MULLIGAN_RECT)
        await ready(ctx,"mulligan-bonus")
        assert ctx.req["maximum"]==2 and len(me.hand)==7
        ctx.draw();capture(ctx,"optional-mulligan-bonus")
        midtap(ctx,ctx.menu.rows[1][1])
        assert len(me.hand)==7 and ctx.mode=="mulligan-bonus"
        midtap(ctx,duel.LIST_CONFIRM_RECT)
        await ready(ctx,"prompt","setup-active")
        assert len(me.hand)==8 and len(opp.hand)==7
        key(ctx,"start");key(ctx,"affirm");await setup
        print("PASS two unmatched mulligans award player up to two; selects exactly one",layout.CANVAS)
    finally:
        engine.shuffle=saved_shuffle
async def main():
    for layout in (duel.WIDE_LAYOUT,duel.PORTRAIT_LAYOUTS[2]):
        await touch(layout)
        await mulligan(layout)
asyncio.run(main())
