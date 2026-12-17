"""Play duels with random input and save one screenshot of each duel menu (hand, attacks,
Check, prompts, bench, the result) the first time it shows. Screenshots go to tools/shots/menus/.

    python tools/menu_shots.py [seed]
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
SHOTS = os.path.join(ROOT, "tools", "shots", "menus")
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


async def main(seed):
    rnd = random.Random(seed)
    import map_npcs
    ph = PH()
    ctx = duel.Context(screen, ph)
    seen = set()
    decks = [d for _n, (_t, d) in tcg_decks.STARTERS.items()] + [d for _n, (_t, d) in tcg_decks.NPC_DECKS.items()]
    for game_no in range(6):
        ph.game_phase = "duel"
        ph.duel = {"player_deck": rnd.choice(decks), "opponent_deck": rnd.choice(decks),
                   "opponent_name": "Tyler", "portrait": map_npcs.Tyler().portrait}
        frames = 0
        while ph.game_phase == "duel" and frames < 20000:
            events = []
            if ctx.mode == "result":
                if frames % 40 == 0:
                    events.append(pygame.event.Event(pygame.KEYDOWN, key=K.AFFIRM[0]))
            elif not ctx.fx and rnd.random() < 0.3:
                k = rnd.choices([k for k, _ in KEYS], [w for _, w in KEYS])[0]
                events.append(pygame.event.Event(pygame.KEYDOWN, key=k))
            ctx.update(events)
            kind = ctx.stack[-1][0] if ctx.stack else (ctx.mode if ctx.mode in ("prompt", "bench", "call", "result") and (ctx.menu or ctx.mode == "result") else None)
            if kind and kind not in seen and frames % 7 == 3:
                seen.add(kind)
                pygame.image.save(screen, os.path.join(SHOTS, "%s.png" % kind))
                print("shot", kind)
            frames += 1
            if ctx.result == "error":
                print("ERROR", ctx.error)
                return 1
            await asyncio.sleep(0.002)
    print("menus seen:", sorted(seen))
    return 0


sys.exit(asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)))
