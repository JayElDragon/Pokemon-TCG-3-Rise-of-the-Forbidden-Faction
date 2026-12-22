"""Regression: physical Energy Retrieval choices, costs, cancellation, variants, and AI.

Run: python -B tools/energy_retrieval_feedback_test.py
"""
import asyncio
from pathlib import Path
import sys
from unittest.mock import AsyncMock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"game"))
from tcg.cards import CARDS,BASIC_ENERGY,BY_NAME,Obj
from tcg.engine import Game,Mon,make_card
from tcg.ai import AIController

def basic(t):return make_card(BASIC_ENERGY[t])
def card(name):return make_card(BY_NAME[name])
def uid(x):return str(x.uid)
class Script:
    def __init__(self,choices=()):
        self.choices=list(choices);self.prompts=[]
    async def choose(self,g,p,prompt):
        self.prompts.append((prompt.kind,tuple(o.id for o in prompt.options),tuple(o.card for o in prompt.options if o.card is not None)))
        assert self.choices,f"Unexpected {prompt.kind} prompt"
        choice=self.choices.pop(0)
        return choice
class RecordingAI(AIController):
    def __init__(self):
        super().__init__();self.picks=[]
    async def choose(self,g,p,prompt):
        chosen=await super().choose(g,p,prompt)
        self.picks.append((prompt.kind,chosen,tuple(o.id for o in prompt.options)))
        return chosen
def fixture(cid="base1-81",idx=0,controller=None):
    hooks=[]
    def achievement(*args):hooks.append(args)
    ctr=[Script(),Script()]
    if controller is not None:ctr[idx]=controller
    g=Game([{},{}],ctr,{"on_achievement":achievement})
    p=g.players[idx];o=g.opp(p)
    g.turn=5;g.current=p;g.phase="main"
    p.active=Mon(card("Charmander"),1);o.active=Mon(card("Rattata"),1)
    c=make_card(cid);p.hand=[c]
    return g,p,o,c,hooks
def action(g,p,c):
    return next((a for a in g.legal_actions(p) if a.kind=="trainer" and a.card is c),None)
async def play(g,p,c):
    a=action(g,p,c);assert a is not None,f"Missing action {c.name}"
    await g.perform(p,a)
def zones(g):
    return tuple((tuple(q.hand),tuple(q.discard),tuple(q.deck)) for q in g.players)

async def mixed_and_duplicates():
    for cid in ["base1-81","base4-110"]:
        script=Script();g,p,o,c,hooks=fixture(cid,controller=script)
        pay=basic("Fire");keep=card("Bill")
        f=basic("Fire");w1=basic("Water");w2=basic("Water")
        dce=card("Double Colorless Energy");rainbow=card("Rainbow Energy");metal=card("Metal Energy");dark=card("Darkness Energy")
        p.hand += [pay,keep];p.discard=[f,w1,dce,w2,rainbow,metal,dark]
        script.choices=[uid(pay),uid(w2),uid(w1)]
        await play(g,p,c)
        assert p.hand==[keep,w2,w1] and p.discard==[f,dce,rainbow,metal,dark,c,pay]
        assert script.prompts[0][2]==(pay,keep)
        assert script.prompts[1][0]=="retrievalEnergy"
        assert {uid(w1),uid(w2),uid(f)}.issubset(script.prompts[1][1])
        assert not {uid(dce),uid(rainbow),uid(metal),uid(dark),uid(pay),uid(c)}.intersection(script.prompts[1][1])
        assert uid(w2) not in script.prompts[2][1] and uid(w1) in script.prompts[2][1]
        assert sum(args[0]=="played_trainer" for args in hooks)==1
    print("PASS: Base Set and Base Set 2 player picks two physical same-type Water cards; excluded all Special Energies and newly paid Fire cost")

async def optional_and_cancel():
    script=Script();g,p,o,c,hooks=fixture(controller=script)
    pay=card("Bill");fire=basic("Fire");water=basic("Water")
    p.hand+=[pay];p.discard=[fire,water]
    script.choices=[uid(pay),uid(water),"done"]
    await play(g,p,c)
    assert p.hand==[water] and p.discard==[fire,c,pay]
    assert "done" not in script.prompts[1][1] and "done" in script.prompts[2][1]
    # Cancel before cost, after cost and before retrieval, after first choice,
    # plus a malformed/obsolete choice. None also aborts safely.
    for choices in (["cancel"],[None],["cost","cancel"],["cost","done"],["cost","water","cancel"],["cost","water","stale-uid"]):
        script=Script();g,p,o,c,hooks=fixture(controller=script)
        pay=basic("Grass");fire=basic("Fire");water=basic("Water")
        p.hand+=[pay];p.discard=[fire,water]
        script.choices=[uid(pay) if x=="cost" else uid(water) if x=="water" else x for x in choices]
        before=zones(g);await play(g,p,c)
        assert zones(g)==before and not any(args[0]=="played_trainer" for args in hooks)
        assert action(g,p,c) is not None
    print("PASS: optional Done returns only chosen Energy; cancellation/invalid selection never consumes trainer, cost or original discard")

async def empty_and_basic_only():
    for cid,n in (("base1-81",1),("base4-110",1),("neo1-89",2)):
        script=Script();g,p,o,c,hooks=fixture(cid,controller=script)
        p.hand += [basic("Fire") for _ in range(n)]
        p.discard=[card("Double Colorless Energy"),card("Darkness Energy"),card("Metal Energy")]
        assert action(g,p,c) is None
        p.discard.append(basic("Water"));p.hand.pop()
        assert action(g,p,c) is None
        # A stale action with too few cards must safely fail before any ask.
        before=zones(g)
        await g.perform(p,Obj(kind="trainer",tkind=c.tkind,card=c))
        assert zones(g)==before and not script.prompts
    print("PASS: Special-only or insufficient discard cost unavailable; stale action harmless")

async def super_exact():
    for amount in (1,2,4,5):
        script=Script();g,p,o,c,hooks=fixture("neo1-89",controller=script)
        paid1=basic("Fire");paid2=basic("Water");keep=card("Bill")
        pool=[basic("Psychic") for _ in range(amount)]
        special=card("Metal Energy")
        p.hand += [paid1,paid2,keep];p.discard=pool+[special]
        selected=list(reversed(pool))[:4]
        script.choices=[uid(paid2),uid(paid1),*[uid(x) for x in selected]]
        await play(g,p,c)
        assert p.hand==[keep]+selected
        assert p.discard==[x for x in pool if x not in selected]+[special,c,paid2,paid1]
        for kind,ids,_ in script.prompts:
            assert "done" not in ids
            if kind=="retrievalEnergy":assert uid(paid1) not in ids and uid(paid2) not in ids
    # Cancel the second cost after choosing the first, or a later retrieval.
    for cancel_stage in ("cost","energy"):
        script=Script();g,p,o,c,hooks=fixture("neo1-89",controller=script)
        a,b=card("Bill"),basic("Fire");pool=[basic("Water"),basic("Lightning")]
        p.hand += [a,b];p.discard=pool[:]
        script.choices=[uid(a),"cancel"] if cancel_stage=="cost" else [uid(a),uid(b),uid(pool[0]),"cancel"]
        old=zones(g);await play(g,p,c);assert zones(g)==old
    print("PASS: Super Energy Retrieval takes exactly min(4, pre-existing basic Energy), costs two distinct physical cards and cancels atomically")

async def ai_scores():
    for cid,n,max_take in (("base1-81",1,2),("neo1-89",2,4)):
        ai=RecordingAI();g,p,o,c,hooks=fixture(cid,idx=1,controller=ai)
        payments=[card("Bill") for _ in range(n)];p.hand+=payments
        fire1,fire2=basic("Fire"),basic("Fire")
        pool=[basic("Grass"),basic("Water"),basic("Fighting"),fire1,fire2];special=card("Rainbow Energy")
        p.discard=pool+[special]
        await play(g,p,c)
        assert c in p.discard and all(x in p.discard for x in payments)
        assert len(p.hand)==max_take and all(x in pool for x in p.hand)
        assert any(x.energyType=="Fire" for x in p.hand)
        assert special in p.discard
        assert all(choice not in ("done","cancel") and choice in options for _,choice,options in ai.picks)
    print("PASS: actual opponent AIController uses declared scores, retrieves useful Basic Energy, pays legal cost and never cancels")

async def pokemon_tower_and_blocks():
    script=Script();g,p,o,c,hooks=fixture(controller=script)
    pay=card("Bill");f=basic("Fire");p.hand+=[pay];p.discard=[f]
    g.stadium=Obj(card=make_card("basep-42"),owner=p.idx)
    script.choices=[uid(pay),uid(f)]
    await play(g,p,c)
    # Existing Pokémon Tower settlement applies just as for other retrieval effects.
    assert not p.hand and set(p.discard)=={c,pay,f}
    # Actual Slowking power cancels the trainer after the preflight; no cost paid.
    script=Script();g,p,o,c,hooks=fixture(controller=script)
    pay=card("Bill");f=basic("Fire");p.hand+=[pay];p.discard=[f]
    slow=next(x for x in CARDS.values() if x.powerKind=="mindGames")
    o.active=Mon(make_card(slow.id),1);g.controllers[o.idx]=Script(["yes"])
    g.flip=AsyncMock(return_value=True);script.choices=[uid(pay),uid(f)]
    await play(g,p,c)
    assert p.hand==[pay] and p.discard==[f] and p.deck[-1] is c
    # Actual Chaos Gym: opponent can legally resolve copy on tails using own cards.
    script=Script();g,p,o,c,hooks=fixture(controller=script)
    pay=card("Bill");f=basic("Fire");p.hand+=[pay];p.discard=[f]
    chaos=next(x for x in CARDS.values() if x.stadium=="chaos")
    g.stadium=Obj(card=make_card(chaos.id),owner=p.idx);g.flip=AsyncMock(return_value=False)
    opay=card("Potion");ow=basic("Water");o.hand=[opay];o.discard=[ow]
    g.controllers[o.idx]=Script(["0",uid(opay),uid(ow)])
    script.choices=[uid(pay),uid(f)]
    await play(g,p,c)
    assert p.hand==[pay] and p.discard==[f,c] and o.hand==[ow] and o.discard==[opay]
    print("PASS: Pokémon Tower existing settlement, Slowking's Mind Games and Chaos Gym copy retain original effect semantics")

async def energy_charge_variant():
    script=Script();g,p,o,c,hooks=fixture("neo1-85",controller=script)
    special=card("Rainbow Energy");fire=basic("Fire");p.discard=[special,fire]
    g.flip=AsyncMock(return_value=True);script.choices=[uid(special),"none"]
    await play(g,p,c)
    assert special in p.deck and fire in p.discard and c in p.discard
    print("PASS: distinct Energy Charge remains any Energy (including Special), up to two shuffled to deck")

async def main():
    await mixed_and_duplicates()
    await optional_and_cancel()
    await empty_and_basic_only()
    await super_exact()
    await ai_scores()
    await pokemon_tower_and_blocks()
    await energy_charge_variant()
    print("ALL Energy Retrieval feedback engine regressions passed.")

if __name__=="__main__":asyncio.run(main())
