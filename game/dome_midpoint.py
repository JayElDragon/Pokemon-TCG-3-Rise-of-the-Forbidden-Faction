"""The midpoint of the story, at the end of the Pokemon Dome (user's choice, 2026-12-09):

- each Grand Master hands the player a black card the first time they lose to them;
- after the new Champion is crowned, Malinda storms the Dome: she stole four Pokemon-ex cards from
  the Challenge Hall and wants the player's four black cards. Duel. Win or lose, she flees to the
  Neo Continent, and the four black cards turn into Pokemon-ex cards;
- the flights to Neo Continent open (mapinfo.neo_open reads the "midpoint" flag).

Flags: black_cards (list of Grand Masters), midpoint, ex_cards (+4 here, +4 from the final
Malinda duel in ff_base.py, ex_all at 8).
"""
import collections

import audio
import map_helpers
import tcg_decks

T = 64
MUSIC = None                    # Malinda's theme while she is in the Dome (audio.wanted_track)
DOOR = (7, 14)                  # the Dome's way in, in front of the exit


def black_card(g2, ic, name):
    """After a Grand Master's first loss: their black card."""
    pd = ic.player_data
    got = list(pd.event_flags.get("black_cards") or [])
    if name in got or pd.event_flags.get("midpoint"):
        return
    got.append(name)
    pd.event_flags["black_cards"] = got
    g2.insert([g2.say("%s handed you a strange black card. It feels warm." % name)])


def due(ic):
    """The Champion has been crowned but Malinda hasn't come yet (also old saves)."""
    f = ic.player_data.event_flags
    return bool(f.get("champion")) and not f.get("midpoint")


# ---------------------------------------------------------------- walking
def _blocked(ic, me):
    rects = list(ic.collision_manager.obstacles)
    w, h = ic.collision_manager.background_image.get_size()
    out = set()
    for r in rects:
        if r is me.sprite.rect:
            continue
        for x in range(r.x // T, (r.right - 1) // T + 1):
            for y in range(r.y // T, (r.bottom - 1) // T + 1):
                out.add((x, y))
    for n in ic.current_npcs.current_npcs:
        if n is not me:
            out.add((n.sprite.rect.x // T, n.sprite.rect.y // T))
    pc = ic.player_character.rect
    out.add((pc.x // T, pc.y // T))
    return out, w // T, h // T


def route(ic, me, goals):
    """The cells from where `me` stands to the nearest of `goals`."""
    start = (me.sprite.rect.x // T, me.sprite.rect.y // T)
    blocked, w, h = _blocked(ic, me)
    goals = set(goals)
    prev = {start: None}
    todo = collections.deque([start])
    end = None
    while todo:
        c = todo.popleft()
        if c in goals:
            end = c
            break
        for dx, dy in ((0, -1), (1, 0), (-1, 0), (0, 1)):
            n = (c[0] + dx, c[1] + dy)
            if n in prev or not (0 <= n[0] < w and 0 <= n[1] < h) or (n in blocked and n not in goals):
                continue
            prev[n] = c
            todo.append(n)
    if end is None:
        return []
    cells = []
    while end != start:
        cells.append(end)
        end = prev[end]
    return list(reversed(cells))


class WalkTo:
    """An NPC walks along a list of cells; `then` runs when they arrive."""
    def __init__(self, npc, cells, then=None):
        self.npc = npc
        self.cells = list(cells)
        self.then = then
        self.done = False

    def active(self):
        return not self.done

    def render(self, event_list):
        sp = self.npc.sprite
        if not sp.pixels_remaining:
            if not self.cells:
                if self.then:
                    self.then()
                self.done = True
                return
            nx, ny = self.cells.pop(0)
            dx, dy = nx - sp.rect.x // T, ny - sp.rect.y // T
            sp.cutscene_walk({(1, 0): "right", (-1, 0): "left", (0, 1): "down", (0, -1): "up"}[(dx, dy)])
        sp.move_npc(4)


def _face(a, b):
    """The direction from sprite a toward sprite b."""
    dx, dy = b.rect.x - a.rect.x, b.rect.y - a.rect.y
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


# ---------------------------------------------------------------- the scene
def malinda_steps(g, ic):
    """Malinda comes in, talks, duels and runs off. Returns Gauntlet steps."""
    import ff_base
    pd = ic.player_data
    name = pd.player_name or "You"
    who = {}

    def come_in(g2):
        global MUSIC
        MUSIC = "malinda_theme"
        npc = ff_base.Malinda()
        npc.sprite.rect.x, npc.sprite.rect.y = DOOR[0] * T, DOOR[1] * T
        npc.sprite.facing_direction = "up"
        npc.sprite.map_exit_change_facing()
        ic.current_npcs.current_npcs.append(npc)
        who["npc"] = npc
        audio.sfx("door")
        pc = ic.player_character.rect
        near = [(pc.x // T + dx, pc.y // T + dy) for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1))]
        cells = route(ic, npc, near)

        def face_each_other():
            sp = npc.sprite
            sp.facing_direction = _face(sp, ic.player_character)
            sp.map_exit_change_facing()
            pcs = ic.player_character
            pcs.facing_direction = _face(pcs, sp)
            pcs.map_exit_change_facing()

        g2.insert([("overlay", lambda: WalkTo(npc, cells, face_each_other))])

    def say(text):
        return ("call", lambda g2: g2.insert([g2.say(text, "Malinda", who["npc"].portrait)]))

    def leave(g2):
        npc = who["npc"]
        cells = route(ic, npc, [DOOR]) + [(DOOR[0], DOOR[1] + 1)]

        def gone():
            global MUSIC
            MUSIC = None
            if npc in ic.current_npcs.current_npcs:
                ic.current_npcs.current_npcs.remove(npc)
            audio.sfx("door")

        g2.insert([("overlay", lambda: WalkTo(npc, cells, gone))])

    def glow(g2):
        pd.event_flags["midpoint"] = True
        pd.event_flags["ex_cards"] = int(pd.event_flags.get("ex_cards", 0) or 0) + 4
        import player
        player.sync_ex_cards(pd)
        audio.jingle("ex_obtained")
        g2.insert([g2.say("The four black cards begin to glow..."),
                   g2.say("They turned into Pokemon-ex cards! %s obtained 4 Pokemon-ex cards!" % name),
                   g2.say("The Forbidden Faction has left TCG Island! The planes can fly again. Hurry to "
                          "the airport, Champion: the Neo Continent awaits!", "Herald"),
                   ("call", lambda _g: map_helpers.autosave(ic))])

    def after(g2, result):
        if result == "win":
            lines = ["I lost?! Impossible! I just wasn't used to the power of the Pokemon-ex cards, that's all!",
                     "This isn't over. Keep your little black cards... for now. I'll be waiting on the Neo "
                     "Continent!"]
        else:
            lines = ["Ha! That is the power of the Pokemon-ex cards! Mua ha ha!",
                     "Keep your little black cards. You'll bring them to me yourself, on the Neo Continent. "
                     "Ta-ta!"]
        g2.insert([g2.say(t, "Malinda", who["npc"].portrait) for t in lines] + [("call", leave), ("call", glow)])

    def duel(g2):
        diff, deck = tcg_decks.NPC_DECKS["Malinda (Dome)"]
        import characters
        duel_face = characters.load_portrait_file("neo/malinda_dome.png")     # her duel portrait
        g2.insert([("duel", dict(name="Malinda", deck=deck, difficulty=diff, portrait=duel_face,
                                 after=after))])

    return [
        ("call", lambda g2: audio.sfx("close")),
        ("call", come_in),
        say("Bravo. Truly. The new Champion of TCG Island!"),
        say("Allow me to introduce myself. I am Malinda, leader of the Forbidden Faction, former apprentice of "
            "King Vanillicci... and soon, the strongest duellist in the world."),
        say("While you were busy with the Grand Masters, I paid a visit to the back room of the Challenge Hall. "
            "Four of the eight Pokemon-ex cards are mine now."),
        say("And I hear each Grand Master gave you a little black card. Hand them over! With all eight, I shall "
            "be unstoppable!"),
        ("call", lambda g2: g2.insert([g2.say("...", name)])),
        say("No? Then I'll take them the way we settle everything around here. In a card game!"),
        ("call", duel),
    ]
