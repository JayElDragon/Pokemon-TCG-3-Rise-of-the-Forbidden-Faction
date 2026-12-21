"""Emerald pixel font with an optional heavier stroke and identical text metrics."""
import pygame

BOLD = False


def set_bold(value):
    global BOLD
    BOLD = bool(value)


class Font:
    """Keep size(), line height and alignment unchanged between text weights."""

    def __init__(self, path, point_size):
        self._font = pygame.font.Font(path, point_size)
        self._stroke = 2 if point_size >= 40 else 1

    def __getattr__(self, name):
        return getattr(self._font, name)

    def render(self, text, antialias, color, background=None):
        if not BOLD or not text:
            return self._font.render(text, antialias, color, background)
        # Use the existing glyph bitmap and widen strokes horizontally; unlike
        # SDL_ttf synthetic bold this neither changes spacing nor blurs pixels.
        ink = self._font.render(text, antialias, color)
        width, height = ink.get_size()
        if not width or not height:
            return self._font.render(text, antialias, color, background)
        out = pygame.Surface((width, height), pygame.SRCALPHA)
        if background is not None:
            out.fill(background)
        for x in range(self._stroke, -1, -1):
            out.blit(ink, (x, 0))
        return out
