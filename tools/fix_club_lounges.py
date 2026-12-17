"""Repairs after the NPCs were erased: what they stood on comes back from an intact copy."""
from PIL import Image
def box_pixels(b):
    return [(x, y) for y in range(b[1], b[1] + 16) for x in range(b[0], b[0] + 16)]
# Water lounge
p = 'clean/TCG_GB2_Club_Water_Lounge.png'
im = Image.open(p).convert('RGB'); px = im.load()
lob = Image.open('recv/TCG_GB2_Club_Water_Lobby.png').convert('RGB'); lb = lob.load()
for (x, y) in box_pixels((128, 96)):                      # the emblem: the lobby has the same one
    if 112 <= x < 144 and 104 <= y < 136:
        px[x, y] = lb[x - 48, y - 48]
for (x, y) in box_pixels((64, 144)):                      # the stool: as its twin on the right
    px[x, y] = px[x + 48, y]
for (x, y) in box_pixels((192, 176)):                     # the nook in the pool: floor, as just above
    px[x, y] = px[x, y - 8]
im.save(p)
# Psychic lounge: the eye emblem, mirrored from its intact side
p = 'clean/TCG_GB2_Club_Psychic_Lounge.png'
im = Image.open(p).convert('RGB'); px = im.load()
orig = Image.open('recv/TCG_GB2_Club_Psychic_Lounge.png').convert('RGB'); op = orig.load()
bad = set(box_pixels((112, 96))) | set(box_pixels((128, 128)))
for (x, y) in sorted(bad):
    if 112 <= x < 144 and 104 <= y < 136:
        mx = 112 + 143 - x
        if (mx, y) not in bad:
            px[x, y] = op[mx, y]
        else:
            my = 104 + 135 - y
            px[x, y] = op[x, my] if (x, my) not in bad else op[mx, my]
im.save(p)
