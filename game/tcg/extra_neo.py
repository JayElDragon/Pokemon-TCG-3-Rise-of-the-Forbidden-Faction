"""Rules the Neo sets (and Southern Islands and the Wizards promos) add to the classic duel.

- Darkness and Metal: two more Pokemon and Energy types. Neo has no Weakness or Resistance
  to them, so they only matter for attack costs and for the two special Energy cards below.
- Darkness Energy: its Pokemon's attacks do 10 more to the Defending Pokemon (after Weakness and
  Resistance); at the end of every turn it puts 1 damage counter on a Pokemon that isn't
  Darkness and hasn't "Dark" in its name.
- Metal Energy: damage done to its Pokemon is 10 less (after Weakness and Resistance); a
  Pokemon that isn't Metal does 10 less damage with it (before Weakness and Resistance).
- Recycle Energy: back to its owner's hand when it goes from play to the discard pile.
- Miracle Energy: only for Shining and Light Pokemon; any type, 2 Energy; discarded at the end
  of its owner's turn.
- Baby Pokemon: when one is the Defending Pokemon, the attacker flips a coin before attacking;
  tails ends the turn without the attack. The Basic it grows into can evolve from it.

Each special Energy counts per card (two Darkness Energy: 20 more).
"""
TYPES = ("Grass", "Fire", "Water", "Lightning", "Psychic", "Fighting", "Darkness", "Metal")
ANY = "|".join(TYPES)


def E():
    from . import engine
    return engine


def count(m, special):
    """Special Energy cards of a kind on m (none while Miraculous Wind blows)."""
    if m is None:
        return 0
    from . import extra_powers_neo
    if extra_powers_neo.specials_off(E()._live[0]):
        return 0
    return sum(1 for e in m.energy if e.special == special)


def is_dark(m):
    c = m.card
    return c.type == "Darkness" or c.name.startswith("Dark ")


def shining_or_light(m):
    return m.card.name.startswith(("Shining ", "Light "))


def is_baby(m):
    return bool(m is not None and m.card.baby)


# ---------------------------------------------------------------- damage
def before_wr(g, a, d, base):
    """Metal Energy on a Pokemon that isn't Metal: 10 less per card, before Weakness and Resistance.
    Also the attacks that weaken the attacker (Charm) or shield the defender (Snivel) before W/R."""
    n = count(a, "metal")
    if n and base > 0 and a.card.type != "Metal":
        base = max(0, base - 10 * n)
    if base > 0 and a.effects.weaken:
        base = max(0, base - a.effects.weaken.n)
    if base > 0 and d.effects.reduceBefore:
        base = max(0, base - d.effects.reduceBefore.n)
    return base


def after_wr(g, a, d, dmg, notes):
    """Darkness Energy on the attacker (against the Defending Pokemon), Metal Energy on the defender."""
    if dmg <= 0:
        return dmg
    n = count(a, "darkness")
    if n and g.attacking is a and any(q.active is d for q in g.players if q.active is not a):
        dmg += 10 * n
    n = count(d, "metal")
    if n:
        dmg = max(0, dmg - 10 * n)
        notes.append("reduce")
    if dmg > 0 and d.effects.vuln:
        dmg += d.effects.vuln.n
    gd = d.effects.guard
    if dmg > 0 and gd and ((gd.hi and dmg <= gd.hi) or (gd.lo and dmg >= gd.lo)):
        dmg = 0
        notes.append("shield")
    return dmg


# ---------------------------------------------------------------- lasting attack effects
def status_guard(m):
    return bool(m.effects.statusGuard)


def bench_shield(g, q, m):
    """Ice Pillar / Protective Flame: q's Active Pokemon protects q's Bench."""
    return m in q.bench and q.active is not None and bool(q.active.effects.benchShield)


async def retreat_trap(g, p, m):
    await g.hit(None, m, 10)
    m.damage += 10
    g.log("log.n.retreatHit", {"m": m.name}, "dmg")
    await g.handle_kos(g.opp(p))


# ---------------------------------------------------------------- energy
def can_attach(m, card):
    return card.special != "miracle" or shining_or_light(m)


def on_attach(g, p, m, card):
    if card.special == "recycle":
        card.inPlay = True
    if m.effects.energyTrap:
        g.apply_status(m, "poisoned")


def recycle(g):
    """Recycle Energy that went from play to a discard pile goes back to its owner's hand."""
    for q in g.players:
        for c in q.hand + q.deck + q.prizes:
            if c.inPlay:
                c.inPlay = False
        back = [c for c in q.discard if c.special == "recycle" and c.inPlay]
        for c in back:
            c.inPlay = False
            q.discard.remove(c)
            q.hand.append(c)
            g.plog(q, "log.n.recycle", {"c": E().C(c)})


async def end_turn(g, p):
    """The end of p's turn: Miracle Energy leaves, Darkness Energy hurts."""
    for m in g.all_mons(p):
        gone = [e for e in m.energy if e.special == "miracle"]
        if gone:
            m.energy = [e for e in m.energy if e.special != "miracle"]
            p.discard += gone
            g.log("log.n.miracleOff", {"m": m.name}, "status")
    for q in g.players:
        for m in g.all_mons(q):
            n = count(m, "darkness")
            if n and not is_dark(m):
                await g.hit(None, m, 10 * n)
                m.damage += 10 * n
                g.log("log.n.darkness", {"m": m.name, "n": 10 * n}, "dmg")
    for q in g.players:
        for m in g.all_mons(q):
            nr = m.effects.noRetreat
            if nr and nr.holder is not None and not (g.opp(q).active and g.opp(q).active.id == nr.holder):
                m.effects.pop("noRetreat", None)
            if m.effects.char and not await g.flip("char", {"m": m.name}, [("coin.o.nothing", {}), ("coin.o.n.charBurns", {})]):
                await g.hit(None, m, 20)
                m.damage += 20
                g.log("log.n.charHit", {"m": m.name}, "dmg")
    recycle(g)


# ---------------------------------------------------------------- Baby Pokemon
def baby_evolves(m, card):
    """`card` (a Basic) can evolve from the Baby Pokemon m."""
    return is_baby(m) and len(m.stack) == 1 and card.name in (m.card.evolvesTo or [])


async def baby_blocks(g, p, a, d):
    """True if the attack doesn't happen: the Defending Pokemon is a Baby and the coin is tails."""
    if not is_baby(d):
        return False
    if await g.flip("baby", {"m": d.name}, [("coin.o.attackGoes", {}), ("coin.o.n.babyStops", {})]):
        return False
    g.log("log.n.baby", {"m": d.name, "a": a.name}, "status")
    return True
