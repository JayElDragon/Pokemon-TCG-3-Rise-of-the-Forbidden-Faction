"""Aspect selection for the two opening scenes. Gameplay and menus keep their own canvases."""
import display


def width():
    """Pick a GBC-grid width from the existing Screen option and the actual viewport."""
    if display.WEB or display.eff_mode() >= 2:
        return 160
    ww, wh = display.window_size()
    if ww <= 0 or wh <= 0:
        return 160
    ratio = ww / wh
    if display.eff_mode() == 0 and ratio >= 1.60:
        return 256
    return 192 if ratio >= 4 / 3 else 160
