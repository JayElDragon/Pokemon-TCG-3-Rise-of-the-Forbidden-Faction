"""Touch buttons and gamepads (game/controls.py) without a device:

- the touch layout on several screens (wide phone, upright phone, tablet, 16:9 TV, a PC window);
  a screenshot of each in tools/shots/controls_<name>.png
- fingers: the d-pad (and sliding across it), A, B, START, SELECT, two fingers at once; SDL's
  copy of a touch on a button never reaches the game, a tap on the picture does
- an Xbox-layout game controller (buttons, d-pad, left stick) and a plain joystick
- the touch buttons hide on a key or a pad button and come back on a touch

    python tools/controls_test.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, os.getcwd())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((640, 576))
import display  # noqa: E402

display.init()
import controls  # noqa: E402
import key_mappings  # noqa: E402

SHOTS = os.path.join(ROOT, "tools", "shots")
FAILS = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def screen(size):
    display._state["window"] = pygame.display.set_mode(size)
    display._layout()
    controls._s["layout_for"] = None


def keys_down(evs):
    return [key_mappings.button_of(e.key) for e in evs if e.type == pygame.KEYDOWN]


def finger(t, fid, pos, size):
    return pygame.event.Event(t, touch_id=1, finger_id=fid, x=pos[0] / size[0], y=pos[1] / size[1],
                              dx=0, dy=0, pressure=1)


controls._s["touch"] = True
controls.install()

# a frame to draw the buttons over: a piece of the Fire Club at Game Boy scale, with a text box
frame = display._state["surface"]
art = pygame.image.load(os.path.join("assets", "maps", "fire club.png")).convert()
frame.blit(pygame.transform.scale_by(art, 4), (-64, -96))
pygame.draw.rect(frame, (248, 248, 248), (16, 432, 608, 128))
pygame.draw.rect(frame, (24, 24, 48), (16, 432, 608, 128), width=6)
f = pygame.font.Font(os.path.join("assets", "pokemon-emerald.otf"), 40)
frame.blit(f.render("Welcome to the Fire Club!", False, (24, 24, 48)), (44, 470))

SCREENS = {"wide_phone": (2400, 1080), "upright_phone": (1080, 2400), "tablet": (2048, 1536),
           "tv": (1920, 1080), "odin_portrait": (1080, 1920), "pc_window": (640, 576), "small_phone": (1280, 720)}
for name, size in SCREENS.items():
    screen(size)
    L = controls.layout()
    pic = display.picture_rect()
    rects = [L[k][1] for k in ("pad", "affirm", "cancel", "select", "start")]
    inside = all(pygame.Rect(0, 0, *size).contains(r) for r in rects)
    apart = not any(a.colliderect(b) for i, a in enumerate(rects) for b in rects[i + 1:])
    check(inside and apart, "%s %s: the buttons fit and don't overlap" % (name, size))
    if not L["_over"]:
        check(not any(r.colliderect(pic) for r in rects), "%s: the buttons stay off the picture" % name)
    display.present()
    pygame.image.save(display._state["window"], os.path.join(SHOTS, "controls_%s.png" % name))

# ---- the Screen option: the picture always fills the height (or width), never stretched; how much
#      map is drawn beside it: Full (to the edges), 4:3 (64 game pixels a side), 10:9 (none)
controls._s["touch"] = False
for size in ((2400, 1080), (1920, 1080), (1080, 2400), (2048, 1536)):
    for mode in (0, 1, 2):
        display.set_screen_mode(mode)
        screen(size)
        r = display.picture_rect()
        fills = r.h == size[1] or r.w == size[0] or display.eff_mode() == 3   # upright: the handheld layout, bezel round it
        shape = abs(r.w / r.h - 640 / 576) < 0.01
        extra = display.wide_extra()
        want = extra == 0 if display.eff_mode() == 3 else {0: extra >= r.x * 640 / r.w - 4, 1: extra in (0, 64), 2: extra == 0}[mode]
        check(fills and shape and want, "%s %s: picture %s, %d map pixels a side" % (
            display.SCREEN_MODES[mode], size, r.size, extra))
display.set_screen_mode(0)
controls._s["touch"] = True
for name, size in SCREENS.items():
    screen(size)
    display.present()
    pygame.image.save(display._state["window"], os.path.join(SHOTS, "controls_%s.png" % name))

# ---- fingers, on the wide phone
size = (2400, 1080)
screen(size)
L = controls.layout()
pad, a, b = L["pad"][1], L["affirm"][1], L["cancel"][1]
ev = controls.handle([finger(pygame.FINGERDOWN, 1, (pad.centerx, pad.y + pad.h * 0.15), size)])
check(keys_down(ev) == ["up"], "d-pad: top arm is up (%s)" % keys_down(ev))
check(key_mappings.held(pygame.key.get_pressed(), "up"), "d-pad: up is held for the walking code")
ev = controls.handle([finger(pygame.FINGERMOTION, 1, (pad.right - pad.w * 0.15, pad.centery), size)])
check(keys_down(ev) == ["right"] and not key_mappings.held(pygame.key.get_pressed(), "up"),
      "d-pad: sliding the thumb to the right arm turns right")
ev = controls.handle([finger(pygame.FINGERMOTION, 1, (pad.right - pad.w * 0.1, pad.bottom - pad.h * 0.1), size)])
check(set(keys_down(ev)) == {"down"} and key_mappings.held(pygame.key.get_pressed(), "right"),
      "d-pad: the corner holds two directions")
ev = controls.handle([finger(pygame.FINGERDOWN, 2, a.center, size)])
check(keys_down(ev) == ["affirm"], "A pressed while the d-pad is held (two fingers)")
ev = controls.handle([finger(pygame.FINGERUP, 1, pad.center, size), finger(pygame.FINGERUP, 2, a.center, size)])
check(not controls.held_buttons(), "both fingers up: nothing held")
ev = controls.handle([finger(pygame.FINGERDOWN, 3, b.center, size), finger(pygame.FINGERUP, 3, b.center, size)])
check(keys_down(ev) == ["cancel"], "B")
for nm in ("start", "select"):
    r = L[nm][1]
    ev = controls.handle([finger(pygame.FINGERDOWN, 4, r.center, size), finger(pygame.FINGERUP, 4, r.center, size)])
    check(keys_down(ev) == [nm], nm.upper())
# SDL also sends a mouse click for every touch: on a button it must not reach the game
m = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=a.center, button=1, touch=True)
check(controls.handle([m]) == [], "the mouse copy of a touch on A is dropped")
pic = display.picture_rect()
m = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pic.center, button=1, touch=True)
out = display.handle(controls.handle([m]))
check(len(out) == 1 and out[0].pos == (320, 288), "a tap on the picture reaches the game in picture coordinates")
m = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1, touch=True)
check(display.handle(controls.handle([m])) == [], "a tap on the border is dropped")

# ---- a game controller (Xbox layout)
C = pygame
ev = controls.handle([pygame.event.Event(C.CONTROLLERBUTTONDOWN, instance_id=7, button=C.CONTROLLER_BUTTON_A)])
check(keys_down(ev) == ["affirm"], "pad A confirms")
check(not controls.touch_on(), "touch buttons hide when the pad is used")
controls.handle([pygame.event.Event(C.CONTROLLERBUTTONUP, instance_id=7, button=C.CONTROLLER_BUTTON_A)])
for btn, want in (("B", "cancel"), ("X", "run"), ("Y", "select"), ("START", "start"), ("BACK", "select"),
                  ("DPAD_LEFT", "left")):
    c = getattr(C, "CONTROLLER_BUTTON_" + btn)
    ev = controls.handle([pygame.event.Event(C.CONTROLLERBUTTONDOWN, instance_id=7, button=c)])
    controls.handle([pygame.event.Event(C.CONTROLLERBUTTONUP, instance_id=7, button=c)])
    check(keys_down(ev) == [want], "pad %s -> %s" % (btn, want))
ev = controls.handle([pygame.event.Event(C.CONTROLLERAXISMOTION, instance_id=7, axis=C.CONTROLLER_AXIS_LEFTY, value=30000)])
check(keys_down(ev) == ["down"] and key_mappings.held(pygame.key.get_pressed(), "down"), "left stick down walks down")
ev = controls.handle([pygame.event.Event(C.CONTROLLERAXISMOTION, instance_id=7, axis=C.CONTROLLER_AXIS_LEFTY, value=0)])
check(not controls.held_buttons(), "stick back to the middle: nothing held")
# ---- a plain joystick
ev = controls.handle([pygame.event.Event(pygame.JOYHATMOTION, instance_id=9, hat=0, value=(0, 1))])
check(keys_down(ev) == ["up"], "joystick hat up")
controls.handle([pygame.event.Event(pygame.JOYHATMOTION, instance_id=9, hat=0, value=(0, 0))])
ev = controls.handle([pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=9, button=0)])
controls.handle([pygame.event.Event(pygame.JOYBUTTONUP, instance_id=9, button=0)])
check(keys_down(ev) == ["affirm"], "joystick button 0 confirms")
check(not controls.held_buttons(), "joystick released")
# ---- the accelerometer SDL lists as a joystick is never a gamepad
check(controls._sensor("Android Accelerometer") and not controls._sensor("Xbox Wireless Controller"),
      "the accelerometer is not taken for a gamepad")
check(os.environ.get("SDL_ACCELEROMETER_AS_JOYSTICK") in (None, "0"), "accelerometer joystick off")
# ---- Android back button, keyboard, touch again
ev = controls.handle([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_AC_BACK, mod=0, unicode="", scancode=0)])
controls.handle([pygame.event.Event(pygame.KEYUP, key=pygame.K_AC_BACK, mod=0, unicode="", scancode=0)])
check(keys_down(ev) == ["cancel"], "Android back = B")
controls.handle([finger(pygame.FINGERDOWN, 5, (100, 100), size), finger(pygame.FINGERUP, 5, (100, 100), size)])
check(controls.touch_on(), "a touch brings the buttons back")
controls.handle([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=0, unicode="z", scancode=0)])
check(not controls.touch_on(), "a keyboard key hides them")

# ---- a dialogue page turns with a tap
import ui  # noqa: E402
d = ui.Dialogue.__new__(ui.Dialogue)
print("\n%s" % ("ALL OK" if not FAILS else "%d FAILED" % len(FAILS)))
