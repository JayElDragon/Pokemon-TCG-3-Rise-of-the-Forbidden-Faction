import pygame
from itertools import permutations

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

# The same four physical face-button / keyboard alias groups can be assigned
# to four logical actions. A permutation guarantees every action remains usable.
FACE_ACTIONS = ("affirm", "cancel", "run", "select")
FACE_LAYOUTS = tuple(permutations(range(4)))
KEY_GROUPS = tuple(BUTTONS[action] for action in FACE_ACTIONS)
KEY_GROUP_NAMES = ("Z / Ctrl / Space", "X / Alt / Backspace", "C / Shift", "A / Tab / RShift")
PAD_GROUP_NAMES = ("A (bottom)", "B (right)", "X (left)", "Y (top)")


def face_layout(index):
    return FACE_LAYOUTS[index] if type(index) is int and 0 <= index < len(FACE_LAYOUTS) else FACE_LAYOUTS[0]


def swap_face(index, action_index, step):
    """Cycle physical group for one action, swapping the previous assignment."""
    layout = list(face_layout(index))
    current = layout[action_index]
    target = (current + step) % 4
    other = layout.index(target)
    layout[action_index], layout[other] = layout[other], layout[action_index]
    return FACE_LAYOUTS.index(tuple(layout))


def set_keyboard_layout(index):
    global AFFIRM, CANCEL, RUN, SELECT, affirm_key, cancel_key, select_key
    for action, physical in zip(FACE_ACTIONS, face_layout(index)):
        BUTTONS[action] = KEY_GROUPS[physical]
    AFFIRM, CANCEL, RUN, SELECT = (BUTTONS[a] for a in FACE_ACTIONS)
    affirm_key, cancel_key, select_key = AFFIRM[0], CANCEL[0], SELECT[0]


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
