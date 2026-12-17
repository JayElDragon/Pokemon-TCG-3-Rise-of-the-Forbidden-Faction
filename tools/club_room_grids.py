"""Hand-made walkable grids for the GB2 club lobbies and lounges -> game/club_rooms.py.

The first grids came from a floor-colour test (tools/make_club_rooms.py) that took every decorated floor
tile (emblems, the Fighting kanji, Rock's flagstones, Grass soil) for a wall: the user found "a LOT of
invisible walls". These are drawn by hand from the maps instead: only real furniture blocks.
Cells are 16 px of the map picture (64 px in the game). "#" blocked, "." free.

    python tools/club_room_grids.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLUBS = ("Fighting", "Fire", "Grass", "Lightning", "Psychic", "Rock", "Science", "Water")


def lounge(club):
    """16 x 15. Every lounge shares the GB2 layout: the L-shaped counter with the two receptionists at the
    top left, a planter, the PC and shelves on the top wall, a long planter, the club emblem on the floor
    (walkable), the duel table with four stools, a pot plant, and the door on the right wall at row 7."""
    g = [["." for _ in range(16)] for _ in range(15)]

    def block(xs, ys):
        for y in ys:
            for x in xs:
                g[y][x] = "#"
    block(range(16), (0, 1, 13, 14))              # top wall (PC, shelves) and bottom wall
    block((0, 15), range(15))                     # side walls
    block(range(1, 6), (2,))                      # behind the counter: the receptionists' side
    block(range(1, 8), (3,))                      # the counter and the planter at its end
    block((6, 7), (2,))                           # the counter's upright and the planter
    block(range(1, 5), (6,))                      # the long planter
    block((5, 6), (9, 10))                        # the duel table
    block((4, 7), (9, 10))                        # its stools
    block((1,), (11, 12))                         # pot plant, bottom left
    extra = {
        "Fighting": [((10, 11, 12), (9, 10, 11, 12))],                    # the boxing ring
        "Fire": [((14,), (5, 6, 8, 9, 11, 12))],                          # braziers and a plant
        "Grass": [((14,), (4, 5, 8, 9, 10, 11, 12))],                     # hedges on the right wall
        "Lightning": [((14,), (4, 5, 6, 8, 9, 10, 11, 12))],              # the lightning rods and a plant
        "Psychic": [((14,), (5, 6, 8, 9, 11, 12))],                       # lamps and a plant
        "Rock": [((12, 13, 14), (9, 10, 11, 12))],                        # the rock pile
        "Science": [((12, 13, 14), (9, 10)), ((14,), (11, 12))],          # the tanks and a plant
        "Water": [((13, 14), (9, 10, 11, 12)), ((12,), (9, 12))],         # the pool (its nook stays open)
    }
    for xs, ys in extra[club]:
        block(xs, ys)
    if club == "Science":                          # the Science lounge has no left stools
        g[9][4] = g[10][4] = "."
    g[7][15] = g[7][14] = "."                      # the door to the lobby
    return ["".join(r) for r in g]


def lobby(club):
    """10 x 9: walls round the edge, the way out at the bottom (cols 4-5), the door to the club hall at the
    top (cols 4-5) and the lounge door on the left at row 4. Row 1 holds each club's wall decoration."""
    g = [["." for _ in range(10)] for _ in range(9)]

    def block(xs, ys):
        for y in ys:
            for x in xs:
                g[y][x] = "#"
    block(range(10), (0, 7, 8))
    block((0, 9), range(9))
    sides = (1, 2, 3, 6, 7, 8)
    deco = {
        "Fighting": [(sides, (1,))],                                       # banners
        "Fire": [(sides, (1,))],                                           # braziers
        "Grass": [(sides, (1, 2))],                                        # flower planters
        "Lightning": [(sides, (1,))],                                      # the star wall
        "Psychic": [((3, 6), (1, 2))],                                     # two crystal lamps
        "Rock": [(sides, (1,)), ((1, 8), (2,))],                           # wall and two trees
        "Science": [((1, 2, 3, 6, 7, 8), (1,)), ((1, 2, 7, 8), (2,))],     # tanks and a machine
        "Water": [(sides, (1, 2))],                                        # aquariums
    }
    for xs, ys in deco[club]:
        block(xs, ys)
    for y in (0, 1, 7, 8):
        g[y][4] = g[y][5] = "."                    # top door and the way out
    g[4][0] = "."                                  # the lounge door
    return ["".join(r) for r in g]


def main():
    out = ['"""Walkable cells of the GB2 club lobbies and lounges (16 px cells of the map picture, "#" blocked).',
           'Drawn by hand in tools/club_room_grids.py (only real furniture blocks)."""', "", "ROOMS = {"]
    for club in CLUBS:
        for kind, rows in (("Lobby", lobby(club)), ("Lounge", lounge(club))):
            out.append("    (%r, %r): [" % (club, kind))
            out += ["        %r," % r for r in rows]
            out.append("    ],")
    out.append("}")
    open(os.path.join(ROOT, "game", "club_rooms.py"), "w", encoding="utf8").write("\n".join(out) + "\n")
    print("wrote game/club_rooms.py")


if __name__ == "__main__":
    main()
