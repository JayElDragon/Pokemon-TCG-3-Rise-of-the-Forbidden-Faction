"""Trainer cards of Neo Genesis, Discovery, Revelation, Destiny, Southern Islands and the promos
(tools/effects_neo.py TRAINERS gives each one its "trainer" kind; extra_trainers delegates the
kinds in HANDLERS here, the same way extra_fx delegates to extra_fx_neo).

Pokemon Tools ("tool": true in the card data) stay attached until they are used: one Tool per
Pokemon. Stadiums are played by the engine's own Stadium code; their effects are the hooks below
(hp_bonus, retreat_extra, final_damage, stadium_actions, snapshot/settle for Ecogym and
Pokemon Tower).

Simplified on purpose: Radio Tower only shows the top 2 cards (nothing in the duel can use that
knowledge), Ecogym and Pokemon Tower watch what one action (a Trainer, a Power, an attack, a
Stadium) moves between the discard pile and the hand; Fossil Egg's Pokemon is a Basic Pokemon
only while it is on the Bench as the first card of its stack.
"""
import random

from .cards import Obj

NEVER = 1 << 30
TOOLS = {"focusBand", "goldBerry", "miracleBerry", "berry", "balloonBerry", "expAll", "counterClaws", "pokemonEx"}
HANDLERS = TOOLS | {
    "magnifier", "arcadeGame", "energyCharge", "mary", "pokeGear", "superEnergyRetrieval", "timeCapsule",
    "billsTeleporter", "cardFlipGame", "newPokedex", "professorElm", "superScoopUp", "doubleGust", "mooMooMilk",
    "pokemonMarch", "superRod", "fossilEgg", "hyperDevolution", "ruinWall", "energyArk", "breederFields", "oldRod",
    "impostorInvention", "thoughtWave", "energyAmplifier", "personalityTest", "evilDeeds", "healPowder",
    "mailFromBill", "computerError"}
ATTACHED = TOOLS | {"magnifier"}
STADIUMS = {"ecogym", "sproutTower", "healingField", "rocketsHideout", "brokenGround", "radioTower", "energyStadium",
            "luckyStadium", "pokemonTower"}
USABLE = {"healingField", "radioTower", "energyStadium", "luckyStadium"}


def E():
    from . import engine
    return engine


def XT():
    from . import extra_trainers
    return extra_trainers


def C(c):
    return E().C(c)


def poke(x):
    return x.kind == "pokemon"


def basic(x):
    return x.kind == "pokemon" and x.stage == 0


def basic_energy(x):
    return x.kind == "energy" and not x.special


def evolution(x):
    return x.kind == "pokemon" and (x.stage or 0) > 0


def has_tool(m):
    return any(t.card.tool for t in m.tools)


def O(key, params=None):
    return ("coin.o." + key, params or {})


def others(p, c):
    return [x for x in p.hand if x is not c]


def evolves_into(card, m):
    """card is a later Stage that matches m (its next Stage, or the Stage 2 after that)."""
    if not poke(card) or not card.evolvesFrom:
        return False
    return card.evolvesFrom == m.name or XT().stage2_of(card, m.name)


async def coins(g, c, n, heads_key="tx.n.heads"):
    h = 0
    for _ in range(n):
        if await g.flip("trainer", {"c": C(c)}, [O(heads_key), O("nothing")]):
            h += 1
    return h


# ------------------------------------------------------------------ hooks the engine calls
def hp_bonus(g, m):
    """Rocket's Hideout: +20 HP for every Pokemon with Dark in its name. Pokemon-ex: +20 HP."""
    ex = 20 * m.tool_count("pokemonEx")
    return ex + (20 if g is not None and g.stadium_is("rocketsHideout") and "Dark" in m.card.name else 0)


def retreat_extra(g, m):
    """Broken Ground Gym: a Baby or Basic Pokemon costs one more to retreat."""
    return 1 if g.stadium_is("brokenGround") and len(m.stack) == 1 and poke(m.stack[0]) and m.stack[0].stage == 0 else 0


def retreat_free(m):
    return m.tool_count("balloonBerry") > 0


def on_retreat(g, p, m):
    """Balloon Berry goes instead of the Energy."""
    if m.tool_count("balloonBerry"):
        XT().drop_tools(p, m, "balloonBerry")
        g.plog(p, "log.tx.n.balloon", {"m": m.name})


def no_res(a):
    return a.tool_count("magnifier") > 0


def final_damage(g, a, d, dmg, notes):
    """Sprout Tower: Colorless Pokemon do 30 less, after Weakness and Resistance."""
    if dmg > 0 and g.stadium_is("sproutTower") and a.card.type == "Colorless":
        dmg = max(0, dmg - 30)
        notes.append("reduce")
    if 10 <= dmg <= 50 and a.tool_count("pokemonEx"):      # Pokemon-ex: after every other modifier
        dmg += 10
    return dmg


async def start_turn(g):
    """The Berries, at the start of each turn."""
    for q in g.players:
        for m in g.all_mons(q):
            for t in list(m.tools):
                k = t.card.tkind
                if k in ("goldBerry", "berry"):
                    n = 40 if k == "goldBerry" else 20
                    if m.damage >= n:
                        m.damage -= n
                        await g._hook("on_tool_used", q, m, t.card, n)
                        XT().drop_tools(q, m, k)
                        g.plog(q, "log.tx.n.berry", {"c": C(t.card), "m": m.name, "n": n})
                elif k == "miracleBerry" and m.conditions():
                    m.status = Obj()
                    await g._hook("on_tool_used", q, m, t.card, 0)
                    XT().drop_tools(q, m, k)
                    g.plog(q, "log.tx.n.miracle", {"c": C(t.card), "m": m.name})


async def after_hit(g, p, o, a, d, dmg):
    """Focus Band, EXP.ALL and Counterattack Claws, once an attack of p damaged o's Pokemon d."""
    if dmg <= 0 or d not in g.all_mons(o):
        return
    if d.damage >= d.max_hp and d.tool_count("focusBand"):
        if await g.flip("trainer", {"c": C(d.tools[0].card)}, [O("tx.n.focus", {"m": d.name}), O("nothing")]):
            d.damage = d.max_hp - 10
            g.log("log.n.endured", {"m": d.name}, "status")
        XT().drop_tools(o, d, "focusBand")
    if d.damage >= d.max_hp and d is o.active:
        holders = [m for m in g.all_mons(o) if m is not d and m.tool_count("expAll")]
        ens = [e for e in d.energy if basic_energy(e)]
        if holders and ens and await g.yes_no(o, "prompt.q.tx.n.expAll", {"m": d.name}, "", 2):
            h = await g.pick_mon(o, "attach", holders, "prompt.q.tx.n.expAllTo", {}, "", lambda x: len(x.energy))
            en = await g.choose_energy(o, d, ens, "prompt.q.tx.n.expAllEnergy", "")
            if en is None or en not in d.energy:
                en = ens[0]
            d.energy.remove(en)
            h.energy.append(en)
            XT().drop_tools(o, h, "expAll")
            g.plog(o, "log.tx.n.expAll", {"m": h.name, "e": C(en)})
    if d is o.active and d.tool_count("counterClaws") and a in g.all_mons(p):
        card = next(t.card for t in d.tools if t.card.tkind == "counterClaws")
        if await g.flip("trainer", {"c": C(card)}, [O("tx.n.claws", {"m": a.name}), O("nothing")]):
            await g.hit(d, a, 20)
            a.damage += 20
            g.log("log.tx.n.claws", {"m": a.name, "c": C(card)}, "dmg")
        XT().drop_tools(o, d, "counterClaws")


def stadium_actions(g, p, S):
    s = g.stadium.card.stadium
    if s not in USABLE or g.used_stadium(p):
        return
    if s == "healingField":
        if p.active and p.active.damage:
            S(s, {"m": p.active.name}, {"ai": 30})
    elif s == "radioTower":
        if p.deck:
            S(s, {}, {"ai": -1})
    elif s == "energyStadium":
        if any(basic_energy(x) for x in p.discard):
            S(s, {}, {"ai": 35})
    elif s == "luckyStadium":
        if p.deck:
            S(s, {}, {"ai": 35})


async def use_stadium(g, p, act):
    s = g.stadium.card
    k = act.stadium
    if k == "healingField":
        if await g.flip("stadium", {"c": C(s)}, [O("tx.n.heal20"), O("nothing")]):
            await g.heal(p.active, 20)
    elif k == "radioTower":
        top = p.deck[-2:][::-1]
        if p.idx == 0:
            g.plog(p, "log.tx.n.radio", {"list": ", ".join(x.name for x in top), "c": C(s)})
        else:
            g.plog(p, "log.tx.n.radioHidden", {"c": C(s)})
    elif k == "energyStadium":
        if await g.flip("stadium", {"c": C(s)}, [O("tx.n.energyBack"), O("nothing")]):
            en = await g.pick_card(p, "search", [x for x in p.discard if basic_energy(x)], "prompt.q.tx.n.energyBack", {}, "")
            if en:
                p.discard.remove(en)
                p.hand.append(en)
                g.plog(p, "log.tx.n.energyBack", {"e": C(en), "c": C(s)})
    elif k == "luckyStadium":
        if await g.flip("stadium", {"c": C(s)}, [O("tx.n.draw1"), O("nothing")]):
            g.plog(p, "log.t.drewN", {"n": g.draw(p, 1)})


def snapshot(g):
    """What an action may move, for Ecogym and Pokemon Tower."""
    if not g.stadium or g.stadium.card.stadium not in ("ecogym", "pokemonTower"):
        return None
    en = []
    for q in g.players:
        for m in g.all_mons(q):
            for e in m.energy:
                if e.energyType != "Colorless":
                    en.append((q, m, e))
    return Obj(kind=g.stadium.card.stadium, energy=en, discard=[{id(c) for c in q.discard} for q in g.players])


def settle(g, p, snap):
    if not snap or not g.stadium or g.stadium.card.stadium != snap.kind:
        return
    if snap.kind == "ecogym":
        for q, m, e in snap.energy:
            if q is p or m not in g.all_mons(q) or any(x is e for x in m.energy):
                continue
            k = next((i for i, x in enumerate(q.discard) if x is e), None)
            if k is not None:
                q.hand.append(q.discard.pop(k))
                g.plog(q, "log.tx.n.ecogym", {"e": C(e), "c": C(g.stadium.card)})
    else:
        for q in g.players:
            back = [c for c in q.hand if id(c) in snap.discard[q.idx]]
            for c in back:
                q.hand.remove(c)
                q.discard.append(c)
                g.plog(q, "log.tx.n.tower", {"c": C(c), "s": C(g.stadium.card)})


# ------------------------------------------------------------------ offering the cards
def actions(g, p, o, c, T, once):
    tk = c.tkind
    rest = others(p, c)
    mons = g.all_mons(p)
    room = len(p.bench) < g.bench_max()
    a = p.active

    def X(ai, extra=None, key="x", params=None):
        e = {"ai": ai}
        e.update(extra or {})
        if once(tk + str(e.get("target").id if e.get("target") else "")):
            T(key, params or {}, e)

    def on(m, ai):
        X(ai, {"target": m}, "xOn", {"m": m.name})

    if tk in TOOLS:
        for m in mons:
            if has_tool(m) or XT().as_doll(m):
                continue
            act = m is a
            if tk == "focusBand":
                ai = 30 if act else 8
            elif tk == "goldBerry":
                ai = 25 if act else 6
            elif tk == "berry":
                ai = 20 if act else 5
            elif tk == "miracleBerry":
                ai = 15 if act else 4
            elif tk == "balloonBerry":
                ai = 15 if act and g.retreat_cost(p, m) >= 2 else 4
            elif tk == "expAll":
                ai = 12 if not act and a and any(basic_energy(e) for e in a.energy) else 2
            else:
                ai = 25 if act else 6
            on(m, ai)
    elif tk == "magnifier":
        for m in mons:
            if m.tool_count("magnifier"):
                continue
            res = bool(o.active and m is a and o.active.card.resistance == m.card.type)
            on(m, 30 if res else 2)
    elif tk == "arcadeGame":
        if len(p.deck) >= 3:
            X(6)
    elif tk == "energyCharge":
        if any(x.kind == "energy" for x in p.discard):
            X(15 if len(p.deck) < 20 else 4)
    elif tk == "mary":
        if p.deck:
            X(30 if len(p.deck) > 8 else 3)
    elif tk == "pokeGear":
        if p.deck:
            X(12 if len(p.deck) > 7 else 3)
    elif tk == "superEnergyRetrieval":
        if len(rest) >= 2 and any(basic_energy(x) for x in p.discard):
            X(40 if not any(x.kind == "energy" for x in rest) else 8)
    elif tk == "timeCapsule":
        if any(poke(x) or basic_energy(x) for x in p.discard + o.discard):
            X(10 if len(p.deck) < 15 and any(poke(x) or basic_energy(x) for x in p.discard) else 2)
    elif tk == "billsTeleporter":
        if p.deck:
            X(30 if len(p.deck) > 10 else 3)
    elif tk == "cardFlipGame":
        if o.prizes:
            X(15)
    elif tk == "newPokedex":
        if len(p.deck) > 1:
            X(8)
    elif tk == "professorElm":
        if p.deck:
            X(60 if len(rest) <= 2 and len(p.deck) > 12 else 6)
    elif tk == "superScoopUp":
        if p.bench or len(mons) > 1:
            hurt = any(m.damage and m.hp_left <= 30 and (m is not a or p.bench) for m in mons)
            X(20 if hurt else 2)
    elif tk == "doubleGust":
        if o.bench:
            X(25 if any(b.hp_left <= 30 for b in o.bench) else 4)
    elif tk == "mooMooMilk":
        for m in mons:
            if m.damage:
                on(m, 25 if m.damage >= 40 else 4)
    elif tk == "pokemonMarch":
        if room and any(basic(x) for x in p.deck):
            X(6)
    elif tk == "superRod":
        if any(poke(x) for x in p.discard):
            X(12)
    elif tk == "fossilEgg":
        if room and any(poke(x) and x.evolvesFrom == "Mysterious Fossil" for x in p.deck + rest):
            X(30)
    elif tk == "hyperDevolution":
        for m in mons:
            if len(m.stack) > 1 and poke(m.stack[0]):
                bad = m.conditions() and m.stack[-2].hp - m.damage > 0
                on(m, 15 if bad and m is a else 2)
    elif tk == "ruinWall":
        if room and any(poke(x) and "Unown" in x.name for x in p.deck):
            X(30)
    elif tk == "energyArk":
        if any(basic_energy(x) for x in p.deck):
            X(25 if not any(x.kind == "energy" for x in rest) else 6)
    elif tk == "breederFields":
        if any(not m.card.baby and any(evolves_into(x, m) for x in p.deck) for m in mons):
            X(25)
    elif tk == "oldRod":
        if any(poke(x) or x.kind == "trainer" for x in p.discard if x is not c):
            X(8)
    elif tk == "impostorInvention":
        if o.prizes:
            X(3)
    elif tk == "thoughtWave":
        if o.active and o.active.energy:
            X(20 if len(o.active.energy) >= 2 else 3)
    elif tk == "energyAmplifier":
        if any(x.kind == "energy" for x in rest) and any(basic_energy(x) for x in p.deck):
            X(10)
    elif tk == "personalityTest":
        if any(evolution(x) for x in rest):
            X(12)
    elif tk == "evilDeeds":
        if o.hand:
            X(12)
    elif tk == "healPowder":
        if a and (a.conditions() or a.damage):
            X(30 if a.conditions() else 8 if a.damage >= 20 else 2)
    elif tk == "mailFromBill":
        if len(p.hand) < 5 and len(rest) < 4 and p.deck:
            X(40 if len(rest) <= 2 else 10)
    elif tk == "computerError":
        stuck = not (a and any(E().can_pay(a.pay_types, x.cost) for x in g.attacks_of(a)))
        X(15 if stuck and len(rest) <= 2 and len(p.deck) > 15 else 3)


# ------------------------------------------------------------------ playing them
async def search_basic_to_bench(g, q, test, text, c):
    if len(q.bench) >= g.bench_max():
        return None
    b = await g.pick_card(q, "search", [x for x in q.deck if test(x)], text, {"c": C(c)}, "", ai=lambda x: x.hp)
    if b:
        q.bench.append(E().Mon(g.search_deck(q, b), g.turn))
        g.plog(q, "log.bench", {"c": C(b)})
    return b


async def from_discard(g, p, c, test, text):
    got = await g.pick_card(p, "search", [x for x in p.discard if x is not c and test(x)], text, {"c": C(c)}, "",
                            ai=lambda x: (x.stage or 0) + (x.hp or 0) / 100)
    if got:
        p.discard.remove(got)
        p.hand.append(got)
        g.plog(p, "log.t.got", {"c": C(c), "got": C(got)})
    return got


async def energy_from_deck(g, p, c, n):
    got = 0
    for _ in range(n):
        en = await g.pick_card(p, "search", [x for x in p.deck if basic_energy(x)], "prompt.q.searchEnergy", {"c": C(c)}, "",
                               ai=lambda x: sum(1 for m in g.all_mons(p) if m.card.type == x.energyType))
        if not en:
            break
        p.hand.append(g.search_deck(p, en))
        got += 1
    E().shuffle(p.deck)
    return got


async def play(g, p, o, c, act, L):
    tk = act.tkind
    m = act.target
    shuffle = E().shuffle
    if tk in ATTACHED:
        await g._hook("on_attach", p, m, c)
        m.tools.append(Obj(card=g.pull_from_discard(p, c), expires=g.turn if tk == "magnifier" else NEVER))
        L("attach", {"m": m.name})
    elif tk == "arcadeGame":
        shuffle(p.deck)
        top = p.deck[-3:]
        names = [x.name for x in top]
        g.log("log.tx.n.reveal", {"P": E().PL(p), "list": ", ".join(names)})
        same = {n for n in names if names.count(n) >= 2}
        got = [x for x in top if x.name in same]
        for x in got:
            p.deck.remove(x)
            p.hand.append(x)
        shuffle(p.deck)
        L("gotN", {"n": len(got)})
    elif tk == "energyCharge":
        if not await g.flip("trainer", {"c": C(c)}, [O("tx.n.energyCharge"), O("nothing")]):
            L("nothing")
            return
        n = 0
        for _ in range(2):
            en = await g.pick_card(p, "search", [x for x in p.discard if x.kind == "energy"], "prompt.q.tx.n.toDeckEnergy", {}, "", none=True, ai=lambda x: 2)
            if not en:
                break
            p.discard.remove(en)
            p.deck.append(en)
            n += 1
        shuffle(p.deck)
        g.plog(p, "log.tx.garbage", {"n": n})
    elif tk == "mary":
        L("drew", {"n": g.draw(p, 2)})
        await XT().discard_from_hand(g, p, 2, c, "prompt.q.tx.toDeck", to_deck=True)
    elif tk == "pokeGear":
        top = p.deck[-7:]
        tr = await g.pick_card(p, "search", [x for x in top if x.kind == "trainer"], "prompt.q.searchTrainer", {}, "", none=True, ai=lambda x: 2)
        if tr:
            p.deck.remove(tr)
            p.hand.append(tr)
            L("got", {"got": C(tr)})
        else:
            L("played")
        shuffle(p.deck)
        p.until.noTrainers = g.turn
    elif tk == "superEnergyRetrieval":
        await XT().discard_from_hand(g, p, 2, c)
        n = 0
        for _ in range(4):
            en = await g.pick_card(p, "search", [x for x in p.discard if basic_energy(x)], "prompt.q.tx.n.energyBack", {}, "")
            if not en:
                break
            p.discard.remove(en)
            p.hand.append(en)
            n += 1
        L("retrievedN", {"n": n})
    elif tk == "timeCapsule":
        for q in (o, p):
            pool = [x for x in q.discard if (poke(x) or basic_energy(x)) and x is not c]
            if not pool or not await g.yes_no(q, "prompt.q.tx.n.capsule", {"c": C(c)}, "", 2 if len(q.deck) < 25 else -1):
                continue
            n = 0
            for _ in range(5):
                x = await g.pick_card(q, "search", [y for y in q.discard if (poke(y) or basic_energy(y)) and y is not c],
                                      "prompt.q.tx.n.capsulePick", {"k": n + 1}, "", none=True, ai=lambda y: 3 if poke(y) else 2)
                if not x:
                    break
                q.discard.remove(x)
                q.deck.append(x)
                n += 1
            shuffle(q.deck)
            g.plog(q, "log.tx.garbage", {"n": n})
        p.until.noTrainers = g.turn
    elif tk == "billsTeleporter":
        if await g.flip("trainer", {"c": C(c)}, [O("tx.n.draw4"), O("nothing")]):
            L("drew", {"n": g.draw(p, 4)})
        else:
            L("nothing")
    elif tk == "cardFlipGame":
        i = await g.ask(p, dict(kind="prize", title="prompt.gen.title", text="prompt.q.tx.n.cardFlip",
                                options=[Obj(id=str(k), back=True) for k in range(len(o.prizes))]))
        try:
            k = min(int(i), len(o.prizes) - 1)
        except (TypeError, ValueError):
            k = 0
        card = o.prizes[k]
        kinds = ("pokemon", "trainer", "energy")
        remembered = card.kind if card.faceUp else None
        opts = [Obj(id=x, label=("opt.tx." + x, {}), ai=2 if x == remembered else None) for x in kinds]
        guess = await g.pick(p, "quiz", "prompt.gen.title", "prompt.q.tx.quiz2", opts, {"c": C(c)}, "")
        card.faceUp = True
        g.log("log.tx.n.prizeUp", {"c": C(card)})
        if guess == card.kind:
            L("drew", {"n": g.draw(p, 2)})
        else:
            g.plog(p, "log.tx.n.wrong")
    elif tk == "newPokedex":
        shuffle(p.deck)
        await g.play_trainer(p, Obj(card=c, tkind="pokedex"))
    elif tk == "professorElm":
        g.shuffle_hand_in(p)
        g.plog(p, "log.t.newHand", {"n": g.draw(p, 7)})
        p.until.noTrainers = g.turn
    elif tk == "superScoopUp":
        if not await g.flip("trainer", {"c": C(c)}, [O("tx.n.scoop"), O("nothing")]):
            L("nothing")
            return
        pool = [x for x in g.all_mons(p) if x is not p.active or p.bench]
        x = await g.pick_mon(p, "recall", pool, "prompt.q.tx.n.scoop", {}, "",
                             lambda y: (y.damage - y.hp_left) / 10 + (5 if y.damage and y.hp_left <= 30 else 0))
        if x:
            p.hand += g.remove_from_play(p, x)
            g.plog(p, "log.x.recall", {"m": x.name})
            if not p.active and p.bench:
                await g.promote(p)
    elif tk == "doubleGust":
        if p.bench:
            b = await g.pick_mon(o, "gust", p.bench, "prompt.q.tx.n.gustYours", {"c": C(c)}, "", lambda y: -y.hp_left - 10 * len(y.energy))
            g.swap_active(p, b)
            g.plog(p, "log.t.switched", {"m": p.active.name})
        if o.bench:
            b = await g.pick_mon(p, "gust", o.bench, "prompt.q.tx.n.gustTheirs", {"c": C(c)}, "", lambda y: -y.hp_left)
            g.swap_active(o, b)
            g.plog(o, "log.t.switched", {"m": o.active.name})
    elif tk == "mooMooMilk":
        h = await coins(g, c, 2, "tx.n.heal20")
        n = await g.heal(m, 20 * h) if h else 0
        L("heal", {"m": m.name, "n": n})
    elif tk == "pokemonMarch":
        for q in (o, p):
            if len(q.bench) < g.bench_max() and any(basic(x) for x in q.deck):
                if await g.yes_no(q, "prompt.q.tx.n.march", {"c": C(c)}, "", 2):
                    await search_basic_to_bench(g, q, basic, "prompt.q.tx.n.marchPick", c)
        for q in (o, p):
            shuffle(q.deck)
    elif tk == "superRod":
        if await g.flip("trainer", {"c": C(c)}, [O("tx.n.evolution"), O("tx.n.basic")]):
            got = await from_discard(g, p, c, evolution, "prompt.q.fromDiscard")
        else:
            got = await from_discard(g, p, c, basic, "prompt.q.fromDiscard")
        if not got:
            L("nothing")
    elif tk == "fossilEgg":
        if not await g.flip("trainer", {"c": C(c)}, [O("tx.n.fossil"), O("nothing")]):
            L("nothing")
            return
        pool = [x for x in p.deck + p.hand if poke(x) and x.evolvesFrom == "Mysterious Fossil"]
        x = await g.pick_card(p, "search", pool, "prompt.q.tx.n.fossil", {}, "", ai=lambda y: y.hp)
        if x:
            if any(y is x for y in p.hand):
                g.take_from_hand(p, x)
            else:
                g.search_deck(p, x)
            p.bench.append(E().Mon(x, g.turn))
            g.plog(p, "log.bench", {"c": C(x)})
        shuffle(p.deck)
    elif tk == "hyperDevolution":
        top = m.stack.pop()
        p.hand.append(top)
        m.status = Obj()
        m.effects = Obj(noEvolve=Obj(on=True, expires=g.turn))
        g.plog(p, "log.tx.n.devolved", {"m": m.name, "c": C(top)})
    elif tk == "ruinWall":
        await search_basic_to_bench(g, p, lambda x: poke(x) and "Unown" in x.name, "prompt.q.tx.n.unown", c)
        shuffle(p.deck)
    elif tk == "energyArk":
        h = await coins(g, c, 2, "tx.n.energy1")
        n = await energy_from_deck(g, p, c, h) if h else 0
        L("energiesN", {"n": n})
    elif tk == "breederFields":
        pool = [x for x in g.all_mons(p) if not x.card.baby and any(evolves_into(y, x) for y in p.deck)]
        chosen = []
        for k in range(2):
            left = [x for x in pool if x not in chosen]
            if not left or (k and not await g.yes_no(p, "prompt.q.tx.n.breedMore", {}, "", 2)):
                break
            chosen.append(await g.pick_mon(p, "target", left, "prompt.q.tx.n.breed", {}, "", lambda y: 2 if y is p.active else 1))
        n = 0
        for x in chosen:
            if await g.flip("trainer", {"c": C(c)}, [O("tx.n.breed", {"m": x.name}), O("nothing")]):
                ev = await g.pick_card(p, "search", [y for y in p.deck if evolves_into(y, x)], "prompt.q.tx.n.breedPick",
                                       {"m": x.name}, "", ai=lambda y: y.hp)
                if ev:
                    p.hand.append(g.search_deck(p, ev))
                    n += 1
        shuffle(p.deck)
        L("gotN", {"n": n})
    elif tk == "oldRod":
        a = await g.flip("trainer", {"c": C(c)}, [O("tx.n.rodBoth"), O("tx.n.rodTails")])
        b = await g.flip("trainer", {"c": C(c)}, [O("tx.n.rodBoth"), O("tx.n.rodTails")])
        got = None
        if a and b:
            got = await from_discard(g, p, c, poke, "prompt.q.fromDiscard")
        elif not a and not b:
            got = await from_discard(g, p, c, lambda x: x.kind == "trainer", "prompt.q.fromDiscard")
        if not got:
            L("nothing")
    elif tk == "impostorInvention":
        if p.idx == 0:
            g.plog(p, "log.tx.n.prizes", {"list": ", ".join(x.name for x in o.prizes)})
        if await g.yes_no(p, "prompt.q.tx.n.invention", {"c": C(c)}, "", -1):
            n = len(o.prizes)
            o.deck += o.prizes
            shuffle(o.deck)
            o.prizes = [o.deck.pop() for _ in range(min(n, len(o.deck)))]
            g.plog(o, "log.tx.n.newPrizes", {"n": len(o.prizes)})
        else:
            L("played")
    elif tk == "thoughtWave":
        h = 0
        while await g.flip("trainer", {"c": C(c)}, [O("tx.n.energyHand"), O("nothing")]):
            h += 1
        d = o.active
        k = min(h, len(d.energy)) if d else 0
        if k:
            back = d.energy[-k:]
            del d.energy[-k:]
            o.hand += back
        g.plog(o, "log.tx.flow", {"n": k})
        p.flags.endTurn = True
        g.plog(p, "log.tx.turnEnds")
    elif tk == "energyAmplifier":
        en = await g.pick_card(p, "discard", [x for x in others(p, c) if x.kind == "energy"], "prompt.q.tx.n.amplifier", {}, "",
                               ai=lambda x: 1 if x.special else 2)
        if en:
            p.hand.remove(en)
            p.deck.append(en)
            shuffle(p.deck)
            g.plog(p, "log.tx.shuffledCard", {"c": C(en)})
        if await g.flip("trainer", {"c": C(c)}, [O("tx.n.energy3"), O("nothing")]):
            L("energiesN", {"n": await energy_from_deck(g, p, c, 3)})
        else:
            L("nothing")
    elif tk == "personalityTest":
        card = await g.pick_card(p, "discard", [x for x in others(p, c) if evolution(x)], "prompt.q.tx.n.personality", {}, "",
                                 ai=lambda x: random.random())
        if not card:
            return
        kinds = ("light", "dark", "neither")
        truth = "light" if "Light" in card.name else "dark" if "Dark" in card.name else "neither"
        opts = [Obj(id=x, label=("opt.tx.n." + x, {}), ai=random.random()) for x in kinds]
        guess = await g.pick(o, "quiz", "prompt.gen.title", "prompt.q.tx.n.personalityGuess", opts, {"c": C(c)}, "")
        g.log("log.tx.quizShow", {"c": C(card)})
        w = o if guess == truth else p
        g.plog(w, "log.tx.quizWin", {"n": g.draw(w, 3)})
    elif tk == "evilDeeds":
        g.plog(p, "log.t.sawHand", {"list": ", ".join(x.name for x in o.hand) or "-", "c": C(c)})
        x = await g.pick_card(p, "search", list(o.hand), "prompt.q.tx.n.evilDeeds", {}, "",
                              ai=lambda y: 3 if y.kind == "trainer" else 2 if evolution(y) else 1)
        if x:
            o.hand.remove(x)
            o.deck.append(x)
            shuffle(o.deck)
            g.plog(o, "log.tx.shuffledCard", {"c": C(x)})
        n = await g.pick_number(o, "draw", min(2, len(o.deck)), "prompt.q.tx.n.drawUpTo", {"n": 2}, "")
        g.plog(o, "log.t.drewN", {"n": g.draw(o, n)})
    elif tk == "healPowder":
        if not await g.flip("trainer", {"c": C(c)}, [O("tx.n.powder"), O("nothing")]):
            L("nothing")
            return
        a = p.active
        a.status = Obj()
        n = await g.heal(a, 20)
        L("heal", {"m": a.name, "n": n})
    elif tk == "mailFromBill":
        L("drew", {"n": g.draw(p, max(0, 4 - len(p.hand)))})
    elif tk == "computerError":
        for q in (p, o):
            n = await g.pick_number(q, "draw", min(5, len(q.deck)), "prompt.q.tx.n.drawUpTo", {"n": 5}, "",
                                    ai=lambda k: k if len(q.deck) > 15 else -k)
            g.plog(q, "log.t.drewN", {"n": g.draw(q, n)})
        p.flags.endTurn = True
        g.plog(p, "log.tx.turnEnds")
