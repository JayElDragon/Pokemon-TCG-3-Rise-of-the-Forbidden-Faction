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
        won = ("I still look up when that bell rings. You didn't." if cleared and self.name == "FF Fire"
               else self.won)
        map_helpers.dialogue_duel(self, inner_context, lines, name_text=self.name,
                                  profile_image=self.portrait, player_won_text=won,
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
        _say(inner_context, ["The singers at the second table won't let you through until you beat all four.",
                             "Still to beat: %s." % ", ".join(left)])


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


class ProJerry(map_npcs.ClubDuellist):
    """Optional postgame cameo, matching the sprite in the credits."""
    name = "ProJerry"
    sprite_row = 64
    portrait_file = "projerry.png"
    tile = (2, 5)
    facing = "right"

    def interact_object(self, inner_context):
        map_helpers.dialogue_duel(
            self, inner_context,
            ["I filmed a duel with Timmy.",
             "You'll see it as soon as I figure out how to edit out the duel."],
            name_text=self.name, profile_image=self.portrait, duel=False)


class ProJerryEarly(ProJerry):
    """Meet ProJerry while the Challenge Hall is open early in the story."""
    tile = (3, 12)

    def interact_object(self, inner_context):
        map_helpers.dialogue_duel(
            self, inner_context,
            ["I'm ProJerry. I film duels here.",
             "The best ones are over before I remember to hit record."],
            name_text=self.name, profile_image=self.portrait, duel=False)


class FfMirrorRoom:
    def __init__(self):
        opened = flag("ff_mirror")
        picture = "ff mirror room open.png" if opened else "ff mirror room.png"
        self.bg_image, self.obstacles = _room(picture, MIRROR_OPEN if opened else MIRROR)
        self.step_triggers = [FfMirrorToLounge] + ([FfMirrorToThrone] if opened else [])
        self.interact_object_triggers = [] if opened else list(GLASS)
        self.npcs = [MirrorRematch] if opened else [Reflection]
        if opened and flag("credits_done"):
            self.npcs.append(ProJerry)


def mirror_duel(inner_context):
    pd = inner_context.player_data
    if not pd.deck:
        _say(inner_context, ["(You don't have a deck yet!)"])
        return
    name, face = mirror_name(pd), player_portrait(flipped=True)
    g = Gauntlet(inner_context)
    g.steps.append(g.say("I copied your deck. I couldn't copy what you'd do with it.", name, face))

    def after(gt, result):
        if result == "win":
            pd.event_flags["ff_mirror"] = True
            gt.insert([gt.say("I knew your cards. You still caught me off guard. Go on. Malinda's waiting.", name, face),
                       ("call", lambda _g: _open_mirror(inner_context)),
                       gt.say("The mirror slides aside, showing the way to the next room.")])
        elif result == "draw":
            gt.insert([gt.say("Same deck. Same result. Want to try that again?", name, face)])
        else:
            gt.insert([gt.say("I only copied your cards. The rest was me.", name, face)])

    g.steps.append(("duel", dict(name=name, deck=dict(pd.deck), difficulty="hard", portrait=face, after=after,
                                 achievement_encounter="reflection")))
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
    g.steps.append(g.say("Back for another? Pick my deck this time.", name, face))
    options = [("Your deck", "mine")] + [(title, key) for key, (title, _d) in tcg_decks.STARTERS.items()]
    options.append(("Never mind", None))

    def after_for(which):
        def after(gt, result):
            if result == "draw":
                gt.insert([gt.say("A draw. At least we both found something to rethink.", name, face)])
            elif which != "mine":
                gt.insert([gt.say("Different deck, different game. Pick another one whenever you want.", name, face)])
            elif result == "win":
                gt.insert([gt.say("I had the same cards. You played them better.", name, face)])
            else:
                gt.insert([gt.say("I only copied your cards. The rest was me.", name, face)])
        return after

    def answer(gt, which):
        if not which:
            return
        deck = dict(pd.deck) if which == "mine" else dict(tcg_decks.STARTERS[which][1])
        gt.insert([("duel", dict(name=name, deck=deck, difficulty="hard", portrait=face, after=after_for(which),
                                 achievement_encounter="reflection"))])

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
    g.steps.append(g.say("You left the Dome with those cards. You're not leaving here with them.", "Malinda", face))
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS["Malinda"]

    def after(gt, result):
        if result != "win":
            pd.coins += tcg_decks.loss_coins()
            if result == "lose" and not pd.event_flags.get("malinda_beaten"):
                scene = MalindaBadEnding(inner_context.screen)

                def leave_ending(_g):
                    if scene.retry:
                        # Same safe arrival tile as walking back through the throne-room exit.
                        pc = inner_context.player_character
                        exit_to_mirror = FfThroneToMirror()
                        pc.rect.topleft = exit_to_mirror.new_x, exit_to_mirror.new_y
                        pc.facing_direction = exit_to_mirror.facing_direction
                        pc.map_exit_change_facing()
                        map_helpers.reload_map(inner_context, FfMirrorRoom, transition=False)
                        map_helpers.autosave(inner_context)
                    else:
                        map_helpers.autosave(inner_context)
                        inner_context.phase_handler.set_game_phase("quit_title")

                gt.insert([("overlay", lambda: scene), ("call", leave_ending)])
            elif result == "draw":
                gt.insert([gt.say("Neither of us won. Those cards aren't going anywhere.", "Malinda", face)])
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
        gt.insert([gt.say("What have I been doing all this time?", "Malinda", face),
                   gt.say("This game is all I've ever known. I love it. I always have.", "Malinda", face),
                   gt.say("And I went around taking clubs away from people who loved it just as much as I did.",
                          "Malinda", face),
                   ("overlay", lambda: _Pause(60)),
                   gt.say("I used to love teaching people how to play. Maybe I should start there.",
                          "Malinda", face),
                   ("overlay", lambda: _Pause(40)),
                   ("overlay", lambda: WalkAway(inner_context, npc)),
                   ("call", lambda _g: audio.jingle("victory")),
                   ("overlay", lambda: _Pause(90)),
                   gt.say(("%s obtained 4 Pokemon-ex cards! %s" % (pd.player_name, have)).strip())]
                  + ([("call", lambda g2: __import__("ending").start_after_malinda(g2, inner_context))]
                     if pd.event_flags.get("ex_all") else []))

    # The story confrontation is mandatory once the player speaks to her.
    duel_face = characters.load_portrait_file("neo/malinda_throne.png")
    def duel_step():
        return ("duel", dict(name="Malinda", deck=deck, difficulty=difficulty, portrait=duel_face,
                             after=after, achievement_encounter="malinda_final",
                            extra=dict(speech_profile="malinda_final")))

    g.steps.append(duel_step())
    g.start(npc)


class MalindaBadEnding:
    """A what-if, drawn over the map. Never remove cards or change story flags."""
    LINES = (
        "With all eight Pokemon-ex cards, Malinda became unbeatable.",
        "One by one, the remaining Clubs fell to the Forbidden Faction. The Pokemon Dome was the last to close.",
        "The tournaments stopped. The crowds went home. The tables stayed empty.",
        "When the Dome reopened, there was only one table.",
        "Rolando was the last to challenge her.",
        "Malinda finally had what she wanted: a world where no one could beat her.",
        "And no one was left to try.",
    )
    HOLD = (40, 100, 72, 168, 398, 145, 45)
    RETRY_PAUSE = 75
    ROLANDO_DEPARTURE = 305
    ROLANDO_FAREWELL = "Rolando had lost, too. He left without a word."
    W, H = 640, 576

    def __init__(self, screen):
        import ui
        self.screen = screen
        self.index, self.frame = 0, 0
        self.retry, self.done = False, False
        self.dialogue = ui.Dialogue(screen, self.LINES[0])
        self.menu = ui.OverworldChoice(screen, [("Yes", True), ("No", False)],
                                       "Would you like to try again?")
        bg, _ = _room("ex cards lobby.png", THRONE)
        self.throne = pygame.Surface((self.W, 370)).convert()
        self.throne.fill((0, 0, 0))
        dx = (self.W - bg.get_width()) // 2
        self.throne.blit(bg, (dx, -20))
        malinda = Malinda().sprite
        self.throne.blit(malinda.image, (dx + malinda.rect.x,
                                        malinda.rect.y - 20 - max(0, malinda.image.get_height() - T)))
        self.empty_dome = mapinfo.PokemonDomeEntrance().bg_image
        island = mapinfo.TcgIsland()
        self.island = pygame.transform.scale(island.bg_image, (416, 374)).convert()
        self.clubs = [entry().rect.center for entry in island.step_triggers
                      if entry.__name__.endswith("ClubOverworldEntrance")]
        self.dome = mapinfo.PokemonDomeOverworldEntrance().rect.center
        self.island_size = island.bg_image.get_size()
        self.card = pygame.transform.scale(
            pygame.image.load(os.path.join("assets", "cardback.png")).convert_alpha(), (32, 44))
        self.shade = pygame.Surface((self.W, 370)).convert()
        self.shade.fill((8, 4, 15))
        self.last_table = self._last_table(malinda)
        import ending
        self.rolando = ending.ThroneRolando().sprite
        self.deck_art = pygame.transform.scale(self.card, (18, 24))
        self.sad_emote = self._sad_emote()
        self.prize_art = pygame.transform.scale(self.card, (76, 104))
        self.empty_prize = pygame.Surface((76, 104), pygame.SRCALPHA)
        pygame.draw.rect(self.empty_prize, (172, 150, 123, 100), (1, 1, 74, 102), 3)

    @staticmethod
    def _sad_emote():
        """An overworld-style expression, independent of Rolando's sprite sheet."""
        pixels = (
            "....######....",
            "..##oooooo##..",
            ".#oooooooooo#.",
            "#oooooooooooo#",
            "#ooooooooo##o#",
            "#ooo##ooo#ooo#",
            "#ooo##oo#oooo#",
            "#ooooooo#oooo#",
            "#ooo##oo#oooo#",
            "#ooo##ooo#ooo#",
            ".#oooooooo##.#",
            "..##oooooo##..",
            "....#oo###....",
            ".....##.......",
        )
        palette = {"#": (29, 28, 50), "o": (230, 229, 244)}
        mark = pygame.Surface((56, 56), pygame.SRCALPHA)
        for y, row in enumerate(pixels):
            for x, c in enumerate(row):
                if c in palette:
                    pygame.draw.rect(mark, palette[c], (4 * x, 4 * y, 4, 4))
        return mark

    @staticmethod
    def _beat(frame, start, length):
        return min(1.0, max(0.0, (frame - start) / length))

    def _rolando_at(self, art, x, bottom, direction, frames=None):
        view = getattr(self.rolando, "facing_" + direction)
        if frames is not None:
            walk = "walking_%s_%d" % (direction, 1 + (frames // 10) % 2)
            view = (getattr(self.rolando, walk, None)
                    or getattr(self.rolando, "walking_" + direction, None)
                    or view)
        art.blit(view, (x, bottom - view.get_height()))

    def _last_prize(self, art, t):
        # The rest of the duel is an ellipsis; this inserts just its last move.
        import ui
        art.fill((21, 15, 28))
        pygame.draw.rect(art, (64, 40, 45), (38, 36, 564, 304))
        pygame.draw.rect(art, (182, 130, 86), (42, 40, 556, 296), 4)
        pygame.draw.rect(art, (30, 62, 56), (54, 52, 532, 272))
        for i in range(3):
            art.blit(self.empty_prize, (110 + i * 94, 109))
        pygame.draw.line(art, (81, 114, 91), (76, 235), (563, 235), 2)
        for y in (247, 243, 239):
            art.blit(self.deck_art, (504, y))
        label = ui.render_dialogue_line("LAST PRIZE", (231, 206, 169))
        art.blit(label, (art.get_width() // 2 - label.get_width() // 2, 59))
        # Hold while the last Prize is still on the board, then lift it toward Malinda.
        k = self._beat(t, 66, 66)
        k = k * k * (3 - 2 * k)
        x, y = round(298 + 136 * k), round(109 - 108 * k)
        if k < 1:
            pygame.draw.rect(art, (12, 18, 23), (x + 6, y + 7, 76, 104))
            art.blit(self.prize_art, (x, y))
        self.shade.set_alpha(round(255 * max(1 - self._beat(t, 0, 20), self._beat(t, 151, 26))))
        art.blit(self.shade, (0, 0))

    def _last_table(self, malinda):
        # Rearrange the real Dome tiles in a private shot; the playable map is never modified.
        dome = pygame.image.load(os.path.join("assets", "maps", "pokemon dome interior.png")).convert()
        panel = pygame.Surface((160, 92)).convert()
        panel.blit(dome, (0, 0), (48, 3, 160, 92))
        tile = dome.subsurface((112, 72, 8, 8))
        for y in range(65, 92, 8):
            for x in range(0, 160, 8):
                panel.blit(tile, (x, y))
        panel = pygame.transform.scale(panel, (self.W, 368)).convert()
        colour = pygame.Surface(panel.get_size()).convert()
        colour.fill((158, 144, 167))
        panel.blit(colour, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        # The Faction banner covers the old central podium.
        pygame.draw.polygon(panel, (28, 10, 22), [(270, 14), (370, 14), (370, 98), (320, 118), (270, 98)])
        pygame.draw.polygon(panel, (97, 29, 49), [(274, 18), (366, 18), (366, 95), (320, 111), (274, 95)])
        crest = pygame.image.load(os.path.join("assets", "maps", "FF logo.png")).convert_alpha()
        panel.blit(pygame.transform.scale(crest, (48, 48)), (296, 32))
        pygame.draw.rect(panel, (16, 12, 28), (263, 10, 114, 8))
        # Malinda occupies the far seat. The facing chair stays empty.
        panel.blit(malinda.facing_down, (288, 101))
        table = pygame.transform.rotate(dome.subsurface((64, 80, 32, 56)), 90)
        table = pygame.transform.scale(table, (224, 104))
        panel.blit(table, (208, 154))
        pygame.draw.rect(panel, (22, 14, 22), (291, 264, 58, 56))
        pygame.draw.rect(panel, (101, 69, 57), (297, 268, 46, 42))
        pygame.draw.rect(panel, (185, 146, 105), (301, 273, 38, 6))
        pygame.draw.rect(panel, (74, 47, 47), (299, 299, 42, 9))
        pygame.draw.rect(panel, (30, 18, 28), (296, 314, 8, 9))
        pygame.draw.rect(panel, (30, 18, 28), (336, 314, 8, 9))
        small = pygame.transform.scale(self.card, (16, 22))
        for i in range(8):
            panel.blit(small, (244 + 20 * i, 185 + 3 * (i % 2)))
        return panel

    def active(self):
        return not self.done

    def _paint(self, target):
        target.fill((0, 0, 0))
        if self.index >= 6:
            return
        art = target.subsurface(((target.get_width() - self.W) // 2, 0, self.W, 370))
        t = self.frame
        if self.index == 0:
            # The four cards on each side converge around Malinda.
            art.blit(self.throne, (0, 0))
            self.shade.set_alpha(max(96, 255 - t * 6))
            art.blit(self.shade, (0, 0))
            for i in range(8):
                d = t - i * 3
                if d < 0:
                    continue
                k = min(1, d / 16)
                x = round(144 + 48 * i + (1 - k) * (-104 if i < 4 else 104)) - 16
                y = round(288 - 24 * k - max(0, 16 - abs(i - 3.5) * 4))
                pygame.draw.rect(art, (165, 104, 193), (x - 2, y - 2, 36, 48), 2)
                art.blit(self.card, (x, y))
        elif self.index == 1:
            x, y = 112, 0
            art.blit(self.island, (x, y))
            self.shade.set_alpha(114)
            art.blit(self.shade, (0, 0))
            iw, ih = self.island_size
            for i, (mx, my) in enumerate(self.clubs + [self.dome]):
                px, py = x + mx * 416 // iw, y + my * 374 // ih
                age = t - 8 - i * 10
                if age >= 0:
                    color = (224, 123, 143) if age >= 7 else (255, 210, 155)
                    pygame.draw.rect(art, (20, 10, 31), (px - 13, py - 13, 26, 26))
                    pygame.draw.line(art, color, (px - 8, py - 8), (px + 8, py + 8), 4)
                    pygame.draw.line(art, color, (px + 8, py - 8), (px - 8, py + 8), 4)
                elif i == len(self.clubs):
                    pygame.draw.rect(art, (224, 190, 100), (px - 12, py - 12, 24, 24), 2)
        elif self.index == 2:
            # An empty Dome lobby. The gate comes down, leaving the entry in shadow.
            art.blit(self.empty_dome, (0, 0))
            gate = min(72, max(0, (t - 12) * 2))
            if gate:
                pygame.draw.rect(art, (30, 28, 44), (256, 0, 128, gate))
                for row in range(0, gate, 8):
                    pygame.draw.line(art, (65, 58, 72), (260, row), (379, row), 2)
                pygame.draw.rect(art, (102, 79, 91), (256, gate - 4, 128, 4))
            self.shade.set_alpha(min(195, 82 + t))
            art.blit(self.shade, (0, 0))
            if 43 <= t < 71:
                for i in range(9):
                    px = 262 + i * 13 + (-1 if i % 2 else 1) * (t - 43) // 2
                    py = 68 + (t - 43) // 2 + (i % 3) * 4
                    pygame.draw.rect(art, (86, 75, 90), (px, py, 3, 3))
        elif self.index == 3:
            art.blit(self.last_table, (0, 0))
            # Walk from the entrance, quietly take the seat, and put the deck down.
            approach = self._beat(t, 12, 82)
            bottom = round(380 - 49 * approach)
            x = round(422 - 134 * approach)
            self._rolando_at(art, x, bottom, "up", t if 12 <= t < 94 else None)
            # The deck appears on the tabletop only after Rolando reaches the chair.
            if t >= 105:
                settle = round(5 * (1 - self._beat(t, 105, 10)))
                art.blit(self.deck_art, (312, 225 - settle))
            self.shade.set_alpha(round(255 * self._beat(t, 150, 18)))
            art.blit(self.shade, (0, 0))
        elif self.index == 4:
            if t < 46:
                return
            if t < 224:
                self._last_prize(art, t - 46)
                return
            art.blit(self.last_table, (0, 0))
            # Back in the room, Rolando gathers the deck. The chair empties as he leaves the aisle.
            exit_age = t - 224
            walk = self._beat(exit_age, 81, 81)
            x = round(288 + 132 * walk)
            bottom = round(331 + 66 * walk)
            if walk < 1:
                self._rolando_at(art, x, bottom, "up" if exit_age < 71 else "down",
                                 exit_age if exit_age >= 81 else None)
                if 50 <= exit_age < 113:
                    age = exit_age - 50
                    emote = self.sad_emote.copy()
                    emote.set_alpha(round(255 * min(self._beat(age, 0, 8),
                                                    1 - self._beat(age, 50, 13))))
                    # Brief upward pop; keep it above his head for the first steps away.
                    art.blit(emote, (x + 4, bottom - 111 - round(8 * self._beat(age, 0, 16))))
            # Fade the deck out in place as he gathers it. Never attach it to the sprite.
            if exit_age < 66:
                deck = self.deck_art.copy()
                deck.set_alpha(round(255 * (1 - self._beat(exit_age, 49, 17))))
                art.blit(deck, (312, 225))
            self.shade.set_alpha(round(255 * (1 - self._beat(exit_age, 0, 24))))
            art.blit(self.shade, (0, 0))
        else:
            art.blit(self.last_table, (0, 0))
            # Let the empty chair sit in frame; there is no celebration.
            self.shade.set_alpha(31 + min(116, max(0, t - 108) * 4))
            art.blit(self.shade, (0, 0))

    def render(self, event_list):
        import map_fx
        import ui
        map_fx.apply(self.screen, self._paint)
        self.frame += 1
        if self.index == 4 and self.frame == self.ROLANDO_DEPARTURE:
            self.dialogue = ui.Dialogue(self.screen, self.ROLANDO_FAREWELL)
        if self.index == len(self.LINES):
            if self.frame <= self.RETRY_PAUSE:
                return
            self.menu.render(event_list if self.frame > self.RETRY_PAUSE + 1 else [])
            if not self.menu.active():
                self.retry, self.done = bool(self.menu.result), True
            return
        if self.frame < self.HOLD[self.index]:
            # Let the black cut breathe before the line about Rolando appears.
            if not (self.index == 4 and self.frame < 46):
                self.dialogue.display_text()
            return
        self.dialogue.render(event_list)
        if not self.dialogue.check_remaining_text():
            self.index += 1
            self.frame = 0
            if self.index < len(self.LINES):
                self.dialogue = ui.Dialogue(self.screen, self.LINES[self.index])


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
