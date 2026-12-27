"""Neo outpost stores: enter, walk, talk, buy via real input, reload isolated saves."""
import os
import sys
import tempfile
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-neo-outposts-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(root / "game"))
    os.chdir(root / "game")
    import pygame

    pygame.init()
    screen = pygame.display.set_mode((1024, 576))
    import mapinfo
    import overworld
    import player
    import shop
    import tcg_decks as D
    import ui
    import trading_post as TP
    import neo_places as NP
    import postgame as PG

    ui.TEXT_CPS = 0
    island_medals = {leader: 1 for _, leader in D.CLUBS.values()}
    neo_leaders = [leader for _, leader in D.NEO_CLUBS.values()]
    dirs = {(1,0): pygame.K_RIGHT, (-1,0): pygame.K_LEFT, (0,1): pygame.K_DOWN, (0,-1): pygame.K_UP}
    cases = [
        (TP.TradingPost, TP.DOOR, "Perrie", (7,6), (0,-1)),
        (NP.NeoStadium, NP.STADIUM_DOOR, "Pansy", (11,9), (0,1)),
        (PG.LakesideHall, PG.HALL_DOOR, "Petunia", (7,8), (1,0)),
    ]
    for room, door, clerk, target, facing in cases:
        for i, difficulty in enumerate(("easy", "normal", "hard", "veryhard", "imakooky")):
            count = 8 if room is PG.LakesideHall else 2*i
            pd = player.PlayerData(current_map_class=mapinfo.NeoContinent)
            pd.x, pd.y, pd.facing = door[0]*64, door[1]*64, "up"
            pd.event_flags.update(opening_cutscene=True, coins_x10=True, midpoint=True, neo_arrived=True,
                                  greeter_gift=True, difficulty=difficulty, credits_done=room is PG.LakesideHall)
            pd.beaten.update(island_medals)
            pd.beaten.update((leader,1) for leader in neo_leaders[:count])
            pd.coins = 30000
            player.write_save(pd)
            world = overworld.Context(screen, SimpleNamespace(game_phase="overworld"))
            pd = world.player_data

            def tick(n=20):
                for _ in range(n):
                    world.update([], elapsed_ms=17)

            def press(k):
                world.update([pygame.event.Event(pygame.KEYDOWN,key=k,mod=0,unicode="",scancode=0)], elapsed_ms=17)
                tick(5)

            class Held:
                def __init__(self,k):
                    self.k=k
                def __getitem__(self,k):
                    return k==self.k

            def walk(k, pos):
                with patch.object(pygame.key,"get_pressed",return_value=Held(k)):
                    for _ in range(200):
                        if world.player_character.rect.topleft == pos:
                            return
                        tick(1)
                raise AssertionError((world.player_character.rect.topleft,pos))

            tick(20)
            press(pygame.K_z)
            tick(30)
            assert isinstance(world.map_holder.current_map,room), (room, type(world.map_holder.current_map))
            instance=world.map_holder.current_map
            npc = next(n for n in world.current_npcs.current_npcs if n.name==clerk)
            assert npc.rect.topleft == ((target[0]+facing[0])*64, (target[1]+facing[1])*64)
            collision=world.inner_context.collision_manager.obstacles
            start=tuple(v//64 for v in world.player_character.rect.topleft)
            queue=deque([(start,[])])
            seen={start}
            route=None
            while queue:
                cur,path=queue.popleft()
                if cur==target:
                    route=path
                    break
                for dx,dy in dirs:
                    nxt=(cur[0]+dx,cur[1]+dy)
                    rect=pygame.Rect(nxt[0]*64,nxt[1]*64,64,64)
                    if nxt in seen or not instance.bg_image.get_rect().contains(rect) or any(r.colliderect(rect) for r in collision):
                        continue
                    seen.add(nxt)
                    queue.append((nxt,path+[(dirs[(dx,dy)],rect.topleft)]))
            assert route is not None, (clerk,"unreachable",start,target)
            for k,pos in route:
                walk(k,pos)
            # Turn into the clerk's occupied tile. No movement/overlap should occur.
            with patch.object(pygame.key,"get_pressed",return_value=Held(dirs[facing])):
                tick(5)
            assert world.player_character.rect.topleft == (target[0]*64,target[1]*64)
            assert world.player_character.facing_direction == {(1,0):"right",(-1,0):"left",(0,1):"down",(0,-1):"up"}[facing]
            overlay=[]
            make_shop=shop.Shop
            def capture(*args,**kwargs):
                result=make_shop(*args,**kwargs)
                overlay.append(result)
                return result
            with patch.object(shop,"Shop",capture):
                for _ in range(40):
                    if overlay: break
                    press(pygame.K_z)
            assert overlay and clerk in pd.event_flags["met_neo_outpost_clerks"], clerk
            s=overlay[0]
            assert s.clerk_name==clerk and s.counter_label==shop.NEO_OUTPOSTS[clerk][0].upper()+" COUNTER"
            baseline=make_shop(world.inner_context)
            assert [(x.value,x.enabled,x.label,x.right) for x in s.sets.entries]==[(x.value,x.enabled,x.label,x.right) for x in baseline.sets.entries]
            available=D.open_sets(pd.beaten)
            if count<8:
                locked = next(x for x in shop.SHOP_SETS if x not in available)
                for _ in range(list(shop.SHOP_SETS).index(locked)):
                    press(pygame.K_DOWN)
                assert s.set_id==locked
                press(pygame.K_z)
                assert s.mode=="sets" and pd.coins==30000
                for _ in range(list(shop.SHOP_SETS).index(locked)):
                    press(pygame.K_UP)
            sid = "base1" if count==0 else "neo"+str(count//2)
            for _ in range(list(shop.SHOP_SETS).index(sid)):
                press(pygame.K_DOWN)
            assert s.set_id==sid
            assert s.price("pack")==D.pack_price(sid,pd) and s.price("box")==D.box_price(sid,pd)
            old = sum(pd.card_pool.values())
            purchase = "box" if i%2 else "pack"
            cost=s.price(purchase)
            press(pygame.K_z)
            assert s.mode=="items"
            if purchase=="box": press(pygame.K_DOWN)
            press(pygame.K_z)
            assert s.mode=="confirm"
            press(pygame.K_z)
            assert s.mode=="opening" and pd.coins==30000-cost
            assert sum(pd.card_pool.values())==old+9*(D.BOX_PACKS if purchase=="box" else 1)
            restored=player.PlayerData()
            restored.load_json(player.read_save())
            assert restored.coins==pd.coins and restored.card_pool==pd.card_pool
            assert clerk in restored.event_flags["met_neo_outpost_clerks"]
            print("PASS",clerk,difficulty,count,sid,purchase,cost,flush=True)
    pygame.quit()

