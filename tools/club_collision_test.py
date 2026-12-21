"""Club furniture and mixed floor/door tiles must not create invisible walls."""
import os
from pathlib import Path
from types import SimpleNamespace as NS
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "game"))
os.chdir(ROOT / "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
pygame.init()
screen = pygame.display.set_mode((640, 576))

import club_rooms
import mapinfo
from map_managers import CollisionManager

TILE = 64
CLUBS = ("Fighting", "Fire", "Grass", "Lightning", "Psychic", "Rock", "Science", "Water")
NORTH_OPEN = {"Fighting", "Fire", "Grass", "Lightning", "Rock", "Science"}
RIGHT_OPEN = {"Fire", "Lightning", "Psychic"}
DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def can_step(room, start, direction, npcs=None):
    c = NS(rect=pygame.Rect(start[0]*TILE, start[1]*TILE, TILE, TILE))
    for d in DIRECTIONS:
        setattr(c, d + "_command", d == direction)
    mgr = CollisionManager(room.bg_image, c, screen, None, None, None,
                           obstacles=list(room.obstacles), npcs=npcs)
    return mgr.can_move()


def main():
    changed = 0
    for club in CLUBS:
        lobby_cls = getattr(mapinfo, club + "ClubLobby")
        lounge_cls = getattr(mapinfo, club + "ClubLounge")
        lobby, lounge = lobby_cls(), lounge_cls()
        assert can_step(lobby, (1, 3), "left"), (club, "left threshold is blocked")
        assert not can_step(lobby, (0, 3), "left")
        assert not can_step(lobby, (1, 5), "left"), (club, "solid wall below left door")
        for x in [3, 6]:
            assert can_step(lobby, (4 if x == 3 else 5, 1),
                            "left" if x == 3 else "right") == (club in NORTH_OPEN)
        assert can_step(lounge, (13, 6), "right"), (club, "inner edge of right threshold")
        assert can_step(lounge, (14, 6), "right"), (club, "right threshold")
        assert not can_step(lounge, (15, 6), "right")
        assert not can_step(lounge, (14, 8), "right"), (club, "solid wall below right door")
        for x, approach in ((4, (3, "right")), (7, (8, "left"))):
            for y in (9, 10):
                assert can_step(lounge, (approach[0], y), approach[1]), (club, x, y, "stool")
                assert not can_step(lounge, (x, y), approach[1]), (club, x, y, "duel table")
            occupant=NS(sprite=NS(rect=pygame.Rect(x*TILE,9*TILE,TILE,TILE)))
            assert not can_step(lounge, (approach[0], 9), approach[1], NS(current_npcs=[occupant]))
        # Confirm the live collision map changed only at the reference-approved tiles.
        for kind, room in (("Lobby", lobby), ("Lounge", lounge)):
            base = club_rooms.ROOMS[club, kind]
            allow = {(0, 3)} | ({(3, 1), (6, 1)} if club in NORTH_OPEN else set()) if kind == "Lobby" else (
                {(15, 6)} | ({(14, 6)} if club in RIGHT_OPEN else set()) |
                {(x, y) for x in (4, 7) for y in (9, 10)})
            for y, row in enumerate(base):
                for x, char in enumerate(row):
                    hit = any(r.collidepoint(x*TILE+32, y*TILE+32) for r in room.obstacles)
                    assert hit == (char == "#" and (x, y) not in allow), (club, kind, x, y)
                    changed += char == "#" and (x, y) in allow
        lobby_to_lounge = [e() for e in lobby.step_triggers[:3] if e().replacement_map == lounge_cls][0]
        lounge_to_lobby = lounge.step_triggers[0]()
        assert lounge_to_lobby.replacement_map == lobby_cls
        assert lobby_to_lounge.rect.topleft == (0, 4*TILE)
        assert lounge_to_lobby.rect.topleft == (15*TILE, 7*TILE)
        assert can_step(lobby, (1, 4), "left") and can_step(lounge, (14, 7), "right")
        assert can_step(lobby, (4, 1), "up") and can_step(lobby, (4, 7), "down")
    assert changed == 61, changed
    print(f"PASS: {changed} precise collision fixes across 16 club maps; chairs, both thresholds, transitions, tables, walls, and NPC collisions.")


if __name__ == "__main__":
    main()

