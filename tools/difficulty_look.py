"""Pictures of the save files, the difficulty list and the title marks (2026-12-16), with throwaway saves.
Run with HOME pointing at a scratch folder: it writes save files there."""
import json, os, sys, time
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, ".")
import pygame
pygame.init()
screen = pygame.display.set_mode((640, 576))
import player, difficulty
OUT = os.path.join(ROOT, "tools", "shots", "difficulty")
os.makedirs(OUT, exist_ok=True)
for i in range(player.SLOTS):
    if os.path.exists(player.slot_path(i)):
        os.remove(player.slot_path(i))
specs = {0: ("JAY", "normal", False), 2: ("MISTY", "veryhard", True), 3: ("BROCK", "imakooky", True)}
for i, (name, d, done) in specs.items():
    pd = player.PlayerData()
    pd.player_name = name
    pd.event_flags["difficulty"] = d
    if done:
        pd.event_flags["credits_done"] = True
        pd.event_flags["cleared_" + d] = True
    pd.card_pool = {"base1-4": 3, "base1-58": 2}
    player.write_save(pd, i)
with open(difficulty._marks_file(), "w") as f:
    json.dump({"cleared": True, "veryhard": True, "imakooky": True}, f)
player.use_slot(0)

class PH:
    game_phase = "start_menu"
    def set_game_phase(self, p): self.game_phase = p
import title_screen, start_menu
title = title_screen.Context(screen, PH())
title.t0 = time.time() - 30
title.started = time.time() - 30 if hasattr(title, "started") else None
pd = player.PlayerData(); pd.load_json(player.read_save(0))
sm = start_menu.Context(screen, PH(), title, pd, True)
sm.t0 = time.time() - 5

def shot(name):
    sm.draw()
    pygame.image.save(screen, os.path.join(OUT, name + ".png"))

sm.open_slots("continue"); shot("slots_continue")
sm.mode = "slotmenu"; shot("slot_menu")
sm.open_slots("new"); sm.slot_index = 1; sm.take_slot(1); shot("difficulty")
sm.diff_index = 4; shot("difficulty_imakooky")
print("ok", OUT)

# the title with both marks: a GIF over a few credit turns (Imakooky? takes every third)
from PIL import Image
frames = []
T0 = title_screen.T_FAN + 2 * title_screen.CREDIT_HOLD - 0.6
for k in range(int(3.2 * 15)):
    t = T0 + k / 15.0
    title.draw(t)
    big = pygame.transform.scale(title.canvas, (480, 432))
    frames.append(Image.frombytes("RGB", big.get_size(), pygame.image.tobytes(big, "RGB")))
frames[0].save(os.path.join(OUT, "title_marks.gif"), save_all=True, append_images=frames[1:], duration=66, loop=0)
frames[20].save(os.path.join(OUT, "title_marks.png"))
print("title ok")
