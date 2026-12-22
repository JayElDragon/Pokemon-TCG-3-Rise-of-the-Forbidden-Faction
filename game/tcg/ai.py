"""CPU duellists: legal actions, public tactics and bounded exchange forecasts."""
import asyncio
from collections import Counter
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
import os
import random

from .engine import can_pay, is_basic, XN
from .ai_profiles import PROFILES
from .ai_planner import Planner, missing


_decision_cache = ContextVar("ai_decision_cache", default=None)


def memo_move(fn):
    """Reuse pure evaluations for this one decision, not across game actions."""
    @wraps(fn)
    def cached(*args):
        cache = _decision_cache.get()
        if cache is None:
            return fn(*args)
        key = (fn, *args)
        if key not in cache:
            cache[key] = fn(*args)
        return cache[key]
    return cached


@memo_move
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


@memo_move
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
        # A safe free retreat achieves the same promotion without consuming a
        # Switch; do not spend the Trainer just because its score is higher.
        if a.cost == 0 and not (me.status.confused or me.effects.retreatTrap):
            tactical = switch_score(game, p, t)
            if tactical > 3:
                return tactical + 4
        return 50 if (stuck or me.hp_left <= 20) and better else 1
    if k == "trainer":
        # A Trainer's existence is not a reason to play it. This uses the
        # same tactical threshold at every difficulty (including Easy).
        if a.tkind == "switch":
            return switch_score(game, p, a.target)
        if a.ai is not None:
            return a.ai
        t, m = a.tkind, a.target
        ba = best_attack(game, p)
        if t == "potion":
            return 60 if m.damage >= 20 and m.hp_left <= 40 else 30 if m.damage >= 20 else 4
        if t == "superPotion":
            return 50 if m.damage >= 40 and len(m.energy) > 1 else 4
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
        if a.stadium == "luckyStadium" and len(p.deck) <= 8:
            return -1  # AI preference, not a restriction on either player's legal actions.
        return a.ai if a.ai is not None else 40
    return 0


# ---------------------------------------------------------------- the "hard" matchup sense
def _payable_with(m, extra):
    return [i for i, atk in enumerate(m.card.attacks) if can_pay(m.pay_types + extra, atk.cost)]


@memo_move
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


@memo_move
def threat(game, p, m):
    """How much the opposing Active can hit `m` for next turn (it may attach one more Energy)."""
    o = game.opp(p)
    them = o.active
    if not them or not m:
        return 0
    types = {t for atk in them.card.attacks for t in atk.cost if t != "Colorless"} or {them.card.type}
    return max([offense(game, o, them, m)] + [offense(game, o, them, m, (t,)) for t in types])


@memo_move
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


# A voluntary Switch is a consumable resource, not a movable turn action.
# Compare real legal attacks on both sides of the promotion, with an optional
# attachment from the CPU's own hand. Never run an engine action during a
# forecast; temporary positions and attachments are restored immediately.
@memo_move
def switch_attack_options(game, p, mon):
    active, foe = p.active, game.opp(p).active
    if not mon or not foe:
        return (0., False, 0., False)
    slot = p.bench.index(mon) if mon is not active else None
    if slot is not None:
        p.active, p.bench[slot] = mon, active

    token = _decision_cache.set(None)
    try:
        def evaluate():
            best = (0., False)
            for i, atk in game.available_attacks(p):
                outcome = attack_outcome(game, p, i, mon, foe)
                fx = atk.fx
                # A legal status/setup attack can be worthwhile even with
                # zero printed damage; avoid overvaluing recoil and coin risk.
                utility = (8 if fx.status else 4 if fx.flipStatus or fx.flipStatusEither else 0)
                if fx.draw and len(p.deck) > 3:
                    utility += min(12, fx.draw * 5)
                if fx.callFamily or fx.callFriend:
                    utility += 8
                if foe.effects.shield and foe.effects.shield.kind == "all":
                    damage = 0
                else:
                    damage = min(outcome["avg"], foe.hp_left)
                chance = .5 if mon.status.confused or mon.effects.sandAttack or foe.card.baby else 1.
                if foe.card.powerKind == "transparency" and game.power_on(foe):
                    chance *= .5
                recoil = fx.selfDamage or 0
                guaranteed = (chance == 1. and not foe.effects.shield
                              and not foe.tool_count("focusBand")
                              and foe.card.powerKind not in ("timeTravel", "transparency")
                              and not any(fx.get(x) for x in ("x", "req", "afterAtk", "riskyTails",
                                         "flipSelfDamage", "flipFail", "flipAll", "metronome",
                                         "lure", "selfDamage", "needsDefAsleep"))
                              and outcome["min"] >= foe.hp_left)
                if recoil >= mon.hp_left and not guaranteed:
                    continue
                value = max(0., (damage + utility) * chance - recoil * .5)
                best = max(best, (value, guaranteed), key=lambda v: (v[1], v[0]))
            return best

        now = evaluate()
        after = now
        if not p.flags.energy and game.turn != 1 and not mon.effects.noEnergy:
            seen = set()
            for card in p.hand:
                if (card.kind != "energy" or (card.special and card.name != "Double Colorless Energy")
                        or card.name in seen or not XN.can_attach(mon, card)):
                    continue
                seen.add(card.name)
                mon.energy.append(card)
                try:
                    after = max(after, evaluate(), key=lambda v: (v[1], v[0]))
                finally:
                    mon.energy.pop()
        return (*now, *after)
    finally:
        _decision_cache.reset(token)
        if slot is not None:
            p.bench[slot], p.active = mon, active


@memo_move
def switch_score(game, p, target):
    """Give Switch a positive score only for a material tactical improvement.

    A tied board state, speculative future Energy, or merely being able to
    promote another Pokémon never justifies burning a Trainer.
    """
    me, them = p.active, game.opp(p).active
    if not me or not them or target not in p.bench:
        return -12
    try:
        live, live_ko, prepared, prepared_ko = switch_attack_options(game, p, me)
        new, new_ko, new_prepared, new_prepared_ko = switch_attack_options(game, p, target)
        if live_ko or prepared_ko:
            return -12  # keep an available reliable KO, including a known legal attachment
        if new_ko or new_prepared_ko:
            return 91 if new_ko else 83
        # Stay with the Active if the same attachment could enable the same or
        # a better attack there. Otherwise promote a meaningfully stronger one.
        immediate_gain = new - live
        prepared_gain = new_prepared - prepared
        # Material gain must persist once the available attachment is considered.
        if immediate_gain >= 12 and (prepared_gain >= 8 or p.flags.energy):
            return 55 + min(24, immediate_gain * .5)
        if prepared_gain >= 20 and new_prepared > 0:
            return 52 + min(22, prepared_gain * .45)
        # Status can make an otherwise matching Active unable to function.
        if (me.status.asleep or me.status.paralyzed or me.status.confused or me.effects.cantAttack
                or me.effects.noAttack or me.effects.sandAttack):
            if new >= 6 and new > live and new_prepared >= prepared:
                return 61 + min(16, immediate_gain * .4)
        # Protect a damaged Pokémon when the opposing public board can KO it
        # next turn and the new Active has a materially safer position.
        incoming, incoming_new = threat(game, p, me), threat(game, p, target)
        tick = (20 if me.status.poisoned and me.status.poisoned == 2 else 10 if me.status.poisoned else 0)
        if me.status.burned:
            tick += 10  # expected checkup damage
        if ((incoming + tick >= me.hp_left)
                and target.hp_left - incoming_new >= 20
                and (incoming + tick - me.hp_left + target.hp_left - incoming_new) >= 20):
            return 62 + min(15, max(0, target.hp_left - incoming_new - 20) * .3)
    except Exception:
        if os.environ.get("AI_DEBUG"):
            raise
        # A forecast failure is not evidence that the card should be spent.
        return -12
    return -12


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


@memo_move
def plan_active(game, p):
    """The Pokemon the hard CPU wants fighting: the Active unless a benched one is clearly better
    and the Active can still get out (retreat is allowed and payable)."""
    me = p.active
    if not me or not p.bench:
        return me
    choices = [m for m in p.bench if m.id not in (p.flags.retreat_left or ())]
    if not choices:
        return me
    best = max(choices, key=lambda m: position_value(game, p, m))
    cost = game.retreat_cost(p, me)
    stuck = me.status.asleep or me.status.paralyzed or me.id in (p.flags.retreat_failed or ())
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
            if a.cost == 0 and not (me.status.confused or me.effects.retreatTrap):
                tactical = switch_score(game, p, a.target)
                if tactical > 3:
                    return max(sc, tactical + 4)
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
            return switch_score(game, p, a.target)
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
    def __init__(self, difficulty="standard", think_ms=450, *, personality="balanced", veteran=False,
                 rng=None, ng_plus=False):
        self.difficulty = "normal" if difficulty == "standard" else difficulty
        self.profile = PROFILES.get(self.difficulty, PROFILES["normal"])
        self.ng_plus = ng_plus
        if ng_plus:
            # Plan ahead and consider more legal moves, even on Easy. Still
            # scale by difficulty and cap the search for handheld performance.
            p = self.profile
            self.profile = p._replace(horizon=min(5, max(2, p.horizon + 1)),
                                      slip=p.slip * .5,
                                      candidates=max(10, p.candidates + 4),
                                      budget_ms=min(22, p.budget_ms + 5))
        self.personality = personality
        self.veteran = veteran
        self.slip = self.profile.slip
        self.think_ms = think_ms
        self.on_think = None
        self.rng = rng if rng is not None else random.Random()
        self._turn = None
        self._slip_pending = False

    async def _think(self):
        if self.on_think:
            await self.on_think(self.think_ms)

    def identity(self, game, p, a):
        """Small biases; never override a certain win or legal engine choices."""
        me, them = p.active, game.opp(p).active
        k = a.kind
        tk = a.tkind or ""
        role = self.personality
        if role == "aggressive":
            return 7 if k == "attack" or tk in ("plusPower", "gust") else 4 if k == "energy" and a.target is me else 0
        if role == "defensive":
            return 7 if tk in ("potion", "superPotion", "defender", "fullHeal") else 4 if k == "retreat" else 0
        if role == "control":
            return 9 if tk in ("energyRemoval", "superEnergyRemoval", "gust", "lass", "thoughtWave") else 3 if k == "stadium" else 0
        if role in ("combo", "strategist"):
            if tk in ("computerSearch", "pokemonTrader", "bill", "pokeBall") or k == "evolve":
                return 7
            if k == "energy" and a.target is not me:
                return 5
        if role == "risk" and k == "attack" and me is not None and them is not None:
            r = attack_outcome(game, p, a.index)
            return 8 if r["min"] < them.hp_left <= r["max"] else 0
        return 0

    def smart_score(self, game, p, a, s):
        n = self.profile.horizon
        me, them = p.active, game.opp(p).active
        k, tk = a.kind, a.tkind
        if k == "bench" and len(p.bench) >= 2 and n >= 2:
            # Leave room for a useful Basic or a Trainer that benches one.
            connected = any(x.evolvesFrom == a.card.name for x in p.hand)
            cheap = any(len(atk.cost) <= 1 and atk.base >= 10 for atk in a.card.attacks)
            return s - (5 if connected or cheap else 24)
        if k == "trainer" and n:
            if tk == "bill":
                return max(s, 106) if len(p.deck) > (7 if n >= 3 else 5) else min(s, 2)
            if tk == "professorOak":
                rest = [c for c in p.hand if c is not a.card]
                good = sum(c.evolvesFrom in {m.name for m in game.all_mons(p)} for c in rest
                           if c.kind == "pokemon" and c.stage)
                if len(p.deck) <= (9 if n >= 3 else 7):
                    return min(s, 0)
                if len(rest) <= 2 and not good:
                    return max(s, 91)
                if any(c.kind == "energy" for c in rest) and not p.flags.energy:
                    return min(s, 3)
                return s - good * 14
            if tk in ("plusPower", "defender", "potion", "superPotion") and s <= 5:
                return s - 7  # keep the card; don't burn it just to beat End Turn
            if tk == "computerSearch" and n >= 2:
                need_energy = not p.flags.energy and not any(c.kind == "energy" for c in p.hand)
                if need_energy and me and them and not best_attack(game, p):
                    return max(s, 66)
                if len(p.hand) >= 6 and len(p.deck) > 12:
                    return max(s, 40)
            if tk == "energyRetrieval" and n >= 2 and any(c.kind == "energy" for c in p.hand):
                return min(s, 2)
            if tk == "stadium" and n >= 2:
                ours = Counter(m.card.type for m in game.all_mons(p))
                foes = Counter(m.card.type for m in game.all_mons(game.opp(p)))
                common = {"cinnabar": "Fire", "pewter": "Fighting", "cerulean": "Water",
                          "saffron": "Psychic", "energy": "Lightning"}.get(a.card.stadium)
                if common:
                    s += (ours[common] - foes[common]) * 9
                if game.stadium is not None and game.stadium.owner == p.idx:
                    s -= 19  # do not trade in your own Stadium without a reason
            if n >= 3 and tk in ("imposterOak", "sabrinasGaze", "impostorOakRevenge") and len(game.opp(p).deck) <= 2:
                return min(s, 2)  # don't refill a deck that is about to run out
            if n >= 3 and len(p.deck) <= 4 and tk in (
                    "erika", "gambler", "billsTeleporter", "mistysWrath", "mailFromBill", "computerError"):
                return -10
        return s

    @staticmethod
    def certain_win(game, p, a):
        if a.kind != "attack" or not p.active or not game.opp(p).active or p.active.status.confused:
            return False
        me, them = p.active, game.opp(p).active
        if (them.card.baby or them.card.powerKind in ("transparency", "timeTravel") or
                any(t.card.tkind == "focusBand" for t in them.tools) or me.effects.sandAttack or
                me.card.powerKind == "rebellion" or (them.effects.shield and them.effects.shield.kind == "all") or
                (len(p.prizes) > them.prize_value and game.opp(p).bench)):
            return False
        r = attack_outcome(game, p, a.index)
        fx = r["atk"].fx
        if (fx.x or fx.req or fx.afterAtk or fx.noWR or fx.noWROnly or fx.selfDamage or fx.needsDefAsleep
                or fx.metronome or fx.lure or fx.flipShield or fx.riskyTails or fx.flipFail or fx.flipAll or fx.flipUntilTails):
            return False
        return r["min"] >= them.hp_left

    async def choose_action(self, game, p, actions):
        await self._think()
        token = _decision_cache.set({})
        try:
            # Cycling between free-retreat Pokemon wastes actions; don't go back
            # to an Active the CPU already deliberately retreated this turn.
            left = p.flags.retreat_left or ()
            choices = [a for a in actions if a.kind != "retreat" or a.target.id not in left]
            # Filter only AI preferences, not engine legality. This gate takes
            # place before planner adjustments and random difficulty slips, so
            # neither can resurrect a purposeless Switch on a score tie.
            safe_retreats = {a.target.id for a in choices if a.kind == "retreat" and a.cost == 0
                             and p.active and not (p.active.status.confused or p.active.effects.retreatTrap)}
            choices = [a for a in choices if not (a.kind == "trainer" and a.tkind == "switch" and (
                switch_score(game, p, a.target) <= 3 or a.target.id in safe_retreats))]
            return await self._select(game, p, choices or actions)
        finally:
            _decision_cache.reset(token)

    def _needs_opening_bench(self, game, p):
        """Protect the first turn on hard modes and against veteran NPCs on Normal."""
        return (1 <= game.turn <= 2 and p.active is not None and not p.bench and
                (self.profile.horizon >= 2 or (self.difficulty == "normal" and self.veteran)))

    def _opening_bench_action(self, game, p, actions):
        if not self._needs_opening_bench(game, p):
            return None
        bench = [a for a in actions if a.kind == "bench"]
        if bench:
            return max(bench, key=lambda a: self.search_quality(game, p, a.card))
        # Use only legal actions and count the cards available, never peek at their order.
        trainers = {a.tkind: a for a in actions if a.kind == "trainer"}
        for kind, minimum in (("bill", 8), ("pokemonTrader", 7), ("masterBall", 7),
                              ("pokeBall", 7), ("computerSearch", 7), ("professorElm", 9)):
            if kind in trainers and len(p.deck) >= minimum:
                return trainers[kind]
        return None

    async def _select(self, game, p, actions):
        deadline = perf_counter() + self.profile.budget_ms / 1000
        current = (id(game), game.turn)
        if self._turn != current:
            self._turn = current
            self._slip_pending = bool(self.slip and self.rng.random() < self.slip)
        if len(actions) == 1:
            return actions[0]
        for a in actions:
            if self.certain_win(game, p, a):
                return a
        opening = self._opening_bench_action(game, p, actions)
        if opening is not None:
            return opening
        scores = []
        for i, a in enumerate(actions):
            if i and i % 8 == 0:
                await asyncio.sleep(0)
            scores.append(cpu_score(game, p, a))
        if self.profile.horizon >= 1:
            for i, a in enumerate(actions):
                if i and i % 5 == 0:
                    await asyncio.sleep(0)
                if i and perf_counter() >= deadline and a.kind not in ("attack", "end"):
                    continue
                if self.profile.horizon >= 2 or (a.kind in ("energy", "attack", "retreat")
                                                 or (a.kind == "trainer" and a.tkind in ("switch", "gust"))):
                    evaluated = hard_score(game, p, a, scores[i])
                    scores[i] = (scores[i] + evaluated) / 2 if self.profile.horizon == 1 else evaluated
                scores[i] = self.smart_score(game, p, a, scores[i])
        for i, a in enumerate(actions):
            if scores[i] > 5 and a.kind not in ("end",):
                scores[i] += self.identity(game, p, a)
            if self.veteran and scores[i] >= 8 and a.kind in ("evolve", "attack"):
                scores[i] += 3
        if self.profile.horizon and p.active and game.opp(p).active:
            planner = Planner(game, p, self.profile, self.personality, deadline=deadline)
            supported = {"gust", "switch", "energyRemoval", "superEnergyRemoval", "potion", "superPotion"}
            interesting = [i for i, a in enumerate(actions) if a.kind in ("attack", "energy", "retreat")
                           or (a.kind == "trainer" and a.tkind in supported)]
            # Consider attacks and alternative lanes before filtering out
            # actions that only look weak in the one-step baseline.
            picks = sorted(interesting, key=lambda i: (actions[i].kind == "attack", scores[i]), reverse=True)
            for j, i in enumerate(picks[:self.profile.candidates]):
                if j and j % 3 == 0:
                    await asyncio.sleep(0)
                if planner.expired():
                    break
                adjusted = planner.score(actions[i], scores[i])
                if not planner.expired():
                    scores[i] = adjusted
        winner = max(range(len(actions)), key=scores.__getitem__)
        if self._slip_pending:
            # Exactly one opportunity per turn (does not stockpile if no
            # close alternative). Never choose End Turn to miss a free attack.
            alternatives = [i for i, a in enumerate(actions)
                            if i != winner and a.kind != "end" and scores[i] >= max(12, scores[winner] - 18)
                            and (scores[winner] < 85 or a.kind == actions[winner].kind)]
            if alternatives:
                self._slip_pending = False
                return actions[self.rng.choice(alternatives)]
        return self._focused_energy(game, p, actions, actions[winner])

    @staticmethod
    def _energy_attack_quality(game, p):
        """Compare real legal attacks, not raw energy or unattainable costs."""
        me, foe = p.active, game.opp(p).active
        best = 0, False
        for i, atk in game.available_attacks(p):
            r = attack_outcome(game, p, i)
            fx = atk.fx
            if (fx.selfDamage or 0) >= me.hp_left and r["min"] < foe.hp_left:
                continue
            effect = 8 if fx.status else 4 if fx.flipStatus or fx.flipStatusEither else 0
            power = r["avg"] + effect
            ko = r["min"] >= foe.hp_left
            best = max(best, (power, ko), key=lambda item: (item[1], item[0]))
        return best

    def _focused_energy(self, game, p, actions, choice):
        """Finish one backup only when it doesn't cost the Active a good attack."""
        active = p.active
        if self.profile.horizon < 2 or choice.kind != "energy" or not active or not p.bench:
            return choice
        if game.turn == 1 or active.status.confused:
            return choice

        def plain(a):
            return a.kind == "energy" and not a.card2 and (
                not a.card.special or a.card.name == "Double Colorless Energy")

        if not plain(choice):
            return choice
        cur, ko = self._energy_attack_quality(game, p)

        def quality(a=None, slot=None):
            # Temporarily project a legal single attachment and, for a benched
            # Pokemon, its position after promotion. No hooks or draws run.
            if slot is not None:
                p.active, p.bench[slot] = p.bench[slot], active
            flags_energy = p.flags.energy
            hand_index = None
            if a is not None:
                hand_index = p.hand.index(a.card)
                p.hand.pop(hand_index)
                a.target.energy.append(a.card)
                p.flags.energy = True
            token = _decision_cache.set(None)
            try:
                return self._energy_attack_quality(game, p)
            finally:
                _decision_cache.reset(token)
                if a is not None:
                    a.target.energy.pop()
                    p.hand.insert(hand_index, a.card)
                    p.flags.energy = flags_energy
                if slot is not None:
                    p.bench[slot], p.active = p.active, active

        eligible = [a for a in actions if plain(a)]
        # Keep a legal KO or a substantial upgrade on the Active.
        if ko:
            return choice
        best_active, best_value = None, (0, False)
        for a in eligible:
            if a.target is not active:
                continue
            value = quality(a)
            if (value[1], value[0], a is choice) > (best_value[1], best_value[0], best_active is choice):
                best_active, best_value = a, value
        if best_active is not None and (best_value[1] or
                (cur <= 0 < best_value[0]) or (cur > 0 and best_value[0] >= cur + 15)):
            return best_active
        if cur <= 0:
            return choice

        slots = {m.id: i for i, m in enumerate(p.bench)}
        if any(quality(slot=i)[0] > 0 for i in slots.values()):
            return choice
        best, rank = choice, (False, 0, 0, False)
        for a in eligible:
            if a.target is active:
                continue
            # Only redirect if this attachment alone completes a useful attack.
            power, finish_ko = quality(a, slots[a.target.id])
            if power <= 0:
                continue
            # Preserve the attack even if a legal Active attack depends on the
            # contents of the hand or the Energy present on the bench.
            after, after_ko = quality(a)
            if after < cur or (ko and not after_ko):
                continue
            candidate = finish_ko, power, a.target.hp_left, a is choice
            if candidate > rank:
                best, rank = a, candidate
        return best

    def search_quality(self, game, p, card):
        me = p.active
        mons = game.all_mons(p)
        if card.kind == "energy":
            if self.profile.horizon and not p.flags.energy and not any(x.kind == "energy" for x in p.hand):
                return 16 + (10 if me and energy_progress(me, me.pay_types + [card.energyType]) >
                             energy_progress(me) else 0)
            return 2
        if card.kind == "pokemon":
            if card.stage and any(m.name == card.evolvesFrom for m in mons):
                return 25 if self.profile.horizon else 10
            if card.stage:
                return 0
            return (16 if len(p.bench) == 0 else 6) + (card.hp or 0) / 30
        if self.profile.horizon >= 2:
            return 12 if card.tkind in ("bill", "professorOak", "gust", "switch") else 3
        return 1

    async def choose(self, game, p, prompt):
        opts = prompt.options
        if len(opts) == 1:
            return opts[0].id
        k = prompt.kind
        if k == "prize":
            return self.rng.choice(opts).id
        if k in ("quiz", "rps"):
            known = [o for o in opts if k == "quiz" and o.ai == 2]
            if known:
                return known[0].id
            if k == "quiz" and self.profile.horizon >= 3 and all(o.id in ("pokemon", "trainer", "energy") for o in opts):
                q = game.opp(p)
                # Learn broad tendencies from cards visibly played/discarded,
                # not from the hidden pile that the guess is about.
                seen = Counter(c.kind for m in game.all_mons(q) for c in m.all_cards())
                seen.update(c.kind for c in q.discard)
                weights = [max(1, 3 + seen[o.id]) for o in opts]
                return self.rng.choices(opts, weights=weights, k=1)[0].id
            return self.rng.choice(opts).id

        def by(f):
            return max(opts, key=f).id

        if k == "setup-active":
            if self.ng_plus:
                return by(lambda o: self._ng_opening_active(game, p, o.card))
            if not self.profile.horizon:
                return by(lambda o: o.card.hp + (0 if o.card.retreat else 10))
            types = [c.energyType for c in p.hand if c.kind == "energy"]
            return by(lambda o: o.card.hp * .25 - o.card.retreat * 2 +
                      max((a.base * .25 - missing(types, a.cost) * 11 - len(a.cost) * 4
                           for a in o.card.attacks), default=0) +
                      (7 if any(c.evolvesFrom == o.card.name for c in p.hand) else 0))
        if k == "promote" and self.profile.horizon:
            return by(lambda o: position_value(game, p, o.mon))
        if k in ("promote", "whirlwind"):
            return by(lambda o: o.mon.hp_left / 10 + energy_progress(o.mon) * 10)
        if k == "search" and self._needs_opening_bench(game, p) and not any(is_basic(c) for c in p.hand):
            basics = [o for o in opts if o.card is not None and is_basic(o.card)]
            if basics:
                return max(basics, key=lambda o: self.search_quality(game, p, o.card)).id
        if k == "search" and self.profile.horizon >= 2 and all(o.card is not None for o in opts):
            return by(lambda o: self.search_quality(game, p, o.card) + (o.ai or 0) * .18)
        if k == "discard" and self.profile.horizon >= 2 and all(o.card is not None for o in opts):
            own = set(c.uid for c in p.hand)
            if all(o.card.uid in own for o in opts):
                # A card-specific score may encode the effect itself; use it
                # first and keep important resources on ties.
                return by(lambda o: ((o.ai or 0), -self.search_quality(game, p, o.card)))
        if any(o.ai is not None for o in opts):
            return by(lambda o: o.ai or 0)
        if k == "lure":
            return by(lambda o: -o.mon.hp_left)
        if k == "ser":
            return by(lambda o: -energy_progress(o.mon))
        if k == "discard" and all(o.card is not None for o in opts):
            return by(lambda o: -(1 if o.card.kind == "energy" else 2 if o.card.kind == "trainer" else 0))
        if k == "search" and all(o.card is not None for o in opts):
            return by(lambda o: self.search_quality(game, p, o.card))
        return opts[0].id

    def _ng_opening_active(self, game, p, card):
        # Compare the next legal single attachment rather than treating the
        # whole opening hand as Energy already in play. The player's face-up
        # Active is public; the player's hand and deck are never consulted.
        units = [[c.energyType] for c in p.hand if c.kind == "energy" and c.energyType]
        if any(c.name == "Double Colorless Energy" for c in p.hand):
            units.append(["Colorless", "Colorless"])
        foe = game.opp(p).active
        their = foe.card if foe else None
        score = card.hp * .30 - card.retreat * 3
        if their:
            score += 12 if card.resistance == their.type else 0
            score -= 14 if card.weakness == their.type else 0
        if any(c.evolvesFrom == card.name for c in p.hand):
            score += 8

        def attack_value(a):
            base = a.base
            if a.fx.riskyTails or a.fx.flipFail or a.fx.req:
                base *= .65
            if their:
                if their.weakness == card.type:
                    base *= 2
                if their.resistance == card.type:
                    base = max(0, base - 30)
            status = 7 if a.fx.status or a.fx.flipStatus else 0
            ready = not a.cost or any(can_pay(t, a.cost) for t in units)
            if ready:
                return 17 + base * .48 + status
            return base * .13 + status - 6 * len(a.cost)

        return score + max((attack_value(a) for a in card.attacks), default=0)

    async def setup_bench(self, game, p, basics):
        if self.profile.horizon < 2:
            return [c.uid for c in basics]
        types = [c.energyType for c in p.hand if c.kind == "energy"]

        def score(c):
            return (c.hp or 0) / 8 + max((x.base / 4 - missing(types, x.cost) * 8 for x in c.attacks), default=0) + (
                14 if any(x.evolvesFrom == c.name for x in p.hand) else 0)
        unique = {}
        for c in sorted(basics, key=score, reverse=True):
            if not p.active or c.name != p.active.name or not unique:
                unique.setdefault(c.name, c)
        chosen = list(unique.values())[:3] or basics[:1]
        return [c.uid for c in chosen]
