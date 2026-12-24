"""Attack effects of the Neo sets, Southern Islands and the Wizards promos (Phase 7b).

Same contract as extra_fx.py, which hands every attack whose "x" is in KEYS to this module:
usable / adjust_base / base_range / pre / post. The lasting effects these attacks leave on a
Pokemon (effects.vuln, guard, reduceBefore, weaken, char, rod, ...) are read in extra_neo.py
and extra_fx.before_hit / after_hit.

The "coin" language of extra_fx.py gets more side actions here: side_pre (changes the damage)
and side_act (after the damage), with their coin labels in side_label.
"""
from .cards import Obj

TYPES = ("Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting")


def E():
    from . import engine
    return engine


def F():
    from . import extra_fx
    return extra_fx


def O(key, params=None):
    return ("coin.o." + key, params or {})


def units(m, typ):
    """Energy units of typ on m (Rainbow and Miracle Energy count for every type)."""
    return sum(1 for t in m.energy_types if E().is_type(t, typ))


def evolved(m):
    return len(m.stack) > 1


# ------------------------------------------------------------------ choosing
KEYS = {
    "timesNameIn", "nflips", "discardWater", "discardTypes", "hitPowers", "superMetronome", "flipDiscardToDeck",
    "statusGuard", "flipsSearchEnergy", "vuln", "millSelf", "grassSwitch", "flipHealN", "benchFlipSnipe", "char",
    "reduceBefore", "weaken", "revenge", "chargeNamed", "discardOrFail", "flip4Doubling", "halfHpDown", "copyLast",
    "benchEachFlip", "stripTools", "spikes", "guard", "growFlip", "chargeUp", "hitNonType", "doubleRisk",
    "flipsAttachType", "flipsCounters", "energyTrap", "multiStatus", "present", "evolveAll", "perish", "flip2Status",
    "flipsDiscard", "rainbowBurn", "geneticMemory", "twister", "mayGamble", "mayDiscardBoost", "typeStream",
    "fireDump", "amnesiaBasic", "toolToDeck", "bothDraw", "searchOne", "drainFlips", "tuskToss", "perEnergyAll",
    "eerieHowl", "darkFire", "flingAway", "gentle", "bubbleJump", "gustThenFlip", "devolveFlip", "noEvolve",
    "provoke", "frenzyAll", "healOwnAll", "switchGuard", "darkBane", "stunWave", "endure", "callBack",
    "waterCannon", "explosiveEvo", "incinerate", "slapAwake", "benchShield", "attachDeckBench", "burnFlips",
    "flipperStroke", "plusDefSpecial", "benchHome", "reviveOwn", "fishOut", "moreEnergyBonus", "washAway",
    "healBenches", "bothPokeBack", "sync", "evoSong", "extraAny", "dodge", "attachHandType", "healBenchByType",
    "miracleLeaf", "reflectShield", "flip3Status", "benchPerType", "millUntilTails", "destructiveFire",
    "rainbowWave", "strangeScent", "flipsDraw", "healDef", "snipePerFlips", "timesDefEnergy", "devolveBeam",
    "catPunch", "textureMagic", "hyperFlame", "untilTailsPlus", "callBaby", "painSplit", "rod", "rodBolt",
    "meanLook", "lockOn", "oppMayDraw", "retreatTrap",
}


def usable(g, p, a, d, atk):
    fx = atk.fx
    x = fx.x
    o = g.opp(p)
    if x == "discardTypes":
        return all(units(a, t) for t in fx.types)
    if x == "discardOrFail":
        if fx.types:
            return all(units(a, t) for t in fx.types)
        return units(a, fx.type) >= (fx.n or 1)
    if x == "perish":
        return bool(d.status.asleep)
    if x == "callBack":
        return len(o.bench) < g.bench_max() and any(E().is_basic(c) for c in o.discard)
    if x == "reviveOwn":
        return len(p.bench) < g.bench_max() and any(E().is_basic(c) for c in p.discard)
    if x == "callBaby":
        return len(p.bench) < g.bench_max()
    if x == "devolveBeam":
        return any(evolved(m) for q in g.players for m in g.all_mons(q))
    if x == "copyLast":
        la = d.effects.lastAtk
        return bool(la and la.turn == g.turn - 1)
    if x == "grassSwitch":
        return any(b.card.type == "Grass" for b in p.bench)
    if x == "benchHome":
        return bool(p.bench)
    if x == "hyperFlame":
        return bool(a.energy)
    return True


def adjust_base(g, a, d, atk, base):
    fx = atk.fx
    x = fx.x
    q = g.owner_of(a)
    o = g.opp(q) if q else None
    if x == "timesNameIn" and q:
        base *= max(1, sum(1 for m in g.all_mons(q) if (fx.name or a.name) in m.name))
    elif x == "discardWater" and q:
        base += 10 * sum(1 for c in q.discard if F().basic_energy(c, "Water"))
    elif x == "revenge":
        lh = a.effects.lastHit
        if lh and lh.dmg:
            base += fx.n
    elif x == "halfHpDown":
        base = d.hp_left // 20 * 10
    elif x == "rainbowBurn":
        base += 10 * len({e.energyType for e in a.energy if F().basic_energy(e)})
    elif x == "flingAway" and o and o.bench:
        base = fx.n
    elif x == "gentle":
        if d.card.baby:
            base = fx.baby
        elif d.card.stage == 0:
            base = fx.basic
    elif x == "plusDefSpecial":
        base += fx.n * sum(1 for e in d.energy if e.special)
    elif x == "moreEnergyBonus" and len(d.energy) > len(a.energy):
        base += fx.n
    elif x == "extraAny":
        base += min(fx.cap, (fx.per or 10) * max(0, len(a.energy_types) - len(atk.cost)))
    elif x == "timesDefEnergy":
        base *= len(d.energy)
    elif x == "slapAwake" and (d.status.asleep or d.status.confused):
        base += fx.n
    return base


def nf_count(g, p, a, d, fx):
    src = fx.count
    o = g.opp(p) if p else None
    if src == "selfCounters":
        return a.counters
    if src == "type":
        return units(a, fx.type)
    if src == "selfEnergy":
        return min(fx.cap or 99, len(a.energy))
    if src == "defEnergy":
        return len(d.energy)
    if src == "oppEnergyAll":
        return sum(len(m.energy) for m in g.all_mons(o)) if o else 0
    if src == "ownPokemon":
        return len(g.all_mons(p)) if p else 0
    if src == "inPlay":
        return sum(len(g.all_mons(q)) for q in g.players)
    if src == "namedBench":
        return sum(1 for m in p.bench if m.name == a.name) if p else 0
    return 0


def base_range(g, a, d, atk, base):
    fx = atk.fx
    x = fx.x
    q = g.owner_of(a)
    if x == "nflips":
        n = nf_count(g, q, a, d, fx)
        each = fx.each or atk.base
        if fx.mode == "times":
            return (0, each * n)
        return (base, base + each * n)
    if x in ("superMetronome", "geneticMemory", "copyLast"):
        return (0, 60)
    if x in ("flip4Doubling",):
        return (base, base + 80)
    if x == "present":
        return (0, 60)
    if x == "mayGamble":
        return (base, fx.n)
    if x == "mayDiscardBoost":
        return (base, fx.n if units(a, fx.type) else base)
    if x == "fireDump":
        n = sum(units(m, "Fire") for m in (g.all_mons(q) if fx.all and q else [a]))
        if fx.mode == "flips":
            return (0, fx.n * n)
        return (base, base + fx.n * n)
    if x == "drainFlips" or x == "perEnergyAll" or x == "typeStream" or x == "frenzyAll" or x == "rainbowWave":
        return (0, 0)
    if x == "darkBane":
        from . import extra_neo
        return (base, fx.n if extra_neo.is_dark(d) else base)
    if x == "burnFlips":
        return (base, base + 20 * min(2, units(a, "Fire")))
    if x == "catPunch":
        return (0, base)
    if x == "hyperFlame" or x == "sync":
        return (0, base)
    if x == "untilTailsPlus":
        return (base, base + fx.n * 4)
    if x == "doubleRisk":
        return (0, base)
    if x == "darkFire":
        return (base, base + 30 if any(e.special == "darkness" for e in a.energy) else base)
    return None


# ------------------------------------------------------------------ helpers
async def copy_attack(g, p, a, atk, ctx, lst):
    lst = [y for y in lst if not (y.fx and y.fx.x in ("superMetronome", "geneticMemory", "copyLast")) and not (y.fx and y.fx.metronome)]
    if not lst:
        return False
    i = await g.pick(p, "metronome", "prompt.gen.title", "prompt.q.metronome",
                     [Obj(id=str(k), label=("opt.attack", {"name": y.name, "d": y.damage or "-"}), ai=y.base or 0) for k, y in enumerate(lst)],
                     {"c": atk.name}, "")
    try:
        src = lst[int(i)]
    except (TypeError, ValueError, IndexError):
        src = lst[0]
    g.log("log.metronome", {"m": a.name, "atk": src.name})
    ctx.base = src.base or 0
    ctx.copied = src
    return True


async def pick_any_type(g, p, text, params, best, pool=TYPES):
    pool = list(pool) or list(TYPES)
    opts = [Obj(id=t, label=("opt.x.type", {"t": {"$type": t}}), ai=2 if t == best else 0) for t in pool]
    i = await g.pick(p, "type", "prompt.gen.title", text, opts, params, "")
    return i if i in pool else (best if best in pool else pool[0])


async def search_attach(g, p, m, typ=None, any_basic=False):
    pool = [c for c in p.deck if F().basic_energy(c, None if any_basic else typ)]
    if not pool:
        return None
    en = pool[-1] if not any_basic else await g.pick_card(p, "search", pool, "prompt.q.searchEnergy", {}, "", ai=lambda c: 0)
    if en is None:
        return None
    await F().attach_from(g, p, m, g.search_deck(p, en))
    return en


async def heal_upto(g, m, n):
    if m and m.damage:
        await g.heal(m, n)


async def drop_one(g, p, o, d):
    if d.energy and not E().XT.protected(d):
        en = await g.choose_energy(p, d, d.energy, "prompt.q.removeWhichEnergy", "")
        d.energy.remove(en)
        o.discard.append(en)
        g.log("log.energyRemoved", {"m": d.name, "c": E().C(en)})
        return True
    return False


async def evolve_from_deck(g, p, m, ai_yes=True):
    lst = [c for c in p.deck if c.kind == "pokemon" and c.evolvesFrom == m.name]
    got = await g.pick_card(p, "search", lst, "prompt.q.searchPokemon", {}, "", ai=lambda c: c.hp, none=True)
    if got:
        await F().evolve_into(g, p, m, g.search_deck(p, got))
        return True
    return False


def strip_tools(g, q, m):
    if not m.tools:
        return 0
    q.discard += [t.card for t in m.tools]
    n = len(m.tools)
    m.tools = []
    g.log("log.n.toolsOff", {"m": m.name})
    return n


async def recoil_counters(g, a, n):
    if n > 0:
        await g.hit(None, a, n)
        a.damage += n
        g.log("log.recoil", {"m": a.name, "n": n}, "dmg")


# ------------------------------------------------------------------ before damage
async def pre(g, p, o, a, atk, ctx):
    fx = atk.fx
    x = fx.x
    d = o.active
    flips = F().flips
    if x == "nflips":
        n = nf_count(g, p, a, d, fx)
        each = fx.each or atk.base
        heads = await flips(g, atk, n, O("plus", {"n": each}), O("self", {"m": a.name, "n": fx.selfTails}) if fx.selfTails else O("zero"))
        if fx.mode == "times":
            ctx.base = each * heads
        else:
            ctx.plus = each * heads
        ctx.heads, ctx.tails = heads, n - heads
    elif x == "discardTypes":
        for t in fx.types:
            await g.discard_energy_of_type(p, a, t, 1)
    elif x == "discardOrFail":
        if fx.all:
            if not await F().discard_all(g, p, a, fx.type):
                return False
        elif fx.types:
            if not all(units(a, t) for t in fx.types):
                return False
            for t in fx.types:
                await g.discard_energy_of_type(p, a, t, 1)
        else:
            if units(a, fx.type) < (fx.n or 1):
                return False
            await g.discard_energy_of_type(p, a, fx.type, fx.n or 1)
    elif x == "superMetronome":
        if not await g.flip("attack", {"atk": atk.name}, [O("x.copy"), O("miss")]):
            return False
        lst = [y for m in g.all_mons(o) for y in m.card.attacks] if fx.any else list(d.card.attacks)
        if not await copy_attack(g, p, a, atk, ctx, lst):
            return False
    elif x == "geneticMemory":
        lst = [y for c in a.stack[:-1] for y in (c.attacks or [])]
        if not await copy_attack(g, p, a, atk, ctx, lst):
            return False
    elif x == "copyLast":
        la = d.effects.lastAtk
        src = next((y for y in d.card.attacks if la and y.name == la.name), None)
        if not src:
            return False
        if not await copy_attack(g, p, a, atk, ctx, [src]):
            return False
    elif x == "flip4Doubling":
        heads = await flips(g, atk, 4, O("heads"), O("zero"))
        ctx.plus = [0, 10, 20, 40, 80][heads]
    elif x == "stripTools":
        strip_tools(g, o, d)
    elif x == "doubleRisk":
        ctx.risk = await g.flip("attack", {"atk": atk.name}, [O("self", {"m": a.name, "n": 40}), O("nothing")])
        if not await g.flip("attack", {"atk": atk.name}, [O("attackGoes"), O("miss")]):
            ctx.nodamage = True
    elif x == "present":
        heads = await flips(g, atk, 3, O("heads"), O("zero"))
        ctx.base = {1: 40, 3: 60}.get(heads, 0)
        ctx.present = heads
    elif x == "mayGamble":
        if await g.yes_no(p, "prompt.q.n.mayFlip", {"c": atk.name, "n": fx.n}, "", 1 if d.hp_left > atk.base else -1):
            if not await g.flip("attack", {"atk": atk.name}, [O("plus", {"n": fx.n - atk.base}), O("miss")]):
                return False
            ctx.base = fx.n
    elif x == "mayDiscardBoost":
        if units(a, fx.type) and await g.yes_no(p, "prompt.q.n.mayDiscard", {"c": atk.name, "t": {"$type": fx.type}, "n": fx.n}, "",
                                               1 if d.hp_left > atk.base else -1):
            await F().discard_all(g, p, a, fx.type)
            ctx.base = fx.n
    elif x == "fireDump":
        pool = g.all_mons(p) if fx.all else [a]
        total = sum(units(m, "Fire") for m in pool)
        n = await g.pick_number(p, "drawN", total, "prompt.q.discardHowMany", {"t": {"$type": "Fire"}}, "",
                                lambda k: k if fx.mode == "flips" or d.hp_left > atk.base + fx.n * (k - 1) else -k)
        left = n
        for m in pool:
            k = min(left, units(m, "Fire"))
            if k:
                await g.discard_energy_of_type(p, m, "Fire", k)
                left -= k
        if fx.mode == "flips":
            ctx.base = fx.n * await flips(g, atk, n, O("plus", {"n": fx.n}), O("zero"))
        else:
            ctx.plus = fx.n * n
    elif x == "darkFire":
        en = next((e for e in a.energy if e.special == "darkness"), None)
        if en:
            a.energy.remove(en)
            p.discard.append(en)
            g.log("log.x.discarded", {"m": a.name, "n": 1})
            ctx.plus = 30
    elif x == "darkBane":
        from . import extra_neo
        if extra_neo.is_dark(d) and await g.flip("attack", {"atk": atk.name}, [O("plus", {"n": fx.n - atk.base}), O("nothing")]):
            ctx.base = fx.n
    elif x == "eerieHowl":
        if len(o.bench) < g.bench_max():
            g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in o.hand) or "-", "c": atk.name})
            b = await g.pick_card(p, "perfume", [c for c in o.hand if E().is_basic(c)], "prompt.q.perfume", {"c": atk.name}, "",
                                  unique=False, ai=lambda c: 60 - c.hp)
            if b:
                o.hand.remove(b)
                m = E().Mon(b, g.turn)
                o.bench.append(m)
                g.plog(o, "log.bench", {"c": E().C(b)})
                g.swap_active(o, m)
                g.log("log.lure", {"m": m.name})
    elif x == "burnFlips":
        heads = await flips(g, atk, 2, O("plus", {"n": 20}), O("zero"))
        if heads:
            if units(a, "Fire") < heads:
                return False
            await g.discard_energy_of_type(p, a, "Fire", heads)
            ctx.plus = 20 * heads
    elif x == "sync":
        if len(a.energy) != len(d.energy):
            return False
    elif x == "catPunch":
        ctx.heads = await g.flip("attack", {"atk": atk.name}, [O("attackGoes"), O("x.bench1", {"n": atk.base})])
        if not ctx.heads:
            ctx.nodamage = True
    elif x == "hyperFlame":
        ctx.heads = await g.flip("attack", {"atk": atk.name}, [O("x.discard1"), O("x.discardAll")])
        if ctx.heads:
            if units(a, "Fire"):
                await g.discard_energy_of_type(p, a, "Fire", 1)
            else:
                return False
        elif not await F().discard_all(g, p, a):
            return False
    elif x == "untilTailsPlus":
        heads = 0
        while heads < 20 and await g.flip("untilTails", {"atk": atk.name, "so": heads}, [O("plus", {"n": fx.n}), O("stop")]):
            heads += 1
        ctx.plus = fx.n * heads
    elif x == "explosiveEvo":
        ctx.heads = await g.flip("attack", {"atk": atk.name}, [O("x.oppAll", {"n": 10}), O("nothing")])
    elif x == "destructiveFire":
        n = units(a, "Fire")
        heads = await flips(g, atk, n, O("heads"), O("zero"))
        if heads:
            await g.discard_energy_of_type(p, a, "Fire", heads)
        ctx.heads = heads
    elif x == "twister":
        heads = await flips(g, atk, 2, O("removeEnergy"), O("zero"))
        if not heads:
            return False
        ctx.heads = heads
    elif x == "drainFlips" or x == "frenzyAll":
        pool = g.all_mons(o) if x == "drainFlips" else [m for q in g.players for m in g.all_mons(q)]
        hit = []
        for k, m in enumerate(pool):
            if await g.flip("multi", {"atk": atk.name, "i": k + 1, "n": len(pool), "so": len(hit)},
                            [O("benchHitOne", {"m": m.name, "n": fx.n}), O("zero")]):
                hit.append(m)
        ctx.hit = hit
    return True


# ------------------------------------------------------------------ the coin language
def side_label(side, a):
    for k in ("healOne", "reduce", "endure", "lockIn", "cantAttack", "pin", "sandLong", "noRetreatLong", "oppAll",
              "benchAll", "benchOne", "moveDefEnergy", "stripAllTools", "specialToDeck", "handTrainerToDeck",
              "bothRecover", "healAny", "healOpp", "healBench", "moveOppEnergy", "retreatUp", "paint", "plusSelfCounters", "plusNamed", "base", "discard", "poison"):
        if side.get(k):
            if k in ("oppAll", "benchAll", "benchOne", "reduce", "base"):
                return O("x." + k, {"n": side[k]})
            return O("x." + k)
    return None


def side_pre(g, p, o, a, side, ctx):
    if side.plusSelfCounters:
        ctx.plus = (ctx.plus or 0) + side.plusSelfCounters * a.counters
    if side.plusNamed:
        pn = side.plusNamed
        pool = p.bench if pn.bench else g.all_mons(p)
        ctx.plus = (ctx.plus or 0) + pn.n * sum(1 for m in pool if m.name in pn.names)
    if side.base is not None and side.base is not False:
        ctx.base = side.base


async def side_act(g, p, o, a, d, atk, side):
    alive = F().alive
    if side.poison and alive(g, o, d) and d.status.poisoned:
        d.status.poisoned = side.poison
        g.log("log.n.poisonN", {"m": d.name, "n": 10 * side.poison}, "status")
    if side.healOne:
        hurt = [m for m in g.all_mons(p) if m.damage]
        t = await g.pick_mon(p, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "", lambda m: m.damage)
        if t:
            await g.heal(t, t.damage if side.healOne == "all" else side.healOne)
    if side.healAny:
        hurt = [m for q in g.players for m in g.all_mons(q) if m.damage]
        t = await g.pick_mon(p, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "",
                             lambda m: m.damage if g.owner_of(m) is p else -m.damage)
        if t:
            await g.heal(t, side.healAny)
    if side.healOpp:
        hurt = [m for m in g.all_mons(o) if m.damage]
        t = await g.pick_mon(p, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "", lambda m: -m.damage)
        if t:
            await g.heal(t, side.healOpp)
    if side.healBench:
        hurt = [m for m in p.bench if m.damage]
        t = await g.pick_mon(p, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "", lambda m: m.damage)
        if t:
            await g.heal(t, side.healBench)
    if side.reduce:
        a.effects.reduce = Obj(n=side.reduce, expires=g.turn + 1)
        g.log("log.reduce", {"m": a.name, "n": side.reduce}, "status")
    if side.endure:
        a.effects.endure = Obj(expires=g.turn + 1)
        g.log("log.n.endure", {"m": a.name}, "status")
    if side.lockIn and alive(g, o, d):
        d.effects.noRetreat = Obj(expires=g.turn + side.lockIn)
        g.log("log.noRetreat", {"m": d.name}, "status")
    if side.noRetreatLong and alive(g, o, d):
        d.effects.noRetreat = Obj(on=True)
        g.log("log.noRetreat", {"m": d.name}, "status")
    if side.cantAttack and alive(g, o, d):
        d.effects.cantAttack = Obj(expires=g.turn + 1) if side.cantAttack == 1 else Obj(on=True)
        g.log("log.n.cantAttack", {"m": d.name}, "status")
    if side.pin and alive(g, o, d):
        d.effects.cantAttack = Obj(expires=g.turn + 1)
        d.effects.noRetreat = Obj(expires=g.turn + 1)
        g.log("log.n.pinned", {"m": d.name}, "status")
    if side.sandLong and alive(g, o, d):
        d.effects.sandAttack = Obj(on=True, cause=atk.name)
        g.log("log.x.flipToAttack", {"m": d.name}, "status")
    if side.oppAll:
        await F().snipe(g, p, a, g.all_mons(o), side.oppAll)
    if side.benchAll:
        await F().snipe(g, p, a, [b for q in g.players for b in q.bench], side.benchAll)
    if side.benchOne and o.bench:
        t = await g.pick_mon(p, "snipe", o.bench, "prompt.q.snipe", {"c": atk.name, "n": side.benchOne}, "", lambda m: -m.hp_left)
        await F().snipe(g, p, a, [t], side.benchOne)
    if side.moveDefEnergy and alive(g, o, d) and d.energy and o.bench and not E().XT.protected(d):
        en = await g.choose_energy(p, d, d.energy, "prompt.q.removeWhichEnergy", "")
        t = await g.pick_mon(p, "lure", o.bench, "prompt.q.moveTo", {}, "", lambda m: -len(m.energy))
        d.energy.remove(en)
        t.energy.append(en)
        g.log("log.x.moveEnergy", {"c": E().C(en), "m": d.name, "to": t.name})
    if side.moveOppEnergy:
        src = [m for m in g.all_mons(o) if any(F().basic_energy(e) for e in m.energy) and not E().XT.protected(m)]
        frm = await g.pick_mon(p, "lure", src, "prompt.q.moveFrom", {"c": atk.name}, "", lambda m: (5 if m is o.active else 0) + len(m.energy))
        if frm and len(g.all_mons(o)) > 1:
            en = await g.choose_energy(p, frm, [e for e in frm.energy if F().basic_energy(e)], "prompt.q.removeWhichEnergy", "")
            t = await g.pick_mon(p, "lure", [m for m in g.all_mons(o) if m is not frm], "prompt.q.moveTo", {}, "", lambda m: -len(m.energy))
            frm.energy.remove(en)
            t.energy.append(en)
            g.log("log.x.moveEnergy", {"c": E().C(en), "m": frm.name, "to": t.name})
    if side.stripAllTools:
        for m in g.all_mons(o):
            strip_tools(g, o, m)
    if side.specialToDeck:
        pool = [(m, e) for m in g.all_mons(o) for e in m.energy if e.special]
        if pool:
            lst = [e for _, e in pool]
            en = await g.pick_card(p, "discardEnergy", lst, "prompt.q.removeWhichEnergy", {}, "", unique=False, ai=lambda c: 1)
            m = next(m for m, e in pool if e is (en or lst[0]))
            en = en or lst[0]
            m.energy.remove(en)
            o.deck.append(en)
            E().shuffle(o.deck)
            g.log("log.n.toDeck", {"c": E().C(en), "P": E().PL(o)})
    if side.handTrainerToDeck:
        g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in o.hand) or "-", "c": atk.name})
        tr = await g.pick_card(p, "discard", [c for c in o.hand if c.kind == "trainer"], "prompt.q.n.pickTrainer", {}, "", unique=False)
        if tr:
            o.hand.remove(tr)
            o.deck.append(tr)
            E().shuffle(o.deck)
            g.log("log.n.toDeck", {"c": E().C(tr), "P": E().PL(o)})
    if side.bothRecover:
        for q in (o, p):
            c = await g.pick_card(q, "search", list(q.discard), "prompt.q.fromDiscard", {}, "", none=True,
                                  ai=lambda c: 2 if c.kind == "trainer" else 1)
            if c:
                q.discard.remove(c)
                q.hand.append(c)
                g.plog(q, "log.x.toHand", {"list": c.name})
    if side.retreatUp and alive(g, o, d):
        d.effects.retreatUp = Obj(n=side.retreatUp, expires=g.turn + 1)
        g.log("log.n.retreatUp", {"m": d.name, "n": side.retreatUp}, "status")
    if side.paint and alive(g, o, d):
        t = await pick_any_type(g, p, "prompt.q.n.paint", {"m": d.name}, a.card.weakness if a.card.weakness in TYPES else None)
        d.effects.shift = Obj(t=t, src="ability")
        g.log("log.n.paint", {"m": d.name, "t": {"$type": t}}, "status")


# ------------------------------------------------------------------ after damage
async def post(g, p, o, a, d, atk, ctx, dealt):
    fx = atk.fx
    x = fx.x
    alive = F().alive
    snipe = F().snipe
    if ctx.copied and alive(g, o, d):
        for s in E().as_list(ctx.copied.fx.status if ctx.copied.fx else None):
            g.apply_status(d, s)
    if x == "nflips":
        if fx.millHeads and ctx.heads:
            top = [o.deck.pop() for _ in range(min(ctx.heads, len(o.deck)))]
            o.discard += top
            g.plog(o, "log.x.mill", {"n": len(top)})
        if fx.selfTails and ctx.tails:
            await recoil_counters(g, a, fx.selfTails * ctx.tails)
    elif x == "discardWater":
        w = [c for c in p.discard if F().basic_energy(c, "Water")]
        for c in w:
            p.discard.remove(c)
        p.deck += w
        E().shuffle(p.deck)
        if w:
            g.plog(p, "log.n.shuffledEnergy", {"n": len(w)})
    elif x == "hitPowers":
        await snipe(g, p, a, [m for q in g.players for m in g.all_mons(q) if m.card.powerKind], fx.n)
    elif x == "flipDiscardToDeck":
        if p.discard and await g.flip("attack", {"atk": atk.name}, [O("x.discardToDeck"), O("nothing")]):
            c = await g.pick_card(p, "search", list(p.discard), "prompt.q.fromDiscard", {}, "", ai=lambda c: 1 if c.kind != "energy" else 0)
            if c:
                p.discard.remove(c)
                p.deck.append(c)
                E().shuffle(p.deck)
                g.plog(p, "log.n.toOwnDeck", {"c": E().C(c)})
    elif x == "statusGuard":
        a.effects.statusGuard = Obj(expires=g.turn + 1)
        g.log("log.n.statusGuard", {"m": a.name}, "status")
    elif x == "flipsSearchEnergy":
        n = sum(len(g.all_mons(q)) for q in g.players)
        heads = await F().flips(g, atk, n, O("x.searchEnergy"), O("zero"))
        got = []
        for _ in range(heads):
            en = await g.pick_card(p, "search", [c for c in p.deck if F().basic_energy(c)], "prompt.q.searchEnergy", {}, "", none=True,
                                   ai=lambda c: 2 if any(c.energyType in y.cost for y in a.card.attacks) else 1)
            if not en:
                break
            p.deck.remove(en)
            p.hand.append(en)
            got.append(en.name)
        E().shuffle(p.deck)
        if got:
            g.plog(p, "log.x.toHand", {"list": ", ".join(got)})
    elif x == "vuln":
        if alive(g, o, d):
            d.effects.vuln = Obj(n=fx.n, expires=g.turn + 2)
            g.log("log.n.vuln", {"m": d.name, "n": fx.n}, "status")
    elif x == "millSelf":
        top = [p.deck.pop() for _ in range(min(fx.n, len(p.deck)))]
        p.discard += top
        g.plog(p, "log.x.mill", {"n": len(top)})
    elif x == "grassSwitch":
        grass = [b for b in p.bench if b.card.type == "Grass"]
        if grass and alive(g, p, a) and p.active is a:
            t = await g.pick_mon(p, "attachTo", grass, "prompt.q.attachTo", {}, "", lambda m: m.hp_left)
            moved = [e for e in a.energy if e.energyType == "Grass"]
            for e in moved:
                a.energy.remove(e)
                t.energy.append(e)
            if moved:
                g.plog(p, "log.energy", {"c": E().C(moved[0]), "m": t.name})
            g.swap_active(p, t)
            g.plog(p, "log.t.switched", {"m": p.active.name})
    elif x == "flipHealN":
        heads = await F().flips(g, atk, fx.n, O("heal", {"n": fx.per}), O("zero"))
        if heads:
            await heal_upto(g, a, fx.per * heads)
    elif x == "benchFlipSnipe":
        if o.bench:
            t = await g.pick_mon(p, "snipe", o.bench, "prompt.q.snipe", {"c": atk.name, "n": fx.per}, "", lambda m: -m.hp_left)
            heads = await F().flips(g, atk, fx.n, O("plus", {"n": fx.per}), O("zero"))
            if heads:
                await snipe(g, p, a, [t], fx.per * heads)
    elif x == "char":
        if alive(g, o, d) and not d.effects.char and await g.flip("attack", {"atk": atk.name}, [O("x.char"), O("nothing")]):
            d.effects.char = Obj(src="ability")
            g.log("log.n.char", {"m": d.name}, "status")
    elif x == "reduceBefore":
        a.effects.reduceBefore = Obj(n=fx.n, expires=g.turn + 1)
        g.log("log.reduce", {"m": a.name, "n": fx.n}, "status")
    elif x == "weaken":
        if alive(g, o, d):
            d.effects.weaken = Obj(n=fx.n, expires=g.turn + 1)
            g.log("log.n.weaken", {"m": d.name, "n": fx.n}, "status")
    elif x == "chargeNamed":
        for m in [m for m in g.all_mons(p) if m.name == a.name]:
            if not await search_attach(g, p, m, fx.type):
                break
        E().shuffle(p.deck)
    elif x == "discardOrFail":
        if fx.attachDiscard:
            en = next((c for c in reversed(p.discard) if c.kind == "energy" and c.energyType == fx.attachDiscard), None)
            if en and alive(g, p, a):
                p.discard.remove(en)
                await F().attach_from(g, p, a, en)
        if fx.flipThen and await g.flip("attack", {"atk": atk.name}, [F().label(Obj(fx.flipThen), a), O("nothing")]):
            await F().act(g, p, o, a, d, atk, Obj(fx.flipThen))
    elif x == "benchEachFlip":
        pool = [b for q in g.players for b in q.bench]
        hit = []
        for k, b in enumerate(pool):
            if await g.flip("multi", {"atk": atk.name, "i": k + 1, "n": len(pool), "so": len(hit)},
                            [O("benchHitOne", {"m": b.name, "n": fx.n}), O("zero")]):
                hit.append(b)
        await snipe(g, p, a, hit, fx.n)
    elif x == "spikes":
        a.effects.spikes = Obj(expires=g.turn + 1)
        g.log("log.n.spikes", {"m": a.name}, "status")
    elif x == "guard":
        a.effects.guard = Obj(lo=fx.lo, hi=fx.hi, expires=g.turn + 1)
        g.log("log.n.guard", {"m": a.name}, "status")
    elif x == "growFlip":
        if a.damage and await g.flip("attack", {"atk": atk.name}, [O("x.healAll"), O("nothing")]):
            await g.heal(a, a.damage)
        if alive(g, p, a):
            if not await evolve_from_deck(g, p, a):
                E().shuffle(p.deck)
    elif x == "chargeUp":
        await recoil_counters(g, a, 30)
        if alive(g, p, a):
            for _ in range(2):
                pool = [c for c in p.deck if F().basic_energy(c)]
                if not pool:
                    break
                en = await g.pick_card(p, "search", pool, "prompt.q.searchEnergy", {}, "",
                                       ai=lambda c: 2 if any(c.energyType in y.cost for y in a.card.attacks) else 0)
                await F().attach_from(g, p, a, g.search_deck(p, en or pool[-1]))
            E().shuffle(p.deck)
    elif x == "hitNonType":
        await snipe(g, p, a, [m for q in g.players for m in g.all_mons(q) if m.card.type != fx.type], fx.n)
    elif x == "doubleRisk":
        if ctx.risk:
            await recoil_counters(g, a, 40)
            await snipe(g, p, a, [b for q in g.players for b in q.bench], 10)
    elif x == "flipsAttachType":
        heads = await F().flips(g, atk, fx.n, O("x.searchEnergy"), O("zero"))
        mons = [m for m in g.all_mons(p) if m.card.type == fx.type]
        for _ in range(heads):
            if not mons:
                break
            t = await g.pick_mon(p, "attachTo", mons, "prompt.q.attachTo", {}, "", lambda m: 3 if m is p.active else -len(m.energy))
            if not await search_attach(g, p, t, fx.type):
                break
        E().shuffle(p.deck)
    elif x == "flipsCounters":
        heads = await F().flips(g, atk, fx.n, O("x.counter1"), O("zero"))
        if heads and alive(g, o, d):
            await g.spread(a, [(d, 10 * heads)], counters=True)
            g.log("log.benchSnipe", {"n": 10 * heads, "list": d.name}, "dmg")
    elif x == "energyTrap":
        if alive(g, o, d):
            d.effects.energyTrap = Obj(expires=g.turn + 1)
            g.log("log.n.energyTrap", {"m": d.name}, "status")
    elif x == "multiStatus":
        if (getattr(g, "multi_heads", 0) or 0) >= 2 and alive(g, o, d):
            g.apply_status(d, fx.s)
    elif x == "present":
        if ctx.present == 2 and alive(g, o, d):
            await heal_upto(g, d, 30)
        elif ctx.present == 0 and alive(g, o, d):
            await heal_upto(g, d, d.damage)
    elif x == "evolveAll":
        for m in [m for m in g.all_mons(p) if m.name in fx.names]:
            await evolve_from_deck(g, p, m)
        E().shuffle(p.deck)
    elif x == "perish":
        if alive(g, o, d) and d.status.asleep:
            n = d.hp_left
            await g.hit(a, d, n)
            d.damage = max(d.damage, d.max_hp)
            g.log("log.n.perish", {"m": d.name}, "ko")
    elif x == "flip2Status" and alive(g, o, d):
        heads = await F().flips(g, atk, 2, O("heads"), O("zero"))
        if alive(g, o, d) and heads:
            g.apply_status(d, fx.both if heads == 2 else fx.one)
    elif x == "flipsDiscard":
        tails = fx.n - await F().flips(g, atk, fx.n, O("nothing"), O("discardOwn", {"t": {"$type": fx.type}}))
        n = min(tails, units(a, fx.type))
        if n:
            await g.discard_energy_of_type(p, a, fx.type, n)
    elif x == "twister":
        for _ in range(ctx.heads or 0):
            if not alive(g, o, d) or not await drop_one(g, p, o, d):
                break
    elif x == "typeStream" or x == "rainbowWave":
        if x == "typeStream":
            pool = sorted({t for m in g.all_mons(o) for e in m.energy for t in e.energyType.split("|") if t in TYPES})
            t = await pick_any_type(g, p, "prompt.q.n.pickType", {"c": atk.name}, pool[0] if pool else None, pool or TYPES)
            hit = [m for m in g.all_mons(o) if any(t in e.energyType.split("|") for e in m.energy)]
        else:
            pool = sorted({t for e in a.energy for t in e.energyType.split("|") if t in TYPES})
            if not pool:
                return
            best = max(pool, key=lambda t: sum(1 for m in g.all_mons(o) if m.card.type == t))
            t = await pick_any_type(g, p, "prompt.q.n.pickType", {"c": atk.name}, best, pool)
            hit = [m for m in g.all_mons(o) if m.card.type == t]
        await snipe(g, p, a, hit, fx.n)
    elif x == "amnesiaBasic":
        if alive(g, o, d) and d.card.stage == 0 and d.card.attacks:
            lst = d.card.attacks
            i = await g.pick(p, "amnesia", "prompt.gen.title", "prompt.q.amnesia",
                             [Obj(id=str(k), label=("opt.attack", {"name": y.name, "d": y.damage or "-"}), ai=y.base or 0) for k, y in enumerate(lst)],
                             {"c": atk.name}, "")
            try:
                y = lst[int(i)]
            except (TypeError, ValueError, IndexError):
                y = lst[0]
            d.effects.amnesia = Obj(atk=y.name, expires=g.turn + 1)
            g.log("log.amnesia", {"m": d.name, "atk": y.name}, "status")
    elif x == "toolToDeck":
        pool = [(m, t) for m in g.all_mons(o) for t in m.tools]
        if pool:
            m, t = max(pool, key=lambda mt: 1 if mt[0] is o.active else 0)
            m.tools.remove(t)
            o.deck.append(t.card)
            E().shuffle(o.deck)
            g.log("log.n.toDeck", {"c": E().C(t.card), "P": E().PL(o)})
    elif x == "bothDraw" or x == "oppMayDraw":
        n = await g.pick_number(o, "drawN", min(fx.n, len(o.deck)), "prompt.q.n.oppMayDraw", {"c": atk.name, "n": fx.n}, "", lambda k: k)
        g.plog(o, "log.t.drewN", {"n": g.draw(o, n)})
        if x == "bothDraw":
            n = await g.pick_number(p, "drawN", min(fx.n, len(p.deck)), "prompt.q.n.drawUpTo", {"c": atk.name, "n": fx.n}, "",
                                    lambda k: -k if len(p.deck) < 8 else k)
            g.plog(p, "log.t.drewN", {"n": g.draw(p, n)})
    elif x == "searchOne":
        got = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "pokemon" and c.name in fx.names], "prompt.q.searchPokemon",
                                {}, "", ai=lambda c: c.hp)
        if got:
            p.hand.append(g.search_deck(p, got))
            g.plog(p, "log.t.got", {"c": atk.name, "got": E().C(got)})
        else:
            E().shuffle(p.deck)
    elif x == "drainFlips" or x == "frenzyAll":
        hit = [m for m in (ctx.hit or []) if m in g.all_mons(g.owner_of(m) or p)]
        await snipe(g, p, a, hit, fx.n)
        if x == "drainFlips" and hit:
            await heal_upto(g, a, fx.n * len(hit))
    elif x == "tuskToss":
        if o.bench and alive(g, o, d) and o.active is d:
            if await g.flip("attack", {"atk": atk.name}, [O("bounce", {"m": d.name}), O("gust")]):
                F().to_hand(g, o, d)
                g.plog(o, "log.x.recall", {"m": d.name})
                await g.promote(o)
            else:
                await F().gust(g, p, o, o)
    elif x == "perEnergyAll":
        lst = [(m, 10 * len(m.energy)) for m in g.all_mons(o) if m.energy]
        if lst:
            await g.spread(a, lst)
            for m, n in lst:
                g.log("log.benchSnipe", {"n": n, "list": m.name}, "dmg")
    elif x == "flingAway":
        if o.bench:
            t = await g.pick_mon(p, "snipe", o.bench, "prompt.q.snipe", {"c": atk.name, "n": fx.n}, "", lambda m: -m.hp_left)
            await snipe(g, p, a, [t], fx.n)
    elif x == "bubbleJump":
        if p.bench and alive(g, p, a) and await g.flip("attack", {"atk": atk.name}, [O("x.bubbleJump"), O("nothing")]):
            t = await g.pick_mon(p, "attachTo", p.bench, "prompt.q.attachTo", {}, "", lambda m: m.hp_left)
            for en in list(a.energy)[:2]:
                a.energy.remove(en)
                t.energy.append(en)
                g.plog(p, "log.energy", {"c": E().C(en), "m": t.name})
            F().to_hand(g, p, a)
            g.plog(p, "log.fadeOut", {"m": a.name})
    elif x == "gustThenFlip":
        if o.bench:
            await F().gust(g, p, o, p)
            if await g.flip("attack", {"atk": atk.name}, [O("status", {"s": E().ST(fx.s)}), O("nothing")]):
                g.apply_status(o.active, fx.s)
    elif x == "devolveFlip":
        evo = [m for m in g.all_mons(o) if evolved(m)]
        if evo:
            t = await g.pick_mon(p, "snipe", evo, "prompt.q.n.devolveWhich", {"c": atk.name}, "", lambda m: len(m.stack) * 10 + m.damage)
            if await g.flip("attack", {"atk": atk.name}, [O("x.devolve"), O("nothing")]):
                g.release_retreat_holds(o, t)
                c = t.stack.pop()
                o.deck.append(c)
                E().shuffle(o.deck)
                t.status = Obj()
                t.effects = Obj()
                g.log("log.n.devolved", {"m": t.name, "c": E().C(c)}, "status")
    elif x == "noEvolve":
        if alive(g, o, d):
            d.effects.noEvolve = Obj(expires=g.turn + 1)
            g.log("log.n.noEvolve", {"m": d.name}, "status")
    elif x == "provoke":
        g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in o.hand) or "-", "c": atk.name})
        for q, who in ((o, p), (p, o)):
            while len(q.bench) < g.bench_max():
                mine = q is who
                b = await g.pick_card(who, "perfume", [c for c in q.hand if E().is_basic(c)], "prompt.q.perfume", {"c": atk.name}, "",
                                      none=True, unique=False, ai=(lambda c: c.hp) if mine else (lambda c: 60 - c.hp))
                if not b:
                    break
                q.hand.remove(b)
                q.bench.append(E().Mon(b, g.turn))
                g.plog(q, "log.bench", {"c": E().C(b)})
    elif x == "healOwnAll":
        for m in g.all_mons(p):
            await heal_upto(g, m, fx.n)
    elif x == "switchGuard":
        if p.bench and alive(g, p, a) and p.active is a:
            await F().switch_own(g, p, a, atk, False)
            p.active.effects.statusGuard = Obj(on=True)
            g.log("log.n.statusGuard", {"m": p.active.name}, "status")
    elif x == "stunWave":
        if alive(g, o, d) and d.card.powerKind:
            d.effects.noPower = Obj(expires=g.turn + 2)
            g.log("log.noPower", {"m": d.name}, "status")
    elif x == "endure":
        a.effects.endure = Obj(expires=g.turn + (fx.turns or 1))
        g.log("log.n.endure", {"m": a.name}, "status")
    elif x == "callBack":
        if len(o.bench) < g.bench_max():
            c = await g.pick_card(p, "search", [c for c in o.discard if E().is_basic(c)], "prompt.q.n.callBack", {}, "", ai=lambda c: -c.hp)
            if c:
                o.discard.remove(c)
                m = E().Mon(c, g.turn)
                m.damage = 10
                o.bench.append(m)
                g.log("log.x.revive", {"c": E().C(c), "P": E().PL(o)})
    elif x == "waterCannon":
        n = min(fx.cap, 10 * units(a, "Water"))
        t = await g.pick_mon(p, "snipe", g.all_mons(o), "prompt.q.snipeAny", {"c": atk.name, "n": n}, "",
                             lambda m: (50 if m.hp_left <= n else 0) - m.hp_left / 10)
        if t and n:
            await snipe(g, p, a, [t], n)
    elif x == "explosiveEvo":
        if ctx.heads:
            await snipe(g, p, a, g.all_mons(o), 10)
        if alive(g, p, a):
            got = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "pokemon" and c.name in fx.names], "prompt.q.searchPokemon",
                                    {}, "", ai=lambda c: c.hp)
            if got:
                await F().evolve_into(g, p, a, g.search_deck(p, got))
            else:
                E().shuffle(p.deck)
    elif x == "incinerate":
        if o.deck:
            top = o.deck[-1]
            g.log("log.n.reveal", {"c": E().C(top), "P": E().PL(o)})
            if top.kind == "trainer":
                o.discard.append(o.deck.pop())
                g.log("log.falseCharityDiscard", {"c": E().C(top)})
    elif x == "slapAwake":
        if alive(g, o, d) and (d.status.asleep or d.status.confused):
            d.status.pop("asleep", None)
            d.status.pop("confused", None)
            g.log("log.woke", {"m": d.name}, "status")
    elif x == "benchShield":
        a.effects.benchShield = Obj(expires=g.turn + 1)
        g.log("log.n.benchShield", {"m": a.name}, "status")
    elif x == "attachDeckBench":
        if p.bench:
            t = await g.pick_mon(p, "attachTo", p.bench, "prompt.q.attachTo", {}, "", lambda m: -len(m.energy))
            await search_attach(g, p, t, fx.type)
        E().shuffle(p.deck)
    elif x == "flipperStroke":
        for q in (o, p):
            top = q.deck[-3:]
            got = [c for c in top if F().basic_energy(c)]
            for c in got:
                q.deck.remove(c)
                q.hand.append(c)
            E().shuffle(q.deck)
            g.plog(q, "log.n.energyFound", {"n": len(got)})
    elif x == "benchHome":
        if p.bench:
            t = await g.pick_mon(p, "promote", p.bench, "prompt.q.n.homeWhich", {"c": atk.name}, "", lambda m: m.damage - len(m.energy) * 5)
            await F().shuffle_in(g, p, t)
    elif x == "reviveOwn" or x == "callBaby":
        if len(p.bench) < g.bench_max():
            if x == "reviveOwn":
                c = await g.pick_card(p, "search", [c for c in p.discard if E().is_basic(c)], "prompt.q.revive", {}, "", ai=lambda c: c.hp)
                if c:
                    p.discard.remove(c)
            else:
                c = await g.pick_card(p, "search", [c for c in p.deck if E().is_basic(c) and c.baby], "prompt.q.callFamily", {"c": atk.name}, "",
                                      ai=lambda c: c.hp)
                if c:
                    g.search_deck(p, c)
                else:
                    E().shuffle(p.deck)
            if c:
                p.bench.append(E().Mon(c, g.turn))
                g.plog(p, "log.bench", {"c": E().C(c)})
    elif x == "fishOut":
        for q in (o, p):
            n = 0
            for _ in range(3):
                c = await g.pick_card(q, "search", [c for c in q.discard if c.kind == "pokemon"], "prompt.q.n.fishOut", {"c": atk.name}, "",
                                      none=True, ai=lambda c: c.hp)
                if not c:
                    break
                q.discard.remove(c)
                q.deck.append(c)
                n += 1
            if n:
                E().shuffle(q.deck)
                g.plog(q, "log.n.fished", {"n": n})
    elif x == "washAway":
        hurt = [b for b in p.bench if b.damage]
        if hurt and await g.flip("attack", {"atk": atk.name}, [O("x.healAll"), O("nothing")]):
            t = await g.pick_mon(p, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "", lambda m: m.damage - 10 * len(m.energy))
            await g.heal(t, t.damage)
            await F().discard_all(g, p, t)
    elif x == "healBenches":
        for q in g.players:
            for b in q.bench:
                await heal_upto(g, b, 10)
    elif x == "bothPokeBack":
        for q in (o, p):
            c = await g.pick_card(q, "search", [c for c in q.discard if c.kind == "pokemon"], "prompt.q.fromDiscard", {}, "", none=True,
                                  ai=lambda c: c.hp)
            if c:
                q.discard.remove(c)
                q.hand.append(c)
                g.plog(q, "log.x.toHand", {"list": c.name})
    elif x == "evoSong":
        for q in (o, p):
            mons = [m for m in g.all_mons(q) if any(c.kind == "pokemon" and c.evolvesFrom == m.name for c in q.deck)]
            if mons:
                m = await g.pick_mon(q, "attachTo", mons, "prompt.q.n.evolveWhich", {"c": atk.name}, "", lambda m: m.hp_left)
                if await evolve_from_deck(g, q, m):
                    continue
            E().shuffle(q.deck)
    elif x == "dodge":
        a.effects.dodge = Obj(expires=g.turn + 1)
        g.log("log.n.dodge", {"m": a.name}, "status")
    elif x == "reflectShield":
        a.effects.reflect = Obj(n=fx.n, expires=g.turn + 1)
        g.log("log.n.dodge", {"m": a.name}, "status")
    elif x == "attachHandType":
        mons = [m for m in g.all_mons(p) if m.card.type == fx.type]
        if mons and any(F().basic_energy(c, fx.type) for c in p.hand):
            t = await g.pick_mon(p, "attachTo", mons, "prompt.q.attachTo", {}, "", lambda m: 3 if m is p.active else 0)
            for _ in range(fx.n):
                en = next((c for c in p.hand if F().basic_energy(c, fx.type)), None)
                if en is None:
                    break
                p.hand.remove(en)
                await F().attach_from(g, p, t, en)
    elif x == "healBenchByType":
        hurt = [b for b in p.bench if b.damage]
        if hurt:
            t = await g.pick_mon(p, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "", lambda m: m.damage)
            await heal_upto(g, t, 10 * units(a, fx.type))
    elif x == "miracleLeaf":
        n = len(d.energy) if alive(g, o, d) else 0
        if n and await F().flips(g, atk, n, O("statusChoice"), O("zero")) and alive(g, o, d):
            lst = ["asleep", "confused", "poisoned"]
            score = {"asleep": 3, "confused": 2, "poisoned": 1}
            i = await g.pick(p, "status", "prompt.gen.title", "prompt.q.status",
                             [Obj(id=s, label=("st." + s, {}), ai=score[s]) for s in lst], {"c": atk.name}, "")
            g.apply_status(d, i if i in lst else "asleep")
    elif x == "flip3Status" and alive(g, o, d):
        heads = await F().flips(g, atk, 3, O("heads"), O("zero"))
        if heads and alive(g, o, d):
            g.apply_status(d, ("asleep", "confused", "paralyzed")[heads - 1])
    elif x == "benchPerType":
        if o.bench:
            n = fx.n * units(a, fx.type)
            t = await g.pick_mon(p, "snipe", o.bench, "prompt.q.snipe", {"c": atk.name, "n": n}, "", lambda m: -m.hp_left)
            if n:
                await snipe(g, p, a, [t], n)
    elif x == "millUntilTails":
        heads = 0
        while heads < 20 and await g.flip("untilTails", {"atk": atk.name, "so": heads}, [O("x.mill1"), O("stop")]):
            heads += 1
        top = [o.deck.pop() for _ in range(min(heads, len(o.deck)))]
        o.discard += top
        if top:
            g.plog(o, "log.x.mill", {"n": len(top)})
    elif x == "destructiveFire":
        for _ in range(ctx.heads or 0):
            if not alive(g, o, d) or not await drop_one(g, p, o, d):
                break
    elif x == "strangeScent":
        for q in (p, o):
            if await g.flip("attack", {"atk": atk.name}, [O("x.heal30", {"P": E().PL(q)}), O("nothing")]):
                left = 30
                while left > 0:
                    hurt = [m for m in g.all_mons(q) if m.damage]
                    if not hurt:
                        break
                    t = await g.pick_mon(q, "helpingHand", hurt, "prompt.q.n.healWhich", {"c": atk.name}, "", lambda m: m.damage)
                    left -= await g.heal(t, 10)
    elif x == "flipsDraw":
        heads = await F().flips(g, atk, units(a, fx.type), O("draw", {"n": fx.n}), O("zero"))
        if heads:
            g.plog(p, "log.t.drewN", {"n": g.draw(p, fx.n * heads)})
    elif x == "healDef":
        if alive(g, o, d):
            await heal_upto(g, d, fx.n)
    elif x == "snipePerFlips":
        t = await g.pick_mon(p, "snipe", g.all_mons(o), "prompt.q.snipeAny", {"c": atk.name, "n": fx.n}, "", lambda m: -m.hp_left)
        heads = await F().flips(g, atk, units(a, fx.type), O("plus", {"n": fx.n}), O("zero"))
        if t and heads:
            await snipe(g, p, a, [t], fx.n * heads)
    elif x == "devolveBeam":
        evo = [m for q in g.players for m in g.all_mons(q) if evolved(m)]
        if evo:
            t = await g.pick_mon(p, "snipe", evo, "prompt.q.n.devolveWhich", {"c": atk.name}, "",
                                 lambda m: (1 if g.owner_of(m) is not p else -1) * (len(m.stack) * 10 + m.damage))
            q = g.owner_of(t)
            g.release_retreat_holds(q, t)
            c = t.stack.pop()
            q.hand.append(c)
            t.status = Obj()
            t.effects = Obj()
            g.log("log.n.devolved", {"m": t.name, "c": E().C(c)}, "status")
    elif x == "catPunch":
        if not ctx.heads and o.bench:
            t = await g.pick_mon(o, "whirlwind", o.bench, "prompt.q.n.takeHit", {"c": atk.name, "n": atk.base}, "", lambda m: m.hp_left)
            await snipe(g, p, a, [t], atk.base)
    elif x == "textureMagic":
        await F().post(g, p, o, a, d, Obj(atk, fx=Obj(x="convertRes")), ctx, dealt)
        await F().post(g, p, o, a, d, Obj(atk, fx=Obj(x="convertWeak")), ctx, dealt)
    elif x == "painSplit":
        if alive(g, o, d) and a.counters:
            await g.spread(a, [(d, 10 * a.counters)], counters=True)
            g.log("log.benchSnipe", {"n": 10 * a.counters, "list": d.name}, "dmg")
    elif x == "rod":
        t = await g.pick_mon(p, "snipe", g.all_mons(o), "prompt.q.n.rodWhich", {"c": atk.name}, "", lambda m: -m.hp_left)
        if t:
            for m in g.all_mons(o):
                m.effects.pop("rod", None)
            t.effects.rod = Obj(src="ability")
            g.log("log.n.rod", {"m": t.name}, "status")
    elif x == "rodBolt":
        for m in [m for q in g.players for m in g.all_mons(q) if m.effects.rod]:
            n = g.damage_calc(a, m, fx.n)[0]
            if n:
                await g.spread(a, [(m, n)])
                g.log("log.benchSnipe", {"n": n, "list": m.name}, "dmg")
    elif x == "meanLook":
        if alive(g, o, d):
            d.effects.noRetreat = Obj(holder=a.id)
            g.log("log.noRetreat", {"m": d.name}, "status")
    elif x == "retreatTrap":
        if alive(g, o, d):
            d.effects.retreatTrap = Obj(expires=g.turn + 1)
            g.log("log.n.retreatTrap", {"m": d.name}, "status")
    elif x == "lockOn":
        a.effects.luck = Obj(atk=fx.atk, expires=g.turn + 2)
        g.log("log.n.lockOn", {"m": a.name, "atk": fx.atk}, "status")
