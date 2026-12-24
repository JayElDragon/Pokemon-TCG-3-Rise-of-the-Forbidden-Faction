"""Rules engine for classic (1999-2000) Pokemon TCG duels.

A Python port of the classic-era rules of Pokemon TCG Academy's engine.js
(MIT licence, Fatih Kadir Akin). No drawing here: the duel screen and the AI
plug in through `controllers` and `hooks`, and every choice is awaited, so the
duel runs as an asyncio task next to the game loop.

Log lines and action labels are (key, params) pairs; tcg.text turns them into
English sentences.
"""
from math import comb
import random

from .cards import CARDS, PRIZES, HAND_SIZE, MAX_BENCH, Obj, deck_list
from . import extra_fx as X
from . import extra_powers as XP
from . import extra_neo as XN
from . import extra_trainers as XT
from . import extra_powers_neo as XPN
from . import extra_trainers_neo as XTN

_uid = [1]
_mon_id = [1]
STAGES = ["Basic", "Stage 1", "Stage 2"]


def shuffle(a):
    random.shuffle(a)
    return a


def coin():
    return random.random() < 0.5


def is_basic(c):
    return c.kind == "pokemon" and c.stage == 0


def condition_opening(deck, minimum):
    """Condition a shuffled deck on its opening hand having enough Basic cards.

    The number of Basics is sampled from the normal draw distribution, restricted
    to valid hands. Shuffling each partition preserves random card order and every
    card instance, including duplicate printings. Return False for a deck with no
    Basics, as it cannot be set up at all.
    """
    size = min(HAND_SIZE, len(deck))
    if sum(is_basic(c) for c in deck[-size:]) >= minimum:
        return True
    basics = [c for c in deck if is_basic(c)]
    if not basics:
        return False
    others = [c for c in deck if not is_basic(c)]
    lo = max(min(minimum, size, len(basics)), size - len(others))
    hi = min(size, len(basics))
    weights = [comb(len(basics), n) * comb(len(others), size - n) for n in range(lo, hi + 1)]
    pick = random.randrange(sum(weights))
    for n, weight in enumerate(weights, lo):
        if pick < weight:
            break
        pick -= weight
    shuffle(basics)
    shuffle(others)
    hand = shuffle(basics[:n] + others[:size - n])
    deck[:] = shuffle(basics[n:] + others[size - n:]) + hand
    return True


def make_card(cid):
    c = Obj(CARDS[cid])
    c.uid = _uid[0]
    _uid[0] += 1
    return c


def make_deck(spec):
    out = []
    for cid, n in deck_list(spec).items():
        for _ in range(n):
            out.append(make_card(cid))
    return shuffle(out)


# Log/label parameter helpers, resolved by tcg.text.
def C(card):
    return {"$card": card} if card is not None else ""


def PL(p):
    return {"$pl": p.idx}


def ST(s):
    return {"$st": s}


def COIN(h):
    return {"$coin": h}


def is_type(t, typ):
    return t == typ or ("|" in t and typ in t.split("|"))


def can_pay(types, cost):
    pool = list(types)
    for c in cost:
        if c == "Colorless":
            continue
        i = pool.index(c) if c in pool else -1
        if i < 0:
            i = next((k for k, t in enumerate(pool) if "|" in t and c in t.split("|")), -1)
        if i < 0:
            return False
        pool.pop(i)
    return len(pool) >= sum(1 for c in cost if c == "Colorless")


def as_list(x):
    if x is None or x is False:
        return []
    return list(x) if isinstance(x, (list, tuple)) else [x]


def unique_by_name(cards):
    seen, out = set(), []
    for c in cards:
        if c.name not in seen:
            seen.add(c.name)
            out.append(c)
    return out


def kept_effects(effects):
    return Obj({k: v for k, v in (effects or {}).items() if (v or {}).get("src") == "ability" or k == "movedActive"})


def is_koffing_line(m):
    return m.name in ("Koffing", "Weezing", "Dark Weezing")


ACTIVE_POWERS = {"pollenStench", "longDistanceHypnosis", "matterExchange", "energyCharge", "emerge"}
COPYABLE = {"potion", "superPotion", "switch", "gust", "energyRemoval", "superEnergyRemoval", "bill", "professorOak", "lass",
            "energyRetrieval", "computerSearch", "fullHeal", "pokemonCenter", "pokedex", "pokeBall", "energySearch", "gambler",
            "pokemonTrader", "imposterOak", "erika", "brock", "erikasPerfume", "mistysWrath", "secretMission", "blainesGamble",
            "sabrinasGaze", "maxRevive", "fervor", "warpPoint"}

_live = [None]


class Mon:
    """A Pokemon in play: a stack of cards (Basic + evolutions) with Energy, damage, conditions and effects."""

    def __init__(self, card, turn):
        self.id = _mon_id[0]
        _mon_id[0] += 1
        self.stack = [card]
        self.energy = []
        self.tools = []      # PlusPower / Defender: Obj(card, expires)
        self.damage = 0
        self.status = Obj()  # poisoned, asleep, paralyzed, confused, burned
        self.effects = Obj()
        self.used = {}
        self.played_turn = turn
        self.prize_value = 1
        self.shape = None    # Brock's Ninetales: the Evolution card it is shapeshifted into

    @property
    def card(self):
        c = self.stack[-1]
        if self.shape is not None or c.powerKind == "transform":
            return XP.card_of(self, c)
        return c

    @property
    def name(self):
        return self.card.name

    @property
    def max_hp(self):
        return XP.max_hp(self, self.effects.maxHp.n if self.effects.maxHp else self.card.hp) + XTN.hp_bonus(_live[0], self)

    @property
    def hp_left(self):
        return max(0, self.max_hp - self.damage)

    @property
    def counters(self):
        return self.damage // 10

    @property
    def energy_types(self):
        out = []
        for e in self.energy:
            t, n = XPN.provides(self, e)
            out += [t] * n
        return XP.energy_types(self, out) if self.stack[-1].powerKind == "photosynthesis" else out

    @property
    def pay_types(self):
        blocked = self.status.asleep or self.status.confused or self.status.paralyzed
        if self.card.powerKind == "energyBurn" and not blocked and not self.effects.noPower:
            return ["Fire"] * len(self.energy_types)
        return XP.pay_types(self, self.energy_types)

    def conditions(self):
        return [k for k, v in self.status.items() if v]

    def tool_count(self, tkind):
        return sum(1 for t in self.tools if t.card.tkind == tkind)

    def all_cards(self):
        return self.stack + self.energy + [t.card for t in self.tools] + ([self.shape] if self.shape is not None else [])


class Player:
    def __init__(self, idx, deck_spec):
        self.idx = idx
        self.deck = make_deck(deck_spec)
        self.hand = []
        self.discard = []
        self.prizes = []
        self.active = None
        self.bench = []
        self.flags = Obj(energy=False, retreat=False, powers={})
        self.until = Obj()


class Game:
    def __init__(self, decks, controllers, hooks=None):
        self.players = [Player(i, decks[i]) for i in range(2)]
        self.stadium = None  # Shared field; owner is only for discard and attribution.
        _live[0] = self
        self.controllers = controllers
        self.hooks = hooks or {}
        self.turn = 0
        self.current = None
        self.first = None
        self.phase = "setup"
        self.winner = None
        self.win_reason = None
        self.attacking = None
        self.multi_heads = 0
        self.powers_off = 0
        self.prizes_face_up = False

    # ---------------- helpers ----------------
    async def _hook(self, name, *args):
        if "on_achievement" in self.hooks:
            if name == "on_evolve":
                self._hook_sync("on_achievement", "evolve", args[0], args[-1])
            elif name == "on_attach" and getattr(args[-1], "kind", None) == "energy":
                self._hook_sync("on_achievement", "energy", args[0], args[-1])
        f = self.hooks.get(name)
        if f:
            r = f(*args)
            if hasattr(r, "__await__"):
                return await r
            return r

    def _hook_sync(self, name, *args):
        f = self.hooks.get(name)
        if f:
            f(*args)

    def opp(self, p):
        return self.players[1 - p.idx]

    def owner_of(self, m):
        for q in self.players:
            if m in self.all_mons(q):
                return q
        return None

    def stadium_is(self, k):
        return bool(self.stadium) and self.stadium.card.stadium == k

    def power_on(self, m, always=False):
        k = m.card.powerKind if m else None
        if not k or m.effects.noPower or XPN.power_blocked(self, m):
            return False
        if getattr(self, "powers_off", 0) >= self.turn:
            return False
        if not always and (m.status.asleep or m.status.confused or m.status.paralyzed):
            return False
        if k != "toxicGas" and any(x.card.powerKind == "toxicGas" and self.power_on(x) for q in self.players for x in self.all_mons(q)):
            return False
        return True

    def attacks_of(self, m):
        own = XPN.attacks(self, m, m.card.attacks)
        if m.card.powerKind != "psylink" or not self.power_on(m):
            return XT.attacks_of(self, m, own)
        q = self.owner_of(m)
        seen = {a.name for a in own}
        extra = []
        for x in (self.all_mons(q) if q else []):
            if x is m or x.card.type != "Psychic":
                continue
            for a in x.card.attacks:
                if a.name not in seen:
                    seen.add(a.name)
                    extra.append(Obj(a, copied=True))
        return XT.attacks_of(self, m, own + extra)

    def retreat_cost(self, p, m):
        c = m.card.retreat
        c -= sum(1 for b in p.bench if b.card.powerKind == "retreatAid" and self.power_on(b))
        if self.stadium_is("cerulean") and "Misty" in m.name:
            c -= 1
        if XPN.retreat_free(self, p, m) or XTN.retreat_free(m):
            return 0
        c += XTN.retreat_extra(self, m)
        if p.active is m:
            c += XP.retreat_extra(self, p)
        c += XT.retreat_extra(self)
        if m.effects.retreatUp:
            c += m.effects.retreatUp.n
        return max(0, c)

    def retreat_block_reason(self, p):
        """Explain the same rules that determine whether the Active may retreat."""
        a = p.active
        if a is None:
            return "No Active Pokemon"
        if not p.bench:
            return "No Benched Pokemon"
        if a.id in (p.flags.retreat_failed or ()):
            return "Confused retreat failed this turn"
        if a.status.asleep:
            return "Asleep"
        if a.status.paralyzed:
            return "Paralyzed"
        nr = a.effects.noRetreat
        o = self.opp(p)
        if nr:
            if nr.holder is None:
                return "Blocked by an attack effect"
            if o.active and o.active.id == nr.holder:
                return "Blocked by %s's Mean Look" % o.active.name
        if XT.no_retreat(a):
            return "This Trainer cannot retreat"
        if XPN.no_retreat(self, p, a):
            return "Blocked by %s's Pokemon Power" % o.active.name
        short = self.retreat_cost(p, a) - len(a.energy_types)
        if short > 0:
            return "Needs %d more Energy" % short
        return ""

    def release_retreat_holds(self, p, holder):
        """Holder-dependent effects end as soon as that Pokemon leaves/evolves."""
        for m in self.all_mons(self.opp(p)):
            nr = m.effects.noRetreat
            if nr and nr.holder == holder.id:
                m.effects.pop("noRetreat", None)

    def bench_max(self):
        return 4 if self.stadium_is("narrow") else MAX_BENCH

    def all_mons(self, p):
        return [x for x in [p.active] + p.bench if x]

    def slot(self, p, m):
        return {"$slot": ["active"] if p.active is m else ["bench", p.bench.index(m) + 1]}

    def log(self, key, params=None, kind="sys", pl=None):
        self._hook_sync("on_log", key, params or {}, kind, pl)

    def plog(self, p, key, params=None):
        d = {"P": PL(p)}
        d.update(params or {})
        self.log(key, d, "you" if p.idx == 0 else "opp", p.idx)

    def learn(self, key, params=None):
        pass

    def update(self):
        self._hook_sync("on_achievement","update")
        self._hook_sync("on_update", self)

    async def pause(self, ms):
        await self._hook("pause", ms)

    async def ask(self, p, prompt):
        return await self.controllers[p.idx].choose(self, p, Obj(prompt))

    async def pick(self, p, kind, title, text, options, params=None, en=""):
        return await self.ask(p, dict(kind=kind, title=title, text=text, params=params or {}, options=options, en=en))

    async def pick_mon(self, p, kind, mons, text, params=None, en="", ai=lambda m: 0):
        mons = [m for m in mons if m]
        if not mons:
            return None
        if len(mons) == 1:
            return mons[0]
        i = await self.pick(p, kind, "prompt.gen.title", text, [Obj(id=str(m.id), mon=m, ai=ai(m)) for m in mons], params, en)
        return next((m for m in mons if str(m.id) == i), mons[0])

    async def yes_no(self, p, text, params, en, ai_yes=1):
        i = await self.pick(p, "yesno", "prompt.gen.title", text, [
            Obj(id="yes", label=("opt.yes", {}), en="Yes.", ai=ai_yes), Obj(id="no", label=("opt.no", {}), en="No.", ai=0)], params, en)
        return i == "yes"

    async def pick_card(self, p, kind, cards, text, params=None, en="", none=False, ai=lambda c: 0, unique=True):
        lst = unique_by_name(cards) if unique else list(cards)
        if not lst:
            return None
        opts = [Obj(id=str(c.uid), card=c, ai=ai(c)) for c in lst]
        if none:
            opts.append(Obj(id="none", label=("opt.none", {}), en="Choose nothing.", ai=-1))
        i = await self.pick(p, kind, "prompt.gen.title", text, opts, params, en)
        return next((c for c in lst if str(c.uid) == i), None)

    def energy_retrieval_limit(self, card):
        """(Hand cost, maximum return, optional early stop) from the printed card rules."""
        if card.tkind == "energyRetrieval":
            return 1, 2, True
        if card.tkind == "superEnergyRetrieval":
            return 2, 4, False
        raise ValueError("Not an Energy Retrieval trainer")

    @staticmethod
    def basic_retrieval_pool(p):
        # In these classic sets Darkness, Metal, Rainbow, DCE, Recycle, etc. are
        # Special Energy and cannot satisfy a request for Basic Energy.
        return [x for x in p.discard if x.kind == "energy" and not x.special]

    def can_energy_retrieval(self, p, card):
        n, _, _ = self.energy_retrieval_limit(card)
        return sum(x is not card for x in p.hand) >= n and bool(self.basic_retrieval_pool(p))

    async def plan_energy_retrieval(self, p, card):
        """Choose a complete trade before committing anything.

        The original discard pile is captured before the hand trade, so the
        card(s) just paid for the effect can never be retrieved immediately.
        A physical uid is used for each choice, including identical copies.
        Returning None (Cancel / Back / malformed selection) leaves all zones
        unchanged, and the caller may offer the trainer again.
        """
        cost_n, max_return, optional = self.energy_retrieval_limit(card)
        hand = [x for x in p.hand if x is not card]
        pool = self.basic_retrieval_pool(p)
        if len(hand) < cost_n or not pool:
            return None
        target_n = min(max_return, len(pool))
        costs, chosen = [], []
        cancel = Obj(id="cancel", label=("Cancel play", {}), ai=-1000)
        for k in range(cost_n):
            # Score only known, owned cards; keep useful resources on ties.
            en_count = sum(x.kind == "energy" for x in hand)
            def cost_score(x):
                if x.kind == "trainer":
                    return 3
                if x.kind == "energy":
                    return 2 if en_count > 2 and sum(y.energyType == x.energyType for y in hand if y.kind == "energy") > 1 else 0
                return 2 if sum(y.name == x.name for y in hand) > 1 else 1
            opts = [Obj(id=str(x.uid), card=x, ai=cost_score(x)) for x in hand] + [cancel]
            choice = await self.pick(p, "retrievalCost", "prompt.discard1.title",
                                     "prompt.q.discardK", opts, {"c": C(card), "k": k + 1, "n": cost_n})
            x = next((x for x in hand if str(x.uid) == str(choice)), None)
            if x is None:
                return None
            costs.append(x)
            hand.remove(x)
        for k in range(target_n):
            # Prefer Basic Energy that addresses the Active's attack requirements,
            # then the bench. Already chosen cards and remaining hand reduce need.
            held = [x for x in hand + chosen if x.kind == "energy"]
            def energy_score(x):
                t = x.energyType
                already = sum(y.energyType == t for y in held)
                score = 1
                for m in self.all_mons(p):
                    need = max((a.cost.count(t) for a in (m.card.attacks or [])), default=0)
                    missing = max(0, need - m.pay_types.count(t) - already)
                    score += (8 if m is p.active else 3) * missing
                    if m.card.type == t and not already:
                        score += 2
                return score
            opts = [Obj(id=str(e.uid), card=e, ai=energy_score(e)) for e in pool]
            # Standard Retrieval may stop after the first Energy; Super must
            # take all min(4, available). Zero is not a legal trade.
            if optional and chosen:
                opts.append(Obj(id="done", label=("Done", {}), ai=-1))
            opts.append(cancel)
            choice = await self.pick(p, "retrievalEnergy", "prompt.discard1.title",
                                     "prompt.q.tx.n.energyBack", opts,
                                     {"c": C(card), "k": k + 1, "n": target_n})
            if optional and chosen and choice == "done":
                break
            e = next((e for e in pool if str(e.uid) == str(choice)), None)
            if e is None:
                return None
            chosen.append(e)
            pool.remove(e)
        return Obj(owner=p, card=card, costs=tuple(costs), energies=tuple(chosen), target_n=target_n)

    async def resolve_energy_retrieval(self, p, act):
        """Commit the validated trade atomically; also supports Chaos Gym's copy."""
        c = act.card
        plan = act.retrieval_plan
        if plan is None or plan.owner is not p or plan.card is not c:
            # Chaos Gym invokes play_trainer directly for the opponent's copy.
            plan = await self.plan_energy_retrieval(p, c)
        if plan is None:
            return None
        cost_n, max_return, optional = self.energy_retrieval_limit(c)
        costs, chosen = plan.costs, plan.energies
        eligible = self.basic_retrieval_pool(p)
        # Recheck the entire transaction before touching either zone. No fallback
        # autoselection, no partial costs and no newly discarded cards.
        if (len(costs) != cost_n or len({id(x) for x in costs}) != cost_n
                or any(x is c or x not in p.hand for x in costs)
                or not 1 <= len(chosen) <= max_return
                or (not optional and len(chosen) != min(max_return, len(eligible)))
                or len({id(e) for e in chosen}) != len(chosen)
                or any(e not in eligible or e in costs for e in chosen)):
            return None
        for x in costs:
            p.discard.append(self.take_from_hand(p, x))
        for e in chosen:
            p.discard.remove(e)
            p.hand.append(e)
        return plan

    async def pick_number(self, p, kind, mx, text, params=None, en="", ai=lambda n: n):
        if mx <= 0:
            return 0
        i = await self.pick(p, kind, "prompt.gen.title", text,
                            [Obj(id=str(n), label=("opt.n", {"n": n}), en=str(n), ai=ai(n)) for n in range(mx + 1)], params, en)
        try:
            return max(0, min(mx, int(i)))
        except (TypeError, ValueError):
            return 0

    def shuffle_hand_in(self, p):
        p.deck += p.hand
        p.hand = []
        shuffle(p.deck)

    def search_deck(self, p, card):
        p.deck.remove(card)
        shuffle(p.deck)
        return card

    def remove_from_play(self, p, m):
        if p.active is m:
            self.release_retreat_holds(p, m)
            p.active = None
        else:
            p.bench.remove(m)
        return m.all_cards()

    async def refill_active(self):
        for q in self.players:
            if not q.active and q.bench and not self.winner:
                await self.promote(q)
        for q in self.players:
            if not q.active and not q.bench and not self.winner:
                self.set_winner(self.opp(q), "reason.noPokemon", {"P": PL(self.opp(q)), "L": PL(q)})

    async def heal(self, m, n):
        h = min(n, m.damage)
        if h <= 0:
            return 0
        m.damage -= h
        self.log("log.heal", {"m": m.name, "n": h}, "heal")
        return h

    def draw(self, p, n=1):
        drawn = []
        while len(drawn) < n and p.deck:
            drawn.append(p.deck.pop())
        p.hand.extend(drawn)
        if drawn:
            self._hook_sync("on_draw", p, drawn)
        return len(drawn)

    def take_from_hand(self, p, card):
        p.hand.remove(card)
        return card

    def set_winner(self, p, reason_key, params=None):
        if self.winner:
            return
        self._hook_sync("on_achievement","winning_phase",self.phase)
        self.winner = p
        self.win_reason = (reason_key, params or {})
        self.phase = "over"
        if p == "draw":
            self.log("log.draw", {}, "win")
        else:
            self.log("log.win", {"P": PL(p)}, "win", p.idx)
        self.update()

    # ---------------- main loop ----------------
    async def run(self):
        await self.setup()
        while not self.winner:
            p = self.current
            await self.start_turn(p)
            if self.winner:
                break
            for _guard in range(80):
                if self.winner:
                    break
                actions = self.legal_actions(p)
                act = await self.controllers[p.idx].choose_action(self, p, actions)
                ended = await self.perform(p, act)
                self.update()
                if ended:
                    break
            if self.winner:
                break
            await self.checkup(p)
            self.current = self.opp(p)
        await self._hook("on_game_over", self)

    async def setup(self):
        call = "heads"
        cc = getattr(self.controllers[0], "call_coin", None)
        if cc:
            call = await cc(self) or "heads"
        you_h, opp_h = ("coin.o.first.you", {}), ("coin.o.first.opp", {})
        h = await self.flip("first", {"call": {"$coin": call == "heads"}}, [you_h, opp_h] if call == "heads" else [opp_h, you_h])
        first = self.players[0] if h == (call == "heads") else self.players[1]
        self.first = first
        self.plog(first, "log.first")

        mulligans = [0, 0]
        opening_min = getattr(self, "opening_basic_min", {})
        for p in self.players:
            minimum = opening_min.get(p.idx, 0)
            if minimum:
                if not condition_opening(p.deck, minimum):
                    self.set_winner(self.opp(p), "reason.noPokemon", {"P": PL(self.opp(p)), "L": PL(p)})
                    return
                self.draw(p, HAND_SIZE)
                continue
            # A corrupted/imported deck with zero Basics can never mulligan
            # successfully. Official deck construction already precludes it.
            if not any(is_basic(c) for c in p.deck):
                self.set_winner(self.opp(p), "reason.noPokemon", {"P": PL(self.opp(p)), "L": PL(p)})
                return
            while True:
                self.draw(p, HAND_SIZE)
                if any(is_basic(c) for c in p.hand):
                    break
                mulligans[p.idx] += 1
                self.plog(p, "log.mulligan")
                await self._hook("on_mulligan", p)
                p.deck += p.hand
                p.hand = []
                shuffle(p.deck)
        for p in self.players:
            # Matched mulligans cancel; only the excess earns a bonus.
            # Human may decline some/all bonus draws; AI takes all available.
            extra = min(max(0, mulligans[1 - p.idx] - mulligans[p.idx]),
                        max(0, len(p.deck) - getattr(self, "prize_count", PRIZES)))
            if extra:
                choose_bonus = getattr(self.controllers[p.idx], "mulligan_bonus", None)
                if choose_bonus:
                    chosen = await choose_bonus(self, p, extra)
                    extra = max(0, min(extra, int(chosen or 0)))
                if extra:
                    self.plog(p, "log.mulliganDraw", {"n": self.draw(p, extra)})
        self.update()

        for p in self.players:
            basics = [c for c in p.hand if is_basic(c)]
            i = await self.ask(p, dict(kind="setup-active", title="prompt.active.title", text="prompt.active.text",
                                       options=[Obj(id=str(c.uid), card=c) for c in unique_by_name(basics)]))
            card = next((c for c in basics if str(c.uid) == i), basics[0])
            p.active = Mon(self.take_from_hand(p, card), 0)
            self.update()
            rest = [c for c in p.hand if is_basic(c)]
            if rest:
                picked = await self.controllers[p.idx].setup_bench(self, p, rest)
                for c in [c for c in rest if c.uid in picked][:MAX_BENCH]:
                    p.bench.append(Mon(self.take_from_hand(p, c), 0))
            self.update()

        for p in self.players:
            n = getattr(self, "prize_count", PRIZES) - getattr(self, "prize_cut", {}).get(p.idx, 0)
            p.prizes = p.deck[-n:]
            del p.deck[-n:]
        self.log("log.prizesSet", {"n": getattr(self, "prize_count", PRIZES)})
        self.current = first
        self.update()

    async def start_turn(self, p):
        self.turn += 1
        self.phase = "main"
        p.flags = Obj(energy=False, retreat=False, powers={})
        self.log("log.turn", {"n": self.turn, "P": PL(p)}, "turn", p.idx)
        await self._hook("on_turn", p)
        XP.on_turn(self, p)
        await XTN.start_turn(self)
        if not p.deck:
            self.set_winner(self.opp(p), "reason.deckout", {"P": PL(p)})
            return
        self.draw(p)
        c = p.hand[-1]
        if p.idx == 0:
            self.plog(p, "log.drewCard", {"c": C(c)})
        else:
            self.plog(p, "log.drew")
        self.update()
        await self.pause(400)

    # ---------------- legal actions ----------------
    def legal_actions(self, p):
        A = []
        o = self.opp(p)
        seen = set()

        def once(k):
            if k in seen:
                return False
            seen.add(k)
            return True

        mons = self.all_mons(p)

        def add(kind, label, extra=None):
            a = Obj(kind=kind, label=label)
            a.update(extra or {})
            A.append(a)

        def lbl(key, params=None):
            return ("act." + key, params or {})

        # Same-name evolutions from different sets are separate hand choices.
        # Copies of the exact same printing can still share one action.
        for c in p.hand:
            if c.kind == "pokemon":
                if c.stage == 0 and len(p.bench) < self.bench_max() and once("bench" + c.name):
                    add("bench", lbl("bench", {"c": C(c)}), {"card": c})
                if c.stage == 0 and self.turn > 2:
                    for m in mons:
                        if XN.baby_evolves(m, c) and XP.can_evolve(self, m) and not m.effects.noEvolve and m.played_turn < self.turn and once(("evolve", c.id, m.id)):
                            add("evolve", lbl("evolve", {"from": m.name, "s": self.slot(p, m), "to": c.name}), {"card": c, "target": m})
                if c.stage > 0:
                    for m in mons:
                        gio = p.flags.giovanni == m.id
                        if m.name == c.evolvesFrom and XP.can_evolve(self, m) and not m.effects.noEvolve and (gio or (self.turn > 2 and m.played_turn < self.turn)) and once(("evolve", c.id, m.id)):
                            add("evolve", lbl("evolve", {"from": m.name, "s": self.slot(p, m), "to": c.name}), {"card": c, "target": m})
            elif c.kind == "energy":
                if not p.flags.energy:
                    for m in mons:
                        if not m.effects.noEnergy and XN.can_attach(m, c) and once("en%s%d" % (c.name, m.id)):
                            add("energy", lbl("energy", {"c": C(c), "m": m.name, "s": self.slot(p, m)}), {"card": c, "target": m})
            elif c.kind == "trainer":
                if p.until.noTrainers == self.turn or XP.trainers_blocked(self) or XT.trainers_blocked(self, p):
                    continue
                self.trainer_actions(p, o, c, once, add, lbl)

        fires = [x for x in p.hand if x.kind == "energy" and x.energyType == "Fire" and not x.special]
        if p.flags.blaine and not p.flags.energy and len(fires) >= 2:
            for m in mons:
                if "Blaine" in m.name and not m.effects.noEnergy:
                    add("energy", lbl("blaine", {"m": m.name, "s": self.slot(p, m)}), {"card": fires[0], "card2": fires[1], "target": m})

        a = p.active
        cost = self.retreat_cost(p, a) if a else 0
        if not self.retreat_block_reason(p):
            for b in p.bench:
                add("retreat", lbl("retreat", {"from": a.name, "to": b.name}), {"target": b, "cost": cost})

        self.power_actions(p, o, add, lbl)
        XT.drop_actions(self, p, add, lbl)
        self.stadium_actions(p, add, lbl)

        for i, atk in self.available_attacks(p):
            add("attack", lbl("attack", {"name": atk.name}), {"index": i})

        add("end", lbl("end"))
        for i, x in enumerate(A):
            x.key = "a%d" % i
        return A

    def available_attacks(self, p):
        """Yield the attacks the current Active can legally use this turn."""
        a = p.active
        d = self.opp(p).active
        blocked_by = a.effects.noAttack if a else None
        if a and d and self.turn != 1 and not a.status.asleep and not a.status.paralyzed and not (blocked_by and blocked_by.target == d.id):
            for i, atk in enumerate(self.attacks_of(a)):
                fx = atk.fx
                if not can_pay(a.pay_types, atk.cost):
                    continue
                if fx.needsDefAsleep and not d.status.asleep:
                    continue
                if fx.oncePerPlay and a.used.get(atk.name):
                    continue
                if (a.effects.cooldown and a.effects.cooldown.atk == atk.name) or (a.effects.amnesia and a.effects.amnesia.atk == atk.name):
                    continue
                if fx.needsType and fx.needsType not in a.energy_types:
                    continue
                if fx.needsCounters and a.counters < fx.needsCounters:
                    continue
                if fx.needsEqualEnergy and len(a.energy) != len(d.energy):
                    continue
                if (fx.callFamily or fx.callFriend) and len(p.bench) >= self.bench_max():
                    continue
                if (fx.shuffleSelf or fx.fadeOut) and not p.bench:
                    continue
                if a.effects.cantAttack or XPN.cant_attack(self, p, a) or ((fx.x or fx.req or fx.afterAtk) and not X.usable(self, p, a, d, atk)):
                    continue
                yield i, atk

    def power_actions(self, p, o, add, lbl):
        for m in self.all_mons(p):
            k = m.card.powerKind
            if k not in ACTIVE_POWERS and k not in XP.ACTIVE or not self.power_on(m, k in XPN.ALWAYS):
                continue
            used = p.flags.powers.get(m.id)

            def P(extra=None, m=m, k=k):
                e = {"target": m, "pkind": k}
                e.update(extra or {})
                add("power", lbl("p.drop" if e.get("drop") else "power", {"m": m.name, "pw": m.card.power.name}), e)

            if k in XP.ACTIVE:
                XP.actions(self, p, o, m, k, used, P)
                continue

            if k in ("pollenStench", "longDistanceHypnosis"):
                if not used and p.active and o.active:
                    P()
            elif k == "matterExchange":
                if not used and p.hand and p.deck:
                    P()
            elif k == "energyCharge":
                if p.active is m and any(x is not m and any(en.energyType == "Lightning" and not en.special for en in x.energy) for x in self.all_mons(p)):
                    P()
            elif k == "emerge":
                if not used and any(c.name == "Koga's Beedrill" for c in p.deck):
                    P()

    def used_stadium(self, p):
        return self.stadium is not None and self.stadium.card.uid in (p.flags.stadiumUsed or ())

    def stadium_actions(self, p, add, lbl):
        s = self.stadium.card if self.stadium else None
        if not s:
            return

        def S(key, params, extra):
            d = {"c": C(s)}
            d.update(params)
            e = {"stadium": key, "stadium_card": s}
            e.update(extra)
            add("stadium", lbl("s." + key, d), e)

        mons = self.all_mons(p)
        if s.stadium == "celadon":
            for m in mons:
                if "Erika" in m.name and m.energy and m.conditions():
                    S("celadon", {"m": m.name}, {"target": m})
        elif s.stadium == "fuchsia":
            if not self.used_stadium(p):
                for m in mons:
                    if "Koga" in m.name and (m is not p.active or p.bench):
                        S("fuchsia", {"m": m.name}, {"target": m})
        elif s.stadium == "saffron":
            for m in mons:
                if "Sabrina" in m.name and any(not en.special for en in m.energy):
                    S("saffron", {"m": m.name}, {"target": m})
        else:
            XTN.stadium_actions(self, p, S)

    def trainer_actions(self, p, o, c, once, add, lbl):
        mons, opp_mons = self.all_mons(p), self.all_mons(o)
        others = len(p.hand) - 1
        tk = c.tkind

        def T(key, params, extra=None):
            d = {"c": C(c)}
            d.update(params)
            e = {"card": c, "tkind": tk}
            e.update(extra or {})
            add("trainer", lbl("t." + key, d), e)

        if tk in XT.HANDLERS:
            XT.actions(self, p, o, c, T, once)
            return
        if tk in ("energyRemoval", "superEnergyRemoval") and self.stadium_is("noRemoval") and others < 2:
            return
        if tk == "potion":
            for m in mons:
                if m.damage > 0 and once("potion%d" % m.id):
                    T("potion", {"m": m.name}, {"target": m})
        elif tk == "superPotion":
            for m in mons:
                if m.damage > 0 and m.energy and once("spotion%d" % m.id):
                    T("superPotion", {"m": m.name}, {"target": m})
        elif tk == "switch":
            for b in p.bench:
                if once("switch%d" % b.id):
                    T("switch", {"m": b.name}, {"target": b})
        elif tk == "gust":
            for b in o.bench:
                if once("gust%d" % b.id):
                    T("gust", {"m": b.name}, {"target": b})
        elif tk == "energyRemoval":
            for m in opp_mons:
                if XT.protected(m) or XPN.trainer_proof(self, m):
                    continue
                for t in dict.fromkeys(m.energy_types):
                    if once("er%d%s" % (m.id, t)):
                        T("energyRemoval", {"m": m.name, "t": {"$type": t}}, {"target": m, "etype": t})
        elif tk == "superEnergyRemoval":
            if any(m.energy for m in mons):
                for m in opp_mons:
                    if m.energy and not XT.protected(m) and not XPN.trainer_proof(self, m) and once("ser%d" % m.id):
                        T("superEnergyRemoval", {"m": m.name}, {"target": m})
        elif tk == "plusPower":
            if p.active and once("pp"):
                T("plusPower", {"m": p.active.name})
        elif tk == "defender":
            for m in mons:
                if once("def%d" % m.id):
                    T("defender", {"m": m.name}, {"target": m})
        elif tk == "bill":
            if p.deck and once("bill"):
                T("bill", {})
        elif tk == "professorOak":
            if p.deck and once("oak"):
                T("professorOak", {"n": others})
        elif tk == "lass":
            if once("lass"):
                T("lass", {})
        elif tk == "energyRetrieval":
            if self.can_energy_retrieval(p, c) and once("eretr"):
                T("energyRetrieval", {})
        elif tk == "computerSearch":
            if others >= 2 and p.deck and once("cs"):
                T("computerSearch", {})
        elif tk == "fullHeal":
            if p.active and p.active.conditions() and once("fh"):
                T("fullHeal", {"m": p.active.name})
        elif tk == "pokemonCenter":
            if any(m.damage for m in mons) and once("pc"):
                T("pokemonCenter", {})
        elif tk == "pokedex":
            if len(p.deck) > 1 and once("dex"):
                T("pokedex", {})
        elif tk == "pokeBall":
            if any(x.kind == "pokemon" for x in p.deck) and once("pb"):
                T("pokeBall", {})
        elif tk == "energySearch":
            if any(x.kind == "energy" and not x.special for x in p.deck) and once("es"):
                T("energySearch", {})
        elif tk == "gambler":
            if once("gam"):
                T("gambler", {"n": others})
        elif tk == "pokemonTrader":
            if any(x.kind == "pokemon" for x in p.hand) and any(x.kind == "pokemon" for x in p.deck) and once("ptr"):
                T("pokemonTrader", {})
        elif tk == "bossWay":
            if any(x.kind == "pokemon" and x.stage > 0 and "Dark" in x.name for x in p.deck) and once("boss"):
                T("bossWay", {})
        elif tk == "brockTraining":
            if any(x.kind == "pokemon" and "Brock" in x.name for x in p.deck) and once("btm"):
                T("brockTraining", {})
        elif tk == "imposterOak":
            if others >= 1 and once("imp"):
                T("imposterOak", {})
        elif tk == "erika":
            if p.deck and once("erika"):
                T("erika", {})
        elif tk == "ltSurge":
            if len(p.bench) < self.bench_max() and any(is_basic(x) for x in p.hand) and once("surge"):
                T("ltSurge", {})
        elif tk == "misty":
            if others >= 2 and p.active and "Misty" in p.active.name and not p.flags.misty and once("misty"):
                T("misty", {})
        elif tk == "brock":
            if any(m.damage for m in mons) and once("brock"):
                T("brock", {})
        elif tk == "erikasPerfume":
            if len(o.bench) < self.bench_max() and once("perf"):
                T("erikasPerfume", {})
        elif tk == "mistysWrath":
            if p.deck and once("wrath"):
                T("mistysWrath", {})
        elif tk == "secretMission":
            if once("secret"):
                T("secretMission", {})
        elif tk == "blainesGamble":
            if others >= 1 and once("bg"):
                T("blainesGamble", {})
        elif tk == "sabrinasGaze":
            if once("gaze"):
                T("sabrinasGaze", {})
        elif tk == "blaine":
            if (not p.flags.energy and not p.flags.blaine and any("Blaine" in m.name for m in mons)
                    and sum(1 for x in p.hand if x.kind == "energy" and x.energyType == "Fire" and not x.special) >= 2 and once("blaine")):
                T("blaine", {})
        elif tk == "giovanni":
            if p.flags.giovanni is None:
                for m in mons:
                    if "Giovanni" in m.name and any(x.evolvesFrom == m.name for x in p.hand) and once("gio%d" % m.id):
                        T("giovanni", {"m": m.name}, {"target": m})
        elif tk == "koga":
            if not p.flags.koga and p.active and "Koga" in p.active.name and once("koga"):
                T("koga", {})
        elif tk == "sabrina":
            sab = [m for m in mons if "Sabrina" in m.name]
            if len(sab) >= 2 and any(m.energy for m in sab) and once("sabrina"):
                T("sabrina", {})
        elif tk == "maxRevive":
            if (len(p.bench) < self.bench_max() and any(is_basic(x) for x in p.discard)
                    and sum(1 for x in p.hand if x.kind == "energy") >= 2 and once("rev")):
                T("maxRevive", {})
        elif tk == "psychicControl":
            if any(x.kind == "trainer" and x.tkind in COPYABLE for x in o.discard) and once("spc"):
                T("psychicControl", {})
        elif tk == "fervor":
            if p.deck and once("fervor"):
                T("fervor", {})
        elif tk == "warpPoint":
            if (o.bench or p.bench) and once("warp"):
                T("warpPoint", {})
        elif tk == "stadium":
            if (not self.stadium or self.stadium.card.name != c.name) and once("std" + c.name):
                T("stadium", {})

    # ---------------- damage ----------------
    def damage_calc(self, attacker, defender, base, no_res=False, no_weakness=False):
        d = base
        notes = []
        no_weak = self.stadium_is("cinnabar") and attacker.card.type == "Water" and "Blaine" in defender.name
        weak = defender.effects.weak.t if defender.effects.weak else defender.card.weakness
        atype = attacker.effects.shift.t if attacker.effects.shift else attacker.card.type
        if d > 0 and weak == atype and not no_weak and not no_weakness:
            d *= 2
            notes.append("weakness")
        res_off = no_res or (self.stadium_is("pewter") and "Brock" in attacker.name)
        res = defender.effects.res.t if defender.effects.res else defender.card.resistance
        if d > 0 and res == atype and not res_off:
            d = max(0, d - XT.resistance(self))
            notes.append("resistance")
        return d, notes

    def base_range(self, a, d, atk):
        fx = atk.fx
        base = X.adjust_base(self, a, d, atk, atk.base)
        if fx.plusDefEnergy:
            base += fx.plusDefEnergy * len(d.energy)
        if fx.plusDefCounters:
            base += fx.plusDefCounters * d.counters
        if fx.minusSelfCounters:
            base = max(0, base - fx.minusSelfCounters * a.counters)
        if fx.timesSelfCounters:
            base = fx.timesSelfCounters * a.counters
        if fx.plusSelfCounters:
            base += fx.plusSelfCounters * a.counters
        if fx.plusOwnBench:
            q = self.owner_of(a)
            base += fx.plusOwnBench * (len(q.bench) if q else 0)
        if fx.bonusIfDamaged and d.damage > 0:
            base += fx.bonusIfDamaged
        if fx.halfHp:
            base = -(-d.hp_left // 20) * 10
        if fx.massExplosion:
            base = 20 * sum(1 for q in self.players for x in self.all_mons(q) if is_koffing_line(x))
        if a.effects.focus and a.effects.focus.atk == atk.name:
            base *= 2
        if fx.extraWater:
            base += min(fx.extraWater, (fx.extraPer or 10) * max(0, self.extra_water(a, atk)))
        if fx.doubleVs and d.card.type == fx.doubleVs:
            base *= 2
        if fx.x:
            r = X.base_range(self, a, d, atk, base)
            if r:
                return r
        if fx.mirrorMove:
            h = a.effects.lastHit
            return (h.dmg, h.dmg) if h else (0, 0)
        if fx.spiral or fx.lure:
            return (0, 0)
        if fx.flipMulti:
            return (0, base * fx.flipMulti)
        if fx.flipPerEnergy:
            return (0, base * len(a.energy_types))
        if fx.flipUntilTails:
            return (0, base * 4)
        if fx.flipFail or fx.flipAll or fx.riskyTails:
            return (0, base)
        if fx.flipBonus:
            return (base, base + fx.flipBonus)
        if fx.bothHeadsBonus:
            return (base, base + fx.bothHeadsBonus)
        if fx.waterPunch:
            return (base, base + fx.waterPunch * self.count_type(a, "Water"))
        return (base, base)

    def count_type(self, m, typ):
        return sum(1 for t in m.energy_types if is_type(t, typ))

    def extra_water(self, m, atk):
        return self.count_type(m, "Water") - sum(1 for c in atk.cost if c == "Water")

    def final_damage(self, a, d, base, noWR=False, noWROnly=False, noRes=False, noWeakness=False, plus_power=True):
        owner = self.owner_of(a)

        def misty(x):
            return x + 20 if x > 0 and owner and owner.flags.misty and "Misty" in a.name else x

        base = XN.before_wr(self, a, d, base)
        noRes = noRes or XTN.no_res(a)
        plus = a.tool_count("plusPower") if plus_power else 0
        if noWR:
            return misty(base + (10 * plus if base > 0 else 0)), ["noWR"]
        if noWROnly:
            dmg, notes = base, ["noWR"]
        else:
            dmg, notes = self.damage_calc(a, d, base, no_res=noRes, no_weakness=noWeakness)
        if dmg > 0:
            dmg += 10 * plus
        dmg = misty(dmg)
        if dmg > 0 and d.tool_count("defender"):
            dmg = max(0, dmg - 20 * d.tool_count("defender"))
            notes.append("defender")
        dmg = XP.final_damage(self, a, d, dmg, notes)
        dmg = XN.after_wr(self, a, d, dmg, notes)
        dmg = XTN.final_damage(self, a, d, dmg, notes)
        if dmg > 0 and d.effects.halve:
            dmg = dmg // 20 * 10
            notes.append("reduce")
        if dmg > 0 and d.effects.reduce:
            dmg = max(0, dmg - d.effects.reduce.n)
            notes.append("reduce")
        sh = d.effects.shield
        if sh and sh.kind == "damage":
            dmg = 0
            notes.append("shield")
        if sh and sh.kind == "harden" and dmg <= 30:
            dmg = 0
            notes.append("harden")
        if dmg >= 20 and d.card.powerKind == "strangeBarrier" and a.card.stage == 0 and self.power_on(d):
            dmg = 10
            notes.append("barrier10")
        return dmg, notes

    def fd_opts(self, fx):
        return dict(noWR=bool(fx.noWR), noWROnly=bool(fx.noWROnly), noRes=bool(fx.noRes))

    def attack_preview(self, p, i):
        """(min, max) damage of attack i against the opponent's Active Pokemon."""
        a, d = p.active, self.opp(p).active
        atk = self.attacks_of(a)[i]
        lo, hi = self.base_range(a, d, atk)
        return self.final_damage(a, d, lo, **self.fd_opts(atk.fx))[0], self.final_damage(a, d, hi, **self.fd_opts(atk.fx))[0]

    # ---------------- performing actions ----------------
    async def perform(self, p, act):
        snap = XTN.snapshot(self)
        try:
            return await self._perform(p, act)
        finally:
            XTN.settle(self, p, snap)

    async def _perform(self, p, act):
        k = act.kind
        if k == "trainer" and act.tkind in ("energyRetrieval", "superEnergyRetrieval"):
            # Ask before showing/consuming the Trainer. A cancelled selection
            # must not pay a cost or grant a played-Trainer achievement.
            if act.card not in p.hand or act.card.tkind != act.tkind:
                return False
            act.retrieval_plan = await self.plan_energy_retrieval(p, act.card)
            if act.retrieval_plan is None:
                return False
        XN.recycle(self)
        if k == "bench":
            await self._hook("on_bench", p, act.card)
            p.bench.append(Mon(self.take_from_hand(p, act.card), self.turn))
            self.plog(p, "log.bench", {"c": C(act.card)})
            m = p.bench[-1]
            await XT.on_bench(self, p, m)
            await XPN.on_bench(self, p, m)
            if m in p.bench:
                await XPN.on_play(self, p, m)
        elif k == "evolve":
            m, frm = act.target, act.target.name
            await self._hook("on_evolve", p, m, act.card)
            self.release_retreat_holds(p, m)
            m.stack.append(self.take_from_hand(p, act.card))
            m.played_turn = self.turn
            m.status = Obj()
            m.effects = Obj()
            self.plog(p, "log.evolve", {"from": frm, "to": m.name})
            if self.stadium_is("viridian") and "Giovanni" in m.name:
                await self.heal(m, 20)
            XT.on_evolve(self, p, m)
            await XP.on_evolve(self, p, m)
            await XPN.on_play(self, p, m)
            if m.card.powerKind == "callTheBoss" and self.power_on(m):
                g = next((x for x in p.deck if x.name == "Giovanni"), None)
                if g:
                    p.hand.append(self.search_deck(p, g))
                    self.plog(p, "log.power.got", {"m": m.name, "pw": m.card.power.name, "c": C(g)})
        elif k == "energy":
            for card in [x for x in (act.card, act.card2) if x]:
                await self._hook("on_attach", p, act.target, card)
                act.target.energy.append(self.take_from_hand(p, card))
                self.plog(p, "log.energy", {"c": C(card), "m": act.target.name})
            p.flags.energy = True
            c, m = act.card, act.target
            await XP.on_attach(self, p, m, c)
            XN.on_attach(self, p, m, c)
            if c.special == "rainbow":
                await self.hit(None, m, 10)
                m.damage += 10
                self.log("log.recoil", {"m": m.name, "n": 10}, "dmg")
            if c.special == "potion":
                await self.heal(m, 10)
            if c.special == "fullHeal" and m.conditions():
                m.status = Obj()
                self.log("log.cured", {"m": m.name}, "heal")
        elif k == "trainer":
            self._hook_sync("on_achievement","played_trainer",p)
            await self._hook("on_trainer", p, act.card)
            p.discard.append(self.take_from_hand(p, act.card))
            if await XPN.trainer_played(self, p, act.card):
                pass
            elif not await XT.chaos(self, p, act):
                await self.play_trainer(p, act)
        elif k == "retreat":
            a = p.active
            cost = self.retreat_cost(p, a)
            paid = await self.retreat_payment(p, a, cost)
            if paid is None:
                return False
            for en in paid:
                a.energy.remove(en)
            if paid:
                await self._hook("on_retreat_pay", p, a, paid)
                p.discard += paid
            # GBC rules: pay first, then check confusion even for a free retreat.
            # Tails keeps that Pokemon Active and prevents another try with it this turn.
            if a.status.confused and not await self.flip(
                    "confusedRetreat", {"m": a.name},
                    [("coin.o.retreatGoes", {}), ("coin.o.retreatFails", {})]):
                p.flags.retreat_failed = (p.flags.retreat_failed or set()) | {a.id}
                self.plog(p, "log.retreatFailed", {"m": a.name})
                return False
            XTN.on_retreat(self, p, a)
            trapped = a.effects.retreatTrap
            p.flags.retreat_left = (p.flags.retreat_left or set()) | {a.id}
            self.swap_active(p, act.target)
            if trapped:
                await XN.retreat_trap(self, p, a)
            p.flags.retreat = True
            self.plog(p, "log.retreat", {"from": a.name, "n": len(paid), "to": p.active.name})
            await self._hook("on_retreat", p)
            await XP.on_retreat(self, p, a)
        elif k == "power":
            await self.use_power(p, act)
        elif k == "stadium":
            await self.use_stadium(p, act)
        elif k == "attack":
            await self.attack(p, act.index)
            return True
        elif k == "end":
            self.plog(p, "log.end")
            return True
        if any(m.damage >= m.max_hp for q in self.players for m in self.all_mons(q)):
            self.update()
            await self.handle_kos(p)
            await self.refill_active()
        await XPN.new_active(self)
        if p.flags.endTurn:
            return True
        return False

    async def play_trainer(self, p, act):
        o, c, m = self.opp(p), act.card, act.target

        def L(key, params=None):
            d = {"c": C(c)}
            d.update(params or {})
            self.plog(p, "log.t." + key, d)

        tk = act.tkind
        if tk in XT.HANDLERS:
            return await XT.play(self, p, o, c, act, L)
        if tk in ("energyRemoval", "superEnergyRemoval") and self.stadium_is("noRemoval"):
            await XT.discard_from_hand(self, p, 2, c)
        if tk == "potion":
            h = min(20, m.damage)
            m.damage -= h
            L("heal", {"m": m.name, "n": h})
        elif tk == "superPotion":
            en = await self.choose_energy(p, m, m.energy, "prompt.q.discardWhichEnergy", "")
            m.energy.remove(en)
            p.discard.append(en)
            h = min(40, m.damage)
            m.damage -= h
            L("superPotion", {"m": m.name, "n": h})
        elif tk == "switch":
            self.swap_active(p, m)
            L("switch", {"m": p.active.name})
        elif tk == "gust":
            self.swap_active(o, m)
            L("gust", {"m": o.active.name})
        elif tk == "energyRemoval":
            if not m.energy:
                return
            i = next((k for k, e in enumerate(m.energy) if e.energyType == act.etype or XPN.provides(m, e)[0] == act.etype),
                     len(m.energy) - 1)
            o.discard.append(m.energy.pop(i))
            L("energyRemoval", {"m": m.name, "t": {"$type": act.etype}})
        elif tk == "superEnergyRemoval":
            mine = [x for x in self.all_mons(p) if x.energy]
            i = await self.ask(p, dict(kind="ser", title="prompt.ser.title", text="prompt.ser.text",
                                       options=[Obj(id=str(x.id), mon=x) for x in mine]))
            src = next((x for x in mine if str(x.id) == i), mine[0])
            p.discard.append(src.energy.pop())
            removed = m.energy[-2:]
            del m.energy[-2:]
            o.discard += removed
            L("superEnergyRemoval", {"src": src.name, "m": m.name, "n": len(removed)})
        elif tk == "plusPower":
            await self._hook("on_attach", p, p.active, c)
            p.active.tools.append(Obj(card=self.pull_from_discard(p, c), expires=self.turn))
            L("attach", {"m": p.active.name})
        elif tk == "defender":
            await self._hook("on_attach", p, m, c)
            m.tools.append(Obj(card=self.pull_from_discard(p, c), expires=self.turn + 1))
            L("attach", {"m": m.name})
        elif tk == "bill":
            L("drew", {"n": self.draw(p, 2)})
        elif tk == "professorOak":
            p.discard += p.hand
            p.hand = []
            L("oak", {"n": self.draw(p, 7)})
        elif tk == "lass":
            for q in self.players:
                tr = [x for x in q.hand if x.kind == "trainer"]
                q.hand = [x for x in q.hand if x.kind != "trainer"]
                q.deck += tr
                shuffle(q.deck)
                self.plog(q, "log.t.lassEach", {"n": len(tr)})
        elif tk == "energyRetrieval":
            plan = await self.resolve_energy_retrieval(p, act)
            if plan:
                L("retrieval", {"d": C(plan.costs[0]), "n": len(plan.energies)})
        elif tk == "computerSearch":
            dropped = []
            for k in range(2):
                i = await self.ask(p, dict(kind="discard", title="prompt.discardN.title", text="prompt.discardN.text", params={"k": k + 1},
                                           options=[Obj(id=str(x.uid), card=x) for x in p.hand]))
                d = next((x for x in p.hand if str(x.uid) == i), p.hand[0])
                dropped.append(d.name)
                p.discard.append(self.take_from_hand(p, d))
            i = await self.ask(p, dict(kind="search", title="prompt.search.title", text="prompt.search.text",
                                       options=[Obj(id=str(x.uid), card=x) for x in unique_by_name(p.deck)]))
            got = next((x for x in p.deck if str(x.uid) == i), p.deck[0])
            p.deck.remove(got)
            p.hand.append(got)
            shuffle(p.deck)
            L("search", {"a": dropped[0], "b": dropped[1], "got": C(got) if p.idx == 0 else {"$hidden": True}})
        else:
            await self.play_trainer2(p, o, c, m, act, L)

    async def play_trainer2(self, p, o, c, m, act, L):
        def hide(x):
            return C(x) if p.idx == 0 else {"$hidden": True}

        def is_poke(x):
            return x.kind == "pokemon"

        def poke_ai(x):
            return ((10 if (x.stage or 0) > 0 and any(y.name == x.evolvesFrom for y in self.all_mons(p)) else 0)
                    + (4 if x.stage == 0 and len(p.bench) < self.bench_max() else 0))

        async def discard_loop(kind, text):
            out = []
            for _ in range(60):
                if not p.hand:
                    break
                ne = sum(1 for y in p.hand if y.kind == "energy")
                pk = await self.pick_card(p, kind, p.hand, text, {"c": C(c), "n": len(out)}, "", none=True, unique=False,
                                          ai=lambda x: 1 if x.kind == "energy" and ne > 2 else -2)
                if not pk:
                    break
                p.discard.append(self.take_from_hand(p, pk))
                out.append(pk)
            return out

        tk = act.tkind
        if tk == "fullHeal":
            p.active.status = Obj()
            L("fullHeal", {"m": p.active.name})
        elif tk == "pokemonCenter":
            n = 0
            for x in self.all_mons(p):
                if x.damage:
                    n += x.damage
                    x.damage = 0
                    p.discard += x.energy
                    x.energy = []
            L("pokemonCenter", {"n": n})
        elif tk == "pokedex":
            k = min(5, len(p.deck))
            pool = p.deck[-k:][::-1]
            del p.deck[-k:]
            order = []
            while len(pool) > 1:
                x = await self.pick_card(p, "pokedex", pool, "prompt.q.pokedexK", {"c": C(c), "k": len(order) + 1}, "", unique=False,
                                         ai=lambda y: poke_ai(y) + (3 if y.kind == "energy" else 0)) or pool[0]
                pool.remove(x)
                order.append(x)
            order += pool
            p.deck += order[::-1]
            L("pokedex")
        elif tk == "pokeBall":
            if not await self.flip("trainer", {"c": C(c)}, [("coin.o.search", {}), ("coin.o.nothing", {})]):
                L("nothing")
                return
            got = await self.pick_card(p, "search", [x for x in p.deck if is_poke(x)], "prompt.q.searchPokemon", {"c": C(c)}, "", ai=poke_ai)
            if got:
                p.hand.append(self.search_deck(p, got))
                L("got", {"got": hide(got)})
        elif tk == "energySearch":
            got = await self.pick_card(p, "search", [x for x in p.deck if x.kind == "energy" and not x.special], "prompt.q.searchEnergy", {"c": C(c)}, "",
                                       ai=lambda x: sum(1 for y in self.all_mons(p) if any(x.energyType in at.cost for at in self.attacks_of(y))))
            if got:
                p.hand.append(self.search_deck(p, got))
                L("got", {"got": C(got)})
        elif tk == "gambler":
            self.shuffle_hand_in(p)
            h = await self.flip("trainer", {"c": C(c)}, [("coin.o.draw", {"n": 8}), ("coin.o.draw", {"n": 1})])
            L("drew", {"n": self.draw(p, 8 if h else 1)})
        elif tk == "pokemonTrader":
            give = await self.pick_card(p, "trade", [x for x in p.hand if is_poke(x)], "prompt.q.tradeGive", {"c": C(c)}, "", ai=lambda x: -poke_ai(x))
            get = await self.pick_card(p, "search", [x for x in p.deck if is_poke(x)], "prompt.q.searchPokemon", {"c": C(c)}, "", ai=poke_ai)
            if get:
                p.deck.remove(get)
                p.hand.append(get)
            if give:
                p.deck.append(self.take_from_hand(p, give))
            shuffle(p.deck)
            L("trade", {"a": C(give), "got": C(get)})
        elif tk in ("bossWay", "brockTraining"):
            if tk == "bossWay":
                ok = lambda x: is_poke(x) and x.stage > 0 and "Dark" in x.name
            else:
                ok = lambda x: is_poke(x) and "Brock" in x.name
            got = await self.pick_card(p, "search", [x for x in p.deck if ok(x)], "prompt.q.searchPokemon", {"c": C(c)}, "", ai=poke_ai)
            if got:
                p.hand.append(self.search_deck(p, got))
                L("got", {"got": C(got)})
        elif tk == "imposterOak":
            d = await self.pick_card(p, "discard", p.hand, "prompt.q.discard1", {"c": C(c)}, "", unique=False, ai=lambda x: 1 if x.kind == "energy" else 0)
            if d:
                p.discard.append(self.take_from_hand(p, d))
            self.shuffle_hand_in(o)
            self.plog(o, "log.t.newHand", {"n": self.draw(o, 4)})
            L("played")
        elif tk == "erika":
            a = await self.pick_number(p, "drawN", min(3, len(p.deck)), "prompt.q.drawUpTo", {"c": C(c)}, "",
                                       lambda n: -n if len(p.hand) + n > 9 else n)
            self.plog(p, "log.t.drewN", {"n": self.draw(p, a)})
            b = await self.pick_number(o, "drawN", min(3, len(o.deck)), "prompt.q.oppMayDraw", {"c": C(c)}, "",
                                       lambda n: -n if len(o.deck) < 10 else n)
            self.plog(o, "log.t.drewN", {"n": self.draw(o, b)})
        elif tk == "ltSurge":
            b = await self.pick_card(p, "setup-active", [x for x in p.hand if is_basic(x)], "prompt.q.newActive", {"c": C(c)}, "", unique=False, ai=lambda x: x.hp)
            old = p.active
            self.release_retreat_holds(p, old)
            old.status = Obj()
            old.effects = Obj()
            p.bench.append(old)
            p.active = Mon(self.take_from_hand(p, b), self.turn)
            L("ltSurge", {"m": b.name, "old": old.name})
        elif tk == "misty":
            for k in range(2):
                d = await self.pick_card(p, "discard", p.hand, "prompt.q.discardK", {"c": C(c), "k": k + 1, "n": 2}, "", unique=False,
                                         ai=lambda x: 1 if x.kind == "trainer" else 0)
                if d:
                    p.discard.append(self.take_from_hand(p, d))
            p.flags.misty = True
            L("misty", {"m": p.active.name})
        elif tk == "brock":
            for x in self.all_mons(p):
                await self.heal(x, 10)
            L("played")
        elif tk == "erikasPerfume":
            self.plog(p, "log.t.sawHand", {"list": ", ".join(x.name for x in o.hand) or "-", "c": C(c)})
            for _ in range(self.bench_max()):
                if len(o.bench) >= self.bench_max():
                    break
                b = await self.pick_card(p, "perfume", [x for x in o.hand if is_basic(x)], "prompt.q.perfume", {"c": C(c)}, "", none=True, unique=False,
                                         ai=lambda x: 60 - x.hp)
                if not b:
                    break
                o.bench.append(Mon(self.take_from_hand(o, b), self.turn))
                self.plog(o, "log.bench", {"c": C(b)})
        elif tk == "mistysWrath":
            top = p.deck[-7:]
            del p.deck[-7:]
            for k in range(2):
                if not top:
                    break
                pk = await self.pick_card(p, "search", top, "prompt.q.keepK", {"c": C(c), "k": k + 1, "n": 2}, "", unique=False, ai=poke_ai)
                x = pk or top[0]
                top.remove(x)
                p.hand.append(x)
            p.discard += top
            L("wrath", {"n": len(top)})
        elif tk == "secretMission":
            self.plog(p, "log.t.sawHand", {"list": ", ".join(x.name for x in o.hand) or "-", "c": C(c)})
            out = await discard_loop("discard", "prompt.q.discardMore")
            L("drew", {"n": self.draw(p, len(out))})
        elif tk == "blainesGamble":
            out = await discard_loop("discard", "prompt.q.discardMore")
            h = await self.flip("trainer", {"c": C(c)}, [("coin.o.draw", {"n": len(out) * 2}), ("coin.o.nothing", {})])
            L("drew", {"n": self.draw(p, len(out) * 2) if h else 0})
        elif tk == "sabrinasGaze":
            for q in self.players:
                n = len(q.hand)
                self.shuffle_hand_in(q)
                self.plog(q, "log.t.newHand", {"n": self.draw(q, n)})
        elif tk == "blaine":
            p.flags.blaine = True
            L("played")
        elif tk == "giovanni":
            p.flags.giovanni = m.id
            L("giovanni", {"m": m.name})
        elif tk == "koga":
            p.flags.koga = True
            L("played")
        elif tk == "sabrina":
            sab = [x for x in self.all_mons(p) if "Sabrina" in x.name]
            frm = await self.pick_mon(p, "sabrinaFrom", [x for x in sab if x.energy], "prompt.q.moveFrom", {"c": C(c)}, "", lambda x: -len(x.energy))
            to = await self.pick_mon(p, "sabrinaTo", [x for x in sab if x is not frm], "prompt.q.moveTo", {"c": C(c)}, "",
                                     lambda x: 5 if x is p.active else 0)
            if frm and to:
                n = len(frm.energy)
                to.energy += frm.energy
                frm.energy = []
                L("moved", {"a": frm.name, "b": to.name, "n": n})
        elif tk == "maxRevive":
            for k in range(2):
                d = await self.pick_card(p, "discard", [x for x in p.hand if x.kind == "energy"], "prompt.q.discardEnergy", {"c": C(c), "k": k + 1, "n": 2}, "", unique=False)
                if d:
                    p.discard.append(self.take_from_hand(p, d))
            b = await self.pick_card(p, "revive", [x for x in p.discard if is_basic(x)], "prompt.q.revive", {"c": C(c)}, "", ai=lambda x: x.hp)
            if b:
                p.bench.append(Mon(self.pull_from_discard(p, b), self.turn))
                L("revive", {"m": b.name})
        elif tk == "psychicControl":
            if not await self.flip("trainer", {"c": C(c)}, [("coin.o.copy", {}), ("coin.o.nothing", {})]):
                L("nothing")
                return
            acts = []
            for tc in unique_by_name([x for x in o.discard if x.kind == "trainer" and x.tkind in COPYABLE]):
                copy = Obj(tc)
                p.hand.append(copy)
                seen = set()

                def once(k, seen=seen):
                    if k in seen:
                        return False
                    seen.add(k)
                    return True

                def add(kind, label, extra=None):
                    a = Obj(kind=kind, label=label)
                    a.update(extra or {})
                    acts.append(a)

                self.trainer_actions(p, o, copy, once, add, lambda key, params=None: ("act." + key, params or {}))
                p.hand.pop()
            if not acts:
                L("nothing")
                return
            i = await self.pick(p, "copyTrainer", "prompt.gen.title", "prompt.q.copyTrainer",
                                [Obj(id=str(k), label=a.label, ai=0) for k, a in enumerate(acts)], {"c": C(c)}, "")
            try:
                chosen = acts[int(i)]
            except (TypeError, ValueError, IndexError):
                chosen = acts[0]
            L("copied", {"c2": C(chosen.card)})
            await self.play_trainer(p, chosen)
        elif tk == "fervor":
            top = p.deck[-3:]
            del p.deck[-3:]
            fire = [x for x in top if x.kind == "energy" and x.energyType == "Fire" and not x.special]
            p.hand += fire
            p.discard += [x for x in top if x not in fire]
            L("fervor", {"list": ", ".join(x.name for x in top), "n": len(fire)})
        elif tk == "warpPoint":
            if o.bench:
                t = await self.pick_mon(o, "whirlwind", o.bench, "prompt.q.warpOpp", {"c": C(c)}, "", lambda x: x.hp_left / 10)
                self.swap_active(o, t)
                self.plog(o, "log.t.switched", {"m": o.active.name})
            if p.bench:
                t = await self.pick_mon(p, "promote", p.bench, "prompt.q.warpYou", {"c": C(c)}, "", lambda x: x.hp_left / 10 + len(x.energy) * 3)
                self.swap_active(p, t)
                self.plog(p, "log.t.switched", {"m": p.active.name})
        elif tk == "stadium":
            self._hook_sync("on_achievement","trainer",p,c,self.stadium)
            if self.stadium:
                self.players[self.stadium.owner].discard.append(self.stadium.card)
                self.log("log.stadiumOff", {"c": C(self.stadium.card)})
            self.stadium = Obj(card=self.pull_from_discard(p, c), owner=p.idx)
            L("stadium")
            await XT.on_stadium(self, p)

    # ---------------- Pokemon Powers and Stadiums ----------------
    async def use_power(self, p, act):
        if act.pkind == "xt.drop":
            return await XT.drop(self, p, act)
        o, m = self.opp(p), act.target
        p.flags.powers[m.id] = True
        self.plog(p, "log.power", {"m": m.name, "pw": m.card.power.name})
        k = act.pkind
        if k in XP.ACTIVE:
            await XP.use(self, p, act)
        elif k in ("pollenStench", "longDistanceHypnosis"):
            s = "confused" if k == "pollenStench" else "asleep"
            h = await self.flip("power", {"pw": m.card.power.name}, [("coin.o.status", {"s": ST(s)}), ("coin.o.selfStatus", {"s": ST(s)})])
            self.apply_status(o.active if h else p.active, s)
        elif k == "matterExchange":
            d = await self.pick_card(p, "discard", p.hand, "prompt.q.discard1", {"c": m.card.power.name}, "", unique=False,
                                     ai=lambda x: 0 if x.kind == "energy" else 1 if x.kind == "trainer" else -1)
            if d:
                p.discard.append(self.take_from_hand(p, d))
            self.plog(p, "log.t.drewN", {"n": self.draw(p, 1)})
        elif k == "energyCharge":
            src = await self.pick_mon(p, "chargeFrom", [x for x in self.all_mons(p) if x is not m and any(en.energyType == "Lightning" and not en.special for en in x.energy)],
                                      "prompt.q.moveFrom", {"c": m.card.power.name}, "", lambda x: -len(x.energy))
            i = next(k2 for k2, en in enumerate(src.energy) if en.energyType == "Lightning" and not en.special)
            m.energy.append(src.energy.pop(i))
            self.log("log.energyMoved", {"a": src.name, "b": m.name, "t": {"$type": "Lightning"}})
            p.flags.powers[m.id] = False
        elif k == "emerge":
            if await self.flip("power", {"pw": m.card.power.name}, [("coin.o.evolve", {}), ("coin.o.nothing", {})]):
                c = next((x for x in p.deck if x.name == "Koga's Beedrill"), None)
                if c:
                    await self._hook("on_evolve", p, m, c)
                    frm = m.name
                    self.release_retreat_holds(p, m)
                    m.stack.append(self.search_deck(p, c))
                    m.status = Obj()
                    m.effects = Obj()
                    self.plog(p, "log.evolve", {"from": frm, "to": m.name})

    async def use_stadium(self, p, act):
        if not self.stadium or act.stadium_card is not self.stadium.card:
            return
        m, s = act.target, self.stadium.card
        if (act.stadium == "fuchsia" or act.stadium in XTN.USABLE) and self.used_stadium(p):
            return
        self._hook_sync("on_achievement","stadium",p,self.stadium.owner)
        if act.stadium == "fuchsia" or act.stadium in XTN.USABLE:
            if p.flags.stadiumUsed is None:
                p.flags.stadiumUsed = set()
            p.flags.stadiumUsed.add(s.uid)
        if act.stadium in XTN.USABLE:
            return await XTN.use_stadium(self, p, act)
        if act.stadium == "celadon":
            p.discard.append(m.energy.pop())
            m.status = Obj()
            self.plog(p, "log.s.celadon", {"m": m.name, "c": C(s)})
        elif act.stadium == "fuchsia":
            if await self.flip("trainer", {"c": C(s)}, [("coin.o.shuffleIn", {"m": m.name}), ("coin.o.nothing", {})]):
                p.deck += self.remove_from_play(p, m)
                shuffle(p.deck)
                self.plog(p, "log.s.fuchsia", {"m": m.name, "c": C(s)})
                await self.refill_active()
        elif act.stadium == "saffron":
            i = next(k for k, en in enumerate(m.energy) if not en.special)
            en = m.energy.pop(i)
            p.hand.append(en)
            self.plog(p, "log.s.saffron", {"m": m.name, "e": C(en), "c": C(s)})

    def pull_from_discard(self, p, card):
        p.discard.remove(card)
        return card

    def swap_active(self, p, benched):
        old = p.active
        self.release_retreat_holds(p, old)
        old.status = Obj()
        old.effects = kept_effects(old.effects)
        p.bench[p.bench.index(benched)] = old
        p.active = benched
        self._hook_sync("on_achievement","swap",p,benched)

    def apply_status(self, m, s):
        if not m or XT.immune(m) or XN.status_guard(m) or XP.status_blocked(self, m, s):
            return
        if s in ("asleep", "paralyzed", "confused"):
            for k in ("asleep", "paralyzed", "confused"):
                m.status.pop(k, None)
        m.status[s] = m.status.poisoned if s == "poisoned" and isinstance(m.status.poisoned, int) and not isinstance(m.status.poisoned, bool) else True
        lh = m.effects.lastHit
        if lh and lh.expires == self.turn + 1:
            lh.statuses.append(s)
        else:
            m.effects.lastHit = Obj(expires=self.turn + 1, dmg=0, statuses=[s])
        self.log("log.status", {"m": m.name, "s": ST(s)}, "status")
        self._hook_sync("on_achievement","status",m,s)
        XP.after_status(self, m)

    async def retreat_payment(self, p, m, cost):
        """Pick every card before spending anything, so cancel never costs Energy."""
        pool = list(m.energy)
        unit = {e: XPN.provides(m, e)[1] for e in pool}
        if sum(unit.values()) < cost:
            return None
        paid = []
        need = {t for a in m.card.attacks for t in a.cost if t != "Colorless"}
        while cost > 0:
            if p.idx == 0:
                opts = [Obj(id=str(c.uid), card=c, units=unit[c], ai=10 + min(cost, unit[c]))
                        for c in pool]
                opts.append(Obj(id="cancel", label=("opt.cancelRetreat", {}), ai=-1000))
                chosen = await self.pick(p, "retreatEnergy", "prompt.gen.title",
                                         "prompt.q.retreatEnergy", opts, {"m": m.name, "n": cost})
                en = next((c for c in pool if str(c.uid) == chosen), None)
                if en is None:
                    return None
            else:
                # Prefer covering the cost with fewer cards while preserving attack types.
                en = max(pool, key=lambda c: (min(cost, unit[c]), c.energyType not in need,
                                              not c.special, -unit[c]))
            pool.remove(en)
            paid.append(en)
            cost -= unit[en]
        return paid

    async def choose_energy(self, p, m, pool, text, en):
        if not pool:
            return None
        if len(unique_by_name(pool)) == 1:
            return pool[-1]
        mine = self.owner_of(m) is p
        need = {t for x in (m.card.attacks or []) for t in x.cost if t != "Colorless"}

        def ai(x):
            if mine:
                return (0 if x.energyType in need else 2) - (1 if x.special else 0)
            return (3 if x.special else 1) + (1 if x.energyType in need else 0)

        return await self.pick_card(p, "discardEnergy", pool, text, {"m": m.name}, en, ai=ai) or pool[-1]

    async def discard_energy_of_type(self, p, m, typ, n):
        for _ in range(n):
            if not m.energy:
                break
            of = [e for e in m.energy if e.energyType == typ]
            en = await self.choose_energy(p, m, of or m.energy, "prompt.q.discardWhichEnergy", "")
            m.energy.remove(en)
            p.discard.append(en)

    async def flip(self, why, params=None, outcomes=None):
        h = await XT.esp_reflip(self, coin(), why)
        outcomes = outcomes or [None, None]
        await self._hook("on_coin", h, why, params or {}, outcomes[0], outcomes[1])
        self.log("log.coin", {"h": COIN(h)}, "coin")
        return h

    async def hit(self, frm, to, n, notes=()):
        self._hook_sync("on_achievement","hit",frm,to,n,notes)
        await self._hook("on_hit", frm, to, n, list(notes))

    # ---------------- attacks ----------------
    async def attack(self, p, i):
        a, d = p.active, self.opp(p).active
        atk = self.attacks_of(a)[i]
        self.plog(p, "log.attack", {"m": a.name, "atk": atk.name})
        if await XN.baby_blocks(self, p, a, d):
            return
        self._ach_attack = a
        self._hook_sync("on_achievement","attack",p,a,d,atk)
        await self._hook("on_attack", p, a, d, atk)
        self.attacking = a
        try:
            await self.resolve_attack(p, atk)
        finally:
            self.attacking = None
        a.effects.lastAtk = Obj(name=atk.name, turn=self.turn, expires=self.turn + 2)
        self.update()
        await self.handle_kos(p)
        self._ach_attack = None
        await self.refill_active()

    async def spread(self, src, lst, counters=False):
        plan = {}
        order = []

        def add(m, n):
            if m not in plan:
                order.append(m)
            plan[m] = plan.get(m, 0) + n

        for m, n in lst:
            q = self.owner_of(m)
            from_attack = bool(src) and self.attacking is src and q is not None and self.owner_of(src) is not q
            if from_attack and XT.walls(self, q, m):
                self.log("log.barrier", {"m": m.name}, "status")
                continue
            if from_attack and (XN.bench_shield(self, q, m) or XPN.bench_veil(self, q, m) or XPN.shielded(self, src, m)):
                self.log("log.barrier", {"m": m.name}, "status")
                continue
            if from_attack and m.effects.shield and m.effects.shield.kind == "all":
                self.log("log.barrier", {"m": m.name}, "status")
                continue
            guard = None
            if not counters and q and m in q.bench and n >= 10:
                guard = next((r for r in q.bench if r is not m and r.card.powerKind == "benchGuard" and self.power_on(r)), None)
            left = guard.hp_left - plan.get(guard, 0) if guard else 0
            if guard and await self.yes_no(q, "prompt.q.benchGuard", {"c": guard.card.power.name, "m": m.name}, "", 2 if left > 10 else -1):
                add(m, n - 10)
                add(guard, 10)
                self.log("log.benchGuard", {"m": guard.name, "b": m.name}, "status")
            else:
                add(m, n)
        for m in order:
            n = plan[m]
            if n > 0:
                await self.hit(src, m, n)
                m.damage += n

    async def on_damaged(self, q, m, attacker):
        if q.active is not m or m.damage >= m.max_hp:
            return False
        if (m.card.powerKind == "pollenDefense" and self.power_on(m, always=True) and attacker
                and self.owner_of(attacker) and self.owner_of(attacker).active is attacker):
            self.log("log.power.auto", {"m": m.name, "pw": m.card.power.name}, "status")
            if await self.flip("power", {"pw": m.card.power.name}, [("coin.o.status", {"s": ST("confused")}), ("coin.o.nothing", {})]):
                self.apply_status(attacker, "confused")
        if m.card.powerKind == "flee" and self.power_on(m) and q.bench:
            opts = [Obj(id="stay", label=("opt.stay", {}), ai=1 if m.hp_left > 40 else -1)] + [Obj(id=str(b.id), mon=b, ai=b.hp_left / 20) for b in q.bench]
            i = await self.pick(q, "flee", "prompt.gen.title", "prompt.q.flee", opts, {"c": m.card.power.name}, "")
            b = next((x for x in q.bench if str(x.id) == i), None)
            if b:
                self.swap_active(q, b)
                self.plog(q, "log.flee", {"m": m.name, "to": b.name})
                return True
        return False

    async def resolve_attack(self, p, atk):
        o, a = self.opp(p), p.active
        fx = atk.fx

        def O(key, params=None):
            return ("coin.o." + key, params or {})

        async def flip(heads, tails):
            return await self.flip("attack", {"atk": atk.name}, [heads, tails])

        async def fail():
            await self.hit(a, o.active, 0, ["miss"])
            self.log("log.failed", {"atk": atk.name})

        if a.status.confused:
            if not await self.flip("confused", {"m": a.name}, [O("unconfused"), O("confusedHit")]):
                n = 40 if a.card.powerKind == "frenzy" and self.power_on(a, True) else 20    # Base Set rule: 20 to itself
                await self.hit(None, a, n)
                a.damage += n
                self.log("log.confusedHit", {"m": a.name}, "dmg")
                return
            a.status.pop("confused", None)      # heads: it snaps out of it (user, 2026-12-16) and attacks
            self.log("log.unconfused", {"m": a.name}, "status")
        if await XP.rebellion(self, p, a):
            return
        await XT.on_attacked(self, p, o)
        if a.effects.sandAttack:
            cause = a.effects.sandAttack.cause or "an effect"
            params = {"m": a.name, "atk": cause}
            if not await self.flip("sand", params, [O("attackGoes"), O("miss")]):
                await self.hit(a, o.active, 0, ["miss"])
                self.log("log.sandMiss", params, "status")
                return
        if fx.metronome:
            lst = [x for x in self.attacks_of(o.active) if not x.fx.metronome]
            if not lst:
                return await fail()
            i = await self.pick(p, "metronome", "prompt.gen.title", "prompt.q.metronome",
                                [Obj(id=str(k), label=("opt.attack", {"name": x.name, "d": x.damage or "-"}), ai=x.base) for k, x in enumerate(lst)],
                                {"c": atk.name}, "")
            try:
                src = lst[int(i)]
            except (TypeError, ValueError, IndexError):
                src = lst[0]
            self.log("log.metronome", {"m": a.name, "atk": src.name})
            rest = Obj({k: v for k, v in src.fx.items() if k not in ("discard", "needsType", "needsCounters", "needsEqualEnergy")})
            atk = Obj(src, fx=rest)
            fx = rest
        if fx.discard:
            await self.discard_energy_of_type(p, a, fx.discard.type, fx.discard.n or 1)
        if fx.oncePerPlay:
            a.used[atk.name] = True
        if fx.cooldown:
            a.effects.cooldown = Obj(atk=atk.name, expires=self.turn + 2)
        lucky = a.effects.luck and a.effects.luck.atk == atk.name
        if fx.flipFail and not lucky and not await flip(O("plus", {"n": atk.base}) if atk.base else O("attackGoes"), O("miss")):
            return await fail()

        if fx.lure and o.bench:
            t = await self.pick_mon(p, "lure", o.bench, "prompt.lure.text", {}, "", lambda x: -x.hp_left)
            self.swap_active(o, t)
            self.log("log.lure", {"m": t.name})

        ctx = Obj()
        if fx.x and not await X.pre(self, p, o, a, atk, ctx):
            return await fail()
        await XPN.attack_bonus(self, p, a, atk, ctx)
        d = o.active
        base = self.base_range(a, d, atk)[0]
        if fx.mirrorMove and not a.effects.lastHit:
            return await fail()
        if fx.flipAll:
            for k in range(fx.flipAll):
                if not await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": fx.flipAll, "so": k}, [O("keepGoing"), O("miss")]):
                    return await fail()
            base = atk.base
        heads1 = None
        if fx.flipBonus:
            heads1 = await flip(O("plus", {"n": fx.flipBonus}), O("self", {"m": a.name, "n": fx.tailsSelf}) if fx.tailsSelf else O("nothing"))
            if heads1:
                base += fx.flipBonus
        if fx.bothHeadsBonus:
            heads = 0
            for k in range(2):
                if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": 2, "so": heads}, [O("bothHeads", {"n": fx.bothHeadsBonus}), O("nothing")]):
                    heads += 1
            if heads == 2:
                base += fx.bothHeadsBonus
        if fx.waterPunch:
            n = self.count_type(a, "Water")
            heads = 0
            for k in range(n):
                if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": n, "so": heads}, [O("plus", {"n": fx.waterPunch}), O("zero")]):
                    heads += 1
            base += fx.waterPunch * heads
        multi = fx.flipMulti or (len(a.energy_types) if fx.flipPerEnergy else 0)
        if multi:
            heads = 0
            for k in range(multi):
                if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": multi, "so": heads}, [O("plus", {"n": atk.base}), O("zero")]):
                    heads += 1
            base = atk.base * heads
            self.multi_heads = heads
        elif fx.flipUntilTails:
            heads = 0
            while heads < 20 and await self.flip("untilTails", {"atk": atk.name, "so": heads}, [O("plus", {"n": atk.base}), O("stop")]):
                heads += 1
            base = atk.base * heads
        elif fx.flipFail:
            base = self.base_range(a, d, atk)[1]
        if ctx.base is not None:
            base = ctx.base
        base += ctx.plus or 0
        if ctx.nodamage:
            base = 0
        base = await X.before_hit(self, p, o, a, d, base)
        risky = False
        if fx.riskyTails and not await flip(O("attackGoes"), O("self", {"m": a.name, "n": fx.riskyTails})):
            base = 0
            risky = True
        surge = 0
        if (self.stadium_is("vermilion") and "Lt. Surge" in a.name and base > 0
                and await self.yes_no(p, "prompt.q.vermilion", {"c": C(self.stadium.card)}, "", 1 if a.hp_left > 30 else -1)):
            surge = 10 if await self.flip("stadium", {"c": C(self.stadium.card)}, [O("plus", {"n": 10}), O("self", {"m": a.name, "n": 10})]) else -10

        dealt, fled = 0, False
        shielded = ((bool(d.effects.shield) and d.effects.shield.kind == "all") or XPN.shielded(self, a, d)
                    or await XP.transparency(self, d))
        if shielded:
            await self.hit(a, d, 0, ["barrier"])
            self.log("log.barrier", {"m": d.name}, "status")
        else:
            if base > 0:
                if fx.mirrorMove:
                    dmg, notes = base, []
                else:
                    dmg, notes = self.final_damage(a, d, base, **self.fd_opts(fx))
                if surge > 0 and dmg > 0:
                    dmg += 10
                if ("on_achievement" in self.hooks and dmg >= d.hp_left and p.idx == 0
                        and a.tool_count("plusPower") and not fx.mirrorMove):
                    without = self.final_damage(a,d,base,plus_power=False,**self.fd_opts(fx))[0]
                    if surge > 0 and without > 0: without += 10
                    self._hook_sync("on_achievement","raw",a,d,without)
                await self.hit(a, d, dmg, notes)
                d.damage += dmg
                dealt = dmg
                if dmg > 0:
                    d.effects.lastHit = Obj(expires=self.turn + 1, dmg=dmg, statuses=[])
                self.log("log.damage", {"m": d.name, "n": dmg, "notes": [{"$note": n} for n in notes]}, "dmg")
                if dmg > 0 and d.effects.mirrorShell:
                    await self.hit(d, a, dmg)
                    a.damage += dmg
                    self.log("log.mirrorShell", {"m": d.name, "n": dmg}, "dmg")
                await X.after_hit(self, p, o, a, d, dmg)
                if dmg > 0 and p.flags.koga and "Koga" in a.name:
                    self.apply_status(d, "poisoned")
                if dmg > 0:
                    fled = await self.on_damaged(o, d, a)
            if not fled and not ctx.nodamage:
                await self.defender_effects(p, o, a, d, atk, fx, heads1)
        if fx.headache:
            o.until.noTrainers = self.turn + 1
            self.log("log.headache", {"P": PL(o)}, "status")

        if not (fx.draw and not p.deck):
            for s in as_list(fx.selfStatus):
                self.apply_status(a, s)
        if fx.drainHalf and dealt > 0 and a.damage:
            await self.heal(a, -(-dealt // 20) * 10)
        if fx.drainAll and dealt > 0:
            await self.heal(a, dealt)
        await self.splash_effects(p, o, a, atk, fx, heads1)
        if fx.whirlwind and o.bench and o.active is d and d.damage < d.max_hp:
            t = await self.pick_mon(o, "whirlwind", o.bench, "prompt.whirlwind.text", {}, "", lambda x: x.hp_left / 10)
            self.swap_active(o, t)
            self.log("log.whirlwind", {"m": d.name, "to": t.name})
        if fx.gustAfter and o.bench and (not fx.gustAfter.flip or await flip(O("gust"), O("nothing"))):
            t = await self.pick_mon(p, "lure", o.bench, "prompt.lure.text", {}, "", lambda x: -x.hp_left)
            self.swap_active(o, t)
            self.log("log.lure", {"m": t.name})
            if fx.gustAfter.status:
                self.apply_status(t, fx.gustAfter.status)
        await self.self_effects(p, o, a, atk, fx, dealt, heads1, risky, surge)
        if fx.x:
            await X.post(self, p, o, a, d, atk, ctx, dealt)
        if dealt > 0 and d.effects.destinyBond and d.damage >= d.max_hp:
            await self.hit(d, a, a.hp_left)
            a.damage = max(a.damage, a.max_hp)
            self.log("log.destinyBondHit", {"m": a.name}, "ko")
        await self.leave_effects(p, a, fx)
        self.update()

    async def defender_effects(self, p, o, a, d, atk, fx, heads1):
        def O(key, params=None):
            return ("coin.o." + key, params or {})

        async def flip(heads, tails):
            return await self.flip("attack", {"atk": atk.name}, [heads, tails])

        def st_opt(s):
            ss = as_list(s)
            return O("status", {"s": ST(ss[0]), "s2": ST(ss[1]) if len(ss) > 1 else None})

        # Only skip coins whose sole purpose is a condition on the defeated defender.
        if X.alive(self, o, d):
            for s in as_list(fx.status):
                self.apply_status(d, s)
            if fx.flipStatus and await flip(st_opt(fx.flipStatus), O("nothing")):
                for s in as_list(fx.flipStatus):
                    self.apply_status(d, s)
                if fx.toxic:
                    d.status.poisoned = 2
                    self.log("log.toxic", {"m": d.name}, "status")
            if heads1 and fx.headsStatus:
                self.apply_status(d, fx.headsStatus)
            if heads1 is False and fx.tailsStatus:
                self.apply_status(d, fx.tailsStatus)
            if fx.flipStatusEither:
                hs, ts = fx.flipStatusEither
                self.apply_status(d, hs if await flip(O("status", {"s": ST(hs)}), O("status", {"s": ST(ts)})) else ts)
            if fx.flipStatusChoice and await flip(O("statusChoice"), O("nothing")):
                lst = fx.statusList or ["asleep", "confused", "paralyzed", "poisoned"]
                score = {"paralyzed": 4, "asleep": 3, "confused": 2, "poisoned": 1}
                i = await self.pick(p, "status", "prompt.gen.title", "prompt.q.status",
                                    [Obj(id=s, label=("st." + s, {}), ai=score[s]) for s in lst], {"c": atk.name}, "")
                self.apply_status(d, i if i in lst else "paralyzed")
            if fx.bothHeadsStatus:
                heads = 0
                for k in range(2):
                    if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": 2, "so": heads}, [st_opt(fx.bothHeadsStatus), O("nothing")]):
                        heads += 1
                if heads == 2:
                    for s in as_list(fx.bothHeadsStatus):
                        self.apply_status(d, s)
            if fx.mirrorMove and a.effects.lastHit:
                for s in list(a.effects.lastHit.statuses):
                    self.apply_status(d, s)
        if fx.sandAttack:
            d.effects.sandAttack = Obj(expires=self.turn + 1, cause=atk.name)

        async def drop_energy():
            en = await self.choose_energy(p, d, d.energy, "prompt.q.removeWhichEnergy", "")
            d.energy.remove(en)
            o.discard.append(en)
            self.log("log.energyRemoved", {"m": d.name, "c": C(en)})

        if fx.flipRemoveEnergy and d.energy and not XT.protected(d) and await flip(O("removeEnergy"), O("nothing")):
            await drop_energy()
        if fx.removeEnergy and d.energy and not XT.protected(d):
            await drop_energy()
        if fx.flipNoAttack and await flip(O("noAttack"), O("nothing")):
            d.effects.noAttack = Obj(target=a.id, expires=self.turn + 1)
            self.log("log.noAttack", {"m": d.name, "a": a.name}, "status")
        if fx.noRetreat or (fx.flipNoRetreat and await flip(O("noRetreat"), O("nothing"))):
            d.effects.noRetreat = Obj(expires=self.turn + 1)
            self.log("log.noRetreat", {"m": d.name}, "status")
        if fx.flipNoEnergy and await flip(O("noEnergy"), O("nothing")):
            d.effects.noEnergy = Obj(expires=self.turn + 1)
            self.log("log.noEnergy", {"m": d.name}, "status")
        if fx.amnesia:
            lst = d.card.attacks
            i = await self.pick(p, "amnesia", "prompt.gen.title", "prompt.q.amnesia",
                                [Obj(id=str(k), label=("opt.attack", {"name": x.name, "d": x.damage or "-"}),
                                     ai=x.base + (30 if can_pay(d.pay_types, x.cost) else 0)) for k, x in enumerate(lst)],
                                {"c": atk.name}, "")
            try:
                x = lst[int(i)]
            except (TypeError, ValueError, IndexError):
                x = lst[0]
            d.effects.amnesia = Obj(atk=x.name, expires=self.turn + 1)
            self.log("log.amnesia", {"m": d.name, "atk": x.name}, "status")
        if fx.lifeDrain and await flip(O("lifeDrain"), O("nothing")):
            n = max(0, d.max_hp - 10 - d.damage)
            if n:
                await self.hit(a, d, n)
                d.damage += n
                self.log("log.lifeDrain", {"m": d.name}, "dmg")

    async def splash_effects(self, p, o, a, atk, fx, heads1):
        def O(key, params=None):
            return ("coin.o." + key, params or {})

        async def flip(heads, tails):
            return await self.flip("attack", {"atk": atk.name}, [heads, tails])

        def names(lst):
            return ", ".join(x.name for x in lst)

        bs = fx.benchSnipe
        pool0 = [x for x in o.bench if x.damage] if bs and bs.damagedOnly else list(o.bench)
        if bs and pool0:
            go = not bs.flip or await flip(O("benchHit", {"n": bs.n}), O("nothing"))
            if go:
                def sai(x):
                    return (50 if x.hp_left <= bs.n else 0) - x.hp_left / 10
                if (bs.count or 1) >= len(pool0):
                    targets = list(pool0)
                else:
                    pool, targets = list(pool0), []
                    for k in range(bs.count or 1):
                        t = await self.pick_mon(p, "snipe", pool, "prompt.q.snipe", {"c": atk.name, "n": bs.n}, "", sai)
                        pool.remove(t)
                        targets.append(t)
                await self.spread(a, [(x, bs.n) for x in targets])
                self.log("log.benchSnipe", {"n": bs.n, "list": names(targets)}, "dmg")
        if heads1 and fx.headsBench and o.bench:
            await self.spread(a, [(x, fx.headsBench) for x in o.bench])
            self.log("log.benchSnipe", {"n": fx.headsBench, "list": names(o.bench)}, "dmg")
        if fx.oppBenchAll and o.bench:
            await self.spread(a, [(x, fx.oppBenchAll) for x in o.bench])
            self.log("log.benchSnipe", {"n": fx.oppBenchAll, "list": names(o.bench)}, "dmg")
        if fx.benchType:
            t = [x for x in o.bench if x.card.type == fx.benchType.type]
            if t:
                await self.spread(a, [(x, fx.benchType.n) for x in t])
                self.log("log.benchSnipe", {"n": fx.benchType.n, "list": names(t)}, "dmg")
        if fx.flipBenchAll and await flip(O("benchAll", {"n": fx.flipBenchAll}), O("nothing")):
            await self.spread(a, [(x, fx.flipBenchAll) for q in self.players for x in q.bench])
            self.log("log.benchAll", {"n": fx.flipBenchAll}, "dmg")
        if fx.thunderstorm:
            tails, hit_list = 0, []
            for k, b in enumerate(list(o.bench)):
                if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": len(o.bench), "so": len(hit_list)},
                                   [O("benchHitOne", {"m": b.name, "n": 20}), O("self", {"m": a.name, "n": 10})]):
                    hit_list.append(b)
                else:
                    tails += 1
            if hit_list:
                await self.spread(a, [(x, 20) for x in hit_list])
                self.log("log.benchSnipe", {"n": 20, "list": names(hit_list)}, "dmg")
            if tails:
                await self.hit(None, a, 10 * tails)
                a.damage += 10 * tails
                self.log("log.recoil", {"m": a.name, "n": 10 * tails}, "dmg")
        if fx.bonfire:
            heads = 0
            for k in range(3):
                if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": 3, "so": heads}, [O("bonfire"), O("zero")]):
                    heads += 1
            heads = min(heads, self.count_type(a, "Fire"))
            if heads:
                await self.discard_energy_of_type(p, a, "Fire", heads)
                await self.spread(a, [(x, 10 * heads) for x in self.all_mons(o)])
                self.log("log.spiral", {"n": 10 * heads}, "dmg")
            else:
                self.log("log.failed", {"atk": atk.name})
        if fx.massExplosion:
            line = [x for q in self.players for x in self.all_mons(q) if is_koffing_line(x)]
            await self.spread(a, [(x, 20) for x in line])
            self.log("log.benchSnipe", {"n": 20, "list": names(line)}, "dmg")
        if fx.snipeAny:
            sa = fx.snipeAny
            t = await self.pick_mon(p, "snipe", self.all_mons(o), "prompt.q.snipeAny", {"c": atk.name, "n": sa.n}, "",
                                    lambda x: (50 if x.hp_left <= sa.n else 0) + (20 if sa.noPower and x.card.powerKind else 0) - x.hp_left / 10)
            if t and (not sa.flip or await flip(O("benchHitOne", {"m": t.name, "n": sa.n}), O("nothing"))):
                await self.spread(a, [(t, sa.n)])
                self.log("log.benchSnipe", {"n": sa.n, "list": t.name}, "dmg")
                if sa.noPower and t.card.powerKind:
                    t.effects.noPower = Obj(expires=self.turn + 1)
                    self.log("log.noPower", {"m": t.name}, "status")
        if fx.spiral:
            await self.spread(a, [(x, fx.spiral) for x in self.all_mons(o)])
            self.log("log.spiral", {"n": fx.spiral}, "dmg")
        if fx.benchNonType:
            targets = [b for q in self.players for b in q.bench if b.card.type != fx.benchNonType.type]
            if targets:
                await self.spread(a, [(x, fx.benchNonType.n) for x in targets])
                self.log("log.benchNonType", {"n": fx.benchNonType.n, "t": {"$type": fx.benchNonType.type}}, "dmg")
        if fx.benchAll:
            await self.spread(a, [(x, fx.benchAll) for q in self.players for x in q.bench])
            self.log("log.benchAll", {"n": fx.benchAll}, "dmg")

    async def self_effects(self, p, o, a, atk, fx, dealt, heads1, risky, surge):
        def O(key, params=None):
            return ("coin.o." + key, params or {})

        async def flip(heads, tails):
            return await self.flip("attack", {"atk": atk.name}, [heads, tails])

        async def recoil(n):
            await self.hit(None, a, n)
            a.damage += n
            self.log("log.recoil", {"m": a.name, "n": n}, "dmg")

        if fx.healAll and a.damage:
            await self.heal(a, a.damage)
        if fx.healIfDamage and dealt > 0:
            await self.heal(a, fx.healIfDamage)
        if fx.heal:
            await self.heal(a, fx.heal)
        if fx.flipHeal and a.damage and await flip(O("heal", {"n": fx.flipHeal}), O("nothing")):
            await self.heal(a, fx.flipHeal)
        if fx.draw:
            self.plog(p, "log.t.drewN", {"n": self.draw(p, fx.draw)})
        if fx.flipDraw and await flip(O("draw", {"n": fx.flipDraw}), O("nothing")):
            self.plog(p, "log.t.drewN", {"n": self.draw(p, fx.flipDraw)})
        if fx.handReset:
            self.shuffle_hand_in(p)
            self.plog(p, "log.t.newHand", {"n": self.draw(p, fx.handReset)})
        family = fx.callFamily or fx.callFriend
        if family and len(p.bench) < self.bench_max() and (not family.flip or await flip(O("search"), O("nothing"))):
            if fx.callFamily:
                ok = lambda x: is_basic(x) and x.name in (family.names or [])
            else:
                ok = lambda x: is_basic(x) and family.who in x.name
            got = await self.pick_card(p, "search", [x for x in p.deck if ok(x)], "prompt.q.callFamily", {"c": atk.name}, "",
                                       ai=lambda x: x.hp, none=bool(fx.callFriend))
            if got:
                p.bench.append(Mon(self.search_deck(p, got), self.turn))
                self.plog(p, "log.bench", {"c": C(got)})
            else:
                shuffle(p.deck)
        if fx.searchAttach:
            en = next((x for x in p.deck if x.kind == "energy" and x.energyType == fx.searchAttach and not x.special), None)
            if en:
                await self._hook("on_attach", p, a, en)
                a.energy.append(self.search_deck(p, en))
                self.plog(p, "log.energy", {"c": C(en), "m": a.name})
        if fx.searchEnergy:
            en = next((x for x in p.deck if x.kind == "energy" and x.energyType == fx.searchEnergy and not x.special), None)
            if en:
                p.hand.append(self.search_deck(p, en))
                self.plog(p, "log.t.got", {"c": atk.name, "got": C(en)})
        if fx.attachFromDiscard:
            idx = next((k for k in range(len(p.discard) - 1, -1, -1)
                        if p.discard[k].kind == "energy" and p.discard[k].energyType == fx.attachFromDiscard and not p.discard[k].special), -1)
            if idx >= 0:
                en = p.discard.pop(idx)
                await self._hook("on_attach", p, a, en)
                a.energy.append(en)
                self.plog(p, "log.energy", {"c": C(en), "m": a.name})
        if fx.flipRecoverEnergy:
            fr = fx.flipRecoverEnergy
            heads = 0
            for k in range(fr.n):
                if await self.flip("multi", {"atk": atk.name, "i": k + 1, "n": fr.n, "so": heads}, [O("recover"), O("zero")]):
                    heads += 1
            got = 0
            for _ in range(heads):
                idx = next((k for k in range(len(p.discard) - 1, -1, -1)
                            if p.discard[k].kind == "energy" and p.discard[k].energyType == fr.type and not p.discard[k].special), -1)
                if idx >= 0:
                    p.hand.append(p.discard.pop(idx))
                    got += 1
            self.plog(p, "log.recovered", {"n": got, "t": {"$type": fr.type}})
        if fx.peekHand:
            self.plog(p, "log.t.sawHand", {"list": ", ".join(x.name for x in o.hand) or "-", "c": atk.name})
        if fx.falseCharity and o.deck and await flip(O("peekTop"), O("nothing")):
            top = o.deck.pop()
            if top.kind == "trainer":
                o.discard.append(top)
                self.log("log.falseCharityDiscard", {"c": C(top)})
            else:
                o.hand.append(top)
                self.log("log.falseCharityHand", {"P": PL(o)})
        if fx.helpingHand:
            hurt = [x for x in self.all_mons(o) if x.damage]
            t = await self.pick_mon(p, "helpingHand", hurt, "prompt.q.helpingHand", {"c": atk.name}, "", lambda x: -x.hp_left)
            if t:
                n = await self.pick_number(p, "drawN", min(t.counters, len(p.deck)), "prompt.q.helpingHandN", {"c": atk.name, "m": t.name}, "",
                                           lambda k: -k if len(p.hand) + k > 9 else k / 2)
                if n:
                    t.damage -= 10 * n
                    self.log("log.heal", {"m": t.name, "n": 10 * n}, "heal")
                    self.plog(p, "log.t.drewN", {"n": self.draw(p, n)})
        if fx.focus:
            a.effects.focus = Obj(atk=fx.focus, expires=self.turn + 2)
            self.log("log.focus", {"m": a.name, "atk": fx.focus}, "status")
        if fx.reduce:
            a.effects.reduce = Obj(n=fx.reduce, expires=self.turn + 1)
            self.log("log.reduce", {"m": a.name, "n": fx.reduce}, "status")
        if fx.mirrorShell:
            a.effects.mirrorShell = Obj(expires=self.turn + 1)
            self.log("log.mirrorShellOn", {"m": a.name}, "status")
        if fx.selfDamage:
            await recoil(fx.selfDamage)
        if fx.flipSelfDamage and not await flip(O("nothing"), O("self", {"m": a.name, "n": fx.flipSelfDamage})):
            await recoil(fx.flipSelfDamage)
        if heads1 is False and fx.tailsSelf:
            await recoil(fx.tailsSelf)
        if heads1 and fx.headsSelf:
            await recoil(fx.headsSelf)
        if risky:
            await recoil(fx.riskyTails)
        if surge < 0:
            await recoil(10)
        if fx.flipTailsDiscard and not await flip(O("nothing"), O("discardOwn", {"t": {"$type": fx.flipTailsDiscard}})):
            await self.discard_energy_of_type(p, a, fx.flipTailsDiscard, 1)
        if fx.shield:
            a.effects.shield = Obj(kind=fx.shield, expires=self.turn + 1)
            self.log("log.shield." + fx.shield, {"m": a.name}, "status")
        if fx.flipShield and await flip(O("shield"), O("nothing")):
            a.effects.shield = Obj(kind=fx.flipShield, expires=self.turn + 1)
            self.log("log.shield." + fx.flipShield, {"m": a.name}, "status")
        if fx.destinyBond:
            a.effects.destinyBond = Obj(expires=self.turn + 1)
            self.log("log.destinyBond", {"m": a.name}, "status")
        if fx.switchSelf and p.bench and p.active is a and await flip(O("switchSelf"), O("nothing")):
            t = await self.pick_mon(p, "promote", p.bench, "prompt.q.switchSelf", {"c": atk.name}, "", lambda x: x.hp_left / 10 + len(x.energy) * 3)
            self.swap_active(p, t)
            self.plog(p, "log.t.switched", {"m": p.active.name})

    async def leave_effects(self, p, a, fx):
        if a not in self.all_mons(p) or a.damage >= a.max_hp or not p.bench:
            return
        shuffle_in = fx.shuffleSelf or (fx.flipShuffleSelf and await self.flip("attack", {"atk": ""}, [("coin.o.shuffleIn", {"m": a.name}), ("coin.o.nothing", {})]))
        if shuffle_in:
            p.deck += self.remove_from_play(p, a)
            shuffle(p.deck)
            self.plog(p, "log.shuffledIn", {"m": a.name})
        elif fx.fadeOut:
            tools = [x.card for x in a.tools]
            cards = [x for x in self.remove_from_play(p, a) if x not in tools]
            p.hand += cards
            p.discard += tools
            self.plog(p, "log.fadeOut", {"m": a.name})

    async def handle_kos(self, attacker=None):
        attacker = attacker or self.current
        XP.scram(self)
        kos = [(p, m) for p in self.players for m in self.all_mons(p) if m.damage >= m.max_hp]
        if not kos:
            return
        reborn = [(p, m) for p, m in kos if XP.rebirth_ready(self, m)]
        for p, m in kos:
            self.log("log.ko", {"m": m.name, "P": PL(p)}, "ko", p.idx)
            self._hook_sync("on_achievement","ko",p,m)
            await self._hook("on_ko", p, m)
            p.discard += m.all_cards()
            if p.active is m:
                self.release_retreat_holds(p, m)
                p.active = None
            else:
                p.bench.remove(m)
        self.update()
        for p, m in reborn:
            await XP.rebirth(self, p, m)
        for taker in (attacker, self.opp(attacker)):
            # a Pokemon-ex gives one more Prize card
            n = sum(m.prize_value + (1 if m.prize_value and m.tool_count("pokemonEx") else 0)
                    for p, m in kos if p is not taker)
            for _ in range(n):
                if not taker.prizes:
                    break
                await self.take_prize(taker)
        losers = set()
        for p in self.players:
            if not p.prizes:
                losers.add(self.opp(p).idx)
            if not p.active and not p.bench:
                losers.add(p.idx)
        if len(losers) == 2:
            return self.set_winner("draw", "reason.both")
        if len(losers) == 1:
            loser = self.players[losers.pop()]
            winner = self.opp(loser)
            return self.set_winner(winner, "reason.prizes" if not winner.prizes else "reason.noPokemon", {"P": PL(winner), "L": PL(loser)})
        for p in self.players:
            if not p.active:
                await self.promote(p)

    async def take_prize(self, p):
        i = await self.ask(p, dict(kind="prize", title="prompt.prize.title", text="prompt.prize.text",
                                   options=[Obj(id=str(k), back=not self.prizes_face_up,
                                                card=c if self.prizes_face_up else None)
                                            for k, c in enumerate(p.prizes)]))
        try:
            k = min(int(i), len(p.prizes) - 1)
        except (TypeError, ValueError):
            k = 0
        card = p.prizes.pop(k)
        p.hand.append(card)
        self.plog(p, "log.prizeCard" if p.idx == 0 else "log.prize", {"c": C(card), "n": len(p.prizes)})
        self._hook_sync("on_achievement","prize",p)
        await self._hook("on_prize", p, card)
        self.update()

    async def promote(self, p):
        i = await self.ask(p, dict(kind="promote", title="prompt.promote.title", text="prompt.promote.text",
                                   options=[Obj(id=str(m.id), mon=m) for m in p.bench]))
        m = next((x for x in p.bench if str(x.id) == i), p.bench[0])
        p.bench.remove(m)
        p.active = m
        self.plog(p, "log.promote", {"m": m.name})
        self.update()

    async def checkup(self, p):
        self._hook_sync("on_achievement","checkup")
        self.phase = "checkup"
        XT.end_turn(self, p)
        await XN.end_turn(self, p)
        XPN.end_turn(self, p)
        for q in self.players:
            for m in self.all_mons(q):
                for k in [k for k, v in m.effects.items() if (v or {}).get("expires", 1 << 30) <= self.turn]:
                    del m.effects[k]
                expired = [t for t in m.tools if t.expires <= self.turn]
                if expired:
                    m.tools = [t for t in m.tools if t.expires > self.turn]
                    q.discard += [t.card for t in expired]
                    for t in expired:
                        self.log("log.toolOff", {"c": C(t.card), "m": m.name})
            m = q.active
            if not m:
                continue
            if m.status.poisoned:
                pd = 10 * m.status.poisoned if isinstance(m.status.poisoned, int) and not isinstance(m.status.poisoned, bool) else 10
                await self.hit(None, m, pd, ["poison"])
                m.damage += pd
                self.log("log.poison", {"m": m.name, "n": pd}, "status")
            if m.status.burned:
                await self.hit(None, m, 20, ["burn"])
                m.damage += 20
                self.log("log.burn", {"m": m.name}, "status")
                if await self.flip("burn", {"m": m.name}, [("coin.o.unburn", {}), ("coin.o.stillBurned", {})]):
                    m.status.pop("burned", None)
                    self.log("log.unburned", {"m": m.name}, "status")
            if m.status.asleep:
                self.log("log.asleepCheck", {"m": m.name}, "status")
                if await XPN.wake(self, m):
                    m.status.pop("asleep", None)
                    self.log("log.woke", {"m": m.name}, "status")
            if m.status.paralyzed and q is p:
                m.status.pop("paralyzed", None)
                self.log("log.unparalyzed", {"m": m.name}, "status")
        self.update()
        await self.handle_kos(self.opp(p))
        await self.refill_active()
