"""The post-game (ending_story.md, sections 8 and 9), once the credits have rolled (credits_done):

    FF throne room     Malinda's school: the old base's throne room made into a cosy classroom, the
                       blackboard ("Lesson 1: Forbidden cards are FORBIDDEN") on the back wall, desks,
                       three children and King Vanillicci. Duel her as often as you like, with any deck: her teacher deck is
                       the strongest in the game ("Malinda (Teacher)", hard). Each win gives boosters;
                       the first one also gets a word from Vanillicci.
    Lakeside Hall      open at last: the Troopers, one after another (Red, Blue, Yellow Trooper), then
                       the Pink Trooper with a Doontsch! from the back stairs. Their decks have no limit on
                       forbidden cards. On the Neo map, the tent's name box gets a colour-cycling border.
    Imakooky?'s tent   his first post-game line, once.

Unlimited mode and the Grand Master level live in options.py; New Game+ in start_menu.py and main.py.

Flags: malinda_rematch (first win over the teacher), ranger_red, ranger_blue, ranger_yellow,
god_imakooky, imakooky_back.
The Troopers: Pokemon Prism's Palette Patroller sprite in their colours, the user's Gemini portraits.
"""
import os

import pygame

import audio
import characters
import map_helpers
import map_npcs
import mapinfo
import tcg_decks
from projerry import ProJerryClassroom
from gauntlet import Gauntlet

T = 64
TEACHER = "Malinda (Teacher)"     # her deck in tcg_decks.NPC_DECKS; on the duel table she is "Malinda"


def done(pd):
    return bool(pd and pd.event_flags.get("credits_done"))


# ---------------------------------------------------------------- the FF throne room: the class
BOARD_AT = (48, 6, 80, 30)        # the blackboard on the back wall, in the picture's own pixels
DESKS = [(2, 4), (4, 4), (6, 4), (8, 4)]   # cells; each pupil sits on the cell below theirs
PLANTS = [(1, 5), (1, 6), (9, 5), (9, 6)]  # the potted plants in the front corners


def classroom(room):
    """Called by ff_base.FfThroneRoom once the credits have rolled: Malinda's school, a cosy
    classroom on the throne room's layout (tools/school_map.py draws the picture)."""
    img = pygame.image.load(os.path.join("assets", "maps", "malinda school.png"))
    room.bg_image = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
    room.obstacles = list(room.obstacles) + [pygame.Rect(x * T, y * T, T, T) for x, y in DESKS + PLANTS]
    room.npcs = list(CLASS)


class Teacher(map_npcs.ClubDuellist):
    name = "Malinda"
    sprite_sheet = ("hd", "malinda_teacher_hd")    # the user's drawing (tools/teacher_sprite_user.py)
    portrait_file = "neo/malinda_teacher.png"     # the user's teacher portrait
    tile = (5, 2)
    facing = "down"

    def interact_object(self, inner_context):
        teacher_duel(inner_context, self)


class ClassroomRolando(map_npcs.ClubDuellist):
    name = "Rolando"
    portrait_file = "neo/rolando.png"
    tile = (8, 6)        # off the aisle, to the side of the pupils
    facing = "left"
    first_clear = "rolando_classroom_beaten"

    def interact_object(self, inner_context):
        pd = inner_context.player_data
        if not done(pd):
            return
        g = Gauntlet(inner_context)
        face = self.portrait
        say = lambda t: g.say(t, self.name, face)
        if pd.event_flags.get(self.first_clear):
            g.steps.append(say("Malinda said I should pay more attention to the turns I win. Want to give me one to study?"))
        elif pd.event_flags.get("rolando_classroom_challenged"):
            g.steps.append(say("Back for another round? I found the turn I'd play differently."))
        else:
            g.steps += [say("Oh, hey. No, I'm not enrolled. I came to ask Malinda one question."),
                        say("She answered it by asking me three more. I've been coming back ever since."),
                        say("Remember when I used to jump out and challenge you? This time you get to say no."
                            if pd.beaten.get("Rolando") else
                            "I was going to ask Malinda to play, but she's teaching. Got time for a duel?")]

        if not pd.deck:
            g.steps.append(g.say("(You don't have a deck yet!)"))
            g.start(self)
            return

        def after(gt, result):
            if result == "draw":
                gt.insert([say("A draw. Well, that's one way to come away with more questions.")])
                return
            if result != "win":
                coins = tcg_decks.loss_coins(pd)
                pd.coins += coins
                steps = [say("I used to stop thinking the moment I got ahead. That's the habit I've been working on."),
                         say("If you come back, I want to see what you'd change.")]
            else:
                first = not pd.event_flags.get(self.first_clear)
                pd.event_flags[self.first_clear] = True
                coins = tcg_decks.win_coins(self.name, rematch=not first, pd=pd, role="secret")
                pd.coins += coins
                steps = ([say("I came here thinking I needed stronger cards. Turns out I needed to get better at losing."),
                          say("Now I've got another question for Malinda. Want to help me figure it out next time?")]
                         if first else [say("I thought I had you there. Show me the turn where you turned it around sometime.")])
            if coins:
                steps.append(gt.say("You received %d coins." % coins))
            gt.insert(steps)

        def answer(gt, accepted):
            if not accepted:
                gt.insert([say("Fair enough. I'm not ambushing you this time.")])
                return
            pd.event_flags["rolando_classroom_challenged"] = True
            difficulty, deck = tcg_decks.RIVAL_CLASSROOM_DECK
            gt.insert([say("Six Prizes. Let's play it all the way through."),
                       ("duel", dict(name=self.name, deck=deck, difficulty=difficulty, portrait=face,
                                     after=after, record_win=False,
                                     achievement_encounter=tcg_decks.RIVAL_CLASSROOM_ENCOUNTER,
                                     extra=dict(title="RIVAL", speech_profile="rolando_classroom")))])

        g.steps.append(("choice", "Duel Rolando?", [("Duel!", True), ("Not now", False)], answer))
        g.start(self)


def _pupil(name, row, cell, facing, line, portrait=None):
    def interact_object(self, inner_context):
        g = Gauntlet(inner_context)
        g.steps.append(g.say(line, name, self.portrait))
        g.start(self)
    return type("Pupil" + "".join(c for c in name if c.isalnum()), (map_npcs.ClubDuellist,), dict(
        name=name, sprite_row=row, portrait_cell=None, portrait_file=portrait, tile=cell, facing=facing,
        interact_object=interact_object, __module__=__name__))


VANILLICCI_LINE = ("I used to be a king, you know. Now I'm a student! Being a student is much more fun. "
                   "Nobody makes you sit on a throne.")
CLASS = [
    Teacher,
    ClassroomRolando,
    ProJerryClassroom,
    _pupil("Pupil Timmy", 13, (2, 5), "up", "Lesson one: forbidden cards are forbidden. Lesson two is probably "
                                            "the same thing, but louder.", "neo/timmy.png"),
    _pupil("Pupil Rosa", 14, (6, 5), "up", "Miss Malinda says Energy Removal is a bad word. I wrote it down "
                                           "so I won't forget it!", "neo/rosa.png"),
    _pupil("Pupil Benji", 71, (8, 5), "up", "I'm not even allowed to LOOK at a Gust of Wind. I peeked once. "
                                             "It looked fine.", "neo/benji.png"),
    _pupil("King Vanillicci", 57, (4, 5), "up", VANILLICCI_LINE, "neo/vanillicci.png"),
]


def teacher_duel(inner_context, npc):
    pd = inner_context.player_data
    face = npc.portrait
    g = Gauntlet(inner_context)
    say = lambda t, who="Malinda", p=face: g.say(t, who, p)
    g.steps += [say("You're just in time. The class has heard my side of our last duel."),
                say("Care to show them yours?")]
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS[TEACHER]

    def after(gt, result):
        import tournaments
        if result != "win":
            coins = tcg_decks.loss_coins()
            pd.coins += coins
            steps = [gt.say("Class, that match turned on a single turn. Let's see if you can spot it.", "Malinda", face)]
            if coins:
                steps.append(gt.say("You received %d coins for taking part." % coins))
            gt.insert(steps)
            return
        import economy
        first = not pd.event_flags.get("malinda_rematch")
        coins = tcg_decks.win_coins(TEACHER, rematch=not first, pd=pd, role="secret")
        pd.coins += coins
        steps = [gt.say("Well played. Class, tell me where I went wrong. Be specific.", "Malinda", face),
                 gt.say("You received %d coins!" % coins)]
        if first:
            pd.event_flags["malinda_rematch"] = True
            steps += tournaments.booster_steps(gt, inner_context, economy.FIRST_CLEAR_BOOSTERS["teacher"])
            steps += [gt.say("I spotted it! The part where you lost. Do we get the rest of the day off?",
                             "King Vanillicci", None),
                      gt.say("No.", "Malinda", face)]
        gt.insert(steps)

    def answer(gt, choice):
        if choice == "memory":
            import ending
            gt.insert([say("We can go over that duel again. One condition: don't let Máson take a single Prize."),
                       ending.trophy_rematch(inner_context)])
        elif choice:
            gt.insert([gt.say("Eyes on the board, class. I'll explain my mistakes after the match.", "Malinda", face),
                       ("duel", dict(name="Malinda", deck=deck, difficulty=difficulty, portrait=face, after=after,
                                     achievement_encounter="malinda_teacher",
                                     extra=dict(title="TEACHER", speech_profile="malinda_teacher")))])

    choices = [("Duel!", True)]
    if pd.event_flags.get("m_beaten"):
        import achievements
        if "91" not in achievements.earned():
            choices.append(("Replay Máson duel", "memory"))
    choices.append(("Not now", False))
    g.steps.append(("choice", "Duel Malinda?", choices, answer))
    g.start(npc)


# ---------------------------------------------------------------- the Troopers (Red, Blue and Yellow Trooper, the Pink Trooper)
RANGER_COLOURS = {"Red": (216, 56, 48), "Blue": (48, 96, 216), "Yellow": (232, 192, 40), "God": (176, 120, 232)}
RANGER_FILES = {"Red": "red", "Blue": "blue", "Yellow": "yellow", "God": "pink"}
RANGER_ROW = 86                  # stand-in: the hooded figure of the TCG2 sheet, recoloured
HALL_DOOR = (8, 4)                # on the Neo map
HALL_ARRIVE = (4, 12)
HALL_ENTRY = (4, 13)              # where the Rangers walk in
# The three regular Troopers stay off the central aisle and the stairs to Pink.
SPOTS = {"Red": (2, 8), "Blue": (2, 5), "Yellow": (7, 5), "God": (5, 2)}
RANGER_FACING = {"Red": "right", "Blue": "right", "Yellow": "left"}
UP = [(4, y) for y in range(12, 5, -1)]
PATHS = {"Blue": UP + [(3, 6), (2, 6), SPOTS["Blue"]],
         "Yellow": UP + [(5, 6), (6, 6), (7, 6), SPOTS["Yellow"]]}
HALL = [
    "##########",
    "#........#",
    "#........#",
    "###....###",
    "#........#",
    "#........#",
    "#........#",
    "#.#....#.#",
    "#........#",
    "####..####",
    "...#..#...",
    "..........",
    "..........",
    "....EE....",
]
# Interior rock tiles on the original room art; the perimeter and statues stay.
HALL_CLEARED_ROCKS = {3: (3, 6), 5: (2, 5, 6, 7), 7: (5, 6)}
_tints = {}


def _tint(img, colour):
    """Recolour the coloured pixels of a sprite or portrait to one colour, keeping their light."""
    import numpy as np
    out = img.copy()
    arr = pygame.surfarray.pixels3d(out)
    a = arr.astype(np.int32)
    mx, mn = a.max(axis=2), a.min(axis=2)
    coloured = (mx - mn) > 40
    light = a.mean(axis=2) / 160.0
    for k in range(3):
        ch = np.clip(colour[k] * light, 0, 255).astype(np.uint8)
        arr[:, :, k] = np.where(coloured, ch, arr[:, :, k])
    del arr
    return out


def ranger_frames(kind):
    key = ("frames", kind)
    if key not in _tints:
        # Pokemon Prism's Palette Patroller in each Ranger's colour (tools/art/ranger_src/make_rangers.py)
        own = os.path.join("assets", "npc sprites", "neo", "ranger_%s.png" % RANGER_FILES[kind])
        if os.path.exists(own):
            _tints[key] = characters.load_sprites_from_sheet(pygame.image.load(own).convert_alpha(), 0)
            return _tints[key]
        frames = characters.load_sprites_from_sheet(characters.spritesheet_tcg2, RANGER_ROW)
        _tints[key] = [_tint(f, RANGER_COLOURS[kind]) for f in frames]
    return _tints[key]


def ranger_portrait(kind):
    key = ("face", kind)
    if key not in _tints:
        own = "ranger_%s.png" % kind.lower()          # drop-in art (ending_story.md), else a tinted stand-in
        if os.path.exists(os.path.join("assets", "duellists", own)):
            _tints[key] = characters.load_portrait_file(own)
        else:
            _tints[key] = _tint(characters.load_portrait_file("imakuni portrait.png"), RANGER_COLOURS[kind])
    return _tints[key]


RANGERS = {
    "Red": dict(name="Red Trooper", flag="ranger_red",
                talk=["You want the prizes of the Lakeside Hall?! Too bad! Now you face the combined power of the "
                      "Troopers! Trooper Roll Call! Red Trooper!",
                      "...",
                      "Well, this is embarrassing. I seem to be the only one here.",
                      "Well, no matter! Have at you!"],
                again=["Being the Red Trooper is all about guts! Passion! Leaping into battle! "
                       "Unfortunately, I don't have any of that. Care for a card game instead?"]),
    "Blue": dict(name="Blue Trooper", flag="ranger_blue",
                 talk=["I keep the team's duel records. Red asked me to stop underlining his losses."],
                 again=["I reviewed our last duel.",
                        "I've prepared a twenty-slide explanation of why it doesn't count."],
                 win="I'll put that in the record. Pencil, obviously.",
                 loss="That one counts. I've already written it in ink."),
    "Yellow": dict(name="Yellow Trooper", flag="ranger_yellow",
                   talk=["Today I'm the happy-go-lucky Trooper! Next week I get to trade places with Blue."],
                   again=["Still happy-go-lucky! One more, for luck?"]),
    # "God" and its flag are kept from when he was God Imakooky?, so old saves still know he was beaten
    "God": dict(name="Pink Trooper", flag="god_imakooky",
                talk=["They call me in when the other three lose. I see the procedure hasn't changed.",
                      "Three styles, one deck. Getting down those stairs was the hard part."],
                again=["You're back. Good. I finally came up with a better opener.",
                       "For my deck, I mean. I'm still working on the entrance."],
                win="You figured out all three styles. Next time, I'll bring one of my own.",
                loss="There. Now I just have to get back up those stairs."),
}
ORDER = ["Red", "Blue", "Yellow", "God"]


def present(pd):
    """The Rangers in the hall: Red always, each next one once the one before is beaten."""
    out = ["Red"]
    for prev, nxt in zip(ORDER, ORDER[1:]):
        if pd.event_flags.get(RANGERS[prev]["flag"]):
            out.append(nxt)
    return out


class Ranger(map_npcs.ClubDuellist):
    kind = "Red"
    portrait_cell = None
    facing = "down"

    def __init__(self):
        self.tile = SPOTS[self.kind]
        self.facing = RANGER_FACING.get(self.kind, "down")
        self.name = RANGERS[self.kind]["name"]
        self.loaded_sprites = ranger_frames(self.kind)
        self.sprite = characters.NPC(self.tile[0] * T, self.tile[1] * T, self.loaded_sprites, self.facing)
        self.rect = self.sprite.rect
        self.portrait = ranger_portrait(self.kind)

    def interact_object(self, inner_context):
        ranger_duel(inner_context, self)


RANGER_NPCS = {k: type("Ranger" + k, (Ranger,), {"kind": k, "__module__": __name__}) for k in ORDER}


class LakesideHall:
    def __init__(self):
        import ff_base
        img = pygame.image.load(os.path.join("assets", "maps", "normal club.png"))
        # Extend the matching plank tiles across the vacated spots before scaling.
        for y, columns in HALL_CLEARED_ROCKS.items():
            plank = img.subsurface((4 * 16, y * 16, 16, 16)).copy()
            for x in columns:
                img.blit(plank, (x * 16, y * 16))
        self.bg_image = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
        self.obstacles = [pygame.Rect(x * T, y * T, T, T) for y, row in enumerate(HALL) for x, c in enumerate(row)
                          if c == "#"]
        self.step_triggers = [LakesideHallExit]
        self.npcs = ([RANGER_NPCS[k] for k in present(ff_base.PD)] if ff_base.PD else [RANGER_NPCS["Red"]])
        self.npcs.append(map_npcs.NeoLakesideClerk)


class LakesideHallExit(mapinfo.BaseExitClass):
    def __init__(self):
        self.rect = pygame.Rect(4 * T, 13 * T, 2 * T, T)
        self.new_x, self.new_y = HALL_DOOR[0] * T, HALL_DOOR[1] * T
        self.facing_direction = "down"
        self.replacement_map = mapinfo.NeoContinent


def enter_hall(inner_context):
    pd = inner_context.player_data
    if not done(pd):
        g = Gauntlet(inner_context)
        g.steps.append(g.say("The doors of the Lakeside Hall are locked. A sign reads: \"Closed until further "
                             "notice.\""))
        g.start()
        return
    pc = inner_context.player_character
    pc.rect.x, pc.rect.y = HALL_ARRIVE[0] * T, HALL_ARRIVE[1] * T
    pc.facing_direction = "up"
    pc.map_exit_change_facing()
    map_helpers.reload_map(inner_context, LakesideHall)


def _walk_in(ic, kind):
    """The next Ranger walks in from the door to their spot (the Pink Trooper comes down the back stairs)."""
    import ending
    cls = RANGER_NPCS[kind]
    npc = cls()
    if kind == "God":
        audio.sfx("doontsch")
        ending._add(ic, npc)
        return []
    x, y = HALL_ENTRY
    npc.sprite.rect.x, npc.sprite.rect.y = x * T, y * T
    npc.sprite.facing_direction = "up"
    npc.sprite.map_exit_change_facing()
    ending._add(ic, npc)
    audio.sfx("door")

    def arrive():
        npc.sprite.facing_direction = npc.facing
        npc.sprite.map_exit_change_facing()
    return [("overlay", lambda: ending.WalkCells(npc.sprite, PATHS[kind], arrive))]


def ranger_duel(inner_context, npc):
    pd = inner_context.player_data
    info = RANGERS[npc.kind]
    face = npc.portrait
    g = Gauntlet(inner_context)
    beaten = pd.event_flags.get(info["flag"])
    for line in (info["again"] if beaten else info["talk"]):
        g.steps.append(g.say(line, info["name"], face))
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS[info["name"]]

    def after(gt, result):
        import tournaments
        if result != "win":
            coins = tcg_decks.loss_coins()
            pd.coins += coins
            line = ("A draw. I suppose we'll have to file two reports." if result == "draw" else
                    info.get("loss", "Ha! The Troopers are victorious! ...That never happens."))
            steps = [gt.say(line, info["name"], face)]
            if coins:
                steps.append(gt.say("You received %d coins for taking part." % coins))
            gt.insert(steps)
            return
        first = not pd.event_flags.get(info["flag"])
        pd.event_flags[info["flag"]] = True
        import economy
        coins = tcg_decks.win_coins(info["name"], rematch=not first, pd=pd)
        pd.coins += coins
        steps = [gt.say("You received %d coins!" % coins)]
        if first:
            kind = "pink_trooper" if npc.kind == "God" else "trooper"
            steps += tournaments.booster_steps(gt, inner_context, economy.FIRST_CLEAR_BOOSTERS[kind])
        if npc.kind == "Red":
            line = "Roll call, take two. Blue, would you mind?" if first else "I'm filing this under training exercises."
            steps.insert(0, gt.say(line, info["name"], face))
        elif info.get("win"):
            steps.insert(0, gt.say(info["win"], info["name"], face))
        if first and npc.kind != "God":
            nxt = ORDER[ORDER.index(npc.kind) + 1]
            steps += [("call", lambda g2, k=nxt: g2.insert(_walk_in(inner_context, k)))]
            if nxt == "God":
                steps += [gt.say("Doontsch! Doontsch! Doontsch! Someone comes down the stairs at the back of the "
                                 "hall...")]
            steps += [("call", lambda g2, k=nxt: g2.insert(
                [g2.say(t, RANGERS[k]["name"], ranger_portrait(k)) for t in RANGERS[k]["talk"]]))]
        if npc.kind == "God" and first:
            card = __import__("neo_places").promo_prize(pd)
            from tcg import text as TX
            import booster_fx
            steps += [gt.say("Here's your prize! A real one, too!", info["name"], face),
                      gt.say("%s got %s!" % (pd.player_name, TX.clean(tcg_decks.CARDS[card].name))),
                      ("overlay", booster_fx.reward_opening(inner_context, [[card]]))]
        gt.insert(steps)

    def answer(gt, yes):
        if yes:
            gt.insert([("duel", dict(name=info["name"], deck=deck, difficulty=difficulty, portrait=face,
                                     after=after, extra=dict(title="RANGER" if npc.kind != "God" else "GOD")))])

    g.steps.append(("choice", "Duel %s?" % info["name"], [("Duel!", True), ("Not now", False)], answer))
    g.start(npc)


# ---------------------------------------------------------------- the Neo map: the tent's name box
CYCLE = [(216, 56, 48), (232, 128, 40), (232, 192, 40), (72, 168, 72), (48, 112, 216), (136, 72, 200)]


def tent_border():
    """The tent's name box border in the post-game: it cycles through colours like the ex cards."""
    import time
    return CYCLE[int(time.time() * 6) % len(CYCLE)]


# ---------------------------------------------------------------- Imakooky? back in his tent
def imakooky_first_line(g, pd, face):
    """His first talk in the post-game, once (neo_places.imakooky_talk)."""
    if not done(pd) or pd.event_flags.get("imakooky_back"):
        return False
    pd.event_flags["imakooky_back"] = True
    g.steps += [g.say("Oh, hello! I finally found my way back to civilization! Did I miss anything? Heroes in "
                      "the Lakeside Hall? Never heard of them!", "Imakooky?", face),
                g.say("...They do sound fun, though.", "Imakooky?", face)]
    return True


# ---------------------------------------------------------------- Unlimited mode (options.py)
def unlock(pd):
    """After the credits: Unlimited mode is on (Symmetric) and the player gets four of each forbidden
    card, once."""
    import options
    options.UNLOCKED = True
    if not pd.event_flags.get("forbidden_gift"):
        pd.event_flags["forbidden_gift"] = True
        options.VALUES["unlimited"] = max(1, options.VALUES.get("unlimited", 0))
        options.save()
        cards = []
        for name in sorted(tcg_decks.FORBIDDEN):
            cards += [tcg_decks.BY_NAME[name]] * 4
        pd.add_cards(cards)
