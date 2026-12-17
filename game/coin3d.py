"""A little 3D coin (user, 2026-12-16: "the coin toss looks like paper, make a mini 3D model with a real coin").

The coin is a gold disc with thickness: it turns end over end about its horizontal axis, so the face
shrinks to an ellipse, the milled edge shows as a band, the light slides across the metal and a glint
runs over the face. draw(surface, center, radius, angle, tilt) does it all; angle 0 shows heads, pi tails.
"""
import math
import os

import pygame

_FACES = {}
_EDGE_DARK = (92, 58, 8)
_EDGE = (176, 124, 28)
_EDGE_LIGHT = (240, 196, 84)


def _face(heads, size):
    """The coin's face at `size`: the picture in assets/coin, inside a raised gold rim."""
    key = (heads, size)
    if key in _FACES:
        return _FACES[key]
    path = os.path.join("assets", "coin", "coin_%s.png" % ("heads" if heads else "tails"))
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    pygame.draw.circle(surf, _EDGE_DARK, (c, c), c)
    pygame.draw.circle(surf, _EDGE_LIGHT, (c, c), c - 2)
    pygame.draw.circle(surf, _EDGE, (c, c), c - 5)
    try:
        img = pygame.image.load(path).convert_alpha()
        inner = int(size * 0.84)
        img = pygame.transform.smoothscale(img, (inner, inner))
        surf.blit(img, img.get_rect(center=(c, c)))
    except (pygame.error, FileNotFoundError):
        pygame.draw.circle(surf, (250, 210, 70) if heads else (200, 200, 214), (c, c), int(c * 0.82))
    # the raised rim: a light upper-left arc and a dark lower-right one
    pygame.draw.circle(surf, (255, 236, 150), (c, c), c - 1, 2, draw_top_left=True)
    pygame.draw.circle(surf, (120, 76, 10), (c, c), c - 1, 2, draw_bottom_right=True)
    _FACES[key] = surf
    return surf


def draw(s, center, radius, angle, tilt=0.0, glint=0.0):
    """The coin turned `angle` radians end over end (0 heads up, pi tails up), leaning `tilt` degrees,
    its centre at `center`. glint (0..1) runs a shine across the face."""
    size = radius * 2
    ca, sa = math.cos(angle), math.sin(angle)
    heads = ca >= 0
    fh = max(2, int(size * abs(ca)))                   # the face seen at a slant: an ellipse
    thick = max(3, int(radius * 0.18))                 # the coin's thickness, seen as the edge band
    band = int(thick * abs(sa)) + 1
    w, h = size + 8, size + thick * 2 + 8
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, cy = w // 2, h // 2
    # the edge: stacked ellipses from the back face to the front one, with the milling's ridges
    direction = 1 if sa * ca >= 0 else -1
    for k in range(band, 0, -1):
        y = cy + direction * k
        shade = 0.55 + 0.45 * (1 - k / max(1, band))
        col = tuple(int(v * shade) for v in _EDGE)
        r = pygame.Rect(0, 0, size, fh)
        r.center = (cx, y)
        pygame.draw.ellipse(surf, col, r)
        if k % 2 == 0:
            pygame.draw.ellipse(surf, _EDGE_DARK, r, 1)
    # the face, lit by how squarely it faces us
    face = pygame.transform.smoothscale(_face(heads, size), (size, fh))
    light = 0.62 + 0.38 * abs(ca)
    if light < 0.99:
        face = face.copy()
        v = int(255 * light)
        face.fill((v, v, v, 255), special_flags=pygame.BLEND_RGBA_MULT)
    fr = face.get_rect(center=(cx, cy))
    surf.blit(face, fr)
    # the glint: a bright band sweeping across the face (masked to the ellipse)
    g = (glint + (1 - abs(ca)) * 0.6) % 1.0
    if fh > 6:
        shine = pygame.Surface((size, fh), pygame.SRCALPHA)
        x = int(-size * 0.6 + g * size * 2.2)
        pygame.draw.polygon(shine, (255, 255, 230, 120), [(x, 0), (x + size // 5, 0), (x + size // 5 - fh // 2, fh),
                                                           (x - fh // 2, fh)])
        mask = pygame.Surface((size, fh), pygame.SRCALPHA)
        pygame.draw.ellipse(mask, (255, 255, 255, 255), mask.get_rect())
        shine.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        surf.blit(shine, fr.topleft)
    if tilt:
        surf = pygame.transform.rotozoom(surf, tilt, 1.0)
    s.blit(surf, surf.get_rect(center=center))


def shadow(s, center, radius, height):
    """The coin's shadow on the table: smaller and fainter the higher it is."""
    k = max(0.25, 1 - height / 320.0)
    w = int(radius * 2 * k)
    sh = pygame.Surface((w, max(6, int(w * 0.22))), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, int(150 * k)), sh.get_rect())
    s.blit(sh, sh.get_rect(center=center))
