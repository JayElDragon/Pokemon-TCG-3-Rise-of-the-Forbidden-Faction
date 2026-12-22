"""Original Emerald pixel font with independent weight and readable text size."""
import pygame

BOLD = False
SIZE = 0
_backend_fonts = {}
_fixed_fonts = {}


def set_bold(value):
    global BOLD
    BOLD = bool(value)


def set_size(value):
    global SIZE
    SIZE = max(0, min(1, int(value)))


class Font:
    """Live normal/large metrics, with bounded fixed-size variants for tight UI."""
    def __init__(self, path, point_size, scalable=True):
        self.path = path
        self.nominal_size = max(1, int(point_size))
        self.scalable = scalable

    @property
    def point_size(self):
        return int(self.nominal_size * 1.125 + 0.5) if SIZE and self.scalable else self.nominal_size

    @property
    def _font(self):
        key = (self.path, self.point_size)
        if key not in _backend_fonts:
            _backend_fonts[key] = pygame.font.Font(*key)
        return _backend_fonts[key]

    @property
    def _stroke(self):
        return 2 if self.point_size >= 40 else 1

    def __getattr__(self, name):
        return getattr(self._font, name)

    def at_size(self, size):
        key = (self.path, max(1, int(size)))
        if key not in _fixed_fonts:
            _fixed_fonts[key] = Font(*key, scalable=False)
        return _fixed_fonts[key]

    def fixed(self):
        """Original-size layout, still respects the independently chosen weight."""
        return self.at_size(self.nominal_size)

    def at_most(self, width, height, text, min_size=None):
        """Prefer the current size, back off only to fit a constrained control.

        Default floor is the original size; callers can wrap/truncate or specify
        a lower floor for a genuinely small badge rather than clip its message.
        """
        low = self.nominal_size if min_size is None else max(1, int(min_size))
        low = min(low, self.point_size)
        for sz in range(self.point_size, low - 1, -1):
            f = self.at_size(sz)
            w, h = f.size(str(text))
            if (width is None or w <= width) and (height is None or h <= height):
                return f
        return self.at_size(low)

    def fit_width(self, text, width, min_size=None):
        return self.at_most(width, None, text, min_size=min_size)

    def render(self, text, antialias, color, background=None):
        if not BOLD or not text:
            return self._font.render(text, antialias, color, background)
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
