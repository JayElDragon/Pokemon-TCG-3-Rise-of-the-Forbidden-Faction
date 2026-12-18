"""Moving on the island maps the way the original game does: the player stands on a place, a
direction sends them along the road to the next place in that direction, and A goes in.
There is no free walking on TCG Island or Neo Continent.

Each map says, for every place (its entrance class's name), where each direction leads. The cells
a road goes through are worked out once from the map's walls: the shortest way round the sea that
doesn't cross another place.
"""
import collections

import characters
import key_mappings

def _tcg(name):
    return name + "OverworldEntrance"


def _neo(name):
    return "Neo" + name + "Entrance"


def _buttons(full, table):
    return {full(p): {d: full(q) for d, q in dirs.items()} for p, dirs in table.items()}


# for every place: which direction leads where, as on the original map screen
ROADS = {
    "TcgIsland": _buttons(_tcg, {
        "FireClub":        {"left": "ChallengeHall", "down": "ScienceClub"},
        "IshiharasHouse":  {"right": "ChallengeHall", "down": "RockClub"},
        "ChallengeHall":   {"left": "IshiharasHouse", "right": "FireClub", "down": "PokemonDome"},
        "ScienceClub":     {"left": "FireClub", "up": "FireClub", "down": "GrassClub"},
        "PsychicClub":     {"up": "ChallengeHall", "left": "PokemonDome", "right": "GrassClub", "down": "WaterClub"},
        "RockClub":        {"up": "IshiharasHouse", "right": "PokemonDome", "down": "LightningClub"},
        "PokemonDome":     {"up": "ChallengeHall", "left": "LightningClub", "right": "PsychicClub", "down": "Airport"},
        "GrassClub":       {"up": "ScienceClub", "left": "PsychicClub", "down": "WaterClub"},
        "LightningClub":   {"up": "RockClub", "left": "MasonsLab", "right": "PokemonDome", "down": "FightingClub"},
        "WaterClub":       {"up": "GrassClub", "left": "Airport", "down": "Airport"},
        "MasonsLab":       {"up": "LightningClub", "right": "FightingClub"},
        "FightingClub":    {"up": "LightningClub", "left": "MasonsLab", "right": "Airport"},
        "Airport":         {"up": "PokemonDome", "left": "FightingClub", "right": "WaterClub"},
    }),
    "NeoContinent": _buttons(_neo, {
        "FlyingClub":      {"left": "Airport", "right": "TradingPost", "down": "Stadium"},
        "TradingPost":     {"left": "FlyingClub", "right": "BugClub", "down": "Stadium"},
        "BugClub":         {"left": "TradingPost", "right": "IceClub", "down": "ColorlessClub"},
        "Airport":         {"up": "FlyingClub", "right": "Stadium", "down": "MetalClub"},
        "IceClub":         {"left": "BugClub", "down": "LakesideHall"},
        "Stadium":         {"up": "FlyingClub", "left": "Airport", "right": "ColorlessClub", "down": "GhostClub"},
        "MetalClub":       {"up": "Airport", "right": "GhostClub", "down": "GullPier"},
        "ColorlessClub":   {"up": "BugClub", "left": "Stadium", "down": "GroundClub"},
        "LakesideHall":    {"up": "IceClub", "down": "FFBase"},
        "GhostClub":       {"up": "Stadium", "left": "MetalClub", "right": "GroundClub", "down": "Imakooky"},
        "GroundClub":      {"up": "ColorlessClub", "left": "GhostClub", "down": "OldTemple"},
        "Imakooky":        {"up": "GhostClub", "left": "GullPier", "right": "OldTemple"},
        "FFBase":          {"up": "LakesideHall", "left": "DarkClub", "down": "DarkClub"},
        "GullPier":        {"up": "MetalClub", "right": "Imakooky"},
        "OldTemple":       {"up": "GroundClub", "left": "Imakooky", "right": "DarkClub"},
        "DarkClub":        {"up": "FFBase", "right": "FFBase", "left": "OldTemple"},
    }),
}

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
_CACHE = {}


def _name(trigger):
    return getattr(trigger, "place_id", None) or trigger.__name__


class Graph:
    def __init__(self, room):
        m = room()
        w, h = m.bg_image.get_width() // 64, m.bg_image.get_height() // 64
        walls = {(x // 64, y // 64) for r in m.obstacles
                 for x in range(r.x, r.right, 64) for y in range(r.y, r.bottom, 64)}
        self.places = {}            # name -> cell
        self.auto_doors = {}
        for t in m.step_triggers:
            door = t()
            r = door.rect
            cell = (r.x // 64, r.y // 64)
            self.places[_name(t)] = cell
            if getattr(door, "enter_on_road_arrival", False):
                self.auto_doors[cell] = t
        self.at = {c: n for n, c in self.places.items()}
        self.roads = {}                 # (place, direction) -> (other, [cells after the start])
        routes = {}
        for a, dirs in ROADS[room.__name__].items():
            for d, b in dirs.items():
                if (a, b) not in routes:
                    routes[(a, b)] = self._route(self.places[a], self.places[b], walls, w, h)
                self.roads[(a, d)] = (b, routes[(a, b)])

    def _route(self, start, goal, walls, w, h):
        prev = {start: None}
        todo = collections.deque([start])
        while todo:
            c = todo.popleft()
            if c == goal:
                break
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not (0 <= n[0] < w and 0 <= n[1] < h) or n in walls:
                    continue
                if n in self.at and n != goal:
                    continue                      # a road never runs through another place
                prev[n] = c
                todo.append(n)
        if goal not in prev:
            raise ValueError("no road from %s to %s" % (start, goal))
        cells = []
        c = goal
        while c != start:
            cells.append(c)
            c = prev[c]
        return list(reversed(cells))

    def next_place(self, name, direction):
        return self.roads.get((name, direction))


ROAD_SPEED = characters.WALK_SPEED  # one native GBC pixel each movement tick


def graph(room):
    if room not in _CACHE:
        _CACHE[room] = Graph(room)
    return _CACHE[room]


def handles(inner_context):
    return type(inner_context.map_holder.current_map).__name__ in ROADS


def _cell(pc):
    return (round(pc.rect.x / 64), round(pc.rect.y / 64))


def draw_player(surface, ox, oy, inner_context, player_offset=(0, 0)):
    pc = inner_context.player_character
    room = inner_context.map_holder.current_map
    vx, vy = player_offset
    ox += vx
    oy += vy
    for (x, y), (dx, dy) in getattr(room, "road_draw_offsets", {}).items():
        # Ease the visual shift over the last tile, and reverse it on departure.
        distance = abs(pc.rect.x + vx - x * 64) + abs(pc.rect.y + vy - y * 64)
        if distance < 64:
            ox += round(dx * (64 - distance) / 64)
            oy += round(dy * (64 - distance) / 64)
    pc.draw(surface, ox, oy, inner_context)


def _command(pc, direction):
    pc.up_command = direction == "up"
    pc.down_command = direction == "down"
    pc.left_command = direction == "left"
    pc.right_command = direction == "right"


def update(inner_context, keys):
    """Replaces free walking on the island maps."""
    pc = inner_context.player_character
    g = graph(type(inner_context.map_holder.current_map))
    if pc.pixels_remaining > 0:
        pc.move_character(True)
        return
    here = _cell(pc)
    road = getattr(inner_context, "road", None)
    if road:
        nxt = road.pop(0)
        step = (nxt[0] - here[0], nxt[1] - here[1])
        direction = next((d for d, v in DIRS.items() if v == step), None)
        if direction is None:                      # moved by something else: start again
            inner_context.road = None
            return
        _command(pc, direction)
        pc.move = ROAD_SPEED
        pc.fast_walking = False
        pc.move_character(True)
        return
    inner_context.road = None
    pc.move = characters.WALK_SPEED
    # An exhausted road means the player just walked onto the tile. Standing
    # here after leaving the room or loading a save must not reopen the door.
    door = g.auto_doors.get(here) if road == [] else None
    if door:
        _command(pc, None)
        door().interact_self(inner_context)
        return
    if here not in g.at:
        # off the roads (an old save, a cutscene): back to the nearest place
        cell = min(g.places.values(), key=lambda c: (c[0] - here[0]) ** 2 + (c[1] - here[1]) ** 2)
        pc.rect.x, pc.rect.y = cell[0] * characters.TILE_SIZE, cell[1] * characters.TILE_SIZE
        return
    for direction in DIRS:
        if key_mappings.held(keys, direction):
            found = g.next_place(g.at[here], direction)
            if found:
                inner_context.road = list(found[1])
                return update(inner_context, keys)
            _command(pc, direction)                # nowhere to go that way: just turn
            pc.change_facing()
            break
    _command(pc, None)
