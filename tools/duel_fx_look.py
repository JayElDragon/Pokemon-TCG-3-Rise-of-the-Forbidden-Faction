"""Stills of the duel's set pieces without playing a whole duel: the duel runs at full speed to the
player's first turn, then each piece is put on screen at chosen moments and the canvas saved to
tools/shots/duel_fx/<piece>_<ms>.png, plus <piece>.gif strips for the moving ones.

    python tools/duel_fx_look.py [piece ...]      pieces: call coin hero draw result_win result_lose intro outro
"""
import asyncio
import os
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

CLOCK = [0]
_real = pygame.time.get_ticks
pygame.time.get_ticks = lambda: CLOCK[0]

import duel  # noqa: E402
import key_mappings as K  # noqa: E402
import tcg_decks  # noqa: E402
import tcg_ui as U  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "duel_fx")
os.makedirs(OUT, exist_ok=True)


class PH:
    def __init__(self):
        self.game_phase = "duel"
        self.duel = {}

    def set_game_phase(self, p):
        self.game_phase = p


def shot(ctx, name):
    ctx.draw()
    pygame.image.save(ctx.canvas, os.path.join(OUT, name + ".png"))


def strip(ctx, name, t_from, t_to, step, setup=None):
    """Frames from t_from to t_to ms (the piece started at CLOCK 100000) into a GIF."""
    frames = []
    for t in range(t_from, t_to, step):
        CLOCK[0] = 100000 + t
        if setup:
            setup(t)
        ctx.draw()
        img = pygame.transform.smoothscale(ctx.canvas, (640, 360))
        frames.append(Image.frombytes("RGB", img.get_size(), pygame.image.tostring(img, "RGB")))
    frames[0].save(os.path.join(OUT, name + ".gif"), save_all=True, append_images=frames[1:], duration=step, loop=0)
    pick = frames[len(frames) // 2]
    pick.save(os.path.join(OUT, name + "_mid.png"))


async def main(pieces):
    import map_npcs
    ph = PH()
    ctx = duel.Context(screen, ph)
    ph.duel = {"player_deck": tcg_decks.STARTERS["fire"][1], "opponent_deck": tcg_decks.STARTERS["water"][1],
               "opponent_name": "Tyler", "portrait": map_npcs.Tyler().portrait}
    duel.SPEED = 0
    ctx.start()
    for _ in range(30000):
        CLOCK[0] += 16
        ev = []
        if ctx.mode == "bench":
            ctx.answer([])
            continue
        if ctx.mode in ("call", "prompt") and ctx.menu:
            ev = [pygame.event.Event(pygame.KEYDOWN, key=K.AFFIRM[0])]
        ctx.update(ev)
        await asyncio.sleep(0)
        if ctx.mode == "turn" and ctx.game.players[0].active is not None:
            break
    duel.SPEED = 1.0
    ctx.anims = []
    ctx.callouts = []
    ctx.banner = None
    base = 100000
    if "call" in pieces:
        saved = (ctx.mode, ctx.menu)
        ctx.mode = "call"
        ctx.menu = U.ListMenu([U.Entry("Heads", "heads"), U.Entry("Tails", "tails")], "", cancel=False)
        ctx.call_t0 = base
        strip(ctx, "call", 0, 1600, 80)
        ctx.mode, ctx.menu = saved
    if "coin" in pieces:
        for heads in (True, False):
            def setup(t, heads=heads):
                if t == 0 or ctx.coin is None:
                    ctx.coin = {"t0": base, "heads": heads, "title": "Flip a coin!", "detail": "", "h": "Paralyzed!",
                                "t": "Nothing happens", "label": "", "landed": False}
            strip(ctx, "coin_%s" % ("heads" if heads else "tails"), 0, 3400, 70, setup)
            ctx.coin = None
    if "hero" in pieces:
        me = ctx.game.players[0]
        a = me.active
        atk = a.card.attacks[0]
        import duel_zoom as DZ
        CLOCK[0] = base
        ctx.hero = DZ.Hero(a.card, a.card.type, duel.mid_rect(duel.YOU_ACTIVE), "%s used %s!" % (a.name, atk.name), "")
        CLOCK[0] = base
        strip(ctx, "hero", 0, ctx.hero.duration, 60)
        ctx.hero = None
    if "draw" in pieces:
        me = ctx.game.players[0]
        ctx.anims = []
        CLOCK[0] = base
        ctx.draw()
        ctx.game.draw(me, 3)                 # like Bill + one: three cards come off the deck
        strip(ctx, "draw", 0, 1300, 50)
        ctx.anims = []
    if "boost" in pieces:
        me = ctx.game.players[0]
        CLOCK[0] = base
        ctx.boosts = []
        ctx.boost(me.active, "+10 POWER!", (255, 110, 60))
        strip(ctx, "pluspower", 0, 1000, 50)
    if "energy" in pieces:
        me = ctx.game.players[0]
        CLOCK[0] = base
        ctx.anims = []
        r = ctx.mon_rects.get(me.active.id)
        ctx.anim("energy", duel.ENERGY_SECS, start=duel.DA.HAND[0], end=r.center, rect=r, typ="Fire")
        strip(ctx, "energy", 0, int(duel.ENERGY_SECS * 1000) + 200, 40)
    if "drawslow" in pieces:
        me = ctx.game.players[0]
        CLOCK[0] = base
        ctx.anims = []
        ctx.seen_piles = [(len(p.deck) + (3 if i == 0 else 0), len(p.hand) - (3 if i == 0 else 0)) for i, p in enumerate(ctx.game.players)]
        strip(ctx, "draw3", 0, 2400, 50, setup=lambda t: ctx.watch_draws())
    for kind in [k[7:] for k in pieces if k.startswith("attack_")]:   # attack_fire, attack_lightning...
        import attack_fx as AFX
        for att in (0, 1):
            ya, oa = (duel.YOU_ACTIVE, duel.OPP_ACTIVE) if att == 0 else (duel.OPP_ACTIVE, duel.YOU_ACTIVE)
            fx = AFX.AttackFX(kind, ya, oa, att == 0)
            CLOCK[0] = 100000
            ctx.fx = {"fx": fx, "t0": 100000, "attacker": att}
            strip(ctx, "attack_%s_%s" % (kind, "you" if att == 0 else "opp"), 0, int(AFX.DURATION * 1000 * max(duel.SPEED, 0.01)), 40)
        ctx.fx = None
    if "fx" in pieces:                       # every attack effect, a few frames each, in one sheet
        import attack_fx as AFX
        kinds = [n[5:] for n in dir(AFX.AttackFX) if n.startswith("post_")]
        sheet = []
        for kind in kinds:
            for att in (0, 1):
                ya, oa = (duel.YOU_ACTIVE, duel.OPP_ACTIVE) if att == 0 else (duel.OPP_ACTIVE, duel.YOU_ACTIVE)
                fx = AFX.AttackFX(kind, ya, oa, att == 0)
                for tick in (AFX.HIT - 4, AFX.HIT + 2, AFX.HIT + 8):
                    CLOCK[0] = base + 50000
                    ctx.fx = {"fx": fx, "t0": CLOCK[0] - int((tick - AFX.START) * AFX.TICK_MS * max(duel.SPEED, 0.01)),
                              "attacker": att}
                    ctx.draw()
                    img = pygame.transform.smoothscale(ctx.canvas, (384, 216))
                    sheet.append(Image.frombytes("RGB", img.get_size(), pygame.image.tostring(img, "RGB")))
        ctx.fx = None
        W, H = 384, 216
        o = Image.new("RGB", (W * 6, H * len(kinds)))
        for k, im in enumerate(sheet):
            o.paste(im, ((k % 6) * W, (k // 6) * H))
        o.save(os.path.join(OUT, "fx_sheet.png"))
    for res in ("win", "lose"):
        if "result_" + res in pieces:
            ctx.result = res
            ctx.mode = "result"
            ctx.result_t0 = base
            ctx.game.winner = ctx.game.players[0 if res == "win" else 1]
            ctx.game.win_reason = ("reason.prizes", {"p": "You"})
            strip(ctx, "result_" + res, 0, 3000, 80)
            ctx.mode = "turn"
            ctx.result = None
    if "intro" in pieces and hasattr(ctx, "intro"):
        ctx.intro = {"t0": base}
        strip(ctx, "intro", 0, int(getattr(duel, "INTRO_MS", 2000)), 60)
        ctx.intro = None
    print("saved in", OUT, sorted(os.listdir(OUT)))


asyncio.run(main(set(sys.argv[1:]) or {"call", "coin", "hero", "draw", "result_win", "result_lose", "intro"}))
