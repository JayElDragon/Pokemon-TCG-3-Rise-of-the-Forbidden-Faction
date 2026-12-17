"""CPU-vs-CPU games for the 32 Neo club decks: each Club Leader against his members, and each
member against a random deck, to catch rules errors in the Neo cards they use.

    python tools/neo_club_duels.py [games_per_deck]
"""
import asyncio
import os
import random
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.chdir(GAME)
sys.path.insert(0, GAME)

import tcg_decks  # noqa: E402
from tcg.ai import AIController  # noqa: E402
from tcg.engine import Game  # noqa: E402


async def cpu_game(d0, d1, diff0, diff1, seed):
    random.seed(seed)
    g = Game([d0, d1], [AIController(diff0), AIController(diff1)])
    await asyncio.wait_for(g.run(), 60)
    return g


def main(per_deck):
    errors = games = 0
    lead_wins = lead_games = 0
    for club, (members, leader) in tcg_decks.NEO_CLUBS.items():
        for name in members + (leader,):
            diff, deck = tcg_decks.NPC_DECKS[name]
            for i in range(per_deck):
                rng = random.Random(hash((name, i)) & 0xffff)
                rival = rng.choice(members) if name == leader else rng.choice(list(tcg_decks.NPC_DECKS))
                rdiff, rdeck = tcg_decks.NPC_DECKS[rival]
                games += 1
                try:
                    g = asyncio.run(cpu_game(deck, rdeck, diff, rdiff, hash((name, i)) & 0xffff))
                except Exception:
                    errors += 1
                    print("--- ERROR", name, "vs", rival)
                    traceback.print_exc(limit=-3)
                    continue
                if name == leader:
                    lead_games += 1
                    lead_wins += g.winner != "draw" and g.winner.idx == 0
    print("neo cpu games: %d, errors %d - Club Leaders won %d of %d against their members"
          % (games, errors, lead_wins, lead_games))
    return errors


if __name__ == "__main__":
    sys.exit(1 if main(int(sys.argv[1]) if len(sys.argv) > 1 else 2) else 0)
