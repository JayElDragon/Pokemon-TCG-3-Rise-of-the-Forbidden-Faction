"""Attack effects of the cards that completed the seven classic sets (tools/import_full_sets.py).

An attack whose effect has an "x" key is handled here; the engine calls in at fixed points:

    usable(...)      can the attack be chosen at all ("req", "afterAtk")
    adjust_base(...) the attack's base damage before any coin (every attack, cheap)
    base_range(...)  (min, max) damage for the AI and the preview, None to use the engine's
    pre(...)         before damage: coins, discards, switching the Defending Pokemon;
                     returns False if the attack does nothing
    before_hit(...)  / after_hit(...)  lasting effects on the Pokemon that is hit
    post(...)        after damage and the engine's own effects

"coin" is a small language for "flip a coin, if heads ..., if tails ...": a dict of actions per
side (see ACTIONS); "plus" and "nodamage" change the damage, the rest happen after it.
"""
from .cards import Obj
from . import extra_fx_neo as XFN

TYPES = ("Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting")


def E():
    from . import engine
    return engine


def O(key, params=None):
    return ("coin.o." + key, params or {})


def alive(g, q, m):
    return m is not None and m in g.all_mons(q) and m.damage < m.max_hp


def count_named(g, q, names, bench_only=False):
    pool = q.bench if bench_only else g.all_mons(q)
    return sum(1 for m in pool if m.name in names)


def fire_units(g, m, typ):
    return sum(1 for t in m.energy_types if t == typ)


# ------------------------------------------------------------------ choosing
def usable(g, p, a, d, atk):
    fx = atk.fx
    o = g.opp(p)
    req = fx.req
    if req == "oppBench" and not o.bench:
        return False
    if req == "ownBench" and not p.bench:
        return False
    if req == "benchRoom" and len(p.bench) >= g.bench_max():
        return False
    if req == "bothBench" and not (p.bench and o.bench):
        return False
    if fx.afterAtk:
        la = a.effects.lastAtk
        if not (la and la.name == fx.afterAtk and la.turn == g.turn - 2):
            return False
    if fx.x == "revive":
        if not any(E().is_basic(c) and len(q.bench) < g.bench_max() for q in g.players for c in q.discard):
            return False
    if fx.x in XFN.KEYS:
        return XFN.usable(g, p, a, d, atk)
    return True


def adjust_base(g, a, d, atk, base):
    from . import extra_powers_neo
    base = extra_powers_neo.adjust_base(g, a, d, atk, base)
    up = a.effects.baseUp
    if up and up.atk == atk.name:
        base = up.n
    fx = atk.fx
    x = fx.x
    if not x:
        return base
    if x in XFN.KEYS:
        return XFN.adjust_base(g, a, d, atk, base)
    q = g.owner_of(a)
    if x == "perNamed" and q:
        n = count_named(g, q, fx.names, fx.bench)
        base += fx.n if (fx.flat and n) else fx.n * n
    elif x == "poisonPower" and a.status.poisoned:
        base = fx.n
    elif x == "untouched":
        base = fx.n if d.damage == 0 else fx.n2
    elif x == "fireBoost":
        base += fx.n * fire_units(g, a, fx.type)
    elif x == "groupAttack" and q:
        base *= count_named(g, q, fx.names)
    return base


def base_range(g, a, d, atk, base):
    fx = atk.fx
    x = fx.x
    if x in XFN.KEYS:
        return XFN.base_range(g, a, d, atk, base)
    q = g.owner_of(a)
    o = g.opp(q) if q else None
    if x == "fireFlips":
        return (0, base * fire_units(g, a, "Fire"))
    if x == "boltFlips":
        return (0, base * fire_units(g, a, "Lightning"))
    if x == "benchFlips":
        return (0, base * (len(o.bench) if o else 0))
    if x == "flipPlus":
        return (base, base + fx.plus * fx.n)
    if x == "perNamedFlips":
        return (0, base * (count_named(g, q, fx.names) if q else 0))
    if x == "counterFlips":
        return (0, base * d.counters)
    if x == "topFire":
        return (0, base * 5)
    if x == "selfFlips":
        return (0, base * fx.n)
    if x == "mimic":
        return (0, 20)
    if x == "coin":
        h, t = fx.heads or Obj(), fx.tails or Obj()
        hi = base + (h.plus or 0) + (h.plusSelfCounters or 0) * a.counters
        lo = 0 if t.nodamage else base + (t.plus or 0)
        if h.base is not None:
            hi = h.base
        if t.base is not None:
            lo = t.base
        if h.nodamage:
            hi = 0
        return (min(lo, hi), max(lo, hi))
    return None


# ------------------------------------------------------------------ helpers
async def flips(g, atk, n, heads_o, tails_o):
    heads = 0
    for k in range(n):
        if await g.flip("multi", {"atk": atk.name, "i": k + 1, "n": n, "so": heads}, [heads_o, tails_o]):
            heads += 1
    return heads


async def recoil(g, a, n):
    if n <= 0:
        return
    await g.hit(None, a, n)
    a.damage += n
    g.log("log.recoil", {"m": a.name, "n": n}, "dmg")


async def discard_all(g, p, m, typ=None):
    """Discards every Energy card on m (of typ, or all); returns the Energy units dropped."""
    out = [e for e in m.energy if typ in (None, "Any") or e.energyType == typ]
    units = sum(e.provides or 1 for e in out)
    for e in out:
        m.energy.remove(e)
        p.discard.append(e)
    if out:
        g.log("log.x.discarded", {"m": m.name, "n": len(out)})
    return units


async def snipe(g, p, a, targets, n, log_list=None):
    targets = [x for x in targets if x]
    if not targets or n <= 0:
        return
    await g.spread(a, [(x, n) for x in targets])
    g.log("log.benchSnipe", {"n": n, "list": ", ".join(x.name for x in targets)}, "dmg")


def to_hand(g, q, m):
    q.hand += g.remove_from_play(q, m)


async def shuffle_in(g, q, m):
    q.deck += g.remove_from_play(q, m)
    E().shuffle(q.deck)
    g.plog(q, "log.shuffledIn", {"m": m.name})


async def switch_own(g, p, a, atk, may):
    if not p.bench or p.active is not a:
        return
    if may and not await g.yes_no(p, "prompt.q.switchMay", {}, "", 1 if a.hp_left <= 30 else -1):
        return
    t = await g.pick_mon(p, "promote", p.bench, "prompt.q.switchSelf", {"c": atk.name}, "",
                         lambda x: x.hp_left / 10 + len(x.energy) * 3)
    g.swap_active(p, t)
    g.plog(p, "log.t.switched", {"m": p.active.name})


async def gust(g, p, o, chooser):
    """Switches one of o's Benched Pokemon with o's Active Pokemon; chooser picks it."""
    if not o.bench or not o.active:
        return
    if chooser is p:
        t = await g.pick_mon(p, "lure", o.bench, "prompt.lure.text", {}, "", lambda x: -x.hp_left)
        g.swap_active(o, t)
        g.log("log.lure", {"m": t.name})
    else:
        old = o.active
        t = await g.pick_mon(o, "whirlwind", o.bench, "prompt.whirlwind.text", {}, "", lambda x: x.hp_left / 10)
        g.swap_active(o, t)
        g.log("log.whirlwind", {"m": old.name, "to": t.name})


async def pick_type(g, p, text, params, best, exclude=()):
    opts = [Obj(id=t, label=("opt.x.type", {"t": {"$type": t}}), ai=2 if t == best else 0) for t in TYPES if t not in exclude]
    i = await g.pick(p, "type", "prompt.gen.title", text, opts, params, "")
    return i if i in TYPES else (best or TYPES[0])


async def attach_from(g, p, m, en):
    await g._hook("on_attach", p, m, en)
    m.energy.append(en)
    g.plog(p, "log.energy", {"c": E().C(en), "m": m.name})


async def evolve_into(g, p, m, card):
    frm = m.name
    await g._hook("on_evolve", p, m, card)
    g.release_retreat_holds(p, m)
    m.stack.append(card)
    m.played_turn = g.turn
    m.status = Obj()
    m.effects = Obj()
    g.plog(p, "log.evolve", {"from": frm, "to": m.name})


def basic_energy(c, typ=None):
    return c.kind == "energy" and not c.special and (typ is None or c.energyType == typ)


# ------------------------------------------------------------------ before damage
async def pre(g, p, o, a, atk, ctx):
    fx = atk.fx
    x = fx.x
    if x == "coin":
        h, t = fx.heads or Obj(), fx.tails or Obj()
        if (h.status or t.status) and (set(h) | set(t)) <= {"status", "poison"}:
            # This coin cannot change damage (e.g. Triple Poison). Resolve it only
            # after finding out whether the defender survived the actual hit.
            ctx.status_only_coin = True
            return True
        ctx.heads = await g.flip("attack", {"atk": atk.name}, [label(h, a), label(t, a)])
        side = h if ctx.heads else t
        if side.plus:
            ctx.plus = side.plus
        if side.nodamage:
            ctx.nodamage = True
        XFN.side_pre(g, p, o, a, side, ctx)
    elif x in XFN.KEYS:
        return await XFN.pre(g, p, o, a, atk, ctx)
    elif x == "gustFirst":
        await gust(g, p, o, p)
    elif x == "energyToHand":
        en = next((e for e in reversed(a.energy) if e.energyType == fx.type), None)
        if en is None:
            return False
        a.energy.remove(en)
        p.hand.append(en)
        g.plog(p, "log.x.energyToHand", {"c": E().C(en), "m": a.name})
    elif x == "fireFlips":
        n = fire_units(g, a, "Fire")
        heads = await flips(g, atk, n, O("plus", {"n": atk.base}), O("zero"))
        ctx.base = atk.base * heads
        if heads:
            await g.discard_energy_of_type(p, a, "Fire", heads)
    elif x == "boltFlips":
        n = await discard_all(g, p, a, "Lightning")
        ctx.base = atk.base * await flips(g, atk, n, O("plus", {"n": atk.base}), O("zero"))
    elif x == "fireBoost":
        n = await discard_all(g, p, a, fx.type)
        ctx.base = atk.base + fx.n * n
    elif x == "topFire":
        top = [p.deck.pop() for _ in range(min(5, len(p.deck)))]
        p.discard += top
        fires = sum(1 for c in top if basic_energy(c, "Fire"))
        g.plog(p, "log.x.mill", {"n": len(top)})
        ctx.base = atk.base * fires
    elif x == "benchFlips":
        n = len(o.bench)
        tails = n - await flips(g, atk, n, O("zero"), O("plus", {"n": atk.base}))
        ctx.base = atk.base * tails
    elif x == "flipPlus":
        ctx.base = atk.base + fx.plus * await flips(g, atk, fx.n, O("plus", {"n": fx.plus}), O("zero"))
    elif x == "perNamedFlips":
        n = count_named(g, p, fx.names)
        ctx.base = atk.base * await flips(g, atk, n, O("plus", {"n": atk.base}), O("zero"))
    elif x == "counterFlips":
        n = o.active.counters
        ctx.base = atk.base * await flips(g, atk, n, O("plus", {"n": atk.base}), O("zero"))
    elif x == "selfFlips":
        heads = await flips(g, atk, fx.n, O("plus", {"n": atk.base}), O("self", {"m": a.name, "n": atk.base}))
        ctx.base = atk.base * heads
        ctx.recoil = atk.base * (fx.n - heads)
    elif x == "groupAttack":
        room = g.bench_max() - len(p.bench)
        lst = [c for c in p.deck if E().is_basic(c) and c.name in fx.names]
        if room and lst and await g.yes_no(p, "prompt.q.x.groupAttack", {"c": atk.name}, "", 2):
            for c in lst[:room]:
                p.deck.remove(c)
                p.bench.append(E().Mon(c, g.turn))
                g.plog(p, "log.bench", {"c": E().C(c)})
            E().shuffle(p.deck)
        ctx.base = atk.base * count_named(g, p, fx.names)
    elif x == "mimic":
        heads = await flips(g, atk, 3, O("heads"), O("zero"))
        if heads == 1:
            g.plog(p, "log.t.drewN", {"n": g.draw(p, 1)})
            ctx.base = 0
        elif heads == 2:
            ctx.base = 20
        elif heads == 3:
            lst = list(o.active.card.attacks)
            i = await g.pick(p, "metronome", "prompt.gen.title", "prompt.q.metronome",
                             [Obj(id=str(k), label=("opt.attack", {"name": y.name, "d": y.damage or "-"}), ai=y.base) for k, y in enumerate(lst)],
                             {"c": atk.name}, "")
            try:
                src = lst[int(i)]
            except (TypeError, ValueError, IndexError):
                src = lst[0]
            g.log("log.metronome", {"m": a.name, "atk": src.name})
            ctx.base = src.base
        else:
            ctx.base = 0
    elif x == "fireMill":
        n = await g.pick_number(p, "drawN", fire_units(g, a, "Fire"), "prompt.q.discardHowMany", {"t": {"$type": "Fire"}}, "",
                                lambda k: k if a.hp_left <= 40 else -k)
        if n:
            await g.discard_energy_of_type(p, a, "Fire", n)
            top = [o.deck.pop() for _ in range(min(n, len(o.deck)))]
            o.discard += top
            g.plog(o, "log.x.mill", {"n": len(top)})
    elif x == "fireSnipe":
        if o.bench and fire_units(g, a, "Fire") and await g.yes_no(p, "prompt.q.x.fireSnipe", {"c": atk.name}, "",
                                                                   1 if any(b.hp_left <= 10 for b in o.bench) else -1):
            await g.discard_energy_of_type(p, a, "Fire", 1)
            ctx.fireSnipe = True
    return True


def label(side, a):
    if side.nodamage:
        return O("miss")
    if side.plus:
        return O("plus", {"n": side.plus})
    if side.status:
        return O("status", {"s": E().ST(side.status)})
    if side.selfStatus:
        return O("selfStatus", {"s": E().ST(side.selfStatus)})
    if side.self:
        return O("self", {"m": a.name, "n": side.self})
    if side.shield:
        return O("shield")
    if side.heal:
        return O("heal", {"n": side.heal})
    if side.headache:
        return O("headache")
    if side.cooldown:
        return O("cooldown")
    if side.oppBench:
        return O("benchAll", {"n": side.oppBench})
    if side.ownBench:
        return O("x.ownBench", {"n": side.ownBench})
    if side.discardAll:
        return O("x.discardAll")
    if side.fadeOut:
        return O("bounce", {"m": a.name})
    if side.whirlwind:
        return O("gust")
    r = XFN.side_label(side, a)
    if r:
        return r
    for k in ("attachHand", "dropEach", "swapCounters", "searchTrainer", "evolveBench", "toTop", "flipToAttack", "grow", "recall"):
        if side.get(k):
            return O("x." + k)
    return O("nothing")


# ------------------------------------------------------------------ the Pokemon that is hit
async def before_hit(g, p, o, a, d, base):
    if base > 0 and d.effects.dodge:
        if await g.flip("attack", {"atk": ""}, [O("x.evade"), O("attackGoes")]):
            g.log("log.x.evaded", {"m": d.name}, "status")
            return 0
    if base > 0 and d.effects.reflect:
        if await g.flip("attack", {"atk": ""}, [O("x.counter"), O("attackGoes")]):
            g.log("log.x.evaded", {"m": d.name}, "status")
            n = d.effects.reflect.n or 20
            await g.hit(d, a, n)
            a.damage += n
            g.log("log.x.counterHit", {"m": d.name, "n": n}, "dmg")
            return 0
    if base > 0 and d.effects.evasion:
        if not await g.flip("attack", {"atk": ""}, [O("attackGoes"), O("x.evade")]):
            g.log("log.x.evaded", {"m": d.name}, "status")
            return 0
    return base


async def after_hit(g, p, o, a, d, dmg):
    if dmg <= 0:
        return
    if d.effects.endure and d.damage >= d.max_hp:
        if await g.flip("attack", {"atk": ""}, [O("x.endure"), O("nothing")]):
            d.damage = d.max_hp - 10
            g.log("log.n.endured", {"m": d.name}, "status")
    from . import extra_trainers_neo
    await extra_trainers_neo.after_hit(g, p, o, a, d, dmg)
    if d.effects.spikes and alive(g, p, a):
        g.apply_status(a, "poisoned")
        await snipe(g, o, d, p.bench, 10)
    from . import extra_powers
    await extra_powers.on_hit(g, p, o, a, d, dmg)
    d.effects.pop("evasion", None)
    c = d.effects.counter
    if c and alive(g, p, a):
        n = 0
        if c.double or c.equal:
            if await g.flip("attack", {"atk": ""}, [O("x.counter"), O("nothing")]):
                n = (2 if c.double else 1) * dmg
        else:
            n = g.damage_calc(d, a, c.n)[0]
        if n:
            await g.hit(d, a, n)
            a.damage += n
            g.log("log.x.counterHit", {"m": d.name, "n": n}, "dmg")


# ------------------------------------------------------------------ after damage
async def post(g, p, o, a, d, atk, ctx, dealt):
    fx = atk.fx
    x = fx.x
    if x == "coin":
        if not ctx.status_only_coin or alive(g, o, d):
            if ctx.status_only_coin:
                h, t = fx.heads or Obj(), fx.tails or Obj()
                ctx.heads = await g.flip("attack", {"atk": atk.name}, [label(h, a), label(t, a)])
            side = (fx.heads if ctx.heads else fx.tails) or Obj()
            await act(g, p, o, a, d, atk, side)
        if fx.rest:
            a.effects.cantAttack = Obj(expires=g.turn + 2)
            g.log("log.x.cantAttack", {"m": a.name}, "status")
    elif x in XFN.KEYS:
        await XFN.post(g, p, o, a, d, atk, ctx, dealt)
    elif x == "toxic":
        if alive(g, o, d) and d.status.poisoned:
            d.status.poisoned = 2
            g.log("log.toxic", {"m": d.name}, "status")
    elif x == "discardAll":
        await discard_all(g, p, a, fx.type)
    elif x == "ownBench":
        await snipe(g, p, a, p.bench, fx.n)
    elif x == "convertWeak":
        if alive(g, o, d) and d.card.weakness:
            t = await pick_type(g, p, "prompt.q.x.weak", {"m": d.name}, a.card.type)
            d.effects.weak = Obj(t=t)
            g.log("log.x.weak", {"m": d.name, "t": {"$type": t}}, "status")
    elif x == "convertRes":
        t = await pick_type(g, p, "prompt.q.x.res", {"m": a.name}, d.card.type if d.card.type in TYPES else None)
        a.effects.res = Obj(t=t)
        g.log("log.x.res", {"m": a.name, "t": {"$type": t}}, "status")
    elif x == "benchSameType":
        if d.card.type != "Colorless":
            await snipe(g, p, a, [b for q in g.players for b in q.bench if b.card.type == d.card.type], fx.n)
    elif x == "bounceDef":
        if alive(g, o, d) and o.active is d:
            to_hand(g, o, d)
            g.plog(o, "log.x.recall", {"m": d.name})
    elif x == "rearrange":
        await rearrange(g, p, o, atk)
    elif x == "recoverEnergy":
        got = []
        for _ in range(fx.n):
            en = await g.pick_card(p, "search", [c for c in p.discard if c.kind == "energy"], "prompt.q.fromDiscard", {}, "",
                                   ai=lambda c: 1 if c.special else 0, none=True)
            if not en:
                break
            p.discard.remove(en)
            p.hand.append(en)
            got.append(en.name)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(got)})
    elif x == "trainerFromDiscard":
        tr = await g.pick_card(p, "search", [c for c in p.discard if c.kind == "trainer"], "prompt.q.fromDiscard", {}, "")
        if tr:
            p.discard.remove(tr)
            p.hand.append(tr)
            g.plog(p, "log.x.toHand", {"list": tr.name})
    elif x == "switch":
        await switch_own(g, p, a, atk, fx.may)
    elif x == "drawSwitch":
        g.plog(p, "log.t.drewN", {"n": g.draw(p, 1)})
        await switch_own(g, p, a, atk, False)
    elif x == "callType":
        if len(p.bench) < g.bench_max():
            got = await g.pick_card(p, "search", [c for c in p.deck if E().is_basic(c) and c.type == fx.type], "prompt.q.callFamily",
                                    {"c": atk.name}, "", ai=lambda c: c.hp)
            if got:
                p.bench.append(E().Mon(g.search_deck(p, got), g.turn))
                g.plog(p, "log.bench", {"c": E().C(got)})
            else:
                E().shuffle(p.deck)
    elif x == "shuffleDef":
        if alive(g, o, d) and o.active is d and o.bench:
            await shuffle_in(g, o, d)
    elif x == "shuffleBoth":
        if alive(g, p, a) and p.bench:
            await shuffle_in(g, p, a)
        if alive(g, o, d) and o.active is d and o.bench:
            await shuffle_in(g, o, d)
    elif x == "flip2Shuffle":
        if alive(g, o, d) and o.active is d and o.bench:
            if await flips(g, atk, 2, O("heads"), O("nothing")) == 2:
                await shuffle_in(g, o, d)
    elif x == "moveDefEnergy":
        pool = [e for e in d.energy if not e.special] if alive(g, o, d) and not E().XT.protected(d) else []
        if pool and o.bench:
            en = await g.choose_energy(p, d, pool, "prompt.q.removeWhichEnergy", "")
            t = await g.pick_mon(p, "lure", o.bench, "prompt.q.moveTo", {}, "", lambda m: -len(m.energy))
            d.energy.remove(en)
            t.energy.append(en)
            g.log("log.x.moveEnergy", {"c": E().C(en), "m": d.name, "to": t.name})
    elif x == "multiConfuse":
        if (getattr(g, "multi_heads", 0) or 0) >= 2:
            g.apply_status(a, "confused")
    elif x == "discardType":
        await g.discard_energy_of_type(p, a, fx.type, fx.n or 1)
    elif x == "energyToBench":
        if not p.bench:
            await discard_all(g, p, a)
        else:
            for en in list(a.energy):
                t = await g.pick_mon(p, "attachTo", p.bench, "prompt.q.attachTo", {}, "", lambda m: -len(m.energy))
                a.energy.remove(en)
                t.energy.append(en)
                g.plog(p, "log.energy", {"c": E().C(en), "m": t.name})
    elif x == "fireSnipe":
        if ctx.fireSnipe and o.bench:
            n = fx.n or 10
            t = await g.pick_mon(p, "snipe", o.bench, "prompt.q.snipe", {"c": atk.name, "n": n}, "", lambda m: -m.hp_left)
            await snipe(g, p, a, [t], n)
    elif x == "evolveSelf":
        if alive(g, p, a):
            got = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "pokemon" and c.name in fx.names], "prompt.q.searchPokemon",
                                    {}, "", ai=lambda c: c.hp)
            if got:
                await evolve_into(g, p, a, g.search_deck(p, got))
            else:
                E().shuffle(p.deck)
    elif x == "shuffleOppDeck":
        E().shuffle(o.deck)
        g.plog(o, "log.x.shuffleDeck")
    elif x == "shuffleOwnDeck":
        E().shuffle(p.deck)
        g.plog(p, "log.x.shuffleDeck")
    elif x == "benchCoin2":
        if o.bench and await g.flip("attack", {"atk": atk.name}, [O("keepGoing"), O("nothing")]):
            n = 20 if await g.flip("attack", {"atk": atk.name}, [O("benchAll", {"n": 20}), O("benchAll", {"n": 10})]) else 10
            await snipe(g, p, a, o.bench, n)
    elif x == "flipRecall":
        if await g.flip("attack", {"atk": atk.name}, [O("x.recall"), O("nothing")]):
            await recall(g, p, atk)
    elif x == "attachDiscardN":
        for _ in range(fx.n):
            en = next((c for c in reversed(p.discard) if basic_energy(c, fx.type)), None)
            if en is None or not alive(g, p, a):
                break
            p.discard.remove(en)
            await attach_from(g, p, a, en)
    elif x == "counter":
        a.effects.counter = Obj(n=fx.n, double=fx.double, equal=fx.equal, expires=g.turn + 1)
        g.log("log.x.counter", {"m": a.name}, "status")
    elif x == "evasion":
        a.effects.evasion = Obj(on=True, expires=g.turn + 1) if fx.next else Obj(on=True)
        g.log("log.x.evasion", {"m": a.name}, "status")
    elif x == "counterDamaged":
        hurt = [m for m in g.all_mons(o) if m.damage]
        if hurt:
            await g.spread(a, [(m, 10) for m in hurt], counters=True)
            g.log("log.benchSnipe", {"n": 10, "list": ", ".join(m.name for m in hurt)}, "dmg")
    elif x == "searchBasicEnergy":
        en = await g.pick_card(p, "search", [c for c in p.deck if basic_energy(c)], "prompt.q.searchEnergy", {}, "",
                               ai=lambda c: 2 if any(c.energyType in y.cost for y in a.card.attacks) else 0)
        if en:
            p.hand.append(g.search_deck(p, en))
            g.plog(p, "log.t.got", {"c": atk.name, "got": E().C(en)})
        else:
            E().shuffle(p.deck)
    elif x == "moveEnergyToBench":
        en = next((e for e in a.energy if e.energyType == fx.type), None) if alive(g, p, a) else None
        if en:
            a.energy.remove(en)
            if p.bench:
                t = await g.pick_mon(p, "attachTo", p.bench, "prompt.q.attachTo", {}, "", lambda m: -len(m.energy))
                t.energy.append(en)
                g.plog(p, "log.energy", {"c": E().C(en), "m": t.name})
            else:
                p.discard.append(en)
                g.log("log.x.discarded", {"m": a.name, "n": 1})
    elif x == "searchNamed":
        got = [c for c in p.deck if c.kind == "pokemon" and c.name in fx.names]
        for c in got:
            p.deck.remove(c)
            p.hand.append(c)
        E().shuffle(p.deck)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(c.name for c in got)})
    elif x == "healAllFlips":
        heads = await flips(g, atk, 3, O("heal", {"n": 10}), O("zero"))
        for m in g.all_mons(p):
            if heads and m.damage:
                await g.heal(m, 10 * heads)
    elif x == "anyHeadsStatus":
        if alive(g, o, d) and await flips(g, atk, 2, O("status", {"s": E().ST(fx.s)}), O("nothing")):
            g.apply_status(d, fx.s)
    elif x == "restNext":
        a.effects.cantAttack = Obj(expires=g.turn + 2)
        g.log("log.x.cantAttack", {"m": a.name}, "status")
    elif x == "halve":
        a.effects.halve = Obj(expires=g.turn + 1)
        g.log("log.x.halve", {"m": a.name}, "status")
    elif x == "wake":
        if alive(g, o, d) and d.status.asleep:
            d.status.pop("asleep", None)
            g.log("log.woke", {"m": d.name}, "status")
    elif x == "stackEnergy":
        n = 0
        for k in range(3):
            c = await g.pick_card(p, "discard", list(p.hand), "prompt.q.x.stack", {"k": k + 1}, "", none=True, unique=False,
                                  ai=lambda c: 2 if c.kind == "trainer" else 1 if c.kind == "pokemon" else -2)
            if not c:
                break
            p.hand.remove(c)
            p.deck.append(c)
            n += 1
        if n:
            g.plog(p, "log.x.stack", {"n": n})
        got = []
        for _ in range(n):
            en = next((c for c in p.deck if basic_energy(c)), None)
            if en is None:
                break
            p.deck.remove(en)
            p.hand.append(en)
            got.append(en.name)
        E().shuffle(p.deck)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(got)})
    elif x == "spreadAll":
        if await flips(g, atk, 2, O("bothHeads", {"n": 20}), O("nothing")) == 2:
            others = [m for q in g.players for m in g.all_mons(q) if m is not a]
            await snipe(g, p, a, others, 20)
    elif x == "gustIfAlive":
        if alive(g, o, d) and o.active is d:
            await gust(g, p, o, p)
    elif x == "smallGuard":
        if alive(g, o, d) and d.max_hp <= 50:
            d.effects.noAttack = Obj(target=a.id, expires=g.turn + 1)
            g.log("log.noAttack", {"m": d.name, "a": a.name}, "status")
    elif x == "selfPerType":
        await recoil(g, a, 10 * fire_units(g, a, fx.type))
    elif x == "poisonPower":
        if a.status.poisoned and alive(g, o, d):
            g.apply_status(d, "poisoned")
    elif x == "powersOff":
        g.powers_off = g.turn + (fx.turns or 1)
        g.log("log.x.powersOff", {}, "status")
    elif x == "moveCounters":
        n = 0
        for m in g.all_mons(p):
            if m.damage >= 10:
                m.damage -= 10
                n += 1
        if n and alive(g, o, d):
            await g.hit(a, d, 10 * n)
            d.damage += 10 * n
            g.log("log.x.moveCounters", {"m": d.name, "n": n}, "dmg")
    elif x == "discardStadium":
        if g.stadium and (not fx.may or await g.yes_no(p, "prompt.q.n.discardStadium", {"c": E().C(g.stadium.card)}, "",
                                                       1 if g.stadium.owner != p.idx else -1)):
            g.players[g.stadium.owner].discard.append(g.stadium.card)
            g.log("log.stadiumOff", {"c": E().C(g.stadium.card)})
            g.stadium = None
    elif x == "recycleSelf":
        if alive(g, p, a) and p.bench:
            cards = g.remove_from_play(p, a)
            p.deck += cards
            g.plog(p, "log.x.recycle", {"m": a.name})
            got = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "pokemon" and c.name != a.name and c not in cards],
                                    "prompt.q.searchPokemon", {}, "", ai=lambda c: c.hp)
            if got:
                p.deck.remove(got)
                p.hand.append(got)
                g.plog(p, "log.t.got", {"c": atk.name, "got": E().C(got)})
            E().shuffle(p.deck)
    elif x == "handShuffle":
        if o.hand:
            import random
            c = random.choice(o.hand)
            o.hand.remove(c)
            o.deck.append(c)
            E().shuffle(o.deck)
            g.plog(o, "log.x.handShuffle")
    elif x == "revive":
        await revive(g, p, atk)
    elif x == "healBoth":
        for q in g.players:
            for m in g.all_mons(q):
                if m.damage:
                    await g.heal(m, 10)
    elif x == "snipeFlips":
        t = await g.pick_mon(p, "snipe", g.all_mons(o), "prompt.q.snipeAny", {"c": atk.name, "n": 30}, "", lambda m: -m.hp_left)
        heads = await flips(g, atk, 3, O("plus", {"n": 10}), O("zero"))
        if t and heads:
            await snipe(g, p, a, [t], 10 * heads)
    elif x == "ownBenchCoin":
        n = fx.n or 20
        if p.bench and not await g.flip("attack", {"atk": atk.name}, [O("nothing"), O("x.ownBench", {"n": n})]):
            t = await g.pick_mon(p, "snipe", p.bench, "prompt.q.snipe", {"c": atk.name, "n": n}, "", lambda m: m.hp_left)
            await snipe(g, p, a, [t], n)
    if ctx.recoil:
        await recoil(g, a, ctx.recoil)


async def act(g, p, o, a, d, atk, side):
    """The after-damage part of one side of a "coin" effect."""
    if side.status and alive(g, o, d):
        for s in E().as_list(side.status):
            g.apply_status(d, s)
    if side.oppBench and o.bench:
        await snipe(g, p, a, o.bench, side.oppBench)
    if side.ownBench and p.bench:
        await snipe(g, p, a, p.bench, side.ownBench)
    if side.selfStatus and alive(g, p, a):
        g.apply_status(a, side.selfStatus)
    if side.self:
        await recoil(g, a, side.self)
    if side.heal and a.damage:
        await g.heal(a, side.heal)
    if side.discardAll:
        await discard_all(g, p, a, side.discardAll)
    if side.discard:
        await g.discard_energy_of_type(p, a, side.discard, 1)
    if side.shield:
        a.effects.shield = Obj(kind=side.shield, expires=g.turn + 1)
        g.log("log.shield." + side.shield, {"m": a.name}, "status")
    if side.headache:
        o.until.noTrainers = g.turn + 1
        g.log("log.headache", {"P": E().PL(o)}, "status")
    if side.cooldown:
        a.effects.cooldown = Obj(atk=atk.name, expires=g.turn + 2)
    if side.whirlwind and alive(g, o, d) and o.active is d:
        await gust(g, p, o, o)
    if side.attachHand:
        for _ in range(2):
            en = next((c for c in p.hand if basic_energy(c, side.attachHand)), None)
            if en is None or not alive(g, p, a):
                break
            p.hand.remove(en)
            await attach_from(g, p, a, en)
    if side.dropEach:
        for m in g.all_mons(o):
            if m.energy and not E().XT.protected(m):
                en = await g.choose_energy(p, m, m.energy, "prompt.q.removeWhichEnergy", "")
                m.energy.remove(en)
                o.discard.append(en)
                g.log("log.energyRemoved", {"m": m.name, "c": E().C(en)})
    if side.swapCounters and alive(g, o, d):
        a.damage, d.damage = d.damage, a.damage
        g.log("log.x.swap", {"m": a.name, "to": d.name}, "dmg")
    if side.searchTrainer:
        tr = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "trainer"], "prompt.q.searchTrainer", {}, "", none=True)
        if tr:
            p.hand.append(g.search_deck(p, tr))
            g.plog(p, "log.t.got", {"c": atk.name, "got": E().C(tr)})
        else:
            E().shuffle(p.deck)
    if side.evolveBench:
        names = {m.name for m in p.bench}
        lst = [c for c in p.deck if c.kind == "pokemon" and c.evolvesFrom in names]
        got = await g.pick_card(p, "search", lst, "prompt.q.searchPokemon", {}, "", ai=lambda c: c.hp)
        if got:
            m = next(b for b in p.bench if b.name == got.evolvesFrom)
            await evolve_into(g, p, m, g.search_deck(p, got))
        else:
            E().shuffle(p.deck)
    if side.toTop and o.discard:
        c = await g.pick_card(p, "search", list(o.discard), "prompt.q.x.toTop", {}, "",
                              ai=lambda c: 2 if c.kind == "energy" else 0)
        if c:
            o.discard.remove(c)
            o.deck.append(c)
            g.log("log.x.toTop", {"c": E().C(c), "P": E().PL(o)})
    if side.flipToAttack and alive(g, o, d):
        d.effects.sandAttack = Obj(on=True, cause=atk.name)
        g.log("log.x.flipToAttack", {"m": d.name}, "status")
    if side.grow and alive(g, p, a):
        a.effects.maxHp = Obj(n=side.grow)
        a.effects.baseUp = Obj(atk=side.atk, n=side.n)
        g.log("log.x.grow", {"m": a.name, "n": side.grow}, "status")
    if side.fadeOut and alive(g, p, a) and p.bench:
        to_hand(g, p, a)
        g.plog(p, "log.fadeOut", {"m": a.name})
    await XFN.side_act(g, p, o, a, d, atk, side)


async def rearrange(g, p, o, atk):
    """Looks at up to 3 cards of either deck; the chooser puts the one it likes best (own deck) or
    least (opponent's) on top, the others keep their order below it."""
    opts = [Obj(id="own", label=("opt.x.ownDeck", {}), ai=1), Obj(id="opp", label=("opt.x.oppDeck", {}), ai=0)]
    which = await g.pick(p, "deck", "prompt.gen.title", "prompt.q.x.whichDeck", opts, {"c": atk.name}, "")
    q = o if which == "opp" else p
    top = q.deck[-3:]
    if not top:
        return
    mine = q is p
    c = await g.pick_card(p, "pokedex", list(reversed(top)), "prompt.q.pokedex", {}, "", unique=False,
                          ai=lambda c: (1 if mine else -1) * (2 if c.kind == "trainer" else 1 if c.kind == "pokemon" else 0))
    if c:
        q.deck.remove(c)
        q.deck.append(c)
    g.plog(p, "log.x.rearrange", {"n": len(top)})


async def recall(g, p, atk):
    while len(g.all_mons(p)) > 1:
        mons = g.all_mons(p)
        opts = [Obj(id=str(m.id), mon=m, ai=(2 if m.hp_left <= 20 and m.damage else -1)) for m in mons]
        opts.append(Obj(id="none", label=("opt.none", {}), ai=0))
        i = await g.pick(p, "recall", "prompt.gen.title", "prompt.q.x.recall", opts, {"c": atk.name}, "")
        m = next((x for x in mons if str(x.id) == i), None)
        if m is None:
            break
        to_hand(g, p, m)
        g.plog(p, "log.x.recall", {"m": m.name})
    if not p.active and p.bench:
        await g.promote(p)


async def revive(g, p, atk):
    opts = []
    for q in g.players:
        if len(q.bench) >= g.bench_max():
            continue
        for c in E().unique_by_name([c for c in q.discard if E().is_basic(c)]):
            opts.append((q, c))
    if not opts:
        return
    lst = [Obj(id=str(k), card=c, ai=(c.hp if q is p else -c.hp)) for k, (q, c) in enumerate(opts)]
    i = await g.pick(p, "search", "prompt.gen.title", "prompt.q.revive", lst, {}, "")
    try:
        q, c = opts[int(i)]
    except (TypeError, ValueError, IndexError):
        q, c = opts[0]
    q.discard.remove(c)
    m = E().Mon(c, g.turn)
    m.damage = (c.hp // 2) // 10 * 10
    q.bench.append(m)
    g.log("log.x.revive", {"c": E().C(c), "P": E().PL(q)})
