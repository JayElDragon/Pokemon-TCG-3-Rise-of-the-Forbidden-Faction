"""CPU opponent: scores every legal move with Pokemon TCG know-how.

Port of the rule-based engine in Pokemon TCG Academy's ai.js (MIT, Fatih Kadir Akin),
classic-era trainers only, plus a difficulty setting: "easy" plays a random
reasonable move now and then; "hard" (club masters) never does, and also reads the matchup:
how hard each of its Pokemon hits the opposing Active and how hard it gets hit back. With that
it picks who to promote, when to retreat, who gets the Energy and what to Gust.
"""
import math
import os
import random

from .engine import can_pay


def attack_outcome(game, p, idx, attacker=None, defender=None):
    attacker = attacker or p.active
    defender = defender or game.opp(p).active
    atk = game.attacks_of(attacker)[idx]
    lo, hi = game.base_range(attacker, defender, atk)
    avg = (lo + hi) / 2
    opts = game.fd_opts(atk.fx)

    def fd(x):
        return game.final_damage(attacker, defender, int(x), **opts)[0]

    return {"atk": atk, "min": fd(lo), "avg": fd(avg), "max": fd(hi)}


def best_attack(game, p, defender=None):
    a = p.active
    if not a:
        return None
    defender = defender or game.opp(p).active
    if not defender:
        return None
    best = None
    for i, atk in enumerate(game.attacks_of(a)):
        if not can_pay(a.pay_types, atk.cost):
            continue
        o = attack_outcome(game, p, i, a, defender)
        if not best or o["avg"] > best["avg"]:
            best = o
    return best


def energy_progress(m, types=None):
    types = m.pay_types if types is None else types
    best = 0
    for a in m.card.attacks:
        need = len(a.cost)
        pool = list(types)
        got = 0
        for c in [x for x in a.cost if x != "Colorless"]:
            if c in pool:
                pool.remove(c)
                got += 1
        got += min(len(pool), sum(1 for x in a.cost if x == "Colorless"))
        best = max(best, (got / need if need else 1) * (0.5 + a.base / 200))
    return best


def cpu_score(game, p, a):
    o = game.opp(p)
    me, them = p.active, o.active
    k = a.kind
    if k == "attack":
        r = attack_outcome(game, p, a.index)
        fx = r["atk"].fx
        if them.effects.shield and them.effects.shield.kind == "all":
            return 5
        sc = 62 if r["min"] >= them.hp_left else 48 if r["avg"] >= them.hp_left else 30 + r["avg"] / 4
        if (fx.selfDamage or 0) >= me.hp_left:
            sc -= 40
        if fx.status or fx.flipStatus or fx.flipStatusEither:
            sc += 6
        if fx.discard:
            sc -= 4
        if fx.shield or fx.flipShield:
            sc += 12 if me.damage > me.max_hp / 2 else 2
        if fx.healAll:
            sc = 40 + me.damage / 5 if me.damage >= 30 else 8
        return sc
    if k == "evolve":
        return 82 + (a.card.hp - a.target.max_hp) / 10
    if k == "bench":
        return 80 if len(p.bench) < 2 else 55 if len(p.bench) < 4 else 20
    if k == "energy":
        m = a.target
        before = energy_progress(m)
        after = energy_progress(m, m.pay_types + [a.card.energyType])
        enables = m is me and any(not can_pay(m.pay_types, x.cost) and can_pay(m.pay_types + [a.card.energyType], x.cost) for x in m.card.attacks)
        return (92 if enables else 45) + (after - before) * 40 + (6 if m is me else 0)
    if k == "retreat":
        stuck = me.status.asleep or me.status.paralyzed or me.status.confused
        t = a.target
        better = energy_progress(t) > energy_progress(me) or t.hp_left > me.hp_left * 1.5
        return 50 if (stuck or me.hp_left <= 20) and better else 1
    if k == "trainer":
        if a.ai is not None:
            return a.ai
        t, m = a.tkind, a.target
        ba = best_attack(game, p)
        if t == "potion":
            return 60 if m.damage >= 20 and m.hp_left <= 40 else 30 if m.damage >= 20 else 4
        if t == "superPotion":
            return 50 if m.damage >= 40 and len(m.energy) > 1 else 4
        if t == "switch":
            return 55 if (me.status.asleep or me.status.paralyzed or me.hp_left <= 20) and m.hp_left > 30 else 3
        if t == "gust":
            if not ba and not any(c.kind == "energy" for c in p.hand):
                return 4
            r = best_attack(game, p, m)
            return 90 if r and r["min"] >= m.hp_left else 30 if m.hp_left <= 30 else 6
        if t == "energyRemoval":
            return 58 + (10 if m is them else 0) if m.energy else 0
        if t == "superEnergyRemoval":
            return 52 if len(m.energy) >= 2 else 6
        if t == "plusPower":
            return 88 if ba and ba["min"] < them.hp_left and ba["min"] + 10 >= them.hp_left else 4
        if t == "defender":
            return 35 if m.hp_left <= 40 else 5
        if t == "bill":
            return 1 if len(p.deck) <= 8 else 70
        if t == "professorOak":
            return 65 if len(p.hand) <= 3 and len(p.deck) > 12 else 6
        if t == "lass":
            return 20 if len(o.hand) >= 5 else 2
        if t == "energyRetrieval":
            return 45 if any(c.kind == "energy" for c in p.discard) and not any(c.kind == "energy" for c in p.hand) else 5
        if t == "computerSearch":
            return 18
        if t in ("pokeBall", "brockTraining", "bossWay", "energySearch", "pokemonTrader"):
            return 45
        if t in ("gambler", "sabrinasGaze", "imposterOak", "secretMission", "blainesGamble", "erika", "mistysWrath", "fervor", "pokedex"):
            return 1 if len(p.deck) <= 10 else 50 if len(p.hand) <= 3 else 12
        if t in ("fullHeal",):
            return 55
        if t in ("pokemonCenter", "brock"):
            return 40 if sum(x.damage for x in game.all_mons(p)) >= 40 else 4
        if t in ("misty", "koga", "blaine", "giovanni", "sabrina"):
            return 40
        if t == "ltSurge":
            return 30 if me.hp_left <= 30 else 4
        if t == "maxRevive":
            return 25 if len(p.bench) < 3 else 4
        if t in ("erikasPerfume", "warpPoint", "psychicControl"):
            return 20
        if t == "stadium":
            return 35
        return 5
    if k == "end":
        return 3
    if k == "power":
        if a.ai is not None:
            return a.ai
        return 25 if a.pkind in ("pollenStench", "longDistanceHypnosis") else 58
    if k == "stadium":
        return a.ai if a.ai is not None else 40
    return 0


# ---------------------------------------------------------------- the "hard" matchup sense
def _payable_with(m, extra):
    return [i for i, atk in enumerate(m.card.attacks) if can_pay(m.pay_types + extra, atk.cost)]


def offense(game, p, m, them, extra=()):
    """Best average damage `m` could do to `them` with its Energy (plus `extra`)."""
    if not m or not them:
        return 0
    best = 0
    for i, atk in enumerate(game.attacks_of(m)):
        if can_pay(m.pay_types + list(extra), atk.cost):
            try:
                v = attack_outcome(game, p, i, m, them)["avg"]
            except Exception:
                continue
            fx = atk.fx
            # a status condition is worth some damage of its own
            if fx.status:
                v += 10
            elif fx.flipStatus or fx.flipStatusEither:
                v += 5
            best = max(best, v)
    return best


def threat(game, p, m):
    """How much the opposing Active can hit `m` for next turn (it may attach one more Energy)."""
    o = game.opp(p)
    them = o.active
    if not them or not m:
        return 0
    types = {t for atk in them.card.attacks for t in atk.cost if t != "Colorless"} or {them.card.type}
    return max([offense(game, o, them, m)] + [offense(game, o, them, m, (t,)) for t in types])


def position_value(game, p, m):
    """How good `m` would be as the Active right now."""
    o = game.opp(p)
    them = o.active
    if not them:
        return m.hp_left / 10
    now = offense(game, p, m, them)
    types = {t for atk in m.card.attacks for t in atk.cost if t != "Colorless"} or {m.card.type}
    soon = max([now] + [offense(game, p, m, them, (t,)) for t in types])
    hit = threat(game, p, m)
    v = now / 2 + soon / 5 + m.hp_left / 10
    if now >= them.hp_left:
        v += 40
    elif soon >= them.hp_left:
        v += 15
    if hit >= m.hp_left:
        v -= 30
    elif hit * 2 >= m.hp_left:
        v -= 8
    if m.status.asleep or m.status.paralyzed or m.status.confused or m.status.poisoned:
        v -= 12
    return v


STATUS_WORTH = {"paralyzed": 16, "asleep": 9, "confused": 8, "poisoned": 10, "burned": 8}


def _as_list(x):
    return list(x) if isinstance(x, (list, tuple)) else [x]


def status_value(fx, them):
    """What the attack's status condition is worth against `them` (nothing if it already has it)."""
    def worth(sts):
        return sum(STATUS_WORTH.get(st, 6) for st in _as_list(sts) if st and not them.status.get(st))
    v = 0
    if fx.status:
        v += worth(fx.status)
    if fx.flipStatus:
        v += worth(fx.flipStatus) / 2
    if fx.flipStatusEither:
        hs, ts = fx.flipStatusEither
        v += (worth(hs) + worth(ts)) / 2
    return v


RETREAT_COST = float(os.environ.get("AI_RC", 8))    # value of each Energy thrown away to retreat
RETREAT_GAIN = float(os.environ.get("AI_RG", 22))   # how much better the new Active must be


def plan_active(game, p):
    """The Pokemon the hard CPU wants fighting: the Active unless a benched one is clearly better
    and the Active can still get out (retreat is allowed and payable)."""
    me = p.active
    if not me or not p.bench:
        return me
    best = max(p.bench, key=lambda m: position_value(game, p, m))
    cost = game.retreat_cost(p, me)
    stuck = me.status.asleep or me.status.paralyzed or p.flags.retreat
    if stuck or len(me.energy_types) < cost:
        return me
    gain = position_value(game, p, best) - position_value(game, p, me) - cost * RETREAT_COST
    return best if gain > RETREAT_GAIN else me


def hard_score(game, p, a, sc):
    """Adjust the standard score of a move with the matchup sense."""
    o = game.opp(p)
    me, them = p.active, o.active
    k = a.kind
    try:
        if k == "retreat" and me and them:
            if offense(game, p, me, them) >= them.hp_left:
                return 1   # it can win the exchange right now: stay and attack
            gain = position_value(game, p, a.target) - position_value(game, p, me) - game.retreat_cost(p, me) * RETREAT_COST
            return 70 + gain / 3 if gain > RETREAT_GAIN else min(sc, 2)
        if k == "energy" and me and them:
            plan = plan_active(game, p)
            m = a.target
            if m is plan and m is not me:
                sc += 30   # charge the Pokemon about to come in
            elif m is me and plan is not me:
                sc -= 25   # don't feed one that is about to retreat
            now = offense(game, p, m, them)
            after = offense(game, p, m, them, (a.card.energyType,))
            if after >= them.hp_left > now:
                sc += 25 if m is plan else 10   # this Energy makes a Knock Out possible
            sc += (after - now) / 5
            return sc
        if k == "attack" and me and them:
            # an attack that does nothing useful while a better Pokemon waits: retreat first
            if plan_active(game, p) is not me and sc < 62:
                return min(sc, 30)
            if sc < 62:
                fx = game.attacks_of(me)[a.index].fx
                if fx.status or fx.flipStatus or fx.flipStatusEither:
                    sc += status_value(fx, them) - 6
            return sc
        if k == "trainer" and a.tkind == "gust" and a.target is not None:
            m = a.target
            if offense(game, p, me, m) >= m.hp_left:
                return max(sc, 92)
            # drag up something that can't fight back and can't get away
            if threat(game, o, m) == 0 and not m.energy and m.card.retreat >= 2 and offense(game, p, me, m) > 0:
                return max(sc, 50)
            return sc
        if k == "trainer" and a.tkind == "switch" and a.target is not None:
            gain = position_value(game, p, a.target) - position_value(game, p, me)
            return max(sc, 60 + gain / 3) if gain > 18 else sc
        if k == "trainer" and a.tkind == "plusPower" and me and them:
            dmg = offense(game, p, me, them)
            if dmg < them.hp_left <= dmg + 10:
                return max(sc, 88)
        if k == "bench":
            # a Basic that matches up well against their Active is worth more
            return sc + (6 if them and them.card.weakness == a.card.type else 0)
    except Exception as e:   # never let the matchup sense break a duel
        if os.environ.get("AI_DEBUG"):
            raise
        print("ai:", e)
        return sc
    return sc


class AIController:
    def __init__(self, difficulty="standard", think_ms=450):
        self.difficulty = difficulty
        self.slip = 0.3 if difficulty == "easy" else 0.0   # chance of a decent move that isn't the best
        self.think_ms = think_ms
        self.on_think = None  # async callback, lets the screen show "thinking"

    async def _think(self):
        if self.on_think:
            await self.on_think(self.think_ms)

    async def choose_action(self, game, p, actions):
        await self._think()
        if len(actions) == 1:
            return actions[0]
        scores = [cpu_score(game, p, a) for a in actions]
        if self.difficulty == "hard":
            scores = [hard_score(game, p, a, sc) for a, sc in zip(actions, scores)]
        if self.slip and random.random() < self.slip:
            # a softer opponent: pick among the decent moves, weighted
            mx = max(scores)
            w = [math.exp((s - mx) / 18) for s in scores]
            return random.choices(actions, weights=w)[0]
        return actions[scores.index(max(scores))]

    async def choose(self, game, p, prompt):
        opts = prompt.options
        if prompt.kind == "prize":
            return random.choice(opts).id
        if len(opts) == 1:
            return opts[0].id

        def by(f):
            return sorted(opts, key=f, reverse=True)[0].id

        if any(o.ai is not None for o in opts):
            return by(lambda o: o.ai or 0)
        k = prompt.kind
        if k == "setup-active":
            return by(lambda o: o.card.hp + (0 if o.card.retreat else 10))
        if k == "promote" and self.difficulty == "hard":
            return by(lambda o: position_value(game, p, o.mon))
        if k in ("promote", "whirlwind"):
            return by(lambda o: o.mon.hp_left / 10 + energy_progress(o.mon) * 10)
        if k == "lure":
            return by(lambda o: -o.mon.hp_left)
        if k == "ser":
            return by(lambda o: -energy_progress(o.mon))
        if k == "discard":
            return by(lambda o: -(1 if o.card.kind == "energy" else 2 if o.card.kind == "trainer" else 0))
        if k == "search":
            return by(lambda o: (10 if o.card.stage and any(m.name == o.card.evolvesFrom for m in game.all_mons(p)) else 0)
                      + (2 if o.card.kind == "energy" else 0))
        return opts[0].id

    async def setup_bench(self, game, p, basics):
        return [c.uid for c in basics]
