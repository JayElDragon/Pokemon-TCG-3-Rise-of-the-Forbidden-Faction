"""Play duels at normal speed with random (but sensible) input and save screenshots in the
middle of attack animations, from both sides. Screenshots go to tools/shots/fx/.

    python tools/fx_ingame.py [shots] [seed]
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

import attack_fx as AFX  # noqa: E402
import duel  # noqa: E402
import key_mappings as K  # noqa: E402
import tcg_decks  # noqa: E402

duel.SPEED = 0.5
SHOTS = os.path.join(ROOT, "tools", "shots", "fx")
os.makedirs(SHOTS, exist_ok=True)
for f in os.listdir(SHOTS):
    os.remove(os.path.join(SHOTS, f))


class PH:
    def __init__(self):
        self.game_phase = "duel"
        self.duel = {}

    def set_game_phase(self, p):
        self.game_phase = p


KEYS = [(K.AFFIRM[0], 40), (K.DOWN[0], 25), (K.UP[0], 10), (K.CANCEL[0], 6)]


async def main(want, seed):
    rnd = random.Random(seed)
    import map_npcs
    ph = PH()
    ctx = duel.Context(screen, ph)
    shots, seen = 0, set()
    clock = pygame.time.Clock()
    decks = [d for _n, (_t, d) in tcg_decks.STARTERS.items()] + [d for _n, (_t, d) in tcg_decks.NPC_DECKS.items()]
    for game_no in range(12):
        ph.game_phase = "duel"
        ph.duel = {"player_deck": rnd.choice(decks), "opponent_deck": rnd.choice(decks),
                   "opponent_name": "Tyler", "portrait": map_npcs.Tyler().portrait}
        frames = 0
        while ph.game_phase == "duel" and frames < 20000:
            events = []
            if ctx.mode == "result":
                events.append(pygame.event.Event(pygame.KEYDOWN, key=K.AFFIRM[0]))
            elif not ctx.fx and rnd.random() < 0.3:
                k = rnd.choices([k for k, _ in KEYS], [w for _, w in KEYS])[0]
                events.append(pygame.event.Event(pygame.KEYDOWN, key=k))
            ctx.update(events)
            frames += 1
            if ctx.result == "error":
                print("ERROR", ctx.error)
                return
            if ctx.fx:
                tick = ctx.fx_tick()
                kind = ctx.fx["fx"].kind
                key = (kind, ctx.fx["attacker"])
                if tick >= AFX.HIT + 2 and key not in seen:
                    seen.add(key)
                    pygame.image.save(screen, os.path.join(SHOTS, "%02d_%s_%s.png" % (shots, kind, "you" if key[1] == 0 else "opp")))
                    shots += 1
                    print("shot", kind, "attacker", "you" if key[1] == 0 else "opp")
                    if shots >= want:
                        return
            clock.tick(120)
            await asyncio.sleep(0)
        if ctx.task and not ctx.task.done():
            ctx.finish()


asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 6, int(sys.argv[2]) if len(sys.argv) > 2 else 2))
