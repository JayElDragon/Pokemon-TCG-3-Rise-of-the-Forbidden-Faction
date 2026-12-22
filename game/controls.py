"""Gamepads and on-screen touch buttons, turned into the keys the game already understands.

The game reads its buttons two ways: KEYDOWN events (key_mappings.is_key) and held keys
(pygame.key.get_pressed() through key_mappings.held). This module makes both work for:

- gamepads: anything SDL knows as a game controller (Xbox, PlayStation, Switch Pro, 8BitDo, the
  built-in pad of Android handhelds...) by its standard layout, and any other joystick by a
  common guess. Xbox layout: A confirms, B cancels, X / Start open the menu, Y / Back is Select;
  the d-pad and the left stick walk.
- touch: a d-pad and A / B / START / SELECT drawn round the picture (beside it on a wide phone,
  under it on a phone held upright, over the corners when there is no room), several fingers at
  once, sliding the thumb across the d-pad changes direction.

The touch buttons show on Android (or with GB3_TOUCH=1) and whenever the screen is touched; they
hide as soon as a key or a gamepad button is used, and come back at the next touch.

main.py: events = controls.handle(pygame.event.get()) before display.handle; install() once.
"""
import math
import os

import pygame

import display
import key_mappings

DIRS = ("up", "down", "left", "right")
KEY = {b: ks[0] for b, ks in key_mappings.BUTTONS.items()}     # the key each button stands for

# SDL game controller (standard layout) -> button
PAD = {}
for _name, _b in (("A", "affirm"), ("B", "cancel"), ("X", "run"), ("Y", "select"), ("START", "start"),
                  ("BACK", "select"), ("DPAD_UP", "up"), ("DPAD_DOWN", "down"), ("DPAD_LEFT", "left"),
                  ("DPAD_RIGHT", "right")):
    _c = getattr(pygame, "CONTROLLER_BUTTON_" + _name, None)
    if _c is not None:
        PAD[_c] = _b
# any other joystick: the usual order (0 bottom, 1 right, 2 left, 3 top; 6/7 or 8/9 back/start)
JOY = {0: "affirm", 1: "cancel", 2: "run", 3: "select", 6: "select", 7: "start", 8: "select", 9: "start"}
DEAD = 0.5

_s = {"installed": False, "held": {}, "touch": None, "fingers": {}, "mouse": None, "pads": {}, "joys": {},
      "axes": {}, "opened": set(), "layout": None, "layout_for": None, "font": None, "font_px": 0}


_current_button_layout = (0, 0)


def set_button_layout(keyboard, gamepad):
    """Logical touch buttons remain unchanged; SDL and key aliases can swap faces."""
    global _current_button_layout
    current = (keyboard, gamepad)
    if current == _current_button_layout:
        return
    # No virtual press may survive a remap (release events may use the new map).
    for holders in _s["held"].values():
        holders.clear()
    key_mappings.set_keyboard_layout(keyboard)
    KEY.update({b: ks[0] for b, ks in key_mappings.BUTTONS.items()})
    KEY_TO.clear()
    KEY_TO.update({v: k for k, v in KEY.items()})
    for action, physical in zip(key_mappings.FACE_ACTIONS, key_mappings.face_layout(gamepad)):
        constant = getattr(pygame, "CONTROLLER_BUTTON_" + "ABXY"[physical], None)
        if constant is not None:
            PAD[constant] = action
        JOY[physical] = action
    _current_button_layout = current


# the Touch option (options.py): 0 On (always shown; the default on Android), 1 Auto (shown on a
# touch, hidden while a gamepad or the keyboard is used; the default on a PC), 2 Off
TOUCH_MODES = ["On", "Auto", "Off"]
MODE = 1


def set_mode(mode):
    global MODE
    if mode != MODE:
        MODE = mode
        _s["layout_for"] = None
        display.relayout()


def touch_on():
    if _ed["on"] or MODE == 0:
        return True
    if MODE == 2:
        return False
    return bool(_s["touch"])


def _touch(on):
    """Auto: show or hide the touch buttons; the picture makes room for them (display._layout)."""
    if bool(_s["touch"]) != on:
        before = touch_on()
        _s["touch"] = on
        if touch_on() != before:
            _s["layout_for"] = None
            display.relayout()


# ------------------------------------------------------------------ held buttons from all sources
def _press(src, button, out):
    holders = _s["held"].setdefault(button, set())
    if not holders:
        out.append(pygame.event.Event(pygame.KEYDOWN, key=KEY[button], mod=0, unicode="", scancode=0,
                                      virtual=True))
    holders.add(src)


def _release(src, button, out):
    holders = _s["held"].get(button)
    if holders and src in holders:
        holders.discard(src)
        if not holders:
            out.append(pygame.event.Event(pygame.KEYUP, key=KEY[button], mod=0, unicode="", scancode=0,
                                          virtual=True))


def _set(src, buttons, out):
    """Make source `src` hold exactly `buttons`."""
    for b in list(_s["held"]):
        if b not in buttons:
            _release(src, b, out)
    for b in buttons:
        _press(src, b, out)


def held_buttons():
    return {b for b, h in _s["held"].items() if h}


class _Keys:
    """pygame.key.get_pressed() with the virtual buttons added in."""

    def __init__(self, real):
        self.real = real
        self.virtual = {KEY[b] for b in held_buttons()}

    def __getitem__(self, k):
        return k in self.virtual or bool(self.real[k])

    def __len__(self):
        return len(self.real)


def install():
    if _s["installed"]:
        return
    _s["installed"] = True
    real = pygame.key.get_pressed
    pygame.key.get_pressed = lambda: _Keys(real())
    if _s["touch"] is None:
        _s["touch"] = display.ANDROID or os.environ.get("GB3_TOUCH") == "1"
    load_custom()
    display.set_overlay(draw, portrait_top=True, make_room=touch_on)
    try:
        import pygame._sdl2.controller as C
        C.init()
        _s["C"] = C
    except Exception:
        _s["C"] = None
    try:
        pygame.joystick.init()
    except Exception:
        pass


# ------------------------------------------------------------------ gamepads
def _open(index):
    C = _s.get("C")
    try:
        if C is not None and C.is_controller(index):
            c = C.Controller(index)
            iid = c.as_joystick().get_instance_id()
            _s["pads"][iid] = c
        else:
            j = pygame.joystick.Joystick(index)
            if _sensor(j.get_name()):
                return
            _s["joys"][j.get_instance_id()] = j
    except Exception as e:
        print("gamepad:", e)


def _sensor(name):
    """A motion sensor SDL lists as a joystick (Android's accelerometer): never a gamepad."""
    n = (name or "").lower()
    return any(w in n for w in ("accelerometer", "gyro", "sensor", "motion"))


def _stick(src, x, y, out):
    want = set()
    if x < -DEAD:
        want.add("left")
    elif x > DEAD:
        want.add("right")
    if y < -DEAD:
        want.add("up")
    elif y > DEAD:
        want.add("down")
    _set(src, want, out)


def _gamepad(e, out):
    t = e.type
    if t in (pygame.JOYDEVICEADDED, getattr(pygame, "CONTROLLERDEVICEADDED", -1)):
        idx = getattr(e, "device_index", None)
        if idx is not None and idx not in _s["opened"]:     # SDL announces a pad twice (joystick + controller)
            _s["opened"].add(idx)
            _open(idx)
        return True
    if t in (pygame.JOYDEVICEREMOVED, getattr(pygame, "CONTROLLERDEVICEREMOVED", -1)):
        iid = getattr(e, "instance_id", None)
        _s["pads"].pop(iid, None)
        _s["joys"].pop(iid, None)
        _s["opened"].clear()                               # indices shift when a pad goes
        for b in list(_s["held"]):
            for src in [s for s in _s["held"][b] if isinstance(s, tuple) and s[1] == iid]:
                _release(src, b, out)
        return True
    iid = getattr(e, "instance_id", getattr(e, "joy", None))
    if t == getattr(pygame, "CONTROLLERBUTTONDOWN", -1) or t == getattr(pygame, "CONTROLLERBUTTONUP", -1):
        b = PAD.get(e.button)
        if b:
            src = ("pad", iid, e.button)
            (_press if t == pygame.CONTROLLERBUTTONDOWN else _release)(src, b, out)
            _touch(False)
        return bool(b) or e.button not in (getattr(pygame,"CONTROLLER_BUTTON_LEFTSHOULDER",-2),
                                          getattr(pygame,"CONTROLLER_BUTTON_RIGHTSHOULDER",-2))
    if t == getattr(pygame, "CONTROLLERAXISMOTION", -1):
        ax = _s["axes"].setdefault(("pad", iid), [0.0, 0.0])
        if e.axis in (pygame.CONTROLLER_AXIS_LEFTX, pygame.CONTROLLER_AXIS_LEFTY):
            ax[e.axis == pygame.CONTROLLER_AXIS_LEFTY] = e.value / 32767.0
            _stick(("stick", iid), ax[0], ax[1], out)
            if abs(e.value) > DEAD * 32767:
                _touch(False)
        return True
    if iid in _s["pads"]:          # the same device's raw joystick events: already handled above
        return t in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYAXISMOTION, pygame.JOYHATMOTION,
                     getattr(pygame, "JOYBALLMOTION", -2))
    if t in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYAXISMOTION, pygame.JOYHATMOTION) and \
            _s["joys"] and iid not in _s["joys"]:
        return True                # a device we did not open as a gamepad (a sensor): ignored
    if t in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
        b = JOY.get(e.button)
        if b:
            (_press if t == pygame.JOYBUTTONDOWN else _release)(("joy", iid, e.button), b, out)
            _touch(False)
        return True
    if t == pygame.JOYHATMOTION:
        x, y = e.value
        want = set()
        if x:
            want.add("left" if x < 0 else "right")
        if y:
            want.add("up" if y > 0 else "down")
        _set(("hat", iid), want, out)
        if want:
            _touch(False)
        return True
    if t == pygame.JOYAXISMOTION:
        if e.axis in (0, 1):
            ax = _s["axes"].setdefault(("joy", iid), [0.0, 0.0])
            ax[e.axis] = e.value
            _stick(("jstick", iid), ax[0], ax[1], out)
            if abs(e.value) > DEAD:
                _touch(False)
        return True
    return False


# ------------------------------------------------------------------ touch layout
# ------------------------------------------------------------------ the player's own layout
# Options > Edit touch pad: each button's centre (fractions of the window) and size, one layout
# for the screen held sideways and one for upright, plus how see-through the buttons are.
# Saved next to the options in .pokemon_tcg_gb3_touch.json.
NAMES = ("pad", "affirm", "cancel", "select", "start")
CUSTOM = {}
OPACITY = [0.35, 0.5, 0.65, 0.8, 1.0]
_look = {"opacity": 3}


def _orient(win):
    return "port" if win[1] > win[0] else "land"


def _touch_file():
    import player
    return os.path.join(player.SAVE_DIR, ".pokemon_tcg_gb3_touch.json")


def load_custom():
    import json
    CUSTOM.clear()
    _look["opacity"] = 3
    try:
        with open(_touch_file(), encoding="utf8") as f:
            data = json.load(f)
        for o in ("land", "port"):
            for n, v in (data.get(o) or {}).items():
                if n in NAMES and len(v) == 3:
                    fx, fy, k = (float(x) for x in v)
                    CUSTOM.setdefault(o, {})[n] = (min(1.0, max(0.0, fx)), min(1.0, max(0.0, fy)),
                                                   min(2.0, max(0.5, k)))
        _look["opacity"] = min(len(OPACITY) - 1, max(0, int(data.get("opacity", 3))))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    _s["layout_for"] = None


def save_custom():
    import json
    data = {o: {n: list(v) for n, v in d.items()} for o, d in CUSTOM.items()}
    data["opacity"] = _look["opacity"]
    try:
        with open(_touch_file(), "w", encoding="utf8") as f:
            json.dump(data, f)
    except OSError as e:
        print("touch layout:", e)


def layout(size=None, pic=None):
    """{name: (kind, rect, extra)} for the touch buttons in window pixels, for this window size."""
    win = display.window_size() if size is None else size
    pic = display.picture_rect() if pic is None else pic
    portrait = display.eff_mode() == 3
    # Anchor the controls to the reserved screen slot, not the current canvas.
    # A widescreen menu's letterboxing must not move the buttons upward.
    if portrait:
        pic = display.portrait_slot(win)
    key = (tuple(win), tuple(pic), portrait)
    if _s["layout_for"] == key:
        return _s["layout"]
    ww, wh = win
    left, right = pic.x, ww - pic.right
    below = wh - pic.bottom
    lip = display.upright_lip(ww) if display.eff_mode() == 3 else 0   # upright: the bezel's lip under the screen
    over = False
    if not portrait and min(left, right) >= 0.14 * ww:                      # wide phone: in the bands beside the picture
        u = int(min(min(left, right) * 0.78, wh * 0.42))
        pad = pygame.Rect(0, 0, u, u)
        pad.center = (left // 2, int(wh * 0.58))
        ab = pygame.Rect(0, 0, u, u)
        ab.center = (ww - right // 2, int(wh * 0.58))
        small_y = int(wh * 0.12)
        sel = pygame.Rect(0, 0, int(u * 0.62), int(u * 0.2))
        sel.center = (left // 2, small_y)
        sta = pygame.Rect(0, 0, int(u * 0.62), int(u * 0.2))
        sta.center = (ww - right // 2, small_y)
    elif portrait or below >= 0.26 * wh:                               # upright phone: under the picture
        below = max(1, below - lip)
        u = max(1, int(min(ww * 0.42, below * 0.62)))
        cy = pic.bottom + lip + int(below * 0.45)
        pad = pygame.Rect(0, 0, u, u)
        pad.center = (int(ww * 0.25), cy)
        ab = pygame.Rect(0, 0, u, u)
        ab.center = (int(ww * 0.75), cy)
        sy = min(wh - int(u * 0.18), pad.bottom + int(below * 0.12))   # (below: under the lip)
        pw = int(min(u * 0.5, ww * 0.2))
        sel = pygame.Rect(0, 0, pw, int(u * 0.18))
        sel.center = (int(ww * 0.37), sy)
        sta = pygame.Rect(0, 0, pw, int(u * 0.18))
        sta.center = (int(ww * 0.63), sy)
    else:                                                  # no room: over the picture's corners
        over = True
        u = int(min(ww, wh) * 0.3)
        m = int(u * 0.12)
        pad = pygame.Rect(m, wh - u - m, u, u)
        ab = pygame.Rect(ww - u - m, wh - u - m, u, u)
        sel = pygame.Rect(0, 0, int(u * 0.5), int(u * 0.17))
        sel.topleft = (m, m)
        sta = pygame.Rect(0, 0, int(u * 0.5), int(u * 0.17))
        sta.topright = (ww - m, m)
    r = int(ab.w * 0.22)
    a = pygame.Rect(0, 0, 2 * r, 2 * r)
    a.center = (ab.centerx + int(ab.w * 0.25), ab.centery - int(ab.h * 0.13))
    b = pygame.Rect(0, 0, 2 * r, 2 * r)
    b.center = (ab.centerx - int(ab.w * 0.25), ab.centery + int(ab.h * 0.13))
    out = {"pad": ("pad", pad, None), "affirm": ("round", a, "A"), "cancel": ("round", b, "B"),
           "select": ("pill", sel, "SELECT"), "start": ("pill", sta, "START"), "_over": over}
    g = display.handheld_geom(win) if not _ed["on"] else None
    if g:                                                  # upright: on the handheld picture's own buttons
        H, k = display.HANDHELD, g["k"]
        for name in ("pad", "affirm", "cancel"):
            x, y, d = H[name]
            rr = pygame.Rect(0, 0, int(d * k), int(d * k))
            rr.center = g["to"](x, y)
            kind = "pad" if name == "pad" else "round"
            out[name] = (kind, rr, out[name][2])
        for name in ("select", "start"):
            x, y, w, h = H[name]
            rr = pygame.Rect(0, 0, int(w * k), int(h * k))
            rr.center = g["to"](x, y)
            out[name] = ("pill", rr, out[name][2])
        out["_over"] = False
        out["_handheld"] = True
        _s["layout"], _s["layout_for"] = out, key
        return out
    mine = CUSTOM.get(_orient(win), {})                    # the player's own places and sizes
    for name, (fx, fy, k) in mine.items():
        if name in out and name != "_over":
            kind, rect, extra = out[name]
            rr = pygame.Rect(0, 0, max(8, int(rect.w * k)), max(8, int(rect.h * k)))
            rr.center = (int(fx * ww), int(fy * wh))
            rr.clamp_ip(pygame.Rect(0, 0, ww, wh))
            out[name] = (kind, rr, extra)
    if mine:
        out["_over"] = any(out[n][1].colliderect(pic) for n in NAMES)
    _s["layout"], _s["layout_for"] = out, key
    return out


def _hit(pos):
    """The buttons a finger at window position `pos` holds."""
    if not touch_on():
        return set()
    L = layout()
    x, y = pos
    for name in ("select", "start"):          # first: the pills are small and sit next to the pad
        rect = L[name][1]
        if rect.inflate(max(rect.w * 0.3, 24), max(rect.h * 1.4, 40)).collidepoint(pos):
            return {name}
    pad = L["pad"][1]
    dx, dy = x - pad.centerx, y - pad.centery
    if math.hypot(dx, dy) <= pad.w * 0.65:
        if math.hypot(dx, dy) < pad.w * 0.1:
            return set()                      # the middle: nothing yet, but the finger stays on the pad
        ang = math.degrees(math.atan2(-dy, dx)) % 360
        dirs = set()
        # 8 ways: each direction owns 112.5 degrees, so the diagonals hold two
        if ang < 56.25 or ang > 303.75:
            dirs.add("right")
        if 33.75 < ang < 146.25:
            dirs.add("up")
        if 123.75 < ang < 236.25:
            dirs.add("left")
        if 213.75 < ang < 326.25:
            dirs.add("down")
        return dirs
    for name in ("affirm", "cancel"):
        kind, rect, _ = L[name]
        hit = rect.inflate(rect.w * 0.35, rect.h * (0.35 if kind == "round" else 0.9))
        if kind == "round":
            if math.hypot(x - rect.centerx, y - rect.centery) <= hit.w / 2:
                return {name}
        elif hit.collidepoint(pos):
            return {name}
    return set()


def _on_pad(pos):
    if not touch_on():
        return False
    pad = layout()["pad"][1]
    return math.hypot(pos[0] - pad.centerx, pos[1] - pad.centery) <= pad.w * 0.65


def _on_button(pos):
    return bool(_hit(pos)) or _on_pad(pos)


# ------------------------------------------------------------------ events
def handle(events):
    """Turn gamepad and touch events into key events; drop what belongs to the touch buttons."""
    out = []
    ww, wh = display.window_size()
    if _ed["on"]:
        return _edit_events(events, (ww, wh))
    for e in events:
        t = e.type
        if _gamepad(e, out):
            continue
        if t == pygame.KEYDOWN and not getattr(e, "virtual", False):
            if e.key == getattr(pygame, "K_AC_BACK", -1):
                _press("back", "cancel", out)
                continue
            _touch(False)                        # a real key: hide the touch buttons
        if t == pygame.KEYUP and e.key == getattr(pygame, "K_AC_BACK", -1):
            _release("back", "cancel", out)
            continue
        if t in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            pos = (e.x * ww, e.y * wh)
            fid = (getattr(e, "touch_id", 0), e.finger_id)
            if t == pygame.FINGERDOWN:
                _touch(True)
            if t == pygame.FINGERUP:
                _set(("finger", fid), set(), out)
                _s["fingers"].pop(fid, None)
            elif t == pygame.FINGERDOWN or fid in _s["fingers"]:
                hit = _hit(pos)
                if t == pygame.FINGERDOWN:
                    _s["fingers"][fid] = bool(hit) or _on_pad(pos)   # the middle of the pad too: sliding off it counts
                if _s["fingers"].get(fid):
                    _set(("finger", fid), hit, out)
            continue
        if t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            touch = getattr(e, "touch", False)
            if touch_on() and not touch and t == pygame.MOUSEBUTTONDOWN and e.button == 1 and _on_button(e.pos):
                _s["mouse"] = True                     # a mouse on the PC: the buttons work by clicking too
            if _s["mouse"] and not touch:
                if t == pygame.MOUSEBUTTONUP and e.button == 1:
                    _set("mouse", set(), out)
                    _s["mouse"] = None
                elif t == pygame.MOUSEBUTTONDOWN or (t == pygame.MOUSEMOTION and e.buttons and e.buttons[0]):
                    _set("mouse", _hit(e.pos), out)
                continue
            if touch and touch_on() and _on_button(e.pos):
                continue                               # SDL's copy of a touch on a button
        out.append(e)
    return out


# ------------------------------------------------------------------ drawing
def _font(px):
    if _s["font"] is None or _s["font_px"] != px:
        _s["font"] = pygame.font.Font(os.path.join("assets", "pokemon-emerald.otf"), max(10, px))
        _s["font_px"] = px
    return _s["font"]


def draw(win, pic):
    if not touch_on():
        return
    L = layout(win.get_size(), pic)
    alpha = 120 if L["_over"] else 165 if display._state.get("wide_shown") else 210   # lighter over the map
    alpha = int(alpha * OPACITY[_look["opacity"]] / OPACITY[3])
    alpha = min(255, alpha)
    held = held_buttons()
    pad = L["pad"][1]
    if L.get("_handheld"):                         # the picture draws the buttons: only light up the held ones
        layer = pygame.Surface(win.get_size(), pygame.SRCALPHA)
        arm = pad.w // 3
        for d, rr in (("up", (pad.x + arm, pad.y, arm, arm)), ("down", (pad.x + arm, pad.bottom - arm, arm, arm)),
                      ("left", (pad.x, pad.y + arm, arm, arm)), ("right", (pad.right - arm, pad.y + arm, arm, arm))):
            if d in held:
                pygame.draw.rect(layer, (255, 255, 255, 90), rr, border_radius=max(2, arm // 5))
        for name in ("affirm", "cancel"):
            if name in held:
                rect = L[name][1]
                pygame.draw.circle(layer, (255, 255, 255, 90), rect.center, int(rect.w * 0.42))
        for name in ("select", "start"):
            if name in held:
                pygame.draw.rect(layer, (255, 255, 255, 90), L[name][1], border_radius=L[name][1].h // 2)
        win.blit(layer, (0, 0))
        return
    layer = pygame.Surface(win.get_size(), pygame.SRCALPHA)
    if _ed["on"]:
        layer.fill((0, 0, 0, 150))                 # the game behind dims while editing
    dark, light, lit = (24, 24, 48, alpha), (200, 200, 220, alpha), (248, 200, 88, alpha)
    # d-pad: a cross with a dimple in the middle
    arm = pad.w // 3
    for d, rr in (("up", (pad.x + arm, pad.y, arm, arm + 2)), ("down", (pad.x + arm, pad.bottom - arm - 2, arm, arm + 2)),
                  ("left", (pad.x, pad.y + arm, arm + 2, arm)), ("right", (pad.right - arm - 2, pad.y + arm, arm + 2, arm))):
        pygame.draw.rect(layer, lit if d in held else dark, rr, border_radius=max(2, arm // 6))
    pygame.draw.rect(layer, dark, (pad.x + arm, pad.y + arm, arm, arm))
    for rr in ((pad.x + arm, pad.y, arm, pad.h), (pad.x, pad.y + arm, pad.w, arm)):
        pygame.draw.rect(layer, light, rr, width=max(2, arm // 14), border_radius=max(2, arm // 6))
    pygame.draw.circle(layer, light, pad.center, max(3, arm // 5), width=max(2, arm // 14))
    for d, (cx, cy, dx, dy) in (("up", (pad.centerx, pad.y + arm // 2, 0, -1)), ("down", (pad.centerx, pad.bottom - arm // 2, 0, 1)),
                                ("left", (pad.x + arm // 2, pad.centery, -1, 0)), ("right", (pad.right - arm // 2, pad.centery, 1, 0))):
        k = arm // 5
        tip = (cx + dx * k, cy + dy * k)
        side1 = (cx - dx * k + dy * k, cy - dy * k + dx * k)
        side2 = (cx - dx * k - dy * k, cy - dy * k - dx * k)
        pygame.draw.polygon(layer, light, (tip, side1, side2))
    # A and B
    for name in ("affirm", "cancel"):
        _, rect, label = L[name]
        pygame.draw.circle(layer, lit if name in held else dark, rect.center, rect.w // 2)
        pygame.draw.circle(layer, light, rect.center, rect.w // 2, width=max(2, rect.w // 18))
        f = _font(int(rect.w * 0.55))
        img = f.render(label, False, (24, 24, 48) if name in held else (236, 236, 228))
        img.set_alpha(alpha + 30 if alpha < 225 else 255)
        layer.blit(img, img.get_rect(center=(rect.centerx, rect.centery + rect.h // 40)))
    # START and SELECT
    for name in ("select", "start"):
        _, rect, label = L[name]
        if name == "start":
            # Keep the original START pill and touch area. The pause control
            # needs a readable rim and glyphs even over a bright map.
            opacity = min(255, round(200 * OPACITY[_look["opacity"]] / OPACITY[3]))
            edge = (224, 232, 255, opacity)
            fill = (248, 200, 88, opacity) if name in held else (24, 24, 48, opacity)
        else:
            edge, fill = light, lit if name in held else dark
        rim = max(1, rect.h // 10)
        pygame.draw.rect(layer, fill, rect, border_radius=rect.h // 2)
        pygame.draw.rect(layer, edge, rect, width=rim, border_radius=rect.h // 2)
        f = _font(int(rect.h * 0.75))
        col = (24, 24, 48) if name in held else (236, 236, 228)
        img = f.render(label, False, col)
        if name == "start":
            # Position the visible ink, not the font's asymmetric line box.
            ink = img.get_bounding_rect()
            if ink.width and ink.height:
                img = img.subsurface(ink)
                k = min(1.0, max(1, rect.w - rect.h // 2 - rim * 2) / ink.width,
                        max(1, rect.h - rim * 2 - 2) / ink.height)
                if k < 1:
                    img = pygame.transform.scale(img, (max(1, int(ink.width * k)), max(1, int(ink.height * k))))
        layer.blit(img, img.get_rect(center=rect.center))
    if _ed["on"]:
        _edit_draw(layer, L)
    win.blit(layer, (0, 0))


# ------------------------------------------------------------------ the editor
# Drag a button to move it. The bar in the middle: smaller / bigger (the chosen button),
# lighter / darker (all of them), Reset (back to the automatic places), Done (save).
# Keyboard or gamepad: the d-pad moves the chosen one, A picks the next, B / START finish.
_ed = {"on": False, "sel": "pad", "drag": None, "bar": {}, "on_done": None}
BAR = (("smaller", "Size -"), ("bigger", "Size +"), ("lighter", "Fade -"), ("darker", "Fade +"),
       ("reset", "Reset"), ("done", "Done"))


def editing():
    return _ed["on"]


def open_editor(on_done=None):
    for b in list(_s["held"]):
        _s["held"][b] = set()
    _ed.update(on=True, sel="pad", drag=None, on_done=on_done)
    _s["layout_for"] = None
    display.relayout()


def close_editor():
    _ed["on"] = False
    _ed["drag"] = None
    save_custom()
    _s["layout_for"] = None
    display.relayout()
    if _ed["on_done"]:
        _ed["on_done"]()


def _bar_rects(size):
    ww, wh = size
    bw = int(min(ww * 0.9, wh * 1.5))
    bh = max(28, int(bw / len(BAR) * 0.42))
    x0 = (ww - bw) // 2
    y0 = int(wh * 0.40)
    cw = bw // len(BAR)
    return {k: pygame.Rect(x0 + i * cw + 3, y0, cw - 6, bh) for i, (k, _) in enumerate(BAR)}


def _store(name, rect, size):
    ww, wh = size
    L = layout()
    base = _base_size(name, size)
    k = rect.w / float(base) if base else 1.0
    CUSTOM.setdefault(_orient(size), {})[name] = (rect.centerx / float(ww), rect.centery / float(wh),
                                                  min(2.0, max(0.5, k)))
    _s["layout_for"] = None


def _base_size(name, size):
    saved = CUSTOM.get(_orient(size), {}).pop(name, None)
    _s["layout_for"] = None
    w = layout()[name][1].w
    if saved is not None:
        CUSTOM.setdefault(_orient(size), {})[name] = saved
    _s["layout_for"] = None
    return w


def _resize(name, step, size):
    rect = pygame.Rect(layout()[name][1])
    orient = CUSTOM.setdefault(_orient(size), {})
    fx, fy, k = orient.get(name, (rect.centerx / float(size[0]), rect.centery / float(size[1]), 1.0))
    orient[name] = (fx, fy, round(min(2.0, max(0.5, k + step)), 2))
    _s["layout_for"] = None


def _edit_action(key, size):
    import audio
    if key == "smaller":
        _resize(_ed["sel"], -0.1, size)
    elif key == "bigger":
        _resize(_ed["sel"], 0.1, size)
    elif key == "lighter":
        _look["opacity"] = max(0, _look["opacity"] - 1)
    elif key == "darker":
        _look["opacity"] = min(len(OPACITY) - 1, _look["opacity"] + 1)
    elif key == "reset":
        CUSTOM.pop(_orient(size), None)
        _look["opacity"] = 3
        _s["layout_for"] = None
    elif key == "done":
        audio.sfx("back")
        close_editor()
        return
    audio.sfx("move")


def _pick(pos):
    L = layout()
    for name in ("affirm", "cancel", "select", "start", "pad"):
        if L[name][1].inflate(16, 16).collidepoint(pos):
            return name
    return None


def _edit_events(events, size):
    ww, wh = size
    for e in events:
        t = e.type
        pos = None
        if t in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            pos, kind = (e.x * ww, e.y * wh), {pygame.FINGERDOWN: "down", pygame.FINGERMOTION: "move",
                                               pygame.FINGERUP: "up"}[t]
        elif t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) and not getattr(e, "touch", False):
            if t != pygame.MOUSEMOTION and e.button != 1:
                continue
            pos, kind = e.pos, {pygame.MOUSEBUTTONDOWN: "down", pygame.MOUSEMOTION: "move",
                                pygame.MOUSEBUTTONUP: "up"}[t]
            if kind == "move" and not (e.buttons and e.buttons[0]):
                continue
        if pos is not None:
            if kind == "down":
                for k, r in _bar_rects(size).items():
                    if r.collidepoint(pos):
                        _edit_action(k, size)
                        break
                else:
                    name = _pick(pos)
                    if name:
                        _ed["sel"] = name
                        c = layout()[name][1].center
                        _ed["drag"] = (name, c[0] - pos[0], c[1] - pos[1])
                if not _ed["on"]:
                    return []
            elif kind == "move" and _ed["drag"]:
                name, ox, oy = _ed["drag"]
                rect = pygame.Rect(layout()[name][1])
                rect.center = (int(pos[0] + ox), int(pos[1] + oy))
                rect.clamp_ip(pygame.Rect(0, 0, ww, wh))
                _store(name, rect, size)
            elif kind == "up":
                _ed["drag"] = None
            continue
        b = None
        if t == pygame.KEYDOWN:
            b = next((n for n, ks in key_mappings.BUTTONS.items() if e.key in ks), None)
            if e.key == getattr(pygame, "K_AC_BACK", -1):
                b = "cancel"
        else:
            tmp = []
            if _gamepad(e, tmp):
                b = next((KEY_TO.get(x.key) for x in tmp if x.type == pygame.KEYDOWN), None)
                for x in list(_s["held"]):
                    _s["held"][x] = set()
        if b in ("cancel", "start"):
            import audio
            audio.sfx("back")
            close_editor()
            return []
        if b == "affirm":
            _ed["sel"] = NAMES[(NAMES.index(_ed["sel"]) + 1) % len(NAMES)]
        elif b in DIRS:
            rect = pygame.Rect(layout()[_ed["sel"]][1])
            step = max(4, min(ww, wh) // 60)
            dx = {"left": -step, "right": step}.get(b, 0)
            dy = {"up": -step, "down": step}.get(b, 0)
            rect.move_ip(dx, dy)
            rect.clamp_ip(pygame.Rect(0, 0, ww, wh))
            _store(_ed["sel"], rect, size)
    return [e for e in events if e.type == pygame.QUIT]


KEY_TO = {v: k for k, v in KEY.items()}


def _edit_draw(layer, L):
    ww, wh = layer.get_size()
    sel = L[_ed["sel"]][1]
    pygame.draw.rect(layer, (248, 200, 88, 255), sel.inflate(10, 10), width=3, border_radius=8)
    bars = _bar_rects((ww, wh))
    first = next(iter(bars.values()))
    f = _font(int(first.h * 0.5))
    tip = f.render("Drag the buttons where you like them", False, (248, 248, 248))
    box = tip.get_rect(midbottom=(ww // 2, first.y - 8)).inflate(16, 8)
    pygame.draw.rect(layer, (16, 12, 32, 230), box, border_radius=6)
    layer.blit(tip, tip.get_rect(center=box.center))
    for k, label in BAR:
        r = bars[k]
        pygame.draw.rect(layer, (40, 36, 80, 240), r, border_radius=6)
        pygame.draw.rect(layer, (248, 200, 88, 255) if k == "done" else (200, 200, 220, 255), r, width=2,
                         border_radius=6)
        img = f.render(label, False, (248, 248, 248))
        layer.blit(img, img.get_rect(center=r.center))
