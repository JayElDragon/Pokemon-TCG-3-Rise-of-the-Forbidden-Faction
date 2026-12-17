"""Play one duel with random input at real speed and save the duel canvas (1024x576) the first
times each kind of screen shows: start banner, coin call, coin toss, attack cut-in, callout,
menus, draw, result. Pictures go to tools/shots/duel_look/ (plus sheet.png, all of them small).

    python tools/duel_look.py [seed] [win]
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
import tcg_decks  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "duel_look")
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    os.remove(os.path.join(OUT, f))


class PH:
    def __init__(self):
        self.game_phase = "duel"
        self.duel = {}

    def set_game_phase(self, p):
        self.game_phase = p


KEYS = [(K.AFFIRM[0], 40), (K.DOWN[0], 25), (K.UP[0], 10), (K.RIGHT[0], 10), (K.CANCEL[0], 6)]


def kind_of(ctx):
    if ctx.mode == "result":
        return "result"
    if ctx.coin:
        return "coin_land" if ctx.coin.get("landed") else "coin_air"
    if ctx.hero:
        return "hero"
    if ctx.fx:
        return "attackfx"
    if ctx.banner:
        return "banner"
    if ctx.callouts:
        return "callout"
    if any(a["kind"] == "draw" for a in ctx.anims):
        return "draw"
    if ctx.stack:
        return "menu_" + ctx.stack[-1][0]
    if ctx.mode in ("prompt", "bench", "call") and ctx.menu:
        return "ask_" + ctx.mode
    if ctx.mode == "turn":
        return "turn"
    return None


async def main(seed, want_win):
    rnd = random.Random(seed)
    import map_npcs
    ph = PH()
    ctx = duel.Context(screen, ph)
    counts = {}
    ph.duel = {"player_deck": tcg_decks.STARTERS["fire"][1], "opponent_deck": tcg_decks.STARTERS["water"][1],
               "opponent_name": "Tyler", "portrait": map_npcs.Tyler().portrait}
    ctx.start()
    t_end = pygame.time.get_ticks() + 240000
    last = {}
    while ph.game_phase == "duel" and pygame.time.get_ticks() < t_end:
        events = []
        if want_win and ctx.game and ctx.game.players[1].prizes and ctx.game.turn > 6:
            ctx.game.players[1].prizes[:] = ctx.game.players[1].prizes  # untouched
        if ctx.mode == "result":
            pass
        elif not ctx.fx and not ctx.coin and rnd.random() < 0.08:
            k = rnd.choices([k for k, _ in KEYS], [w for _, w in KEYS])[0]
            events.append(pygame.event.Event(pygame.KEYDOWN, key=k))
        ctx.update(events)
        kind = kind_of(ctx)
        now = pygame.time.get_ticks()
        if kind and counts.get(kind, 0) < 2 and now - last.get(kind, -9999) > 450:
            counts[kind] = counts.get(kind, 0) + 1
            last[kind] = now
            pygame.image.save(ctx.canvas, os.path.join(OUT, "%s_%d.png" % (kind, counts[kind])))
        if kind == "result" and counts.get("result", 0) >= 2:
            break
        await asyncio.sleep(0.016)
    names = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    print("shots:", names)
    cols = 4
    th = (256, 144)
    sheet = pygame.Surface((cols * th[0], ((len(names) + cols - 1) // cols) * (th[1] + 14)))
    sheet.fill((40, 40, 40))
    import tcg_ui as U
    for i, n in enumerate(names):
        img = pygame.transform.smoothscale(pygame.image.load(os.path.join(OUT, n)), th)
        x, y = (i % cols) * th[0], (i // cols) * (th[1] + 14)
        sheet.blit(img, (x, y + 14))
        U.text(sheet, n[:-4], (x + 2, y - 4), U.F16, (255, 255, 255))
    pygame.image.save(sheet, os.path.join(OUT, "sheet.png"))


asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3, len(sys.argv) > 2))
