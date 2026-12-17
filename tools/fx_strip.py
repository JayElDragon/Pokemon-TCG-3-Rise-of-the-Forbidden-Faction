"""Key frames of one attack animation side by side, for a quick look without playing a duel.

    python tools/fx_strip.py <kind> [kind ...]      e.g. colorless_bite colorless_sting
Writes tools/shots/fx/strip_<kind>.png (attacker below, target above).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

import attack_fx as AFX  # noqa: E402
import board_gbc as B  # noqa: E402
from tcg import cards as C  # noqa: E402

OPP = pygame.Rect(140, 84, 40, 55)
YOU = pygame.Rect(140, 142, 40, 55)
TICKS = [18, 21, 24, AFX.HIT, AFX.HIT + 2, AFX.HIT + 5, AFX.HIT + 8, AFX.HIT + 12]
out = os.path.join(ROOT, "tools", "shots", "fx")
os.makedirs(out, exist_ok=True)
cards = list(C.CARDS.values()) if isinstance(C.CARDS, dict) else list(C.CARDS)
mons = [c for c in cards if getattr(c, "attacks", None)][:2]
for kind in sys.argv[1:]:
    fx = AFX.AttackFX(kind, YOU, OPP, upward=True)
    crop = B.R((110, 60, 100, 150))
    strip = pygame.Surface((crop.w * len(TICKS), crop.h))
    for n, i in enumerate(TICKS):
        screen.fill((24, 32, 72))
        st = fx.state(i)
        o, y = OPP.move(st["shake"], st["shake_y"]), YOU.move(0, st["lunge"])
        B.face(screen, o, mons[0])
        fx.tint(screen, o, st)
        B.face(screen, y, mons[1])
        fx.draw(screen, i, o, y)
        strip.blit(screen, (n * crop.w, 0), crop)
        pygame.draw.line(strip, (255, 255, 255), (n * crop.w, 0), (n * crop.w, crop.h))
    pygame.image.save(strip, os.path.join(out, "strip_%s.png" % kind))
    print("wrote strip_%s.png" % kind)
