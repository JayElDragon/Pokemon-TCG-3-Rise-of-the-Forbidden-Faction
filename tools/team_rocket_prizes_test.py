"""V71 Here Comes Team Rocket! real duel-engine + pygame renderer/UI regression."""
import asyncio, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
profile=tempfile.TemporaryDirectory(prefix="TCG3-team-rocket-")
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=profile.name)
os.chdir(ROOT/"game");sys.path.insert(0,str(ROOT/"game"))
import pygame
pygame.init(); screen=pygame.display.set_mode((640,576))
import duel, duel_zoom as DZ, tcg_decks, board_gbc as B, key_mappings as K
from tcg.cards import BY_NAME, Obj
from tcg.engine import Game, Mon, make_card
duel.SPEED=0

def card(name): return make_card(BY_NAME[name])
def key(ctx, name): ctx.update([pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[name][0])])
def tap(ctx,pos):
    ctx.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos),
                pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=pos)])
def midtap(ctx,rect): tap(ctx,rect.move(ctx.layout.MID_X,0).center)
def capture(ctx, name):
    dest=os.environ.get("TEAM_ROCKET_CAPTURE")
    if dest:
        path=Path(dest); path.mkdir(parents=True,exist_ok=True)
        pygame.image.save(ctx.canvas,str(path/("%s-%d.png"%(name,ctx.layout.CANVAS[0]))))
class Opp:
    async def choose(self,g,p,prompt):
        self.prompt=prompt
        return prompt.options[-1].id
    async def setup_bench(self,g,p,basics): return []

async def context(layout):
    td=tcg_decks.STARTERS
    data=SimpleNamespace(duel={"player_deck":td["grass"][1],"opponent_deck":td["fire"][1],"opponent_name":"Tyler"})
    ctx=duel.Context(screen,data);ctx.start();ctx.task.cancel()
    try: await ctx.task
    except asyncio.CancelledError: pass
    ctx.intro=ctx.outro=ctx.banner=ctx.coin=None
    ctx.layout=layout;ctx.canvas=ctx.screen=pygame.Surface(layout.CANVAS).convert()
    ctx.mid=ctx.canvas.subsurface((layout.MID_X,0,640,576))
    oppctl=Opp()
    g=ctx.game=Game([td["grass"][1],td["fire"][1]],[duel.HumanController(ctx),oppctl],hooks={"on_prize":ctx.on_prize})
    me,opp=g.players; g.phase="main";g.current=me;g.turn=7
    me.active=Mon(card("Pikachu"),1);opp.active=Mon(card("Eevee"),1)
    me.prizes=[card("Bulbasaur"),card("Fire Energy"),card("Potion")]
    opp.prizes=[card("Charmander"),card("Bill"),card("Water Energy")]
    me.hand=[make_card("base5-15"),card("Lightning Energy")];opp.hand=[card("Chansey")]
    me.deck=[card("Pidgey")];opp.deck=[card("Wartortle")]
    g.prize_count=3
    g.update()
    return ctx,g,oppctl

def public(ctx,g, visible):
    cards=[row[0] for row in ctx.board_cards()]
    for p in g.players:
        assert all((c in cards)==visible for c in p.prizes)
    assert not any(c in cards for p in g.players for c in p.hand+p.deck)
    prizes=[k for k,r in ctx.targets() if k[0]=="prize"]
    assert len(prizes)==(sum(len(p.prizes) for p in g.players) if visible else 0)
    check=ctx.check_entries()
    prize_entries=[e.card for e in check if " Prize " in e.text] if all(hasattr(e,"text") for e in check) else [e.card for e in check if e.card in g.players[0].prizes+g.players[1].prizes]
    assert len(prize_entries)==len(prizes)

def slot_bytes(ctx, panel, i):
    r=B.R(B.prize_slot(panel,i)).inflate(-6,-6)
    return pygame.image.tobytes(ctx.canvas.subsurface(r),"RGB")

async def run(layout, print_id):
    ctx,g,oppctl=await context(layout);me,opp=g.players
    me.hand[0]=make_card(print_id)
    assert not g.prizes_face_up
    public(ctx,g,False)
    future=ctx.ask("turn",actions=g.legal_actions(me)); ctx.draw()
    capture(ctx,"before-hidden")
    slots=[(ctx.layout.YOU_PRIZES,i) for i in range(3)]+[(ctx.layout.OPP_PRIZES,i) for i in range(3)]
    hidden=[slot_bytes(ctx,r,i) for r,i in slots]
    assert len({hidden[i] for i in range(3)})==1
    assert len({hidden[i] for i in range(3,6)})==1

    # Actually choose the card through the human UI and execute the legal engine action.
    ctx.cursor=("hand",0);key(ctx,"affirm")
    assert ctx.touch_confirmation and not future.done()
    key(ctx,"affirm")
    assert future.done()
    act=future.result(); assert act.card.id==print_id and act.tkind=="teamRocket"
    got=act.card; await g.perform(me,act); assert g.prizes_face_up and got in me.discard and got not in me.hand
    public(ctx,g,True)
    ctx.ask("turn",actions=g.legal_actions(me));ctx.draw()
    capture(ctx,"both-piles-revealed")
    assert all(slot_bytes(ctx,r,i)!=before for (r,i),before in zip(slots,hidden))
    # Touch on an opponent prize, then keyboard Select on own prize, use real read-only CardView.
    tap(ctx,B.R(B.prize_slot(ctx.layout.OPP_PRIZES,1)).center)
    assert ctx.top() and isinstance(ctx.top()[1],DZ.CardView)
    assert ctx.top()[1].cards[ctx.top()[1].index][0] is opp.prizes[1]
    ctx.draw();capture(ctx,"board-public-prize-inspection")
    key(ctx,"cancel");ctx.cursor=("prize",0,1);key(ctx,"select")
    assert isinstance(ctx.top()[1],DZ.CardView)
    assert ctx.top()[1].cards[ctx.top()[1].index][0] is me.prizes[1]
    key(ctx,"cancel")
    # KO award goes through the real engine prompt and real UI. Index 1 is chosen, not simply first.
    target=me.prizes[1]; task=asyncio.create_task(g.take_prize(me))
    for _ in range(100):
        if ctx.mode=="prompt":break
        await asyncio.sleep(0)
    assert isinstance(ctx.menu,DZ.PrizePicker) and ctx.menu.face_up
    assert all(o.card is c and not o.back for o,c in zip(ctx.req["prompt"].options,me.prizes))
    ctx.menu.t0=pygame.time.get_ticks()-700;ctx.draw(); capture(ctx,"face-up-picker")
    midtap(ctx,ctx.menu.rects[1]);assert ctx.menu.chosen is None and ctx.menu.index==1
    midtap(ctx,duel.LIST_CONFIRM_RECT);assert ctx.menu.chosen==1
    ctx.menu.t_pick=pygame.time.get_ticks()-2000;ctx.update([])
    await asyncio.wait_for(task,3)
    assert target in me.hand and target not in me.prizes and len(me.prizes)==2
    # Opponent's selection is public to the controller only after reveal; take last.
    old=opp.prizes[-1]; await g.take_prize(opp)
    assert old in opp.hand and old not in opp.prizes and len(opp.prizes)==2
    assert all(o.card and not o.back for o in oppctl.prompt.options)
    await g.checkup(me)
    assert g.prizes_face_up
    g.current=opp;g.turn+=1;g.phase="main"
    public(ctx,g,True)
    ctx.draw();capture(ctx,"after-both-prizes-taken-next-turn")
    # The opponent can use either printing and still makes both piles public.
    other,h,otherctl=await context(layout)
    om,oo=h.players;h.current=oo;oo.hand.append(make_card(print_id))
    enemy_trainer=next(a for a in h.legal_actions(oo) if a.kind=="trainer" and a.tkind=="teamRocket")
    await h.perform(oo,enemy_trainer)
    assert h.prizes_face_up and enemy_trainer.card in oo.discard
    public(other,h,True)
    # A new game hides both sets and never gives the private card identities in the prompt.
    fresh,new,opctl=await context(layout); assert not new.prizes_face_up;public(fresh,new,False)
    task=asyncio.create_task(new.take_prize(new.players[0]))
    for _ in range(100):
        if fresh.mode=="prompt":break
        await asyncio.sleep(0)
    assert isinstance(fresh.menu,DZ.PrizePicker) and not fresh.menu.face_up
    assert all(o.back and o.card is None for o in fresh.req["prompt"].options)
    task.cancel()
    try: await task
    except asyncio.CancelledError: pass
    print("PASS Team Rocket",print_id,layout.CANVAS,"both revealed, read-only inspect, choose exact card, persistent, private new duel")

async def main():
    await run(duel.WIDE_LAYOUT,"base5-15")
    await run(duel.PORTRAIT_LAYOUTS[1],"base5-71")
    await run(duel.PORTRAIT_LAYOUTS[2],"base5-15")
asyncio.run(main())
