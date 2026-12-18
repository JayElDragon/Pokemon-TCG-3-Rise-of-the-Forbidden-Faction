"""Bounded tactical forecast. Models exchanges, not full future games.

A position contains only visible Pokemon, energy, conditions, prizes/deck
*counts*, and the CPU's own hand for current moves. Future attachments
are scenarios, not known cards. No simulated call to Game.perform, draw,
shuffle or coin ever touches the live engine.
"""
from collections import Counter
from math import comb
from time import perf_counter

from .engine import can_pay, XN, XPN


def missing(types, cost):
    pool = list(types)
    lack = 0
    colorless = 0
    for t in cost:
        if t == "Colorless":
            colorless += 1
        elif t in pool:
            pool.remove(t)
        else:
            lack += 1
    return lack + max(0, colorless - len(pool))


def outcomes(game, a, d, atk):
    """Damage distribution for common flip patterns; conservative interval
    approximation for more exotic attacks (never inspect a future coin/card)."""
    fx = atk.fx
    lo, hi = game.base_range(a, d, atk)
    opts = game.fd_opts(fx)
    if d.effects.shield and d.effects.shield.kind == "all":
        return ((0, 1.),)
    mult = fx.flipMulti or (len(a.energy_types) if fx.flipPerEnergy else 0)
    if lo == hi:
        base = [(lo, 1.)]
    elif mult and mult <= 10 and (hi - lo) % mult == 0:
        base = [(lo + k * (hi - lo) // mult, comb(mult, k) / 2**mult) for k in range(mult + 1)]
    elif fx.flipUntilTails:
        base = [(k * hi // 4, .5**(k + 1)) for k in range(4)] + [(hi, .5**4)]
    elif fx.bothHeadsBonus:
        base = [(lo, .75), (hi, .25)]
    else:
        base = [(lo, .5), (hi, .5)]
    # Confusion/Baby check can stop an otherwise certain KO.
    chance = (.5 if a.status.confused else 1.) * (.5 if d.card.baby else 1.)
    bins = Counter()
    for b, prob in base:
        bins[game.final_damage(a, d, b, **opts)[0]] += prob * chance
    if a.effects.sandAttack:
        for dmg in list(bins):
            bins[dmg] *= .5
        chance *= .5
    if d.card.powerKind == "transparency" and game.power_on(d):
        for dmg in list(bins):
            bins[dmg] *= .5
        chance *= .5
    if chance < 1:
        bins[0] += 1 - chance
    return tuple(bins.items())


class Planner:
    def __init__(self, g, p, profile, style, *, deadline=None):
        self.g, self.p, self.o = g, p, g.opp(p)
        self.profile, self.style = profile, style
        self.deadline = deadline if deadline is not None else perf_counter() + profile.budget_ms / 1000
        self.horizon = profile.horizon
        if self.horizon == 5 and len(p.bench) + len(self.o.bench) > 5:
            self.horizon = 4
        self.damage = {}
        self.future = {}
        self.models = {}
        self._baseline = None
        # Broad tendencies inferred from the table. Never inspect hidden
        # cards or assume a specific topdeck.
        self.public_energy = {}
        for q in (p, self.o):
            seen = Counter(c.energyType for m in g.all_mons(q) for c in m.energy)
            seen.update(c.energyType for c in q.discard if c.kind == "energy")
            self.public_energy[q.idx] = seen
        self.known_energy = Counter(c.energyType for c in p.hand if c.kind == "energy")

    def expired(self):
        return perf_counter() > self.deadline

    def bins(self, a, d, atk):
        key = (a.id, d.id, atk.name)
        if key not in self.damage:
            self.damage[key] = outcomes(self.g, a, d, atk)
        return self.damage[key]

    def repertoire(self, m):
        if m.id not in self.models:
            self.models[m.id] = self.g.attacks_of(m)
        return self.models[m.id]

    def estimate(self, a, d, en, supply=0, future=False):
        """Best expected attack against a candidate target with up to supply
        *hypothetical* future attachments. More missing energy lowers confidence."""
        if not a or not d:
            return 0.
        key = (a.id, d.id, tuple(en), supply, future)
        if key in self.future:
            return self.future[key]
        if not future and (a.status.asleep or a.status.paralyzed or a.effects.cantAttack or (
                a.effects.noAttack and a.effects.noAttack.target == d.id)):
            return 0.
        best = 0.
        for atk in self.repertoire(a):
            fx = atk.fx
            if ((fx.needsDefAsleep and not d.status.asleep) or (fx.oncePerPlay and a.used.get(atk.name))
                    or (fx.needsCounters and a.counters < fx.needsCounters)
                    or (fx.needsEqualEnergy and len(a.energy) != len(d.energy))
                    or (not future and a.effects.amnesia and a.effects.amnesia.atk == atk.name)
                    or (not future and a.effects.cooldown and a.effects.cooldown.atk == atk.name)
                    or (fx.needsType and fx.needsType not in en and not supply)):
                continue
            lack = missing(en, atk.cost)
            if lack > supply:
                continue
            mean = sum(n * prob for n, prob in self.bins(a, d, atk))
            if future and (a.status.asleep or a.status.paralyzed):
                mean *= .65
            # Extra energy is an assumption, never a guaranteed hidden draw.
            confidence = .73 ** lack
            if lack and self.horizon >= 4:
                q = self.g.owner_of(a)
                visible = self.public_energy[q.idx] if q is not None else Counter()
                colored = [t for t in atk.cost if t != "Colorless" and t not in en]
                if colored and visible:
                    confidence *= .65 + .33 * sum(bool(visible[t]) for t in colored) / len(colored)
                if q is self.p and colored and all(self.known_energy[t] for t in colored):
                    confidence = max(confidence, .87 ** lack)
            best = max(best, confidence * (mean + (7 if fx.status else 3 if fx.flipStatus else 0)))
        self.future[key] = best
        return best

    def exchange(self, me, them, hp, thp, men, ten, *, hit=0., stop=0., heal=0., extra=0.,
                 enemy_first=True, foe_bench=None):
        """Alternating replies with a small public-board model. A KO awards
        actual prize value, projects a promotion and discounts speculative plies."""
        if not me or not them:
            return 0.
        value = 0.
        my_prizes, their_prizes = len(self.p.prizes), len(self.o.prizes)
        my_deck, their_deck = len(self.p.deck), len(self.o.deck)
        my_bench = [m for m in self.g.all_mons(self.p) if m is not me]
        their_bench = list(foe_bench if foe_bench is not None else
                           (m for m in self.g.all_mons(self.o) if m is not them))
        # Poison damage in the real engine is resolved between turns.
        enemy_tick = 10 if them.status.poisoned else 0
        own_tick = 10 if me.status.poisoned else 0
        factor = 1.
        for ply in range(self.horizon + 1):
            if ply and self.expired():
                break
            ours = (ply % 2 == 0) != enemy_first
            if ply == 0:
                hp = min(me.max_hp, hp + heal) - own_tick
                thp -= hit + enemy_tick
                value += min(hit, them.hp_left) * .22
            elif ours:
                if my_deck <= 0:
                    return value - 95 * factor + extra
                my_deck -= 1
                dmg = self.estimate(me, them, men, (ply + 1) // 2, True)
                thp -= dmg + enemy_tick
                value += min(dmg, them.max_hp) * .17 * factor
            else:
                if their_deck <= 0:
                    return value + 95 * factor + extra
                their_deck -= 1
                dmg = self.estimate(them, me, ten, (ply + 1) // 2, True)
                hp -= dmg * (1 - stop if ply == 1 else 1) + own_tick
                value -= min(dmg, me.max_hp) * .18 * factor
            if thp <= 0:
                my_prizes -= them.prize_value
                value += (105 if my_prizes <= 0 or not their_bench else 29 * them.prize_value) * factor
                if my_prizes <= 0 or not their_bench:
                    break
                if self.horizon <= 2:
                    break
                them = max(their_bench, key=lambda b: b.hp_left + self.estimate(b, me, b.pay_types, 1, True))
                their_bench.remove(them)
                thp, ten, enemy_tick = them.hp_left, them.pay_types, (10 if them.status.poisoned else 0)
            if hp <= 0:
                their_prizes -= me.prize_value
                value -= (110 if their_prizes <= 0 or not my_bench else 31 * me.prize_value) * factor
                if their_prizes <= 0 or not my_bench:
                    break
                if self.horizon <= 2:
                    break
                me = max(my_bench, key=lambda b: b.hp_left + self.estimate(b, them, b.pay_types, 1, True))
                my_bench.remove(me)
                hp, men, own_tick = me.hp_left, me.pay_types, (10 if me.status.poisoned else 0)
            factor *= .74
        return value + extra

    def evaluate(self, me, them, men=None, ten=None, *, impact=0., heal=0., stop=0., extra=0.,
                 bins=None, reply=True, self_damage=0.):
        men = me.pay_types if men is None else men
        ten = them.pay_types if ten is None else ten
        # ply zero is the current attack, ply one the reply.
        hp = me.hp_left - self_damage
        kw = dict(stop=stop, heal=heal, extra=extra, enemy_first=False)
        options = bins or ((impact, 1.),)
        value = sum(prob * self.exchange(me, them, hp, them.hp_left, men, ten, hit=n, **kw)
                    for n, prob in options)
        # Expert opponents consider a second answer: a visible bench attacker
        # could replace the Active. A voluntary retreat must have payable cost;
        # backline without a real attack does not become a free counter.
        if reply and self.horizon >= 3 and len(options) <= 2 and not stop:
            pool = [x for x in self.g.all_mons(self.o) if x is not them]
            cost = self.g.retreat_cost(self.o, them)
            if (pool and not self.expired() and not (them.status.asleep or them.status.paralyzed
                    or them.effects.noRetreat) and len(ten) >= cost):
                direct = self.estimate(them, me, ten, 1, True)
                counter = max(pool, key=lambda b: self.estimate(b, me, b.pay_types, 1, True))
                incoming = self.estimate(counter, me, counter.pay_types, 1, True)
                mean = sum(n * prob for n, prob in options)
                if incoming > direct + 12 and mean < them.hp_left:
                    swap = self.exchange(me, counter, hp, counter.hp_left, men, counter.pay_types,
                                         foe_bench=[b for b in self.g.all_mons(self.o) if b is not counter],
                                         heal=heal, extra=extra, enemy_first=False)
                    # Counter is only a possible reply; keep value from hitting the old Active.
                    value = .66 * value + .34 * min(value, swap + mean * .22 + cost * 3)
        return value

    def finish_after(self, act):
        """Check common, deterministic endgame lines before speculative
        long-horizon scoring. The first action is always from legal_actions."""
        g, p, o = self.g, self.p, self.o
        me, them = p.active, o.active
        if self.horizon < 4 or g.turn == 1 or not me or not them:
            return False
        k, tk = act.kind, act.tkind
        attack = me
        defend = them
        added = []
        if k == "energy" and act.target is me:
            t, n = XPN.provides(me, act.card)
            added = [t] * n + ([act.card2.energyType] if act.card2 else [])
        elif k == "retreat" or (k == "trainer" and tk == "switch"):
            attack = act.target
            if not attack:
                return False
        elif k == "trainer" and tk == "gust" and act.target:
            defend = act.target
        else:
            return False
        if len(p.prizes) > defend.prize_value and o.bench:
            return False
        if (attack.card.powerKind in ("rebellion", "frogSong") or defend.card.baby
                or defend.card.powerKind in ("transparency", "timeTravel")
                or defend.tool_count("focusBand") or defend.effects.shield or attack.conditions()
                or attack.effects.cantAttack or attack.effects.noAttack or attack.effects.sandAttack
                or attack.effects.amnesia or attack.effects.cooldown):
            return False
        energies = attack.pay_types + added
        for atk in self.repertoire(attack):
            if not can_pay(energies, atk.cost) or atk.base <= 0:
                continue
            # The engine will revalidate on the next decision. Exclude
            # special permissions, recoil, conditional and coin-based hits.
            fx = atk.fx
            if any(fx.get(x) for x in ("x", "req", "afterAtk", "selfDamage", "flipSelfDamage", "riskyTails",
                                      "oncePerPlay", "needsDefAsleep", "needsType", "needsEqualEnergy",
                                      "needsCounters", "discard", "lure", "metronome", "bypass")):
                continue
            lo, hi = g.base_range(attack, defend, atk)
            if lo != hi or lo <= 0:
                continue
            if g.final_damage(attack, defend, lo, **g.fd_opts(fx))[0] >= defend.hp_left:
                return True
        return False

    def score(self, act, sc):
        me, them = self.p.active, self.o.active
        k, tk, m = act.kind, act.tkind, act.target
        if not me or not them:
            return sc
        if self.finish_after(act):
            return 140.
        legal_hit = lambda a, d, e=None: self.estimate(a, d, a.pay_types if e is None else e)
        allow_attack = self.g.turn != 1
        live = legal_hit(me, them) if allow_attack else 0.
        if self._baseline is None:
            self._baseline = self.evaluate(me, them, impact=live)
        base = self._baseline
        if k == "attack":
            atk = self.repertoire(me)[act.index]
            bins = self.bins(me, them, atk)
            ko = sum(pr for n, pr in bins if n >= them.hp_left)
            fx = atk.fx
            statuses = fx.status if isinstance(fx.status, (tuple, list)) else (fx.status,)
            flips = fx.flipStatus if isinstance(fx.flipStatus, (tuple, list)) else (fx.flipStatus,)
            stop = (.85 if "paralyzed" in statuses else .45 if "asleep" in statuses else
                    .35 if fx.shield or "paralyzed" in flips else .15 if fx.flipStatus else 0.)
            heal = min(me.damage, (fx.heal or 0) + (fx.healIfDamage or 0))
            v = self.evaluate(me, them, bins=bins, stop=stop, heal=heal,
                              self_damage=(fx.selfDamage or 0) + (fx.flipSelfDamage or 0) * .5)
            if self.horizon >= 4:
                # Convert successful ancillary effects into board value, not
                # raw damage. Especially important for control decks.
                if fx.headache:
                    v += min(21, 4 * len(self.o.hand))
                if fx.draw and len(self.p.deck) > fx.draw + 3:
                    v += 4 * fx.draw
                if fx.discard and len(me.energy) <= len(atk.cost):
                    v -= 12
                if fx.benchSnipe:
                    spread = fx.benchSnipe.n or 0
                    if any(0 < b.hp_left <= spread for b in self.o.bench):
                        v += 19
                if "poisoned" in statuses and not them.status.poisoned:
                    v += 10
            # Keep utility from damage, useful status, draw etc. from the real scorer.
            return sc + max(-29, min(40, (v - base) * .54)) + ko * 10
        if k == "energy":
            t, n = XPN.provides(m, act.card)
            after = m.pay_types + [t] * n
            if act.card2:
                after += [act.card2.energyType]
            if m is me:
                impact = legal_hit(me, them, after) if allow_attack else 0.
                v = self.evaluate(me, them, men=after, impact=impact)
                # Most extra energy should go to a usable backup, not pile up.
                if impact == live and len(after) > max((len(a.cost) for a in self.repertoire(m)), default=0):
                    sc -= 25 if self.horizon >= 2 else 13
                return sc + max(-16, min(28, (v - base) * .55))
            if self.horizon >= 2:
                now = self.estimate(m, them, m.pay_types, 1, True)
                ready = self.estimate(m, them, after, 1, True)
                next_threat = self.estimate(them, me, them.pay_types, 1, True)
                sc += max(0, ready - now) * (.65 if next_threat >= me.hp_left else .40)
                if self.horizon >= 3:
                    sc += max(0, self.estimate(m, them, after, 2, True) -
                              self.estimate(m, them, m.pay_types, 2, True)) * .18
            return sc
        if k == "retreat" or (k == "trainer" and tk == "switch" and m):
            impact = legal_hit(m, them) if allow_attack else 0.
            v = self.evaluate(m, them, impact=impact)
            if self.horizon >= 2 and not self.p.flags.energy and allow_attack:
                # Try a same-turn switch + attach from our own actual hand.
                for card in self.p.hand:
                    if (card.kind == "energy" and not self.expired() and not m.effects.noEnergy
                            and XN.can_attach(m, card)):
                        t, n = XPN.provides(m, card)
                        en = m.pay_types + [t] * n
                        new = legal_hit(m, them, en)
                        if new > impact:
                            impact = new
                            v = max(v, self.evaluate(m, them, men=en, impact=new) - 5)
            gain = v - base - (act.cost or 0) * 8
            if self.horizon >= 2 and impact >= them.hp_left and live < them.hp_left and (
                    len(self.p.prizes) <= them.prize_value or not self.o.bench):
                return max(sc, 96 + min(7, gain * .06))
            if gain >= 13:
                return max(sc, 50 + min(46, gain * .58))
            if live >= them.hp_left or gain < -15:
                return min(sc, 7)
            return sc
        if k != "trainer":
            return sc
        if tk == "gust" and m:
            hit = legal_hit(me, m) if allow_attack else 0.
            v = self.evaluate(me, m, impact=hit)
            gain = v - base
            if hit >= m.hp_left and live < them.hp_left:
                return max(sc, 82 + min(18, gain * .35))
            if gain > 19 and self.horizon >= 2:
                return max(sc, 51 + min(24, gain * .35))
            if gain < -10 and hit < m.hp_left:
                return min(sc, 16)
        if tk in ("energyRemoval", "superEnergyRemoval") and m:
            en = list(m.pay_types)
            if act.etype in en:
                en.remove(act.etype)
            else:
                en = en[:-1 if tk == "energyRemoval" else -2]
            diff = self.estimate(m, me, m.pay_types, 1, True) - self.estimate(m, me, en, 1, True)
            if m is them:
                v = self.evaluate(me, them, ten=en, impact=live)
                diff += max(0, v - base) * .55
            if self.horizon >= 2:
                return (27 if tk == "energyRemoval" else 17) + min(52, diff)
        if tk in ("potion", "superPotion") and m is me:
            v = self.evaluate(me, them, impact=live, heal=20 if tk == "potion" else 40)
            return sc + max(0, min(35, (v - base) * .65))
        return sc
