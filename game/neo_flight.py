"""The flight to Neo Continent, the Neo Airport and the jittering stranger (Part B, sections 1, 2, 4).

Boarding: Nadia at TCG Island Airport, or the plane gate there, once neo_open(). The first flight is
the nightmare:
    PlaneCabinNight   dark, no music, soft white noise. The window, the door (left end) and the
                      cockpit (right end) each have lines that play once. With the door and the
                      cockpit both seen, every step makes the noise louder and the screen darker;
                      after 6 steps or 4 seconds a glitch flash (mirrored stripes), then black.
    PlaneCabinDay     daylight, Dr. Mason in the next seat wakes the player and walks off. The
                      window shows the landing strip; the door leads to the Neo Airport, where the
                      player thinks about "Grass Land" the first time.
Later flights fade straight to the other airport.

Neo Airport (the author's mirrored airport): the greeter (blocks the exit once and gives 20 Metal and
20 Darkness Energy), the Stadium fan, the traveller, Pilot Nadia (next goal, flight back), the statue.

The stranger: after the second Neo medal, for the next three map changes, an original figure stands
at one spot of the screen and shifts by one pixel every frame. Nobody mentions it.

Flags: nightmare_done, neo_arrived, greeter_gift, stranger (map changes counted, 1-3 visible).
Pictures: tools/plane_cabin_map.py; the stranger: tools/stranger_sprite.py.
"""
import os
import random

import numpy as np
import pygame

import characters
import map_helpers
import mapinfo
import tcg_decks
from gauntlet import Gauntlet

T = 64
SEAT = (5, 3)                 # the player's seat; Dr. Mason sits at 6, 3
MASON_SEAT = (6, 3)
CABIN = [
    "#############",
    "#############",
    "#############",
    "#.###.#####.#",
    "#...........#",
    "#.#########.#",
    "#...........#",
    "#############",
    "#############",
]
NEO_GATE_ARRIVE = (1, 6)      # Neo Airport, by the gate
TCG_GATE_ARRIVE = (10, 6)     # TCG Island Airport, by the gate
DREAD_STEPS, DREAD_FRAMES = 6, 240     # 6 steps or 4 seconds at 60 frames a second


def neo_open(ic):
    return mapinfo.neo_open(ic)


# ---------------------------------------------------------------- small overlays
class Fade:
    """Black fading in (to black) or out (from black) over a few frames."""
    def __init__(self, screen, to_black, frames=24):
        self.screen, self.to_black, self.frames, self.n = screen, to_black, frames, 0

    def active(self):
        return self.n <= self.frames

    def render(self, event_list):
        k = self.n / self.frames
        a = int(255 * (k if self.to_black else 1 - k))
        import map_fx
        map_fx.veil(self.screen, (0, 0, 0), a)
        self.n += 1


class Wait:
    def __init__(self, frames, screen=None, black=False):
        self.frames, self.screen, self.black = frames, screen, black

    def active(self):
        return self.frames > 0

    def render(self, event_list):
        if self.black:
            import map_fx
            map_fx.veil(self.screen, (0, 0, 0), 255)
        self.frames -= 1


class WalkOff:
    """Walk an NPC along a path of directions, a tile at a time, then take it off the map."""
    STEP = 4

    def __init__(self, ic, npc, path):
        self.ic, self.npc, self.path, self.left, self.frame = ic, npc, list(path), 0, 0

    def active(self):
        return bool(self.path) or self.left > 0

    def render(self, event_list):
        s = self.npc.sprite
        if self.left <= 0:
            if not self.path:
                return
            self.dir = self.path.pop(0)
            self.left = T
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[self.dir]
        s.rect.x += dx * self.STEP
        s.rect.y += dy * self.STEP
        self.left -= self.STEP
        self.frame += 1
        stand = getattr(s, "facing_" + self.dir)
        walk = getattr(s, "walking_" + self.dir, None) or getattr(s, "walking_%s_1" % self.dir, stand)
        s.image = walk if (self.frame // 4) % 2 else stand
        s.pixels_remaining = 0
        if not self.active():
            npcs = self.ic.current_npcs.current_npcs
            if self.npc in npcs:
                npcs.remove(self.npc)
            import audio
            audio.sfx("door")


# ---------------------------------------------------------------- white noise
_noise = {"sound": None, "channel": None}


def _noise_sound():
    if _noise["sound"] is None:
        freq, _fmt, chans = pygame.mixer.get_init()
        n = freq * 2
        # the Game Boy's noise channel: a 15-bit LFSR, held a few samples, then softened
        lfsr, out = 0x7FFF, np.empty(n // 4, dtype=np.float32)
        for i in range(out.size):
            bit = (lfsr ^ (lfsr >> 1)) & 1
            lfsr = (lfsr >> 1) | (bit << 14)
            out[i] = 1.0 if lfsr & 1 else -1.0
        wave = np.repeat(out, 4)[:n]
        wave = np.convolve(wave, np.ones(24) / 24, mode="same")      # soft, not hissy
        wave = (wave * 0.5 * 32767).astype(np.int16)
        _noise["sound"] = pygame.sndarray.make_sound(np.repeat(wave[:, None], chans, axis=1).copy())
    return _noise["sound"]


def noise(volume):
    """Start, change or stop (volume None) the cabin's white noise."""
    import audio
    try:
        if volume is None or audio._state.get("muted") or not audio._ready():
            if _noise["channel"] is not None:
                _noise["channel"].stop()
            _noise["channel"] = None
            return
        if _noise["channel"] is None or not _noise["channel"].get_busy():
            _noise["channel"] = _noise_sound().play(loops=-1)
        if _noise["channel"] is not None:
            _noise["channel"].set_volume(max(0.0, min(1.0, volume)) * audio.VOLUME)
    except Exception as e:
        print("noise:", e)


# ---------------------------------------------------------------- boarding
def boarding(ic, name="Nadia", face=None):
    g = Gauntlet(ic)
    g.steps.append(g.say("Non-stop flight to Neo Continent, now boarding!", name, face))

    def answer(gt, yes):
        if yes:
            gt.insert([gt.say("Now boarding for Neo Continent!", name, face)] + fly_to_neo(ic))

    g.steps.append(("choice", "Board the plane?", [("Yes", True), ("No", False)], answer))
    g.start()


def fly_to_neo(ic):
    """The steps of the flight out: the nightmare the first time, a plain landing after."""
    pd = ic.player_data
    out = [("overlay", lambda: Fade(ic.screen, True))]
    if not pd.event_flags.get("nightmare_done"):
        def board(gt):
            STATE.clear()
            STATE.update(seen=set(), dread=None, steps=0, last=None, glitch=0)
            _place(ic, PlaneCabinNight, SEAT, "down")
            noise(0.15)
        out += [("call", board), ("overlay", lambda: Wait(30, ic.screen, black=True)),
                ("overlay", lambda: Fade(ic.screen, False, 40)),
                ("say", "...", {}),
                ("say", "You wake up in your seat. The cabin is dark, and every other seat is empty.", {})]
    else:
        out += [("call", lambda gt: _place(ic, mapinfo.AirportNeo, NEO_GATE_ARRIVE, "right")),
                ("overlay", lambda: Fade(ic.screen, False))]
    return out


def fly_home(ic, name=None, face=None):
    g = Gauntlet(ic)

    def answer(gt, yes):
        if yes:
            gt.insert([("overlay", lambda: Fade(ic.screen, True)),
                       ("call", lambda g2: _place(ic, mapinfo.AirportTcg, TCG_GATE_ARRIVE, "left")),
                       ("overlay", lambda: Fade(ic.screen, False))])

    g.steps.append(("choice", "Fly back to TCG Island?", [("Yes", True), ("No", False)], answer))
    g.start()


def _place(ic, room, cell, facing):
    pc = ic.player_character
    pc.rect.x, pc.rect.y = cell[0] * T, cell[1] * T
    pc.facing_direction = facing
    pc.map_exit_change_facing()
    map_helpers.reload_map(ic, room, transition=False)  # the flight already performs its own fade


# ---------------------------------------------------------------- the cabin at night
STATE = {}


def _cabin(picture):
    img = pygame.image.load(os.path.join("assets", "maps", picture))
    img = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
    blocked = [pygame.Rect(x * T, y * T, T, T) for y, row in enumerate(CABIN) for x, c in enumerate(row) if c == "#"]
    return img, blocked


def _once(ic, key, lines):
    if key in STATE.get("seen", set()):
        return
    STATE["seen"].add(key)
    g = Gauntlet(ic)
    for line in lines:
        g.steps.append(g.say(line))
    g.start()


class CabinWindow:
    def __init__(self):
        self.rect = pygame.Rect(2 * T, 1 * T, 9 * T, 2 * T)

    def interact_object(self, ic):
        if isinstance(ic.map_holder.current_map, PlaneCabinDay):
            g = Gauntlet(ic)
            g.steps.append(g.say("The sun shines brightly on the landing strip."))
            g.start()
            return
        _once(ic, "window", ["An endless void. There is nothing beyond this window.",
                             "You feel the urge to open it and step outside."])


class CabinDoor:
    def __init__(self):
        self.rect = pygame.Rect(1 * T, 1 * T, T, 2 * T)

    def interact_object(self, ic):
        if isinstance(ic.map_holder.current_map, PlaneCabinDay):
            leave_plane(ic)
            return
        _once(ic, "door", ["As you reach for the door, you are filled with a nameless dread. "
                           "You decide to look elsewhere."])


class CabinCockpit:
    def __init__(self):
        self.rect = pygame.Rect(11 * T, 1 * T, T, 2 * T)

    def interact_object(self, ic):
        if isinstance(ic.map_holder.current_map, PlaneCabinDay):
            return
        _once(ic, "cockpit", ["There is nobody here. No pilot, no co-pilot. Nobody.",
                              "You realize, with startling clarity, that the plane is going to crash."])


class PlaneCabinNight:
    def __init__(self):
        self.bg_image, self.obstacles = _cabin("plane cabin night.png")
        self.interact_object_triggers = [CabinWindow, CabinDoor, CabinCockpit]
        self.step_triggers = []
        self.npcs = []


class CabinMason:
    def __init__(self):
        self.loaded_sprites = characters.load_sprites_from_sheet(characters.spritesheet_gb3, 0)
        self.sprite = characters.NPC(MASON_SEAT[0] * T, MASON_SEAT[1] * T, self.loaded_sprites, "left")
        self.rect = self.sprite.rect
        self.portrait = characters.load_portrait_from_sheet(characters.portrait_sheet_GB2, 2, 0)

    def interact_object(self, ic):
        g = Gauntlet(ic)
        g.steps.append(g.say("Come on, we just landed.", "Dr. Mason", self.portrait))
        g.start(self)


class PlaneCabinDay:
    def __init__(self):
        self.bg_image, self.obstacles = _cabin("plane cabin.png")
        self.interact_object_triggers = [CabinWindow, CabinDoor, CabinCockpit]
        self.step_triggers = []
        self.npcs = [] if (PD and PD.event_flags.get("nightmare_done")) else [CabinMason]


PD = None    # the player data, set by overworld.Context (like ff_base.PD)


def _dread_level(ic):
    """0 to 1: how far the dark has closed in."""
    pc = ic.player_character
    cell = (pc.rect.x // T, pc.rect.y // T)
    if STATE["dread"] is None:
        if {"door", "cockpit"} <= STATE["seen"] and not ic.map_input_lock:
            STATE["dread"], STATE["last"], STATE["steps"] = 0, cell, 0
        return 0.0
    STATE["dread"] += 1
    if cell != STATE["last"] and not pc.pixels_remaining:
        STATE["steps"] += 1
        STATE["last"] = cell
    return min(1.0, max(STATE["steps"] / DREAD_STEPS, STATE["dread"] / DREAD_FRAMES))


def glitch(screen):
    """A split second of mirrored vertical stripes over everything."""
    w, h = screen.get_size()
    copy = screen.copy()
    stripe = 32
    for i, x in enumerate(range(0, w, stripe)):
        part = copy.subsurface(pygame.Rect(x, 0, min(stripe, w - x), h))
        part = pygame.transform.flip(part, True, i % 2 == 1)
        screen.blit(part, (w - x - part.get_width(), 0))


def _night_frame(ctx):
    import map_fx
    ic = ctx.inner_context
    if not STATE:
        STATE.update(seen=set(), dread=None, steps=0, last=None, glitch=0)
    if STATE["glitch"]:
        STATE["glitch"] += 1
        if STATE["glitch"] <= 8:
            map_fx.apply(ctx.screen, glitch)
        else:
            map_fx.veil(ctx.screen, (0, 0, 0), 255)
        if STATE["glitch"] == 9:
            wake_up(ic)
        return
    level = _dread_level(ic)
    if level:
        map_fx.veil(ctx.screen, (0, 0, 0), int(235 * level))
        noise(0.15 + 0.85 * level)
        if level >= 1.0:
            ic.map_input_lock.lock()
            STATE["glitch"] = 1


def wake_up(ic):
    pd = ic.player_data
    noise(None)

    def day(gt):
        _place(ic, PlaneCabinDay, SEAT, "down")

    def leave(gt):
        mason = next((n for n in ic.current_npcs.current_npcs if isinstance(n, CabinMason)), None)
        pd.event_flags["nightmare_done"] = True
        if mason:
            gt.insert([("overlay", lambda: WalkOff(ic, mason, ["down", "left", "left", "left", "left", "left", "up"]))])

    face = characters.load_portrait_from_sheet(characters.portrait_sheet_GB2, 2, 0)
    g = Gauntlet(ic)
    g.steps += [("overlay", lambda: Wait(40, ic.screen, black=True)), ("call", day),
                ("overlay", lambda: Fade(ic.screen, False, 40)),
                g.say("Whoa! Easy, there. You were having a bad dream. Come on, we just landed.", "Dr. Mason", face),
                ("call", leave)]
    g.start()


def leave_plane(ic):
    pd = ic.player_data
    _place(ic, mapinfo.AirportNeo, NEO_GATE_ARRIVE, "right")
    if not pd.event_flags.get("neo_arrived"):
        pd.event_flags["neo_arrived"] = True
        g = Gauntlet(ic)
        g.steps += [g.say("Welcome to Grass Land! Wait, no, this is Neo Continent."),
                    g.say("That was weird. I don't know where that other name came from.")]
        g.start()


# ---------------------------------------------------------------- Neo Airport
def greeter(npc, ic):
    pd = ic.player_data
    g = Gauntlet(ic)
    if pd.event_flags.get("greeter_gift"):
        g.steps.append(g.say("All out. Sorry. :(", npc.name, npc.portrait))
    else:
        pd.event_flags["greeter_gift"] = True
        metal, dark = tcg_decks.BY_NAME["Metal Energy"], tcg_decks.BY_NAME["Darkness Energy"]
        import economy
        n = economy.NEO_ENERGY_GIFT
        pd.add_cards([metal] * n + [dark] * n)
        g.steps += [g.say("Welcome to Neo Continent! Is this your first time here? Then have these "
                          "complimentary energy cards!", npc.name, npc.portrait),
                    g.say("Obtained %d Metal Energy cards!" % n),
                    g.say("Obtained %d Darkness Energy cards!" % n)]
    g.start(npc)


def stadium_fan(npc, ic):
    g = Gauntlet(ic)
    g.steps.append(g.say("Do you know about Stadium cards?", npc.name, npc.portrait))

    def answer(gt, yes):
        if yes:
            gt.insert([gt.say("Nice! Me too!", npc.name, npc.portrait)])
        else:
            gt.insert([gt.say("A Stadium is a Trainer card that stays in play. Only one Stadium can be in play "
                              "at a time, so if somebody plays a new one, the old one is discarded.",
                              npc.name, npc.portrait),
                       gt.say("If you don't like your opponent's Stadium, get rid of it by playing one of your own!",
                              npc.name, npc.portrait)])

    g.steps.append(("choice", "Know about Stadiums?", [("Yes", True), ("No", False)], answer))
    g.start(npc)


def traveller(npc, ic):
    g = Gauntlet(ic)
    g.steps.append(g.say("Dr. Mason? No, I haven't seen him.", npc.name, npc.portrait))
    g.start(npc)


def neo_pilot(npc, ic):
    pd = ic.player_data
    n = len(tcg_decks.neo_medals(pd.beaten))
    g = Gauntlet(ic)
    if n < 8:
        g.steps.append(g.say("Medals: %d of 8. The Forbidden Faction base is in the far southeast. They say the "
                             "door only opens for someone with all eight Neo medals." % n, npc.name, npc.portrait))
    else:
        g.steps.append(g.say("Medals: 8 of 8! The door of the Forbidden Faction base in the far southeast "
                             "should open for you now.", npc.name, npc.portrait))

    def answer(gt, yes):
        if yes:
            gt.insert([("overlay", lambda: Fade(ic.screen, True)),
                       ("call", lambda g2: _place(ic, mapinfo.AirportTcg, TCG_GATE_ARRIVE, "left")),
                       ("overlay", lambda: Fade(ic.screen, False))])

    g.steps.append(("choice", "Fly back to TCG Island?", [("Yes", True), ("No", False)], answer))
    g.start(npc)


def neo_statue(ic):
    g = Gauntlet(ic)
    g.steps.append(g.say("You don't recognize this statue. It's probably some sort of Pokemon, but you can't "
                         "tell what. Probably one of the less popular ones."))
    g.start()


class NeoAirportStatue:
    def __init__(self):
        self.rect = pygame.Rect(8 * T, 1 * T, T, T)

    def interact_object(self, ic):
        neo_statue(ic)


class GreeterBlock(mapinfo.BaseExitClass):
    """The first time, the greeter stops the player at the exit."""
    def __init__(self):
        self.rect = pygame.Rect(5 * T, 11 * T, 2 * T, T)

    def step_on(self, ic):
        if ic.player_data.event_flags.get("greeter_gift"):
            return
        pc = ic.player_character
        pc.rect.y -= T
        pc.facing_direction = "right"
        pc.map_exit_change_facing()
        npc = next((n for n in ic.current_npcs.current_npcs if getattr(n, "name", "") == "Greeter"), None)
        if npc is not None:
            greeter(npc, ic)


# ---------------------------------------------------------------- the jittering stranger
STRANGER_SPOT = (384, 192)        # screen pixels: the same spot on every screen
_stranger = {"img": None}


def on_map_change(ic):
    pd = ic.player_data
    n = pd.event_flags.get("stranger", 0)
    if n < 4 and len(tcg_decks.neo_medals(pd.beaten)) >= 2:
        pd.event_flags["stranger"] = n + 1


def stranger_visible(pd):
    return 1 <= pd.event_flags.get("stranger", 0) <= 3


def _stranger_image():
    if _stranger["img"] is None:
        img = pygame.image.load(os.path.join("assets", "npc sprites", "neo", "stranger.png")).convert_alpha()
        frame = img.subsurface(pygame.Rect(18, 1, 16, 16))      # standing, facing down
        _stranger["img"] = pygame.transform.scale(frame, (64, 64))
    return _stranger["img"]


def draw_world(ctx):
    """Called by the overworld after the map and the characters, before dialogue boxes."""
    current = ctx.map_holder.current_map
    if isinstance(current, PlaneCabinNight):
        _night_frame(ctx)
    pd = ctx.player_data
    if stranger_visible(pd):
        x = STRANGER_SPOT[0] + 4 * random.randint(-1, 1)
        y = STRANGER_SPOT[1] + 4 * random.randint(-1, 1)
        import map_fx
        sprite = _stranger_image()
        map_fx.apply(ctx.screen, lambda target: target.blit(
            sprite, (x + (target.get_width() - ctx.screen.get_width()) // 2, y)))
