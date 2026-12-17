"""Pokemon Powers of the Neo sets, Southern Islands and the Wizards promos (Phase 7c).

Same split as extra_powers.py: ACTIVE powers come from the action menu (actions() offers them
with an "ai" score, use() plays them); the passive ones are asked by the engine at the moment
they matter (on_play, on_attach, on_hit, final_damage, ...). ALWAYS lists the powers that work
even while their Pokemon is Asleep, Confused or Paralyzed.

The Unown "combo" powers (Find, Undo, Give, Help, Want, Join) need the Unown itself and three
other Unown on the Bench: COMBOS lists them.
"""
from .cards import Obj

TYPES = ("Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting")

ACTIVE = {"downpour", "fireRecharge", "playfulPunch", "glaringGaze", "gaze", "unownCombo", "reviveFriends",
          "reviveFossil", "observe", "electromagnetic", "energyConverter", "submerge", "bear", "yield",
          "spatialDistortion", "driveOff", "cunning", "quicken", "laugh", "prizeSearch", "tell",
          "specialDelivery", "solarPower"}
REPEATABLE = {"downpour", "electromagnetic"}
ALWAYS = {"bear", "yield", "quicken", "laugh", "prizeSearch", "tell", "unownCombo", "observe", "anger", "keep",
          "unownGuard", "zoom", "xxxxx", "perform", "chase", "pureBody", "legendaryBody"}
COMBOS = {
    "Unown [F]": ("findTrainer", ["Unown [I]", "Unown [N]", "Unown [D]"]),
    "Unown [U]": ("undo", ["Unown [N]", "Unown [D]", "Unown [O]"]),
    "Unown [G]": ("give", ["Unown [I]", "Unown [V]", "Unown [E]"]),
    "Unown [H]": ("help", ["Unown [E]", "Unown [L]", "Unown [P]"]),
    "Unown [W]": ("want", ["Unown [A]", "Unown [N]", "Unown [T]"]),
    "Unown [J]": ("join", ["Unown [O]", "Unown [I]", "Unown [N]"]),
}
GUARDS = {"Unown [D]": "Darkness", "Unown [M]": "Metal", "Unown [N]": "Colorless"}
POLI = ("Poliwag", "Poliwhirl", "Poliwrath", "Politoed")


def E():
    from . import engine
    return engine


def F():
    from . import extra_fx
    return extra_fx


def kind(m):
    return m.stack[-1].powerKind if m is not None else None


def on(g, m):
    return g is not None and m is not None and g.power_on(m, kind(m) in ALWAYS)


def C(c):
    return E().C(c)


def pw(m):
    return m.card.power.name


def unown(m):
    return "Unown" in m.name


def owner(g, m):
    return g.owner_of(m)


def every(g, k):
    """Every Pokemon in play with power kind k that works now."""
    return [m for q in g.players for m in g.all_mons(q) if kind(m) == k and on(g, m)]


def basic_energy(c, typ=None):
    return c.kind == "energy" and not c.special and (typ is None or c.energyType == typ)


async def flip(g, m, heads, tails=("coin.o.nothing", {})):
    return await g.flip("power", {"pw": pw(m)}, [heads, tails])


def auto(g, m):
    g.log("log.power.auto", {"m": m.name, "pw": pw(m)}, "status")


# ------------------------------------------------------------------ what a Pokemon is / has
def provides(m, e):
    """(type, units) an Energy card attached to m gives, after Wild Growth and Miraculous Wind."""
    g = E()._live[0]
    t, n = e.energyType, e.provides or 1
    if g is None:
        return t, n
    if e.special and wind_on(g):
        return "Colorless", 1
    if t == "Grass" and not e.special and m.card.type == "Grass":
        q = owner(g, m)
        if q and any(kind(x) == "wildGrowth" and on(g, x) for x in g.all_mons(q)):
            n = 2
    return t, n


def wind_on(g):
    return any(q.active is not None and kind(q.active) == "miraculousWind" and on(g, q.active) for q in g.players)


def specials_off(g):
    return g is not None and wind_on(g)


def attacks(g, m, own):
    """Prehistoric Memory (lower stages' attacks) and Mimic (the Defending Pokemon's attacks)."""
    out = list(own)
    seen = {a.name for a in out}
    if len(m.stack) > 1 and every(g, "prehistoricMemory"):
        for c in m.stack[:-1]:
            for a in c.attacks or []:
                if a.name not in seen:
                    seen.add(a.name)
                    out.append(a)
    if kind(m) == "mimicAll" and on(g, m):
        q = owner(g, m)
        d = g.opp(q).active if q else None
        if q and q.active is m and d is not None and kind(d) != "mimicAll":
            for a in d.card.attacks or []:
                if a.name not in seen:
                    seen.add(a.name)
                    out.append(Obj(a, copied=True))
    return out


def power_blocked(g, m):
    """Scare: the opponent's Baby Pokemon lose their powers."""
    if not m.card.baby:
        return False
    q = owner(g, m)
    o = g.opp(q) if q else None
    return bool(o and o.active is not None and kind(o.active) == "scare" and g.power_on(o.active))


def cant_attack(g, p, a):
    o = g.opp(p)
    return bool(a.card.baby and o.active is not None and kind(o.active) == "scare" and on(g, o.active))


def no_retreat(g, p, a):
    o = g.opp(p)
    return o.active is not None and kind(o.active) == "snorlaxGuard" and on(g, o.active) and not o.active.conditions()


def retreat_free(g, p, m):
    return unown(m) and any(kind(b) == "zoom" and on(g, b) for b in p.bench)


def status_blocked(g, m, s):
    if kind(m) == "crystalBody" and on(g, m) and g.attacking is not None and owner(g, g.attacking) is not owner(g, m):
        g.log("log.p.immune", {"m": m.name, "pw": pw(m)}, "status")
        return True
    return False


def keeps_energy(g, m):
    """Unown [K]: the opponent can't discard Energy from Unown."""
    q = owner(g, m) if g else None
    return bool(q and unown(m) and any(kind(x) == "keep" and on(g, x) for x in g.all_mons(q)))


def trainer_proof(g, m):
    """Legendary Body: the Active Pokemon isn't affected by the opponent's Trainer cards."""
    q = owner(g, m)
    return bool(q and q.active is m and kind(m) == "legendaryBody" and on(g, m))


def shielded(g, a, d):
    """Mew's Neutral Shield: nothing from an Evolved Pokemon's attack."""
    return a is not None and len(a.stack) > 1 and kind(d) == "neutralShield" and on(g, d)


def bench_veil(g, q, m):
    """Articuno's Aurora Veil: the Active Pokemon keeps attacks off the Bench."""
    return m in q.bench and q.active is not None and kind(q.active) == "auroraVeil" and on(g, q.active) and not q.active.conditions()


async def wake(g, m):
    """The asleep check at the end of a turn: Deep Sleep wants 2 heads."""
    n = 2 if every(g, "deepSleep") else 1
    for _ in range(n):
        if not await g.flip("asleep", {"m": m.name}, [("coin.o.wake", {}), ("coin.o.sleep", {})]):
            return False
    return True


# ------------------------------------------------------------------ damage
def adjust_base(g, a, d, atk, base):
    k = kind(a)
    if k == "finalBlow" and atk.name == "Megahorn" and a.hp_left <= 20 and on(g, a):
        base = 120
    if k == "hydroPower" and atk.name == "Floodlight" and on(g, a):
        base += 10 * max(0, g.extra_water(a, atk))
    return base


async def attack_bonus(g, p, a, atk, ctx):
    """Unown [A], [X] and [P] add to the Hidden Power attack of p's Unown."""
    if atk.name != "Hidden Power" or not unown(a):
        return
    plus = 0
    anger = next((m for m in g.all_mons(p) if kind(m) == "anger" and on(g, m)), None)
    if anger and anger.counters:
        plus += 10 * anger.counters
        auto(g, anger)
    x = next((m for m in g.all_mons(p) if kind(m) == "xxxxx" and on(g, m)), None)
    if x and p.flags.xxxxx != g.turn:
        p.flags.xxxxx = g.turn
        auto(g, x)
        heads = 0
        while heads < 20 and await g.flip("untilTails", {"atk": pw(x), "so": heads}, [("coin.o.plus", {"n": 10}), ("coin.o.stop", {})]):
            heads += 1
        plus += 10 * heads
    if kind(a) == "perform" and on(g, a) and a.effects.lastHit and a.effects.lastHit.dmg:
        plus += a.effects.lastHit.dmg
        auto(g, a)
    if plus:
        ctx.plus = (ctx.plus or 0) + plus


def final_damage(g, a, d, dmg, notes):
    if dmg <= 0:
        return dmg
    if kind(a) == "frogSong" and on(g, a) and g.attacking is a:
        q = owner(g, a)
        if q and g.opp(q).active is d:
            n = sum(1 for x in g.players for m in g.all_mons(x) if m.name in POLI)
            if n > 3:
                dmg += 40
    q = owner(g, d)
    if q is not None:
        atype = a.effects.shift.t if a.effects.shift else a.card.type
        for name, typ in GUARDS.items():
            mine = [m for m in g.all_mons(q) if m.name == name and kind(m) == "unownGuard"]
            if len(mine) == 1 and atype == typ and on(g, mine[0]):
                dmg = max(0, dmg - 30)
                notes.append("reduce")
    if dmg <= 40 and kind(d) == "hardShell" and on(g, d):
        dmg = min(dmg, 10)
        notes.append("reduce")
    return dmg


async def on_hit(g, p, o, a, d, dmg):
    """d (o's) took dmg from a (p's) attack."""
    k = kind(d)
    if k == "timeTravel" and d.damage >= d.max_hp and on(g, d) and d in g.all_mons(o):
        if await flip(g, d, ("coin.o.p.n.timeTravel", {})):
            o.deck += g.remove_from_play(o, d)
            E().shuffle(o.deck)
            g.log("log.p.n.timeTravel", {"m": d.name}, "status")
            return
    if k == "bolt" and d.damage < d.max_hp and on(g, d) and d in g.all_mons(o) and o.bench:
        if await flip(g, d, ("coin.o.shuffleIn", {"m": d.name})):
            o.deck += g.remove_from_play(o, d)
            E().shuffle(o.deck)
            g.plog(o, "log.shuffledIn", {"m": d.name})
            return
    if k == "fluffyWool" and o.active is d and on(g, d) and a in g.all_mons(p):
        if await flip(g, d, ("coin.o.status", {"s": E().ST("asleep")})):
            g.apply_status(a, "asleep")


# ------------------------------------------------------------------ other moments
async def on_play(g, p, m):
    """m was just played from p's hand (benched or evolved)."""
    k = kind(m)
    if not k or not on(g, m):
        return
    o = g.opp(p)
    name = pw(m)
    if k == "berserk":
        auto(g, m)
        q = o if await flip(g, m, ("coin.o.p.n.millOpp", {}), ("coin.o.p.n.millOwn", {})) else p
        top = [q.deck.pop() for _ in range(min(5, len(q.deck)))]
        q.discard += top
        g.plog(q, "log.x.mill", {"n": len(top)})
    elif k == "herbalScent":
        grass = [x for q in g.players for x in g.all_mons(q) if x.card.type == "Grass" and x.damage]
        mine = sum(x.damage for x in grass if owner(g, x) is p)
        if grass and await g.yes_no(p, "prompt.q.p.n.use", {"c": name}, "", 2 if mine * 2 > sum(x.damage for x in grass) else -1):
            if await flip(g, m, ("coin.o.x.healAll", {})):
                for x in grass:
                    await g.heal(x, x.damage)
    elif k == "fireBoost":
        if any(basic_energy(c, "Fire") for c in p.deck) and await g.yes_no(p, "prompt.q.p.n.use", {"c": name}, "", 2):
            if await flip(g, m, ("coin.o.x.searchEnergy", {})):
                for _ in range(4):
                    en = next((c for c in p.deck if basic_energy(c, "Fire")), None)
                    if en is None:
                        break
                    p.deck.remove(en)
                    m.energy.append(en)
                    g.plog(p, "log.energy", {"c": C(en), "m": m.name})
                E().shuffle(p.deck)
    elif k == "engage":
        auto(g, m)
        for q in (o, p):
            if await g.yes_no(q, "prompt.q.p.n.newHand", {"c": name, "n": 4}, "", 1 if len(q.hand) < 4 else -1):
                g.shuffle_hand_in(q)
                g.plog(q, "log.t.newHand", {"n": g.draw(q, 4)})
    elif k == "increase":
        if len(p.bench) < g.bench_max():
            c = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "pokemon" and "Unown" in c.name and E().is_basic(c)],
                                  "prompt.q.callFamily", {"c": name}, "", ai=lambda c: 1, none=True)
            if c:
                p.bench.append(E().Mon(g.search_deck(p, c), g.turn))
                g.plog(p, "log.bench", {"c": C(c)})
    elif k == "softboiled":
        if m.damage and await g.yes_no(p, "prompt.q.p.n.use", {"c": name}, "", 2):
            n = 80 if await flip(g, m, ("coin.o.heal", {"n": 80}), ("coin.o.heal", {"n": 40})) else 40
            await g.heal(m, n)
    elif k == "howl":
        fires = [x for x in g.all_mons(p) if x.card.type == "Fire"]
        if p.deck and await g.yes_no(p, "prompt.q.p.n.howl", {"c": name}, "", -1):
            top = [p.deck.pop() for _ in range(min(5, len(p.deck)))]
            for c in top:
                if basic_energy(c, "Fire") and fires:
                    t = await g.pick_mon(p, "attachTo", fires, "prompt.q.attachTo", {}, "", lambda x: 3 if x is p.active else 0)
                    t.energy.append(c)
                    g.plog(p, "log.energy", {"c": C(c), "m": t.name})
                else:
                    p.discard.append(c)
            p.flags.endTurn = True
            g.plog(p, "log.p.n.endTurn", {"pw": name})
    elif k == "surpriseBite":
        t = await g.pick_mon(p, "snipe", g.all_mons(o), "prompt.q.snipeAny", {"c": name, "n": 20}, "", lambda x: -x.hp_left)
        if t:
            await g.spread(m, [(t, 20)])
            g.log("log.benchSnipe", {"n": 20, "list": t.name}, "dmg")
    elif k == "gift":
        auto(g, m)
        for q in (o, p):
            tools = [c for c in q.deck if c.kind == "trainer" and c.tool]
            c = await g.pick_card(q, "search", tools, "prompt.q.searchTrainer", {}, "", none=True, ai=lambda c: 1)
            if c:
                q.hand.append(g.search_deck(q, c))
                g.plog(q, "log.t.got", {"c": name, "got": C(c)})
    elif k == "tagTeam":
        if m in p.bench and p.active:
            auto(g, m)
            await g.heal(p.active, 30)
            g.swap_active(p, m)
            g.plog(p, "log.t.switched", {"m": m.name})
    elif k == "vanish":
        others = [x for x in g.all_mons(p) if x is not m and unown(x)]
        if others and await g.yes_no(p, "prompt.q.p.n.use", {"c": name}, "", -1):
            if await flip(g, m, ("coin.o.x.recall", {})):
                t = await g.pick_mon(p, "promote", others, "prompt.q.x.recall", {"c": name}, "", lambda x: x.damage)
                cards = g.remove_from_play(p, t)
                top = t.stack[-1]
                p.hand.append(top)
                p.discard += [c for c in cards if c is not top]
                g.plog(p, "log.x.recall", {"m": t.name})
                if not p.active and p.bench:
                    await g.promote(p)
    if kind(m) is not None:
        await chain_reaction(g, p, m)


async def chain_reaction(g, p, evolved):
    """Eevee's Chain Reaction: when one of p's Pokemon evolves, Eevee may evolve too."""
    if len(evolved.stack) < 2:
        return
    for e in [x for x in g.all_mons(p) if x is not evolved and kind(x) == "chainReaction" and on(g, x)]:
        lst = [c for c in p.deck if c.kind == "pokemon" and c.evolvesFrom == e.name]
        if lst and await g.yes_no(p, "prompt.q.p.n.use", {"c": pw(e)}, "", 2):
            c = await g.pick_card(p, "search", lst, "prompt.q.searchPokemon", {}, "", ai=lambda c: c.hp)
            if c:
                await F().evolve_into(g, p, e, g.search_deck(p, c))


async def on_attach(g, p, m, card):
    """p attached `card` from the hand to m."""
    o = g.opp(p)
    if kind(m) == "pureBody" and card.energyType == "Water" and on(g, m):
        rest = [e for e in m.energy if e is not card]
        if rest:
            en = await g.choose_energy(p, m, rest, "prompt.q.discardWhichEnergy", "")
            m.energy.remove(en)
            p.discard.append(en)
            g.log("log.energyRemoved", {"m": m.name, "c": C(en)})
    amph = [x for x in g.all_mons(o) if kind(x) == "conductivity"]
    if len(amph) == 1 and on(g, amph[0]):
        await g.spread(amph[0], [(m, 10)])
        g.log("log.p.strikesBack", {"m": amph[0].name, "pw": pw(amph[0]), "a": m.name, "n": 10}, "dmg")
    if kind(m) == "energyEvolution" and on(g, m) and card.energyType in TYPES and m in g.all_mons(p):
        lst = [c for c in p.deck if c.kind == "pokemon" and c.evolvesFrom == m.name and c.type == card.energyType]
        if await flip(g, m, ("coin.o.evolve", {})) and lst:
            await F().evolve_into(g, p, m, g.search_deck(p, lst[0]))
    if kind(m) == "lightningBurst" and card.energyType == "Lightning" and on(g, m) and o.bench:
        auto(g, m)
        await F().gust(g, p, o, o)
    if m.damage >= m.max_hp:
        await g.handle_kos(p)


async def on_bench(g, p, m):
    """Hot Plate: 10 damage to a Basic put onto any Bench while Dark Magcargo is Active."""
    for q in g.players:
        x = q.active
        if x is not None and kind(x) == "hotPlate" and on(g, x):
            await g.spread(x, [(m, 10)])
            g.log("log.p.strikesBack", {"m": x.name, "pw": pw(x), "a": m.name, "n": 10}, "dmg")
            if m.damage >= m.max_hp:
                await g.handle_kos(p)
            return


async def on_retreat(g, p, old):
    """p's Active Pokemon `old` retreated: Magma Pool, Chase."""
    if kind(old) == "magmaPool" and on(g, old) and p.active is not None:
        en = next((e for e in old.energy if e.energyType == "Fire" and not e.special), None)
        if en:
            old.energy.remove(en)
            p.active.energy.append(en)
            g.log("log.energyMoved", {"a": old.name, "b": p.active.name, "t": {"$type": "Fire"}})
    o = g.opp(p)
    x = o.active
    if x is not None and kind(x) == "chase" and on(g, x):
        if await flip(g, x, ("coin.o.x.counter1", {})):
            n = g.damage_calc(x, old, 10)[0]
            if n:
                await g.hit(x, old, n)
                old.damage += n
                g.log("log.p.strikesBack", {"m": x.name, "pw": pw(x), "a": old.name, "n": n}, "dmg")


async def new_active(g):
    """Spikes: during a player's turn, a Pokemon of theirs that just became Active takes 10."""
    for q in g.players:
        m = q.active
        last = q.until.lastActive
        q.until.lastActive = m.id if m else None
        if m is None or last is None or last == m.id or g.current is not q:
            continue
        spikes = [x for x in g.all_mons(g.opp(q)) if kind(x) == "spikes" and on(g, x)]
        if spikes:
            await g.spread(spikes[0], [(m, 10)])
            g.log("log.p.strikesBack", {"m": spikes[0].name, "pw": pw(spikes[0]), "a": m.name, "n": 10}, "dmg")


async def trainer_played(g, p, card):
    """Slowking's Mind Games: the opponent may stop a Trainer card and put it on top of p's deck.
    True if the card does nothing."""
    o = g.opp(p)
    sk = next((x for x in g.all_mons(o) if kind(x) == "mindGames" and on(g, x)), None)
    if sk is None or card.stadium:
        return False
    if not await g.yes_no(o, "prompt.q.p.n.mindGames", {"c": pw(sk), "t": C(card)}, "", 2):
        return False
    if not await flip(g, sk, ("coin.o.p.n.stop", {})):
        return False
    if card in p.discard:
        p.discard.remove(card)
    p.deck.append(card)
    g.log("log.p.n.mindGames", {"m": sk.name, "c": C(card)}, "status")
    return True


def end_turn(g, p):
    """Energy Converter lasts until the end of the turn; Legendary Body drops Trainer cards."""
    for q in g.players:
        x = q.active
        if x is not None and x.tools and kind(x) == "legendaryBody" and on(g, x):
            q.discard += [t.card for t in x.tools]
            x.tools = []
            g.log("log.n.toolsOff", {"m": x.name})
    for q in g.players:
        for m in g.all_mons(q):
            for e in m.energy:
                if e.origType:
                    e.energyType = e.origType
                    e.origType = None


# ------------------------------------------------------------------ powers used from the menu
def combo_ready(g, p, m):
    need = COMBOS.get(m.name)
    if not need or m not in p.bench:
        return None
    names = {b.name for b in p.bench}
    return need[0] if all(n in names for n in need[1]) else None


def actions(g, p, o, m, k, used, P):
    mons = g.all_mons(p)
    a = p.active
    if k == "downpour":
        if any(basic_energy(c, "Water") for c in p.hand):
            P({"ai": -1})
    elif k == "fireRecharge":
        if not used and any(basic_energy(c, "Fire") for c in p.discard) and any(x.card.type == "Fire" for x in mons):
            P({"ai": 40})
    elif k == "playfulPunch":
        if not used and o.active and a is not m:
            P({"ai": 35 if o.active.hp_left <= 20 else -1})
    elif k == "glaringGaze":
        if not used and o.hand:
            P({"ai": 30})
    elif k == "gaze":
        if not used and any(b.card.powerKind for b in o.bench):
            P({"ai": -1})
    elif k == "unownCombo":
        what = combo_ready(g, p, m)
        if not used and what:
            ok = {"findTrainer": bool(p.deck), "undo": bool(a and p.bench and a.damage and a.hp_left <= 30), "give": True,
                  "help": len(p.hand) <= 2, "want": any(c.kind == "trainer" for c in p.discard), "join": bool(p.deck)}[what]
            P({"ai": 40 if ok else -1})
    elif k in ("reviveFriends", "reviveFossil"):
        if not used and len(p.bench) < g.bench_max():
            P({"ai": 35})
    elif k == "observe":
        if not used and o.deck:
            P({"ai": -1})
    elif k == "electromagnetic":
        line = [x for x in mons if x.name in ("Magnemite", "Magneton", "Dark Magneton")]
        if len(line) > 1 and any(x.energy for x in line):
            P({"ai": -1})
    elif k == "energyConverter":
        if not used and any(basic_energy(e) for x in mons for e in x.energy):
            P({"ai": -1})
    elif k == "submerge":
        if not used and not m.effects.shift:
            P({"ai": -1})
    elif k == "bear":
        if not used and m.hp_left > 10 and any(x is not m and unown(x) and x.damage for x in mons):
            P({"ai": 30 if a and unown(a) and a.damage and a is not m and m.hp_left > 20 else -1})
    elif k == "yield":
        if not used and any(unown(x) for x in mons):
            P({"ai": 35})
    elif k == "spatialDistortion":
        if not used and any(c.kind == "trainer" and c.stadium for c in p.discard):
            P({"ai": -1})
    elif k == "driveOff":
        if not used and p.active is m and o.bench:
            P({"ai": 30})
    elif k == "cunning":
        if not used and o.deck:
            P({"ai": -1})
    elif k == "quicken":
        if not used and p.flags.quicken != g.turn and any(unown(x) for x in mons):
            P({"ai": 40 if a and unown(a) else -1})
    elif k in ("laugh", "prizeSearch", "tell"):
        if not used:
            P({"ai": -1})
    elif k == "specialDelivery":
        if not used and p.deck:
            P({"ai": 30})
    elif k == "solarPower":
        if not used and ((a and a.conditions()) or (o.active and o.active.conditions())):
            P({"ai": 40 if a and a.conditions() else -1})


async def use(g, p, act):
    o, m, k = g.opp(p), act.target, act.pkind
    name = pw(m)
    mons = g.all_mons(p)
    if k in REPEATABLE:
        p.flags.powers[m.id] = False
    if k == "downpour":
        en = await g.pick_card(p, "discard", [c for c in p.hand if basic_energy(c, "Water")], "prompt.q.discardEnergy",
                               {"c": name, "k": 1, "n": 1}, "", unique=False)
        if en:
            p.discard.append(g.take_from_hand(p, en))
            g.plog(p, "log.p.n.discarded", {"c": C(en)})
    elif k == "fireRecharge":
        if await flip(g, m, ("coin.o.x.attachHand", {})):
            en = next((c for c in reversed(p.discard) if basic_energy(c, "Fire")), None)
            t = await g.pick_mon(p, "attachTo", [x for x in mons if x.card.type == "Fire"], "prompt.q.attachTo", {}, "",
                                 lambda x: 3 if x is p.active else 0)
            if en and t:
                p.discard.remove(en)
                await F().attach_from(g, p, t, en)
    elif k == "playfulPunch":
        if await flip(g, m, ("coin.o.plus", {"n": 20})):
            d = o.active
            n = g.damage_calc(m, d, 20)[0]
            await g.hit(m, d, n)
            d.damage += n
            g.log("log.damage", {"m": d.name, "n": n, "notes": []}, "dmg")
        p.flags.endTurn = True
        g.plog(p, "log.p.n.endTurn", {"pw": name})
    elif k == "glaringGaze":
        if await flip(g, m, ("coin.o.x.handTrainerToDeck", {})):
            g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in o.hand) or "-", "c": name})
            tr = await g.pick_card(p, "discard", [c for c in o.hand if c.kind == "trainer"], "prompt.q.n.pickTrainer", {}, "", unique=False)
            if tr:
                o.hand.remove(tr)
                o.deck.append(tr)
                E().shuffle(o.deck)
                g.log("log.n.toDeck", {"c": C(tr), "P": E().PL(o)})
    elif k == "gaze":
        t = await g.pick_mon(p, "snipe", [b for b in o.bench if b.card.powerKind], "prompt.q.p.n.gaze", {"c": name}, "", lambda x: 1)
        if t:
            t.effects.noPower = Obj(expires=g.turn)
            g.log("log.noPower", {"m": t.name}, "status")
    elif k == "unownCombo":
        await combo(g, p, o, m, combo_ready(g, p, m), name)
    elif k in ("reviveFriends", "reviveFossil"):
        if await flip(g, m, ("coin.o.search", {})):
            if k == "reviveFriends":
                lst = [c for c in p.deck if c.kind == "pokemon" and c.name == m.name]
            else:
                lst = [c for c in p.deck if c.kind == "pokemon" and c.evolvesFrom == "Mysterious Fossil"]
            c = await g.pick_card(p, "search", lst, "prompt.q.callFamily", {"c": name}, "", ai=lambda c: c.hp)
            if c and len(p.bench) < g.bench_max():
                p.bench.append(E().Mon(g.search_deck(p, c), g.turn))
                g.plog(p, "log.bench", {"c": C(c)})
            else:
                E().shuffle(p.deck)
    elif k == "observe":
        g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in reversed(o.deck[-5:])) or "-", "c": name})
    elif k == "electromagnetic":
        line = [x for x in mons if x.name in ("Magnemite", "Magneton", "Dark Magneton")]
        src = await g.pick_mon(p, "chargeFrom", [x for x in line if x.energy], "prompt.q.moveFrom", {"c": name}, "", lambda x: -len(x.energy))
        dst = await g.pick_mon(p, "chargeTo", [x for x in line if x is not src], "prompt.q.moveTo", {"c": name}, "",
                               lambda x: 3 if x is p.active else 0)
        if src and dst:
            en = await g.choose_energy(p, src, src.energy, "prompt.q.removeWhichEnergy", "")
            src.energy.remove(en)
            dst.energy.append(en)
            g.log("log.energyMoved", {"a": src.name, "b": dst.name, "t": {"$type": en.energyType}})
    elif k == "energyConverter":
        pool = [(x, e) for x in mons for e in x.energy if basic_energy(e)]
        lst = [e for _, e in pool]
        en = await g.pick_card(p, "discardEnergy", lst, "prompt.q.p.n.convertWhich", {"c": name}, "", unique=False) or lst[0]
        holder = next(x for x, e in pool if e is en)
        t = await g.pick(p, "type", "prompt.gen.title", "prompt.q.n.pickType", [Obj(id=x, label=("opt.x.type", {"t": {"$type": x}}), ai=0)
                                                                              for x in TYPES], {"c": name}, "")
        t = t if t in TYPES else en.energyType
        en.origType = en.origType or en.energyType
        en.energyType = t
        g.log("log.p.n.converted", {"m": holder.name, "t": {"$type": t}}, "status")
    elif k == "submerge":
        m.effects.shift = Obj(t="Water", expires=g.turn)
        g.log("log.p.shift", {"m": m.name, "t": {"$type": "Water"}}, "status")
    elif k == "bear":
        src = await g.pick_mon(p, "chargeFrom", [x for x in mons if x is not m and unown(x) and x.damage], "prompt.q.p.fromCounter", {"c": name}, "",
                               lambda x: (2 if x is p.active else 0) - x.hp_left / 10)
        if src and m.hp_left > 10:
            src.damage -= 10
            m.damage += 10
            g.log("log.p.moveCounter", {"a": src.name, "b": m.name})
    elif k == "yield":
        if await flip(g, m, ("coin.o.x.searchEnergy", {})):
            t = await g.pick_mon(p, "attachTo", [x for x in mons if unown(x)], "prompt.q.attachTo", {}, "", lambda x: 3 if x is p.active else 0)
            en = next((c for c in p.deck if basic_energy(c, "Psychic")), None)
            if t and en:
                await F().attach_from(g, p, t, g.search_deck(p, en))
            else:
                E().shuffle(p.deck)
    elif k == "spatialDistortion":
        if await flip(g, m, ("coin.o.p.n.stadium", {})):
            c = await g.pick_card(p, "search", [c for c in p.discard if c.kind == "trainer" and c.stadium], "prompt.q.fromDiscard", {}, "")
            if c:
                if g.stadium:
                    g.players[g.stadium.owner].discard.append(g.stadium.card)
                    g.log("log.stadiumOff", {"c": C(g.stadium.card)})
                g.stadium = Obj(card=g.pull_from_discard(p, c), owner=p.idx)
                g.plog(p, "log.t.stadium", {"c": C(c)})
                await E().XT.on_stadium(g, p)
    elif k == "driveOff":
        await F().gust(g, p, o, o)
    elif k == "cunning":
        if await flip(g, m, ("coin.o.peekTop", {})) and o.deck:
            g.plog(p, "log.t.sawHand", {"list": o.deck[-1].name, "c": name})
            top = o.deck[-1]
            good = top.kind == "trainer" or (top.kind == "pokemon" and top.stage)
            if await g.yes_no(p, "prompt.q.p.n.shuffleOpp", {"c": name}, "", 2 if good else -1):
                E().shuffle(o.deck)
                g.plog(o, "log.x.shuffleDeck")
    elif k == "quicken":
        p.flags.quicken = g.turn
        if await flip(g, m, ("coin.o.shield", {})):
            for x in mons:
                if unown(x):
                    x.effects.shield = Obj(kind="all", expires=g.turn + 1)
            g.log("log.p.n.quicken", {"P": E().PL(p)}, "status")
    elif k == "laugh":
        if await flip(g, m, ("coin.o.x.shuffleBoth", {})):
            for q in g.players:
                E().shuffle(q.deck)
                g.plog(q, "log.x.shuffleDeck")
    elif k == "prizeSearch":
        if p.prizes:
            opts = [Obj(id=str(i), back=True) for i in range(len(p.prizes))]
            i = await g.ask(p, dict(kind="prize", title="prompt.prize.title", text="prompt.q.p.n.prize", options=opts))
            try:
                j = min(int(i), len(p.prizes) - 1)
            except (TypeError, ValueError):
                j = 0
            g.plog(p, "log.t.sawHand", {"list": p.prizes[j].name if p.idx == 0 else "?", "c": name})
    elif k == "tell":
        if await flip(g, m, ("coin.o.x.tell", {})):
            g.plog(p, "log.t.sawHand", {"list": ", ".join(c.name for c in o.hand) or "-", "c": name})
            g.plog(o, "log.t.sawHand", {"list": ", ".join(c.name for c in p.hand) or "-", "c": name})
    elif k == "specialDelivery":
        g.plog(p, "log.t.drewN", {"n": g.draw(p, 1)})
        c = await g.pick_card(p, "discard", list(p.hand), "prompt.q.p.n.toTop", {"c": name}, "", unique=False,
                              ai=lambda c: 2 if c.kind == "energy" and len(p.hand) > 3 else 0)
        if c:
            p.deck.append(g.take_from_hand(p, c))
            g.plog(p, "log.p.n.onTop")
    elif k == "solarPower":
        for x in (p.active, o.active):
            if x and x.conditions():
                x.status = Obj()
                g.log("log.cured", {"m": x.name}, "heal")


async def combo(g, p, o, m, what, name):
    if what == "findTrainer":
        tr = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "trainer"], "prompt.q.searchTrainer", {}, "", none=True)
        if tr:
            p.hand.append(g.search_deck(p, tr))
            g.plog(p, "log.t.got", {"c": name, "got": C(tr)})
        else:
            E().shuffle(p.deck)
    elif what == "join":
        c = await g.pick_card(p, "search", [c for c in p.deck if c.kind == "pokemon"], "prompt.q.searchPokemon", {}, "", ai=lambda c: c.hp)
        if c:
            p.hand.append(g.search_deck(p, c))
            g.plog(p, "log.t.got", {"c": name, "got": C(c)})
    elif what == "undo":
        a = p.active
        if a and p.bench:
            F().to_hand(g, p, a)
            g.plog(p, "log.x.recall", {"m": a.name})
            await g.promote(p)
    elif what == "give":
        if await flip(g, m, ("coin.o.x.searchEnergy", {})):
            en = await g.pick_card(p, "search", [c for c in p.deck if basic_energy(c)], "prompt.q.searchEnergy", {}, "", ai=lambda c: 1)
            t = await g.pick_mon(p, "attachTo", g.all_mons(p), "prompt.q.attachTo", {}, "", lambda x: 3 if x is p.active else 0)
            if en and t:
                await F().attach_from(g, p, t, g.search_deck(p, en))
            else:
                E().shuffle(p.deck)
    elif what == "help":
        n = len(p.hand)
        g.shuffle_hand_in(p)
        g.plog(p, "log.t.newHand", {"n": g.draw(p, n)})
    elif what == "want":
        if await flip(g, m, ("coin.o.x.searchTrainer", {})):
            tr = await g.pick_card(p, "search", [c for c in p.discard if c.kind == "trainer"], "prompt.q.fromDiscard", {}, "")
            if tr:
                p.discard.remove(tr)
                p.hand.append(tr)
                g.plog(p, "log.x.toHand", {"list": tr.name})
