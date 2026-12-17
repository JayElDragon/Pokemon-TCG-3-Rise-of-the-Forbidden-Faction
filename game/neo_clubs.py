"""The things in the Neo clubs that aren't duellists (Part B script, section 3).

    Flying     the three wind vanes talk
    Metal      the control desk and the computer go "Beep boop, beep!"
    Colorless  everything is greyscale (overworld.py greys the whole screen in this room), a man at
               the door, and the members shout "!" and come for you when you walk into their sight
    Dark       the dance floor: "Shake your groove thing?" and a little routine to its own music

mapinfo._make_neo_club asks this module for each room's extra objects, step watchers and people.
Cells are the room's 64px cells, as in game/neo_club_cells.py.
"""
import math

import pygame

import audio
import map_helpers
import ui

T = 64


def _cells_rect(cells):
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return pygame.Rect(min(xs) * T, min(ys) * T, (max(xs) - min(xs) + 1) * T, (max(ys) - min(ys) + 1) * T)


def _say(inner_context, lines, name=None, face=None):
    kw = {"name_text": name} if name else {}
    if face is not None:
        kw["profile_image"] = face
    for line in lines:
        map_helpers.queue_text(inner_context, line, kw)
    inner_context.event_manager.add_event(inner_context.map_input_lock.unlock)
    inner_context.map_input_lock.lock()


# ---------------------------------------------------------------- things to read
def _thing(name, cells, lines):
    rect = _cells_rect(cells)

    def __init__(self):
        self.rect = rect.copy()

    def interact_object(self, inner_context):
        # map_managers asks rect.contains(the cell in front of the player): one rect per cell
        _say(inner_context, lines)

    return type(name, (), {"__init__": __init__, "interact_object": interact_object})


VANE_LINES = ["The wind is blowing in this direction.", "Wait, you're indoors.",
              "The AC is blowing in this direction."]
BEEP = ["Beep boop, beep!"]

OBJECTS = {
    # each vane is a pole one cell wide; the player can read it from any of its cells
    "Flying": [_thing("WindVane%d" % i, [c], VANE_LINES)
               for i, c in enumerate([(4, 4), (4, 5), (4, 6), (10, 6), (10, 7), (10, 8), (2, 11), (2, 12)])],
    # the machine along the top wall, and the computer desk bottom right
    "Metal": [_thing("ControlPanel%d" % i, [c], BEEP)
              for i, c in enumerate([(x, 4) for x in range(4, 10)] + [(10, 12), (11, 12), (10, 13), (11, 13)])],
}


def objects(kind):
    return list(OBJECTS.get(kind, []))


# ---------------------------------------------------------------- people
def doorman(npc, inner_context):
    map_helpers.dialogue_facing(inner_context.player_character, npc)
    _say(inner_context, ["Yo! Champ in the making! This is the Colorless Club, where Pokemon cards can be of "
                         "any type. But I'm sure you've got this. Fight on!"], npc.name, npc.portrait)


def extra_npcs(kind):
    if kind != "Colorless":
        return []
    import map_npcs
    return [map_npcs.story_npc("Club Guide", 33, None, (5, 15), "right", "neo_clubs.doorman",
                                 portrait_file="neo/clubguide.png")]


# ---------------------------------------------------------------- watchers (step triggers)
class _Watcher:
    """Covers the whole room, so map_managers calls step_on every frame; it acts once each time
    the player settles on a new cell."""
    room = ""

    def __init__(self):
        import neo_club_cells
        info = neo_club_cells.CLUBS[self.room.lower()]
        w, h = info["size"]
        self.rect = pygame.Rect(0, 0, w * T, h * T)
        self.blocked = {tuple(c) for c in info["blocked"]}
        self.last = None

    def step_on(self, inner_context):
        if type(inner_context.map_holder.current_map).__name__ != "Neo%sClub" % self.room:
            return
        pc = inner_context.player_character
        if inner_context.map_input_lock or pc.pixels_remaining or pc.rect.x % T or pc.rect.y % T:
            return
        cell = (pc.rect.x // T, pc.rect.y // T)
        if cell == self.last:
            return
        before, self.last = self.last, cell
        self.arrived(inner_context, cell, before)


# ---- Colorless: the "!" when a member sees you
SIGHT = 4   # cells


class Exclaim:
    """The "!" over a duellist's head, then they walk up to the player."""

    def __init__(self, inner_context, npc, steps, toward):
        self.ic = inner_context
        self.npc = npc
        self.steps = steps
        self.toward = toward
        self.t = 0
        self.walked = 0

    def active(self):
        return self.t >= 0

    def render(self, event_list):
        ic = self.ic
        cam = ic.camera
        sp = self.npc.sprite
        if self.t < 40:
            x = sp.rect.x + cam.x_offset + cam.x_offset_offset + 16
            y = sp.rect.y + cam.y_offset + cam.y_offset_offset - 52 + (4 if self.t < 4 else 0)
            pygame.draw.rect(ic.screen, (255, 255, 255), (x, y, 32, 44), border_radius=6)
            pygame.draw.rect(ic.screen, (0, 0, 0), (x, y, 32, 44), 4, border_radius=6)
            pygame.draw.rect(ic.screen, (0, 0, 0), (x + 12, y + 8, 8, 18))
            pygame.draw.rect(ic.screen, (0, 0, 0), (x + 12, y + 30, 8, 7))
            self.t += 1
            return
        # walk until the cell next to the player
        if self.walked < self.steps or sp.pixels_remaining:
            if not sp.pixels_remaining:
                self.walked += 1
            sp.cutscene_walk(self.toward)
            sp.move_npc(4)
            return
        sp.manual_direction_change(self.toward)
        sp.map_exit_change_facing()
        self.t = -1


class ColorlessWatcher(_Watcher):
    room = "Colorless"

    def __init__(self):
        super().__init__()
        self.spotted = set()

    def arrived(self, inner_context, cell, before):
        import tcg_decks
        members = set(tcg_decks.NEO_CLUBS["Colorless"][0])
        beaten = inner_context.player_data.beaten
        npcs = inner_context.current_npcs.current_npcs
        taken = {(n.sprite.rect.x // T, n.sprite.rect.y // T) for n in npcs}
        for npc in npcs:
            name = getattr(npc, "name", "")
            if name not in members or name in beaten or name in self.spotted:
                continue
            nx, ny = npc.sprite.rect.x // T, npc.sprite.rect.y // T
            if nx == cell[0]:
                d = cell[1] - ny
                line = [(nx, ny + (1 if d > 0 else -1) * k) for k in range(1, abs(d))]
                toward = "down" if d > 0 else "up"
            elif ny == cell[1]:
                d = cell[0] - nx
                line = [(nx + (1 if d > 0 else -1) * k, ny) for k in range(1, abs(d))]
                toward = "right" if d > 0 else "left"
            else:
                continue
            if not 1 <= abs(d) <= SIGHT or any(c in self.blocked or c in taken for c in line):
                continue
            self.spotted.add(name)
            self.challenge(inner_context, npc, abs(d) - 1, toward)
            return

    def challenge(self, inner_context, npc, steps, toward):
        pc = inner_context.player_character
        back = {"up": "down", "down": "up", "left": "right", "right": "left"}[toward]
        pc.facing_direction = back          # dialogue_duel turns the duellist to face the player
        pc.map_exit_change_facing()
        audio.sfx("open")
        ex = Exclaim(inner_context, npc, steps, toward)
        em = inner_context.event_manager
        em.add_event(ex.render, [inner_context.event_list], persistent_condition=ex.active)
        em.add_event(npc.interact_object, [inner_context])
        inner_context.map_input_lock.lock()     # dialogue_duel unlocks when it's over


# ---- Dark: the dance floor
FLOOR = pygame.Rect(4, 8, 7, 5)          # cells (tools/neo_club_maps.py "dance")
CENTRE = (7, 10)
DANCE_TRACK = None                       # audio.wanted_track plays this while it is set


def _walk(dx, dy):
    return [("walk", dx, dy)]


ROUTINE = (
    [("spin", 2)]
    + _walk(0, -1) + _walk(1, 0) + _walk(1, 0) + _walk(0, 1) + _walk(0, 1)
    + _walk(-1, 0) + _walk(-1, 0) + _walk(-1, 0) + _walk(-1, 0) + _walk(0, -1) + _walk(0, -1)
    + _walk(1, 0) + _walk(1, 0) + _walk(0, 1)
    + [("moon", -1), ("moon", -1), ("moon", 1), ("moon", 1)]
    + [("hop", -1), ("hop", 1), ("hop", 1), ("hop", -1)]
    + [("spin", 3), ("pose",)]
)


class Dance:
    """Moves the player through the routine, one frame at a time (an event in the queue)."""
    SPEED = 4

    def __init__(self, inner_context):
        self.ic = inner_context
        pc = inner_context.player_character
        sx, sy = pc.rect.x // T, pc.rect.y // T
        path = []
        for _ in range(abs(CENTRE[0] - sx)):
            path += _walk(1 if CENTRE[0] > sx else -1, 0)
        for _ in range(abs(CENTRE[1] - sy)):
            path += _walk(0, 1 if CENTRE[1] > sy else -1)
        self.moves = path + [("music",)] + list(ROUTINE) + [("end",)]
        self.i = 0
        self.t = 0

    def active(self):
        return self.i < len(self.moves)

    def face(self, d, walking=False):
        pc = self.ic.player_character
        pc.facing_direction = d
        frames = {"down": (pc.facing_down, pc.walking_down_1), "up": (pc.facing_up, pc.walking_up_1),
                  "left": (pc.facing_left, pc.walking_left), "right": (pc.facing_right, pc.walking_right)}
        pc.image = frames[d][1 if walking else 0]

    def render(self, event_list):
        global DANCE_TRACK
        if not self.active():
            return
        pc = self.ic.player_character
        m = self.moves[self.i]
        kind = m[0]
        done = False
        if kind == "music":
            DANCE_TRACK = "dance_dark"
            done = True
        elif kind == "end":
            DANCE_TRACK = None
            self.face("down")
            done = True
        elif kind == "spin":
            order = ["down", "left", "up", "right"]
            self.face(order[(self.t // 6) % 4])
            done = self.t + 1 >= 24 * m[1]
        elif kind == "pose":
            self.face("down", walking=(self.t // 10) % 2 == 0)
            done = self.t + 1 >= 40
        elif kind in ("walk", "moon", "hop"):
            if kind == "walk":
                dx, dy = m[1], m[2]
                d = {(1, 0): "right", (-1, 0): "left", (0, 1): "down", (0, -1): "up"}[(dx, dy)]
            else:
                dx, dy = m[1], 0
                # the moonwalk faces away from where it goes; a hop faces the way it jumps
                d = ("left" if dx > 0 else "right") if kind == "moon" else ("right" if dx > 0 else "left")
            step = (self.t + 1) * self.SPEED
            if self.t == 0:
                self._x0, self._y0 = pc.rect.x, pc.rect.y
            pc.rect.x = self._x0 + dx * min(step, T)
            pc.rect.y = self._y0 + dy * min(step, T)
            if kind == "hop":
                pc.rect.y -= int(28 * math.sin(math.pi * min(step, T) / T))
            self.face(d, walking=(step // 16) % 2 == 1)
            done = step >= T
            if done:
                pc.rect.x, pc.rect.y = self._x0 + dx * T, self._y0 + dy * T
                self.face(d)
        if done:
            self.i += 1
            self.t = 0
        else:
            self.t += 1


class DarkWatcher(_Watcher):
    room = "Dark"

    def arrived(self, inner_context, cell, before):
        if not FLOOR.collidepoint(cell) or before is None or FLOOR.collidepoint(before):
            return
        from gauntlet import Gauntlet
        g = Gauntlet(inner_context)

        def answer(gt, yes):
            if yes:
                gt.insert([("overlay", lambda: Dance(inner_context))])

        g.steps.append(("choice", "Shake your groove thing?", [("Yes", True), ("No", False)], answer))
        g.start()


WATCHERS = {"Colorless": [ColorlessWatcher], "Dark": [DarkWatcher]}


def watchers(kind):
    return list(WATCHERS.get(kind, []))


# ---------------------------------------------------------------- greyscale
def greyscale_room(map_obj):
    return type(map_obj).__name__ == "NeoColorlessClub"


def grey_screen(screen):
    import numpy as np
    arr = pygame.surfarray.pixels3d(screen)
    g = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114).astype(np.uint8)
    arr[:, :, 0] = g
    arr[:, :, 1] = g
    arr[:, :, 2] = g
    del arr
