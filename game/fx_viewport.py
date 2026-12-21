"""Native, aspect-aware canvas for temporary reward effects."""
import math
import pygame
import display
import opening_canvas


def expanded():
    """Only apply the new framing when the native viewport is wider than classic."""
    return opening_canvas.width() * 4 > display.W


class Viewport:
    def __init__(self, screen, *, fixed_canvas=False):
        self.screen = screen
        self.fixed_canvas = fixed_canvas
        self.source = None
        self._background = None
        self._canvas = None

    def freeze(self, backdrop=None):
        if self.source is None:
            self.source = (backdrop.copy() if backdrop is not None else
                           display.wide_backdrop(self.screen, (1024, self.screen.get_height())))

    def width(self):
        return self.screen.get_width() if self.fixed_canvas else opening_canvas.width() * 4

    def layer(self, backdrop=None):
        self.freeze(backdrop)
        w, h = self.width(), self.screen.get_height()
        if self._background is None or self._background.get_size() != (w,h):
            self._background = pygame.Surface((w,h)).convert()
            self._background.fill(display.BORDER)
            self._background.blit(self.source, ((w-self.source.get_width())//2, (h-self.source.get_height())//2))
            self._canvas = pygame.Surface((w,h)).convert() if w != self.screen.get_width() else self.screen
        if self.fixed_canvas or self._canvas is not self.screen:
            display.want_canvas(self._canvas)
        return self._canvas, self._background


def reach(s, x, y, minimum=0):
    """Radius that takes every ray outside the viewport, regardless of aspect."""
    w,h=s.get_size()
    if s.get_width() <= display.W:
        return minimum  # preserve original ray length at the original framing
    return max(minimum, math.ceil(math.hypot(max(x,w-x), max(y,h-y)))+4)
