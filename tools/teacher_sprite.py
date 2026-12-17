"""Malinda's walking sprite as a teacher (post-game), drawn pixel by pixel to match her teacher
portrait: hair tied back in a low ponytail, no hairband, glasses, lavender cardigan over a white
blouse, dark skirt. Same layout as her GB3 sprite (10 frames of 16x16 with 1-pixel gaps: 3 facing
down, 3 facing up, 2 facing left, 2 facing right) and the same 4-colour Game Boy look.
Writes game/assets/npc sprites/neo/malinda_teacher.png.

    python tools/teacher_sprite.py
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "game", "assets", "npc sprites", "neo", "malinda_teacher.png")
PAL = {"k": (0, 0, 0, 255), "s": (241, 217, 195, 255), "p": (184, 160, 232, 255), "w": (255, 255, 255, 255)}

# 14 rows: head and body; legs are added per frame
FRONT = [
    ".....kkkkkk.....",
    "....kkkkkkkk....",
    "...kkkkkkkkkk...",
    "...kkkkkkkkkk...",
    "...kskksskksk...",     # glasses: the top of the frames under the blunt bangs
    "...kswksskwsk...",     # lenses (a white glint) round the eyes
    "...kssssssssk...",
    "....kssssssk....",
    "...kppwsswppk...",     # white collar
    "..kppppwwppppk..",     # lavender cardigan open over the blouse
    "..kpkppwwppkpk..",
    "..kspkpwwpkpsk..",
    "...kkkkkkkkkk...",     # dark skirt
    "...kkkkkkkkkk...",
]
BACK = [
    ".....kkkkkk.....",
    "....kkkkkkkk....",
    "...kkkkkkkkkk...",
    "...kkkkkkkkkk...",
    "...kkkkkkkkkk...",
    "....kkkkkkkk....",
    ".....kkppkk.....",     # the hair tie
    "....ksskkssk....",     # neck either side of the ponytail
    "...kpppkkpppk...",
    "..kppppkkppppk..",
    "..kppppkkppppk..",
    "..ksppppppppsk..",
    "...kkkkkkkkkk...",
    "...kkkkkkkkkk...",
]
LEFT = [
    ".....kkkkk......",
    "....kkkkkkk.....",
    "...kkkkkkkkk....",
    "..kkkkkkkkkk....",
    "..ksssskkkkk....",
    "..kwkksskkkkk...",
    "..ksksskkkkkkk..",
    "...ksssskkkpkkk.",
    "....ksskkk.kkk..",
    "....kpwppk..k...",
    "....kpwpppk.....",
    "....kspppkk.....",
    "....kkkkkkk.....",
    "....kkkkkkk.....",
]

LEGS_FRONT = ["....kkk.........", ".....kk..kk.....", ".........kkk...."]
LEGS_BACK = [".....kk.........", ".....kk..kk.....", ".........kk....."]
LEGS_LEFT = [".....kkkk.......", "....kk..kkk....."]


def frame(body, legs, up):
    """up: the step frame is one pixel higher, with the skirt row repeated."""
    rows = (body + [body[-1]] if up else ["." * 16] + body) + [legs]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), rows
    return rows


def mirror(rows):
    return [r[::-1] for r in rows]


FRAMES = [frame(FRONT, LEGS_FRONT[0], False), frame(FRONT, LEGS_FRONT[1], True), frame(FRONT, LEGS_FRONT[2], False),
          frame(BACK, LEGS_BACK[0], False), frame(BACK, LEGS_BACK[1], True), frame(BACK, LEGS_BACK[2], False),
          frame(LEFT, LEGS_LEFT[0], True), frame(LEFT, LEGS_LEFT[1], False)]
FRAMES += [mirror(FRAMES[6]), mirror(FRAMES[7])]

if __name__ == "__main__":
    strip = Image.new("RGBA", (170, 17), (0, 0, 0, 0))
    for i, rows in enumerate(FRAMES):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in PAL:
                    strip.putpixel((i * 17 + 1 + x, 1 + y), PAL[ch])
    strip.save(OUT)
    print("wrote", OUT)
