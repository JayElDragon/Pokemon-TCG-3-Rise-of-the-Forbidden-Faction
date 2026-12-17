import sys, glob, os
from PIL import Image
from collections import Counter
GAME = sys.argv[1]
out = ['"""Walkable cells of the GB2 club lobbies and lounges (16 px cells, "#" blocked).',
       'Made by tools/make_club_rooms.py from the maps in tools/art_sources/gb2_club_maps."""', "", "ROOMS = {"]
for f in sorted(glob.glob("clean/*.png")):
    name = os.path.basename(f)[13:-4]          # Fighting_Lobby
    club, kind = name.split("_")
    im = Image.open(f).convert("RGB"); W, H = im.size
    blocks = {(bx, by): Counter(im.crop((bx*16, by*16, bx*16+16, by*16+16)).getdata())
              for by in range(H // 16) for bx in range(W // 16)}
    sig = Counter(tuple(sorted(c for c, _ in b.most_common(2))) for b in blocks.values())
    fl = set(sig.most_common(1)[0][0])
    cells = {}
    for k, b in blocks.items():
        s = sum(n for c, n in b.items() if c in fl) / 256
        cells[k] = "." if s > 0.97 else ("+" if s > 0.6 else "#")
    clean_floor = sum(v == "." for v in cells.values()) > 20
    grid = [["#" if cells[x, y] == "#" or (cells[x, y] == "+" and clean_floor) else "." for x in range(W // 16)]
            for y in range(H // 16)]
    if kind == "Lobby":
        grid = [["#" if cells[x, y] == "#" else "." for x in range(W // 16)] for y in range(H // 16)]
        for y in range(H // 16):
            for x in range(W // 16):
                if y < 2 or y > 6 or x in (0, 9): grid[y][x] = "#"
        if club == "Lightning":                                # the big lit circle is floor
            for y in range(2, 7):
                for x in range(1, 9): grid[y][x] = "."
        for y in range(2, 7): grid[y][4] = grid[y][5] = "."   # the path up the middle
        for x in range(0, 6): grid[4][x] = "."                # and to the lounge door
        if club == "Grass":     # the floor test picks the soil: open the whole inside but the planters
            for y in range(2, 7):
                for x in range(1, 9): grid[y][x] = "."
            for x in (1, 2, 3, 6, 7, 8): grid[2][x] = "#"
        for y in (3, 4):
            for x in (4, 5): grid[y][x] = "."          # the club emblem on the floor
        for y in (0, 1): grid[y][4] = grid[y][5] = "." # top door, to the club
        grid[4][0] = "."                               # left door, to the lounge
        for y in (7, 8): grid[y][4] = grid[y][5] = "." # the way out
    else:
        grid[7][15] = "."                              # the door to the lobby
        grid[7][14] = "."
    os.makedirs(os.path.join(GAME, "assets", "maps"), exist_ok=True)
    im.save(os.path.join(GAME, "assets", "maps", "%s %s.png" % (kind.lower(), club.lower())))
    out.append("    (%r, %r): [" % (club, kind))
    out += ["        %r," % "".join(r) for r in grid]
    out.append("    ],")
out.append("}")
open(os.path.join(GAME, "club_rooms.py"), "w", encoding="utf8").write("\n".join(out) + "\n")
print("\n".join(out))
