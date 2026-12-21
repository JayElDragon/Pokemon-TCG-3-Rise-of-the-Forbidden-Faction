"""Keyboard and mapped touchscreen forfeit/bench shortcuts on the real duel board."""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"game"))
os.chdir(ROOT/"game")

async def check():
    import pygame
    pygame.init()
    win=pygame.display.set_mode((1080,2400))
    import achievements
    import board_gbc as B
    import display, duel, player, tcg_decks as td
    from tcg.cards import BY_NAME
    from tcg.engine import Mon, make_card
    duel.SPEED=0
    card=lambda name: make_card(BY_NAME[name])
    for portrait,aspect,balance in ((True,2,1450),(True,1,370),(True,0,4),(False,0,0)):
        screen=pygame.Surface((640,576)).convert()
        display._state.update(window=win,surface=screen)
        display.VIEW=int(portrait)
        display.set_screen_mode(aspect)
        display.relayout()
        pd=player.PlayerData()
        pd.coins=balance
        ph=SimpleNamespace(achievement_pd=pd,duel={"opponent_name":"Valeria","player_deck":td.STARTERS["fire"][1],
                                                    "opponent_deck":td.NPC_DECKS["Valeria"][1]})
        d=duel.Context(screen,ph)
        d.start()
        d.task.cancel()
        d.intro=None
        g=d.game
        me,op=g.players
        active=Mon(card("Pikachu"),1)
        active.energy=[card("Lightning Energy")]
        bench=Mon(card("Squirtle"),1)
        me.active=active
        me.bench=[bench]
        me.hand=[card("Switch")]
        op.active=Mon(card("Diglett"),1)
        g.current,g.phase,g.turn=me,"main",5
        display.set_canvas(d.canvas)

        def tap(board):
            r=display.picture_rect()
            x,y=board
            point=(r.x+round(x*r.w/d.canvas.get_width()),r.y+round(y*r.h/d.canvas.get_height()))
            d.handle([], [display._to_game(point)])

        future=d.ask("turn",actions=g.legal_actions(me))
        tap(B.R(d.bench_slot(0,0)).center)
        assert d.top()[0]=="zoom"
        picker=d.top()[1]
        assert [r.kind for r in picker.rows[:2]]==["bench_switch","check"]
        d.handle(["cancel"],[])
        d.open_sub("Retreat")
        d.handle(["affirm"],[])
        retreat=future.result()
        assert retreat.kind=="retreat" and retreat.target is bench and retreat.cost==1
        paying=asyncio.create_task(g.perform(me,retreat))
        await asyncio.sleep(0)
        assert d.mode == 'prompt' and d.req['prompt'].kind=='retreatEnergy'
        d.handle(['affirm'],[])
        await asyncio.wait_for(paying,2)
        assert me.active is bench and len(me.discard)==1 and len(me.hand)==1

        # A status can prevent Retreat without disabling the Switch Trainer.
        bench.status.paralyzed=True
        future=d.ask("turn",actions=g.legal_actions(me))
        d.cursor=("mon",active.id)
        d.handle(["affirm"],[])
        picker=d.top()[1]
        assert picker.rows[0].enabled and picker.rows[0].kind=="bench_switch"
        assert not any(row.kind in ("retreat","bench_retreat") for row in picker.rows)
        d.handle(["affirm"],[])
        switch=future.result()
        assert switch.kind=="trainer" and switch.target is active
        await g.perform(me,switch)
        assert me.active is active and not me.hand

        d.ask("turn",actions=g.legal_actions(me))
        d.draw()
        assert not d.layout.END_BTN.colliderect(d.layout.FORFEIT_BTN)
        tap(B.R(d.layout.FORFEIT_BTN).center)
        assert d.top()[0]=="resign"
        d.handle(["affirm"],[])  # default keep playing
        assert not d.stack and not g.winner and pd.coins==balance
        assert "confirmed_forfeits" not in pd.event_flags
        d.handle(["start"],[])
        assert d.top()[0]=="check" and any(e.value==("resign",) for e in d.top()[1].entries)
        d.handle(["cancel"],[])
        d.cursor=("forfeit",)
        d.handle(["affirm"],[])
        cost=d.forfeit_cost()
        d.handle(["down"],[])
        d.handle(["affirm"],[])
        assert g.winner is op and g.win_reason==("reason.resign",{"coins":cost})
        assert pd.coins==balance-cost and pd.event_flags["confirmed_forfeits"]==1
        d.confirm_forfeit()
        assert pd.event_flags["confirmed_forfeits"]==1
        saved=player.PlayerData()
        saved.load_json(player.read_save())
        assert saved.coins==pd.coins and saved.event_flags["confirmed_forfeits"]==1
        print("PASS",portrait,aspect,"retreat, Switch, forfeit, cancel and save",cost)
    pygame.quit()

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="TCG3-forfeit-") as profile:
        os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",ANDROID_PRIVATE=profile)
        asyncio.run(check())

