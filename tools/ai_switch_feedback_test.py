"""Switch trainer regression: strategic mobility, never spending on a tie."""
import asyncio
import pathlib
import random
import sys
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"game"))
from tcg.cards import BY_NAME,BASIC_ENERGY
from tcg.engine import Game,Mon,make_card
from tcg.ai import AIController
from tcg.ai_profiles import PROFILES

def make(name):
    return make_card(BY_NAME[name])

def mon(name,energies=(),damage=0):
    m=Mon(make(name),0);m.energy=[make_card(BASIC_ENERGY[t]) for t in energies];m.damage=damage
    return m

def board(level,active,bench,enemy,*,turn=3,hand=(),seed=31,energy_used=True,other_bench=False):
    ai=AIController(level,think_ms=0,rng=random.Random(seed))
    g=Game(["ash","ash"],[AIController(),ai])
    p=g.players[1];o=g.players[0];g.turn=turn;g.current=p;g.phase="main"
    p.active=active;p.bench=list(bench);p.hand=[make(n) if n!="Fire_Energy" else make_card(BASIC_ENERGY["Fire"]) for n in hand]
    p.flags.energy=energy_used
    o.active=enemy;o.bench=[mon("Magikarp")] if other_bench else []
    o.hand=[];p.prizes=p.deck[:4];o.prizes=o.deck[:4]
    return g,p,ai

def choice(g,p,ai):
    return asyncio.run(ai.choose_action(g,p,g.legal_actions(p)))

async def execute_turn(g,p,ai,limit=15):
    moves=[]
    for i in range(limit):
        actions=g.legal_actions(p)
        move=await ai.choose_action(g,p,actions)
        assert move in actions,"AI returned an illegal action"
        moves.append((move.kind,move.tkind,getattr(move.target,"id",None)))
        if await g.perform(p,move):return moves
    raise AssertionError("AI did not finish turn in action limit")

class SwitchFeedbackTests(unittest.TestCase):
    def test_reported_two_growlithe_spare_switches(self):
        for level in PROFILES:
            for seed in range(6):
                for turn in (1,3):
                    with self.subTest(level=level,seed=seed,turn=turn):
                        active=mon("Growlithe",("Fire",));bench=mon("Growlithe")
                        g,p,ai=board(level,active,[bench],mon("Magikarp"),turn=turn,hand=("Switch","Switch"),seed=seed)
                        self.assertTrue(any(x.tkind=="switch" for x in g.legal_actions(p))) # legality unchanged
                        moves=asyncio.run(execute_turn(g,p,ai))
                        self.assertEqual(p.active,active)
                        self.assertEqual([c.name for c in p.hand],["Switch","Switch"])
                        self.assertFalse(any(t=="switch" for _,t,_ in moves))
    def test_real_attachment_then_hold_switches(self):
        for level in PROFILES:
            for seed in range(4):
                with self.subTest(level=level,seed=seed):
                    g,p,ai=board(level,mon("Growlithe"),[mon("Growlithe")],mon("Magikarp"),
                                 hand=("Fire_Energy","Switch","Switch"),seed=seed,energy_used=False)
                    moves=asyncio.run(execute_turn(g,p,ai))
                    self.assertEqual(sum(len(m.energy) for m in g.all_mons(p)),1)
                    self.assertFalse(any(t=="switch" for _,t,_ in moves))
                    self.assertEqual(sum(c.name=="Switch" for c in p.hand),2)
    def test_switch_to_ready_attacker_when_active_unable(self):
        for level in PROFILES:
            with self.subTest(level=level):
                active=mon("Growlithe",("Fire",));target=mon("Growlithe",("Fire","Fire"))
                g,p,ai=board(level,active,[target],mon("Magikarp"),hand=("Switch","Switch"))
                moves=asyncio.run(execute_turn(g,p,ai))
                self.assertEqual(sum(t=="switch" for _,t,_ in moves),1)
                self.assertIs(p.active,target)
                self.assertEqual(sum(c.name=="Switch" for c in p.hand),1)
    def test_switch_escapes_status_and_retreat_is_illegal(self):
        for level in PROFILES:
            with self.subTest(level=level):
                active=mon("Growlithe",("Fire","Fire"));active.status.paralyzed=True
                target=mon("Machop",("Fighting",))
                g,p,ai=board(level,active,[target],mon("Magikarp"),hand=("Switch",))
                self.assertFalse(any(a.kind=="retreat" for a in g.legal_actions(p)))
                move=choice(g,p,ai)
                self.assertEqual(move.tkind,"switch")
                self.assertIs(move.target,target)
                asyncio.run(g.perform(p,move))
                self.assertIs(p.active,target);self.assertFalse(active.conditions())
    def test_safe_free_retreat_preserves_switch(self):
        for level in PROFILES:
            with self.subTest(level=level):
                active=mon("Scyther");target=mon("Machop",("Fighting",))
                g,p,ai=board(level,active,[target],mon("Magikarp"),hand=("Switch",))
                move=choice(g,p,ai)
                self.assertEqual(move.kind,"retreat")
                asyncio.run(g.perform(p,move))
                self.assertIs(p.active,target)
                self.assertEqual([c.name for c in p.hand],["Switch"])
    def test_switch_protects_damaged_target_from_likely_ko(self):
        for level in PROFILES:
            with self.subTest(level=level):
                active=mon("Growlithe",(),50);target=mon("Electabuzz")
                g,p,ai=board(level,active,[target],mon("Machop",("Fighting",)),hand=("Switch",))
                move=choice(g,p,ai)
                self.assertEqual(move.tkind,"switch")
                self.assertIs(move.target,target)
    def test_keep_switch_when_attachment_enables_same_ko(self):
        for level in PROFILES:
            with self.subTest(level=level):
                active=mon("Growlithe",("Fire",));target=mon("Growlithe",("Fire","Fire"))
                g,p,ai=board(level,active,[target],mon("Magikarp",(),10),
                             hand=("Fire_Energy","Switch"),energy_used=False)
                self.assertNotEqual(choice(g,p,ai).tkind,"switch")
                self.assertIn("Switch",[c.name for c in p.hand])

    def test_keep_switch_if_active_has_good_attack(self):
        for level in PROFILES:
            with self.subTest(level=level):
                active=mon("Growlithe",("Fire","Fire"));target=mon("Growlithe",("Fire","Fire"))
                g,p,ai=board(level,active,[target],mon("Magikarp"),hand=("Switch",))
                move=choice(g,p,ai)
                self.assertEqual(move.kind,"attack")

if __name__=="__main__":unittest.main()
