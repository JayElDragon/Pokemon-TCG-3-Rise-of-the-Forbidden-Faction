"""The Pokemon-ex card (tcg/cards.py EX_CARD): +20 HP, +10 damage on a 10-50 hit, still evolves,
one more Prize card when Knocked Out, the -ex name in the duel menus, and the collection count
following the story's ex_cards flag. Then CPU games with four ex cards in a deck, to catch errors.

    python tools/ex_card_test.py
"""
import asyncio
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((640, 576))

import tcg_decks  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.cards import CARDS, EX_CARD, Obj, card_id  # noqa: E402
from tcg.engine import Game, Mon  # noqa: E402

ERRORS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        ERRORS.append(msg)


def with_ex(m):
    m.tools.append(Obj(card=CARDS[EX_CARD], expires=1 << 30))
    return m


def rules():
    ex = CARDS[EX_CARD]
    check(ex.name == "Pokémon-ex" and ex.tool and ex.tkind == "pokemonEx", "the card exists as a Pokemon Tool")
    check(card_id("Pokémon-ex") == EX_CARD, "decklists can name it")
    check(os.path.exists(ex.img), "it has a picture")
    check(tcg_decks.copy_limit(ex) == 4, "4 per deck")

    g = Game([tcg_decks.STARTERS["fire"][1], tcg_decks.STARTERS["water"][1]],
             [AIController("standard", think_ms=0), AIController("standard", think_ms=0)])
    char = Mon(CARDS[card_id("Charmander")], 0)
    squ = Mon(CARDS[card_id("Squirtle")], 0)
    hp = char.max_hp
    with_ex(char)
    check(char.max_hp == hp + 20, "+20 HP (%d -> %d)" % (hp, char.max_hp))
    p, o = g.players
    p.active, o.active = char, squ
    base = g.final_damage(char, squ, 30)[0]
    plain = Mon(CARDS[card_id("Charmander")], 0)
    p.active = plain
    without = g.final_damage(plain, squ, 30)[0]
    check(base == without + 10, "+10 on a 10-50 hit (%d vs %d)" % (base, without))
    p.active = char
    big = g.final_damage(char, squ, 60)[0]
    p.active = plain
    big0 = g.final_damage(plain, squ, 60)[0]
    check(big == big0, "no bonus above 50 (%d vs %d)" % (big, big0))
    check(char.name == "Charmander", "the engine keeps the plain name, so Charmeleon can evolve it")
    import duel
    check(duel.mon_name(char) == "Charmander-ex" and duel.mon_name(plain) == "Charmander", "menus say Charmander-ex")

    # a Knocked Out Pokemon-ex gives 2 prizes
    async def ko():
        p.active = with_ex(Mon(CARDS[card_id("Charmander")], 0))
        o.active = Mon(CARDS[card_id("Squirtle")], 0)
        p.bench = [Mon(CARDS[card_id("Vulpix")], 0)]
        o.bench = [Mon(CARDS[card_id("Squirtle")], 0)]
        p.prizes = [CARDS[card_id("Fire Energy")]] * 6
        o.prizes = [CARDS[card_id("Water Energy")]] * 6
        p.active.damage = p.active.max_hp
        g.current = o
        await g.handle_kos(o)
        return len(o.prizes)
    left = asyncio.run(ko())
    check(left == 4, "Knocked Out: the opponent took 2 prizes (%d left)" % left)


def collection():
    import player
    pd = player.PlayerData()
    pd.event_flags["ex_cards"] = 4
    player.sync_ex_cards(pd)
    check(pd.card_pool.get(EX_CARD) == 4, "4 ex cards in the collection after the midpoint")
    pd.event_flags["ex_cards"] = 8
    player.sync_ex_cards(pd)
    check(pd.card_pool.get(EX_CARD) == 8, "8 after the FF Base")


async def cpu_game(d0, d1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController("hard", think_ms=0), AIController("hard", think_ms=0)])
    await asyncio.wait_for(g.run(), 90)
    return g


def cpu_games(n):
    deck = dict(tcg_decks.NPC_DECKS["Malinda"][1])
    deck["Pokémon-ex"] = 4
    for k in ("Fighting Energy", "Lightning Energy"):
        if deck.get(k, 0) >= 2:
            deck[k] -= 2
    played = 0
    for i in range(n):
        rival = random.Random(i).choice(["Celeste", "Scarlet", "Silas", "Krona", "Maggus"])
        try:
            g = asyncio.run(cpu_game(deck, tcg_decks.NPC_DECKS[rival][1], i))
            played += any("pokemonEx" in str(e) or "Pokémon-ex" in str(e) for e in getattr(g, "history", []))
        except Exception as e:  # noqa: BLE001
            ERRORS.append("cpu game %d vs %s: %s %s" % (i, rival, type(e).__name__, e))
            print("FAIL cpu game", i, rival, type(e).__name__, e)
    check(not any(e.startswith("cpu game") for e in ERRORS), "%d CPU games with 4 ex cards ran without errors" % n)


rules()
collection()
cpu_games(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
print("ALL OK" if not ERRORS else "FAILS: %d" % len(ERRORS))
sys.exit(1 if ERRORS else 0)
