"""Records the title screen (game/title_screen.py) as tools/shots/title_gif/title.gif: the whole
opening, several seconds of the finished screen, then START and the dither out to white.

The GIF takes the game's own 160x144 picture at its 30 frames a second, blown up x3 with
nearest neighbour (so every pixel stays square). Also writes frame_<seconds>.png stills at x4.

    python tools/title_gif.py
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import key_mappings as K  # noqa: E402
import title_screen as TS  # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots", "title_gif")
STILLS = (0.3, 0.8, 1.2, 1.9, 2.05, 2.9, 3.25, 3.7, 4.36, 5.2, 6.0, 7.5, 9.0)
IDLE = 10.5                     # seconds of the finished screen before START


class PhaseHandler:
    game_phase = "title"

    def set_game_phase(self, p):
        self.game_phase = p


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith("frame_"):
            os.remove(os.path.join(OUT, f))
    ph = PhaseHandler()
    ts = TS.Context(screen, ph)
    frames, seen = [], -1
    pressed = False
    t0 = time.time()
    while ph.game_phase == "title" and time.time() - t0 < 30:
        events = []
        if not pressed and time.time() - t0 > TS.T_READY + IDLE:
            events = [pygame.event.Event(pygame.KEYDOWN, key=K.START[0])]
            pressed = True
        ts.update(events)
        if ts.frame_no != seen:
            seen = ts.frame_no
            frames.append((seen, Image.frombytes("RGB", (TS.W, TS.H), pygame.image.tobytes(ts.canvas, "RGB"))))
        time.sleep(0.002)
    assert ph.game_phase == "overworld", ph.game_phase
    # one picture per animation frame; a skipped frame (slow machine) just lasts longer
    imgs, durs = [], []
    for k, (n, im) in enumerate(frames):
        nxt = frames[k + 1][0] if k + 1 < len(frames) else n + 15
        imgs.append(im.resize((TS.W * 3, TS.H * 3), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=128))
        durs.append(int(round((nxt - n) * 1000 / TS.FPS)))
    path = os.path.join(OUT, "title.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=durs, loop=0, disposal=1)
    print("title.gif", len(imgs), "frames", os.path.getsize(path) // 1024, "KB",
          "skipped", sum(1 for d in durs[:-1] if d > 40))
    for s in STILLS:
        n = int(s * TS.FPS)
        best = min(frames, key=lambda f: abs(f[0] - n))[1]
        best.resize((TS.W * 4, TS.H * 4), Image.NEAREST).save(os.path.join(OUT, "frame_%05.2f.png" % s))


if __name__ == "__main__":
    main()
