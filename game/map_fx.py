"""Apply map cinematics to the entire rendered map without scaling the art."""
import pygame

import display


def apply(screen, paint):
    wide = display.wide_frame()
    if wide is None or wide is screen:
        paint(screen)
        return
    x = (wide.get_width() - screen.get_width()) // 2
    wide.blit(screen, (x, 0))
    paint(wide)
    # The presenter otherwise estimates wing dimming via centre edge brightness.
    # Keep both views in sync so the effect is never applied twice at the sides.
    screen.blit(wide, (0, 0), (x, 0, *screen.get_size()))


def veil(screen, colour, alpha):
    if alpha <= 0:
        return

    def paint(target):
        if alpha >= 255:
            target.fill(colour)
        else:
            overlay = pygame.Surface(target.get_size())
            overlay.fill(colour)
            overlay.set_alpha(alpha)
            target.blit(overlay, (0, 0))

    apply(screen, paint)
