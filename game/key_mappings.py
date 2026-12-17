import pygame

# Several keys per button, so the game plays the same with a keyboard, a gamepad
# (the Android wrapper sends gamepad buttons as these keys) and the on-screen pad.
AFFIRM = (pygame.K_LCTRL, pygame.K_z, pygame.K_SPACE, pygame.K_KP_ENTER)
CANCEL = (pygame.K_LALT, pygame.K_x, pygame.K_BACKSPACE)
START = (pygame.K_RETURN, pygame.K_s)
SELECT = (pygame.K_RSHIFT, pygame.K_a, pygame.K_TAB)
UP = (pygame.K_UP,)
DOWN = (pygame.K_DOWN,)
LEFT = (pygame.K_LEFT,)
RIGHT = (pygame.K_RIGHT,)
RUN = (pygame.K_LSHIFT, pygame.K_c)     # held to run (the X button on a gamepad)

BUTTONS = {"affirm": AFFIRM, "cancel": CANCEL, "start": START, "select": SELECT,
           "up": UP, "down": DOWN, "left": LEFT, "right": RIGHT, "run": RUN}

# Kept for the code that names a single key.
affirm_key = AFFIRM[0]
cancel_key = CANCEL[0]
up_key = UP[0]
down_key = DOWN[0]
left_key = LEFT[0]
right_key = RIGHT[0]
start_key = START[0]
select_key = SELECT[0]


def is_key(key, button):
    """True if the KEYDOWN key belongs to the named button."""
    return key in BUTTONS[button]


def held(keys, button):
    """True if any key of the named button is held (keys = pygame.key.get_pressed())."""
    return any(keys[k] for k in BUTTONS[button])


def run_held(keys):
    """Running: X on a gamepad; on a keyboard or the touch pad, B (held) still runs too."""
    if held(keys, "run"):
        return True
    if not held(keys, "cancel"):
        return False
    try:
        import controls
        holders = controls._s["held"].get("cancel") or set()
    except Exception:
        return True
    return not holders or any(not (isinstance(h, tuple) and h[0] in ("pad", "joy")) for h in holders)


def button_of(key):
    for name, ks in BUTTONS.items():
        if key in ks:
            return name
    return None
