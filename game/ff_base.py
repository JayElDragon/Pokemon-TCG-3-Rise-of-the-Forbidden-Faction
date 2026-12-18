"""The Forbidden Faction's base on Neo Continent (Part B script, section 6).

    Neo map, cell (8, 6)   the steel door: it opens with all 8 Neo medals
    FfBaseOutside          the author's "FF entrance.png": the gate
    FfLounge               the author's "FF lobby.png" (door cut in by tools/ff_base_maps.py): nine
                           FF members on their break; the back door opens once the four singers
                           at the second table are beaten
    FfMirrorRoom           a big mirror; your reflection copies you half a second late. Beat it
                           (your own deck) and the mirror slides aside; afterwards it offers
                           rematches with a deck you pick
    FfThroneRoom           the author's "ex cards lobby.png": Malinda and the final duel

Rooms read the save through PD (set by overworld.Context) to know what is already done.
Flags: ff_door_open, ff_mirror, malinda_talked, malinda_beaten, ex_cards (count), ex_all.
"""
import os

import pygame

import audio
import characters
import map_helpers
import map_npcs
import mapinfo
import tcg_decks
from gauntlet import Gauntlet

T = 64
PD = None          # the player's save data, set by overworld.Context


def flag(name):
    return bool(PD and PD.event_flags.get(name))


def _room(picture, cells):
    """bg_image and obstacles from a picture in assets/maps and a cell map ('#' blocked)."""
    img = pygame.image.load(os.path.join("assets", "maps", picture))
    img = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
    blocked = [pygame.Rect(x * T, y * T, T, T) for y, row in enumerate(cells) for x, c in enumerate(row) if c == "#"]
    return img, blocked


def _exit(name, rect_cells, new_cell, facing, target):
    (x0, y0), (x1, y1) = rect_cells

    def __init__(self):
        self.rect = pygame.Rect(x0 * T, y0 * T, (x1 - x0 + 1) * T, (y1 - y0 + 1) * T)
        self.new_x, self.new_y = new_cell[0] * T, new_cell[1] * T
        self.facing_direction = facing
        self.replacement_map = target() if callable(target) and not isinstance(target, type) else target

    return type(name, (mapinfo.BaseExitClass,), {"__init__": __init__, "__module__": __name__})


def _say(inner_context, lines, name=None, portrait=None):
    g = Gauntlet(inner_context)
    for line in lines:
        g.steps.append(g.say(line, name, portrait))
    g.start()
    return g


# ---------------------------------------------------------------- the door on the Neo map
class FfBaseDoor(mapinfo.BaseOverworldClubClass):
    def __init__(self):
        self.rect = pygame.Rect(8 * T, 6 * T, T, T)
        self.club_text = "FF Base"

    def interact_self(self, inner_context):
        pd = inner_context.player_data
        n = len(tcg_decks.neo_medals(pd.beaten))
        g = Gauntlet(inner_context)
        if n < len(tcg_decks.NEO_CLUBS):
            g.steps.append(g.say("A steel door with the FF logo. A slot beside it is shaped like eight medals. "
                                 "You have %d." % n))
        else:
            if not pd.event_flags.get("ff_door_open"):
                pd.event_flags["ff_door_open"] = True
                g.steps.append(g.say("The medals click into place one by one. The door grinds open."))

            def go_in(_g):
                pc = inner_context.player_character
                pc.rect.x, pc.rect.y = 5 * T, 7 * T
                pc.facing_direction = "up"
                pc.map_exit_change_facing()
                map_helpers.reload_map(inner_context, FfBaseOutside)

            g.steps.append(("call", go_in))
        g.start()


# ---------------------------------------------------------------- outside: the gate
OUTSIDE = [
    "##########",
    "####..####",
    "..........",
    "..........",
    "..........",
    "..........",
    "..........",
    "..........",
    "..........",
]


class FfBaseOutside:
    def __init__(self):
        self.bg_image, self.obstacles = _room("FF entrance.png", OUTSIDE)
        self.step_triggers = [FfOutsideToNeo, FfOutsideToLounge]
        self.npcs = []


# ---------------------------------------------------------------- the lounge
LOUNGE = [
    "##############",
    "##############",
    "#...........##",
    "#...##......##",
    "#...##......##",
    "#...##.......#",
    "#............E",
    "#............#",
    "#.......##...#",
    "##......##...#",
    "##......##...#",
    "######..######",
    "######EE######",
]

# name, GB3 sprite row, portrait, cell, facing, greeting, player-win line, player-loss line
FF_MEMBERS = [
    ("FF Fire", 4, "fire", (3, 4), "right",
     ["Malinda calls this a break room. The alarm's gone off twice since I sat down.", "I've got time for one duel before the next one."],
     "Fair. I was already listening for the alarm.",
     "That's one thing today that went according to plan."),
    ("FF Water", 5, "water", (6, 4), "left",
     ["Half the base floods when the pumps stop. They call me because I run a Water deck.", "If anyone asks, you didn't see me."],
     "Nice work. I'd ask for a rematch, but I can hear the pipes.",
     "I'd stay for another, but I should check those pumps."),
    ("FF Flying", 8, "flying", (4, 2), "down",
     ["I joined to see the world. So far I've seen this room and the back of the same guard."],
     "You make getting out of here look easy.",
     "At least something different happened today."),
    ("FF Psychic", 9, "psychic", (5, 6), "up",
     ["Don't shuffle yet. I like seeing what people do before they think the duel's started."],
     "You let me think I was ahead. Well played.",
     "You had a plan. I just wish you'd stuck to it."),
    ("FF Normal", 10, "normal", (11, 4), "down",
     ["We used to get fifteen minutes. Now it's 'until Malinda notices.' Have a seat."],
     "Keep that to yourself. I have to write the others' performance reviews.",
     "A win on my break. Finally, something they can't put on my timesheet."),
    ("Sarah", 3, "lightning", (7, 9), "right",
     ["Everyone remembers the chorus. Nobody remembers who stayed up writing it."],
     "Good ending. I wish I'd written it.",
     "Strong opening. The rest could use a rewrite."),
    ("Shar", 2, "grass", (10, 9), "left",
     ["They asked for something loud. I wrote something quiet enough they'd have to listen."],
     "You knew when to stop pushing. Most people don't.",
     "Don't rush the next one. Take a breath between turns."),
    ("Cam", 6, "fighting", (8, 7), "down",
     ["You can hear the rhythm in a duel. People give it away the moment they get nervous."],
     "I was counting beats. You changed the tempo.",
     "I heard you rush that last turn before I saw the card."),
    ("Phil", 7, "poison", (9, 7), "down",
     ["I used to play for people coming off the ferry. Down here, we mostly play for ourselves."],
     "Good. I was getting tired of playing the same ending.",
     "Come back for another round. The second set's usually better."),
]


# The school replaces the throne room after the credits, not just after winning the duel.
FF_LOUNGE_AFTER_CREDITS = {
    "FF Fire": [
        "The alarm finally stopped. Now we've got a school bell.",
        "First time it rang, I ran to my post. The kids just went to lunch.",
    ],
    "FF Water": [
        "I fixed a leak by the old throne room. Can't have the kids wading to class.",
    ],
    "FF Flying": [
        "I thought this place would empty out. Now I hear kids reciting card rules through the wall.",
    ],
    "FF Psychic": [
        "Malinda asked me to explain odds to her class.",
        "One kid asked what the odds were I'd let him skip homework. I said ask Malinda.",
    ],
    "FF Normal": [
        "I crossed 'throne room' off the duty roster. The new entry just says 'do not interrupt class.'",
    ],
    "Sarah": [
        "They asked me to write a school song. I asked if it could be about getting out early.",
    ],
    "Shar": [
        "I used to lower my voice when Malinda walked past. Now I do it because class is in session.",
    ],
    "Cam": [
        "The rhythm's different now. You hear the bell, then a stampede of kids out of class.",
    ],
    "Phil": [
        "We used to play to guards. The other day, a few kids stayed after class just to listen.",
    ],
}


class LoungeMember(map_npcs.ClubDuellist):
    def interact_object(self, inner_context):
        pd = inner_context.player_data
        cleared = pd.event_flags.get("credits_done")
        lines = FF_LOUNGE_AFTER_CREDITS[self.name] if cleared else self.text
        required = not cleared and self.name in tcg_decks.FF_TABLE_TWO and self.name not in pd.beaten
        map_helpers.dialogue_duel(self, inner_context, lines, name_text=self.name,
                                  profile_image=self.portrait, player_won_text=self.won,
                                  player_lost_text=self.lost, mandatory=required)


def _member(name, row, portrait, cell, facing, lines, won, lost):
    return type("Ff" + "".join(c for c in name if c.isalnum()), (LoungeMember,), dict(
        name=name, sprite_sheet="gb3", sprite_row=row, portrait_file="ff/%s.png" % portrait, tile=cell,
        facing=facing, text=lines, won=won, lost=lost, __module__=__name__))


FF_NPCS = [_member(*m) for m in FF_MEMBERS]


def table_two_beaten(pd):
    return all(n in pd.beaten for n in tcg_decks.FF_TABLE_TWO)


class FfLoungeBackDoor:
    """The door on the right: locked until the singers at the second table are beaten."""
    def __init__(self):
        self.rect = pygame.Rect(13 * T, 6 * T, T, T)

    def step_on(self, inner_context):
        if inner_context.map_input_lock:
            return
        if table_two_beaten(inner_context.player_data):
            pc = inner_context.player_character
            pc.rect.x, pc.rect.y = 4 * T, 7 * T
            pc.facing_direction = "up"
            pc.map_exit_change_facing()
            map_helpers.reload_map(inner_context, FfMirrorRoom)
            return
        pc = inner_context.player_character
        pc.rect.x -= T
        pc.facing_direction = "left"
        pc.map_exit_change_facing()
        left = [n for n in tcg_decks.FF_TABLE_TWO if n not in inner_context.player_data.beaten]
        _say(inner_context, ["The door is locked. The singers at the second table keep looking at it and "
                             "giggling. (Still to beat: %s.)" % ", ".join(left)])


class FfLounge:
    def __init__(self):
        self.bg_image, self.obstacles = _room("ff lounge.png", LOUNGE)
        self.step_triggers = [FfLoungeToOutside, FfLoungeBackDoor]
        self.npcs = list(FF_NPCS)


# ---------------------------------------------------------------- the mirror room
MIRROR = [
    "##########",
    "##########",
    "##########",
    "##########",
    "##########",
    "#........#",
    "#........#",
    "#........#",
    "####EE####",
]
MIRROR_OPEN = [
    "##########",
    "##########",
    "##########",
    "##########",
    "####EE####",
    "#........#",
    "#........#",
    "#........#",
    "####EE####",
]
MIRROR_LINE = 4          # the ledge row: a cell at row y shows up at row 2 * 4 - y
DELAY = 30               # frames the reflection lags behind (half a second)
REMATCH_CELL = (7, 5)


def player_portrait(flipped=False):
    import hero
    img = hero.portrait(PD)
    return pygame.transform.flip(img, True, False) if flipped else img


def mirror_name(pd):
    return "Mirror %s" % pd.player_name


# frame swaps between the player's frames and the reflection's: up and down change places
SWAP = {0: 3, 1: 4, 2: 5, 3: 0, 4: 1, 5: 2, 6: 6, 7: 7, 8: 8, 9: 9}


class _MirrorSprite(characters.NPC):
    """Every frame, before it is drawn, it notes where the player is and stands where the player
    was DELAY frames ago, flipped over the mirror line (only while that is behind the glass)."""
    def __init__(self, frames):
        super().__init__(-T * 4, -T * 4, frames, "down")
        self.history = []

    def walk_in_place(self):
        pass

    def draw(self, surface, cx, cy, inner_context):
        pc = inner_context.player_character
        try:
            k = [id(f) for f in pc.anim_frames].index(id(pc.image))
        except ValueError:
            k = 1
        self.history.append((pc.rect.x, pc.rect.y, k))
        x, y, k = self.history.pop(0) if len(self.history) > DELAY else self.history[0]
        ry = 2 * MIRROR_LINE * T - y
        self.rect.x = x
        self.rect.y = ry if T <= ry <= 3 * T else -T * 4
        self.image = self.anim_frames[SWAP[k]]
        super().draw(surface, cx, cy, inner_context)


class Reflection:
    """The player's reflection behind the glass (drawn like an NPC)."""
    name = "Mirror"

    def __init__(self):
        import hero
        self.sprite = _MirrorSprite(hero.sprites(PD))
        self.rect = self.sprite.rect

    def interact_object(self, inner_context):
        mirror_duel(inner_context)


class MirrorRematch(map_npcs.ClubDuellist):
    """After the first win the reflection steps out by the glass and offers rematches."""
    name = "Mirror"
    sprite_row = 0              # set to the protagonist's row in __init__
    tile = REMATCH_CELL
    facing = "down"
    portrait_cell = None

    def __init__(self):
        import hero
        self.sprite_row = hero.HEROES[hero.kind(PD)]["row"]
        super().__init__()

    def interact_object(self, inner_context):
        mirror_rematch(inner_context, self)


class Glass:
    """Each cell of the mirror's ledge: A on it talks to the reflection."""
    def __init__(self, x):
        self.rect = pygame.Rect(x * T, MIRROR_LINE * T, T, T)

    def interact_object(self, inner_context):
        if not flag("ff_mirror"):
            mirror_duel(inner_context)


GLASS = [type("FfGlass%d" % x, (Glass,), {"__init__": (lambda x: lambda self: Glass.__init__(self, x))(x)})
         for x in range(1, 9)]


class FfMirrorRoom:
    def __init__(self):
        opened = flag("ff_mirror")
        picture = "ff mirror room open.png" if opened else "ff mirror room.png"
        self.bg_image, self.obstacles = _room(picture, MIRROR_OPEN if opened else MIRROR)
        self.step_triggers = [FfMirrorToLounge] + ([FfMirrorToThrone] if opened else [])
        self.interact_object_triggers = [] if opened else list(GLASS)
        self.npcs = [MirrorRematch] if opened else [Reflection]


def mirror_duel(inner_context):
    pd = inner_context.player_data
    if not pd.deck:
        _say(inner_context, ["(You don't have a deck yet!)"])
        return
    name, face = mirror_name(pd), player_portrait(flipped=True)
    g = Gauntlet(inner_context)
    g.steps.append(g.say("Your deck is my deck, my deck is your deck! Dare you challenge... yourself?", name, face))

    def after(gt, result):
        if result == "win":
            pd.event_flags["ff_mirror"] = True
            gt.insert([gt.say("You won, but also you lost. I'm satisfied. Go ahead, our leader is waiting.", name, face),
                       gt.say("I can't reward you with any cards, but if we fight again, I'll let you choose my "
                              "deck.", name, face),
                       ("call", lambda _g: _open_mirror(inner_context)),
                       gt.say("The mirror slides aside, showing the way to the next room.")])
        else:
            gt.insert([gt.say("I knew every move you'd make. They're my moves too, after all.", name, face)])

    g.steps.append(("duel", dict(name=name, deck=dict(pd.deck), difficulty="hard", portrait=face, after=after)))
    g.start()


def _open_mirror(inner_context):
    pc = inner_context.player_character
    x, y, facing = pc.rect.x, pc.rect.y, pc.facing_direction
    map_helpers.reload_map(inner_context, FfMirrorRoom)
    pc.rect.x, pc.rect.y, pc.facing_direction = x, y, facing
    pc.map_exit_change_facing()


def mirror_rematch(inner_context, npc):
    pd = inner_context.player_data
    if not pd.deck:
        _say(inner_context, ["(You don't have a deck yet!)"])
        return
    name, face = mirror_name(pd), player_portrait(flipped=True)
    g = Gauntlet(inner_context)
    g.steps.append(g.say("Another mirror match? So boring. Here, let's spice things up a bit.", name, face))
    options = [("Your deck", "mine")] + [(title, key) for key, (title, _d) in tcg_decks.STARTERS.items()]
    options.append(("Never mind", None))

    def after_for(which):
        def after(gt, result):
            if which != "mine":
                gt.insert([gt.say("Well that was... different. Not sure how I feel about it.", name, face)])
            elif result == "win":
                gt.insert([gt.say("You won, but also you lost. Same as always.", name, face)])
            else:
                gt.insert([gt.say("I knew every move you'd make. They're my moves too, after all.", name, face)])
        return after

    def answer(gt, which):
        if not which:
            return
        deck = dict(pd.deck) if which == "mine" else dict(tcg_decks.STARTERS[which][1])
        gt.insert([("duel", dict(name=name, deck=deck, difficulty="hard", portrait=face, after=after_for(which)))])

    g.steps.append(("choice", "Which deck will your opponent use?", options, answer))
    g.start(npc)


# ---------------------------------------------------------------- the throne room
THRONE = [
    "###########",
    "###########",
    "#..#...#..#",
    "#..#...#..#",
    "#.........#",
    "#.........#",
    "#.........#",
    "####...####",
    "####EEE####",
]
MALINDA_CELL = (5, 2)


class Malinda(map_npcs.ClubDuellist):
    name = "Malinda"
    sprite_sheet = "gb3"
    sprite_row = 1
    portrait_file = "neo/malinda.png"      # the user's redraw of her portrait
    tile = MALINDA_CELL
    facing = "down"

    def interact_object(self, inner_context):
        malinda_duel(inner_context, self)


class FfThroneRoom:
    def __init__(self):
        self.bg_image, self.obstacles = _room("ex cards lobby.png", THRONE)
        self.step_triggers = [FfThroneToMirror]
        import ending
        self.npcs = ending.room_npcs() if flag("malinda_beaten") else [Malinda]
        if not flag("malinda_beaten") and flag("rolando_throne_arrived"):
            self.npcs.append(ending.ThroneRolando)
        if flag("credits_done"):                        # the post-game: Malinda's school
            import postgame
            postgame.classroom(self)


class WalkAway:
    """Malinda walks out down the middle and is gone."""
    def __init__(self, inner_context, npc):
        self.ic = inner_context
        self.npc = npc
        self.cells = 0
        self.done = False

    def active(self):
        return not self.done

    def render(self, event_list):
        sp = self.npc.sprite
        if self.cells >= 6 and not sp.pixels_remaining:
            npcs = self.ic.current_npcs.current_npcs
            if self.npc in npcs:
                npcs.remove(self.npc)
            obstacles = self.ic.collision_manager.obstacles
            for i, r in enumerate(list(obstacles)):
                if r is sp.rect:
                    del obstacles[i]
            self.done = True
            return
        if not sp.pixels_remaining:
            # step round the player if they stand in the way
            pc = self.ic.player_character
            nxt = sp.rect.move(0, T)
            sp.cutscene_walk("left" if nxt.colliderect(pc.rect) and sp.rect.x == pc.rect.x else "down")
            self.cells += 1
        sp.move_npc(4)


def malinda_duel(inner_context, npc):
    pd = inner_context.player_data
    face = npc.portrait
    g = Gauntlet(inner_context)
    import ending
    # A save opened directly inside the room may not have crossed the mirror entrance.
    g.steps += ending.throne_rolando_steps(g, inner_context)
    if not pd.event_flags.get("malinda_talked"):
        pd.event_flags["malinda_talked"] = True
        g.steps.append(g.say("So you've finally arrived. I've been expecting you.", "Malinda", face))
    g.steps.append(g.say("Last time was just a fluke. This time, I'm sure to win!", "Malinda", face))
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS["Malinda"]

    def after(gt, result):
        if result != "win":
            pd.coins += tcg_decks.loss_coins()
            return
        first = not pd.event_flags.get("malinda_beaten")
        pd.coins += tcg_decks.win_coins("Malinda", rematch=not first, pd=pd)
        if not first:
            gt.insert([gt.say("You won the rematch!", "Malinda", face)])
            return
        pd.event_flags["malinda_beaten"] = True
        before = int(pd.event_flags.get("ex_cards", 0) or 0)
        pd.event_flags["ex_cards"] = before + 4
        import player
        player.sync_ex_cards(pd)
        if before + 4 >= 8:
            pd.event_flags["ex_all"] = True
        have = ("%s now has all 8." % pd.player_name) if before + 4 >= 8 else ""
        gt.insert([gt.say("No! This can't be! I lost at a children's card game! The one thing I based my entire "
                          "life around!", "Malinda", face),
                   gt.say("...", "Malinda", face),
                   gt.say("Oh my gosh, what am I doing with my life?", "Malinda", face),
                   gt.say("I dropped out of college for THIS?", "Malinda", face),
                   gt.say("Maybe it's not too late to finish that teaching degree...", "Malinda", face),
                   ("overlay", lambda: _Pause(40)),
                   ("overlay", lambda: WalkAway(inner_context, npc)),
                   ("call", lambda _g: audio.jingle("victory")),
                   ("overlay", lambda: _Pause(90)),
                   gt.say(("%s obtained 4 Pokemon-ex cards! %s" % (pd.player_name, have)).strip())]
                  + ([("call", lambda g2: __import__("ending").start_after_malinda(g2, inner_context))]
                     if pd.event_flags.get("ex_all") else []))

    # The story confrontation is mandatory once the player speaks to her.
    duel_face = characters.load_portrait_file("neo/malinda_throne.png")
    g.steps.append(("duel", dict(name="Malinda", deck=deck, difficulty=difficulty, portrait=duel_face,
                                 after=after, achievement_encounter="malinda_final")))
    g.start(npc)


class _Pause:
    def __init__(self, frames):
        self.left = frames

    def render(self, event_list):
        self.left -= 1

    def active(self):
        return self.left > 0


# ---------------------------------------------------------------- the ways between the rooms
FfOutsideToNeo = _exit("FfOutsideToNeo", ((0, 8), (9, 8)), (8, 6), "down", mapinfo.NeoContinent)
FfOutsideToLounge = _exit("FfOutsideToLounge", ((4, 1), (5, 1)), (6, 10), "up", FfLounge)
FfLoungeToOutside = _exit("FfLoungeToOutside", ((6, 12), (7, 12)), (4, 2), "down", FfBaseOutside)
FfMirrorToLounge = _exit("FfMirrorToLounge", ((4, 8), (5, 8)), (12, 6), "left", FfLounge)
class FfMirrorToThrone(_exit("FfMirrorToThroneBase", ((4, 4), (5, 4)), (5, 7), "up", FfThroneRoom)):
    def step_on(self, inner_context):
        super().step_on(inner_context)
        import ending
        ending.begin_throne_arrival(inner_context)

FfThroneToMirror = _exit("FfThroneToMirror", ((4, 8), (6, 8)), (4, 5), "down", FfMirrorRoom)

ROOMS = [FfBaseOutside, FfLounge, FfMirrorRoom, FfThroneRoom]
