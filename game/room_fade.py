"""One short map transition across the entire game view (including wide sides)."""
import pygame

OUT, IN = 84, 134
_old = None
_old_wide = None
_t0 = None


def reset():
    global _old, _old_wide, _t0
    _old = _old_wide = _t0 = None


def start(screen, wide=None):
    """Capture the outgoing views before synchronous room/texture loading."""
    global _old, _old_wide, _t0
    _old = screen.copy()
    _old_wide = wide.copy() if wide is not None else None
    _t0 = None  # count visible time from the first frame drawn, not from room loading


def active():
    return _old is not None


def _ease(x):
    return x * x * (3 - 2 * x)


def draw(screen, wide=None):
    global _t0
    if not active():
        return
    if (screen.get_size() != _old.get_size()
            or (wide is None) != (_old_wide is None)
            or (wide is not None and wide.get_size() != _old_wide.get_size())):
        reset()  # rotating/resizing must not draw pieces of two different views
        return
    now = pygame.time.get_ticks()
    if _t0 is None:
        _t0 = now
    dt = now - _t0
    if dt >= OUT + IN:
        reset()
        return
    if dt < OUT:
        screen.blit(_old, (0, 0))
        if wide is not None:
            wide.blit(_old_wide, (0, 0))
        level = round(255 * (1 - _ease(dt / OUT)))
    else:
        level = round(255 * _ease((dt - OUT) / IN))
    shade = (level, level, level)
    screen.fill(shade, special_flags=pygame.BLEND_RGB_MULT)
    if wide is not None:
        wide.fill(shade, special_flags=pygame.BLEND_RGB_MULT)
        # The presenter compares these edges when dimming later overlays.
        wide.blit(screen, ((wide.get_width() - screen.get_width()) // 2, 0))
