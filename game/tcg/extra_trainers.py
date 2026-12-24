"""Trainer cards of the seven classic sets that the TCG Academy decks never had
(tools/import_full_sets.py adds them; their "trainer" kind is a key of HANDLERS).

The engine calls actions() from trainer_actions to offer a card, and play() from play_trainer
once the card is in the discard pile; both get the engine's own helpers. Every offered action
carries "ai", the CPU's score for it (3 or less: the CPU never plays it).

Lasting effects live in the player's `until` / `flags`, in tools on a Pokemon, or in hooks the
engine calls at fixed moments (end_turn, on_bench, attacks_of, ...).

Simplified on purpose (the duel has no hidden cards to look at): Blaine's Quiz #1 (no
Pokemon lengths in the data: a coin decides whether the opponent guesses right), Sabrina's ESP
(re-flips the first tails of that attack), Lt. Surge's Secret Plan (the card shows at once: a
Basic Pokemon goes to the Bench, anything else is discarded), Charity (no damage reduction).
Here Comes Team Rocket! sets a duel-wide flag: both Prize piles stay public until the duel ends.
"""
import random

from .cards import BY_NAME, CARDS, Obj
from . import extra_trainers_neo as XTN

NEVER = 1 << 30
HANDLERS = {"doll", "fossil", "devolution", "impostorOak", "itemFinder", "breeder", "scoopUp", "maintenance", "flute",
            "revive", "mrFuji", "recycle", "teamRocket", "sneakAttack", "challenge", "digger", "garbageRun", "goopGas",
            "sleep", "rocketsTrap", "quiz1", "quiz2", "quiz3", "charity", "lastResortBlaine", "erikasMaids",
            "goodManners", "treaty", "minion", "recall", "sabrinasEsp", "tickling", "energyFlow", "mistysDuel",
            "trashExchange", "brocksProtection", "erikasKindness", "lastResortGiovanni", "secretPlan", "mistysWish",
            "ninjaTrick", "masterBall", "mistysTears", "secretExperiment", "transparentWalls"}
ANY = "Grass|Fire|Water|Lightning|Psychic|Fighting|Darkness|Metal"
ATTACHED = {"charity", "sabrinasEsp", "brocksProtection", "ninjaTrick"}
IN_PLAY = {"doll", "fossil"}
HANDLERS |= XTN.HANDLERS
ATTACHED |= XTN.ATTACHED


def E():
    from . import engine
    return engine


def C(c):
    return E().C(c)


def poke(x):
    return x.kind == "pokemon"


def basic(x):
    return x.kind == "pokemon" and x.stage == 0


def others(p, c):
    return [x for x in p.hand if x is not c]


def as_doll(m):
    """A Clefairy Doll or Mysterious Fossil in play (not evolved)."""
    return m is not None and m.stack[-1].kind == "trainer"


# ------------------------------------------------------------------ hooks the engine calls
def immune(m):
    return as_doll(m)


def no_retreat(m):
    return as_doll(m)


def trainers_blocked(g, p):
    return (p.until.noTrainersTill or 0) >= g.turn


def protected(m):
    if m is None:
        return False
    from . import extra_powers_neo
    return m.tool_count("brocksProtection") > 0 or extra_powers_neo.keeps_energy(E()._live[0], m)


def walls(g, q, m):
    return m in q.bench and (q.until.walls or 0) >= g.turn


def retreat_extra(g):
    return 1 if g.stadium_is("trainingGym") else 0


def resistance(g):
    return 10 if g.stadium_is("resistanceGym") else 30


def attacks_of(g, m, own):
    q = g.owner_of(m)
    if not q or q.active is not m or q.flags.recall != m.id or len(m.stack) < 2:
        return own
    seen = {a.name for a in own}
    extra = []
    for c in m.stack[:-1]:
        for a in c.attacks or []:
            if a.name not in seen:
                seen.add(a.name)
                extra.append(Obj(a, copied=True))
    return own + extra


def on_evolve(g, p, m):
    if m.prize_value == 0 and m.stack[0].kind == "trainer":
        m.prize_value = 1


async def on_bench(g, p, m):
    if g.stadium_is("minefield"):
        if not await g.flip("stadium", {"c": C(g.stadium.card)}, [("coin.o.nothing", {}), ("coin.o.self", {"m": m.name, "n": 20})]):
            await g.hit(None, m, 20)
            m.damage += 20
            g.log("log.recoil", {"m": m.name, "n": 20}, "dmg")


async def on_attacked(g, p, o):
    """o's Active Pokemon is about to be attacked by p: Koga's Ninja Trick."""
    d = o.active
    if d and d.tool_count("ninjaTrick") and o.bench:
        if await g.yes_no(o, "prompt.q.tx.ninja", {"m": d.name}, "", 2 if d.hp_left <= 40 else -1):
            t = await g.pick_mon(o, "promote", o.bench, "prompt.q.switchSelf", {"c": "Koga's Ninja Trick"}, "", lambda x: x.hp_left / 10)
            g.swap_active(o, t)
            g.plog(o, "log.t.switched", {"m": t.name})
            drop_tools(o, d, "ninjaTrick")


def drop_tools(q, m, tkind):
    keep = []
    for t in m.tools:
        if t.card.tkind == tkind:
            q.discard.append(t.card)
        else:
            keep.append(t)
    m.tools = keep


def end_turn(g, p):
    """The end of p's turn, before the checkup: cards that come back, tricks that drop off."""
    o = g.opp(p)
    for m in g.all_mons(p):
        back = [t for t in m.tools if t.back]
        if back:
            m.tools = [t for t in m.tools if not t.back]
            p.hand += [t.card for t in back]
            g.plog(p, "log.tx.back", {"c": C(back[0].card)})
    for q in g.players:
        for m in q.bench:
            if m.tool_count("ninjaTrick"):
                drop_tools(q, m, "ninjaTrick")
    if p.flags.recall:
        p.flags.recall = None
    # Tickling Machine: o set its hand aside during p's turn; p's hand comes back at the end of p's own turn
    if p.until.aside:
        p.hand += p.until.aside
        g.plog(p, "log.tx.handBack", {"n": len(p.until.aside)})
        p.until.aside = None


async def chaos(g, p, act):
    """Chaos Gym: a Trainer may fail; the opponent may then play it instead. True if it fails."""
    c = act.card
    if not g.stadium_is("chaos") or act.tkind == "stadium":
        return False
    if await g.flip("stadium", {"c": C(g.stadium.card)}, [("coin.o.attackGoes", {}), ("coin.o.tx.chaos", {})]):
        return False
    g.log("log.tx.chaos", {"c": C(c)}, "status")
    o = g.opp(p)
    if act.tkind in ATTACHED or act.tkind in IN_PLAY or act.tkind in ("plusPower", "defender", "secretPlan"):
        return True
    copy = Obj(c)
    o.hand.append(copy)
    acts, seen = [], set()

    def once(k):
        if k in seen:
            return False
        seen.add(k)
        return True

    def add(kind, label, extra=None):
        a = Obj(kind=kind, label=label)
        a.update(extra or {})
        acts.append(a)

    try:
        g.trainer_actions(o, p, copy, once, add, lambda key, params=None: ("act." + key, params or {}))
    finally:
        o.hand.remove(copy)
    if not acts:
        return True
    opts = [Obj(id=str(k), label=a.label, ai=(a.ai if a.ai is not None else 5)) for k, a in enumerate(acts)]
    opts.append(Obj(id="none", label=("opt.none", {}), ai=4))
    i = await g.pick(o, "copyTrainer", "prompt.gen.title", "prompt.q.tx.chaos", opts, {"c": C(c)}, "")
    chosen = next((a for k, a in enumerate(acts) if str(k) == i), None)
    if chosen:
        o.discard.append(copy)
        await g.play_trainer(o, chosen)
        if copy in o.discard:
            o.discard.remove(copy)
    return True


async def esp_reflip(g, h, why):
    """Sabrina's ESP: the first tails of the attack may be flipped again."""
    a = g.attacking
    if h or a is None or why not in ("attack", "multi", "untilTails"):
        return h
    q = g.owner_of(a)
    if not q or not a.tool_count("sabrinasEsp") or q.flags.espUsed == g.turn:
        return h
    q.flags.espUsed = g.turn
    if await g.yes_no(q, "prompt.q.tx.esp", {}, "", 2):
        h = E().coin()
        g.log("log.coin", {"h": E().COIN(h)}, "coin")
    return h


# ------------------------------------------------------------------ the cards
def actions(g, p, o, c, T, once):
    tk = c.tkind
    if tk in XTN.HANDLERS:
        return XTN.actions(g, p, o, c, T, once)
    rest = others(p, c)
    mons = g.all_mons(p)
    room = len(p.bench) < g.bench_max()

    def X(ai, extra=None, key="x", params=None):
        e = {"ai": ai}
        e.update(extra or {})
        if once(tk + str(e.get("target").id if e.get("target") else "")):
            T(key, params or {}, e)

    def on(m, ai):
        X(ai, {"target": m}, "xOn", {"m": m.name})

    if tk in IN_PLAY:
        if room:
            good = tk == "doll" and len(p.bench) <= 1
            evo = tk == "fossil" and any(x.evolvesFrom == c.name for x in p.hand + p.deck)
            X(30 if good or evo else 3)
    elif tk == "devolution":
        for m in mons:
            if len(m.stack) > 1 and m.stack[0].kind == "pokemon":
                bad = m.status.asleep or m.status.paralyzed or m.status.confused
                low = m.stack[-2].hp - m.damage > 0
                on(m, 20 if bad and low and m is p.active else 2)
    elif tk == "impostorOak":
        X(12 if len(o.hand) >= 6 else 3)
    elif tk == "itemFinder":
        if len(rest) >= 2 and any(x.kind == "trainer" for x in p.discard):
            X(25 if any(x.tkind in ("gust", "computerSearch", "energyRemoval", "itemFinder") for x in p.discard) else 4)
    elif tk == "breeder":
        for m in mons:
            if not basic(m.stack[-1]) or len(m.stack) > 1 or m.played_turn >= g.turn or g.turn <= 2:
                continue
            if not _can_evolve(g, m):
                continue
            if any(stage2_of(x, m.name) for x in p.hand):
                on(m, 70)
    elif tk == "scoopUp":
        for m in mons:
            if m is p.active and not p.bench:
                continue
            on(m, 35 if m.damage and m.hp_left <= 20 and len(m.energy) <= 1 else 2)
    elif tk == "maintenance":
        if len(rest) >= 2 and p.deck:
            X(4 if len(rest) >= 6 else 2)
    elif tk == "flute":
        if len(o.bench) < g.bench_max() and any(basic(x) for x in o.discard):
            X(3)
    elif tk == "revive":
        if room and any(basic(x) for x in p.discard):
            X(25 if len(p.bench) < 3 else 4)
    elif tk == "mrFuji":
        for m in p.bench:
            on(m, 20 if m.damage and m.hp_left <= 20 else 2)
    elif tk == "recycle":
        if p.discard:
            X(10 if any(x.kind == "trainer" for x in p.discard) else 3)
    elif tk == "teamRocket":
        if not getattr(g, "prizes_face_up", False):
            X(3)
    elif tk == "sneakAttack":
        X(15 if o.hand else 2)
    elif tk == "challenge":
        X(30 if room else 20)
    elif tk == "digger":
        X(5 if p.active and o.active and p.active.hp_left > o.active.hp_left else 2)
    elif tk == "garbageRun":
        if any(poke(x) or (x.kind == "energy" and not x.special) for x in p.discard):
            X(10 if len(p.deck) < 15 else 4)
    elif tk == "goopGas":
        X(20 if any(x.card.power for x in g.all_mons(o)) else 3)
    elif tk == "sleep":
        if o.active:
            X(25 if not o.active.status.asleep else 3)
    elif tk == "rocketsTrap":
        if o.hand:
            X(15)
    elif tk in ("quiz1", "quiz3"):
        if any(poke(x) for x in rest):
            X(15)
    elif tk == "quiz2":
        if rest:
            X(15)
    elif tk == "charity":
        if p.active:
            X(2, {"target": p.active})
    elif tk == "lastResortBlaine":
        if not rest and p.deck:
            X(60)
    elif tk == "erikasMaids":
        if len(rest) >= 2 and any(poke(x) and "Erika" in x.name for x in p.deck):
            X(40)
    elif tk == "goodManners":
        if not any(basic(x) for x in rest) and any(basic(x) for x in p.deck):
            X(45)
    elif tk == "treaty":
        X(10)
    elif tk == "minion":
        if o.bench:
            X(6 if not (p.active and any(E().can_pay(p.active.pay_types, x.cost) for x in p.active.card.attacks)) else 2)
    elif tk == "recall":
        a = p.active
        if a and len(a.stack) > 1 and p.flags.recall != a.id:
            X(8)
    elif tk == "sabrinasEsp":
        for m in mons:
            if "Sabrina" in m.name and not m.tool_count("sabrinasEsp"):
                on(m, 10 if m is p.active else 2)
    elif tk == "tickling":
        if o.hand:
            X(2)
    elif tk == "energyFlow":
        if any(m.energy for m in mons):
            X(2)
    elif tk == "mistysDuel":
        X(10 if len(p.hand) <= 3 and len(p.deck) > 10 else 3)
    elif tk == "trashExchange":
        if p.discard:
            X(2)
    elif tk == "brocksProtection":
        for m in mons:
            if "Brock" in m.name and not m.tool_count("brocksProtection"):
                on(m, 20 if m.energy else 4)
    elif tk == "erikasKindness":
        mine = sum(min(20, x.damage) for x in mons)
        theirs = sum(min(20, x.damage) for x in g.all_mons(o))
        if mine or theirs:
            X(30 if mine > theirs + 10 else 2)
    elif tk == "lastResortGiovanni":
        for m in mons:
            if "Giovanni" in m.name and m.damage:
                on(m, 30 if m.damage >= 40 and len(rest) <= 2 else 2)
    elif tk == "secretPlan":
        if room and rest:
            X(6 if any(basic(x) for x in rest) else 2)
    elif tk == "mistysWish":
        if p.prizes:
            X(10)
    elif tk == "ninjaTrick":
        a = p.active
        if a and "Koga" in a.name and not a.tool_count("ninjaTrick"):
            on(a, 15)
    elif tk == "masterBall":
        if p.deck:
            X(45)
    elif tk == "mistysTears":
        if rest and any(x.kind == "energy" and x.energyType == "Water" and not x.special for x in p.deck):
            X(35 if any(m.card.type == "Water" for m in mons) else 4)
    elif tk == "secretExperiment":
        if p.deck:
            X(20)
    elif tk == "transparentWalls":
        if p.bench and (p.until.walls or 0) < g.turn + 1:
            X(8)


def _can_evolve(g, m):
    from . import extra_powers
    return extra_powers.can_evolve(g, m)


def stage2_of(card, basic_name):
    """card is a Stage 2 whose Stage 1 evolves from basic_name."""
    if not poke(card) or card.stage != 2 or not card.evolvesFrom:
        return False
    mid = BY_NAME.get(card.evolvesFrom)
    return bool(mid) and CARDS[mid].evolvesFrom == basic_name


async def discard_from_hand(g, p, n, c, text="prompt.q.discardK", to_deck=False):
    out = []
    for k in range(n):
        pool = others(p, c)
        if not pool:
            break
        d = await g.pick_card(p, "discard", pool, text, {"c": C(c), "k": k + 1, "n": n}, "", unique=False,
                              ai=lambda x: 2 if x.kind == "energy" and sum(1 for y in p.hand if y.kind == "energy") > 2 else 1 if x.kind == "trainer" else 0)
        if not d:
            break
        p.hand.remove(d)
        (p.deck if to_deck else p.discard).append(d)
        out.append(d)
    if to_deck:
        E().shuffle(p.deck)
    return out


async def play(g, p, o, c, act, L):
    tk = act.tkind
    if tk in XTN.HANDLERS:
        return await XTN.play(g, p, o, c, act, L)
    m = act.target
    Mon = E().Mon
    if tk in IN_PLAY:
        x = Mon(g.pull_from_discard(p, c), g.turn)
        x.prize_value = 0
        p.bench.append(x)
        g.plog(p, "log.bench", {"c": C(c)})
    elif tk == "devolution":
        stages = sorted({k for k in range(1, len(m.stack))})
        if len(stages) > 1:
            opts = [Obj(id=str(k), label=("opt.tx.stage", {"c": C(m.stack[k])}), ai=-k) for k in stages]
            i = await g.pick(p, "stage", "prompt.gen.title", "prompt.q.tx.devolve", opts, {"m": m.name}, "")
            k = int(i) if str(i).isdigit() and int(i) in stages else stages[-1]
        else:
            k = stages[0]
        gone = m.stack[k:]
        m.stack = m.stack[:k]
        p.discard += gone
        m.status = Obj()
        m.effects = Obj()
        g.plog(p, "log.tx.devolved", {"m": m.name, "list": ", ".join(x.name for x in gone)})
    elif tk == "impostorOak":
        g.shuffle_hand_in(o)
        g.plog(o, "log.t.newHand", {"n": g.draw(o, 7)})
    elif tk == "itemFinder":
        await discard_from_hand(g, p, 2, c)
        pool = [x for x in p.discard if x.kind == "trainer" and x is not c]
        got = await g.pick_card(p, "search", pool, "prompt.q.fromDiscard", {}, "",
                                ai=lambda x: 5 if x.tkind in ("gust", "computerSearch", "energyRemoval") else 1)
        if got:
            p.discard.remove(got)
            p.hand.append(got)
            L("got", {"got": C(got)})
    elif tk == "breeder":
        lst = [x for x in p.hand if stage2_of(x, m.name)]
        card = await g.pick_card(p, "search", lst, "prompt.q.tx.breeder", {"m": m.name}, "", ai=lambda x: x.hp)
        if card:
            frm = m.name
            await g._hook("on_evolve", p, m, card)
            g.release_retreat_holds(p, m)
            m.stack.append(g.take_from_hand(p, card))
            m.played_turn = g.turn
            m.status = Obj()
            m.effects = Obj()
            g.plog(p, "log.evolve", {"from": frm, "to": m.name})
            from . import extra_powers
            await extra_powers.on_evolve(g, p, m)
    elif tk == "scoopUp":
        cards = g.remove_from_play(p, m)
        first = m.stack[0]
        p.hand.append(first)
        p.discard += [x for x in cards if x is not first]
        g.plog(p, "log.x.recall", {"m": m.name})
        if not p.active and p.bench:
            await g.promote(p)
    elif tk == "maintenance":
        await discard_from_hand(g, p, 2, c, "prompt.q.tx.toDeck", to_deck=True)
        L("drew", {"n": g.draw(p, 1)})
    elif tk == "flute":
        b = await g.pick_card(p, "revive", [x for x in o.discard if basic(x)], "prompt.q.tx.flute", {}, "", ai=lambda x: -x.hp)
        if b:
            o.discard.remove(b)
            o.bench.append(Mon(b, g.turn))
            g.plog(o, "log.bench", {"c": C(b)})
    elif tk == "revive":
        b = await g.pick_card(p, "revive", [x for x in p.discard if basic(x)], "prompt.q.revive", {}, "", ai=lambda x: x.hp)
        if b:
            p.discard.remove(b)
            x = Mon(b, g.turn)
            x.damage = (b.hp // 2) // 10 * 10
            p.bench.append(x)
            g.plog(p, "log.bench", {"c": C(b)})
    elif tk == "mrFuji":
        p.deck += g.remove_from_play(p, m)
        E().shuffle(p.deck)
        g.plog(p, "log.shuffledIn", {"m": m.name})
    elif tk == "recycle":
        if await g.flip("trainer", {"c": C(c)}, [("coin.o.tx.recycle", {}), ("coin.o.nothing", {})]):
            x = await g.pick_card(p, "search", [y for y in p.discard if y is not c] or list(p.discard), "prompt.q.tx.recycle", {}, "",
                                  ai=lambda y: 3 if y.kind == "trainer" else 1)
            if x:
                p.discard.remove(x)
                p.deck.append(x)
                g.plog(p, "log.tx.onTop", {"c": C(x)})
        else:
            L("nothing")
    elif tk == "teamRocket":
        g.prizes_face_up = True
        g.log("log.tx.prizesUp", {}, "status")
    elif tk == "sneakAttack":
        g.plog(p, "log.t.sawHand", {"list": ", ".join(x.name for x in o.hand) or "-", "c": C(c)})
        tr = await g.pick_card(p, "search", [x for x in o.hand if x.kind == "trainer"], "prompt.q.tx.sneak", {}, "")
        if tr:
            o.hand.remove(tr)
            o.deck.append(tr)
            E().shuffle(o.deck)
            g.plog(o, "log.tx.shuffledCard", {"c": C(tr)})
    elif tk == "challenge":
        full = len(p.bench) >= g.bench_max() and len(o.bench) >= g.bench_max()
        ok = not full and await g.yes_no(o, "prompt.q.tx.challenge", {"c": C(c)}, "",
                                         1 if len(o.bench) < 3 and any(basic(x) for x in o.deck) else -1)
        if not ok:
            g.plog(o, "log.tx.declined")
            L("drew", {"n": g.draw(p, 2)})
        else:
            g.plog(o, "log.tx.accepted")
            for q in (p, o):
                for _ in range(g.bench_max()):
                    if len(q.bench) >= g.bench_max():
                        break
                    b = await g.pick_card(q, "search", [x for x in q.deck if basic(x)], "prompt.q.tx.challengeBench", {}, "",
                                          none=True, ai=lambda x: x.hp)
                    if not b:
                        break
                    q.deck.remove(b)
                    q.bench.append(Mon(b, g.turn))
                    g.plog(q, "log.bench", {"c": C(b)})
                E().shuffle(q.deck)
    elif tk == "digger":
        q = p
        for _ in range(40):
            if not await g.flip("trainer", {"c": C(c)}, [("coin.o.keepGoing", {}), ("coin.o.self", {"m": q.active.name, "n": 10})]):
                await g.hit(None, q.active, 10)
                q.active.damage += 10
                g.log("log.recoil", {"m": q.active.name, "n": 10}, "dmg")
                break
            q = g.opp(q)
    elif tk == "garbageRun":
        got = []
        for _ in range(3):
            x = await g.pick_card(p, "search", [y for y in p.discard if poke(y) or (y.kind == "energy" and not y.special)],
                                  "prompt.q.toDeck", {}, "", none=True, ai=lambda y: 2 if poke(y) else 1)
            if not x:
                break
            p.discard.remove(x)
            p.deck.append(x)
            got.append(x.name)
        E().shuffle(p.deck)
        g.plog(p, "log.tx.garbage", {"n": len(got)})
    elif tk == "goopGas":
        g.powers_off = g.turn + 1
        g.log("log.x.powersOff", {}, "status")
    elif tk == "sleep":
        if await g.flip("trainer", {"c": C(c)}, [("coin.o.status", {"s": E().ST("asleep")}), ("coin.o.nothing", {})]):
            g.apply_status(o.active, "asleep")
        else:
            L("nothing")
    elif tk == "rocketsTrap":
        if await g.flip("trainer", {"c": C(c)}, [("coin.o.tx.trap", {}), ("coin.o.nothing", {})]):
            n = min(3, len(o.hand))
            for x in random.sample(o.hand, n):
                o.hand.remove(x)
                o.deck.append(x)
            E().shuffle(o.deck)
            g.plog(o, "log.tx.trapped", {"n": n})
        else:
            L("nothing")
    elif tk in ("quiz1", "quiz2", "quiz3"):
        await quiz(g, p, o, c, tk)
    elif tk == "charity":
        await g._hook("on_attach", p, p.active, c)
        p.active.tools.append(Obj(card=g.pull_from_discard(p, c), expires=NEVER, back=True))
        L("attach", {"m": p.active.name})
    elif tk == "lastResortBlaine":
        g.plog(p, "log.t.sawHand", {"list": "-", "c": C(c)})
        L("drew", {"n": g.draw(p, 5)})
    elif tk == "erikasMaids":
        await discard_from_hand(g, p, 2, c, "prompt.q.tx.toDeck", to_deck=True)
        got = []
        for _ in range(2):
            x = await g.pick_card(p, "search", [y for y in p.deck if poke(y) and "Erika" in y.name], "prompt.q.searchPokemon", {}, "",
                                  none=True, ai=lambda y: y.hp)
            if not x:
                break
            p.deck.remove(x)
            p.hand.append(x)
            got.append(x.name)
        E().shuffle(p.deck)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(got)})
    elif tk == "goodManners":
        g.plog(p, "log.t.sawHand", {"list": ", ".join(x.name for x in p.hand) or "-", "c": C(c)})
        x = await g.pick_card(p, "search", [y for y in p.deck if basic(y)], "prompt.q.searchPokemon", {}, "", ai=lambda y: y.hp)
        if x:
            p.hand.append(g.search_deck(p, x))
            L("got", {"got": C(x)})
    elif tk == "treaty":
        opts = [Obj(id="prizes", label=("opt.tx.prizes", {}), ai=1 if len(o.prizes) < len(p.prizes) else -1),
                Obj(id="draw", label=("opt.tx.oppDraws", {}), ai=0)]
        i = await g.pick(o, "treaty", "prompt.gen.title", "prompt.q.tx.treaty", opts, {"c": C(c)}, "")
        if i == "prizes":
            for q in (o, p):
                if q.prizes:
                    await g.take_prize(q)
            done = [q for q in g.players if not q.prizes]
            if len(done) == 2:
                g.set_winner("draw", "reason.both")
            elif done:
                w = done[0]
                g.set_winner(w, "reason.prizes", {"P": E().PL(w), "L": E().PL(g.opp(w))})
        else:
            L("drew", {"n": g.draw(p, 1)})
    elif tk == "minion":
        heads = 0
        for k in range(2):
            if await g.flip("multi", {"atk": c.name, "i": k + 1, "n": 2, "so": heads}, [("coin.o.tx.bounce", {}), ("coin.o.tx.endTurn", {})]):
                heads += 1
        if heads == 2 and o.bench:
            t = await g.pick_mon(p, "lure", o.bench, "prompt.q.tx.minion", {}, "", lambda x: len(x.energy) * 2 + x.card.stage * 3)
            cards = g.remove_from_play(o, t)
            o.hand += cards
            g.plog(o, "log.x.recall", {"m": t.name})
        elif heads < 2:
            p.flags.endTurn = True
            g.plog(p, "log.tx.turnEnds")
    elif tk == "recall":
        p.flags.recall = p.active.id
        L("played")
    elif tk == "sabrinasEsp":
        await g._hook("on_attach", p, m, c)
        m.tools.append(Obj(card=g.pull_from_discard(p, c), expires=g.turn))
        L("attach", {"m": m.name})
    elif tk == "tickling":
        if await g.flip("trainer", {"c": C(c)}, [("coin.o.tx.tickle", {}), ("coin.o.tx.endTurn", {})]):
            o.until.aside = (o.until.aside or []) + list(o.hand)
            o.hand = []
            g.plog(o, "log.tx.aside", {"n": len(o.until.aside)})
        else:
            p.flags.endTurn = True
            g.plog(p, "log.tx.turnEnds")
    elif tk == "energyFlow":
        n = 0
        for _ in range(40):
            pool = [x for x in g.all_mons(p) if x.energy]
            if not pool:
                break
            opts = [Obj(id=str(x.id), mon=x, ai=-1) for x in pool] + [Obj(id="none", label=("opt.none", {}), ai=0)]
            i = await g.pick(p, "chargeFrom", "prompt.gen.title", "prompt.q.tx.flow", opts, {}, "")
            src = next((x for x in pool if str(x.id) == i), None)
            if src is None:
                break
            en = await g.choose_energy(p, src, src.energy, "prompt.q.bounceWhich", "")
            src.energy.remove(en)
            p.hand.append(en)
            n += 1
        g.plog(p, "log.tx.flow", {"n": n})
    elif tk == "mistysDuel":
        w = await rps(g, p, o, c)
        g.shuffle_hand_in(w)
        g.plog(w, "log.t.newHand", {"n": g.draw(w, 5)})
    elif tk == "trashExchange":
        n = len(p.discard)
        p.deck += p.discard
        p.discard = []
        E().shuffle(p.deck)
        top = [p.deck.pop() for _ in range(min(n, len(p.deck)))]
        p.discard += top
        g.plog(p, "log.tx.trash", {"n": n})
    elif tk == "brocksProtection":
        await g._hook("on_attach", p, m, c)
        m.tools.append(Obj(card=g.pull_from_discard(p, c), expires=NEVER))
        L("attach", {"m": m.name})
    elif tk == "erikasKindness":
        for q in g.players:
            for x in g.all_mons(q):
                if x.damage:
                    await g.heal(x, 20)
    elif tk == "lastResortGiovanni":
        await g.heal(m, m.damage)
        p.discard += p.hand
        p.hand = []
        g.plog(p, "log.tx.handDiscarded")
    elif tk == "secretPlan":
        x = await g.pick_card(p, "discard", others(p, c), "prompt.q.tx.plan", {}, "", unique=False,
                              ai=lambda y: y.hp if basic(y) else -1)
        if x:
            p.hand.remove(x)
            if basic(x):
                p.bench.append(Mon(x, g.turn))
                g.plog(p, "log.bench", {"c": C(x)})
            else:
                p.discard.append(x)
                g.plog(p, "log.tx.planFail", {"c": C(x)})
    elif tk == "mistysWish":
        k = random.randrange(len(p.prizes))
        g.plog(p, "log.tx.prizeSeen", {"c": C(p.prizes[k]) if p.idx == 0 else {"$hidden": True}})
        ok = len(p.hand) > 0 and await g.yes_no(o, "prompt.q.tx.wish", {"c": C(c)}, "", -1)
        if ok:
            x = await g.pick_card(p, "discard", list(p.hand), "prompt.q.tx.wishGive", {}, "", unique=False,
                                  ai=lambda y: 1 if y.kind == "energy" else 0)
            if x:
                p.hand.remove(x)
                p.hand.append(p.prizes[k])
                p.prizes[k] = x
                g.plog(p, "log.tx.wishSwap")
        else:
            g.plog(o, "log.tx.declined")
            L("drew", {"n": g.draw(p, 1)})
    elif tk == "ninjaTrick":
        await g._hook("on_attach", p, m, c)
        m.tools.append(Obj(card=g.pull_from_discard(p, c), expires=NEVER))
        L("attach", {"m": m.name})
    elif tk == "masterBall":
        top = p.deck[-7:]
        x = await g.pick_card(p, "search", [y for y in top if poke(y)], "prompt.q.searchPokemon", {}, "", none=True,
                              ai=lambda y: y.hp + (50 if y.stage and any(z.name == y.evolvesFrom for z in g.all_mons(p)) else 0))
        if x:
            p.deck.remove(x)
            p.hand.append(x)
            L("got", {"got": C(x)})
        E().shuffle(p.deck)
    elif tk == "mistysTears":
        await discard_from_hand(g, p, 1, c)
        got = []
        for _ in range(2):
            x = next((y for y in p.deck if y.kind == "energy" and y.energyType == "Water" and not y.special), None)
            if x is None:
                break
            p.deck.remove(x)
            p.hand.append(x)
            got.append(x.name)
        E().shuffle(p.deck)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(got)})
    elif tk == "secretExperiment":
        if await g.flip("trainer", {"c": C(c)}, [("coin.o.search", {}), ("coin.o.tx.noTrainers", {})]):
            x = await g.pick_card(p, "search", list(p.deck), "prompt.q.searchAny", {}, "",
                                  ai=lambda y: (20 if y.kind == "trainer" else 10 if poke(y) else 5))
            if x:
                p.hand.append(g.search_deck(p, x))
                L("got", {"got": C(x) if p.idx == 0 else {"$hidden": True}})
        else:
            p.until.noTrainersTill = g.turn + 2
            g.plog(p, "log.tx.noTrainers")
    elif tk == "transparentWalls":
        p.until.walls = g.turn + 1
        g.plog(p, "log.tx.walls")


async def rps(g, p, o, c):
    """Rock-paper-scissors; a tie is played again, the fifth tie is a coin flip."""
    beats = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
    for _ in range(5):
        hands = []
        for q in (p, o):
            opts = [Obj(id=k, label=("opt." + k, {}), ai=random.random()) for k in ("rock", "paper", "scissors")]
            hands.append(await g.pick(q, "rps", "prompt.gen.title", "prompt.q.rps", opts, {"c": C(c)}, ""))
        g.log("log.tx.rps", {"a": ("opt." + str(hands[0]), {}), "b": ("opt." + str(hands[1]), {})})
        if hands[0] != hands[1]:
            return p if beats.get(hands[0]) == hands[1] else o
    return p if await g.flip("trainer", {"c": C(c)}, [("coin.o.nothing", {}), ("coin.o.nothing", {})]) else o


async def quiz(g, p, o, c, tk):
    rest = others(p, c)
    pool = [x for x in rest if poke(x)] if tk != "quiz2" else rest
    card = await g.pick_card(p, "discard", pool, "prompt.q.tx.quizPick", {}, "", unique=False, ai=lambda x: random.random())
    if not card:
        return
    n = 3 if tk == "quiz3" else 2
    if tk == "quiz1":
        right = await g.flip("trainer", {"c": C(c)}, [("coin.o.tx.right", {}), ("coin.o.tx.wrong", {})])
        g.log("log.tx.quizName", {"c": C(card)})
    elif tk == "quiz2":
        kinds = ("pokemon", "trainer", "energy")
        opts = [Obj(id=k, label=("opt.tx." + k, {})) for k in kinds]
        i = await g.pick(o, "quiz", "prompt.gen.title", "prompt.q.tx.quiz2", opts, {"c": C(c)}, "")
        right = i == card.kind
    else:
        atk = card.attacks[0].name if card.attacks else "-"
        names = sorted({x.name for x in CARDS.values() if poke(x) and any(a.name == atk for a in x.attacks or [])})
        if card.name not in names:
            names.append(card.name)
        opts = [Obj(id=nm, label=("opt.tx.name", {"n": nm}), ai=random.random()) for nm in names[:12]]
        if card.name not in [x.id for x in opts]:
            opts[-1] = Obj(id=card.name, label=("opt.tx.name", {"n": card.name}), ai=random.random())
        i = await g.pick(o, "quiz", "prompt.gen.title", "prompt.q.tx.quiz3", opts, {"atk": atk}, "")
        right = i == card.name
    g.log("log.tx.quizShow", {"c": C(card)})
    w = o if right else p
    g.plog(w, "log.tx.quizWin", {"n": g.draw(w, n)})


# ------------------------------------------------------------------ Stadiums, and the Doll / Fossil in play
async def on_stadium(g, p):
    """A Stadium was just played by p: Narrow Gym sends a fifth Benched Pokemon back to the hand."""
    if not g.stadium_is("narrow"):
        return
    for q in (g.opp(p), p):
        while len(q.bench) > g.bench_max():
            m = await g.pick_mon(q, "recall", q.bench, "prompt.q.tx.narrow", {}, "", lambda x: -x.hp_left - len(x.energy) * 10)
            q.hand += g.remove_from_play(q, m)
            g.plog(q, "log.x.recall", {"m": m.name})


def drop_actions(g, p, add, lbl):
    for m in g.all_mons(p):
        if as_doll(m) and (m is not p.active or p.bench):
            add("power", lbl("tx.drop", {"m": m.name}), {"target": m, "pkind": "xt.drop", "ai": -1})


async def drop(g, p, act):
    m = act.target
    p.discard += g.remove_from_play(p, m)
    g.plog(p, "log.tx.dropped", {"m": m.name})
    if not p.active and p.bench:
        await g.promote(p)
