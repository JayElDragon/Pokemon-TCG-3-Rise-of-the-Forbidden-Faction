"""The Neo Continent's other places (Part B script, section 5), one room each.

    Grandmaster Stadium (Neo map cell 4, 3): the author's "neo stadium.png". The four Neo
    Grandmasters stand on the mosaic; they can be challenged in any order. The first win over each
    gives a pack with every card of their legendary (tcg_decks.legend_pack); after that a win gives
    coins and a booster like any duel.

    Gull Pier (Neo map cell 0, 7): "gull pier.png" (tools/neo_place_maps.py), a beach and a pier.
    Fisher Ned and Sailor Bea are optional duellists; a win gives coins and a booster. After the
    second Neo medal Bea mentions Dr. Mason (a cue part C replays).

    Wandering Imakooky? (Neo map cell 3, 6): the author's "wandering imakuni.png", a desert with
    Imakooky? drawn in the middle; any edge cell leads back to the map. Every win gives 4 boosters,
    every second win also a Black Star Promo the player lacks (his own card isn't in the card list).

    Old Temple (Neo map cell 5, 7): the author's unused "ex cards interior.png" (eight statues on the
    back wall, a black stone on the altar). The statues are the carving, the stone is the Sealed
    Stone (its M is cracked from the second Neo medal on), Scholar Ingrid duels optionally.

Portraits: the user's own (tools/gm_portraits.py; Ned, Bea and Ingrid: tools/place_portraits.py; Imakooky? keeps the author's GB2 one).
Sprites: tools/gm_sprites.py and gm_sprites2.py; Lucky keeps a TCG2 one (GM_ART).
"""
import os

import pygame

import map_helpers
import map_npcs
import mapinfo
import tcg_decks
from gauntlet import Gauntlet

T = 64


def _room(picture, cells):
    img = pygame.image.load(os.path.join("assets", "maps", picture))
    img = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
    blocked = [pygame.Rect(x * T, y * T, T, T) for y, row in enumerate(cells) for x, c in enumerate(row) if c == "#"]
    return img, blocked


# ---------------------------------------------------------------- Grandmaster Stadium
STADIUM = [
    "##############",
    "##############",
    "#............#",
    "#............#",
    "#............#",
    "#............#",
    "#............#",
    "#............#",
    "#............#",
    "#............#",
    "#............#",
    "######..######",
    "######..######",
    "######..######",
    "######..######",
    "######..######",
]
STADIUM_DOOR = (4, 3)            # on the Neo map
STADIUM_ARRIVE = (6, 13)

# name: (cell, facing, opening lines, line when the player wins, line once beaten)
GM_LINES = {
    "Krona": ((2, 4), "down", ["..."], "...", "..."),
    "Merle": ((5, 3), "down", ["Don't take me lightly, or you'll be history!"],
              "Okay, okay, I took you lightly. Lesson learned!",
              "You're the one who beat me! I'm still not taking you lightly. Rematch?"),
    "Lucky": ((8, 3), "down", ["I calculate a 93% chance that I'll kick your butt!"],
              "Oh. I forgot to carry the one...",
              "I re-ran the numbers. Now it's a 94% chance! Want to test it?"),
    "Maggus": ((11, 4), "down", ["The dark wind wails... Can you survive the storm that's coming?"],
               "The storm... has passed. For now.",
               "The wind still remembers your name. Will you face it again?"),
}
# walking sprites: their own strip in assets/npc sprites/neo (tools/gm_sprites.py), else a stand-in
# tcg2 row no one else uses
GM_ART = {"Krona": "neo", "Merle": "neo", "Lucky": 54, "Maggus": "neo"}


class Grandmaster(map_npcs.ClubDuellist):
    portrait_cell = None

    def interact_object(self, inner_context):
        grandmaster_duel(inner_context, self)


def _grandmaster(name):
    cell, facing = GM_LINES[name][:2]
    art = GM_ART[name]
    sprite = dict(sprite_sheet=("neo", name.lower())) if art == "neo" else dict(sprite_row=art)
    return type("NeoGM" + name, (Grandmaster,), dict(
        name=name, portrait_file="neo/%s.png" % name.lower(), tile=cell, facing=facing,
        __module__=__name__, **sprite))


GRANDMASTERS = [_grandmaster(n) for n in tcg_decks.NEO_GRANDMASTERS]


def grandmaster_duel(inner_context, npc):
    import audio
    import booster_fx
    pd = inner_context.player_data
    name, face = npc.name, npc.portrait
    _cell, _facing, opener, won, idle = GM_LINES[name]
    first = not pd.beaten.get(name, 0)
    g = Gauntlet(inner_context)
    for line in (opener if first else [idle]):
        g.steps.append(g.say(line, name, face))
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS[name]

    def after(gt, result):
        if result != "win":
            coins = tcg_decks.loss_coins()
            pd.coins += coins
            if coins:
                gt.insert([gt.say("You received %d coins for taking part." % coins)])
            return
        coins = tcg_decks.win_coins(name, rematch=not first, pd=pd)
        pd.coins += coins
        steps = [gt.say(won, name, face)]
        if first:
            pack = tcg_decks.legend_pack(name)
            legend = " and ".join(tcg_decks.NEO_LEGENDS[name])
            audio.jingle("medal")
            steps += [gt.say("You received %d coins and a legendary pack: every %s card!" % (coins, legend)),
                      ("overlay", booster_fx.reward_opening(inner_context, [pack]))]
            left = [n for n in tcg_decks.NEO_GRANDMASTERS if n not in pd.beaten]
            steps.append(gt.say("Grandmasters beaten: %d of %d." % (len(tcg_decks.NEO_GRANDMASTERS) - len(left),
                                                                    len(tcg_decks.NEO_GRANDMASTERS))))
        else:
            steps.append(gt.say("You received %d coins!" % coins))
        gt.insert(steps)

    def answer(gt, yes):
        if yes:
            gt.insert([("duel", dict(name=name, deck=deck, difficulty=difficulty, portrait=face, after=after))])

    g.steps.append(("choice", "Duel %s?" % name, [("Duel!", True), ("Not now", False)], answer))
    g.start(npc)


class NeoStadium:
    def __init__(self):
        self.bg_image, self.obstacles = _room("neo stadium.png", STADIUM)
        self.step_triggers = [NeoStadiumExit]
        self.npcs = list(GRANDMASTERS) + [map_npcs.NeoStadiumClerk]


class NeoStadiumExit(mapinfo.BaseExitClass):
    def __init__(self):
        self.rect = pygame.Rect(6 * T, 15 * T, 2 * T, T)
        self.new_x, self.new_y = STADIUM_DOOR[0] * T, STADIUM_DOOR[1] * T
        self.facing_direction = "down"
        self.replacement_map = mapinfo.NeoContinent


def enter_stadium(inner_context):
    pc = inner_context.player_character
    pc.rect.x, pc.rect.y = STADIUM_ARRIVE[0] * T, STADIUM_ARRIVE[1] * T
    pc.facing_direction = "up"
    pc.map_exit_change_facing()
    map_helpers.reload_map(inner_context, NeoStadium)


# ---------------------------------------------------------------- the small places' duellists
def place_duel(inner_context, npc, lines, won):
    """An optional duellist: a few lines, then a duel for coins."""
    import audio
    pd = inner_context.player_data
    name, face = npc.name, npc.portrait
    first = not pd.beaten.get(name, 0)
    g = Gauntlet(inner_context)
    for line in lines:
        g.steps.append(g.say(line, name, face))
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS[name]

    def after(gt, result):
        if result != "win":
            coins = tcg_decks.loss_coins()
            pd.coins += coins
            if coins:
                gt.insert([gt.say("You received %d coins for taking part." % coins)])
            return
        coins = tcg_decks.win_coins(name, rematch=not first, pd=pd)
        pd.coins += coins
        audio.jingle("booster")
        gt.insert([gt.say(won, name, face), gt.say("You received %d coins!" % coins)])

    def answer(gt, yes):
        if yes:
            gt.insert([("duel", dict(name=name, deck=deck, difficulty=difficulty, portrait=face, after=after,
                                     achievement_encounter="optional"))])

    g.steps.append(("choice", "Duel %s?" % name, [("Duel!", True), ("Not now", False)], answer))
    g.start(npc)


# ---------------------------------------------------------------- Gull Pier
GULL_PIER = [
    "####..####",
    "####..####",
    "####..####",
    "####..####",
    "####..####",
    "##......#.",
    "##.....##.",
    "##........",
    "####..####",
]
GULL_PIER_DOOR = mapinfo.NEO_GULL_PIER_TILE
GULL_PIER_ARRIVE = (4, 7)


class FisherNed(map_npcs.ClubDuellist):
    name = "Fisher Ned"
    sprite_row = 70
    portrait_file = "neo/ned.png"        # tools/place_portraits.py
    tile = (5, 0)
    facing = "up"                # his line is in the water

    def interact_object(self, inner_context):
        if inner_context.player_data.beaten.get(self.name):
            import achievements
            achievements.earn(44)
            achievements.flush()
        place_duel(inner_context, self,
                   ["I've been fishing here for three days. Caught nothing but booster wrappers.",
                    "Maybe a duel will change my luck. What do you say?"],
                   "Hooked on a loss again. Typical.")


class SailorBea(map_npcs.ClubDuellist):
    name = "Sailor Bea"
    sprite_row = 81
    portrait_file = "neo/bea.png"
    tile = (8, 7)
    facing = "left"

    def interact_object(self, inner_context):
        pd = inner_context.player_data
        if len(tcg_decks.neo_medals(pd.beaten)) >= 2:
            lines = ["Dr. Mason? The professor from TCG Island? He never came here.",
                     "Didn't he go on vacation ages ago?"]
        else:
            lines = ["There used to be a ferry to TCG Island. Now everybody flies.",
                     "I still know a thing or two about the sea, though. Care for a duel?"]
        place_duel(inner_context, self, lines, "Sunk! You'd make a fine captain.")


class GullPier:
    def __init__(self):
        self.bg_image, self.obstacles = _room("gull pier.png", GULL_PIER)
        self.step_triggers = [GullPierExit]
        self.npcs = [FisherNed, SailorBea]


class GullPierExit(mapinfo.BaseExitClass):
    def __init__(self):
        self.rect = pygame.Rect(4 * T, 8 * T, 2 * T, T)
        self.new_x, self.new_y = GULL_PIER_DOOR[0] * T, GULL_PIER_DOOR[1] * T
        self.facing_direction = "down"
        self.replacement_map = mapinfo.NeoContinent


def enter_gull_pier(inner_context):
    pc = inner_context.player_character
    pc.rect.x, pc.rect.y = GULL_PIER_ARRIVE[0] * T, GULL_PIER_ARRIVE[1] * T
    pc.facing_direction = "up"
    pc.map_exit_change_facing()
    map_helpers.reload_map(inner_context, GullPier)


# ---------------------------------------------------------------- Wandering Imakooky?
IMAKOOKY = "Imakooky?"
GOBI_LINE = "Ber-ba-laa"
DESERT_W, DESERT_H = 13, 9
DESERT_DOOR = (3, 6)             # on the Neo map
DESERT_ARRIVE = (6, 7)
IMAKOOKY_CELL = (6, 3)
DESERT_CAMEL_CELL = (8, 4)       # lower-right corner of the clearing
DESERT_WATER = frozenset((x, y) for x in range(1, 4) for y in range(2, 5))
DESERT_BLOCKED = DESERT_WATER | {IMAKOOKY_CELL, DESERT_CAMEL_CELL}


def promo_prize(pd, rng=None):
    """A Black Star Promo the player doesn't have yet (any promo once they have them all)."""
    import random
    rng = rng or random
    from tcg.cards import JAY_GIFTS
    promos = sorted(k for k, c in tcg_decks.CARDS.items()
                    if c.set == "basep" and c.kind != "energy" and k not in JAY_GIFTS)
    missing = [k for k in promos if not pd.card_pool.get(k)]
    return rng.choice(missing or promos)


def imakooky_talk(inner_context, npc=None):
    import audio
    import booster_fx
    import characters
    from tcg import text as TX
    pd = inner_context.player_data
    face = npc.portrait if npc is not None else characters.load_portrait_file("imakuni portrait.png")
    g = Gauntlet(inner_context)
    say = lambda t: g.say(t, IMAKOOKY, face)
    import postgame
    if not postgame.imakooky_first_line(g, pd, face):     # back from his wanderings, in the post-game
        g.steps.append(say("It is I! The magical, mystical, Imakooky?!"))
    camel = next((n for n in inner_context.current_npcs.current_npcs if isinstance(n, DesertCamel)), None)
    camel_face = camel.portrait if camel is not None else characters.load_portrait_file(DesertCamel.portrait_file)
    g.steps.extend([
        say("And this is Gobi, my desert guide. We've passed that same pond three times."),
        g.say(GOBI_LINE, DesertCamel.name, camel_face),
        say("Four? Well, who's counting?"),
        say("Anyway! How about a Pokemon card duel? The cards can't get us lost."),
    ])
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start(npc)
        return
    difficulty, deck = tcg_decks.NPC_DECKS[IMAKOOKY]
    previous_wins = pd.beaten.get(IMAKOOKY, 0)

    def after(gt, result):
        if result != "win":
            coins = tcg_decks.loss_coins()
            pd.coins += coins
            line = ("A draw? Gobi, did we both forget how to win?" if result == "draw" else
                    "Oh! I won? That can't be right.")
            steps = [gt.say(line, IMAKOOKY, face)]
            if coins:
                steps.append(gt.say("You received %d coins for taking part." % coins))
            gt.insert(steps)
            return
        import economy
        import tournaments
        first = previous_wins == 0
        coins = tcg_decks.win_coins(IMAKOOKY, rematch=not first, pd=pd)
        pd.coins += coins
        steps = [gt.say("I have lost, making me the winner!", IMAKOOKY, face),
                 gt.say("Gobi, did you see that? ...Gobi?", IMAKOOKY, face),
                 gt.say("You received %d coins!" % coins)]
        if first:
            audio.jingle("booster")
            steps += tournaments.booster_steps(gt, inner_context, economy.FIRST_CLEAR_BOOSTERS["imakooky"])
        # Older saves that won once did not receive their first promo yet.
        if previous_wins < 2 and not pd.event_flags.get("imakooky_promo_reward"):
            card = promo_prize(pd)
            pd.event_flags["imakooky_promo_reward"] = True
            steps += [gt.say("Here's your prize!", IMAKOOKY, face),
                      gt.say("%s got %s!" % (pd.player_name, TX.clean(tcg_decks.CARDS[card].name))),
                      ("overlay", booster_fx.reward_opening(inner_context, [[card]], count_as_pack=False)),
                      gt.say("No need to thank me!", IMAKOOKY, face)]
        gt.insert(steps)

    def answer(gt, yes):
        if yes:
            gt.insert([("duel", dict(name=IMAKOOKY, deck=deck, difficulty=difficulty, portrait=face, after=after, achievement_encounter="optional"))])

    g.steps.append(("choice", "Duel Imakooky??", [("Duel!", True), ("Not now", False)], answer))
    g.start(npc)


class DesertImakooky(map_npcs.ClubDuellist):
    name = IMAKOOKY
    sprite_sheet = "tcg2"
    sprite_row = 38        # exact original front sprite, plus all original walking and turning frames
    tile = IMAKOOKY_CELL
    facing = "down"
    portrait_file = "imakuni portrait.png"

    def interact_object(self, inner_context):
        imakooky_talk(inner_context, self)


class DesertEdge(mapinfo.BaseExitClass):
    """The whole rim of the desert: stepping onto it returns to the Desert tile on the Neo map."""
    def __init__(self):
        self.rect = pygame.Rect(0, 0, DESERT_W * T, DESERT_H * T)
        self.new_x, self.new_y = DESERT_DOOR[0] * T, DESERT_DOOR[1] * T
        self.facing_direction = "down"
        self.replacement_map = mapinfo.NeoContinent


def _edge(x, y, w, h):
    def __init__(self):
        DesertEdge.__init__(self)
        self.rect = pygame.Rect(x * T, y * T, w * T, h * T)
    return type("DesertEdge%d_%d" % (x, y), (DesertEdge,), {"__init__": __init__})


DESERT_EDGES = [_edge(0, 0, DESERT_W, 1), _edge(0, DESERT_H - 1, DESERT_W, 1),
                _edge(0, 1, 1, DESERT_H - 2), _edge(DESERT_W - 1, 1, 1, DESERT_H - 2)]


def _camel_walk_frames(frames):
    """Animate weight transfer, with separate movement at the head and rear."""
    poses = []
    for i, frame in enumerate(frames):
        native = pygame.transform.scale(frame, (16, 16))
        pose = pygame.transform.scale(native, (22, 22))
        board = pygame.Surface((28, 26), pygame.SRCALPHA)
        sway = {0: -1, 2: 1, 3: 1, 5: -1, 7: -1, 9: 1}.get(i, 0)
        for x in range(22):
            if i in (7, 9):
                # In profile the head rises first, then the saddle follows.
                # The rear dips the other way; every column still meets the same baseline.
                from_head = x if i == 7 else 21 - x
                height = 23 - round(2 * from_head / 21)
            elif sway:
                # Front/back: weight rolls from one shoulder to the other.
                from_lifted = x if sway < 0 else 21 - x
                height = 23 - round(from_lifted / 21)
            else:
                height = 22
            column = pygame.transform.scale(pose.subsurface((x, 0, 1, 22)), (1, height))
            board.blit(column, (x + 3 + sway, 26 - height))
        poses.append(pygame.transform.scale(board, (112, 104)))
    return poses


class DesertCamel(map_npcs.ClubDuellist):
    name = "Gobi"
    sprite_sheet = ("neo", "desert_camel")
    portrait_cell = None
    portrait_file = "neo/gobi.png"
    tile = DESERT_CAMEL_CELL
    facing = "left"

    def __init__(self):
        super().__init__()
        import characters
        self.loaded_sprites = _camel_walk_frames(self.loaded_sprites)
        self.sprite = characters.NPC(self.tile[0] * T, self.tile[1] * T,
                                     self.loaded_sprites, self.facing)
        self.sprite.draw_x_offset = -24  # center the canvas over its original 64px tile
        self.sprite.rect.width = T
        self.rect = self.sprite.rect

    def interact_object(self, inner_context):
        g = Gauntlet(inner_context)
        g.steps.append(g.say(GOBI_LINE, self.name, self.portrait))
        g.steps.append(("call", lambda gt: __import__("achievements").by_gobi(inner_context.player_data)))
        g.steps.append(("call", lambda gt: self.sprite.manual_direction_change(self.facing)))
        g.start(self)


class WanderingImakooky:
    def __init__(self):
        img = pygame.image.load(os.path.join("assets", "maps", "wandering imakooky oasis.png"))
        self.bg_image = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
        self.obstacles = [pygame.Rect(x * T, y * T, T, T) for x, y in sorted(DESERT_BLOCKED)]
        self.step_triggers = list(DESERT_EDGES)
        self.npcs = [DesertImakooky, DesertCamel]


def recover_desert_save(pd):
    """Saves from the original barren map may land on the new pond or camel."""
    if pd.current_map_class is not WanderingImakooky or pd.x is None or pd.y is None:
        return
    player_rect = pygame.Rect(pd.x, pd.y, T, T)
    if any(player_rect.colliderect(x * T, y * T, T, T) for x, y in DESERT_BLOCKED):
        pd.x, pd.y = (coord * T for coord in DESERT_ARRIVE)
        pd.facing = "up"


def enter_desert(inner_context):
    pc = inner_context.player_character
    pc.rect.x, pc.rect.y = DESERT_ARRIVE[0] * T, DESERT_ARRIVE[1] * T
    pc.facing_direction = "up"
    pc.map_exit_change_facing()
    map_helpers.reload_map(inner_context, WanderingImakooky)


# ---------------------------------------------------------------- Old Temple
TEMPLE = [
    "#############",
    "#############",
    "##.........##",
    "##...###...##",
    "##...###...##",
    "##.........##",
    "##.........##",
    "#####...#####",
    "#.#.#...#.#.#",
    "#...........#",
    "#####...#####",
    "#####...#####",
]
TEMPLE_DOOR = (5, 7)             # on the Neo map
TEMPLE_ARRIVE = (6, 10)
CARVING = "Eight cards of light were made to hold something in. The ancients split them up, so no one could ever bring them together."


def stone_cracked(pd):
    return len(tcg_decks.neo_medals(pd.beaten)) >= 2


def _read(inner_context, lines):
    g = Gauntlet(inner_context)
    for line in lines:
        g.steps.append(g.say(line))
    g.start()


class TempleCarving:
    """The eight statues along the back wall."""
    def __init__(self):
        self.rect = pygame.Rect(2 * T, 1 * T, 9 * T, T)

    def interact_object(self, inner_context):
        import achievements
        achievements.flag(inner_context.player_data,"temple_carving")
        achievements.check_story(inner_context.player_data)
        achievements.flush()
        _read(inner_context, ["Words are carved under the statues.", CARVING])


class SealedStone:
    def __init__(self):
        self.rect = pygame.Rect(5 * T, 3 * T, 3 * T, 2 * T)

    def interact_object(self, inner_context):
        import achievements
        achievements.flag(inner_context.player_data,"temple_stone")
        achievements.check_story(inner_context.player_data)
        achievements.flush()
        if inner_context.player_data.event_flags.get("m_beaten"):     # Part C: he is gone
            _read(inner_context, ["The stone is quiet. The cracked letter is gone."])
            return
        lines = ["A smooth black stone. Someone has carved a single letter into it: M.",
                 "It feels warm, like something on the other side is pressing against it."]
        if stone_cracked(inner_context.player_data):
            lines.append("The letter is cracked.")
        _read(inner_context, lines)


class ScholarIngrid(map_npcs.ClubDuellist):
    name = "Scholar Ingrid"
    sprite_row = 31
    portrait_file = "neo/ingrid.png"
    tile = (9, 5)
    facing = "left"

    def interact_object(self, inner_context):
        place_duel(inner_context, self,
                   ["The carvings say the eight bright cards are a lock, not a weapon.",
                    "Funny. Everyone treats them like the strongest cards in the world.",
                    "Would you like to see what the old letters can do in a duel?"],
                   "L, O, C, K... I should have spelled something stronger.")


class OldTemple:
    def __init__(self):
        self.bg_image, self.obstacles = _room("ex cards interior.png", TEMPLE)
        self.step_triggers = [OldTempleExit]
        self.interact_object_triggers = [TempleCarving, SealedStone]
        self.npcs = [ScholarIngrid]


class OldTempleExit(mapinfo.BaseExitClass):
    def __init__(self):
        self.rect = pygame.Rect(5 * T, 11 * T, 3 * T, T)
        self.new_x, self.new_y = TEMPLE_DOOR[0] * T, TEMPLE_DOOR[1] * T
        self.facing_direction = "down"
        self.replacement_map = mapinfo.NeoContinent


def enter_temple(inner_context):
    pc = inner_context.player_character
    pc.rect.x, pc.rect.y = TEMPLE_ARRIVE[0] * T, TEMPLE_ARRIVE[1] * T
    pc.facing_direction = "up"
    pc.map_exit_change_facing()
    map_helpers.reload_map(inner_context, OldTemple)
