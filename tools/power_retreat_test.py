"""Check and optionally record the in-game Power notice and Retreat picker."""
import asyncio
import os
import random
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / 'game')
sys.path.insert(0, os.getcwd())
profile = tempfile.TemporaryDirectory(prefix='TCG3-Power-Retreat-')
os.environ.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', ANDROID_PRIVATE=profile.name)
import pygame
from PIL import Image
pygame.init()
screen = pygame.display.set_mode((1024, 576))
import duel
import duel_zoom as DZ
import tcg_decks
from tcg.ai import AIController
from tcg.cards import BY_NAME, CARDS
from tcg.engine import Game, Mon, make_card

def card(name):
    return make_card(BY_NAME[name])

def unit(name):
    return Mon(card(name), 1)

def ui_duel():
    ph = SimpleNamespace(duel={
        'opponent_name': 'Rolando',
        'player_deck': tcg_decks.STARTERS['fire'][1],
        'opponent_deck': tcg_decks.RIVAL_DECKS[0][1],
    })
    ctx = duel.Context(screen, ph)
    ctx.start()
    ctx.task.cancel()
    g = ctx.game
    p, q = g.players
    g.turn, g.current, g.phase = 6, p, 'main'
    p.active, q.active = unit('Charmeleon'), unit('Pikachu')
    p.bench, q.bench = [unit('Growlithe'), unit('Squirtle')], [unit('Electabuzz')]
    p.hand = [card('Charizard'), card('Fire Energy'), card('Bill'), card('Water Energy')]
    ctx.mode = 'turn'
    ctx.req = {'actions': g.legal_actions(p)}
    ctx.cursor = ('mon', p.active.id)
    return ctx, g, p, q

async def main():
    random.seed(7)
    loop = asyncio.get_running_loop()
    tm = [10.]
    loop.time = lambda: tm[0]
    pygame.time.get_ticks = lambda: round(tm[0]*1000)
    out = Path(sys.argv[1]) if len(sys.argv)>1 else None
    def save(ctx, target):
        ctx.draw()
        if out:
            target.append(Image.frombytes('RGB', ctx.canvas.get_size(), pygame.image.tobytes(ctx.canvas,'RGB')))
    async def tick():
        tm[0] += 1/12
        for i in range(4):
            await asyncio.sleep(0)
    def gif(name, frames):
        if out:
            palette=frames[len(frames)//2].quantize(colors=256)
            images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
            images[0].save(out/name, save_all=True, append_images=images[1:], duration=83, loop=0, optimize=False)

    ctx,g,p,q = ui_duel()
    neo = next(c for c in CARDS.values() if c.powerKind == 'fireRecharge')
    assert DZ.power_notice(neo)[1] == 'Manual'
    frames=[]
    for i in range(86):
        if i == 10:
            charizard = p.hand.pop(0)
            p.active.stack.append(charizard)
            ctx.announce_power(p,charizard)
            ctx.announce_power(p,charizard)
            ctx.announce_power(q,charizard)
            assert len(ctx.power_toasts) == 1 and charizard.uid in ctx.power_pulses
            assert ctx.power_toasts[0][1:3] == ['Energy Burn', 'Automatic']
        if i == 52:
            ctx.view_card(mon=p.active, show_power=True)
            view=ctx.stack[-1][1]
            assert view._sections[view.section][0] == 'Power'
            assert len(view.cards) == 1 and not view.available_power()
        save(ctx,frames)
        await tick()
    gif('Pokemon Power - Energy Burn.gif',frames)

    ctx,g,p,q = ui_duel()
    # Pay three using one Double Colorless and one Water, not the Fire.
    p.active = unit('Charizard')
    p.active.energy = [card('Fire Energy'), card('Double Colorless Energy'), card('Water Energy')]
    old=p.active
    dest=p.bench[0]
    fire,double,water=old.energy
    ctx.cursor=('mon',old.id)
    ctx.req={'actions':g.legal_actions(p)}
    a=next(a for a in ctx.req['actions'] if a.kind=='retreat' and a.target is dest)
    assert a.cost==3
    # The same real UI B action cancels after a first pick without discarding.
    t=asyncio.create_task(g.perform(p,a))
    await tick()
    assert ctx.req['prompt'].kind=='retreatEnergy'
    ctx.answer(str(double.uid))
    await tick()
    assert ctx.req['prompt'].params['n']==1
    ctx.handle(['cancel'], [])
    await tick()
    assert t.done() and not t.result()
    assert p.active is old and old.energy==[fire,double,water] and p.discard==[] and not p.flags.retreat
    frames=[]
    t=asyncio.create_task(g.perform(p,a))
    for i in range(91):
        if i in (24,45):
            assert ctx.mode == 'prompt' and ctx.req['prompt'].kind == 'retreatEnergy'
            chosen = double if i==24 else water
            ctx.menu.index = next(j for j,e in enumerate(ctx.menu.entries) if e.value==str(chosen.uid))
            ctx.handle(['affirm'], [])
        if i >= 64 and t.done():
            ctx.mode = 'turn'
            ctx.req = {'actions': g.legal_actions(p)}
            ctx.cursor=('mon',dest.id)
        save(ctx,frames)
        await tick()
    assert t.done() and not t.result()
    assert p.active is dest and old.energy==[fire] and p.discard==[double,water] and p.flags.retreat
    gif('Retreat - Choose and Discard Energy.gif',frames)
    print('Power notice, Power tab, retreat choice, cancel, DCE as 2 and discard targets verified.')

try:
    asyncio.run(main())
finally:
    profile.cleanup()
