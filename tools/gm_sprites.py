"""Krona's walking sprite (Grandmaster Stadium), hand-drawn at 16x16 in the game's three sprite colours
(black, skin, one accent): red spiky hair and a white headband on the body of a TCG2 sprite (row 72).
Gemini kept drawing it 16x22, so it is drawn here instead. Writes game/assets/npc sprites/neo/krona.png.

    python -I tools/gm_sprites.py     (from the project folder)
"""
import os

from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, 'game')
s = Image.open(os.path.join(GAME, 'assets', 'npc sprites', 'pokemon tcg2 sprites.png')).convert('RGBA')
C = {'#': (0,0,0,255), 'r': (240,40,72,255), 's': (240,216,192,255), '.': (0,0,0,0)}
def rows_of(i):
    f = s.crop((i*17+1, 72*17+1, i*17+17, 72*17+17)); out = []
    for y in range(16):
        out.append(''.join('.' if f.getpixel((x, y))[3] == 0 else '#' if f.getpixel((x, y))[:3] == (0,0,0)
                           else 'r' if f.getpixel((x, y))[:3] == (224,192,40) else 's' for x in range(16)))
    return out
O = [rows_of(i) for i in range(10)]
FRONT = ["....#..##..#....",
         "...#r##rr##r#...",
         ".#.#rrrrrrrr#.#.",
         "#r#rrrrrrrrrr#r#",
         "#rr#ssssssss#rr#",
         "#r############r#"] + O[1][6:]
BACK = ["....#..##..#....",
        "...#r##rr##r#...",
        ".#.#rrrrrrrr#.#.",
        "#r#rrrrrrrrrr#r#",
        "#rrssssssssssrr#",
        "#rrrrrrrrrrrrrr#",
        ".#rrrrrrrrrrrr#.",
        "..#rrrrrrrrrr#.."] + O[4][8:]
LEFT = ["......#..##.#...",
        ".....#r##rr#r#..",
        "....#rrrrrrrrr#.",
        "..##rrrrrrrrrr#.",
        "..#ssssssss#rrr#",
        "...#####r#rrrr#."] + O[6][6:]
def step(stand, orig): return ["................"] + stand[0:9] + orig[10:16]
F = [step(FRONT, O[0]), FRONT, step(FRONT, O[2]), step(BACK, O[3]), BACK, step(BACK, O[5]), LEFT, step(LEFT, O[7])]
F += [[r[::-1] for r in F[6]], [r[::-1] for r in F[7]]]
for k, f in enumerate(F):
    assert len(f) == 16 and all(len(r) == 16 for r in f), (k, [len(r) for r in f])
sheet = Image.new('RGBA', (170, 17), (0,0,0,0))
for k, f in enumerate(F):
    for y, r in enumerate(f):
        for x, ch in enumerate(r): sheet.putpixel((k*17+1+x, 1+y), C[ch])
sheet.save(os.path.join(GAME, 'assets', 'npc sprites', 'neo', 'krona.png'))
print('wrote krona.png')
