"""Equipment UI regression: real trainer actions, board layout, and berry checks."""
import asyncio
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
os.environ.setdefault('ANDROID_PRIVATE', str(Path(os.environ.get('TEMP', '/tmp')) / 'DotTCG3-ToolTest-Profile'))
Path(os.environ['ANDROID_PRIVATE']).mkdir(exist_ok=True)
os.chdir(ROOT / 'game')
sys.path.insert(0, str(ROOT / 'game'))

import pygame
pygame.init()
screen = pygame.display.set_mode((640, 576))
import duel
import duel_anims as DA
import display
import tcg_decks
from tcg.cards import BY_NAME
from tcg.engine import Game, Mon, make_card
from tcg import extra_trainers as XT, extra_trainers_neo as N

clock = 10000
pygame.time.get_ticks = lambda: clock
frames = []
record = False

def card(name):
    return make_card(BY_NAME[name])

def sample(ctx, hold=30, subtitle=''):
    ctx.draw()
    if record:
        from PIL import Image, ImageDraw, ImageFont
        im = Image.frombytes('RGB', ctx.canvas.get_size(), pygame.image.tobytes(ctx.canvas, 'RGB'))
        frame = Image.new('RGB', (1024, 660), '#151c31')
        frame.paste(im, (0, 38))
        d = ImageDraw.Draw(frame)
        font = ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/'seguisb.ttf'), 23)
        mini = ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/'segoeui.ttf'), 16)
        d.text((16, 8), 'POKEMON TCG 3   /   EQUIPMENT UPDATE', fill='#fbe19f', font=mini)
        d.text((512, 636), subtitle, anchor='mm', fill='#fff0c2', font=font)
        frames.append((frame, hold))

async def main():
    global record, clock
    assert set(DA.TOOL_ART) == N.ATTACHED | XT.ATTACHED | {'plusPower', 'defender'}
    assert len({pygame.image.tobytes(DA.tool_stamp(k, 22), 'RGBA') for k in DA.TOOL_ART}) == len(DA.TOOL_ART)
    td = tcg_decks.STARTERS
    ph = SimpleNamespace(duel={'player_deck': td['grass'][1], 'opponent_deck': td['fire'][1], 'opponent_name':'Tyler'})
    ctx = duel.Context(screen, ph)
    ctx.start()
    ctx.task.cancel()
    hooks = {key: getattr(ctx, key) for key in ('on_trainer', 'on_attach', 'on_tool_used')}
    subtitle = ''
    effect_targets = []
    async def wait(seconds):
        global clock
        for a in ctx.anims:
            if a['kind'] in ('tool_equip','tool_used') and a['t0'] == clock:
                effect_targets.append((a['kind'], a['slot'].copy(), a['card'].tkind))
        ms = round(seconds * 1000)
        for i in range(0, ms, 36):
            sample(ctx, min(36, ms - i), subtitle)
            clock += min(36, ms - i)
    duel.wait = wait
    for layout, demonstrable in ((duel.WIDE_LAYOUT, True), (duel.PORTRAIT_LAYOUTS[1], False), (duel.PORTRAIT_LAYOUTS[2], False)):
        record = demonstrable and bool(os.getenv('TOOL_CAPTURE'))
        ctx.layout = layout
        ctx.canvas = ctx.screen = pygame.Surface(layout.CANVAS).convert()
        ctx.mid = ctx.canvas.subsurface((layout.MID_X, 0, 640, 576))
        ctx.anims.clear()
        ctx.callouts.clear()
        ctx.glide.clear()
        g = ctx.game = Game([td['grass'][1], td['fire'][1]], [None,None], hooks)
        g.current = p = g.players[0]
        o = g.players[1]
        g.turn, g.phase = 6, 'main'
        p.active = Mon(card('Pikachu'), 1)
        p.active.energy = [card('Lightning Energy')]
        p.bench = [Mon(card('Bulbasaur'),1)]
        o.active = Mon(card('Charmander'),1)
        o.bench = [Mon(card('Ponyta'),1)]
        for q in (p,o):
            q.prizes = q.deck[:3]
            del q.deck[:3]
        p.hand = [card(n) for n in ['Gold Berry', 'Focus Band', 'Lightning Energy', 'Bill', 'Potion']]
        berry, band, energy = p.hand[:3]
        o.hand = [card('Berry'), card('Bill')]
        for _ in range(10):
            ctx.mode, ctx.req, ctx.cursor = 'turn', {'actions': g.legal_actions(p)}, ('hand', 0)
            sample(ctx, 65, 'Gold Berry starts in your hand')
            clock += 65
        active_rect = ctx.mon_rects[p.active.id]
        bench_rect = ctx.mon_rects[p.bench[0].id]
        assert DA.tool_slot(active_rect,0).w==22 and DA.tool_slot(bench_rect,0).w==18
        before = pygame.image.tobytes(ctx.canvas.subsurface(DA.tool_slot(active_rect,0)), 'RGB')
        async def equip(c, mon, touch):
            ctx.mode, ctx.req = 'turn', {'actions':g.legal_actions(p)}
            ctx.future = asyncio.get_running_loop().create_future()
            f = ctx.future
            ctx.play_card(c)
            assert mon.id in ctx.aim['acts']
            ctx.cursor = ('mon',mon.id)
            if touch:
                ctx.handle_turn([], [ctx.mon_rects[mon.id].center])
            else:
                ctx.handle_turn(['affirm'], [])
            assert f.done() and f.result().target is mon
            await g.perform(p, f.result())
            assert any(t.card is c for t in mon.tools)
            assert c not in p.hand and c not in p.discard
            assert c.name in ctx.target_hint(('mon',mon.id))
        subtitle = 'The card slides onto Pikachu'
        await equip(berry, p.active, False)
        assert effect_targets[-1] == ('tool_equip',DA.tool_slot(active_rect,0),'goldBerry')
        clock += 120
        sample(ctx, 1000, 'Gold Berry stays visible on the Active Pokemon')
        s = DA.tool_slot(active_rect,0)
        assert pygame.image.tobytes(ctx.canvas.subsurface(s),'RGB') == pygame.image.tobytes(DA.tool_stamp('goldBerry',22),'RGB')
        assert before != pygame.image.tobytes(ctx.canvas.subsurface(s),'RGB')
        subtitle='Tools work on the Bench too'
        await equip(band, p.bench[0], True)
        assert effect_targets[-1] == ('tool_equip',DA.tool_slot(bench_rect,0),'focusBand')
        clock += 120
        sample(ctx,1200,'Focus Band stays visible on the Bench')
        s = DA.tool_slot(bench_rect,0)
        assert pygame.image.tobytes(ctx.canvas.subsurface(s),'RGB') == pygame.image.tobytes(DA.tool_stamp('focusBand',18),'RGB')
        # Gold Berry must not activate short of 40, then the real next turn activates it.
        p.active.damage = 30
        await N.start_turn(g)
        assert p.active.damage == 30 and p.active.tools[0].card is berry
        p.active.damage = 40
        sample(ctx, 840, 'At 40 damage, Gold Berry is ready to heal')
        clock += 840
        subtitle='Gold Berry restores 40 HP'
        await g.start_turn(o)
        assert effect_targets[-1] == ('tool_used',DA.tool_slot(active_rect,0),'goldBerry')
        assert p.active.damage == 0 and not p.active.tools and berry in p.discard
        assert p.bench[0].tools[0].card is band
        clock += 120
        sample(ctx,1700,'The berry is discarded; its icon disappears')
        s = DA.tool_slot(active_rect,0)
        assert pygame.image.tobytes(ctx.canvas.subsurface(s),'RGB') != pygame.image.tobytes(DA.tool_stamp('goldBerry',22),'RGB')
        record = False
        # Opponent equipment also gets animations and correct ownership.
        their_berry = o.hand[0]
        action = next(a for a in g.legal_actions(o) if a.card is their_berry and a.target is o.bench[0])
        await g.perform(o, action)
        assert o.bench[0].tools[0].card is their_berry
        assert effect_targets[-1] == ('tool_equip', DA.tool_slot(ctx.mon_rects[o.bench[0].id],0), 'berry')
        clock += 120
        sample(ctx)
        s = DA.tool_slot(ctx.mon_rects[o.bench[0].id],0)
        assert pygame.image.tobytes(ctx.canvas.subsurface(s),'RGB') == pygame.image.tobytes(DA.tool_stamp('berry',18),'RGB')
        assert not ctx.game.players[0].active.tools
        g.current = p
        action = next(a for a in g.legal_actions(p) if a.card is energy and a.target is p.active)
        await g.perform(p,action)
        assert p.active.energy[-1] is energy and not p.active.tools
        assert any(a['kind']=='energy' for a in ctx.anims)
        g.swap_active(p,p.bench[0])
        clock += 200
        sample(ctx)
        s = DA.tool_slot(ctx.mon_rects[p.active.id],0)
        assert pygame.image.tobytes(ctx.canvas.subsurface(s),'RGB') == pygame.image.tobytes(DA.tool_stamp('focusBand',22),'RGB')

    print('PASS: real keyboard/touch attachment, defeat-free turn check, healing/discard, energy and switching; 3 board layouts.')
    if frames:
        from PIL import Image
        dest = os.environ['TOOL_CAPTURE']
        pal = [im.quantize(colors=232, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im,_ in frames]
        pal[0].save(dest,save_all=True,append_images=pal[1:],duration=[d for _,d in frames],loop=0,optimize=True,disposal=2)
        with Image.open(dest) as im:
            assert im.is_animated and im.n_frames >= 25
        frames[10][0].save(Path(dest).with_name('tool-preview-board.png'))
        print(dest)
asyncio.run(main())
