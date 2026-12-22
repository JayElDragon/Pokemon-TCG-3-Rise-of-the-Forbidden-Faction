"""V68 portrait size/control layout and opponent public-card reader regression."""
import asyncio, json, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
profile = tempfile.TemporaryDirectory(prefix="TCG3-size-review-")
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=profile.name)
os.chdir(ROOT/"game");sys.path.insert(0,str(ROOT/"game"))
import pygame
pygame.init()
pygame.display.set_mode((1080,2400))
import display, controls, options, player, start_menu, title_screen, duel, duel_zoom as DZ, tcg_decks, board_gbc as B
import key_mappings as K
from tcg.cards import BY_NAME, Obj
from tcg.engine import Game, Mon, make_card
screen=display.init()
controls.install()
def window(size):
    display._state["window"]=pygame.display.set_mode(size)
    display._layout()
def screenshot(name):
    folder=os.environ.get("PORTRAIT_SIZE_CAPTURE")
    if folder:
        path=Path(folder);path.mkdir(exist_ok=True,parents=True)
        pygame.image.save(display._state["window"],str(path/(name+".png")))
def card(name):return make_card(BY_NAME[name])
def key(name):return pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[name][0])

# Verify all previous saved options retain their exact percentage and new ones persist.
for i,pct in enumerate(display.LEGACY_PORTRAIT_SIZES):
    Path(options.OPTIONS_FILE).write_text(json.dumps({"portrait_size":i,"wide16":1}),encoding="utf8")
    options.VALUES.update(options.DEFAULTS);options.load()
    assert options.label("portrait_size")==f"{pct}%"
    options.save();saved=json.loads(Path(options.OPTIONS_FILE).read_text())
    assert saved["portrait_size_version"]==2
    options.VALUES.update(options.DEFAULTS);options.load()
    assert options.label("portrait_size")==f"{pct}%"
options.VALUES.update(options.DEFAULTS)
controls.CUSTOM.clear();controls.set_mode(0)
for size in ((360,480),(720,960),(1080,1920),(1080,2400),(1440,3200),(900,1200)):
    window(size)
    assert display.eff_mode()==3
    widths=[]
    for i,pct in enumerate(display.PORTRAIT_SIZES):
        options.VALUES["portrait_size"]=i;options.apply()
        controls.set_mode(0)
        display.set_canvas(None);rect=display.picture_rect().copy()
        widths.append(rect.w)
        assert rect.w/rect.h > 1.10 and rect.w/rect.h < 1.12
        assert pygame.Rect((0,0),size).contains(rect)
        L=controls.layout()
        assert not L["_over"]
        for name in controls.NAMES:
            r=L[name][1]
            assert pygame.Rect((0,0),size).contains(r),(size,pct,name,r)
            assert not r.colliderect(rect),(size,pct,name,r,rect)
            assert r.top > rect.bottom,(size,pct,name,r,rect)
        # Every portrait phase uses the same 10:9 canvas geometry if it has
        # a 640x576 surface. Wider menus keep the same shell/controls.
        compact=pygame.Surface((640,576))
        display.set_canvas(compact);assert display.picture_rect()==rect
        for canvas in ((768,576),(1024,576)):
            display.set_canvas(pygame.Surface(canvas));r=display.picture_rect()
            assert display.portrait_slot(size).contains(r),(rect,r)
            assert all(controls.layout()[n][1]==L[n][1] for n in controls.NAMES)
            assert not any(r.colliderect(L[n][1]) for n in controls.NAMES)
            x,y=display._to_game(r.center);assert abs(x-canvas[0]//2)<=canvas[0]/r.w+1 and abs(y-canvas[1]//2)<=canvas[1]/r.h+1,(size,canvas,r,x,y)
        display.set_canvas(None)
    assert all(b>a for a,b in zip(widths,widths[1:])),(size,widths)
    print("PASS seven live portrait slot sizes and controls",size,widths)
# Open real start-menu Options, change the size by actual mapped control and
# capture the live game picture at both ends. It stays the same after reload.
window((1080,2400));options.VALUES.update(options.DEFAULTS);options.VALUES["touch"]=0;options.apply()
ph=SimpleNamespace(game_phase="start_menu",set_game_phase=lambda p: None)
title=title_screen.Context(screen,ph)
start=start_menu.Context(screen,ph,title,player.PlayerData(),False)
for _ in range(20):
    if start.entries[start.index][0]=="options":break
    start.update([key("down")])
start.update([key("affirm")])
assert start.mode=="options"
P=start.opts;keys=[k for k,n in P.OPTIONS]
assert P.option_paged() and len(P.option_page_indices())==7
def option_tap(r):
    start.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=r.center)])
option_tap(P.OPTION_NEXT);assert P.option_page_indices().start==7
option_tap(P.OPTION_NEXT);assert P.option_page_indices().start==14
option_tap(P.OPTION_PREV);assert P.option_page_indices().start==7
for _ in range(25):
    if P.OPTIONS[P.option_index][0]=="portrait_size":break
    start.update([key("down")])
assert P.OPTIONS[P.option_index][0]=="portrait_size"
for _ in range(10):start.update([key("left")])
display.present();small=display.picture_rect().copy();screenshot("vertical-picture-70")
assert options.label("portrait_size")=="70%"
for _ in range(10):start.update([key("right")])
display.present();large=display.picture_rect().copy();screenshot("vertical-picture-100")
assert options.label("portrait_size")=="100%" and large.w==1080 and abs(small.w-756)<=1
start.update([key("cancel")])
options.VALUES.update(options.DEFAULTS);options.load()
assert options.label("portrait_size")=="100%"
print("PASS real title Options controls, live preview and persistence", small,large)

class Opp:
    async def choose(self,g,p,prompt):return prompt.options[0].id
    async def setup_bench(self,g,p,basics):return [c.uid for c in basics[:5]]
async def opponent_read(layout):
    td=tcg_decks.STARTERS
    phase=SimpleNamespace(duel={"player_deck":td["grass"][1],"opponent_deck":td["fire"][1],"opponent_name":"Tyler"})
    ctx=duel.Context(screen,phase);ctx.start();ctx.task.cancel()
    try:await ctx.task
    except asyncio.CancelledError:pass
    ctx.layout=layout;ctx.canvas=ctx.screen=pygame.Surface(layout.CANVAS).convert()
    ctx.mid=ctx.canvas.subsurface((layout.MID_X,0,640,576));ctx.intro=ctx.coin=ctx.banner=None
    g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),Opp()])
    me,opp=g.players;g.phase="main";g.current=me;g.turn=7
    me.active=Mon(card("Pikachu"),1);opp.active=Mon(card("Venusaur"),1)
    opp.bench=[Mon(card("Eevee"),1),Mon(card("Bulbasaur"),1)]
    opp.discard=[card("Potion"),card("Fire Energy")]
    opp.hand=[card("Professor Oak")];opp.deck=[card("Charizard")];opp.prizes=[card("Blastoise")]
    opp.active.energy=[card("Grass Energy")]
    future=ctx.ask("turn",actions=g.legal_actions(me))
    def snapshot():
        return tuple(tuple(c.uid for c in q) for q in (opp.hand,opp.deck,opp.prizes,opp.discard))
    before=snapshot()
    def view_is(mon):
        menu=ctx.top()[1];assert isinstance(menu,DZ.CardView)
        assert menu.cards[menu.index][1] is mon and not menu.available_power()
        assert all(c.uid not in before[0]+before[1]+before[2] for c,m,h,r in menu.cards)
    for mon,r in [(opp.active,layout.OPP_ACTIVE), *((m,ctx.bench_slot(1,i)) for i,m in enumerate(opp.bench))]:
        # Physical D-pad target graph contains every face-up enemy card.
        assert ("mon",mon.id) in dict(ctx.targets())
        ctx.cursor=("mon",mon.id);ctx.update([key("select")]);view_is(mon)
        ctx.update([key("cancel")]);assert not future.done()
        ctx.cursor=("mon",mon.id);ctx.update([key("affirm")]);view_is(mon)
        ctx.update([key("cancel")])
        # An actual held touch (duration > threshold) still opens the same
        # read-only view on the down event, never triggers a move on release.
        pos=B.R(r).center
        ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)])
        view_is(mon)
        pygame.time.delay(470)
        ctx.update([pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=pos)])
        view_is(mon);assert not future.done() and snapshot()==before
        ctx.update([key("cancel")])
    # The shared Stadium is readable regardless of who played it.
    for owner in (0,1):
        g.stadium=Obj(card=card("No Removal Gym"),owner=owner)
        ctx.draw()
        rect=ctx.stadium_slot(g.stadium)
        assert ("stadium",) in dict(ctx.targets())
        for b in ("select","affirm"):
            ctx.cursor=("stadium",);ctx.update([key(b)])
            menu=ctx.top()[1];assert isinstance(menu,DZ.CardView) and menu.cards[0][0] is g.stadium.card
            ctx.update([key("cancel")])
        pos=B.R(rect).center
        ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)])
        assert isinstance(ctx.top()[1],DZ.CardView) and ctx.top()[1].cards[0][0] is g.stadium.card
        pygame.time.delay(470)
        ctx.update([pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=pos)])
        assert ctx.top()[1].cards[0][0] is g.stadium.card and not future.done()
        if layout.compact and owner==1:
            # Present a single freshly drawn frame, just as main.py does.
            # The event fixture above draws several frames without presenting,
            # so discard their queued HD overlays before capturing evidence.
            display._state["hd"]=[]
            ctx.draw()
            display.set_canvas(ctx.canvas)
            display.present();screenshot("opponent-stadium-reader")
            display.set_canvas(None)
        ctx.update([key("cancel")])
    # Tap a hidden stack / hand indicator: no hidden card reader is opened.
    for r in (B.pile_rects(layout.OPP_PILES)[0],layout.OPP_HAND):
        ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=B.R(r).center)])
        assert ctx.top() is None and not future.done()
    # Discard is public, and opens full real card info from both control paths.
    ctx.cursor=("discard",1);ctx.update([key("select")]);assert ctx.top()[0]=="discard"
    ctx.update([key("affirm")]);assert isinstance(ctx.top()[1],DZ.CardView)
    assert ctx.top()[1].cards[0][0] in opp.discard
    assert snapshot()==before and not future.done()
    print("PASS opponent active/bench/stadium A + SELECT + held touch, discard; hidden piles never readable",layout.CANVAS)
async def main():
    for layout in (duel.WIDE_LAYOUT,duel.PORTRAIT_LAYOUTS[2]):await opponent_read(layout)
asyncio.run(main())
