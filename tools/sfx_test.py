"""Plays a few duels at normal speed with random input and counts which sound effects fire, to check
every hook reaches audio.sfx and that every name has a file.

    python tools/sfx_test.py [duels]
"""
import asyncio
import collections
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

import audio  # noqa: E402
import duel  # noqa: E402
import key_mappings as K  # noqa: E402
import map_npcs  # noqa: E402
import tcg_decks  # noqa: E402

played = collections.Counter()
_real = audio.sfx


def spy(name, volume=1.0):
    played[name] += 1
    _real(name, volume)


audio.sfx = spy
duel.SPEED = 0.25


class PH:
    def __init__(self):
        self.game_phase = "duel"
        self.duel = {}

    def set_game_phase(self, p):
        self.game_phase = p


KEYS = [(K.AFFIRM[0], 40), (K.DOWN[0], 25), (K.UP[0], 10), (K.CANCEL[0], 6)]


async def main(n):
    rnd = random.Random(5)
    ph = PH()
    ctx = duel.Context(screen, ph)
    decks = [d for _n, (_t, d) in tcg_decks.NPC_DECKS.items()]
    for g in range(n):
        ph.game_phase = "duel"
        ph.duel = {"player_deck": rnd.choice(decks), "opponent_deck": rnd.choice(decks),
                   "opponent_name": "Rory", "portrait": map_npcs.Rory().portrait}
        frames = 0
        while ph.game_phase == "duel" and frames < 30000:
            ev = []
            if ctx.mode == "result":
                ev.append(pygame.event.Event(pygame.KEYDOWN, key=K.AFFIRM[0]))
            elif rnd.random() < 0.3:
                k = rnd.choices([k for k, _ in KEYS], [w for _, w in KEYS])[0]
                ev.append(pygame.event.Event(pygame.KEYDOWN, key=k))
            ctx.update(ev)
            audio.update(ph, None, ctx)
            if ctx.result == "error":
                print("ERROR", ctx.error)
                return 1
            frames += 1
            await asyncio.sleep(0.002)
        print("duel", g + 1, "result", ph.__dict__.get("last_duel_result"), "frames", frames)
    files = {f[:-4] for f in os.listdir(audio.SFX_DIR)}
    missing = [k for k in played if k not in files]
    print("sounds played:", dict(sorted(played.items())))
    print("never played:", sorted(files - set(played)))
    print("missing files:", missing)
    return 1 if missing else 0


sys.exit(asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)))
