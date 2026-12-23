"""Every setting of the Options screen, used the way a player does: opened from the start menu
(and from the START menu in the map), changed with the d-pad, A and taps, then checked where it
acts in the game:

- Music        audio.VOLUME and the music channel's volume, 0 = silent
- Sound FX     audio.SFX_VOLUME and the volume a sound effect really plays at
- Text speed   ui.TEXT_CPS and how fast a dialogue page fills up (Instant = whole page)
- Duel speed   duel.SPEED and how long duel.wait() really waits
- Screen       display.MODE: Full / 4:3 (the default) / 10:9, map pixels beside the picture
- Unlimited    hidden until the game is beaten; Off / Symmetric / Asymmetric on the decks and boosters
- CPU level    only with Unlimited on; Grand Master makes every CPU "hard"
- Done / B / START close and SAVE; the next start loads them back; a broken file gives defaults

Run with USERPROFILE/HOME on a scratch folder (the options file sits next to the save):
    python tools/options_test.py
"""
import asyncio
import json
import os
import sys
import time
from tempfile import TemporaryDirectory

_profile = TemporaryDirectory(prefix="tcg-options-regression-")
os.environ["ANDROID_PRIVATE"] = _profile.name

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "game"))
sys.path.insert(0, os.getcwd())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1920, 1080))
import display  # noqa: E402

screen = display.init()
display._state["window"] = pygame.display.set_mode((1920, 1080))
display._layout()

import audio  # noqa: E402
import duel  # noqa: E402
import key_mappings  # noqa: E402
import options  # noqa: E402
import player  # noqa: E402
import start_menu  # noqa: E402
import tcg_decks  # noqa: E402
import title_screen  # noqa: E402
import ui  # noqa: E402

FAILS = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def key(button):
    return pygame.event.Event(pygame.KEYDOWN, key=key_mappings.BUTTONS[button][0], mod=0, unicode="", scancode=0)


def tap(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


for f in (options.OPTIONS_FILE,):
    if os.path.exists(f):
        os.remove(f)
options.VALUES.update(options.DEFAULTS)
options.UNLOCKED = False
options.load()

# ---------------------------------------------------------------- defaults
check(options.VALUES == options.DEFAULTS, "no options file: the defaults")
check(options.label("screen") == "Full" and display.MODE == 0, "Screen starts on Full (16:9)")
check(display.wide_extra() > display.WIDE_43, "Full: %d map pixels a side on the Odin's 1920x1080" % display.wide_extra())

# ---------------------------------------------------------------- open Options from the start menu
ph = type("PH", (), {"game_phase": "start_menu", "set_game_phase": lambda self, p: None})()
t = title_screen.Context(screen, ph)
m = start_menu.Context(screen, ph, t, player.PlayerData(), False)


def run(events=(), frames=1):
    for i in range(frames):
        m.update(list(events) if i == 0 else [])
        display.present()


run(frames=5)
while m.entries[m.index][0] != "options":
    run([key("down")])
run([key("affirm")], frames=3)
check(m.mode == "options" and m.opts is not None and m.opts.mode == "options", "start menu: A on Options opens it")
P = m.opts
rows = [k for k, _n in P.OPTIONS]
check(rows == ["music", "sfx", "trophy_alerts", "text", "bold_text", "text_size", "duel", "review_opening_hand", "confirm_item_use", "screen", "pixel_scale", "hdcards", "orient", "portrait_size", "fps", "touch", "controls", "done"], "rows before the credits: %s" % rows)


def go_to(name):
    for _ in range(len(P.OPTIONS)+1):
        if P.OPTIONS[P.option_index][0] == name:
            return
        run([key("down" if rows.index(name) > P.option_index else "up")])


def step(name, button, times=1):
    go_to(name)
    for _ in range(times):
        run([key(button)])


# ---- V71 independent duel convenience controls
check(options.VALUES["review_opening_hand"] == options.VALUES["confirm_item_use"] == 1, "V71 preferences default on")
step("review_opening_hand","left")
check(options.VALUES["review_opening_hand"] == 0 and options.VALUES["confirm_item_use"] == 1, "opening review toggles independently")
step("confirm_item_use","left")
check(options.VALUES["confirm_item_use"] == 0 and options.VALUES["review_opening_hand"] == 0, "item confirm toggles independently")
step("review_opening_hand","right");step("confirm_item_use","right")
if os.environ.get("V71_CAPTURE"):
    P.draw_options();pygame.image.save(screen,os.path.join(os.environ["V71_CAPTURE"],"options-v71.png"))

# ---- Music
pygame.mixer.init()
audio._state["ok"] = True
step("music", "left", 20)
check(options.VALUES["music"] == 0 and audio.VOLUME == 0, "Music: Left to 0 -> silent (%s)" % audio.VOLUME)
check(pygame.mixer.music.get_volume() == 0, "Music: the music channel is at 0")
step("music", "right", 3)
check(options.VALUES["music"] == 3 and abs(audio.VOLUME - 0.3) < 1e-6, "Music: Right x3 -> 3 (0.3)")
step("music", "right", 20)
check(options.VALUES["music"] == options.VOLUME_STEPS and audio.VOLUME == 1.0, "Music: stops at 10 (full)")
check(abs(pygame.mixer.music.get_volume() - 1.0) < 0.01, "Music: the channel follows (%.2f)" % pygame.mixer.music.get_volume())

# ---- Sound FX
step("sfx", "left", 20)
check(options.VALUES["sfx"] == 0 and audio.SFX_VOLUME == 0, "Sound FX: 0 -> silent")
audio.sfx("select")
s = audio._sounds.get("select")
check(bool(s) and s.get_volume() == 0, "Sound FX: an effect really plays at 0")
step("sfx", "right", 5)
audio.sfx("select")
check(options.VALUES["sfx"] == 5 and abs(audio._sounds["select"].get_volume() - 0.5) < 0.01,
      "Sound FX: 5 -> an effect plays at 0.5 (%.2f)" % audio._sounds["select"].get_volume())

# ---- Text speed
names = []
step("text", "left", 5)
for i in range(len(options.TEXT_SPEEDS)):
    names.append((options.label("text"), ui.TEXT_CPS))
    if i < len(options.TEXT_SPEEDS) - 1:
        step("text", "right")
check([n for n, _c in names] == ["Slow", "Normal", "Fast", "Instant"], "Text speed: %s" % [n for n, _c in names])
check([c for _n, c in names] == [30, 60, 120, 0], "Text speed: letters a second %s" % [c for _n, c in names])
d = ui.Dialogue(screen, "")
d.lines = ["A test line that is long enough"]
for label, cps in names:
    ui.TEXT_CPS = cps
    d.page_t0 = time.time() - 0.1
    shown = d.shown_letters()
    want = None if cps == 0 else 0.1 * cps
    check(shown is None if want is None else (shown is not None and abs(shown - want) <= 1), "Text speed %s: %s letters after 0.1 s" % (label, shown))
step("text", "left", 2)          # back to Normal
check(options.label("text") == "Normal" and ui.TEXT_CPS == 60, "Text speed: back to Normal")

# ---- Duel speed
step("duel", "left", 5)
got = []
for i in range(len(options.DUEL_SPEEDS)):
    t0 = time.perf_counter()
    asyncio.run(duel.wait(0.2))
    got.append((options.label("duel"), duel.SPEED, round(time.perf_counter() - t0, 2)))
    if i < len(options.DUEL_SPEEDS) - 1:
        step("duel", "right")
check([g[0] for g in got] == ["Slow", "Normal", "Fast", "Turbo"], "Duel speed: %s" % [g[0] for g in got])
check(all(abs(w - 0.2 * sp) < 0.06 for _n, sp, w in got), "Duel speed: a 0.2 s pause lasts %s" % [w for *_x, w in got])
step("duel", "left", 2)

# ---- Screen
seen = []
step("screen", "left", 5)
for i in range(3):
    run()
    seen.append((options.label("screen"), display.MODE, display.wide_extra(), display.picture_rect().size))
    if i < 2:
        step("screen", "right")
check([s[0] for s in seen] == ["Full", "4:3", "10:9"], "Screen: %s" % [s[0] for s in seen])
check(seen[0][2] > 64 and seen[1][2] == 64 and seen[2][2] == 0, "Screen: map pixels a side %s" % [s[2] for s in seen])
check(len({s[3] for s in seen}) == 1, "Screen: the picture keeps its size, never stretched %s" % (seen[0][3],))
step("screen", "left")           # back to 4:3
check(options.label("screen") == "4:3", "Screen: back to 4:3")

# ---- Touch pad: On always shows the buttons, Auto hides them on a key, Off never shows them
import controls  # noqa: E402

check(options.DEFAULTS["touch"] == 1, "Touch pad: Auto by default on a PC")
import subprocess  # noqa: E402
env = dict(os.environ, ANDROID_ARGUMENT="x")
out = subprocess.run([sys.executable, "-c", "import pygame; pygame.init(); pygame.display.set_mode((64, 64)); import options; print(options.DEFAULTS['touch'])"], env=env,
                     capture_output=True, text=True).stdout.strip().splitlines()[-1]
check(out == "0", "Touch pad: On by default on Android (a new install)")
controls.install()
step("touch", "left", 3)
check(options.label("touch") == "On" and controls.touch_on(), "Touch pad On: the buttons show")
controls.handle([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=0, unicode="z", scancode=0)])
check(controls.touch_on(), "Touch pad On: still there after a key / gamepad press")
step("touch", "right")
controls.handle([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=0, unicode="z", scancode=0)])
check(options.label("touch") == "Auto" and not controls.touch_on(), "Touch pad Auto: hidden after a key")
controls.handle([pygame.event.Event(pygame.FINGERDOWN, touch_id=1, finger_id=1, x=0.5, y=0.5, dx=0, dy=0, pressure=1)])
check(controls.touch_on(), "Touch pad Auto: back on a touch")
step("touch", "right")
L = controls.layout()
ev = controls.handle([pygame.event.Event(pygame.FINGERDOWN, touch_id=1, finger_id=2, x=L["affirm"][1].centerx / 1920,
                                         y=L["affirm"][1].centery / 1080, dx=0, dy=0, pressure=1)])
check(options.label("touch") == "Off" and not controls.touch_on() and not [e for e in ev if e.type == pygame.KEYDOWN],
      "Touch pad Off: no buttons, a touch where A was presses nothing")
step("touch", "left", 3)

# ---- Edit touch pad: drag, size, fade, reset, done; saved and loaded back
def finger(kind, pos, fid=9):
    t = {"down": pygame.FINGERDOWN, "move": pygame.FINGERMOTION, "up": pygame.FINGERUP}[kind]
    return pygame.event.Event(t, touch_id=1, finger_id=fid, x=pos[0] / 1920, y=pos[1] / 1080, dx=0, dy=0, pressure=1)


def feed(evs, frames=1):
    run(controls.handle(list(evs)), frames)


TF = controls._touch_file()
if os.path.exists(TF):
    os.remove(TF)
controls.load_custom()
go_to("controls")
feed([key("affirm")])
check(P.controls_draft is not None, "Controls submenu opens from Options")
for _ in range(8):
    feed([key("down")])
check(P.CONTROL_ROWS[P.control_index][0] == "touch", "Edit touch pad reachable in Controls")
feed([key("affirm")])
check(controls.editing() and controls.touch_on(), "Edit touch pad: A opens the editor, buttons shown")
before_mode, before_idx = P.mode, P.option_index
pad0 = pygame.Rect(controls.layout()["pad"][1])
feed([finger("down", pad0.center), finger("move", (pad0.centerx + 300, pad0.centery - 100)),
      finger("up", (pad0.centerx + 300, pad0.centery - 100))])
pad1 = controls.layout()["pad"][1]
check(abs(pad1.centerx - (pad0.centerx + 300)) <= 2 and abs(pad1.centery - (pad0.centery - 100)) <= 2,
      "dragging the d-pad moves it (%s -> %s)" % (pad0.center, pad1.center))
check(P.mode == before_mode and P.option_index == before_idx, "the menu behind does not react while editing")
bars = controls._bar_rects((1920, 1080))
feed([finger("down", bars["bigger"].center), finger("up", bars["bigger"].center)])
feed([finger("down", bars["bigger"].center), finger("up", bars["bigger"].center)])
pad2 = controls.layout()["pad"][1]
check(pad2.w > pad1.w and pad2.center == pad1.center, "Size + makes the chosen button bigger (%d -> %d)" % (pad1.w, pad2.w))
a0 = controls.layout()["affirm"][1]
feed([finger("down", a0.center), finger("move", (a0.centerx - 200, a0.centery)), finger("up", (a0.centerx - 200, a0.centery))])
check(controls._ed["sel"] == "affirm" and controls.layout()["affirm"][1].centerx < a0.centerx, "A can be moved on its own")
feed([finger("down", bars["lighter"].center), finger("up", bars["lighter"].center)])
check(controls._look["opacity"] == 2, "Fade - makes the buttons more see-through")
feed([key("right")])
check(controls.layout()["affirm"][1].centerx > a0.centerx - 200, "keyboard / gamepad: the d-pad nudges the chosen button")
feed([finger("down", bars["done"].center), finger("up", bars["done"].center)])
check(not controls.editing() and os.path.exists(TF), "Done closes the editor and saves")
moved = dict(controls.CUSTOM["land"])
controls.CUSTOM.clear()
controls.load_custom()
check(controls.CUSTOM.get("land") == moved and controls._look["opacity"] == 2, "the layout loads back")
check(controls.layout()["pad"][1].center == pad2.center, "the game uses the saved layout")
L = controls.layout()
ev = controls.handle([finger("down", L["pad"][1].midright, 3)])
check(any(e.type == pygame.KEYDOWN and e.key == controls.KEY["right"] for e in ev), "the moved d-pad still works")
controls.handle([finger("up", L["pad"][1].midright, 3)])
port = controls.layout((1080, 1920), pygame.Rect(0, 0, 1080, 972))["pad"][1]
check(port.centery > 972, "upright keeps its own layout (d-pad under the picture)")
feed([key("affirm")])
feed([finger("down", bars["reset"].center), finger("up", bars["reset"].center)])
check("land" not in controls.CUSTOM and controls.layout()["pad"][1] == pad0, "Reset puts the buttons back")
feed([key("cancel")])
check(not controls.editing() and P.controls_draft is not None, "B leaves the editor and returns to Controls")
feed([key("cancel")])
check(P.controls_draft is None and P.mode == "options", "B returns from Controls to Options")
open(TF, "w").write("{broken")
controls.load_custom()
check(controls.CUSTOM == {} and controls._look["opacity"] == 3, "a broken layout file: the automatic layout")
os.remove(TF)
controls.load_custom()

# ---- A on a row cycles it, taps on the left / right half of a value
go_to("text")
run([key("affirm")])
check(options.label("text") == "Fast", "A on Text speed steps it on (Normal -> Fast)")
r = P.option_row_rect(rows.index("text"))
run([tap((r.right - 10, r.centery))])
check(options.label("text") == "Instant", "tap on the right half: up")
run([tap((r.x + 310, r.centery))])
check(options.label("text") == "Fast", "tap on the left half: down")
run([key("affirm")])
run([key("affirm")])
check(options.label("text") == "Slow", "A at the end wraps round to the start")
step("text", "right")

# ---- Done saves; the file loads back
go_to("done")
run([key("affirm")], frames=3)
check(m.mode != "options", "Done closes Options")
saved = json.load(open(options.OPTIONS_FILE))
check(saved == dict(options.VALUES, portrait_size_version=2), "Done saves to %s" % os.path.basename(options.OPTIONS_FILE))
keep = dict(options.VALUES)
options.VALUES.update(options.DEFAULTS)
options.load()
check(options.VALUES == keep, "the saved options load back")
check(audio.VOLUME == keep["music"] / 10 and ui.TEXT_CPS == options.TEXT_SPEEDS[keep["text"]][1]
      and duel.SPEED == options.DUEL_SPEEDS[keep["duel"]][1] and display.MODE == keep["screen"],
      "loading applies them at once (volume, text, duel, screen)")

# B and START close (and save) too
for b in ("cancel", "start"):
    run([key("affirm")], frames=2)
    if m.mode != "options":
        m.mode = "menu"
        while m.entries[m.index][0] != "options":
            run([key("down")])
        run([key("affirm")], frames=2)
    P = m.opts
    step("music", "left")
    run([key(b)], frames=2)
    check(m.mode != "options" and json.load(open(options.OPTIONS_FILE))["music"] == options.VALUES["music"],
          "%s closes Options and saves" % b.upper().replace("CANCEL", "B"))

# a broken or odd file: defaults, values clamped
open(options.OPTIONS_FILE, "w").write("{not json")
options.VALUES.update(options.DEFAULTS)
options.load()
check(options.VALUES == options.DEFAULTS, "a broken options file: the defaults, no crash")
open(options.OPTIONS_FILE, "w").write(json.dumps({"music": 99, "screen": -3, "text": "x", "nonsense": 1}))
options.load()
check(options.VALUES["music"] == 10 and options.VALUES["screen"] == 0 and options.VALUES["text"] == 1,
      "out-of-range values are clamped, wrong types ignored")

# ---------------------------------------------------------------- after the credits: Unlimited + CPU level
options.VALUES.update(options.DEFAULTS)
options.VALUES["unlimited"] = 2          # set before the game is beaten: must not count
check(options.unlimited_mode() == 0, "Unlimited does nothing before the game is beaten")
options.VALUES["unlimited"] = 0
options.UNLOCKED = True
import pause_menu  # noqa: E402

P = pause_menu.PauseMenu(screen, start_menu._Shim(player.PlayerData()))
P.mode = "options"
P.option_index = 0
m.opts, m.mode = P, "options"
rows = [k for k, _n in P.OPTIONS]
check(rows == ["music", "sfx", "trophy_alerts", "text", "bold_text", "text_size", "duel", "review_opening_hand", "confirm_item_use", "screen", "pixel_scale", "hdcards", "orient", "portrait_size", "fps", "touch", "controls", "unlimited", "done"], "beaten: the Unlimited row appears")
step("unlimited", "right")
rows = [k for k, _n in P.OPTIONS]
check(options.label("unlimited") == "Symmetric" and "level" not in rows, "Unlimited Symmetric: obsolete CPU level row stays removed")
check(len(P.option_page_indices()) * P.ROW_H + P.ROW_Y0 <= 216, "visible settings fit the panel")

def deck_with_forbidden():
    k = next(k for k, c in tcg_decks.CARDS.items() if c.name == "Gust of Wind")
    return {k: 2, "Fire Energy": 10}


def forbidden_in(deck):
    return sum(n for k, n in deck.items() if tcg_decks.CARDS.get(k) is not None and
               tcg_decks.CARDS[k].name in tcg_decks.FORBIDDEN)


gust = next((c for c in tcg_decks.CARDS.values() if c.name == "Gust of Wind"), None)
mine, theirs, diff = tcg_decks.duel_rules(deck_with_forbidden(), deck_with_forbidden(), "standard")
check(options.unlimited_mode() == 1 and tcg_decks.in_boosters(gust), "Symmetric: forbidden cards come out of boosters")
check(forbidden_in(mine) == 2 and forbidden_in(theirs) == 2, "Symmetric: both decks keep their forbidden cards")
step("unlimited", "right")
mine, theirs, diff = tcg_decks.duel_rules(deck_with_forbidden(), deck_with_forbidden(), "standard")
check(options.label("unlimited") == "Asymmetric" and forbidden_in(mine) == 2 and forbidden_in(theirs) == 0,
      "Asymmetric: only your forbidden cards play, the CPU's sit out")
step("unlimited", "left", 2)
mine, theirs, diff = tcg_decks.duel_rules(deck_with_forbidden(), deck_with_forbidden(), "standard")
check(forbidden_in(mine) == 0 and forbidden_in(theirs) == 2 and diff == "standard",
      "Off: your forbidden cards sit out (the Forbidden Faction keeps theirs)")
check(options.unlimited_mode() == 0 and not tcg_decks.in_boosters(gust) and "level" not in [k for k, _n in P.OPTIONS],
      "Unlimited Off: forbidden cards gone from boosters, CPU level hidden")
# Grand Master became per-save Very Hard; current field Options can only lower difficulty.
import difficulty
from types import SimpleNamespace
pd = player.PlayerData()
pd.event_flags["difficulty"] = "veryhard"
difficulty.PD = pd
P = pause_menu.PauseMenu(screen, SimpleNamespace(player_data=pd, map_holder=object()))
P.mode = "options"
m.opts, m.mode = P, "options"
rows = [k for k, _n in P.OPTIONS]
check("difficulty" in rows and "level" not in rows, "Field Options expose per-save difficulty, not obsolete CPU level")
step("difficulty", "left")
check(difficulty.current(pd) == "hard", "Difficulty: Very Hard -> Hard via Left")
step("difficulty", "right")
check(difficulty.current(pd) == "hard", "Difficulty cannot be raised via Right")
step("difficulty", "affirm")
check(difficulty.current(pd) == "hard", "Difficulty cannot be raised via A")
check(not options.grand_master(), "Legacy Grand Master no longer changes CPU difficulty")

options.UNLOCKED = False
for f in (options.OPTIONS_FILE,):
    if os.path.exists(f):
        os.remove(f)
print("\n%s" % ("ALL OK" if not FAILS else "%d FAILED" % len(FAILS)))
pygame.quit()
_profile.cleanup()
raise SystemExit(bool(FAILS))
