"""V72 regression: holder-dependent retreat prevention and visible blocked reasons."""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(os.environ.get("TCG_RETREAT_ROOT", Path(__file__).resolve().parents[1]))
BASELINE="--baseline" in sys.argv
profile=tempfile.TemporaryDirectory(prefix="TCG3-retreat-")
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=profile.name)
os.chdir(ROOT/"game")
sys.path.insert(0,os.getcwd())
import pygame
pygame.init()
import duel,duel_zoom as DZ,board_gbc as B,display,tcg_decks,pixel_font
from tcg.cards import BY_NAME,DECKS,Obj,CARDS
from tcg.engine import Game,Mon,make_card
from tcg.ai import AIController

def card(name): return make_card(BY_NAME[name])
def unit(name): return Mon(card(name),1)
def acts(g,p): return [a for a in g.legal_actions(p) if a.kind=="retreat"]
def board(active="Pikachu",opp="Murkrow"):
    decks=list(DECKS)
    g=Game([decks[0],decks[0]],[AIController(),AIController()])
    p,o=g.players
    g.turn=5;g.current=o;g.phase="main"
    p.active=unit(active);o.active=unit(opp)
    p.bench=[unit("Squirtle")];o.bench=[unit("Bulbasaur")]
    p.active.energy=[card("Lightning Energy") for _ in range(2)]
    p.prizes=[card("Bill") for _ in range(6)];o.prizes=[card("Bill") for _ in range(6)]
    p.hand=[card("Gust of Wind")];o.hand=[]
    return g,p,o

async def holder_case():
    g,p,o=board()
    o.active=Mon(make_card("neo1-24"),1)
    o.active.energy=[card("Darkness Energy")]
    murkrow=o.active
    assert acts(g,p) and g.retreat_cost(p,p.active)==1
    ai=next(i for i,a in g.available_attacks(o) if a.name=="Mean Look")
    await g.attack(o,ai)
    assert not acts(g,p) and p.active.effects.noRetreat.holder==murkrow.id
    await g.checkup(o);g.current=p;await g.start_turn(p)
    assert not acts(g,p)
    gust=next(a for a in g.legal_actions(p) if a.card and a.card.name=="Gust of Wind" and a.target is o.bench[0])
    await g.perform(p,gust)
    assert not p.active.conditions() and len(p.active.energy_types)==2 and g.retreat_cost(p,p.active)==1
    if BASELINE:
        assert p.active.effects.noRetreat.holder==murkrow.id and not acts(g,p)
        await g.checkup(p)
        assert acts(g,p)
        print("REPRODUCED V71: Retreat absent after Gust removed Mean Look holder; appears after checkup")
        return
    assert not p.active.effects.noRetreat and acts(g,p)
    p.hand.append(card("Gust of Wind"))
    gust=next(a for a in g.legal_actions(p) if a.card and a.card.name=="Gust of Wind" and a.target is murkrow)
    await g.perform(p,gust)
    assert o.active is murkrow and acts(g,p)
    print("PASS Mean Look attack, turn transition, Gust, return holder without restoring expired lock")

async def rules():
    g,p,o=board(opp="Pikachu")
    assert acts(g,p) and not g.retreat_block_reason(p)
    for s in ("asleep","paralyzed"):
        p.active.status=Obj({s:True})
        assert not acts(g,p) and g.retreat_block_reason(p).lower()==s
    p.active.status=Obj(confused=True,poisoned=True)
    assert acts(g,p)
    p.flags.retreat_failed={p.active.id}
    assert not acts(g,p) and "failed" in g.retreat_block_reason(p)
    p.flags.retreat_failed=None;p.active.status=Obj()
    p.flags.retreat=True
    assert acts(g,p), "keep classic existing repeated retreat rule"
    p.flags.retreat=False
    p.active.effects.noRetreat=Obj(on=True)
    g.swap_active(o,o.bench[0])
    assert not acts(g,p) and g.retreat_block_reason(p)=="Blocked by an attack effect"
    p.active.effects.noRetreat=None
    p.active.effects.noRetreat=Obj(expires=g.turn+1)
    assert not acts(g,p)
    p.active.effects.noRetreat=None
    bench=p.bench;p.bench=[]
    assert not acts(g,p) and "Benched" in g.retreat_block_reason(p)
    p.bench=bench
    p.active.energy=[]
    assert not acts(g,p) and g.retreat_block_reason(p)=="Needs 1 more Energy"
    p.active.energy=[card("Double Colorless Energy")]
    assert len(p.active.energy_types)==2 and acts(g,p)
    p.active=unit("Charizard")
    p.active.energy=[card("Double Colorless Energy"),card("Fire Energy")]
    assert len(p.active.energy_types)==3 and g.retreat_cost(p,p.active)==3 and acts(g,p)
    g.stadium=Obj(card=card("The Rocket's Training Gym"),owner=1)
    assert g.retreat_cost(p,p.active)==4 and not acts(g,p) and "Needs 1" in g.retreat_block_reason(p)
    g.stadium=None
    p.active=unit("Pikachu")
    p.active.energy=[card("Lightning Energy")]
    sticky=next(c.id for c in CARDS.values() if c.powerKind=="stickyGoo")
    o.active=Mon(make_card(sticky),1)
    assert g.retreat_cost(p,p.active)==3 and not acts(g,p)
    guard=next(c.id for c in CARDS.values() if c.powerKind=="snorlaxGuard")
    o.active=Mon(make_card(guard),1)
    p.active.energy=[card("Lightning Energy") for _ in range(4)]
    assert not acts(g,p) and "Pokemon Power" in g.retreat_block_reason(p)
    o.active.status=Obj(asleep=True)
    assert acts(g,p)
    wind=next(c.id for c in CARDS.values() if c.powerKind=="miraculousWind")
    o.active=Mon(make_card(wind),1)
    p.active=unit("Charizard")
    p.active.energy=[card("Double Colorless Energy"),card("Fire Energy")]
    assert len(p.active.energy_types)==2 and not acts(g,p) and "Needs 1" in g.retreat_block_reason(p)
    # Holder removal, holder knockout, and same-id evolution lifecycle.
    g,p,o=board()
    m=o.active
    p.active.effects.noRetreat=Obj(holder=m.id)
    g.remove_from_play(o,m)
    await g.refill_active()
    assert not p.active.effects.noRetreat and acts(g,p)
    g,p,o=board()
    p.active.effects.noRetreat=Obj(holder=o.active.id)
    o.active.damage=o.active.max_hp
    await g.handle_kos(p)
    await g.refill_active()
    assert not p.active.effects.noRetreat and acts(g,p)
    g,p,o=board(opp="Charmander")
    p.active.effects.noRetreat=Obj(holder=o.active.id)
    o.hand=[card("Charmeleon")]
    await g.perform(o,next(a for a in g.legal_actions(o) if a.kind=="evolve"))
    assert not p.active.effects.noRetreat and acts(g,p)
    # Safety if a caller replaces Active without the regular swap path.
    p.active.effects.noRetreat=Obj(holder=99999)
    assert acts(g,p)
    print("PASS existing restrictions, DCE, increased effective cost, opposing powers, repeated-retires, holder KO/return/evolution and stale-id guard")

async def ui():
    display.ANDROID=True
    logical=pygame.display.set_mode((1080,2400))
    display._state.update(window=logical,surface=pygame.Surface((640,576)).convert())
    for portrait in (True,False):
        for mode in (0,1,2):
            display.VIEW=int(portrait);display.set_screen_mode(mode);display._layout()
            ph=SimpleNamespace(duel={"opponent_name":"Tyler","player_deck":tcg_decks.STARTERS["grass"][1],
                "opponent_deck":tcg_decks.STARTERS["fire"][1]})
            ctx=duel.Context(display._state["surface"],ph);ctx.start();ctx.task.cancel()
            try: await ctx.task
            except asyncio.CancelledError: pass
            ctx.intro=ctx.outro=ctx.banner=ctx.coin=None
            g,p,o=board()
            ctx.game=g;g.current=p
            for large in (0,1):
                pixel_font.set_size(large)
                for blocked in (False,True):
                    p.active.effects.noRetreat=Obj(holder=o.active.id) if blocked else None
                    future=ctx.ask("turn",actions=g.legal_actions(p))
                    ctx.cursor=("mon",p.active.id)
                    ctx.handle(["affirm"],[])
                    menu=ctx.top()[1]
                    assert isinstance(menu,DZ.AttackPicker)
                    found=[(i,r) for i,r in enumerate(menu.rows) if r.kind=="retreat"]
                    if BASELINE and blocked:
                        assert not found
                        ctx.stack.clear();continue
                    assert len(found)==1
                    i,row=found[0]
                    assert row.enabled != blocked and len(row.cost)==g.retreat_cost(p,p.active)
                    menu.t0=pygame.time.get_ticks()-1000
                    for _ in range(len(menu.rows)):
                        if menu.index==i:break
                        ctx.handle(["down"],[])
                    assert menu.index==i, ("cannot select Retreat via controller",portrait,mode,large,blocked)
                    ctx.draw()
                    assert row.rect.bottom<=438 and pygame.Rect(0,0,640,576).contains(row.rect)
                    if blocked:
                        assert "Mean Look" in row.help and row.note
                        ctx.handle(["affirm"],[])
                        assert ctx.top()[1] is menu and not future.done()
                        ctx.handle([], [row.rect.move(ctx.layout.MID_X,0).center])
                        assert ctx.top()[1] is menu and not future.done()
                    else:
                        ctx.handle(["affirm"],[])
                        assert ctx.top()[0]=="pick_act" and not future.done()
                        assert any(e.value.target is p.bench[0] for e in ctx.top()[1].entries)
                    ctx.stack.clear()
            print("PASS real Active action picker shape",portrait,mode,"Normal and Large fonts",ctx.canvas.get_size())
    if BASELINE:
        print("REPRODUCED V71 hidden Retreat row in all six profiles")
    else:
        print("PASS 24 picker cases: legal/blocked, both text sizes, six layouts; controller and touch safe")

async def main():
    await holder_case()
    if not BASELINE:await rules()
    await ui()
try: asyncio.run(main())
finally: pygame.quit();profile.cleanup()
