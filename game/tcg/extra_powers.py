"""Pokemon Powers of the cards that completed the seven classic sets (tools/import_full_sets.py).

ACTIVE powers are used from the action menu: actions() offers them (each with an "ai" score for
the CPU: below 3, the score of ending the turn, it never uses it) and use() plays them. The
passive ones are asked by the engine at the moment they matter (on_hit, on_evolve, ...).
"""
from .cards import Obj
from . import extra_powers_neo as XPN

ACTIVE = {"damageSwap", "rainDance", "energyTrans", "buzzap", "shift", "heal", "peek", "stepIn", "curse",
          "strangeBehavior", "cowardice", "evolutionaryLight", "gatherFire", "trickery", "fragranceTrap",
          "naturalHealing", "shapeshift", "soakUp"}
REPEATABLE = {"damageSwap", "rainDance", "energyTrans", "strangeBehavior"} | XPN.REPEATABLE
ACTIVE |= XPN.ACTIVE
TYPES = ("Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting")
ANY = "|".join(TYPES + ("Darkness", "Metal"))
BLOCK = ("asleep", "confused", "paralyzed")


def E():
    from . import engine
    return engine


def game():
    return E()._live[0]


def blocked(m):
    return any(m.status.get(s) for s in BLOCK)


def kind(m):
    return m.stack[-1].powerKind


# ------------------------------------------------------------------ what a Pokemon is
def card_of(m, c):
    """The card a Pokemon in play counts as: Ditto copies the Defending Pokemon, Brock's
    Ninetales the Evolution card attached to it."""
    if m.shape is not None:
        return Obj(m.shape, power=c.power, powerKind="shapeshift", evolvesFrom=None)
    if c.powerKind != "transform" or blocked(m):
        return c
    g = game()
    q = owner(g, m) if g else None
    if not q or q.active is not m:
        return c
    d = g.opp(q).active
    if not d or d is m or d.stack[-1].powerKind == "transform":
        return c
    return Obj(d.stack[-1], power=c.power, powerKind="transform", evolvesFrom=None)


def owner(g, m):
    for q in g.players:
        if q.active is m or m in q.bench:
            return q
    return None


def on(g, m, always=False):
    return g is not None and m is not None and g.power_on(m, always)


def energy_types(m, out):
    if kind(m) == "photosynthesis" and out and on(game(), m, True):
        return ["Grass"] * len(out)
    return out


def pay_types(m, out):
    if kind(m) == "transform" and m.card is not m.stack[-1]:
        return [ANY] * len(out)
    return out


def max_hp(m, hp):
    if kind(m) == "gaseousForm" and on(game(), m, True):
        hp += 10 * sum(1 for e in m.energy if e.energyType == "Psychic")
    return hp


def can_evolve(g, m):
    if m.stack[-1].powerKind == "transform" or m.shape is not None:
        return False
    return not any(kind(x) == "prehistoric" and on(g, x) for q in g.players for x in g.all_mons(q))


def trainers_blocked(g):
    return any(kind(x) == "hayFever" and on(g, x) for q in g.players for x in g.all_mons(q))


def retreat_extra(g, p):
    o = g.opp(p)
    return 2 if o.active and kind(o.active) == "stickyGoo" and on(g, o.active) else 0


def status_blocked(g, m, s):
    if XPN.status_blocked(g, m, s):
        return True
    if s in ("asleep", "confused", "paralyzed", "poisoned") and kind(m) == "thickSkinned" and on(g, m):
        g.log("log.p.immune", {"m": m.name, "pw": m.card.power.name}, "status")
        return True
    return False


def after_status(g, m):
    if m.shape is not None and blocked(m):
        q = owner(g, m)
        if q:
            q.discard.append(m.shape)
        g.log("log.p.unshape", {"m": m.name, "c": E().C(m.shape)}, "status")
        m.shape = None


def final_damage(g, a, d, dmg, notes):
    if dmg > 0 and a.status.confused and kind(a) == "frenzy" and on(g, a, True):
        dmg += 30
        notes.append("frenzy")
    if dmg >= 30 and kind(d) == "invisibleWall" and on(g, d):
        notes.append("wall")
        return 0
    if dmg > 0 and kind(d) == "kabutoArmor" and on(g, d):
        dmg = dmg // 20 * 10
        notes.append("reduce")
    if dmg > 0 and kind(d) == "shellArmor" and on(g, d):
        dmg = max(0, dmg - 10)
        notes.append("reduce")
    if dmg > 0 and any(q.active and kind(q.active) == "relaxingScent" and on(g, q.active) for q in g.players):
        dmg = -(-dmg // 20) * 10
        notes.append("reduce")
    return XPN.final_damage(g, a, d, dmg, notes)


# ------------------------------------------------------------------ while attacking
async def rebellion(g, p, a):
    """Misty's Gyarados: on two tails the attack does nothing and it is shuffled into the deck."""
    if kind(a) != "rebellion" or not on(g, a, True):
        return False
    tails = 0
    for k in range(2):
        if not await g.flip("power", {"pw": a.card.power.name}, [("coin.o.attackGoes", {}), ("coin.o.shuffleIn", {"m": a.name})]):
            tails += 1
    if tails < 2:
        return False
    g.log("log.p.rebellion", {"m": a.name}, "status")
    p.deck += g.remove_from_play(p, a)
    E().shuffle(p.deck)
    return True


async def transparency(g, d):
    if kind(d) != "transparency" or not on(g, d):
        return False
    if await g.flip("power", {"pw": d.card.power.name}, [("coin.o.preventDamage", {}), ("coin.o.attackGoes", {})]):
        g.log("log.p.transparent", {"m": d.name}, "status")
        return True
    return False


async def on_hit(g, p, o, a, d, dmg):
    """d (o's) took dmg from a (p's) attack; d may already be Knocked Out."""
    await XPN.on_hit(g, p, o, a, d, dmg)
    if d not in g.all_mons(o):
        return
    k = kind(d)
    if k == "fortitude" and d.damage >= d.max_hp and on(g, d):
        if await g.flip("power", {"pw": d.card.power.name}, [("coin.o.p.endure", {}), ("coin.o.nothing", {})]):
            d.damage = d.max_hp - 10
            g.log("log.p.endure", {"m": d.name}, "status")
    alive_a = a in g.all_mons(p)
    if not alive_a:
        return
    back = 0
    if k == "strikesBack" and on(g, d):
        back = 10
    if k == "restlessSleep" and d.status.asleep and on(g, d, True):
        back = 20
    if back:
        await g.hit(d, a, back)
        a.damage += back
        g.log("log.p.strikesBack", {"m": d.name, "pw": d.card.power.name, "a": a.name, "n": back}, "dmg")
    if k == "finalBeam" and d.damage >= d.max_hp and on(g, d):
        water = sum(1 for e in d.energy if e.energyType == "Water")
        if water and await g.flip("power", {"pw": d.card.power.name}, [("coin.o.p.beam", {"n": 20 * water}), ("coin.o.nothing", {})]):
            n = g.damage_calc(d, a, 20 * water)[0]
            await g.hit(d, a, n)
            a.damage += n
            g.log("log.p.strikesBack", {"m": d.name, "pw": d.card.power.name, "a": a.name, "n": n}, "dmg")
    if k == "energyDrain" and a.energy and on(g, d):
        if await g.flip("power", {"pw": d.card.power.name}, [("coin.o.removeEnergy", {}), ("coin.o.nothing", {})]):
            en = await g.choose_energy(o, a, a.energy, "prompt.q.removeWhichEnergy", "")
            a.energy.remove(en)
            p.discard.append(en)
            g.log("log.energyRemoved", {"m": a.name, "c": E().C(en)})
    if k == "shockBlast" and o.active is d and on(g, d, True):
        if not await g.flip("power", {"pw": d.card.power.name}, [("coin.o.nothing", {}), ("coin.o.p.blast", {})]):
            hit = [x for x in (p.active, o.active) if x]
            await g.spread(None, [(x, 20) for x in hit])
            g.log("log.benchSnipe", {"n": 20, "list": ", ".join(x.name for x in hit)}, "dmg")


# ------------------------------------------------------------------ other moments
async def on_evolve(g, p, m):
    k = kind(m)
    if k not in ("summonMinions", "sneakAttack", "reelIn") or not on(g, m, True):
        return
    pw = m.card.power.name
    g.log("log.power.auto", {"m": m.name, "pw": pw}, "status")
    if k == "summonMinions":
        for _ in range(2):
            if len(p.bench) >= g.bench_max():
                break
            c = await g.pick_card(p, "search", [x for x in p.deck if E().is_basic(x)], "prompt.q.callFamily", {"c": pw}, "",
                                  ai=lambda x: x.hp, none=True)
            if not c:
                break
            p.deck.remove(c)
            p.bench.append(E().Mon(c, g.turn))
            g.plog(p, "log.bench", {"c": E().C(c)})
        E().shuffle(p.deck)
    elif k == "sneakAttack":
        o = g.opp(p)
        t = await g.pick_mon(p, "snipe", g.all_mons(o), "prompt.q.snipeAny", {"c": pw, "n": 10}, "", lambda x: -x.hp_left)
        if t:
            n = g.damage_calc(m, t, 10)[0]
            await g.spread(m, [(t, n)])
            g.log("log.benchSnipe", {"n": n, "list": t.name}, "dmg")
    elif k == "reelIn":
        got = []
        for _ in range(3):
            c = await g.pick_card(p, "search", [x for x in p.discard if x.kind == "pokemon"], "prompt.q.fromDiscard", {}, "",
                                  ai=lambda x: x.hp, none=True)
            if not c:
                break
            p.discard.remove(c)
            p.hand.append(c)
            got.append(c.name)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(got)})


async def on_retreat(g, p, old):
    """p's Active Pokemon `old` just retreated: Dark Dugtrio's Sinkhole."""
    await XPN.on_retreat(g, p, old)
    o = g.opp(p)
    for x in g.all_mons(o):
        if kind(x) == "sinkhole" and on(g, x):
            if not await g.flip("power", {"pw": x.card.power.name}, [("coin.o.nothing", {}), ("coin.o.self", {"m": old.name, "n": 20})]):
                await g.hit(x, old, 20)
                old.damage += 20
                g.log("log.p.strikesBack", {"m": x.name, "pw": x.card.power.name, "a": old.name, "n": 20}, "dmg")


async def on_attach(g, p, m, card):
    await XPN.on_attach(g, p, m, card)
    if card.energyType == "Fire" and m.damage and kind(m) == "healingFire" and on(g, m):
        await g.heal(m, 10)


def scram(g):
    """Brock's Primeape with exactly 10 HP left goes back into the deck."""
    for q in g.players:
        for m in list(g.all_mons(q)):
            if kind(m) == "scram" and m.hp_left == 10 and on(g, m):
                q.deck += g.remove_from_play(q, m)
                E().shuffle(q.deck)
                g.log("log.p.scram", {"m": m.name}, "status")


def rebirth_ready(g, m):
    return kind(m) == "rebirth" and on(g, m)


async def rebirth(g, p, m):
    c = m.stack[-1]
    if c in p.discard and await g.yes_no(p, "prompt.q.p.rebirth", {"c": m.card.power.name, "m": m.name}, "", 2):
        p.discard.remove(c)
        p.hand.append(c)
        g.plog(p, "log.x.recall", {"m": m.name})


def on_turn(g, p):
    for x in g.all_mons(p):
        if kind(x) == "clairvoyance" and on(g, x):
            o = g.opp(p)
            g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in o.hand) or "-", "c": x.card.power.name})
            break


# ------------------------------------------------------------------ powers used from the menu
def needs(m, typ):
    """How many more Energy of typ m's best attack wants."""
    have = m.energy_types
    want = 0
    for a in m.card.attacks:
        want = max(want, sum(1 for c in a.cost if c == typ) + sum(1 for c in a.cost if c == "Colorless"))
    return max(0, want - sum(1 for t in have if t == typ))


def actions(g, p, o, m, k, used, P):
    if k in XPN.ACTIVE:
        return XPN.actions(g, p, o, m, k, used, P)
    mons = g.all_mons(p)
    if k == "damageSwap":
        if any(x.damage for x in mons) and len(mons) > 1:
            a = p.active
            best = max((x.hp_left for x in p.bench), default=0)
            P({"ai": 30 if a and a.damage and a.hp_left <= 30 and best - 10 > a.hp_left + 10 else -1})
    elif k == "rainDance":
        if any(c.kind == "energy" and c.energyType == "Water" and not c.special for c in p.hand) and any(x.card.type == "Water" for x in mons):
            P({"ai": 45 if any(x.card.type == "Water" and needs(x, "Water") for x in mons) else -1})
    elif k in ("energyTrans", "soakUp", "gatherFire"):
        typ = "Fire" if k == "gatherFire" else "Grass"
        src = [x for x in mons if x is not m and any(e.energyType == typ for e in x.energy)]
        if k == "energyTrans":
            src = [x for x in mons if any(e.energyType == typ for e in x.energy)]
            if src and len(mons) > 1:
                a = p.active
                ok = a and needs(a, typ) and any(x is not a for x in src)
                P({"ai": 40 if ok else -1})
        elif src and not used:
            P({"ai": 40 if needs(m, typ) else -1})
    elif k == "buzzap":
        if len(mons) > 1:
            P({"ai": -1})
    elif k == "shift":
        if not used:
            P({"ai": -1})
    elif k == "heal":
        if not used and any(x.damage for x in mons):
            P({"ai": 40})
    elif k == "peek":
        if not used:
            P({"ai": -1})
    elif k == "stepIn":
        if not used and m in p.bench and p.active:
            a = p.active
            good = any(E().can_pay(m.pay_types, x.cost) for x in m.card.attacks) and (a.hp_left <= 20 or not any(
                E().can_pay(a.pay_types, x.cost) for x in a.card.attacks))
            P({"ai": 35 if good else -1})
    elif k == "curse":
        if not used and len(g.all_mons(o)) > 1 and any(x.damage for x in g.all_mons(o)):
            P({"ai": 60 if any(x.hp_left <= 10 for x in g.all_mons(o)) else 30})
    elif k == "strangeBehavior":
        if any(x is not m and x.damage for x in mons) and m.hp_left > 10:
            P({"ai": 30 if p.active is not m and p.active.damage and p.active.hp_left <= 20 and m.hp_left > 20 else -1})
    elif k == "cowardice":
        if m.played_turn < g.turn and (m is not p.active or p.bench):
            P({"ai": -1})
    elif k == "evolutionaryLight":
        if not used and any(c.kind == "pokemon" and c.stage for c in p.deck):
            P({"ai": 50})
    elif k == "trickery":
        if not used and p.prizes and p.deck:
            P({"ai": -1})
    elif k == "fragranceTrap":
        if not used and o.bench:
            P({"ai": 30})
    elif k == "naturalHealing":
        if not used and m.damage:
            P({"ai": 40})
    elif k == "shapeshift":
        if not used and m.shape is None and any(c.kind == "pokemon" and c.stage for c in p.hand):
            P({"ai": -1})
        if m.shape is not None:
            P({"ai": -1, "drop": True})


async def use(g, p, act):
    o, m, k = g.opp(p), act.target, act.pkind
    if k in XPN.ACTIVE:
        return await XPN.use(g, p, act)
    pw = m.card.power.name
    Cn = E().C
    if k in REPEATABLE:
        p.flags.powers[m.id] = False
    mons = g.all_mons(p)
    if k == "damageSwap":
        a = await g.pick_mon(p, "chargeFrom", [x for x in mons if x.damage], "prompt.q.p.fromCounter", {"c": pw}, "",
                             lambda x: (2 if x is p.active else 0) - x.hp_left / 10)
        to = [x for x in mons if x is not a and x.hp_left > 10]
        b = await g.pick_mon(p, "chargeTo", to, "prompt.q.p.toCounter", {"c": pw}, "", lambda x: x.hp_left / 10)
        if a and b:
            a.damage -= 10
            b.damage += 10
            g.log("log.p.moveCounter", {"a": a.name, "b": b.name})
    elif k == "rainDance":
        en = next(c for c in p.hand if c.kind == "energy" and c.energyType == "Water" and not c.special)
        t = await g.pick_mon(p, "attachTo", [x for x in mons if x.card.type == "Water"], "prompt.q.attachTo", {}, "",
                             lambda x: needs(x, "Water") + (2 if x is p.active else 0))
        await g._hook("on_attach", p, t, en)
        t.energy.append(g.take_from_hand(p, en))
        g.plog(p, "log.energy", {"c": Cn(en), "m": t.name})
    elif k in ("energyTrans", "soakUp", "gatherFire"):
        typ = "Fire" if k == "gatherFire" else "Grass"
        if k == "energyTrans":
            src = await g.pick_mon(p, "chargeFrom", [x for x in mons if any(e.energyType == typ for e in x.energy)], "prompt.q.moveFrom",
                                   {"c": pw}, "", lambda x: -needs(x, typ) - (3 if x is p.active else 0))
            dst = await g.pick_mon(p, "chargeTo", [x for x in mons if x is not src], "prompt.q.moveTo", {"c": pw}, "",
                                   lambda x: needs(x, typ) + (3 if x is p.active else 0))
            moves = [(src, dst)]
        else:
            moves = []
            for _ in range(2 if k == "soakUp" else 1):
                lst = [x for x in mons if x is not m and any(e.energyType == typ for e in x.energy) and x not in [s for s, _ in moves]]
                if not lst:
                    break
                src = await g.pick_mon(p, "chargeFrom", lst, "prompt.q.moveFrom", {"c": pw}, "", lambda x: -needs(x, typ))
                moves.append((src, m))
        for src, dst in moves:
            if src and dst:
                i = next(j for j, e in enumerate(src.energy) if e.energyType == typ)
                dst.energy.append(src.energy.pop(i))
                g.log("log.energyMoved", {"a": src.name, "b": dst.name, "t": {"$type": typ}})
    elif k == "buzzap":
        t = await g.pick_mon(p, "attachTo", [x for x in mons if x is not m], "prompt.q.attachTo", {}, "", lambda x: needs(x, x.card.type))
        best = t.card.type if t.card.type in TYPES else "Fire"
        opts = [Obj(id=x, label=("opt.x.type", {"t": {"$type": x}}), ai=2 if x == best else 0) for x in TYPES]
        typ = await g.pick(p, "type", "prompt.gen.title", "prompt.q.p.buzzap", opts, {"c": pw}, "")
        typ = typ if typ in TYPES else best
        await g._hook("on_ko", p, m)
        cards = g.remove_from_play(p, m)
        top = m.stack[-1]
        p.discard += [c for c in cards if c is not top]
        en = Obj(top, kind="energy", energyType=typ, provides=2, special="buzzap")
        t.energy.append(en)
        g.log("log.p.buzzap", {"m": m.name, "to": t.name, "t": {"$type": typ}}, "ko")
        if o.prizes:
            await g.take_prize(o)
        if not o.prizes:
            g.set_winner(o, "reason.prizes", {"P": E().PL(o), "L": E().PL(p)})
        elif not p.active and p.bench:
            await g.promote(p)
    elif k == "shift":
        types = sorted({x.card.type for q in g.players for x in g.all_mons(q) if x is not m and x.card.type in TYPES})
        if types:
            opts = [Obj(id=x, label=("opt.x.type", {"t": {"$type": x}})) for x in types]
            typ = await g.pick(p, "type", "prompt.gen.title", "prompt.q.p.shift", opts, {"c": pw}, "")
            m.effects.shift = Obj(t=typ if typ in types else types[0], expires=g.turn)
            g.log("log.p.shift", {"m": m.name, "t": {"$type": m.effects.shift.t}}, "status")
    elif k == "heal":
        if await g.flip("power", {"pw": pw}, [("coin.o.heal", {"n": 10}), ("coin.o.nothing", {})]):
            t = await g.pick_mon(p, "heal", [x for x in mons if x.damage], "prompt.q.healWhich", {"n": 10}, "", lambda x: -x.hp_left)
            if t:
                await g.heal(t, 10)
    elif k == "peek":
        opts = [Obj(id=i, label=("opt.p." + i, {})) for i in ("ownTop", "oppTop", "oppHand", "ownPrize", "oppPrize")]
        i = await g.pick(p, "peek", "prompt.gen.title", "prompt.q.p.peek", opts, {"c": pw}, "")
        pile = {"ownTop": p.deck[-1:], "oppTop": o.deck[-1:], "ownPrize": p.prizes[:1], "oppPrize": o.prizes[:1]}.get(i)
        if i == "oppHand":
            import random
            pile = [random.choice(o.hand)] if o.hand else []
        g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in pile or []) or "-", "c": pw})
    elif k == "stepIn":
        g.swap_active(p, m)
        g.plog(p, "log.t.switched", {"m": m.name})
    elif k == "curse":
        om = g.all_mons(o)
        a = await g.pick_mon(p, "chargeFrom", [x for x in om if x.damage], "prompt.q.p.fromCounter", {"c": pw}, "",
                             lambda x: (0 if x is o.active else 2) + x.hp_left / 10)
        b = await g.pick_mon(p, "chargeTo", [x for x in om if x is not a], "prompt.q.p.toCounter", {"c": pw}, "",
                             lambda x: (50 if x.hp_left <= 10 else 0) - x.hp_left / 10)
        if a and b:
            a.damage -= 10
            b.damage += 10
            g.log("log.p.moveCounter", {"a": a.name, "b": b.name})
    elif k == "strangeBehavior":
        a = await g.pick_mon(p, "chargeFrom", [x for x in mons if x is not m and x.damage], "prompt.q.p.fromCounter", {"c": pw}, "",
                             lambda x: -x.hp_left)
        if a and m.hp_left > 10:
            a.damage -= 10
            m.damage += 10
            g.log("log.p.moveCounter", {"a": a.name, "b": m.name})
    elif k == "cowardice":
        cards = g.remove_from_play(p, m)
        top = m.stack[-1]
        p.hand.append(top)
        p.discard += [c for c in cards if c is not top]
        g.plog(p, "log.x.recall", {"m": m.name})
        if not p.active and p.bench:
            await g.promote(p)
    elif k == "evolutionaryLight":
        c = await g.pick_card(p, "search", [x for x in p.deck if x.kind == "pokemon" and x.stage], "prompt.q.searchPokemon", {}, "",
                              ai=lambda x: 10 if any(y.name == x.evolvesFrom for y in mons) else 0)
        if c:
            p.hand.append(g.search_deck(p, c))
            g.plog(p, "log.power.got", {"m": m.name, "pw": pw, "c": Cn(c)})
    elif k == "trickery":
        opts = [Obj(id=str(i), back=True) for i in range(len(p.prizes))]
        i = await g.ask(p, dict(kind="prize", title="prompt.prize.title", text="prompt.q.p.trickery", options=opts))
        try:
            j = min(int(i), len(p.prizes) - 1)
        except (TypeError, ValueError):
            j = 0
        p.prizes[j], p.deck[-1] = p.deck[-1], p.prizes[j]
        g.plog(p, "log.p.trickery")
    elif k == "fragranceTrap":
        if await g.flip("power", {"pw": pw}, [("coin.o.gust", {}), ("coin.o.nothing", {})]):
            t = await g.pick_mon(p, "lure", o.bench, "prompt.lure.text", {}, "", lambda x: -x.hp_left)
            g.swap_active(o, t)
            g.log("log.lure", {"m": t.name})
    elif k == "naturalHealing":
        await g.heal(m, 10)
    elif k == "shapeshift":
        if act.drop:
            p.discard.append(m.shape)
            g.log("log.p.unshape", {"m": m.name, "c": Cn(m.shape)}, "status")
            m.shape = None
            p.flags.powers[m.id] = False
        else:
            c = await g.pick_card(p, "search", [x for x in p.hand if x.kind == "pokemon" and x.stage], "prompt.q.p.shape", {"c": pw}, "",
                                  ai=lambda x: x.hp)
            if c:
                m.shape = g.take_from_hand(p, c)
                g.log("log.p.shape", {"m": m.stack[-1].name, "c": Cn(c)}, "status")
