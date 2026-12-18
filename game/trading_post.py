"""The Trading Post (Neo map cell 5, 1; Part B script, section 5): the author's "trading post.png",
with Charity behind the counter and Jumbo Stevo on the sofa (both drawn into the map).

Charity trades any card for 5 spare cards one rarity lower (common < uncommon < rare; a common
costs 5 commons). Spare means owned and not in the deck; basic energy doesn't count. After a
trade the player must win 3 duels elsewhere before the next one. Traded cards don't count in the
album (shop.owned reads event_flags["traded"]).

Jumbo Stevo awards the jumbo promos on his first defeat; rematches pay coins only.
"""
import os

import pygame

import characters
import economy
import map_helpers
import mapinfo
import tcg_decks as D
import tcg_ui as U
from gauntlet import Gauntlet
from tcg import text as TX
from tcg.cards import CARDS

T = 64
TIERS = ("common", "uncommon", "rare")
TRADE_GIVE = economy.TRADE_GIVE
TRADE_WINS = economy.TRADE_WINS
JUMBO = "Jumbo Stevo"
# the movie and magazine promos that came out as jumbo cards, one copy each for the first win
JUMBO_PROMOS = ["basep-2", "basep-3", "basep-4", "basep-5", "basep-6", "basep-8", "basep-21", "basep-22",
                "basep-23", "basep-34", "basep-35", "basep-53"]

ROOM = [
    "##########",
    "##########",
    "##########",
    "##########",
    "##########",
    "#........#",
    "##......##",
    "##......##",
    "##......##",
    "###....###",
    "###....###",
    "##########",
]
DOOR = (5, 1)            # on the Neo map
ARRIVE = (4, 9)


# ---------------------------------------------------------------- the rules
def lower(tier):
    return TIERS[max(0, TIERS.index(tier) - 1)]


def spare(pd, tier):
    """{card id: copies} the player could give: that rarity, owned, not in the deck, no basic energy."""
    out = {}
    from tcg.cards import JAY_GIFTS
    for cid, n in pd.card_pool.items():
        if cid in JAY_GIFTS:
            continue
        c = CARDS.get(cid)
        if not c or c.rarity != tier or (c.kind == "energy" and D.copy_limit(c) is None):
            continue
        left = n - economy.reserved(pd, cid)
        if left > 0:
            out[cid] = left
    return out


def wins_elsewhere(pd):
    return sum(n for name, n in pd.beaten.items() if name != JUMBO)


def wins_needed(pd):
    """Duels still to win before the next trade (0: Charity will trade)."""
    at = pd.event_flags.get("trade_at")
    if at is None:
        return 0
    return max(0, TRADE_WINS - (wins_elsewhere(pd) - at))


def trade(pd, want, give):
    """Swap the cards: give {card id: copies} for one copy of want."""
    if want not in CARDS or not D.set_open(CARDS[want].set, pd.beaten) or not D.in_boosters(CARDS[want]):
        return False
    allowed = spare(pd, lower(CARDS[want].rarity))
    if wins_needed(pd) or sum(give.values()) != TRADE_GIVE or any(
            not isinstance(n, int) or n <= 0 or n > allowed.get(cid, 0) for cid, n in give.items()):
        return False
    traded = dict(pd.event_flags.get("traded", {}))
    for cid, n in give.items():
        pd.card_pool[cid] -= n
        if not pd.card_pool[cid]:
            del pd.card_pool[cid]
        if cid in traded:
            traded[cid] = min(traded[cid], pd.card_pool.get(cid, 0))
            if not traded[cid]:
                del traded[cid]
    import achievements
    before = {k for k,n in pd.card_pool.items() if n > 0}
    pd.add_cards([want])
    members = achievements.collection_sets().get(CARDS[want].set, set())
    achievements.traded(pd, want, bool(members and members - before == {want}))
    traded[want] = traded.get(want, 0) + 1
    pd.event_flags["traded"] = traded
    pd.event_flags["trade_at"] = wins_elsewhere(pd)
    return True


def tier_name(tier):
    return tier.capitalize()


# ---------------------------------------------------------------- the trade screen
def card_sort(cid):
    c = CARDS[cid]
    return ({"pokemon": 0, "trainer": 1, "energy": 2}[c.kind], c.type or "", c.stage or 0, c.name, cid)


class TradeScreen:
    """Pick the card you want (set, then card), then the 5 cards to give. When it is done,
    result is ("trade", want, give), ("short", tier) or ("cancel",)."""

    def __init__(self, screen, pd):
        self.screen = screen
        self.pd = pd
        self.input = U.Input()
        self.result = None
        self.sets = U.ListMenu([U.Entry(D.SET_NAMES[s], s) for s in D.SET_NAMES if D.set_open(s, pd.beaten)], "Sets")
        self.stage = "set"
        self.cards = None
        self.want = None
        self.chosen = {}

    def active(self):
        return self.result is None

    def open_set(self, sid):
        ids = sorted((k for k, c in CARDS.items() if c.set == sid and D.in_boosters(c)), key=card_sort)
        entries = [U.Entry(TX.clean(CARDS[k].name), k, card=CARDS[k], right=tier_name(CARDS[k].rarity)[:4] + ".")
                   for k in ids]
        self.cards = U.ListMenu(entries, D.SET_NAMES[sid])
        self.stage = "card"

    def pick(self, cid):
        self.want = cid
        self.tier = lower(CARDS[cid].rarity)
        self.offer = spare(self.pd, self.tier)
        if sum(self.offer.values()) < TRADE_GIVE:
            self.result = ("short", self.tier)
            return
        self.chosen = {}
        self.build_give(0)
        self.stage = "give"

    def build_give(self, index):
        entries = [U.Entry(TX.clean(CARDS[k].name), k, card=CARDS[k],
                           right="%d/%d" % (self.chosen.get(k, 0), n),
                           color=U.BLACK if self.chosen.get(k) else U.GREY)
                   for k, n in sorted(self.offer.items(), key=lambda kv: card_sort(kv[0]))]
        self.give = U.ListMenu(entries, "Give %d of %d" % (sum(self.chosen.values()), TRADE_GIVE), index=index)

    def change(self, cid, d):
        n = self.chosen.get(cid, 0) + d
        if n < 0 or n > self.offer[cid] or (d > 0 and sum(self.chosen.values()) >= TRADE_GIVE):
            return
        self.chosen[cid] = n
        if not n:
            del self.chosen[cid]
        if sum(self.chosen.values()) == TRADE_GIVE:
            self.result = ("trade", self.want, dict(self.chosen))
            return
        self.build_give(self.give.index)

    def render(self, event_list):
        presses, taps = self.input.read(event_list)
        if self.stage == "set":
            r = self.sets.handle(presses, taps)
            if r and r[0] == "cancel":
                self.result = ("cancel",)
            elif r and r[0] == "select":
                self.open_set(r[1].value)
        elif self.stage == "card":
            r = self.cards.handle(presses, taps)
            if r and r[0] == "cancel":
                self.stage = "set"
            elif r and r[0] == "select":
                self.pick(r[1].value)
        elif self.stage == "give":
            r = self.give.handle(presses, taps)
            if r and r[0] == "cancel":
                self.stage = "card"
            elif r and r[0] in ("select", "right"):
                self.change(r[1].value, 1)
            elif r and r[0] == "left":
                self.change(r[1].value, -1)
        if self.result is None:
            self.draw()

    def draw(self):
        s = self.screen
        U.dim(s, 170)
        menu = {"set": self.sets, "card": self.cards, "give": getattr(self, "give", None)}[self.stage]
        cur = menu.current
        if self.stage == "give" and self.want:
            U.card_panel(s, CARDS[self.want], (16, 20))
        elif cur is not None and getattr(cur, "card", None) is not None:
            U.card_panel(s, cur.card, (16, 20))
        menu.draw(s, pygame.Rect(270, 12, 362, 436))
        if self.stage == "give":
            msg = ("Here are your %s-ranked cards that are not currently in any deck. Please choose %d to "
                   "trade away for %s." % (self.tier, TRADE_GIVE, TX.clean(CARDS[self.want].name)))
        else:
            msg = "Which card would you like?"
        U.gbc_help(s, msg, (4, 456, 632, 116))


# ---------------------------------------------------------------- Charity
def charity_talk(inner_context):
    pd = inner_context.player_data
    face = characters.load_portrait_file("Charity.png")
    g = Gauntlet(inner_context)
    say = lambda text: g.say(text, "Charity", face)
    g.steps.append(say("Welcome to the trading post. Would you like to make a trade?"))

    def done(gt):
        r = gt.data["screen"].result
        if r[0] == "trade":
            _kind, want, give = r
            if not trade(pd, want, give):
                gt.insert([say("I'm sorry. Those cards aren't available for this trade.")])
                return
            map_helpers.autosave(inner_context)
            gt.insert([say("Here you go! One %s, just as you requested. We hope you have enjoyed the "
                           "experience and we hope to see you again soon!" % TX.clean(CARDS[want].name))])
        elif r[0] == "short":
            gt.insert([say("I'm sorry, you don't have enough %s-ranked cards that aren't in any decks. "
                           "Please feel free to correct this and try again." % r[1])])
        else:
            gt.insert([say("Ah, well. Come back any time.")])

    def screen():
        gt_screen = TradeScreen(inner_context.screen, pd)
        g.data["screen"] = gt_screen
        return gt_screen

    def answer(gt, value):
        if value == "yes":
            left = wins_needed(pd)
            if left:
                gt.insert([say("I am very sorry, but you still need to win %d duel%s before you can trade "
                               "here again. Good luck with your duels!" % (left, "" if left == 1 else "s"))])
            else:
                gt.insert([say("Excellent!"), ("overlay", screen), ("call", done)])
        elif value == "info":
            gt.insert([say("I trade cards from sets you have unlocked. In exchange you'll need to give up 5 "
                           "cards that are 1 tier lower. Once you make a trade, you'll need to win three duels "
                           "elsewhere before you can trade again."),
                       say("Please note that cards obtained from the trading post will not count towards the "
                           "completion of your card binder.")])
        else:
            gt.insert([say("Ah, well. Come back any time.")])

    g.steps.append(("choice", "Make a trade?", [("Yes", "yes"), ("Information", "info"), ("No", "no")], answer))
    g.start()


# ---------------------------------------------------------------- Jumbo Stevo
def jumbo_talk(inner_context):
    import audio
    import booster_fx
    pd = inner_context.player_data
    face = characters.load_portrait_file("jumbo steve.png")
    g = Gauntlet(inner_context)
    g.steps.append(g.say("My deck uses only the largest cards! Jumbo promotional cards are where it's at! "
                         "Game balance? Never heard of it!", JUMBO, face))
    if not pd.deck:
        g.steps.append(g.say("(You don't have a deck yet!)"))
        g.start()
        return
    difficulty, deck = D.NPC_DECKS[JUMBO]
    first = not pd.beaten.get(JUMBO, 0)

    def after(gt, result):
        if result != "win":
            pd.coins += D.loss_coins()
            gt.insert([gt.say("You received %d coins for taking part." % D.loss_coins())])
            return
        coins = D.win_coins(JUMBO, rematch=not first, pd=pd)
        pd.coins += coins
        if first:
            import achievements
            achievements.earn(43)
            achievements.flush()
            pack = list(JUMBO_PROMOS)
            audio.jingle("medal")
            gt.insert([gt.say("Here you go. One copy of each jumbo promotional card.", JUMBO, face),
                       gt.say("You received %d coins and %d promo cards!" % (coins, len(pack))),
                       ("overlay", booster_fx.reward_opening(inner_context, [pack], count_as_pack=False))])
        else:
            gt.insert([gt.say("Big cards, big losses. I'll be back with bigger ones!", JUMBO, face),
                       gt.say("You received %d coins!" % coins)])

    def answer(gt, yes):
        if yes:
            gt.insert([("duel", dict(name=JUMBO, deck=deck, difficulty=difficulty, portrait=face, after=after, achievement_encounter="optional"))])

    g.steps.append(("choice", "Challenge Jumbo Stevo?", [("Duel!", True), ("Not now", False)], answer))
    g.start()


# ---------------------------------------------------------------- the room
class CharityCounter:
    def __init__(self):
        self.rect = pygame.Rect(4 * T, 4 * T, 2 * T, T)     # the counter in front of her

    def interact_object(self, inner_context):
        charity_talk(inner_context)


class JumboSofa:
    def __init__(self):
        self.rect = pygame.Rect(1 * T, 6 * T, T, T)

    def interact_object(self, inner_context):
        jumbo_talk(inner_context)


class TradingPost:
    def __init__(self):
        img = pygame.image.load(os.path.join("assets", "maps", "trading post.png"))
        self.bg_image = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
        self.obstacles = [pygame.Rect(x * T, y * T, T, T) for y, row in enumerate(ROOM)
                          for x, c in enumerate(row) if c == "#"]
        self.step_triggers = [TradingPostExit]
        self.interact_object_triggers = [CharityCounter, JumboSofa]


class TradingPostExit(mapinfo.BaseExitClass):
    def __init__(self):
        self.rect = pygame.Rect(4 * T, 10 * T, 2 * T, T)
        self.new_x, self.new_y = DOOR[0] * T, DOOR[1] * T
        self.facing_direction = "down"
        self.replacement_map = mapinfo.NeoContinent


def enter(inner_context):
    pc = inner_context.player_character
    pc.rect.x, pc.rect.y = ARRIVE[0] * T, ARRIVE[1] * T
    pc.facing_direction = "up"
    pc.map_exit_change_facing()
    map_helpers.reload_map(inner_context, TradingPost)
