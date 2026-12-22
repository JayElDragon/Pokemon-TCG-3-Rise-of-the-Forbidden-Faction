"""Native pygame duel selection regression using real engine setup/KO, touch and mapped keys."""
import asyncio, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("ANDROID_PRIVATE", str(Path(tempfile.gettempdir()) / "TCG3-Selection-Test-Profile"))
Path(os.environ["ANDROID_PRIVATE"]).mkdir(exist_ok=True)
os.chdir(ROOT/"game")
sys.path.insert(0,str(ROOT/"game"))
import pygame
pygame.init()
screen = pygame.display.set_mode((640,576))
import duel, duel_zoom as DZ, tcg_decks, board_gbc as B, key_mappings as K
from tcg.cards import BY_NAME, Obj
from tcg.engine import Game, Mon, make_card
from tcg import text as T
duel.SPEED=0

def card(n):return make_card(BY_NAME[n])
class Opp:
    async def choose(self,g,p,prompt): return prompt.options[0].id
    async def setup_bench(self,g,p,basics): return [c.uid for c in basics[:5]]

def key(ctx, name):
    ctx.update([pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[name][0])])
def tap(ctx, pos):
    ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)])
def menu_tap(ctx, rect):
    tap(ctx,(ctx.layout.MID_X+rect.centerx,rect.centery))
def capture(ctx,name):
    ctx.draw()
    path=os.environ.get("SELECTION_CAPTURE")
    if path:
        p=Path(path);p.mkdir(parents=True,exist_ok=True)
        pygame.image.save(ctx.canvas,str(p/f"{name}-{ctx.layout.CANVAS[0]}.png"))
def snapshot(ctx):
    g=ctx.game
    return tuple((tuple(c.uid for c in p.hand),p.active.id if p.active else None,
                  tuple(m.id for m in p.bench), tuple(c.uid for c in p.prizes),
                  tuple(c.uid for c in p.discard)) for p in g.players)
async def ready(ctx, mode, kind=None):
    for _ in range(50):
        if ctx.mode==mode and (kind is None or ctx.req["prompt"].kind==kind):return
        await asyncio.sleep(0)
    raise AssertionError((ctx.mode,kind))
async def run(layout):
    td=tcg_decks.STARTERS
    phase=SimpleNamespace(duel={"player_deck":td["grass"][1],"opponent_deck":td["fire"][1],"opponent_name":"Tyler"})
    ctx=duel.Context(screen,phase)
    ctx.start();ctx.task.cancel()
    try:await ctx.task
    except asyncio.CancelledError:pass
    ctx.intro=None;ctx.outro=None;ctx.banner=None;ctx.coin=None
    ctx.layout=layout;ctx.canvas=ctx.screen=pygame.Surface(layout.CANVAS).convert()
    ctx.mid=ctx.canvas.subsurface((layout.MID_X,0,640,576))
    g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),Opp()])
    me,opp=g.players
    opening=["Bulbasaur","Potion","Fire Energy","Charmander","Bill","Water Energy","Bulbasaur"]
    me.deck[-7:]=[card(n) for n in reversed(opening)]
    opp.deck[-7:]=[card(n) for n in reversed(["Pikachu","Potion","Fire Energy","Eevee","Bill","Water Energy","Pikachu"])]
    setup=asyncio.create_task(g.setup())
    await ready(ctx,"call");key(ctx,"affirm")
    await ready(ctx,"prompt","setup-active")
    assert ctx.selection_review=="hand"
    assert [e.card.name for e in ctx.review_menu.entries]==opening
    assert len(ctx.review_menu.entries)==7 and len(ctx.menu.cards)==2
    old=ctx.menu;future=ctx.future;state=snapshot(ctx)
    capture(ctx,"opening-full-hand")
    key(ctx,"down");assert ctx.review_menu.index==1
    menu_tap(ctx,ctx.review_menu.rows[-1][1])
    assert ctx.review_menu.index==6 and not future.done() and snapshot(ctx)==state
    key(ctx,"affirm");assert ctx.selection_review is None and ctx.menu is old and not future.done()
    capture(ctx,"opening-active-choice")
    old_index=old.index
    menu_tap(ctx,ctx.selection_review_rect());assert ctx.selection_review=="hand"
    menu_tap(ctx,duel.SELECTION_REVIEW_RECT);assert ctx.menu is old and old.index==old_index
    key(ctx,"affirm");await ready(ctx,"bench")
    assert ctx.selection_review=="hand" and len(ctx.review_menu.entries)==6
    assert all(c.kind in {"pokemon","energy","trainer"} for c in me.hand)
    future=ctx.future;old=ctx.menu;state=snapshot(ctx)
    key(ctx,"start");assert ctx.selection_review is None
    key(ctx,"left");key(ctx,"affirm")
    picked=set(old.picked);i=old.index
    key(ctx,"start");capture(ctx,"opening-bench-review")
    key(ctx,"cancel");assert ctx.menu is old and old.index==i and old.picked==picked
    assert snapshot(ctx)==state and not future.done()
    # Choose Done through actual touch; original picker accepts the exact chosen UIDs.
    menu_tap(ctx,old.done_rect);await setup
    assert {m.card.uid for m in me.bench}==picked
    # Create a true KO path with two remaining bench candidates and genuine prize.
    me.bench=[Mon(card("Pikachu"),1),Mon(card("Eevee"),1)]
    me.bench[1].energy=[card("Lightning Energy")]
    old_active=me.active
    g.current=opp;g.turn=5;g.phase="main"
    old_active.damage=old_active.max_hp
    ko=asyncio.create_task(g.handle_kos(opp))
    await ready(ctx,"prompt","promote")
    assert me.active is None and not ko.done()
    old=ctx.menu;future=ctx.future;state=snapshot(ctx)
    capture(ctx,"replacement-choice")
    key(ctx,"down");index=old.index;chosen=old.current.mon
    menu_tap(ctx,ctx.selection_review_rect())
    assert ctx.selection_review=="board" and ctx.menu is old
    capture(ctx,"replacement-board-review")
    key(ctx,"right");tap(ctx,B.R(ctx.layout.OPP_ACTIVE).center)
    assert not future.done() and me.active is None and snapshot(ctx)==state
    # Tapping any Pokémon/empty gameplay area while reviewing is read-only.
    tap(ctx,B.R(ctx.layout.END_BTN).center);assert snapshot(ctx)==state and not future.done()
    tap(ctx,B.R(ctx.layout.LOG_BOX).center)
    assert ctx.selection_review is None and ctx.menu is old and old.index==index
    key(ctx,"start");key(ctx,"cancel")
    assert ctx.menu is old and old.index==index and not future.done()
    key(ctx,"affirm");await ko
    assert me.active is chosen and chosen not in me.bench and old_active.card in me.discard
    # Normal retreat target picker remains parked, no action while viewing.
    me.active=Mon(card("Pikachu"),1);me.active.energy=[card("Lightning Energy")]
    me.bench=[Mon(card("Eevee"),1),Mon(card("Bulbasaur"),1)]
    g.current=me;g.turn=6;g.phase="main"
    actions=g.legal_actions(me)
    f=ctx.ask("turn",actions=actions)
    ctx.open_sub("Retreat");old=ctx.top()[1]
    assert old.entries
    key(ctx,"down");chosen_index=old.index
    key(ctx,"start");capture(ctx,"retreat-board-review")
    assert ctx.selection_review=="board"
    key(ctx,"cancel");assert ctx.top()[1] is old and old.index==chosen_index and not f.done()
    key(ctx,"cancel");assert ctx.top() is None and not f.done()
    # Real controller mappings use key aliases; review does not finish engine request.
    ctx.open_mon(me.active)
    assert isinstance(ctx.top()[1],DZ.AttackPicker)
    old=ctx.top()[1];index=old.index
    key(ctx,"start");assert ctx.selection_review=="board"
    key(ctx,"affirm");assert ctx.top()[1] is old and old.index==index and not f.done()
    ctx.answer(None)
    for kind in ("retrievalCost","retrievalEnergy","target"):
        # Engine's real ask future is parked while the player checks public board.
        opts=[Obj(id="1",card=card("Fire Energy")),Obj(id="cancel",label=("opt.none",{}))]
        task=asyncio.create_task(g.ask(me,dict(kind=kind,title="prompt.discard1.title",
                                              text="prompt.q.discardK",params={"k":1,"n":1,"c":None},options=opts)))
        await ready(ctx,"prompt",kind)
        old=ctx.menu;future=ctx.future;state=snapshot(ctx)
        key(ctx,"start");key(ctx,"cancel")
        assert ctx.menu is old and not future.done() and snapshot(ctx)==state
        tap(ctx,(ctx.layout.MID_X+10,20))  # outside/card-preview tap is not Cancel
        assert not future.done()
        if kind.startswith("retrieval"):
            key(ctx,"cancel");assert await task is None
        else:
            key(ctx,"cancel");assert not future.done()
            key(ctx,"affirm");assert await task=="1"
    print("PASS actual setup/KO/retreat/attack read-only review",layout.CANVAS,flush=True)

async def main():
    for layout in (duel.WIDE_LAYOUT,duel.PORTRAIT_LAYOUTS[1],duel.PORTRAIT_LAYOUTS[2]):
        await run(layout)
asyncio.run(main())
