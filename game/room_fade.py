"""A short fade between rooms (user, 2026-12-16: going through a door must not be so abrupt).

map_helpers.reload_map calls start() with the screen as it was just before the map changed; the overworld
calls draw() after it has drawn the new room. The old room darkens for OUT ms, then the new one comes up out
of black for IN ms. The game keeps running underneath, so nothing waits.
"""
import pygame

OUT, IN = 140, 220
_state = {"t0": None, "snap": None}


def start(screen):
    _state["t0"] = pygame.time.get_ticks()
    _state["snap"] = screen.copy()


def active():
    return _state["t0"] is not None


def draw(screen):
    t0 = _state["t0"]
    if t0 is None:
        return
    dt = pygame.time.get_ticks() - t0
    if dt >= OUT + IN:
        _state["t0"] = _state["snap"] = None
        return
    shade = pygame.Surface(screen.get_size())
    shade.fill((0, 0, 0))
    if dt < OUT:
        snap = _state["snap"]
        if snap is not None and snap.get_size() == screen.get_size():
            screen.blit(snap, (0, 0))
        a = int(255 * dt / OUT)
    else:
        a = int(255 * (1 - (dt - OUT) / IN))
    shade.set_alpha(max(0, min(255, a)))
    screen.blit(shade, (0, 0))
