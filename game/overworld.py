'''Note: I use several singleton classes because I replace variables in-
place a lot, and if I try to manually change it, Python sometimes breaks
the connection to the replaced object.

Instead, I wrap the variable in a class and call class functions to replace
the variable without breaking the connections to the wrapper object.'''

import pygame
import os
import overworld_event_managers as oem
import characters
import ui
import map_managers
import mapinfo
import player
import numpy as np
import animation
import cutscenes
import key_mappings

class TempExitList():
    '''called when the player moves into a new map, so I'm not 
    instantiating the trigger class 60 times a second.'''
    def __init__(self,map_holder,player_character):
        temp_list=[]
        triggers=getattr(map_holder.current_map,"step_triggers",[])
        
        for trigger in triggers:
            temp_list.append(trigger())
        self.temp_list=temp_list

class MovementLock():
    def __init__(self,locked=False):
        self.locked=locked
    
    def __bool__(self):
        if self.locked:
            return True
        else:
            return False
    
    def lock(self):
        self.locked=True
        
    def unlock(self):
        self.locked=False

class CurrentNPCs:
    def __init__(self,screen,current_map_class,current_dialogue,overworld_event_manager,map_input_lock,player_character,player_data):
        self.current_dialogue=current_dialogue
        self.overworld_event_manager=overworld_event_manager
        self.map_input_lock=map_input_lock
        self.player_character=player_character
        self.spritesheet_yellow=characters.spritesheet_yellow
        self.spritesheet_crystal=characters.spritesheet_crystal
        self.spritesheet_tcg2=characters.spritesheet_tcg2
        self.screen=screen
        self.player_data=player_data
        self.reset(current_map_class)

    def reset(self,current_map_class):
        self.current_npcs=[]
        for npc in getattr(current_map_class(),"npcs",[]):
            if npc not in self.player_data.removed_npcs:
                n = npc()
                if hasattr(n, "place"):          # an NPC whose spot depends on the story
                    n.place(self.player_data)
                self.current_npcs.append(n)

    def add_new_temp_npc(self,npc):
        self.current_npcs.append(npc())


class InnerContext:
    def __init__(self,map_holder,player_character,event_list,screen,map_input_lock,current_dialogue,temp_exit_list,event_manager,collision_manager,current_npcs,phase_handler,player_data,animation_manager,camera):
        self.map_holder=map_holder
        self.player_character=player_character
        self.event_list=event_list
        self.screen=screen
        self.map_input_lock=map_input_lock
        self.current_dialogue=current_dialogue
        self.temp_exit_list=temp_exit_list
        self.event_manager=event_manager
        self.collision_manager=collision_manager
        self.current_npcs=current_npcs
        self.phase_handler=phase_handler
        self.player_data=player_data
        self.prevent_step_trigger=False
        self.animation_manager=animation_manager
        self.camera=camera
        
    def disable_prevent_step_trigger(self):
        self.prevent_step_trigger = False

    def perceptual_greyscale(self,surface):
        """Convert a surface to greyscale efficiently using numpy and preserve transparency."""
        arr = pygame.surfarray.pixels3d(surface)
        alpha = pygame.surfarray.pixels_alpha(surface)

        grey = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]).astype(np.uint8)
        grey_arr = np.stack((grey, grey, grey), axis=-1)

        grey_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        pygame.surfarray.blit_array(grey_surface, grey_arr)
        pygame.surfarray.pixels_alpha(grey_surface)[:] = alpha

        return grey_surface

class Camera:
    def __init__(self,collision_manager,player_character):
        self.x_offset=0
        self.y_offset=0
        self.x_offset_offset=0
        self.y_offset_offset=0
        self.collision_manager=collision_manager
        self.player_character=player_character

    def update(self, player_offset=(0, 0)):
        dx, dy = player_offset
        self.x_offset = -max(0, min(self.collision_manager.background_image.get_width() - 640, self.player_character.rect.centerx + dx - 320))
        self.y_offset = -max(0, min(self.collision_manager.background_image.get_height() - 576, self.player_character.rect.centery + dy - 288))
        self.x_offset+=self.x_offset_offset
        self.y_offset+=self.y_offset_offset

    def offset_offset_reset(self):
        self.x_offset_offset=0
        self.y_offset_offset=0
    

class Context:
    def __init__(self,screen,phase_handler,fresh=False,hero_kind=None,hero_name=None,carry=None,difficulty=None):

        self.player_data=player.PlayerData(current_map_class=mapinfo.MasonCenter)
        saved=None
        try:
            saved=None if fresh else player.read_save()   # fresh: New Game from the start menu
        except Exception as e:
            print("could not read save:", e)
        if saved:
            self.player_data.load_json(saved)
            if self.player_data.current_map_class.__name__ == "WanderingImakooky":
                import neo_places
                neo_places.recover_desert_save(self.player_data)
        self.pause_menu=None
        if fresh and hero_kind:                 # New Game: the protagonist picked in the start menu
            import hero
            self.player_data.hero = hero_kind
            self.player_data.player_name = hero_name or hero.HEROES[hero_kind]["name"]
        if fresh:                               # the difficulty picked on the start menu
            self.player_data.event_flags["difficulty"] = difficulty or "normal"
            self.player_data.event_flags["starter_difficulty"] = difficulty or "normal"
            import economy
            self.player_data.coins = economy.starting_coins(self.player_data)
            import achievements
            achievements.start_campaign(self.player_data)
        if fresh and carry is not None:         # New Game+: every card collected, Unlimited mode still there
            self.player_data.card_pool = dict(carry.card_pool)
            for f in ("unlimited", "forbidden_gift"):
                self.player_data.event_flags[f] = bool(carry.event_flags.get(f))
            self.player_data.event_flags["ng_plus"] = int(carry.event_flags.get("ng_plus", 0) or 0) + 1
        import ff_base
        import hero
        ff_base.PD = self.player_data   # the FF Base rooms read what is already done
        import options
        options.UNLOCKED = bool(self.player_data.event_flags.get("unlimited"))   # Unlimited mode, after the credits
        import neo_flight
        neo_flight.PD = self.player_data
        import difficulty as _difficulty
        _difficulty.PD = self.player_data
        hero.PD = self.player_data      # and everything that shows the protagonist

        self.screen=screen
        self.starting_map_class=self.player_data.current_map_class
        #self.starting_map_class=mapinfo.TestMap

        self.pc_sprite = hero.sprites(self.player_data)

        #self.player_character=characters.Player(448,640+192, self.pc_sprite,"up")
        px,py=(self.player_data.x,self.player_data.y) if self.player_data.x is not None else (448,832)
        self.player_character=characters.Player(px,py, self.pc_sprite,self.player_data.facing or "up")

        self.map_holder=map_managers.CurrentMapContainer(self.starting_map_class)

        self.current_dialogue=ui.Dialogue(self.screen,"")

        self.temp_exit_list=TempExitList(self.map_holder,self.player_character)
         
        self.map_input_lock=MovementLock()

        self.overworld_event_manager = oem.OverworldEventManager(self.map_input_lock)

        self.event_list=[]

        self.current_npcs=CurrentNPCs(self.screen,self.starting_map_class,self.current_dialogue,self.overworld_event_manager,self.map_input_lock,self.player_character,self.player_data)

        self.collision_manager=map_managers.CollisionManager(self.map_holder.current_map.bg_image, self.player_character,self.screen,self.current_dialogue,self.overworld_event_manager,self.map_input_lock,obstacles=self.map_holder.current_map.obstacles,npcs=self.current_npcs)

        self.animation_manager=animation.AnimationManager()

        self.camera=Camera(self.collision_manager,self.player_character)

        self.inner_context=InnerContext(self.map_holder,self.player_character,self.event_list,self.screen,self.map_input_lock,self.current_dialogue,self.temp_exit_list,self.overworld_event_manager,self.collision_manager,self.current_npcs,phase_handler,self.player_data,self.animation_manager,self.camera)

        if self.player_data.currently_greyscale:
            self.map_holder.current_map.bg_image.blit(self.inner_context.perceptual_greyscale(self.map_holder.current_map.bg_image),(0,0))

        if not self.player_data.event_flags["opening_cutscene"]:
            cutscenes.opening_cutscene_events(self.inner_context)
            self.player_data.event_flags["opening_cutscene"]=True

    def update(self, event_list, *, elapsed_ms=None):
        if elapsed_ms is None:
            self._render_fraction = 1.0
            self._movement_fraction = 0.0
            self._motion_segment = None
            ticks = 1
        else:
            # Keep the original 60 Hz walking pace even when Android can only
            # draw 30 or 20 frames per second. Don't catch up after a long stall.
            # This frame draws before its gameplay ticks. Use the last
            # completed segment and the fraction that belongs to it.
            self._render_fraction = getattr(self, "_movement_fraction", 0.0)
            budget = self._render_fraction + min(100.0, max(0.0, elapsed_ms)) * 0.06
            ticks = int(budget + 1e-9)
            self._movement_fraction = max(0.0, budget - ticks)
        self._update(event_list, ticks)
        import neo_clubs
        import ending
        if neo_clubs.greyscale_room(self.map_holder.current_map) or ending.GREY:
            import map_fx
            map_fx.apply(self.screen, neo_clubs.grey_screen)   # the Colorless Club, and the ending's flashback: all grey

    def _player_render_offset(self):
        segment = getattr(self, "_motion_segment", None)
        if segment is None or self.map_input_lock:
            return (0, 0)
        room, start, end = segment
        if self.map_holder.current_map is not room or self.player_character.rect.topleft != end:
            return (0, 0)  # never tween a teleport, doorway or scripted move
        alpha = getattr(self, "_render_fraction", 1.0)
        return (round((start[0] - end[0]) * (1.0 - alpha)),
                round((start[1] - end[1]) * (1.0 - alpha)))

    def _draw_wide(self, player_offset=(0, 0)):
        """On a screen wider than the picture: the same map and characters, wider, for the sides."""
        import display
        import neo_flight
        wide = display.wide_surface()
        if wide is None:
            return
        extra = (wide.get_width() - display.W) // 2
        ox = self.camera.x_offset + self.camera.x_offset_offset + extra
        oy = self.camera.y_offset + self.camera.y_offset_offset
        bg = self.collision_manager.background_image
        import overworld_paths
        if overworld_paths.handles(self.inner_context):
            # Keep the wide-view sea in sync with the animation inside the map.
            map_name = type(self.map_holder.current_map).__name__
            if map_name == "NeoContinent":
                import map_anim
                tile = map_anim.neo_sea_border_tile()
            elif map_name == "TcgIsland" and not self.player_data.currently_greyscale:
                import map_anim
                tile = map_anim.island_sea_border_tile(bg)
            else:
                tile = bg.subsurface((0, 0, 64, 64))
            for y in range((oy % 64) - 64, display.H, 64):
                for x in range((ox % 64) - 64, wide.get_width(), 64):
                    wide.blit(tile, (x, y))
        else:
            wide.fill((0, 0, 0) if isinstance(self.map_holder.current_map, neo_flight.PlaneCabinNight)
                      else display.BORDER)
        wide.blit(bg, (ox, oy))
        if not self.player_data.currently_greyscale:
            import map_anim
            map_anim._tick[0] -= 1          # the same frame as the picture in the middle
            map_anim.draw(wide, self.map_holder.current_map, ox, oy)
        for npc in self.current_npcs.current_npcs:
            npc.sprite.draw(wide, ox, oy, self.inner_context)
        overworld_paths.draw_player(wide, ox, oy, self.inner_context, player_offset)
        self.animation_manager.draw(wide, extra)
        wide.blit(self.screen, (extra, 0), pygame.Rect(0, 0, display.W, display.H))   # what is on the picture already
        display.show_wide()

    def _update(self, event_list, movement_ticks=1):
        self.event_list[:]=event_list
        for event in self.event_list:
            if event.type == pygame.QUIT:
                running = False
        
        self.animation_manager.update()
        
        player_offset = self._player_render_offset()
        self.camera.update(player_offset)
        self.screen.blit(self.collision_manager.background_image, (self.camera.x_offset+self.camera.x_offset_offset, self.camera.y_offset+self.camera.y_offset_offset))
        if not self.player_data.currently_greyscale:
            import map_anim
            map_anim.draw(self.screen, self.map_holder.current_map, self.camera.x_offset+self.camera.x_offset_offset, self.camera.y_offset+self.camera.y_offset_offset)

        for npc in self.current_npcs.current_npcs:
            # NPCs walk in place, as in the original; one marked `still` (Malinda in the opening) stands still
            # (user, 2026-12-16)
            sp = npc.sprite
            if not sp.pixels_remaining and not getattr(sp, "still", False):
                sp.walk_in_place()
            elif not sp.pixels_remaining:
                d = getattr(sp, "facing_direction", "down")
                if sp.image in (getattr(sp, "walking_%s_1" % d, None), getattr(sp, "walking_%s_2" % d, None)):
                    sp.image = getattr(sp, "facing_" + d, sp.image)     # off the mid-step frame
            npc.sprite.draw(self.screen,self.camera.x_offset+self.camera.x_offset_offset, self.camera.y_offset+self.camera.y_offset_offset,self.inner_context)
        
        keys = pygame.key.get_pressed()
        
        import overworld_paths
        overworld_paths.draw_player(self.screen, self.camera.x_offset+self.camera.x_offset_offset,
                                    self.camera.y_offset+self.camera.y_offset_offset, self.inner_context, player_offset)

        self.animation_manager.draw()
        self._draw_wide(player_offset)

        import neo_flight
        neo_flight.draw_world(self)      # the nightmare's cabin effect
        import display
        import room_fade
        room_fade.draw(self.screen, display.wide_frame())

        if self.pause_menu:
            self.pause_menu.update(self.event_list)
            if not self.pause_menu.open:
                self.pause_menu=None
                import audio
                audio.sfx("close")
                self.map_input_lock.unlock()
            return

        if not self.map_input_lock and not self.player_character.pixels_remaining:
            for event in self.event_list:
                if event.type==pygame.KEYDOWN and key_mappings.is_key(event.key,"start"):
                    import pause_menu
                    self.pause_menu=pause_menu.PauseMenu(self.screen,self.inner_context)
                    import audio
                    audio.sfx("open")
                    self.map_input_lock.lock()
                    return

        origin = self.map_holder.current_map
        island = overworld_paths.handles(self.inner_context)
        pc = self.player_character
        for i in range(movement_ticks):
            if self.map_input_lock:
                break
            start = pc.rect.topleft
            if island:
                overworld_paths.update(self.inner_context, keys)
            else:
                pc.move = characters.WALK_SPEED     # never inherit the faster island road pace
                pc.process_input(keys)
                pc.move_character(pc.pixels_remaining > 0 or self.collision_manager.can_move())
            end = pc.rect.topleft
            if self.map_holder.current_map is not origin:
                break
            moved = abs(end[0] - start[0]) + abs(end[1] - start[1])
            self._motion_segment = (origin, start, end) if 0 < moved <= 2 * characters.WALK_SPEED else None
            if i < movement_ticks - 1 and not pc.pixels_remaining:
                # A doorway reached between two rendered frames still gets its step trigger.
                map_managers.check_step_on_object(self.inner_context)
                if self.map_holder.current_map is not origin:
                    break

        if self.map_holder.current_map is origin:
            map_managers.check_all_interactions(self.inner_context)
        if self.map_holder.current_map is not origin:
            self._movement_fraction = 0.0
            self._motion_segment = None

        self.overworld_event_manager.run_next_event()
