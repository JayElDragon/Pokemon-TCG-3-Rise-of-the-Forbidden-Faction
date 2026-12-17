"""How strong are Malinda's decks? Each candidate deck (on "hard") plays the game's toughest
duellists (each on their own setting), both seats, and the win rates are printed. Celeste, the
island Champion, plays the same list as a yardstick: Malinda must beat her numbers.

    python tools/malinda_bench.py [games per opponent]
"""
import asyncio
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.chdir(GAME)
sys.path.insert(0, GAME)

import tcg_decks  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.engine import Game  # noqa: E402

OPPONENTS = (list(tcg_decks.GRAND_MASTERS) + [tcg_decks.CHAMPION, tcg_decks.CUP_CHAMPION]
             + list(tcg_decks.NEO_GRANDMASTERS) + [l for _m, l in tcg_decks.NEO_CLUBS.values()]
             + ["Sarah", "Cam"])


def candidates():
    out = {"Celeste (yardstick)": tcg_decks.NPC_DECKS[tcg_decks.CHAMPION]}
    for name in ("Malinda", "Malinda (Dome)", "Malinda (Teacher)"):
        if name in tcg_decks.NPC_DECKS:
            out[name] = tcg_decks.NPC_DECKS[name]
    if "--try" in sys.argv:          # the decks being tried out instead
        out = dict(TRY)
    return out


# decks being tried out for the teacher (python tools/malinda_bench.py 20 --try)
_HAY = {"Hitmonchan": 4, "Electabuzz": 4, "Scyther": 3, "Rocket's Hitmonchan": 1}
TRY = {
    # what Malinda's story deck may become with her four stolen Pokemon-ex
    "Malinda + ex": ("hard", dict(_HAY, **{
        "Computer Search": 2, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 3, "Energy Removal": 4,
        "Super Energy Removal": 2, "PlusPower": 4, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 9})),
    "F1 max forbidden": ("hard", dict(_HAY, **{
        "Computer Search": 4, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 4, "PlusPower": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    "F2 max forbidden ex": ("hard", dict(_HAY, **{
        "Computer Search": 4, "Professor Oak": 2, "Bill": 2, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 4, "PlusPower": 2, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    "F3 ex, Malinda base": ("hard", dict(_HAY, **{
        "Computer Search": 3, "Professor Oak": 2, "Bill": 3, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 3, "PlusPower": 3, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    "H1 legends + ex": ("hard", {
        "Zapdos": 2, "Mewtwo": 2, "Electabuzz": 4, "Hitmonchan": 3, "Scyther": 2, "Rocket's Zapdos": 1,
        "Computer Search": 2, "Professor Oak": 2, "Bill": 3, "Gust of Wind": 3, "Energy Removal": 3,
        "Super Energy Removal": 2, "PlusPower": 3, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Lightning Energy": 11, "Fighting Energy": 6, "Psychic Energy": 3}),
    "H4 oak 3": ("hard", dict(_HAY, **{
        "Computer Search": 3, "Professor Oak": 3, "Bill": 2, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 3, "PlusPower": 3, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    "H5 two rocket chan": ("hard", dict(_HAY, **{"Scyther": 2, "Rocket's Hitmonchan": 2,
        "Computer Search": 3, "Professor Oak": 2, "Bill": 3, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 3, "PlusPower": 3, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    "H6 scoop up": ("hard", dict(_HAY, **{
        "Computer Search": 3, "Professor Oak": 2, "Bill": 3, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 3, "PlusPower": 1, "Super Scoop Up": 2, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    "H7 lass": ("hard", dict(_HAY, **{
        "Computer Search": 3, "Professor Oak": 2, "Bill": 2, "Lass": 1, "Gust of Wind": 4, "Energy Removal": 4,
        "Super Energy Removal": 3, "PlusPower": 3, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 8})),
    # past four copies of her forbidden cards ("I still build forbidden decks")
    "J1 six removal": ("hard", dict(_HAY, **{
        "Computer Search": 4, "Professor Oak": 2, "Bill": 1, "Gust of Wind": 5, "Energy Removal": 6,
        "Super Energy Removal": 5, "PlusPower": 2, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 8, "Lightning Energy": 7})),
    "J2 six ER": ("hard", dict(_HAY, **{
        "Computer Search": 4, "Professor Oak": 2, "Bill": 2, "Gust of Wind": 4, "Energy Removal": 6,
        "Super Energy Removal": 4, "PlusPower": 1, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 10, "Lightning Energy": 7})),
    "J3 four oak": ("hard", dict(_HAY, **{
        "Computer Search": 4, "Professor Oak": 4, "Bill": 1, "Gust of Wind": 4, "Energy Removal": 5,
        "Super Energy Removal": 4, "PlusPower": 2, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 9, "Lightning Energy": 7})),
    "J4 eight removal": ("hard", dict(_HAY, **{
        "Computer Search": 4, "Professor Oak": 2, "Gust of Wind": 4, "Energy Removal": 8,
        "Super Energy Removal": 6, "Pokémon-ex": 4,
        "Double Colorless Energy": 4, "Fighting Energy": 9, "Lightning Energy": 7})),
}

TRY_OLD = {
    "A haymaker": ("hard", {
        "Hitmonchan": 4, "Electabuzz": 4, "Scyther": 3, "Rocket's Hitmonchan": 1,
        "Computer Search": 2, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 3, "Energy Removal": 4,
        "Super Energy Removal": 2, "PlusPower": 4, "Item Finder": 1, "Switch": 1, "Imposter Oak's Revenge": 1,
        "Double Colorless Energy": 4, "Fighting Energy": 11, "Lightning Energy": 9}),
    "B dark haymaker": ("hard", {
        "Sneasel": 4, "Hitmonchan": 3, "Electabuzz": 3, "Scyther": 2, "Rocket's Hitmonchan": 1, "Murkrow": 2,
        "Computer Search": 2, "Professor Oak": 2, "Professor Elm": 2, "Bill": 2, "Gust of Wind": 3,
        "Energy Removal": 3, "Super Energy Removal": 2, "PlusPower": 3, "Focus Band": 2, "Imposter Oak's Revenge": 1,
        "Double Colorless Energy": 4, "Darkness Energy": 4, "Fighting Energy": 8, "Lightning Energy": 7}),
    "C legends": ("hard", {
        "Zapdos": 2, "Mewtwo": 2, "Electabuzz": 4, "Hitmonchan": 3, "Scyther": 2, "Rocket's Zapdos": 1,
        "Computer Search": 2, "Professor Oak": 2, "Bill": 4, "Gust of Wind": 3, "Energy Removal": 3,
        "Super Energy Removal": 2, "PlusPower": 4, "Switch": 1,
        "Double Colorless Energy": 4, "Lightning Energy": 12, "Fighting Energy": 6, "Psychic Energy": 3}),
}


async def play(d0, d1, diff0, diff1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController(diff0, think_ms=0), AIController(diff1, think_ms=0)])
    await asyncio.wait_for(g.run(), 90)
    return -1 if g.winner == "draw" or g.winner is None else g.winner.idx


def _one(job):
    label, deck, opp, i, seed = job
    odiff, odeck = tcg_decks.NPC_DECKS[opp]
    try:
        if i % 2 == 0:
            return label, opp, asyncio.run(play(deck, odeck, "hard", odiff, seed)) == 0, None
        return label, opp, asyncio.run(play(odeck, deck, odiff, "hard", seed)) == 1, None
    except Exception as e:      # a rules error must not hide the rest
        return label, opp, False, "%s %s" % (type(e).__name__, e)


def bench(n):
    import multiprocessing
    t = time.time()
    cands = candidates()
    for label, (_d, deck) in cands.items():
        assert sum(deck.values()) == 60, (label, sum(deck.values()))
    jobs = [(label, deck, opp, i, (zlib_crc(label, opp, i)))
            for label, (_d, deck) in cands.items() for opp in OPPONENTS if opp != label for i in range(n)]
    res = {}
    with multiprocessing.Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for label, opp, won, err in pool.imap_unordered(_one, jobs, chunksize=2):
            if err:
                print("   error", label, "vs", opp, err)
            res.setdefault(label, {}).setdefault(opp, 0)
            res[label][opp] += won
    for label in cands:
        per = res.get(label, {})
        wins, games = sum(per.values()), n * len(per)
        worst = sorted((w, o) for o, w in per.items())
        print("%-20s %3d/%-3d = %3d%%   hardest: %s" % (label, wins, games, 100 * wins // max(1, games),
                                                     ", ".join("%s %d/%d" % (o, w, n) for w, o in worst[:4])),
              flush=True)
    print("%.0fs" % (time.time() - t))


def zlib_crc(*parts):
    """A seed that is the same on every run (hash() of a str is not)."""
    import zlib
    return zlib.crc32(repr(parts).encode()) & 0xffffff


if __name__ == "__main__":
    bench(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 6)
