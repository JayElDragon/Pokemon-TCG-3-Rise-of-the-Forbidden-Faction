"""The window: the game always draws on one 640x576 surface (the Game Boy Color's 160x144 at x4),
and this module puts that picture on whatever screen it runs on, PC or Android, any size.

- The picture keeps its 10:9 shape and is centred; the rest of the screen is a dark border.
- The picture is as big as fits, never stretched (nearest neighbour). The Screen option says how
  much of a wide screen the map uses: Full, 4:3 or 10:9 (the picture alone).
- The window can be resized; F11 or Alt+Enter switches full screen on a PC.
- Clicks and taps are moved back into the 640x576 picture's coordinates, so the game never
  sees the window's size.

Under pygbag (sys.platform "emscripten") it is a passthrough.
"""
import os
import sys
from time import perf_counter

import pygame

W, H = 640, 576
WEB = sys.platform == "emscripten"
ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ or "ANDROID_ROOT" in os.environ
BORDER = (16, 12, 28)

_state = {"window": None, "surface": None, "full": False, "rect": pygame.Rect(0, 0, W, H), "cache": None,
          "border": None, "border_tile": None, "border_big": None, "overlay": None, "portrait_top": False}


def relayout():
    if _state["window"] is not None and not WEB:
        _layout()


def set_overlay(fn, portrait_top=False, make_room=None):
    """fn(window, picture_rect) draws over the finished frame (the touch buttons, controls.py).
    portrait_top: on a screen taller than wide, the picture sits near the top, leaving the
    bottom free for the buttons."""
    _state["overlay"] = fn
    _state["portrait_top"] = portrait_top
    _state["make_room"] = make_room     # while it returns True the picture shrinks to leave room
    if _state["window"] is not None:
        _layout()


def window_size():
    w = _state["window"]
    return w.get_size() if w is not None else (W, H)


def picture_rect():
    return _state["crect"] if _state.get("canvas") is not None else _state["rect"]


def set_canvas(surf):
    """A 16:9 screen (the duel, 1024x576) shown fitted to the whole window instead of the 640x576 picture;
    None goes back to the picture (user, 2026-12-16: the game fills the screen)."""
    if surf is _state.get("canvas"):
        return
    _state["canvas"] = surf
    _canvas_layout()


def hd_card(card, rect, surf=None, angle=0, dim=False, over=(), clip=None):
    """Draw this card, this frame, from the HD scans at the screen's own resolution, over the finished picture
    (user, 2026-12-16: HD cards in duels, the deck editor and packs). rect: where the card is on `surf` (the canvas,
    the 640x576 picture, or a subsurface of them); angle: turned like the card under it; dim: greyed;
    over: rects on `surf` drawn on top of the card (badges...), put back over the HD card; clip: a rect it stays in."""
    import options
    if not options.VALUES.get("hdcards", 1):      # Options > Cards: Normal (user 2026-12-17: lag)
        return
    off = surf.get_abs_offset() if surf is not None else (0, 0)
    mv = lambda r: pygame.Rect(r).move(off) if r is not None else None
    _state.setdefault("hd", []).append((card, mv(rect), angle, dim, [mv(o) for o in over], mv(clip)))


_ROT_HD = {}


def _draw_hd(win, cr, c, scaled=None):
    items = _state.get("hd") or []
    _state["hd"] = []
    if not items:
        return
    import tcg_ui as U
    U.HD_LOADS[0] = 2
    sx, sy = cr.w / float(c.get_width()), cr.h / float(c.get_height())

    def phys(r):
        return pygame.Rect(cr.x + round(r.x * sx), cr.y + round(r.y * sy), round(r.w * sx), round(r.h * sy))
    src = scaled if scaled is not None else c
    for card, r, angle, dim, over, clip in items:
        pr = phys(r)
        win.set_clip(phys(clip).clip(cr) if clip is not None else cr)
        img = U.card_image_hd(card, pr.size, dim)
        if angle:
            # turned: with alpha, or the corners the turn opens up came out black (Odin, 2026-12-17)
            key = (getattr(card, "img", None), pr.size, bool(dim), round(angle, 1))
            rot = _ROT_HD.get(key)
            if rot is None:
                rot = pygame.transform.rotozoom(img.convert_alpha(), round(angle, 1), 1)
                if len(_ROT_HD) > 12:
                    _ROT_HD.clear()
                _ROT_HD[key] = rot
            win.blit(rot, rot.get_rect(center=pr.center))
        else:
            win.blit(img, pr.topleft)
        for o in over:                                    # what was drawn over the card goes back on top
            po = phys(o)
            if scaled is not None:
                win.blit(scaled, po.topleft, po.move(-cr.x, -cr.y))
            else:
                win.blit(c, po.topleft, o)
        win.set_clip(None)


def want_canvas(surf, center_input=False):
    """Request a canvas; input normally follows it, unless it wraps a classic scene."""
    _state["want"] = surf
    _state["center_input"] = surf if center_input else None


def take_canvas_request():
    surf = _state.get("want")
    _state["want"] = None
    return surf


def wide_backdrop(picture, size=(1024, 576)):
    """What is on screen now, as a wide picture: the overworld's wide view with the picture in the middle,
    or the picture on the border colour."""
    out = pygame.Surface(size).convert()
    out.fill(BORDER)
    wide = _wide.get("surf") if _wide.get("frame") is not None or _state.get("wide_shown") else None
    x = (size[0] - W) // 2
    if wide is not None:
        extra = (wide.get_width() - W) // 2
        out.blit(wide, (x - extra, 0))
    out.blit(picture, (x, 0))
    return out


_pixel_scale = 0


def set_pixel_scale(mode):
    global _pixel_scale
    if mode != _pixel_scale:
        _pixel_scale = mode
        relayout()


def _fit_scale(fit):
    # Render assets on a 4x GBC grid; e.g. 2.25 here means 9 physical pixels
    # per GBC pixel. Only use Fit below even the smallest whole-pixel size.
    return int(fit * 4 + 1e-9) / 4 if _pixel_scale == 1 and fit >= 0.25 else fit


def _canvas_layout():
    c = _state.get("canvas")
    if c is None or _state["window"] is None:
        return
    ww, wh = _state["window"].get_size()
    cw, ch = c.get_size()
    m = eff_mode()
    room = ww if m in (0, 3) else min(ww, int(wh * (4 / 3 if m == 1 else 10 / 9)))
    k = _fit_scale(min(room / cw, (wh * 0.64 if m == 3 else wh) / ch))
    w, h = int(cw * k), int(ch * k)
    y = (wh - h) // 2
    if m == 3:
        y = min(y, int(wh * 0.06))                 # upright: at the top, the buttons below
    _state["crect"] = pygame.Rect((ww - w) // 2, y, w, h)
    if m == 3:
        _state["crect"] = _pic_fit((cw, ch), (ww, wh))


VIEW = 0                  # 0 Horizontal, 1 Vertical. Android does not follow the sensor.
_SDL_ORIENTATION = ("LandscapeLeft", "Portrait")
_SDL_HINT = b"SDL_IOS_ORIENTATIONS"   # the SDL2 hint also used by its Android backend
_android_sdl = None
_orientation_error = False


def _view_hint():
    """Load the saved view before SDL opens the fullscreen window."""
    global VIEW
    try:
        import json
        d = os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")
        with open(os.path.join(d, ".pokemon_tcg_gb3_options.json"), encoding="utf8") as f:
            VIEW = int(json.load(f).get("orient", 0) == 1)
    except (OSError, ValueError, TypeError, AttributeError):
        VIEW = 0
    _apply_android_lock()


def _apply_android_lock():
    """Use the fixed Activity orientation and prevent SDL from enabling sensor rotation."""
    global _android_sdl, _orientation_error
    if not ANDROID or WEB:
        return False
    hint = _SDL_ORIENTATION[VIEW]
    os.environ[_SDL_HINT.decode("ascii")] = hint
    try:
        import ctypes
        P, V, I = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
        if _android_sdl is None:
            sdl = ctypes.CDLL("libSDL2.so")
            sdl.SDL_SetHintWithPriority.argtypes = (V, V, I)
            sdl.SDL_SetHintWithPriority.restype = I
            sdl.SDL_AndroidGetJNIEnv.argtypes = ()
            sdl.SDL_AndroidGetJNIEnv.restype = P
            sdl.SDL_AndroidGetActivity.argtypes = ()
            sdl.SDL_AndroidGetActivity.restype = P
            _android_sdl = sdl
        sdl = _android_sdl
        sdl.SDL_SetHintWithPriority(_SDL_HINT, hint.encode("ascii"), 2)    # SDL_HINT_OVERRIDE
        env = sdl.SDL_AndroidGetJNIEnv()
        if not env:
            return False
        act = sdl.SDL_AndroidGetActivity()
        if not act:
            return False
        fns = ctypes.cast(ctypes.cast(env, ctypes.POINTER(P))[0], ctypes.POINTER(P))

        def fn(i, res, *args):
            return ctypes.CFUNCTYPE(res, *args)(fns[i])

        ExceptionClear = fn(17, None, P)
        DeleteLocalRef = fn(23, None, P, P)
        GetObjectClass = fn(31, P, P, P)
        GetMethodID = fn(33, P, P, P, V, V)
        CallVoidMethodA = fn(63, None, P, P, P, P)
        ExceptionCheck = fn(228, ctypes.c_ubyte, P)
        cls = None
        try:
            cls = GetObjectClass(env, act)
            put = GetMethodID(env, cls, b"setRequestedOrientation", b"(I)V") if cls else None
            if not put:
                if ExceptionCheck(env):
                    ExceptionClear(env)
                return False
            class JValue(ctypes.Union):
                _fields_ = [("i", I), ("j", ctypes.c_int64)]
            arg = JValue(i=VIEW)     # ActivityInfo: LANDSCAPE=0, PORTRAIT=1 (not SENSOR_*).
            CallVoidMethodA(env, act, put, ctypes.cast(ctypes.pointer(arg), P))
            if ExceptionCheck(env):
                ExceptionClear(env)
                return False
            return True
        finally:
            if cls:
                DeleteLocalRef(env, cls)
            DeleteLocalRef(env, act)
    except Exception as e:
        if not _orientation_error:
            print("orientation:", e)
            _orientation_error = True
        return False


def set_view(view):
    """Apply a saved choice live. PC and browser windows remain resizable."""
    global VIEW
    if not ANDROID or WEB:
        return
    view = int(view == 1)
    if VIEW != view:
        VIEW = view
        _apply_android_lock()
        _sync_android_page(pygame.display.get_surface())


def _logical(ws):
    """The size the game draws the whole phone screen at. Drawing at the phone's own resolution (2400x1080 and
    up) and scaling it on the CPU every frame made cheap phones crawl (tester videos, 2026-12-16): the page is
    drawn small, at about the game's own size, and the phone's GPU stretches it to the screen (SCALED)."""
    w, h = ws
    if w <= 0 or h <= 0:
        return ws
    try:
        import options
        hd = options.VALUES.get("hdcards", 1)
    except Exception:
        hd = 1
    # The integer option must use actual pixels, rather than applying a
    # second fractional GPU scale to an already integer-scaled picture.
    if _pixel_scale == 1 or (hd and _pixel_scale != 2):
        return (w, h)
    short = 576 if not VIEW else 720     # 576: the 640x576 picture fits 1:1; upright it must fit across
    if min(w, h) <= short:
        return (w, h)
    k = short / float(min(w, h))
    return (int(round(w * k)), int(round(h * k)))


def _open_android():
    try:
        ws = tuple(pygame.display.get_desktop_sizes()[0])
        try:
            win = pygame.display.get_window_size()
            if win[0] > 0 and win[1] > 0:
                ws = tuple(win)
        except Exception:
            pass
        return pygame.display.set_mode(_logical(ws), pygame.FULLSCREEN | pygame.SCALED)
    except Exception as e:                                    # no GPU renderer: the old way
        print("scaled window:", e)
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.RESIZABLE)


def init():
    """Opens the window and returns the 640x576 surface the game draws on."""
    if WEB:
        _state["window"] = _state["surface"] = pygame.display.set_mode((W, H))
        return _state["surface"]
    else:
        if ANDROID:                                   # a phone or tablet: always the whole screen
            _view_hint()
            _state["full"] = True
            _state["window"] = _open_android()
            _apply_android_lock()   # SDL also requests an orientation while creating the window.

        else:
            _state["window"] = pygame.display.set_mode((W, H), pygame.RESIZABLE)
            pygame.display.set_caption("Pokemon TCG GB3")
    _state["surface"] = pygame.Surface((W, H)).convert()
    _layout()
    return _state["surface"]


# how much of the screen the game uses (the Screen option, options.py). The picture is always as
# big as fits and never stretched; on the map, a wider screen shows more of the world:
#   0 Full   the map goes on to the screen's edges
#   1 4:3    the map goes on to a 4:3 frame (64 game pixels a side), the rest is border
#   2 10:9   just the Game Boy Color picture, border round it
SCREEN_MODES = ["Full", "4:3", "10:9"]   # held upright, any of them becomes the Game Boy layout (eff_mode)
WIDE_43 = (H * 4 // 3 - W) // 2              # 64
MODE = 0                                     # Full (16:9 on the Odin) by default (options.DEFAULTS)


_wide = {"surf": None, "extra": 0, "frame": None}


def wide_extra():
    """Game pixels (on the 640-wide surface's scale) of map the overworld may draw on each side of
    the picture, so a wide screen shows more of the world instead of dark bands. 0: none."""
    if WEB or eff_mode() in (2, 3) or _state["window"] is None:
        return 0
    if eff_mode() == 1:
        r = _state["rect"]
        return WIDE_43 if r.x >= int(WIDE_43 * r.w / W) else 0
    r = _state["rect"]
    ww = _state["window"].get_width()
    if r.x <= 0:
        return 0
    scale = r.w / W
    return min(1280, (int((r.x / scale) + 3) // 4 + 1) * 4)


def wide_surface():
    """The surface to draw this frame's wide view on: (640 + 2*extra) x 576, or None."""
    extra = wide_extra()
    if not extra:
        return None
    s = _wide["surf"]
    if s is None or s.get_width() != W + 2 * extra:
        s = _wide["surf"] = pygame.Surface((W + 2 * extra, H)).convert()
    _wide["extra"] = extra
    return s


def wide_frame():
    """The wide view this frame is building (after the overworld drew it), or None: what the dialogue box
    draws across when the screen is wider than the picture."""
    return _wide["surf"] if _wide.get("frame") is not None else None


def show_wide():
    """The overworld drew this frame's wide view: show it round the picture."""
    _wide["frame"] = _wide["surf"]


def _blit_wide(win, r):
    """The wide view behind the picture, dimmed like the picture when a fade or a menu is over it."""
    wide = _wide["frame"]
    _wide["frame"] = None
    if wide is None:
        return False
    import numpy as np
    extra = _wide["extra"]
    surf = _state["surface"]
    # how much the picture was darkened over the map: its edge columns against the same map columns
    a = pygame.surfarray.pixels3d(surf)
    b = pygame.surfarray.pixels3d(wide)
    pic = float(a[0].sum()) + float(a[W - 1].sum())
    raw = float(b[extra].sum()) + float(b[extra + W - 1].sum())
    grey = bool((a[0, :, 0] == a[0, :, 1]).all() and (a[0, :, 1] == a[0, :, 2]).all()) and not \
        bool((b[extra, :, 0] == b[extra, :, 1]).all())
    del a, b
    k = 1.0 if raw <= 0 else max(0.0, min(1.0, pic / raw))
    scale = r.w / W
    # only the two strips beside the picture show: scale just those (scaling the whole wide view to
    # the screen every frame kept a handheld's CPU flat out, and hot)
    ww = win.get_width()
    for side in (0, 1):
        sw = (r.x if side == 0 else ww - r.right)            # screen pixels to fill on this side
        if sw <= 0:
            continue
        src_w = min(extra, int(sw / scale) + 2)
        if src_w <= 0:
            continue
        src = pygame.Rect(extra - src_w if side == 0 else extra + W, 0, src_w, wide.get_height())
        tw = int(round(src_w * scale))
        key = "strip%d" % side
        big = _wide.get(key)
        if big is None or big.get_size() != (tw, r.h):
            big = _wide[key] = pygame.Surface((tw, r.h)).convert()
        pygame.transform.scale(wide.subsurface(src), (tw, r.h), big)
        if grey:
            arr = pygame.surfarray.pixels3d(big)
            g = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114).astype(np.uint8)
            arr[:, :, 0] = g
            arr[:, :, 1] = g
            arr[:, :, 2] = g
            del arr
        if k < 0.97:
            v = int(255 * k)
            big.fill((v, v, v), special_flags=pygame.BLEND_MULT)
        win.blit(big, (r.x - tw, r.y) if side == 0 else (r.right, r.y))
    return True


FRAME_EDGE = (96, 80, 140)


def frame_rect():
    """The shape the Screen option asks for, in window pixels: the whole window (Full), the
    picture plus 64 game pixels a side (4:3, as far as the window allows) or the picture (10:9).
    Inside it: the map in the overworld, the border pattern elsewhere; outside it: black."""
    win = _state["window"]
    ww, wh = win.get_size() if win is not None else (W, H)
    r = _state["rect"]
    m = eff_mode()
    if m == 0:
        return pygame.Rect(0, 0, ww, wh)
    if m in (2, 3):
        return pygame.Rect(r)
    side = min(r.x, round(WIDE_43 * r.w / W))
    return pygame.Rect(r.x - side, r.y, r.w + 2 * side, r.h)


def eff_mode():
    """Horizontal uses Screen; Vertical uses the upright Game Boy layout."""
    if ANDROID and not WEB:
        return 3 if VIEW else MODE
    w = _state["window"]
    if w is not None and not WEB:
        ww, wh = w.get_size()
        if wh > ww * 1.2:
            return 3
    return MODE


# The percent describes the maximum safe game-picture width in Vertical view,
# not the physical display height. 100% uses all available width on a tall phone.
LEGACY_PORTRAIT_SIZES = (75, 85, 90, 95, 100)
PORTRAIT_SIZES = tuple(range(70, 101, 5))
PORTRAIT_DEFAULT = PORTRAIT_SIZES.index(90)
_portrait_size = PORTRAIT_DEFAULT


def set_portrait_size(index):
    global _portrait_size
    index = max(0, min(len(PORTRAIT_SIZES) - 1, int(index)))
    if index != _portrait_size:
        _portrait_size = index
        if eff_mode() == 3:
            relayout()


def _portrait_slot(ww, wh):
    """A percentage of the largest undistorted game picture, with a usable
    touch panel reserved even for short/foldable portrait displays.
    Width is the limiting factor on tall phones; increasing the size never
    crops the game or steals the control area on shorter displays.
    """
    pct = PORTRAIT_SIZES[_portrait_size]
    gap = max(4, round(ww * 0.025))
    reserve = min(round(wh * 0.48), upright_lip(ww) + round(ww * 0.42))
    max_w = max(1, min(ww, (wh - gap - reserve) * W // H))
    w = max(1, round(max_w * pct / 100))
    y = gap + round((max_w - w) * 0.10)
    return pygame.Rect((ww - w) // 2, y, w, max(1, round(w * H / W)))


def portrait_slot(size=None):
    """Public reserved game area; the red shell and touch panel anchor to it,
    not to a narrower letterboxed canvas."""
    return _portrait_slot(*(size or window_size()))


def set_screen_mode(mode):
    global MODE
    if mode != MODE:
        MODE = mode
        relayout()




def _layout():
    ww, wh = _state["window"].get_size()
    _state["laid_for"] = (ww, wh)
    fit = min(ww / W, wh / H)
    room = _state.get("make_room")
    scale = _fit_scale(fit)
    w, h = int(W * scale), int(H * scale)
    if room is not None and room() and wh <= ww * 1.2 and (ww - w) / 2 < 0.14 * ww:
        # touch buttons on a screen without room beside the picture (a 4:3 tablet): shrink it
        # until the bands beside it can hold them
        scale = _fit_scale(min(scale, ww * 0.72 / W))
        w, h = int(W * scale), int(H * scale)
    if eff_mode() == 3:              # upright on an almost square screen (a foldable): leave the buttons a third
        scale = _fit_scale(min(scale, wh * 0.64 / H))
        w, h = int(W * scale), int(H * scale)
    y = (wh - h) // 2
    if (_state["portrait_top"] or eff_mode() == 3) and wh > ww * 1.2:
        y = min(y, int(wh * 0.06))
    _state["rect"] = pygame.Rect((ww - w) // 2, y, w, h)
    if eff_mode() == 3:
        _state["rect"] = _pic_fit((W, H), (ww, wh))
    _state["cache"] = None
    _state["border_big"] = None
    _canvas_layout()


def set_border(tile=None):
    """What fills the screen round the picture: a small pattern drawn in Game Boy pixels (it is
    blown up by the same scale as the picture, so its dots match), or None for the plain dark
    border. The title screen sets its purple dither here."""
    _state["border_tile"] = tile
    _state["border_big"] = None


def _default_tile():
    """The pattern every screen shows round the picture when it sets none of its own: the title's
    purple dots, dimmed, so the Screen option's shape is visible on every screen."""
    t = _state.get("default_tile")
    if t is None:
        t = pygame.Surface((4, 4))
        dark, light = (30, 20, 46), (44, 30, 66)
        for i, on in enumerate((1, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 0, 0, 1, 0, 0)):
            t.set_at((i % 4, i // 4), light if on else dark)
        _state["default_tile"] = t
    return t


def _border_surface(size):
    tile = _state["border_tile"] or _default_tile()
    big = _state["border_big"]
    if big is None or big.get_size() != size:
        k = max(1, round(_state["rect"].w / W * 4))           # screen pixels per Game Boy pixel
        t = pygame.transform.scale(tile, (tile.get_width() * k, tile.get_height() * k))
        big = pygame.Surface(size).convert()
        r = _state["rect"]
        ox, oy = r.x % t.get_width(), r.y % t.get_height()     # lines the dots up with the picture
        for y in range(oy - t.get_height(), size[1], t.get_height()):
            for x in range(ox - t.get_width(), size[0], t.get_width()):
                big.blit(t, (x, y))
        _state["border_big"] = big
    return big


def toggle_fullscreen():
    if WEB or ANDROID:
        return
    _state["full"] = not _state["full"]
    if _state["full"]:
        _state["window"] = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        _state["window"] = pygame.display.set_mode((W, H), pygame.RESIZABLE)
    _layout()


def _to_game(pos):
    c = _state.get("canvas")
    if c is not None:
        r = _state["crect"]
        cw, ch = c.get_size()
        x = (pos[0] - r.x) * cw / max(1, r.w)
        y = (pos[1] - r.y) * ch / max(1, r.h)
        if c is _state.get("center_input"):  # taps in the classic center
            x -= (cw - W) // 2
            return int(min(W - 1, max(0, x))), int(min(H - 1, max(0, y)))
        return int(min(cw - 1, max(0, x))), int(min(ch - 1, max(0, y)))
    r = _state["rect"]
    x = (pos[0] - r.x) * W / max(1, r.w)
    y = (pos[1] - r.y) * H / max(1, r.h)
    return int(min(W - 1, max(0, x))), int(min(H - 1, max(0, y)))


def handle(events):
    """Takes the window's own events (resize, full screen) and returns the rest for the game,
    with mouse positions turned into picture coordinates."""
    if WEB:
        return events
    out = []
    for e in events:
        if ANDROID and e.type in (getattr(pygame, "APP_DIDENTERFOREGROUND", -1),
                                  getattr(pygame, "WINDOWRESTORED", -1)):
            _apply_android_lock()
        if e.type in (pygame.VIDEORESIZE, getattr(pygame, "WINDOWSIZECHANGED", -1),
                      getattr(pygame, "APP_DIDENTERFOREGROUND", -1), getattr(pygame, "WINDOWRESTORED", -1)):
            _layout()
            continue
        if e.type == pygame.KEYDOWN and (e.key == pygame.K_F11 or
                                         (e.key == pygame.K_RETURN and getattr(e, "mod", 0) & pygame.KMOD_ALT)):
            toggle_fullscreen()
            continue
        if e.type == pygame.MOUSEBUTTONDOWN and not picture_rect().collidepoint(e.pos):
            continue                    # a tap on the border, not on the game
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            d = dict(e.dict)
            d["pos"] = _to_game(e.pos)
            e = pygame.event.Event(e.type, d)
        out.append(e)
    return out


_shell_cache = {"key": None, "surf": None}

# the user's handheld picture (assets/handheld_vertical.png, 2026-12-16): only its lower half (the buttons, the
# Pokemon logo, the speaker) is used, under the game's own picture; the Nintendo logo is painted over with the
# body's yellow. Coordinates in the picture's own pixels; controls.layout puts the touch buttons on the drawn ones.
HANDHELD = {"low": (12, 10, 782, 588),
            "pad": (166, 221, 205), "affirm": (699, 193, 88), "cancel": (552, 245, 92),
            "select": (344, 461, 80, 34), "start": (465, 461, 80, 34)}
_hh = {"img": None, "key": None, "geom": None}


def _handheld_img():
    """The user's buttons panel (assets/handheld_buttons.png, 2026-12-16), as given; its top rows (the end of a
    screen's bezel) are left out, the game's picture has its own."""
    if _hh["img"] is None:
        try:
            im = pygame.image.load(os.path.join("assets", "handheld_buttons.png")).convert()
        except Exception:
            _hh["img"] = False
            return False
        bx, by, bw, bh = HANDHELD["low"]
        _hh["body"] = tuple(pygame.transform.average_color(im, (330, 40, 300, 80)))[:3]
        panel = im.subsurface((bx, by, bw, bh)).convert_alpha()
        fade = 40                                  # its edges melt into the body's yellow, no seam
        for i in range(fade):
            a = int(255 * i / fade)
            for rr in ((0, i, bw, 1), (0, bh - 1 - i, bw, 1), (i, 0, 1, bh), (bw - 1 - i, 0, 1, bh)):
                sub = panel.subsurface(rr)
                sub.fill((255, 255, 255, a), special_flags=pygame.BLEND_RGBA_MIN)
        _hh["img"] = panel
    return _hh["img"]


def handheld_geom(size=None):
    """Upright with the handheld picture: {"pic": the game's picture, "low": the lower half's rect, "k": its
    scale, "to": picture point -> window point, "surf"}, or None when it is not in use."""
    if eff_mode() != 3:
        return None
    img = _handheld_img()
    if not img:
        return None
    ww, wh = size or _state["window"].get_size()
    key = (ww, wh, _portrait_size)
    if _hh["key"] == key:
        return _hh["geom"]
    bx, by, bw, bh = HANDHELD["low"]
    m = int(ww * 0.05)
    pic = _portrait_slot(ww, wh)
    k = ww / bw
    lh = int(bh * k)
    if pic.bottom + m + lh > wh:                       # a short screen: the lower half smaller
        k = max(0.01, (wh - pic.bottom - m) / bh)
        lh = int(bh * k)
    lw = int(bw * k)
    free = pic.bottom + m
    low = pygame.Rect((ww - lw) // 2, free + max(0, (wh - free - lh) // 2), lw, lh)   # centred under the screen

    def to(x, y):
        return (int(low.x + (x - bx) * k), int(low.y + (y - by) * k))
    _hh["key"], _hh["geom"] = key, {"pic": pic, "low": low, "k": k, "to": to,
                                         "surf": pygame.transform.smoothscale(img, (lw, lh))}
    return _hh["geom"]


def _pic_fit(shape, size=None):
    g = handheld_geom(size)
    r = g["pic"] if g else _portrait_slot(*(size or _state["window"].get_size()))
    k = _fit_scale(min(r.w / shape[0], r.h / shape[1]))
    w, h = int(shape[0] * k), int(shape[1] * k)
    return pygame.Rect(r.x + (r.w - w) // 2, r.y + (r.h - h) // 2, w, h)


def upright_lip(ww):
    """How far the shell's bezel reaches under the game's picture (window pixels), for controls.layout."""
    m = max(8, int(ww * 0.04))
    return int(m * 2.6) + max(2, m // 3) + m // 2


def _shell(size, pic):
    """Upright: the window as the body of a handheld (user, 2026-12-16: "a nice background", then red): a red
    shell with a soft sheen and dots, a dark rounded bezel round the screen with a power light and the game's
    name on its lip, and speaker slots in the bottom corner. The touch buttons are drawn over it."""
    key = (tuple(size), tuple(pic))
    if _shell_cache["key"] == key:
        return _shell_cache["surf"]
    ww, wh = size
    s = pygame.Surface(size).convert()
    top, bot = (204, 42, 52), (124, 18, 30)
    for y in range(wh):
        t = y / max(1, wh - 1)
        pygame.draw.line(s, tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)), (0, y), (ww, y))
    dot = max(2, ww // 180)
    step = dot * 6
    for y in range(0, wh, step):
        for x in range((y // step) % 2 * step // 2, ww, step):
            s.fill((220, 64, 72) if y < wh // 2 else (142, 26, 38), (x, y, dot, dot))
    m = max(8, int(ww * 0.04))
    bez = pygame.Rect(pic.x - m, pic.y - m, pic.w + 2 * m, pic.h + m + int(m * 2.6))
    rad = max(6, m)
    pygame.draw.rect(s, (24, 22, 40), bez.move(0, max(2, m // 3)), border_radius=rad)      # shadow
    pygame.draw.rect(s, (46, 44, 70), bez, border_radius=rad)
    pygame.draw.rect(s, (20, 18, 32), pic.inflate(max(2, m // 4), max(2, m // 4)))
    led = (max(bez.x + int(m * 1.4), int(m * 1.4)), pic.bottom + int(m * 1.3))
    pygame.draw.circle(s, (60, 10, 16), led, max(3, m // 3))
    pygame.draw.circle(s, (255, 90, 90), led, max(2, m // 4))
    try:
        import tcg_ui as U
        f = pygame.font.Font(U.FONT_PATH, max(12, int(m * 1.1)))
        img = f.render("POKEMON TCG  GB3", False, (236, 196, 200))
        s.blit(img, img.get_rect(midleft=(led[0] + m, led[1])))
    except Exception:
        pass
    # speaker slots, bottom right, slanted
    if wh < ww * 1.9:                     # not a tall phone: no room for the speaker beside the buttons
        _shell_cache["key"], _shell_cache["surf"] = key, s
        return s
    sw, sl = max(3, ww // 90), int(ww * 0.12)
    bx, by = int(ww * 0.84), int(wh * 0.955)
    for i in range(6):
        x = bx - i * sw * 3
        pygame.draw.line(s, (84, 10, 20), (x, by), (x + sl // 2, by - sl), sw)
    _shell_cache["key"], _shell_cache["surf"] = key, s
    return s


def _draw_upright(win, pic):
    g = handheld_geom(win.get_size())
    if not g:
        win.blit(_shell(win.get_size(), portrait_slot(win.get_size())), (0, 0))
        return
    ww, wh = win.get_size()
    body = _hh["body"]
    win.fill(body)                                         # the whole phone is the handheld's yellow body
    low = g["low"]
    if low.x > 0:
        win.fill((26, 24, 38), (0, low.y, low.x, low.h))
        win.fill((26, 24, 38), (low.right, low.y, ww - low.right, low.h))
    win.blit(g["surf"], low)
    edge = max(2, int(6 * g["k"]))                 # the body's dark edge, down both sides
    win.fill((24, 19, 36), (0, 0, edge, wh))
    win.fill((24, 19, 36), (ww - edge, 0, edge, wh))
    bez = g["pic"].inflate(int(ww * 0.05), int(ww * 0.05))
    pygame.draw.rect(win, (40, 40, 52), bez, border_radius=max(6, ww // 40))   # the screen's dark bezel
    pygame.draw.rect(win, (0, 0, 0), g["pic"])


_ROT = {"angle": 0}


def _rotation(real):
    """Keep the selected page orientation even if Android ignores its Activity lock."""
    a = 0
    if real is not None and ANDROID and not WEB:
        rw, rh = real.get_size()
        if VIEW == 1 and rw > rh:
            a = 90
        elif VIEW == 0 and rh > rw:
            a = -90
    _ROT["angle"] = a
    return a


def _sync_android_page(real):
    """Make the presentation surface and input layout agree before handling a tap."""
    if real is None or not ANDROID or WEB:
        return
    rot = _rotation(real)
    rw, rh = real.get_size()
    old = _state["window"]
    if rot:
        if old is None or old is real or old.get_size() != (rh, rw):
            _state["window"] = pygame.Surface((rh, rw)).convert()
        elif _state.get("laid_for") == (rh, rw):
            return
    elif old is real and _state.get("laid_for") == (rw, rh):
        return
    else:
        _state["window"] = real
    _layout()
    try:
        import controls
        controls._s["layout_for"] = None
    except ImportError:
        pass


# Sample actual presented frames, including Android's frame pacing, not simulation ticks.
_fps = {"on": False, "start": None, "frames": 0, "text": None, "key": None, "font": None, "font_size": None, "rate": None}


def set_fps_counter(enabled):
    enabled = bool(enabled)
    if enabled != _fps["on"]:
        _fps.update(on=enabled, start=None, frames=0, rate=None, key=None, text=None)


def _fps_overlay(surface):
    if not _fps["on"] or surface is None:
        return
    now = perf_counter()
    start = _fps["start"]
    if start is None or now - start > 1.5:
        _fps.update(start=now, frames=0, rate=None)
    else:
        _fps["frames"] += 1
        if now - start >= 0.5:
            _fps["rate"] = round(_fps["frames"] / (now - start))
            _fps.update(start=now, frames=0)
    size = max(15, min(38, round(min(surface.get_size()) / 27)))
    key = (size, _fps["rate"])
    if _fps["key"] != key:
        if _fps["font_size"] != size:
            if not pygame.font.get_init():
                pygame.font.init()
            _fps["font"] = pygame.font.Font(None, size)
            _fps["font_size"] = size
        label = "FPS %d" % _fps["rate"] if _fps["rate"] is not None else "FPS ..."
        _fps.update(text=_fps["font"].render(label, True, (252, 246, 220)), key=key)
    text = _fps["text"]
    pad = max(3, size // 5)
    if ANDROID:
        # Use physical window coordinates, after any software rotation. Top
        # center and a vertical inset avoid both corner masks and punch holes.
        w, h = surface.get_size()
        rect = text.get_rect(midtop=(w // 2, max(3 * pad, round(min(w, h) * 0.065))))
    else:
        rect = text.get_rect(topright=(surface.get_width() - 2 * pad, 2 * pad))
    pygame.draw.rect(surface, (20, 17, 31), rect.inflate(2 * pad, pad), border_radius=pad)
    surface.blit(text, rect)


def _flip():
    _state["hd"] = []                  # HD cards are asked for frame by frame
    if _ROT["angle"]:
        real = pygame.display.get_surface()
        real.blit(pygame.transform.rotate(_state["window"], _ROT["angle"]), (0, 0))
    if _fps["on"]:
        _fps_overlay(pygame.display.get_surface())
    pygame.display.flip()


def unrotate(events):
    """Touches and clicks on the real screen, turned into the game's turned page (see _rotation)."""
    if not ANDROID or WEB:
        return events
    real = pygame.display.get_surface()
    if real is None:
        return events
    _sync_android_page(real)
    a = _ROT["angle"]
    if not a:
        return events
    rw, rh = real.get_size()
    out = []
    for e in events:
        t = e.type
        if t in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
            d = dict(e.dict)
            nx, ny = d["x"], d["y"]
            d["x"], d["y"] = (ny, 1 - nx) if a == -90 else (1 - ny, nx)
            if "dx" in d:
                dx, dy = d["dx"], d["dy"]
                d["dx"], d["dy"] = (dy, -dx) if a == -90 else (-dy, dx)
            e = pygame.event.Event(t, d)
        elif t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) and hasattr(e, "pos"):
            d = dict(e.dict)
            x, y = d["pos"]
            d["pos"] = (y, rw - 1 - x) if a == -90 else (rh - 1 - y, x)
            if "rel" in d:
                rx, ry = d["rel"]
                d["rel"] = (ry, -rx) if a == -90 else (-ry, rx)
            e = pygame.event.Event(t, d)
        out.append(e)
    return out


def present(notification=None):
    if WEB:
        if notification:
            notification(_state["surface"], _state["surface"].get_rect())
        if _fps["on"]:
            _fps_overlay(_state["surface"])
        pygame.display.flip()
        return
    real = pygame.display.get_surface()
    if ANDROID and real is not None:
        # turned: Android gives the window a new size, but the surface pygame hands out can stay the old one,
        # and everything drawn on it is lost (a black screen, 2026-12-16). Ask for the window's surface again.
        try:
            ws = tuple(pygame.display.get_window_size())
        except Exception:
            ws = real.get_size()
        if _logical(ws) != real.get_size() and ws[0] > 0 and ws[1] > 0:
            real = _open_android()
            _apply_android_lock()
            _state["laid_for"] = None
    if ANDROID:
        _sync_android_page(real)
    elif real is not None and (real is not _state["window"] or real.get_size() != _state.get("laid_for")):
        _state["window"] = real
        _layout()
    win, surf, r = _state["window"], _state["surface"], _state["rect"]
    c = _state.get("canvas")
    if c is not None:                       # the wide canvas fills the screen
        cr = _state["crect"]
        if eff_mode() == 3:
            _draw_upright(win, cr)
        elif cr.size != win.get_size():
            win.fill((0, 0, 0))
        if cr.size == c.get_size():
            win.blit(c, cr)
        else:
            if _state.get("ccache") is None or _state["ccache"].get_size() != cr.size:
                _state["ccache"] = pygame.Surface(cr.size).convert()
            pygame.transform.scale(c, cr.size, _state["ccache"])
            win.blit(_state["ccache"], cr)
        _draw_hd(win, cr, c, _state.get("ccache") if cr.size != c.get_size() else None)
        _wide["frame"] = None
        if _state["overlay"] is not None:
            _state["overlay"](win, cr)
        if notification:
            notification(win, cr)
        _flip()
        return
    if eff_mode() == 3:                                       # upright: the handheld's body round it
        _draw_upright(win, r)
        _wide["frame"] = None
        _state["wide_shown"] = False
    elif r.topleft != (0, 0) or r.size != win.get_size():      # the border round the picture
        ww, wh = win.get_size()
        f = frame_rect()
        if f.size != (ww, wh):
            win.fill((0, 0, 0))                                # outside the chosen shape: black
        pattern = _border_surface((ww, wh))
        bands = ((f.x, f.y, f.w, r.y - f.y), (f.x, r.bottom, f.w, f.bottom - r.bottom)) if _wide["frame"] is not None else \
            ((f.x, f.y, f.w, r.y - f.y), (f.x, r.bottom, f.w, f.bottom - r.bottom),
             (f.x, r.y, r.x - f.x, r.h), (r.right, r.y, f.right - r.right, r.h))
        for band in bands:
            if band[2] > 0 and band[3] > 0:
                if pattern is not None:
                    win.blit(pattern, band[:2], band)
                else:
                    win.fill(BORDER, band)
        _state["wide_shown"] = _blit_wide(win, r)             # the overworld: more of the map instead
        if f.size != (ww, wh) and f != r:                      # the frame's edge, one Game Boy pixel
            k = max(1, round(r.w / W * 4))
            pygame.draw.rect(win, FRAME_EDGE, f.inflate(2 * k, 2 * k), k)
    else:
        _wide["frame"] = None
        _state["wide_shown"] = False
    if r.size == (W, H):
        win.blit(surf, r)
    else:
        if _state["cache"] is None or _state["cache"].get_size() != r.size:
            _state["cache"] = pygame.Surface(r.size).convert()
        pygame.transform.scale(surf, r.size, _state["cache"])
        win.blit(_state["cache"], r)
    _draw_hd(win, r, surf, _state["cache"] if r.size != (W, H) else None)
    if _state["overlay"] is not None:
        _state["overlay"](win, r)
    if notification:
        notification(win, frame_rect() if _state.get("wide_shown") else r)
    _flip()
