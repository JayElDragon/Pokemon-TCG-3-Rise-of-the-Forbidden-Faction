"""Player options: music and sound volume, text speed, duel speed and how the picture fills the screen; after the credits also
Unlimited mode and the Grand Master level (ending_story.md, section 9).

They belong to the player, not to a save slot, so they live in their own small file (or
localStorage in the browser build). load() at start-up, apply() after any change.
"""
import json
import os
import sys

import player
from display import LEGACY_PORTRAIT_SIZES, PORTRAIT_DEFAULT, PORTRAIT_SIZES

OPTIONS_FILE = os.path.join(os.path.dirname(player.SAVE_FILE), ".pokemon_tcg_gb3_options.json")
OPTIONS_KEY = "gb3_options"

_ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ
# touch: the on-screen buttons, controls.TOUCH_MODES; always on by default on Android
DEFAULTS = {"music": 7, "sfx": 8, "text": 1, "duel": 1, "screen": 0, "wide16": 1, "touch": 0 if _ANDROID else 1,
            "unlimited": 0, "level": 0, "orient": 0, "portrait_size": PORTRAIT_DEFAULT, "hdcards": 1, "trophy_alerts": 1, "fps": 0, "pixel_scale": 0, "bold_text": 1, "text_size": 0, "keyboard_layout": 0, "gamepad_layout": 0, "review_opening_hand": 1, "confirm_item_use": 1}
TOUCH = ["On", "Auto", "Off"]                    # controls.TOUCH_MODES
SCREENS = ["Full", "4:3", "10:9"]          # display.SCREEN_MODES (held upright: Game Boy layout by itself)          # display.SCREEN_MODES
# Android view: fixed on startup and reapplied after saving Options.
VIEWS = ["Horizontal", "Vertical"]
CARDS = ["Normal", "HD"]                 # HD scans for the big cards (display.hd_card); Normal is lighter
VALUES = dict(DEFAULTS)

# text speed: name and letters a second (0: the whole page at once)
TEXT_SPEEDS = [("Slow", 30), ("Normal", 60), ("Fast", 120), ("Instant", 0)]
TEXT_WEIGHTS = ("Normal", "Bold")
TEXT_SIZES = ("Normal", "Large")
# duel speed: name and how long the duel's pauses and animations last (1.0 = as designed)
DUEL_SPEEDS = [("Slow", 1.4), ("Normal", 1.0), ("Fast", 0.6), ("Turbo", 0.35)]
VOLUME_STEPS = 10
# Unlimited mode, once the game is beaten (the save's "unlimited" flag sets UNLOCKED):
#   Off         forbidden cards stay forbidden: they can't go in your deck (any already there sit out)
#   Symmetric   no limits on forbidden cards, for you and the CPU: any number in a deck, and they come
#               out of boosters
#   Asymmetric  the same for you only: the CPU's forbidden cards sit out
UNLIMITED = ["Off", "Symmetric", "Asymmetric"]
# with Unlimited mode on, the Grand Master level quietly appears: every CPU plays its best ("hard")
LEVELS = ["Normal", "Grand Master"]
UNLOCKED = False


def unlimited_mode():
    """0 Off, 1 Symmetric, 2 Asymmetric (always 0 before the game is beaten)."""
    return VALUES["unlimited"] if UNLOCKED else 0


def grand_master():
    """Gone (2026-12-16): Grand Master became the Very Hard difficulty (player.load_json moves old saves)."""
    return False


def had_grand_master():
    return bool(VALUES.get("unlimited") and VALUES.get("level"))


def top(key):
    """The highest value of an option."""
    return {"music": VOLUME_STEPS, "sfx": VOLUME_STEPS, "text": len(TEXT_SPEEDS) - 1, "duel": len(DUEL_SPEEDS) - 1,
            "screen": len(SCREENS) - 1, "wide16": 1, "touch": len(TOUCH) - 1, "unlimited": len(UNLIMITED) - 1, "level": len(LEVELS) - 1,
            "orient": len(VIEWS) - 1, "portrait_size": len(PORTRAIT_SIZES) - 1, "hdcards": 1, "trophy_alerts": 1, "fps": 1, "pixel_scale": 2, "bold_text": len(TEXT_WEIGHTS) - 1, "text_size": len(TEXT_SIZES) - 1, "keyboard_layout": 23, "gamepad_layout": 23, "review_opening_hand": 1, "confirm_item_use": 1}[key]


def trophy_alerts_enabled():
    return bool(VALUES["trophy_alerts"])


def _storage():
    if sys.platform == "emscripten":
        import platform as _p
        return _p.window.localStorage
    return None


def load():
    try:
        st = _storage()
        if st is not None:
            raw = st.getItem(OPTIONS_KEY)
        elif os.path.exists(OPTIONS_FILE):
            with open(OPTIONS_FILE, encoding="utf8") as f:
                raw = f.read()
        else:
            raw = None
        if raw:
            saved = json.loads(raw)
            # Existing preferences stored indices for the old five choices.
            # Migrate the old index to its exact percent, rather than silently
            # shrinking the player's picture after updating the game.
            if "portrait_size" in saved and saved.get("portrait_size_version", 1) < 2:
                old = saved["portrait_size"]
                if isinstance(old, int):
                    pct = LEGACY_PORTRAIT_SIZES[max(0, min(len(LEGACY_PORTRAIT_SIZES) - 1, old))]
                    saved["portrait_size"] = PORTRAIT_SIZES.index(pct)
            for k, v in saved.items():
                if k in DEFAULTS and isinstance(v, int):
                    VALUES[k] = v
            if "wide16" not in saved:          # options from before the 16:9 update: the screen goes Full once
                VALUES["screen"] = 0
    except Exception as e:
        print("options:", e)
    clamp()
    apply()
    import display
    display.set_view(VALUES["orient"])


def save():
    try:
        s = json.dumps(dict(VALUES, portrait_size_version=2))
        st = _storage()
        if st is not None:
            st.setItem(OPTIONS_KEY, s)
        else:
            with open(OPTIONS_FILE, "w", encoding="utf8") as f:
                f.write(s)
        # Persist first, in case Android recreates the Activity for the new orientation.
        import display
        display.set_view(VALUES["orient"])
    except Exception as e:
        print("options:", e)


def clamp():
    for k in DEFAULTS:
        VALUES[k] = max(0, min(top(k), VALUES.get(k, DEFAULTS[k])))


def apply():
    import audio
    import display
    import duel
    import pixel_font
    import ui
    pixel_font.set_bold(VALUES["bold_text"])
    pixel_font.set_size(VALUES["text_size"])
    ui.font_height = ui.font.point_size
    display.set_screen_mode(VALUES["screen"])
    display.set_fps_counter(VALUES["fps"])
    display.set_pixel_scale(VALUES["pixel_scale"])
    display.set_portrait_size(VALUES["portrait_size"])
    import controls
    controls.set_mode(VALUES["touch"])
    controls.set_button_layout(VALUES["keyboard_layout"], VALUES["gamepad_layout"])
    audio.set_volumes(VALUES["music"] / VOLUME_STEPS, VALUES["sfx"] / VOLUME_STEPS)
    ui.TEXT_CPS = TEXT_SPEEDS[VALUES["text"]][1]
    duel.SPEED = DUEL_SPEEDS[VALUES["duel"]][1]
    if not trophy_alerts_enabled():
        import achievements
        achievements.clear_notifications()
        audio.stop_sfx("trophy_shine")


def change(key, d):
    """Step an option; True if it changed."""
    if key == "difficulty":                  # the save's difficulty: only ever lowered
        import difficulty
        return difficulty.PD is not None and difficulty.lower(difficulty.PD, d)
    old = VALUES[key]
    VALUES[key] += d
    clamp()
    if VALUES[key] == old:
        return False
    apply()
    return True


def label(key):
    if key == "difficulty":
        import difficulty
        return difficulty.name()
    v = VALUES[key]
    if key == "text":
        return TEXT_SPEEDS[v][0]
    if key == "duel":
        return DUEL_SPEEDS[v][0]
    if key == "screen":
        return SCREENS[v]
    if key == "touch":
        return TOUCH[v]
    if key == "unlimited":
        return UNLIMITED[v]
    if key == "level":
        return LEVELS[v]
    if key == "orient":
        return VIEWS[v]
    if key == "pixel_scale":
        return ("Fit", "Integer", "Fast")[v]
    if key == "bold_text":
        return TEXT_WEIGHTS[v]
    if key == "text_size":
        return TEXT_SIZES[v]
    if key == "portrait_size":
        return "%d%%" % PORTRAIT_SIZES[v]
    if key == "hdcards":
        return CARDS[v]
    if key in ("trophy_alerts", "fps", "review_opening_hand", "confirm_item_use"):
        return "On" if v else "Off"
    return str(v)
