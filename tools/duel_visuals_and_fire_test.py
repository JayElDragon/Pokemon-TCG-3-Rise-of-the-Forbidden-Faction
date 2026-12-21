"""V65 visual and interaction regression with optional GIF from the actual game renderer."""
import asyncio, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
profile=TemporaryDirectory(prefix='tcg65-visual-')
os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',ANDROID_PRIVATE=profile.name)
os.chdir(ROOT/'game')
sys.path.insert(0,str(ROOT/'game'))
import numpy as np
import pygame
pygame.init()
window=pygame.display.set_mode((640,576))
import board_gbc as B
import display
import duel
import duel_zoom as DZ
import hero
import map_anim
import mapinfo
import tcg_decks
from tcg.cards import BY_NAME, CARDS
from tcg.engine import Game, Mon, Obj, make_card

record='--gif' in sys.argv
frames=[]
ticks=10000
caption=''
game_time=pygame.time.get_ticks
pygame.time.get_ticks=lambda:ticks

def card(name): return make_card(BY_NAME[name])
def select(layout, ctx):
    ctx.layout=layout
    ctx.canvas=ctx.screen=pygame.Surface(layout.CANVAS).convert()
    ctx.mid=ctx.canvas.subsurface((layout.MID_X,0,640,576))
    ctx.ptr=None
    ctx.mon_rects.clear()
def mode(ctx):
    ctx.mode='turn'
    ctx.aim=None
    ctx.req={'actions':ctx.game.legal_actions(ctx.game.players[0])}
def take(surface, hold=100):
    if record:
        from PIL import Image
        frames.append((Image.frombytes('RGB',surface.get_size(),pygame.image.tobytes(surface,'RGB')),hold,caption))
def draw(ctx, hold=100):
    ctx.draw()
    take(ctx.canvas,hold)
def assert_alpha_eq(img,surface,rect):
    assert img.get_size()==rect.size
    a,b=pygame.surfarray.array3d(img),pygame.surfarray.array3d(surface.subsurface(rect))
    different=np.any(a!=b,axis=2)
    if different.any():
        pygame.image.save(surface,str(ROOT/'intro-diagnostic.png'))
        n=np.argwhere(different)
        print('Portrait comparison:',surface.get_size(),rect,len(n),n.min(axis=0),n.max(axis=0),flush=True)
    assert not different.any()
def check_pill(ctx, text):
    # Verify the text is drawn fully inside the log; none spills behind either Stadium.
    before,after=ctx.canvas.copy(),ctx.canvas
    c=[]
    original=B.log_box
    def log(s,r,lines,col=B.INK):
        c.extend(lines)
        for line in lines:
            assert B.MID_FONT.size(line)[0]<B.R(r).width-16
        original(s,r,lines,col)
    with patch.object(B,'log_box',log):ctx.draw()
    assert text in ' '.join(c),c
    r=B.R(ctx.layout.LOG_BOX)
    assert r.contains(pygame.Rect(r.x+8,r.y+6,r.w-16,21*len(c)))
    assert not r.colliderect(B.R(ctx.layout.YOU_STADIUM))
    assert not r.colliderect(B.R(ctx.layout.OPP_STADIUM))

async def main():
    global ticks,caption
    td=tcg_decks.STARTERS
    pd=SimpleNamespace(hero='boy')
    hero.PD=pd
    ph=SimpleNamespace(duel={'player_deck':td['grass'][1],'opponent_deck':td['fire'][1],'opponent_name':'Blaise'})
    ctx=duel.Context(window,ph)
    ctx.start();ctx.task.cancel()
    hooks={k:getattr(ctx,k) for k in ('on_attach','on_evolve','on_log','on_tool_used')}
    g=ctx.game=Game([td['grass'][1],td['fire'][1]],[None,None],hooks)
    me,op=g.players
    g.current,g.turn,g.phase=me,6,'main'
    me.active,op.active=Mon(card('Ivysaur'),1),Mon(card('Magmar'),1)
    me.bench=[Mon(card('Bulbasaur'),1)]
    me.bench[0].energy=[card('Grass Energy')]
    for q in (me,op):q.prizes=q.deck[:3]; del q.deck[:3]
    stadium_card=card('No Removal Gym')
    g.stadium=Obj(card=stadium_card,owner=0)
    mode(ctx)
    ctx.cursor=('mon',me.active.id)
    layouts=(duel.WIDE_LAYOUT,duel.PORTRAIT_LAYOUTS[1],duel.PORTRAIT_LAYOUTS[2])
    for layout in layouts:
        select(layout,ctx)
        for k in ('boy','girl'):
            pd.hero=k
            ctx.my_portrait=hero.portrait(pd)
            ctx.intro={'t0':ticks-int(duel.INTRO_MS*.5)}
            ctx.draw_intro()
            frame=pygame.Rect(138,layout.CANVAS[1]-237,144,144)
            assert_alpha_eq(pygame.transform.scale(hero.portrait_small(k),(144,144)),ctx.canvas,frame)
            gold=tuple(ctx.canvas.get_at((frame.left-2,frame.centery)))[:3]
            assert gold==(255,220,120),gold
        ctx.intro=None
    select(duel.WIDE_LAYOUT,ctx)
    pd.hero='boy';ctx.my_portrait=hero.portrait(pd)
    if record:
        caption='1  DUEL INTRO  /  CRISP PORTRAIT FRAME'
        ctx.intro={'t0':ticks}
        for _ in range(15):
            draw(ctx);ticks+=100
        ctx.intro=None
    async def step(seconds):
        global ticks
        length=round(seconds*1000)
        for d in range(0,length,90):
            draw(ctx, min(90,length-d))
            ticks+=min(90,length-d)
    duel.wait=step

    caption='2  EVOLVE  /  NO EXTRA POWER FLASH'
    me.hand=[card('Venusaur'),card('PlusPower'),card('Defender')]
    mode(ctx);ctx.draw()
    evolve=next(a for a in g.legal_actions(me) if a.kind=='evolve' and a.target is me.active)
    await g.perform(me,evolve)
    assert me.active.name=='Venusaur'
    assert ctx.power_toasts==[] and ctx.power_pulses=={}
    mode(ctx)
    power=next(a for a in g.legal_actions(me) if a.kind=='power' and a.target is me.active)
    assert power.pkind=='energyTrans'
    assert ctx.available_powers(me.active)==(ctx.available_powers(me.active)[0],)
    caption='3  POKEMON POWER  /  SELECT THE CARD, THEN USE POWER'
    draw(ctx,500)
    ctx.handle_turn(['affirm'],[])
    picker=ctx.top()[1]
    row=next((i for i,x in enumerate(picker.rows) if x.kind=='use_power'),None)
    assert row is not None and picker.rows[row].label=='Use Power'
    assert picker.rows[row].note=='Energy Trans'
    for _ in range(4):
        ticks+=110;draw(ctx,110)
    while picker.index!=row:
        ctx.handle(['down'],[])
    draw(ctx,850);ticks+=850
    picked=[]
    answer=ctx.answer
    ctx.answer=lambda a:picked.append(a)
    ctx.handle(['affirm'],[])
    assert len(picked)==1 and picked[0].pkind=='energyTrans'
    ctx.answer=answer
    energy=me.bench[0].energy[0]
    await g.perform(me,picked[0])
    assert energy in me.active.energy and not me.bench[0].energy
    assert g.turn==6 and g.current is me

    # Shortcut, touch badge, bench-only power, and a blocked Pokemon must use the live legal-action list.
    mode(ctx)
    ctx.handle_turn(['run'],[])
    assert ctx.top()[0]=='pick_act' and ctx.top()[1].entries[0].value.pkind=='energyTrans'
    ctx.pop()
    r=B.power_badge_rect(ctx.layout.YOU_ACTIVE)
    ctx.handle_turn([], [r.center])
    assert isinstance(ctx.top()[1],DZ.CardView)
    assert ctx.top()[1].available_power()[0].pkind=='energyTrans'
    ctx.pop()
    me.active.status.asleep=True
    mode(ctx);ctx.open_mon(me.active)
    assert not any(r.kind=='use_power' for r in ctx.top()[1].rows)
    ctx.pop();me.active.status.asleep=False
    # Still usable while benched, without going through Read the Card.
    me.active,me.bench[0]=me.bench[0],me.active
    mode(ctx);ctx.open_mon(me.bench[0])
    assert any(r.kind=='use_power' for r in ctx.top()[1].rows)
    ctx.pop();me.active,me.bench[0]=me.bench[0],me.active
    mode(ctx)
    assert all(not ctx.available_powers(op.active) for _ in (0,))
    crowded=DZ.AttackPicker(me.active,[DZ.Row('attack','Attack') for _ in range(6)],
                            B.R(ctx.layout.YOU_ACTIVE),me.active.card.type)
    assert max(r.rect.bottom for r in crowded.rows)<=438

    # These are actual Trainer plays, not drawn stand-in captions.
    for kind, label, detail in [('plusPower','PlusPower','+10 damage'),('defender','Defender','-20 damage taken')]:
        sel=next(a for a in g.legal_actions(me) if a.kind=='trainer' and a.tkind==kind
                 and (kind!='defender' or a.target is me.active))
        ctx.callouts.clear()  # skip unrelated prior narration between test clips
        caption='4  '+label.upper()+'  /  FULL NOTICE IN THE MESSAGE PANEL'
        await g.perform(me,sel)
        assert me.active.tool_count(kind)==1
        for layout in layouts:
            select(layout,ctx)
            ctx.draw()
            check_pill(ctx,label)
            assert detail in ' '.join(ctx.tool_notice_lines(ticks))
        select(duel.WIDE_LAYOUT,ctx)
        draw(ctx,680);ticks+=680

    # The bonus also uses the same panel when damage lands.
    await ctx.on_hit(me.active,op.active,40,[])
    assert ctx.tool_notice_lines(ticks)==['PlusPower','+10 damage']

    caption='5  DEFEAT  /  THE PLAYER PORTRAIT'
    ctx.callouts.clear()
    ctx.tool_notice=None
    ctx.hits.clear()
    g.set_winner(op,'reason.prizes',{'P':'Blaise','L':'Player'})
    await ctx.on_game_over(g)
    assert ctx.result=='lose'
    defeat_t0=ctx.result_t0
    if record:
        for _ in range(10):
            draw(ctx);ticks+=100
    ticks=defeat_t0+1120
    for k in ('boy','girl'):
        ctx.my_portrait=hero.portrait(SimpleNamespace(hero=k))
        with patch.object(B,'native_portrait',wraps=B.native_portrait) as spy:
            ctx.draw_result()
            spy.assert_called_once_with(ctx.my_portrait)
        expected=hero.portrait_small(k).get_at((24,24))
        assert ctx.mid.get_at((320,200))==expected,(k,ctx.mid.get_at((320,200)),expected)
        fill=hero.portrait_small(k).get_at((0,0))
        assert ctx.mid.get_at((320,134))==fill
        assert ctx.mid.get_at((320,265))==fill
    ctx.my_portrait=hero.portrait(SimpleNamespace(hero='boy'))
    draw(ctx,950);ticks+=950

    caption='6  FIRE CLUB  /  ONLY BLAISE’S FLAMES FLICKER'
    room=mapinfo.FireClub()
    before=pygame.surfarray.array3d(room.bg_image)
    changed=np.zeros(before.shape[:2],dtype=bool)
    frame=pygame.Surface(room.bg_image.get_size()).convert()
    view=pygame.Surface((1024,576)).convert()
    for i in range(44):
        frame.blit(room.bg_image,(0,0));map_anim.draw(frame,room,0,0)
        changed|=np.any(pygame.surfarray.array3d(frame)!=before,axis=2)
        if record and i%3==0:
            view.fill((17,19,25))
            area=pygame.transform.scale(frame.subsurface((0,0,896,640)),(784,560))
            view.blit(area,area.get_rect(center=view.get_rect().center))
            take(view,105)
    permitted=np.zeros_like(changed)
    for x,y,w,h in map_anim.MASTER_BRAZIERS:
        X,Y,W,H=(x*4,y*4,w*4,h*4)
        sl=(slice(X,X+W),slice(Y,Y+H))
        permitted[sl]=np.all(before[sl]==(248,0,0),axis=2)
        assert changed[sl].any(),(x,y,w,h)
    assert changed.any() and not (changed&~permitted).any()
    assert not changed[64*4:160*4,112*4:164*4].any(), 'Banners or benches changed'
    assert not Path(profile.name,'.pokemon_tcg_gb3_save.json').exists()
    print('PASS: both portraits on three board sizes; real evolution and Energy Trans; shortcut, tap, bench, and blocked tests; actual PlusPower/Defender with Stadium; only eight flames animated.',flush=True)

asyncio.run(main())
pygame.time.get_ticks=game_time

if record:
    from PIL import Image,ImageDraw,ImageFont
    assets=ROOT/'capture'
    assets.mkdir(exist_ok=True)
    font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeuib.ttf'),21)
    sub=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeui.ttf'),16)
    out=[]
    times=[]
    for shot,dur,name in frames:
        canvas=Image.new('RGB',(1024,634),'#141b29')
        canvas.paste(shot,(0,51))
        d=ImageDraw.Draw(canvas)
        d.text((16,11),name,font=font,fill='#ffe5a3')
        d.text((1009,17),'POKEMON TCG 3',font=sub,fill='#ced5e6',anchor='rt')
        out.append(canvas)
        times.append(dur)
    contact=Image.new('RGB',(1024,1008),'#141b29')
    j=0
    for i in [1,2,3,4,5,6]:
        seq=[(n,name) for n,(_f,_t,name) in enumerate(frames) if name.startswith(str(i)+' ')]
        n=seq[len(seq)//2][0]
        tile=out[n].resize((512,317),Image.Resampling.NEAREST)
        contact.paste(tile,((j%2)*512,(j//2)*336))
        j+=1
    contact.save(assets/'V65 QA contact.png')
    target=assets/'Pokemon TCG 3 - Duel and Fire Club fixes.gif'
    out[0].save(target,save_all=True,append_images=out[1:],duration=times,loop=0,optimize=True,disposal=1)
    with Image.open(target) as verify:
        assert verify.n_frames>35 and verify.size==(1024,634)
        print('GIF:',verify.n_frames,'frames',target.stat().st_size,'bytes',flush=True)
