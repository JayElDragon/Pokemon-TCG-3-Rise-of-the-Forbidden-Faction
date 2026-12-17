"""Drive the duel screen with random button presses (no window), to catch UI errors.
Saves a few screenshots to tools/shots/.

    python tools/duel_fuzz.py [duels] [seed]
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
screen = pygame.display.set_mode((640, 576))

import duel  # noqa: E402
import key_mappings as K  # noqa: E402

duel.SPEED = 0.0
SHOTS = os.path.join(ROOT, "tools", "shots")
os.makedirs(SHOTS, exist_ok=True)


class PH:
    def __init__(self):
        self.game_phase = "duel"
        self.duel = {}
        self.won_last_duel = False

    def set_game_phase(self, p):
        self.game_phase = p


KEYS = [(K.AFFIRM[0], 34), (K.DOWN[0], 20), (K.RIGHT[0], 14), (K.UP[0], 10), (K.LEFT[0], 6), (K.CANCEL[0], 12), (K.START[0], 4)]


async def main(n, seed):
    rnd = random.Random(seed)
    import tcg_decks
    decks = [d for _n, (_t, d) in tcg_decks.STARTERS.items()] + [d for _n, (_t, d) in tcg_decks.NPC_DECKS.items()]
    ph = PH()
    ctx = duel.Context(screen, ph)
    results = []
    frame = 0
    for i in range(n):
        ph.game_phase = "duel"
        ph.duel = {"player_deck": rnd.choice(decks), "opponent_deck": rnd.choice(decks), "opponent_name": "Fuzz Bot"}
        while ph.game_phase == "duel":
            events = []
            if rnd.random() < 0.5:
                k = rnd.choices([k for k, _ in KEYS], [w for _, w in KEYS])[0]
                events.append(pygame.event.Event(pygame.KEYDOWN, key=k))
            if rnd.random() < 0.03:
                events.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(rnd.randrange(640), rnd.randrange(576))))
            ctx.update(events)
            frame += 1
            if frame % 997 == 0 and len(os.listdir(SHOTS)) < 40:
                pygame.image.save(screen, os.path.join(SHOTS, "f%06d.png" % frame))
            if ctx.result == "error":
                print("ERROR in duel", i, ctx.error)
                pygame.image.save(screen, os.path.join(SHOTS, "error_%d.png" % i))
                return
            await asyncio.sleep(0)
            if frame > 4_000_000:
                print("too long")
                return
        results.append(ph.last_duel_result)
    print("duels", n, "frames", frame, "results", {r: results.count(r) for r in set(results)})


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 5, int(sys.argv[2]) if len(sys.argv) > 2 else 1))
