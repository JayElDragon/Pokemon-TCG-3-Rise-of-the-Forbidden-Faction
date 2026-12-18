"""Part C of the story, the ending (game/design notes/ending_story.md, scenes 1 to 5), all in the
FF Base throne room right after the final Malinda duel:

    1  Dr. Máson walks in and asks for the eight ex cards; a glitch, the player steps back
    2  what he really is: the greyscale flashback of lines the player already heard; from here
       his name box reads "M̷áson" (ui.Dialogue draws the broken M) and his portrait is grey
    3  the glitch duel: he plays the full version of the starter the player said they had brought
       (event_flags["brought_deck"]); every prize the player takes, a nonsense card (duel.py)
    4  he fades out pixel by pixel with a crunchy explosion
    5  Rolando checks on the player after witnessing the glitch; the player walks out, then credits.
       Old clears without his entrance keep the late-arrival fallback.
       afterwards the game saves at the Neo Airport

Losing leaves him standing in the throne room; talking to him again restarts the duel.
A save made halfway through the scene picks up from the NPC in the room.

Flags: m_met, m_lost, m_beaten, rolando_seen, credits_done (and unlimited, set by the credits).
MUSIC and GREY are read by audio.wanted_track and overworld.Context.update.
"""
import os
import random

import pygame

import audio
import characters
import map_helpers
import map_npcs
import tcg_decks
from gauntlet import Gauntlet

T = 64
MUSIC = None            # None: the room's music; "": silence; a track name: that track
GREY = False            # the flashback: the whole screen in grey
M_NAME = "M̷áson"  # the broken name: ui.Dialogue draws the combining mark as a glitch
M_DUEL = "Máson"        # his name on the duel table
DOOR = (5, 7)           # the throne room's way in
MASON_CELL = (5, 5)     # where he waits after the scene
ROLANDO_CELL = (5, 4)
AIRPORT_ARRIVE = (6, 8)  # where the game hands back after the credits


def _flags(ic):
    return ic.player_data.event_flags


def track(room_name):
    """What audio.wanted_track plays in a room: None for the usual music. In the throne room the
    scene's MUSIC, and silence while M̷áson is waiting there."""
    import ff_base
    if room_name != "FfThroneRoom" or ff_base.flag("credits_done"):
        return None
    if MUSIC is not None:
        return MUSIC
    if ff_base.flag("ex_all") and not ff_base.flag("m_beaten"):
        return "mason_reveal" if ff_base.flag("m_met") else ""
    return None


# ---------------------------------------------------------------- portraits
_cache = {}


def mason_portrait():
    if "mason" not in _cache:
        _cache["mason"] = characters.load_portrait_from_sheet(characters.portrait_sheet_GB2, 2, 0)
    return _cache["mason"]


def striped(img, which=None):
    """Mirrored vertical stripes (the nightmare's glitch) on a copy of a portrait; `which` picks
    the stripes that flip (all of the odd ones by default)."""
    out = img.copy()
    w, h = img.get_size()
    stripe = max(4, w // 6)
    for i, x in enumerate(range(0, w, stripe)):
        if (which is None and i % 2 == 1) or (which is not None and i in which):
            part = img.subsurface(pygame.Rect(x, 0, min(stripe, w - x), h))
            out.blit(pygame.transform.flip(part, True, True), (x, 0))
    return out


def grey(img):
    import numpy as np
    out = img.copy()
    arr = pygame.surfarray.pixels3d(out)
    g = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114).astype(np.uint8)
    arr[:, :, 0] = g
    arr[:, :, 1] = g
    arr[:, :, 2] = g
    del arr
    return out


def m_portrait():
    """M̷áson from scene 2 on: greyscale with a few mirrored stripes."""
    if "m" not in _cache:
        _cache["m"] = striped(grey(mason_portrait()), which=(1, 4))
    return _cache["m"]


def rolando_portrait():
    """The user's portrait of Rolando (assets/duellists/neo/rolando.png, tools/place_portraits.py)."""
    if "r" not in _cache:
        path = os.path.join("assets", "duellists", "neo", "rolando.png")
        _cache["r"] = characters.load_portrait_file("neo/rolando.png") if os.path.exists(path) else None
    return _cache["r"]


# ---------------------------------------------------------------- the people
class Mason(map_npcs.ClubDuellist):
    """The impostor in the throne room: waiting for the player's answer, or for a rematch."""
    name = "Dr. Máson"
    sprite_sheet = "gb3"
    sprite_row = 0
    portrait_cell = None
    tile = MASON_CELL
    facing = "up"

    def __init__(self):
        super().__init__()
        self.portrait = mason_portrait()

    def interact_object(self, inner_context):
        f = _flags(inner_context)
        g = Gauntlet(inner_context)
        if not f.get("m_met"):              # a save from halfway through scene 1
            g.steps += arrive_steps(g, inner_context, walk_in=False, npc=self)
        else:
            g.steps += throne_rolando_steps(g, inner_context)
            line = "Again? How persistent." if f.get("m_lost") else "Back again? Good. I have all the time in the world."
            g.steps.append(g.say(line, M_NAME, m_portrait()))
            g.steps += duel_steps(g, inner_context, self)
        g.start(self)


class Rolando(map_npcs.ClubDuellist):
    """The rival from the last two games, finally here. Sprite: the user's (map_npcs.HD_SPRITES)."""
    name = "Rolando"
    sprite_row = 1
    portrait_cell = None
    tile = ROLANDO_CELL
    facing = "up"

    def interact_object(self, inner_context):
        g = Gauntlet(inner_context)
        g.steps += rolando_steps(g, inner_context, walk_in=False, npc=self)
        g.start(self)


class ThroneRolando(Rolando):
    """The witness stays clear of the central aisle and survives room reloads."""
    tile = (8, 4)
    facing = "left"

    def interact_object(self, inner_context):
        if _flags(inner_context).get("m_beaten"):
            return super().interact_object(inner_context)
        g = Gauntlet(inner_context)
        g.steps.append(g.say("Don't mind me. I'm not getting between you two.", self.name, rolando_portrait()))
        g.start(self)


def throne_rolando(ic):
    return next((npc for npc in ic.current_npcs.current_npcs if isinstance(npc, ThroneRolando)), None)


def throne_rolando_steps(g, ic):
    """One entrance per run, from the open right side of the double door."""
    flags = _flags(ic)
    if flags.get("rolando_throne_arrived") or flags.get("credits_done") or flags.get("m_beaten"):
        return []

    def enter(gt):
        r = ThroneRolando()
        r.sprite.change_location(6 * T, 7 * T, "up")
        _add(ic, r)
        flags["rolando_throne_arrived"] = True
        audio.sfx("door")

        def face():
            r.sprite.facing_direction = "left"
            r.sprite.map_exit_change_facing()

        gt.insert([("overlay", lambda: WalkCells(r.sprite, [(6, 6), (7, 6), (8, 6), (8, 5), r.tile], face))])

    if flags.get("malinda_beaten"):
        line = "What did I miss? I heard voices from the hall."
    elif ic.player_data.beaten.get("Rolando"):
        line = "You got here first again. Go on. I'm not stealing your duel."
    else:
        line = "Name's Rolando. I was following the Faction. Looks like you got here first."
    return [("call", enter),
            g.say(line, "Rolando", rolando_portrait()),
            g.say("I'll stay out of the way. I want to see how this ends.", "Rolando", rolando_portrait())]


def begin_throne_arrival(ic):
    g = Gauntlet(ic)
    g.steps += throne_rolando_steps(g, ic)
    if g.steps:
        g.start()


def room_npcs():
    """Who stands in the throne room after Malinda (ff_base.FfThroneRoom)."""
    import ff_base
    if not ff_base.flag("ex_all") or ff_base.flag("credits_done"):
        return []
    witness = ff_base.flag("rolando_throne_arrived")
    if not ff_base.flag("m_beaten"):
        return [Mason, ThroneRolando] if witness else [Mason]
    return [ThroneRolando] if witness else [Rolando]


# ---------------------------------------------------------------- small overlays
class Frames:
    """Waits a number of frames; draws `draw(screen, k)` each one if given."""
    def __init__(self, frames, draw=None, screen=None):
        self.left, self.draw, self.screen, self.k = frames, draw, screen, 0

    def active(self):
        return self.left > 0

    def render(self, event_list):
        if self.draw:
            self.draw(self.screen, self.k)
        self.k += 1
        self.left -= 1


def glitch_flash(screen, frames=8, picture=None):
    import map_fx
    import neo_flight

    def draw(s, k):
        def paint(target):
            if picture is not None:
                picture(target)
            neo_flight.glitch(target)
        map_fx.apply(s, paint)
    return Frames(frames, draw, screen)


class WalkCells:
    """Walks a character (an NPC's sprite or the player) along cells, 4 px a frame. `backwards`
    keeps the facing it had (the step back in scene 1)."""
    def __init__(self, sprite, cells, then=None, backwards=False):
        self.sp, self.cells, self.then, self.back = sprite, list(cells), then, backwards
        self.left = 0
        self.done = False
        self.face = sprite.facing_direction
        self.img = sprite.image

    def active(self):
        return not self.done

    def render(self, event_list):
        sp = self.sp
        if self.left <= 0:
            if not self.cells:
                if self.back:
                    sp.facing_direction = self.face
                    sp.map_exit_change_facing()
                if self.then:
                    self.then()
                self.done = True
                return
            nx, ny = self.cells.pop(0)
            dx, dy = nx - sp.rect.x // T, ny - sp.rect.y // T
            self.dir = {(1, 0): "right", (-1, 0): "left", (0, 1): "down", (0, -1): "up"}[(dx, dy)]
            self.left = T
            if not self.back:
                sp.facing_direction = self.dir
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[self.dir]
        sp.rect.x += dx * 4
        sp.rect.y += dy * 4
        self.left -= 4
        if self.back:
            sp.image = self.img
        else:
            stand = getattr(sp, "facing_" + self.dir)
            walk = getattr(sp, "walking_" + self.dir, None) or getattr(sp, "walking_%s_1" % self.dir, stand)
            sp.image = walk if (self.left // 16) % 2 else stand
        sp.pixels_remaining = 0


class FadeAway:
    """Scene 4: each frame a few more of the sprite's pixels (Game Boy pixels, 4x4) are deleted,
    and stay gone, until nothing is left (about a second)."""
    FRAMES = 60

    def __init__(self, ic, npc):
        self.ic, self.npc = ic, npc
        sp = npc.sprite
        sp.facing_direction = "up"
        sp.map_exit_change_facing()
        self.img = sp.image.copy().convert_alpha()
        w, h = self.img.get_size()
        cells = [(x, y) for x in range(0, w, 4) for y in range(0, h, 4) if self.img.get_at((x + 1, y + 1)).a > 0]
        random.Random(7).shuffle(cells)
        self.cells = cells
        self.per = max(1, len(cells) // self.FRAMES + 1)
        self.k = 0
        self.done = False
        sp.visible = False

    def active(self):
        return not self.done

    def render(self, event_list):
        ic = self.ic
        for _ in range(self.per):
            if self.cells:
                x, y = self.cells.pop()
                self.img.fill((0, 0, 0, 0), (x, y, 4, 4))
        cam = ic.camera
        sp = self.npc.sprite
        ic.screen.blit(self.img, (sp.rect.x + cam.x_offset + cam.x_offset_offset,
                                  sp.rect.y + cam.y_offset + cam.y_offset_offset))
        self.k += 1
        if not self.cells and self.k > 8:
            _remove(ic, self.npc)
            self.done = True


class Fill:
    """A colour fading in over everything (scene 5's white)."""
    def __init__(self, screen, colour, frames, hold=0):
        self.screen, self.colour, self.frames, self.hold, self.n = screen, colour, frames, hold, 0

    def active(self):
        return self.n <= self.frames + self.hold

    def render(self, event_list):
        import map_fx
        map_fx.veil(self.screen, self.colour, int(255 * min(1.0, self.n / self.frames)))
        self.n += 1


def _remove(ic, npc):
    npcs = ic.current_npcs.current_npcs
    if npc in npcs:
        npcs.remove(npc)
    obstacles = ic.collision_manager.obstacles
    for i, r in enumerate(list(obstacles)):
        if r is npc.sprite.rect:
            del obstacles[i]
            break


def _add(ic, npc):
    ic.current_npcs.current_npcs.append(npc)
    ic.collision_manager.obstacles.append(npc.sprite.rect)


def _cell(sprite):
    return sprite.rect.x // T, sprite.rect.y // T


def _blocked(ic, cell, skip=()):
    r = pygame.Rect(cell[0] * T, cell[1] * T, T, T)
    w, h = ic.collision_manager.background_image.get_size()
    if not (0 <= r.x < w and 0 <= r.y < h):
        return True
    return any(o.colliderect(r) for o in ic.collision_manager.obstacles if not any(o is s for s in skip))


# ---------------------------------------------------------------- the flashback (scene 2)
def still(room_cls, centre, people=(), black_out=()):
    """Frame the same moment in any viewport; widen the camera, not the pixels."""
    import display
    bg = room_cls().bg_image
    bw, bh = bg.get_size()
    w, h = display.W, display.H
    ox = (w - bw) // 2 if bw <= w else max(w - bw, min(0, w // 2 - (centre[0] * T + T // 2)))
    oy = (h - bh) // 2 if bh <= h else max(h - bh, min(0, h // 2 - (centre[1] * T + T // 2)))
    sprites = [(p() if callable(p) else p).sprite for p in people]
    cache = {}

    def draw(target):
        size = target.get_size()
        if size not in cache:
            pic = pygame.Surface(size)
            pic.fill((0, 0, 0))
            x = ox + (size[0] - w) // 2
            pic.blit(bg, (x, oy))
            for sp in sprites:
                pic.blit(sp.image, (sp.rect.x + x, sp.rect.y + oy - max(0, sp.image.get_height() - T)))
            cache.clear()       # orientation changes should not accumulate old viewports
            cache[size] = grey(pic)
        target.blit(cache[size], (0, 0))

    return draw


def _lab_tech():
    return map_npcs.LabTechRightBottom()


def _plane_mason():
    import neo_flight
    sp = characters.NPC(neo_flight.MASON_SEAT[0] * T, neo_flight.MASON_SEAT[1] * T,
                        characters.load_sprites_from_sheet(characters.spritesheet_gb3, 0), "left")

    class _P:
        sprite = sp
    return _P()


def _traveller():
    return map_npcs.Traveller()


def _bea():
    import neo_places
    return neo_places.SailorBea()


def flashback_slides():
    """(picture, line, name) for each beat: every one a line the player already heard."""
    import mapinfo
    import neo_flight
    import neo_places
    return [
        (still(mapinfo.MasonCenter, (7, 3)), "...help yourself to anything in the desk drawer.", "Dr. Máson"),
        (still(mapinfo.MasonRight, (5, 8), [_lab_tech]), "Dr. Mason? I thought he already left for his vacation.",
         "Lab Tech"),
        (still(neo_flight.PlaneCabinDay, neo_flight.SEAT, [_plane_mason]),
         "Whoa! Easy, there. You were having a bad dream.", "Dr. Mason"),
        (still(mapinfo.AirportNeo, (4, 10), [_traveller]), "Dr. Mason? No, I haven't seen him.", "Traveller"),
        (still(neo_places.GullPier, (8, 7), [_bea]),
         "Dr. Mason? The professor from TCG Island? He never came here.", "Sailor Bea"),
        (still(neo_places.OldTemple, (6, 2)), "...the eight bright cards are a lock, not a weapon.", "Scholar Ingrid"),
        (still(neo_places.OldTemple, (6, 4)), "The letter is cracked.", None),
    ]


class Slide:
    """One beat of the flashback: the still picture and its line; A turns it, or it moves on by
    itself a moment after the line is out."""
    HOLD = 110

    def __init__(self, ic, picture, text, name):
        import ui
        self.ic, self.picture = ic, picture
        self.box = ui.Dialogue(ic.screen, text, name_text=name)
        self.after = 0

    def active(self):
        return bool(self.box.check_remaining_text()) and self.after < self.HOLD

    def render(self, event_list):
        import map_fx
        map_fx.apply(self.ic.screen, self.picture)
        self.box.render(event_list)
        if self.box.page_done():
            self.after += 1


def flashback_steps(g, ic):
    slides = {}

    def build(g2):
        global GREY
        GREY = True
        slides["all"] = flashback_slides()
        steps = []
        for i, (pic, line, name) in enumerate(slides["all"]):
            steps.append(("call", lambda _g: audio.sfx("wahnk", 0.5)) if i == 0 else ("call", lambda _g: None))
            steps.append(("overlay", lambda p=pic, l=line, n=name: Slide(ic, p, l, n)))
            steps.append(("overlay", lambda p=pic: glitch_flash(ic.screen, 6, p)))
        steps.append(("call", end))
        g2.insert(steps)

    def end(g2):
        global GREY
        GREY = False

    return [("call", build)]


# ---------------------------------------------------------------- scenes 1 and 2
def arrive_steps(g, ic, walk_in=True, npc=None):
    """Dr. Máson comes in (or is already there), talks, shows what he is, and asks."""
    pd = ic.player_data
    name = pd.player_name or "You"
    who = {"npc": npc}

    def come_in(g2):
        global MUSIC
        MUSIC = ""                       # the music fades out
        pd.event_flags["m_met"] = True
        m = Mason()
        m.sprite.rect.x, m.sprite.rect.y = DOOR[0] * T, DOOR[1] * T
        m.sprite.facing_direction = "up"
        m.sprite.map_exit_change_facing()
        who["npc"] = m
        _add(ic, m)
        audio.sfx("door")
        pc = ic.player_character
        px, py = _cell(pc)
        goal = (px, py + 2)
        if _blocked(ic, goal, skip=(m.sprite.rect,)) or goal[1] > DOOR[1]:
            goal = (px, min(DOOR[1] - 1, py + 1))
        cells = []
        x, y = DOOR
        while y > goal[1]:
            y -= 1
            cells.append((x, y))
        while x != goal[0]:
            x += 1 if goal[0] > x else -1
            cells.append((x, y))

        def face():
            m.sprite.facing_direction = "up"
            m.sprite.map_exit_change_facing()
            pc.facing_direction = "down"
            pc.map_exit_change_facing()
        g2.insert([("overlay", lambda: WalkCells(m.sprite, cells, face))])

    def met(g2):
        global MUSIC
        MUSIC = "mason_reveal"
        pd.event_flags["m_met"] = True

    def step_back(g2):
        pc = ic.player_character
        px, py = _cell(pc)
        steps = [("overlay", lambda: glitch_flash(ic.screen, 10))]
        if not _blocked(ic, (px, py - 1)):
            steps.append(("overlay", lambda: WalkCells(pc, [(px, py - 1)], backwards=True)))
        g2.insert(steps)

    face = mason_portrait()
    steps = throne_rolando_steps(g, ic)
    steps += [("call", come_in)] if walk_in else [("call", met)]
    steps += [
        g.say("Hello, %s. I'm glad to see you've obtained all 8 Pokemon-ex cards." % name, "Dr. Máson", face),
        g.say("Now, hand them over to me, that I might reunite with my true self and be freed from that cursed "
              "prison, and spread my influence to all corners of the land!", "Dr. Máson", face),
        ("call", lambda _g: audio.sfx("wahnk", 0.7)),
        ("call", step_back),
        g.say("No? A shame. Perhaps you're wondering who I really am. Or perhaps you've already figured it out.",
              "Dr. Máson", striped(face)),
        g.say("Regardless, I'm not the real Dr. Mason. He went on vacation before you arrived at TCG Island.",
              "Dr. Máson", face),
    ]
    def react(g2):
        if throne_rolando(ic) is not None:
            g2.insert([g2.say("His face just changed. That wasn't only me seeing things, was it?",
                              "Rolando", rolando_portrait())])

    steps.append(("call", react))
    steps += flashback_steps(g, ic)
    steps += [
        g.say("I'm just a fragment of an entity older than time itself, one who wishes very dearly to be freed "
              "from its cage. I'm not even here; not really.", M_NAME, m_portrait()),
        g.say("If you won't give me the Pokemon-ex cards I need, I'll just have to take them by force.",
              M_NAME, m_portrait()),
        ("call", lambda g2: g2.insert(duel_steps(g2, ic, who["npc"]))),
    ]
    return steps


# ---------------------------------------------------------------- scenes 3 and 4
# The glitch is only dialogue: these statements never change the board.
PRIZE_LINES = [
    "I shuffled the ceiling. Your next turn is a spoon.",
    "I play Heavy Stork. The discard pile is now legally a bird.",
    "Your Bench evolved into a hallway. Flip three Thursdays.",
    "THE COIN LANDED IN MAY. GO BACK TO YESTERDAY.",
    "I WON THE TABLE. THE TABLE DOES NOT SPEAK YOUR LANGUAGE.",
]


def brought(pd):
    """The starter the player said they had brought (fire, grass or water; fire for old saves)."""
    k = pd.event_flags.get("brought_deck")
    return k if k in tcg_decks.MASON_DECKS else "fire"


def duel_info(ic, after):
    pd = ic.player_data
    title, deck = tcg_decks.MASON_DECKS[brought(pd)]
    lines = [t.format(name=pd.player_name or "You").replace("̷", "") for t in PRIZE_LINES]
    return dict(name=M_DUEL, deck=deck, difficulty="hard", portrait=m_portrait(), after=after,
                achievement_encounter="mason_story",
                extra=dict(prize_lines=list(PRIZE_LINES), glitch=True, title="???"))


def trophy_rematch(ic):
    """Replay the same duel without repeating the ending or awarding campaign wins."""
    def after(gt, result):
        line = ("Good work. Which turn would you play differently next time?" if result == "win"
                else "Take a breath. When you're ready, we can go over it again.")
        gt.insert([gt.say(line, "Malinda")])

    info = duel_info(ic, after)
    info.update(achievement_encounter="mason_memory", record_win=False)
    info["extra"].pop("prize_lines")  # don't repeat the story interruptions
    return ("duel", info)


def duel_steps(g, ic, npc):
    pd = ic.player_data
    if not pd.deck:
        return [g.say("(You don't have a deck yet!)")]
    title = tcg_decks.MASON_DECKS[brought(pd)][0]

    def after(g2, result):
        if result != "win":
            pd.event_flags["m_lost"] = True
            return
        g2.insert([g2.say("Perhaps... it's better this way.", M_NAME, m_portrait()),
                   ("call", lambda _g: audio.sfx("crunch")),
                   ("call", lambda _g: audio.jingle("story_clear", then="")),
                   ("overlay", lambda: FadeAway(ic, npc)),
                   ("call", beaten),
                   ("overlay", lambda: Frames(70))]
                  + rolando_steps(g2, ic))

    def beaten(g2):
        pd.event_flags["m_beaten"] = True
        map_helpers.autosave(ic)

    return [g.say("Do you remember, back when we first met, when I asked you what deck you brought to TCG Island?",
                  M_NAME, m_portrait()),
            g.say("You chose the %s, if I recall correctly. It's mine, now." % title, M_NAME, m_portrait()),
            g.say("I wonder how it will feel to lose to your own deck.", M_NAME, m_portrait()),
            ("call", lambda g2: g2.insert([("duel", duel_info(ic, after))]))]


# ---------------------------------------------------------------- scene 5
def rolando_steps(g, ic, walk_in=True, npc=None):
    pd = ic.player_data
    name = pd.player_name or "You"
    witness = throne_rolando(ic)
    if witness is not None:
        npc, walk_in = witness, False
    who = {"npc": npc}
    pc = ic.player_character

    def silence(g2):
        global MUSIC
        MUSIC = ""

    def theme(g2):
        global MUSIC
        MUSIC = "rolando"

    def look(direction):
        def f(g2):
            pc.facing_direction = direction
            pc.map_exit_change_facing()
        return ("call", f)

    def come_in(g2):
        r = Rolando()
        r.sprite.rect.x, r.sprite.rect.y = DOOR[0] * T, DOOR[1] * T
        r.sprite.facing_direction = "up"
        r.sprite.map_exit_change_facing()
        who["npc"] = r
        _add(ic, r)
        audio.sfx("door")
        px, py = _cell(pc)
        goal = (px, py + 1)
        cells = []
        x, y = DOOR
        while x != goal[0]:
            x += 1 if goal[0] > x else -1
            cells.append((x, y))
        while y > goal[1]:
            y -= 1
            cells.append((x, y))

        def face():
            r.sprite.facing_direction = "up"
            r.sprite.map_exit_change_facing()
            pc.facing_direction = "down"
            pc.map_exit_change_facing()
        g2.insert([("overlay", lambda: WalkCells(r.sprite, cells, face))])

    def seen(g2):
        pd.event_flags["rolando_seen"] = True

    def walk_out(g2):
        """Round Rolando and to the door, without a word (row 7: the exit below would change rooms)."""
        r = who["npc"]
        px, py = _cell(pc)
        if witness is not None:
            # Walk around the witness rather than passing through him.
            from collections import deque
            start = (px, py)
            pending = deque([(start, [])])
            visited = {start}
            while pending:
                (x, y), path = pending.popleft()
                if (x, y) == DOOR:
                    g2.insert([("overlay", lambda: WalkCells(pc, path))])
                    return
                for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1)):
                    cell = (x + dx, y + dy)
                    if cell not in visited and not _blocked(ic, cell):
                        visited.add(cell)
                        pending.append((cell, path + [cell]))
            return
        skip = (r.sprite.rect,) if r else ()
        side = px + 1 if not _blocked(ic, (px + 1, py), skip=skip) else px - 1
        cells = [(side, py)]
        x, y = side, py
        while y < 6:
            y += 1
            cells.append((x, y))
        while not 4 <= x <= 6:
            x += 1 if x < 4 else -1
            cells.append((x, y))
        cells.append((x, DOOR[1]))
        g2.insert([("overlay", lambda: WalkCells(pc, cells))])

    steps = [("call", silence), ("overlay", lambda: Frames(60)), ("call", theme)]
    if walk_in:
        steps += [look("left"), ("overlay", lambda: Frames(30)), look("right"), ("overlay", lambda: Frames(30)),
                  ("call", come_in)]
    steps.append(("call", seen))
    if witness is not None:
        steps += [g.say("I was ready to back you up. Then Mason did... whatever that was.",
                        "Rolando", rolando_portrait()),
                  g.say("You okay, Champ?", "Rolando", rolando_portrait())]
    else:
        steps += [g.say("You got here first again. I had a whole speech ready, too."
                        if pd.beaten.get("Rolando") else
                        "Remember me, %s? It's me, Rolando! Your rival from the last two games!" % name,
                        "Rolando", rolando_portrait()),
                  g.say("I came to help take down the Forbidden Faction. Looks like I'm a little late.",
                        "Rolando", rolando_portrait())]
    steps += [
        ("overlay", lambda: Frames(30)),
        ("call", walk_out),
        ("overlay", lambda: Fill(ic.screen, (248, 248, 248), 50, 20)),
        ("call", credits_start),
        ("overlay", lambda: Frames(1)),         # the credits take over from the next frame
        ("call", after_credits),
    ]
    return steps


def credits_start(g):
    global MUSIC
    MUSIC = None
    ic = g.ic
    ic.phase_handler.set_game_phase("credits")


def after_credits(g):
    """Back from the credits (credits.py set credits_done and unlimited): the Neo Airport, saved."""
    import mapinfo
    global MUSIC, GREY
    MUSIC, GREY = None, False
    ic = g.ic
    pc = ic.player_character
    pc.rect.x, pc.rect.y = AIRPORT_ARRIVE[0] * T, AIRPORT_ARRIVE[1] * T
    pc.facing_direction = "down"
    pc.map_exit_change_facing()
    map_helpers.reload_map(ic, mapinfo.AirportNeo, transition=False)
    f = ic.player_data.event_flags
    f["credits_done"] = True
    f["unlimited"] = True
    map_helpers.autosave(ic)


def start_after_malinda(g, ic):
    """Called at the end of the final Malinda duel once the player holds all eight ex cards."""
    g.insert(arrive_steps(g, ic))
