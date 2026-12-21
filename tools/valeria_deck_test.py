"""Checks Valeria's five authored lists and their performance in seeded CPU games."""
import asyncio
import os
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"game"))
os.chdir(ROOT/"game")

async def run():
    import tcg_decks as td
    from difficulty import duel_prize_count
    from tcg.cards import CARDS, deck_list
    from tcg.engine import Game, can_pay
    from tcg.ai import AIController
    from tcg.valeria_deck import LEVELS, deck
    from tcg.ng_plus_decks import select as ng_select

    def legal(cards):
        ids=deck_list(cards)
        assert sum(ids.values())==60 and not td.deck_rule_errors(ids)
        assert not {CARDS[k].name for k in ids} & td.FORBIDDEN
        assert sum(n for k,n in ids.items() if CARDS[k].kind=="energy")==22
        mons=[CARDS[k] for k in ids if CARDS[k].kind=="pokemon"]
        assert {"Lightning","Darkness"} <= {c.type for c in mons}
        assert sum(ids[c.id] for c in mons if c.stage==0)>=11
        assert all(c.stage==0 or any(t.name==c.evolvesFrom for t in mons) for c in mons)

    name=td.CUP_CHAMPION
    base=td.NPC_DECKS[name][1]
    variants=[]
    for i,level in enumerate(LEVELS):
        candidate=td.story_deck_override(name,level,base,"")
        assert candidate==deck(level) and candidate not in variants
        variants.append(candidate)
        legal(candidate)
        ng=ng_select(name,level,candidate,"cup",unlimited_mode=0)
        assert sum(ng.values())==60
        assert {"Lightning","Darkness"} <= {CARDS[k].type for k in ng if CARDS[k].kind=="pokemon"}

        stats=Counter()
        for n in range(16):
            random.seed(n)
            opposite=td.starter_deck("fire" if n%2==0 else "water", "normal")[1]
            assert sum(deck_list(opposite).values())==60
            ourturn=[0]
            tracked={"ready":False,"back":False,"dual":False,"hit":False}
            async def on_turn(p):
                if p.idx==1:
                    ourturn[0]+=1
                    if ourturn[0]==1:
                        stats["bench_start"]+=bool(p.bench)
                elif 1<=ourturn[0]<=7:
                    enemy=g.players[1]
                    def ready(m):
                        return bool(m and any(a.base>=10 and can_pay(m.pay_types,a.cost) for a in g.attacks_of(m)))
                    tracked["ready"] |= ready(enemy.active)
                    tracked["back"] |= any(ready(m) for m in enemy.bench)
                    tracked["dual"] |= ready(enemy.active) and any(ready(m) for m in enemy.bench)
            async def on_attack(p,mon,defender,atk):
                if p.idx==1 and ourturn[0]<=3 and atk.base>=10:
                    tracked["hit"]=True
                if p.idx==1:
                    stats["attack:"+mon.name+":"+atk.name]+=1
            g=Game([opposite,candidate],[AIController("normal",think_ms=0),AIController(level,think_ms=0,personality="strategist",veteran=True)],{"on_turn":on_turn,"on_attack":on_attack})
            g.prize_count=duel_prize_count(level, 6)
            await asyncio.wait_for(g.run(),15)
            stats["wins"]+=getattr(g.winner,"idx",-1)==1
            for k,v in tracked.items(): stats[k]+=v
        print(level,{k:stats[k] for k in ("wins","bench_start","ready","back","dual","hit")},
              "moves",[(k,n) for k,n in stats.most_common() if k.startswith("attack:")][:8],flush=True)
        assert stats["wins"]>=6 and stats["ready"]>=12
    assert td.story_deck_override(name,"hard",{"Lightning Energy":60},"") is None

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="TCG3-valeria-") as profile:
        os.environ["ANDROID_PRIVATE"]=profile
        asyncio.run(run())

