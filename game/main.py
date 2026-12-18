import asyncio
import os
import sys
import time

# the game loads everything from paths like "assets/..." next to this file: start there, also in
# the PC build (PyInstaller unpacks into sys._MEIPASS) and on Android
_here = os.environ.get("ANDROID_ARGUMENT") or getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
if os.path.isdir(_here):
    os.chdir(_here)

# Android: SDL turns the accelerometer into a joystick by default, and its gravity reads as the
# stick held down; the game has no use for it
os.environ.setdefault("SDL_ACCELEROMETER_AS_JOYSTICK", "0")
os.environ.setdefault("SDL_IOS_ORIENTATIONS", "LandscapeLeft LandscapeRight Portrait PortraitUpsideDown")   # SDL_HINT_ORIENTATIONS: the screen turns with the phone

import pygame
import numpy as np

pygame.init()
import display
if display.ANDROID:
    import android_paths
    android_paths.install()     # SDL reads relative paths from the APK, not the game's folder
screen = display.init()     # 640x576; display.py fits it to any window or phone screen
clock = pygame.time.Clock()

import audio
import achievements
import achievement_ui
import credits
import duel
import options
import overworld
import paddlewar
import controls
import player
import start_menu
import title_screen

class PhaseHandler:
    def __init__(self):
        self.game_phase = "overworld"
        self.set_duel_data()
        self.set_difficulty()
        self.won_last_duel=False
        self.last_duel_result=None
    
    def set_difficulty(self,difficulty="standard"):
        self.difficulty=difficulty
        
    def set_duel_data(self, **duel):
        """player_deck, opponent_deck (deck specs), opponent_name, portrait, background, difficulty."""
        self.duel = duel

    def set_game_phase(self, new_phase):
        self.game_phase = new_phase
        if self.game_phase=="duel":
            self.won_last_duel=False
            #currently unnecessary for story mode, but will become
            #necessary when adding duelling code
            #
            #if self.player_deck==[] or self.opponent_deck==[] or self.background_image==None:
            #    print("Error: duel information not loaded. Returning to overworld.")
            #    print(f"{self.player_deck=},{self.opponent_deck=},{self.background_image=}")
            #    self.game_phase = "overworld"

    def get_game_phase(self):
        #really only used for testing
        return self.game_phase

phase_handler = PhaseHandler()


options.load()
overworld_context=overworld.Context(screen,phase_handler)

paddlewar_context=paddlewar.Context(screen,phase_handler)

duel_context=duel.Context(screen,phase_handler)

credits_context=credits.Context(screen,phase_handler,overworld_context.player_data)

title_context=title_screen.Context(screen,phase_handler)
try:
    has_save=bool(player.read_save())
except Exception:
    has_save=False
start_menu_context=start_menu.Context(screen,phase_handler,title_context,overworld_context.player_data,has_save)
import boot_logo
boot_context=boot_logo.Context(screen,phase_handler)
phase_handler.set_game_phase("boot")       # the opening animation, then the title
controls.install()


def new_game():
    """New Game in the start menu: a fresh overworld (the old save stays until the game saves)."""
    global overworld_context, credits_context
    carry=start_menu_context.carry if start_menu_context.plus else None   # New Game+ (the slot's beaten game)
    overworld_context=overworld.Context(screen,phase_handler,fresh=True,hero_kind=start_menu_context.hero_kind,
                                       hero_name=start_menu_context.hero_name,carry=carry,
                                       difficulty=start_menu_context.difficulty)
    credits_context=credits.Context(screen,phase_handler,overworld_context.player_data)
    phase_handler.set_game_phase("overworld")


def load_slot():
    """Continue from the start menu: the game in the chosen save file (player.SLOT)."""
    global overworld_context, credits_context
    overworld_context=overworld.Context(screen,phase_handler)
    credits_context=credits.Context(screen,phase_handler,overworld_context.player_data)
    phase_handler.set_game_phase("overworld")


def quit_to_title():
    """Quit from the pause menu: back to the title, with the game as it is in the save file (user, 2026-12-16)."""
    global overworld_context, credits_context, title_context, start_menu_context
    overworld_context=overworld.Context(screen,phase_handler)
    credits_context=credits.Context(screen,phase_handler,overworld_context.player_data)
    title_context=title_screen.Context(screen,phase_handler)
    try:
        saved=bool(player.read_save())
    except Exception:
        saved=False
    start_menu_context=start_menu.Context(screen,phase_handler,title_context,overworld_context.player_data,saved)
    phase_handler.set_game_phase("title")


async def main():

    running = True
    previous_phase = None
    previous_frame = None
    deadline = time.perf_counter()
    frame_period = 1.0 / 60
    while running:
        now = time.perf_counter()
        elapsed_ms = None if previous_frame is None else (now - previous_frame) * 1000
        previous_frame = now
        phase_at_start = phase_handler.game_phase
        phase_handler.achievement_pd = overworld_context.player_data
        phase_handler.achievement_place = type(overworld_context.map_holder.current_map).__name__
        event_list=display.handle(controls.handle(display.unrotate(pygame.event.get())))
        for event in event_list:
            if event.type == pygame.QUIT:
                running = False

        if phase_handler.game_phase == "boot":
            boot_context.update(event_list)
            if phase_handler.game_phase == "title":
                event_list = []             # the press that skipped it does not also skip the title
        elif phase_handler.game_phase == "title":
            title_context.update(event_list)
        elif phase_handler.game_phase == "start_menu":
            start_menu_context.update(event_list)
        elif phase_handler.game_phase == "new_game":
            new_game()
        elif phase_handler.game_phase == "load_slot":      # Continue on another save file
            load_slot()
        elif phase_handler.game_phase == "quit_title":
            quit_to_title()
        elif phase_handler.game_phase == "overworld":
            overworld_context.update(event_list, elapsed_ms=elapsed_ms if previous_phase == "overworld" else None)
        elif phase_handler.game_phase == "duel":
            duel_context.update(event_list)
        elif phase_handler.game_phase == "paddlewar":
            paddlewar_context.update(event_list)
        elif phase_handler.game_phase == "credits":
            credits_context.update(event_list)
            if phase_handler.game_phase == "credits":
                credits_context.present_wide()
        audio.update(phase_handler, overworld_context, duel_context)
        if phase_handler.game_phase == "overworld":
            achievement_map = type(overworld_context.map_holder.current_map).__name__
            data = overworld_context.player_data
            if getattr(phase_handler,"_achievement_owner",None) is not data:
                phase_handler._achievement_owner = data
                achievements.sync(data,notify=False)
                achievements.enter_map(data,achievement_map)
            if achievement_map == "WanderingImakooky":
                import neo_places
                r = overworld_context.player_character.rect
                achievements.oasis(data,r.centerx//64,r.centery//64,neo_places.DESERT_WATER)
        want = display.take_canvas_request()
        display.set_canvas(duel_context.canvas if phase_handler.game_phase == "duel" else want)

        display.present(achievement_ui.toast if phase_handler.game_phase in ("overworld", "duel") else None)
        if display.ANDROID:
            # SDL's millisecond limiter rounds 60 Hz down to 16 ms. Pace
            # against fractional deadlines instead of drifting between vsyncs.
            deadline += frame_period
            after = time.perf_counter()
            if after - deadline > frame_period:
                deadline = after
            elif after < deadline:
                await asyncio.sleep(deadline - after)
        else:
            clock.tick(60)
        previous_phase = phase_at_start
        await asyncio.sleep(0)

    pygame.quit()
    return

asyncio.run(main())