"""The airport card shop: Penny sells booster packs and whole boxes of each island set.

    shop.clerk(npc, ic)      # what talking to Penny (or her counter) does
    Shop(ic)                 # the shop screen, an overlay with render(event_list) / active()

Coins come from duels and tournaments (economy.py).
"""
import math

import pygame
import pixel_font

import audio
import board_gbc as B
import booster_fx
import map_helpers
import pack_art
import tcg_decks as D
import tcg_ui as U
from gauntlet import Gauntlet
from tcg.cards import CARDS
from tcg import text as T

CLERK = "Penny"
SHOP_SETS = D.TCG_ISLAND_SETS
ALL_RARE_SETS = frozenset(("si1", "basep"))


def pack_contents(set_id, *, detailed=False):
    if set_id in ALL_RARE_SETS:
        return "9 rare cards"
    return "9 cards: 1 rare, 3 uncommons and 5 commons" if detailed else "9 cards, 1 rare"
CYCLE = 1200                      # ms each pack shows in the preview


def owned(pd, set_id):
    """(different cards owned, cards in the set), regardless of acquisition source."""
    ids = [k for k, c in CARDS.items() if c.set == set_id]
    return sum(1 for k in ids if pd.card_pool.get(k, 0) > 0), len(ids)


def coins_text(n):
    return "{:,} coins".format(n)


def clerk(npc, ic):
    pd = ic.player_data
    g = Gauntlet(ic)
    name = npc.name if npc else CLERK
    portrait = (npc.portrait if npc else None) or clerk_portrait()
    say = lambda text: g.steps.append(g.say(text, name, portrait))
    if not pd.event_flags.get("met_penny"):
        pd.event_flags["met_penny"] = True
        say("Welcome to the airport card shop! I'm Penny. With the flights grounded, my stock is "
            "stuck here... so it's all for sale!")
        say("A box holds %d packs and costs less than buying them one by one. Unlock a newer group of sets, "
            "and the earlier sets go 20%% off. You earn coins by duelling." % D.BOX_PACKS)
        say("The newer sets stay locked in the back until you've earned some club medals. "
            "Rules of the island, sorry!")
    else:
        say("Welcome back! You have %s. Take a look!" % coins_text(pd.coins))
    g.steps.append(("overlay", lambda: Shop(ic)))
    g.steps.append(g.say("Thanks for coming! Good luck with your new cards!", name, portrait))
    g.start(npc)
    return g


def neo_clerk(npc, ic):
    """Polly shares the other airport counter's catalog and medal unlocks."""
    pd = ic.player_data
    g = Gauntlet(ic)
    name = "Polly"
    portrait = clerk_portrait()
    if not pd.event_flags.get("met_polly"):
        pd.event_flags["met_polly"] = True
        g.steps.append(g.say("Welcome to Neo Continent! I'm Polly. My sister Penny runs the "
                             "other airport counter. We stock the same packs and boxes.", name, portrait))
    else:
        g.steps.append(g.say("Back for boosters? You have %s." % coins_text(pd.coins), name, portrait))
    g.steps.append(("overlay", lambda: Shop(ic, name, counter_label="NEO AIRPORT COUNTER")))
    g.steps.append(g.say("Thanks for stopping by! Good luck on Neo Continent.", name, portrait))
    g.start(npc)
    return g


NEO_OUTPOSTS = {
    "Perrie": ("Trading Post", "We're right next to the Trading Post. Charity handles trades; I sell booster packs and boxes."),
    "Pansy": ("Neo Stadium", "Stock up before facing the Grandmasters! I sell the same boosters as Polly at the airport."),
    "Petunia": ("Lakeside Hall", "Between challenges, you can stock up on packs and boxes right here."),
}


def neo_outpost_clerk(npc, ic):
    """The three Neo outposts all use the normal shared shop and medal gates."""
    pd = ic.player_data
    name = npc.name
    place, welcome = NEO_OUTPOSTS[name]
    portrait = clerk_portrait()
    g = Gauntlet(ic)
    visited = pd.event_flags.setdefault("met_neo_outpost_clerks", [])
    if name not in visited:
        visited.append(name)
        g.steps.append(g.say("Hi! I'm %s. %s" % (name, welcome), name, portrait))
    else:
        g.steps.append(g.say("Back for boosters? You have %s." % coins_text(pd.coins), name, portrait))
    g.steps.append(("overlay", lambda: Shop(ic, name, counter_label=place.upper() + " COUNTER")))
    g.steps.append(g.say("Good luck with your next duel!", name, portrait))
    g.start(npc)
    return g


def lounge_clerk(npc, ic):
    """The card counter in a club lounge: one of Penny's sisters runs each one."""
    pd = ic.player_data
    g = Gauntlet(ic)
    name = npc.name
    portrait = clerk_portrait()
    say = lambda text: g.steps.append(g.say(text, name, portrait))
    met = pd.event_flags.setdefault("met_lounge_clerks", [])
    if name not in met:
        met.append(name)
        say("Welcome to the %s Club lounge! I'm %s. My sister Penny runs the airport shop, and "
            "the rest of us keep a card counter in every club." % (npc.club, name))
        say("New sets open as you win club medals. Once a newer group is on the shelf, the older sets are "
            "20% off, packs and boxes alike.")
    else:
        say("Welcome back to the %s Club lounge! You have %s." % (npc.club, coins_text(pd.coins)))
    g.steps.append(("overlay", lambda: Shop(ic, name, counter_label="CLUB COUNTER")))
    g.steps.append(g.say("Good luck in there! The club's duellists are waiting.", name, portrait))
    g.start(npc)
    return g


class Shop:
    def __init__(self, ic, clerk_name=None, *, counter_label="AIRPORT COUNTER"):
        self.clerk_name = clerk_name or CLERK
        self.counter_label = counter_label
        self.ic = ic
        self.pd = ic.player_data
        self.picture = ic.screen
        import display
        self.width = 768 if display.eff_mode() == 3 else 1024
        self.canvas = pygame.Surface((self.width, 576)).convert()
        self.head = pygame.Rect(12, 8, self.width - 24, 56)
        self.left = pygame.Rect(12, 72, 354 if self.width == 768 else 452, 348)
        self.show = pygame.Rect(self.left.right + 8, 72, self.width - self.left.right - 20, 348)
        self.talk = pygame.Rect(12, 428, self.width - 24, 140)
        self.screen = self.canvas
        self.input = U.Input()
        self.backdrop = None
        self.mode = "sets"            # sets -> items -> confirm -> opening / catalog
        self.done = False
        self.message = ""
        self.opening = None
        self.t0 = pygame.time.get_ticks()
        self.sets = U.ListMenu(self.set_entries(), "Which set?", row_h=34)
        self.items = None
        self.confirm = None
        self.confirm_what = None
        self.catalog = None

    # ---------------------------------------------------------------- menus
    def set_entries(self):
        out = []
        for sid in SHOP_SETS:
            if not D.set_open(sid, self.pd.beaten):          # opened by medals (tcg_decks.SET_UNLOCKS)
                out.append(U.Entry("???", sid, right=D.needs_text(sid)))
                continue
            have, total = owned(self.pd, sid)
            out.append(U.Entry(D.SET_NAMES[sid], sid, right="%d/%d" % (have, total)))
        return out

    def item_entries(self):
        return [U.Entry("Booster pack", "pack", right=str(D.pack_price(self.set_id, self.pd))),
                U.Entry("Booster box", "box", right="{:,}".format(D.box_price(self.set_id, self.pd))),
                U.Entry("View set", "catalog"), U.Entry("Back", "back")]

    @property
    def set_id(self):
        return self.sets.current.value

    def price(self, what):
        return D.pack_price(self.set_id, self.pd) if what == "pack" else D.box_price(self.set_id, self.pd)

    def describe(self):
        name = D.SET_NAMES[self.set_id]
        if self.mode == "sets" and not D.set_open(self.set_id, self.pd.beaten):
            return "A set I can't sell you yet. Come back with %s!" % D.needs_text(self.set_id)
        sale = " This set is 20% off." if D.shop_discount(self.set_id, self.pd) else ""
        if self.mode == "sets":
            have, total = owned(self.pd, self.set_id)
            return "%s: %d/%d collected. Each pack: %s.%s" % (
                name, have, total, pack_contents(self.set_id, detailed=True), sale)
        what = (self.confirm_what if self.mode == "confirm" else self.items.current.value)
        if what == "pack":
            return "One %s booster pack: %s. %s.%s" % (
                name, pack_contents(self.set_id), coins_text(self.price("pack")), sale)
        if what == "box":
            save = self.price("pack") * D.BOX_PACKS - self.price("box")
            return "%d %s packs for %s. Save %s versus single packs.%s" % (
                D.BOX_PACKS, name, coins_text(self.price("box")), coins_text(save), sale)
        if what == "catalog":
            return "Browse all the cards you could find in this set before you buy."
        return "Pick another set."

    # ---------------------------------------------------------------- loop
    def active(self):
        return not self.done

    def render(self, event_list):
        if self.done:
            return
        import display
        if self.backdrop is None:
            self.backdrop = display.wide_backdrop(self.picture, self.canvas.get_size())
        if self.mode == "opening":
            self.opening.render(event_list)
            if not self.opening.active():
                self.mode = "items"
                self.message = "Enjoy your cards! You have %s left." % coins_text(self.pd.coins)
                self.sets.entries = self.set_entries()
                self.draw()
                display.want_canvas(self.canvas)
            return
        presses, taps = self.input.read(event_list)
        if self.mode == "sets":
            r = self.sets.handle(presses, taps)
            if r and r[0] == "cancel":
                self.done = True
                return
            if r and r[0] == "select" and not D.set_open(self.set_id, self.pd.beaten):
                audio.sfx("error")
                self.message = "Win %s and I'll open that box for you!" % D.needs_text(self.set_id)
            elif r and r[0] == "select":
                self.mode = "items"
                self.items = U.ListMenu(self.item_entries(), D.SET_NAMES[self.set_id], row_h=40)
                self.message = ""
        elif self.mode == "items":
            r = self.items.handle(presses, taps)
            if r and (r[0] == "cancel" or (r[0] == "select" and r[1].value == "back")):
                self.mode = "sets"
                self.message = ""
            elif r and r[0] == "select":
                what = r[1].value
                if what == "catalog":
                    self.catalog = SetCatalog(self.pd, self.set_id, self.width)
                    self.mode = "catalog"
                    self.message = ""
                elif self.pd.coins < self.price(what):
                    audio.sfx("error")
                    self.message = "That costs %s, and you have %s. Win some duels and come back!" % (
                        coins_text(self.price(what)), coins_text(self.pd.coins))
                else:
                    self.confirm_what = what
                    label = "a booster pack" if what == "pack" else "a booster box"
                    self.confirm = U.ListMenu([U.Entry("Buy it!", True), U.Entry("No thanks", False)],
                                              "Buy %s for %s?" % (label, coins_text(self.price(what))), row_h=40)
                    self.mode = "confirm"
                    self.message = ""
        elif self.mode == "catalog":
            if self.catalog.handle(presses, taps):
                self.mode = "items"
                self.catalog = None
        elif self.mode == "confirm":
            r = self.confirm.handle(presses, taps)
            if r and (r[0] == "cancel" or (r[0] == "select" and not r[1].value)):
                self.mode = "items"
            elif r and r[0] == "select":
                if self.buy(self.confirm_what):
                    self.opening.render([])
                    return
        self.draw()
        display.want_canvas(self.canvas)

    def buy(self, what):
        if what not in ("pack", "box") or self.mode == "opening":
            return False
        cost = self.price(what)
        if not D.set_open(self.set_id, self.pd.beaten) or self.pd.coins < cost:
            self.mode = "items"
            return False
        n = 1 if what == "pack" else D.BOX_PACKS
        packs = [D.set_booster(self.set_id) for _ in range(n)]
        if not all(packs):
            self.mode = "items"
            return False
        self.pd.coins -= cost
        import achievements
        achievements.bought(self.pd, cost, what)
        audio.jingle("booster")
        # Keep the same canvas, scale and virtual button geometry throughout a purchase.
        self.opening = booster_fx.open_packs(self.ic, packs, canvas=self.canvas)
        self.opening.viewport.freeze(self.canvas)
        if what == "box":            # the box drops in and bursts open first (reward_fx)
            import reward_fx
            self.opening = reward_fx.BoxOpening(self.canvas, self.set_id, self.opening)
            self.opening.viewport.freeze(self.canvas)
        map_helpers.autosave(self.ic)
        self.mode = "opening"
        return True

    # ---------------------------------------------------------------- drawing
    def draw(self):
        s = self.screen
        t = pygame.time.get_ticks()
        s.blit(self.backdrop, (0, 0))
        s.blit(backdrop_tint(), (0, 0))
        self.draw_header(s)
        if self.mode == "catalog":
            self.catalog.draw(s, t)
            return
        if self.mode == "sets":
            self.draw_sets(s, self.left)
        else:
            self.draw_items(s, self.left)
        self.draw_window(s, self.show, t)
        self.draw_talk(s, self.talk)
        if self.mode == "confirm":
            self.draw_confirm(s)

    def draw_header(self, s):
        frame(s, self.head)
        title_w = U.text(s, "CARD SHOP", (self.head.x + 18, self.head.y + 5), U.F40, GOLD, shadow=INK)
        counter = D.SET_NAMES[self.set_id].upper() if self.mode == "catalog" else self.counter_label
        cx = self.head.x + 38 + title_w
        counter_room=max(70,self.head.right-cx-max(185,U.F32.size("{:,}".format(self.pd.coins))[0]+65))
        counter_font=U.F32.fit_width(counter,counter_room,min_size=20) if pixel_font.SIZE else U.F32
        U.text(s,U.fit(counter,counter_font,counter_room),(cx,self.head.y+10),counter_font,LABEL)
        w = U.text(s, "{:,}".format(self.pd.coins), (self.head.right - 18, self.head.y + 10), U.F32, WHITE, right=True)
        s.blit(coin(24), (self.head.right - 18 - w - 32, self.head.y + 16))

    def draw_sets(self, s, rect):
        m = self.sets
        frame(s, rect)
        U.text(s, "WHICH SET?", (rect.x + 16, rect.y + 10), U.F32, GOLD, shadow=INK)

        def row(i, e, r, on):
            if not D.set_open(e.value, self.pd.beaten):          # locked: no name, no count
                chip = pygame.Rect(r.x + 18, r.y + 6, 10, r.h - 12)
                pygame.draw.rect(s, (72, 72, 96), chip)
                pygame.draw.rect(s, INK, chip, 2)
                U.text(s, "???", (r.x + 38, r.y + 3), U.F32.at_most(None,r.h-7,"???") if pixel_font.SIZE else U.F32, WHITE if on else (110, 110, 140))
                U.text(s, D.needs_text(e.value), (r.right - 10, r.y + 3), U.F32.at_most(r.w-105,r.h-7,D.needs_text(e.value),min_size=16) if pixel_font.SIZE else U.F32, (150, 150, 180), right=True)
                return
            have, total = owned(self.pd, e.value)
            col = SET_COLOURS.get(e.value, (96, 96, 152))
            chip = pygame.Rect(r.x + 18, r.y + 6, 10, r.h - 12)
            pygame.draw.rect(s, shade(col, 1.25), chip)
            pygame.draw.rect(s, INK, chip, 2)
            done = have >= total
            count = "%d/%d" % (have, total)
            row_font=U.F32.at_most(None,r.h-10,count,min_size=24) if pixel_font.SIZE else U.F32
            count_w = row_font.size(count)[0]
            name_w = r.w - 38 - 10 - count_w - (25 if done else 9)
            U.text(s, U.fit(e.label, row_font, name_w), (r.x + 38, r.y + 1), row_font, WHITE if on else LABEL)
            U.text(s, count, (r.right - 10, r.y + 1), row_font, GOLD if done else LABEL, right=True)
            bar(s, pygame.Rect(r.x + 38, r.bottom - 7, r.w - 50, 4), have / max(1, total), col)
            if done:
                star(s, r.right - 10 - count_w - 14, r.y + 14)

        list_rows(s, m, pygame.Rect(rect.x + 6, rect.y + 44, rect.w - 12, rect.h - 52), 46, row)

    def draw_items(self, s, rect):
        m = self.items
        frame(s, rect)
        U.text(s, U.fit(D.SET_NAMES[self.set_id].upper(), U.F32, rect.w - 32), (rect.x + 16, rect.y + 10),
               U.F32, GOLD, shadow=INK)
        save = D.pack_price(self.set_id, self.pd) * D.BOX_PACKS - D.box_price(self.set_id, self.pd)
        subs = {"pack": pack_contents(self.set_id), "box": "%d packs, save %d" % (D.BOX_PACKS, save), "catalog": "Browse cards", "back": "Other sets"}

        def row(i, e, r, on):
            room=r.w-30-(U.F32.size("{:,}".format(self.price(e.value)))[0]+30 if e.value in ("pack","box") else 0)
            title_font=U.F32.fit_width(e.label,room,min_size=24) if pixel_font.SIZE else U.F32
            subtitle=subs.get(e.value,"")
            sub_font=U.F24.at_most(room,27,subtitle,min_size=18) if pixel_font.SIZE else U.F24
            U.text(s,e.label,(r.x+20,r.y-1 if pixel_font.SIZE else r.y+1),title_font,WHITE if on else LABEL)
            U.text(s,subtitle,(r.x+20,r.y+(22 if pixel_font.SIZE else 23)),sub_font,LABEL if on else MUTED)
            if e.value in ("pack", "box"):
                price = self.price(e.value)
                ok = self.pd.coins >= price
                w = U.text(s, "{:,}".format(price), (r.right - 10, r.y + 14), U.F32.at_most(None,r.h-16,"{:,}".format(price)) if pixel_font.SIZE else U.F32, GOLD if ok else POOR, right=True)
                s.blit(coin(16), (r.right - 10 - w - 22, r.y + 18))

        list_rows(s, m, pygame.Rect(rect.x + 6, rect.y + 44, rect.w - 12, 4 * 50), 50, row)
        # the player's collection of this set
        have, total = owned(self.pd, self.set_id)
        y = rect.bottom - 84
        pygame.draw.rect(s, B.PANEL_EDGE, (rect.x + 16, y, rect.w - 32, 2))
        U.text(s, "YOUR COLLECTION", (rect.x + 18, y + 10), U.F32.at_most(rect.w-48-U.F32.size("%d/%d"%(have,total))[0],31,"YOUR COLLECTION",min_size=18) if pixel_font.SIZE else U.F32, GOLD)
        U.text(s, "%d/%d" % (have, total), (rect.right - 18, y + 10), U.F32, WHITE, right=True)
        col = SET_COLOURS.get(self.set_id, (96, 96, 152))
        bar(s, pygame.Rect(rect.x + 18, y + 43, rect.w - 36, 6), have / max(1, total), col)
        U.text(s, "%d%% of the set" % (100 * have // max(1, total)), (rect.x + 18, y + 48), U.F32, LABEL)

    def showing(self):
        """'box' or 'pack': what the shop window shows."""
        if self.mode == "sets":
            return "box"
        what = self.confirm_what if self.mode == "confirm" else self.items.current.value
        return "box" if what == "box" else "pack"

    def draw_window(self, s, rect, t):
        sid = self.set_id
        locked = not D.set_open(sid, self.pd.beaten)
        col = (72, 72, 96) if locked else SET_COLOURS.get(sid, (96, 96, 152))
        frame(s, rect)
        inner = rect.inflate(-8, -8)
        if locked:
            pygame.draw.rect(s, (24, 24, 40), inner)
        else:
            s.blit(window_back(sid, inner.size), inner.topleft)
        floor = inner.bottom - 54
        centre = (inner.centerx, (inner.y + 30 + floor) // 2 + 8)
        s.blit(rays(inner.size, centre[0] - inner.x, centre[1] - inner.y, t, col), inner.topleft)
        # the shelf the box or pack stands on
        pygame.draw.rect(s, shade(col, 0.35), (inner.x, floor, inner.w, inner.bottom - floor))
        pygame.draw.rect(s, shade(col, 0.8), (inner.x, floor, inner.w, 2))
        pygame.draw.rect(s, INK, (inner.x, floor + 2, inner.w, 2))

        what = "box" if locked else self.showing()
        art = pack_art.set_box_sprite(sid) if what == "box" else None
        packs = pack_art.set_pack_sprites(sid)
        k = (t - self.t0) // CYCLE % len(packs)
        if art is None:
            art = packs[k]
            what = "pack"
        room = floor - inner.y - 34
        if art.get_height() > room:
            f = room / art.get_height()
            art = pygame.transform.scale(art, (int(art.get_width() * f) // 2 * 2, int(art.get_height() * f) // 2 * 2))
        bob = 2 * round(math.sin(t / 420.0))
        base = floor + 6
        sh = pygame.Rect(0, 0, art.get_width() + 16, 12)
        sh.midbottom = (inner.centerx, base + 4)
        shadow = pygame.Surface(sh.size, pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 110), shadow.get_rect())
        s.blit(shadow, sh.topleft)
        if locked:                                  # a dark shape of the box: what it is stays a surprise
            art = art.copy()
            art.fill((14, 14, 26, 255), special_flags=pygame.BLEND_RGBA_MIN)
            art.fill((14, 14, 26, 0), special_flags=pygame.BLEND_RGBA_MAX)
        r = art.get_rect(midbottom=(inner.centerx, base - 2 + bob))
        s.blit(art, r)
        if locked:
            U.text(s, "?", r.center, U.F40, (150, 150, 180), center=True)
            ribbon(s, inner, "LOCKED", col)
            U.text(s, "Needs " + D.needs_text(sid), (inner.centerx, inner.bottom - 34), U.F32.at_most(inner.w-18,30,"Needs "+D.needs_text(sid),min_size=16) if pixel_font.SIZE else U.F32, WHITE,
                   center=True, shadow=INK)
            return
        for j, (dx, dy) in enumerate(((-0.62, 0.18), (0.6, 0.3), (-0.5, 0.78), (0.55, 0.85))):
            phase = (t // 90 + j * 7) % 24
            if phase < 8:
                x = r.centerx + int(dx * (r.w // 2 + 22)) // 2 * 2
                y = r.y + int(dy * r.h) // 2 * 2
                sparkle(s, x, y, 2 if phase in (3, 4) else 1)

        ribbon(s, inner, D.SET_NAMES[sid].upper(), col)
        # price tag, and which of the set's packs is showing
        price = self.price(what)
        label = "{:,}".format(price)
        discount = D.shop_discount(sid, self.pd)
        if discount:
            U.text(s, "-%d%%" % discount, (inner.x + 12, inner.bottom - 72), U.F32, GOLD, shadow=INK)
        tw = U.F32.size(label)[0] + 40
        tag = pygame.Rect(inner.x + 10, inner.bottom - 43, tw, 38)
        pygame.draw.rect(s, INK, tag.inflate(4, 4), border_radius=6)
        pygame.draw.rect(s, (252, 236, 180), tag, border_radius=4)
        pygame.draw.rect(s, (200, 152, 40), tag, 2, border_radius=4)
        s.blit(coin(16), (tag.x + 8, tag.y + 11))
        U.text(s, label, (tag.x + 30, tag.y + 4), U.F32.at_most(tw-32,30,label,min_size=22) if pixel_font.SIZE else U.F32, (96, 56, 8))
        word = "BOX x%d" % D.BOX_PACKS if what == "box" else "PACK"
        U.text(s, word, (inner.right - 12, inner.bottom - 41), U.F32, WHITE, right=True, shadow=INK)
        if what == "pack" and len(packs) > 1:
            x0 = inner.right - 12 - U.F32.size(word)[0] - 14 - 12 * len(packs)
            for j in range(len(packs)):
                d = pygame.Rect(x0 + j * 12, inner.bottom - 28, 6, 6)
                pygame.draw.rect(s, GOLD if j == k else shade(col, 0.6), d)
                pygame.draw.rect(s, INK, d.inflate(2, 2), 1)

    def draw_talk(self, s, rect):
        """Penny's portrait with her name below it, and what she says."""
        port = pygame.Rect(rect.x, rect.y, 124, rect.h - 36)
        B.game_box(s, port)
        img = clerk_portrait(2)
        s.blit(img, img.get_rect(center=port.center))
        tab = pygame.Rect(rect.x, port.bottom + 2, 124, 34)
        B.game_box(s, tab)
        pygame.draw.rect(s, (0, 0, 200), tab.inflate(-6, -6))
        U.text(s, U.fit(self.clerk_name, U.F32, tab.w - 18), (tab.centerx, tab.y - 1), U.F32.at_most(tab.w-18,34,self.clerk_name,min_size=18) if pixel_font.SIZE else U.F32, WHITE, center=True)
        U.help_box(s, self.message or self.describe(), (rect.x + 132, rect.y, rect.w - 132, rect.h), font=U.F32)

    def draw_confirm(self, s):
        U.dim(s, 120)
        r = pygame.Rect((self.width - 480)//2, 182, 480, 212)
        frame(s, r)
        y = r.y + 12
        confirm_font=U.F32
        if pixel_font.SIZE:
            for sz in range(U.F32.point_size,18,-1):
                f=U.F32.at_size(sz)
                if len(U.wrap(self.confirm.title,f,r.w-32))<=2 and f.get_height()<=33:
                    confirm_font=f
                    break
        for line in U.wrap(self.confirm.title,confirm_font,r.w - 32)[:2]:
            U.text(s, line, (r.x + 16, y), confirm_font, GOLD, shadow=INK)
            y += 33

        def row(i, e, rr, on):
            U.text(s, e.label, (rr.x + 20, rr.y + 6), U.F32, WHITE if on else LABEL)

        list_rows(s, self.confirm, pygame.Rect(r.x + 6, y + 8, r.w - 12, r.bottom - y - 14), 48, row)


# ---------------------------------------------------------------- the shop's look
# laid out on a 1024 x 576 (16:9) canvas
HEAD = pygame.Rect(12, 8, 1000, 56)
LEFT = pygame.Rect(12, 72, 452, 348)
SHOW = pygame.Rect(472, 72, 540, 348)
TALK = pygame.Rect(12, 428, 1000, 140)

INK, GOLD, WHITE, LABEL = B.INK, B.GOLD, B.WHITE, B.LABEL
MUTED = (128, 128, 176)
POOR = (232, 96, 88)
# each set's colour, taken from its box
SET_COLOURS = {"base1": (32, 88, 168), "base2": (56, 136, 64), "base3": (168, 128, 88), "base4": (40, 64, 168),
               "base5": (168, 40, 48), "gym1": (48, 128, 88), "gym2": (216, 120, 40)}
_look = {}


def pack_eligible(card):
    """Match the actual shop booster pool without drawing cards or advancing RNG."""
    return (D.in_boosters(card) and not (card.kind == "energy" and not card.special)
            and D.playable(card))


def card_number(cid):
    tail = cid.rsplit("-", 1)[-1]
    digits = "".join(ch for ch in tail if ch.isdigit())
    return int(digits) if digits else 9999, tail


class SetCatalog:
    """Read-only shop set checklist, including unowned cards and pack availability.

    The default view is the actual booster pool. All Cards shows the rest of
    the printed set (e.g. basic Energy and gifts) explicitly marked unavailable.
    Neither browsing nor opening card details calls the pack generator.
    """
    LIST = pygame.Rect(12, 72, 568, 438)
    VIEW = pygame.Rect(588, 72, 424, 438)
    FILTER = pygame.Rect(422, 82, 150, 38)
    PREV = pygame.Rect(12, 518, 122, 50)
    NEXT = pygame.Rect(144, 518, 122, 50)
    BACK = pygame.Rect(274, 518, 160, 50)
    READ = pygame.Rect(588, 518, 424, 50)
    CARD = pygame.Rect(691, 82, 218, 300)
    ROW_H = 46
    VISIBLE = 8

    def __init__(self, pd, sid, width=1024):
        self.pd, self.sid = pd, sid
        if width == 768:
            self.LIST = pygame.Rect(12, 72, 454, 438)
            self.VIEW = pygame.Rect(474, 72, 282, 438)
            self.FILTER = pygame.Rect(306, 82, 150, 38)
            self.PREV = pygame.Rect(12, 518, 104, 50)
            self.NEXT = pygame.Rect(124, 518, 104, 50)
            self.BACK = pygame.Rect(236, 518, 122, 50)
            self.READ = pygame.Rect(474, 518, 282, 50)
            self.CARD = pygame.Rect(self.VIEW.centerx - 109, 82, 218, 300)
        self.all_ids = sorted((k for k, c in CARDS.items() if c.set == sid), key=card_number)
        self.pack_ids = [k for k in self.all_ids if pack_eligible(CARDS[k])]
        self.all_cards = False
        self.ids = self.pack_ids
        self.index = self.top = 0
        self.detail = None
        self.detail_offset = (width - 640) // 2

    @property
    def current(self):
        return self.ids[self.index] if self.ids else None

    def rows(self):
        return [(i, pygame.Rect(self.LIST.x + 8, self.LIST.y + 56 + (i - self.top) * self.ROW_H,
                                self.LIST.w - 16, self.ROW_H - 4))
                for i in range(self.top, min(len(self.ids), self.top + self.VISIBLE))]

    def move(self, i):
        if not self.ids:
            return
        before = self.index
        self.index = max(0, min(len(self.ids) - 1, i))
        self.top = min(max(self.top, self.index - self.VISIBLE + 1), self.index)
        if before != self.index:
            audio.sfx("move")

    def toggle_filter(self):
        old = self.current
        self.all_cards = not self.all_cards
        self.ids = self.all_ids if self.all_cards else self.pack_ids
        self.index = self.top = 0
        if old in self.ids:
            self.move(self.ids.index(old))
        audio.sfx("select")

    def open_detail(self):
        if self.current is not None:
            import duel_zoom as Z
            # Pure card data, no live Mon/actions: the shared sheet cannot play a card.
            self.detail = Z.CardView([(CARDS[k], None, "", None) for k in self.ids], self.index)

    def handle(self, presses, taps):
        if self.detail is not None:
            # CardView draws in the centred 640x576 surface, as in the duel.
            inner_taps = [(x - self.detail_offset, y) for x, y in taps]
            if any(b in ("up", "down") for b in presses):
                for b in presses:
                    if b in ("up", "down"):
                        self.detail.flip(-1 if b == "up" else 1)
            if self.detail.handle([b for b in presses if b not in ("up", "down")], inner_taps):
                self.move(self.detail.index)
                self.detail = None
                audio.sfx("back")
            return False
        for b in presses:
            if b in ("cancel", "start"):
                audio.sfx("back")
                return True
            if b == "select":
                self.toggle_filter()
            elif b == "affirm":
                self.open_detail()
                return False
            elif b in ("up", "down", "left", "right"):
                self.move(self.index + {"up": -1, "down": 1, "left": -self.VISIBLE,
                                        "right": self.VISIBLE}[b])
        for pos in taps:
            if self.BACK.collidepoint(pos):
                audio.sfx("back")
                return True
            elif self.PREV.collidepoint(pos):
                self.move(self.index - self.VISIBLE)
            elif self.NEXT.collidepoint(pos):
                self.move(self.index + self.VISIBLE)
            elif self.FILTER.collidepoint(pos):
                self.toggle_filter()
            elif self.READ.collidepoint(pos) or self.CARD.collidepoint(pos):
                self.open_detail()
                return False
            else:
                for i, r in self.rows():
                    if r.collidepoint(pos):
                        self.move(i)
                        break
        return False

    def draw(self, s, now):
        import display
        frame(s, self.LIST)
        frame(s, self.VIEW)
        count = len(self.ids)
        label = "All cards (%d)" % count if self.all_cards else "Pack cards (%d)" % count
        U.text(s, U.fit(label, U.F32, self.LIST.w - self.FILTER.w - 32),
               (self.LIST.x + 14, self.LIST.y + 13), U.F32, GOLD)

        def button(r, label, enabled=True):
            pygame.draw.rect(s, (52, 52, 112) if enabled else (36, 38, 62), r)
            pygame.draw.rect(s, GOLD if enabled else B.PANEL_EDGE, r, 2)
            U.text(s, U.fit(label, U.F32, r.w - 16), (r.centerx, r.centery - 16), U.F32,
                   WHITE if enabled else MUTED, center=True)

        button(self.FILTER, "Pack only" if self.all_cards else "All cards")
        for i, r in self.rows():
            k = self.ids[i]
            c = CARDS[k]
            allowed = k in self.pack_ids
            have = self.pd.card_pool.get(k, 0)
            on = i == self.index
            if on:
                pygame.draw.rect(s, (52, 52, 112), r)
                pygame.draw.rect(s, GOLD, r, 2)
            # The same set contains multiple printings of the same name; show card numbers.
            num="No. " + card_number(k)[1]
            num_font=U.F24.at_most(65,r.h-12,num,min_size=16) if pixel_font.SIZE else U.F24
            U.text(s,num,(r.x+8,r.y+9),num_font,LABEL)
            rarity = (c.rarity or "").capitalize() if allowed else "Not in packs"
            owned_label="x%d"%have
            count_w=max(68,U.F32.size(owned_label)[0]+20)
            name_w = r.w - 78 - count_w - U.F24.size(rarity)[0] - 12
            U.text(s, U.fit(T.clean(c.name), U.F32, name_w), (r.x + 78, r.y + 4),
                   U.F32, WHITE if on else LABEL)
            U.text(s, rarity, (r.right - count_w, r.y + 10), U.F24,
                   GOLD if allowed and c.rarity == "rare" else LABEL if allowed else MUTED, right=True)
            U.text(s, "x%d" % have, (r.right - 8, r.y + 4), U.F32, GOLD if have else MUTED, right=True)
        button(self.PREV, "< Prev", self.index > 0)
        button(self.NEXT, "Next >", self.index + 1 < count)
        button(self.BACK, "Back")
        U.text(s, "%d/%d" % (self.index + 1 if count else 0, count), (self.LIST.right - 54, 526),
               U.F32, GOLD, center=True)
        button(self.READ, "Read card", bool(self.current))
        if self.current is None:
            U.text(s, "No cards in this view.", self.VIEW.center, U.F24, MUTED, center=True)
        else:
            c = CARDS[self.current]
            s.blit(U.card_image(c, tuple(self.CARD.size)), self.CARD.topleft)
            display.hd_card(c, self.CARD, surf=s)
            name = T.clean(c.name)
            name_font=U.F32
            for line_index, line in enumerate(U.wrap(name, name_font, self.VIEW.w - 22)[:2]):
                U.text(s, line, (self.VIEW.centerx, self.CARD.bottom + 5 + line_index * (30 if pixel_font.SIZE else 27)),
                       name_font, WHITE, center=True)
            status = ("Available in packs" if self.current in self.pack_ids else
                      "Not available in packs")
            U.text(s, status, (self.VIEW.centerx, self.VIEW.bottom - 52), U.F24, GOLD, center=True)
            U.text(s, "Owned: %d" % self.pd.card_pool.get(self.current, 0),
                   (self.VIEW.centerx, self.VIEW.bottom - 30), U.F24, LABEL, center=True)
        if self.detail is not None:
            # Dim the full shop before drawing the same readable sheet used for duels.
            display._state["hd"] = []
            U.dim(s, 220)
            self.detail.draw(s.subsurface((self.detail_offset, 0, 640, 576)), now)


def shade(col, f):
    return tuple(max(0, min(255, int(v * f))) for v in col)


def frame(s, r):
    """The game's dark panel (as on the duel board and the medals) with a gold rim and studs."""
    r = pygame.Rect(r)
    pygame.draw.rect(s, INK, r.inflate(4, 4))
    pygame.draw.rect(s, B.PANEL_EDGE, r)
    pygame.draw.rect(s, B.PANEL, r.inflate(-4, -4))
    pygame.draw.rect(s, (200, 152, 40), r.inflate(-8, -8), 2)
    for x, y in (r.topleft, (r.right - 8, r.y), (r.x, r.bottom - 8), (r.right - 8, r.bottom - 8)):
        pygame.draw.rect(s, INK, (x, y, 8, 8))
        pygame.draw.rect(s, GOLD, (x + 2, y + 2, 4, 4))


def list_rows(s, menu, rect, row_h, draw_row):
    """Lays out a ListMenu's rows in `rect` (for taps too) and draws each with draw_row."""
    menu.rect = pygame.Rect(rect)
    visible = max(1, rect.h // row_h)
    menu.top = min(max(menu.top, menu.index - visible + 1), menu.index)
    menu.rows = []
    y = rect.y
    for i in range(menu.top, min(len(menu.entries), menu.top + visible)):
        r = pygame.Rect(rect.x, y, rect.w, row_h - 4)
        menu.rows.append((i, r))
        on = i == menu.index
        if on:
            pygame.draw.rect(s, (52, 52, 112), r)
            pygame.draw.rect(s, GOLD, r, 2)
            cy = r.centery
            pygame.draw.polygon(s, GOLD, [(r.x + 4, cy - 6), (r.x + 4, cy + 6), (r.x + 10, cy)])
        draw_row(i, menu.entries[i], r, on)
        y += row_h


def bar(s, r, frac, col):
    pygame.draw.rect(s, INK, r.inflate(2, 2))
    pygame.draw.rect(s, (40, 40, 72), r)
    w = int(r.w * max(0.0, min(1.0, frac))) // 2 * 2
    if w:
        pygame.draw.rect(s, shade(col, 1.4), (r.x, r.y, w, r.h))
        pygame.draw.rect(s, shade(col, 1.8), (r.x, r.y, w, 2))


def coin(d):
    key = ("coin", d)
    if key not in _look:
        c = pygame.Surface((d, d), pygame.SRCALPHA)
        h = d // 2
        pygame.draw.circle(c, (120, 72, 8), (h, h), h)
        pygame.draw.circle(c, (248, 200, 48), (h, h), h - 2)
        pygame.draw.circle(c, (200, 140, 24), (h, h), h - d // 4, 2)
        pygame.draw.rect(c, (255, 244, 184), (d // 4, d // 4, max(2, d // 8), max(2, d // 6)))
        _look[key] = c
    return _look[key]


def star(s, x, y):
    for dx, dy in ((0, -6), (0, -4), (-2, -2), (0, -2), (2, -2), (-6, 0), (-4, 0), (-2, 0), (0, 0), (2, 0), (4, 0),
                   (-2, 2), (0, 2), (2, 2), (-4, 4), (-2, 4), (2, 4), (4, 4)):
        pygame.draw.rect(s, GOLD, (x + dx, y + dy, 2, 2))


def sparkle(s, x, y, size):
    pygame.draw.rect(s, (255, 255, 255), (x - 1, y - 1, 2, 2))
    for k in range(1, size + 1):
        for dx, dy in ((2 * k, 0), (-2 * k, 0), (0, 2 * k), (0, -2 * k)):
            pygame.draw.rect(s, (255, 248, 200), (x - 1 + dx, y - 1 + dy, 2, 2))


def ribbon(s, inner, word, col):
    word = U.fit(word, U.F32, inner.w - 48)
    w = U.F32.size(word)[0] + 36
    r = pygame.Rect(0, inner.y + 8, w, 36)
    r.centerx = inner.centerx
    pygame.draw.rect(s, INK, r.inflate(4, 4))
    pygame.draw.rect(s, shade(col, 0.9), r)
    pygame.draw.rect(s, shade(col, 1.3), (r.x, r.y, r.w, 2))
    U.text(s, word, (r.centerx, r.y + 3), U.F32.at_most(r.w-16,r.h-5,word,min_size=18) if pixel_font.SIZE else U.F32, WHITE, center=True, shadow=INK)


def window_back(sid, size):
    """The shop window behind the box: the set's colour, lighter in the middle, a faint diamond pattern."""
    key = ("back", sid, size)
    if key not in _look:
        col = SET_COLOURS.get(sid, (96, 96, 152))
        w, h = size
        b = pygame.Surface(size)
        for y in range(0, h, 2):
            f = 0.62 - 0.32 * abs(y - h * 0.42) / h
            pygame.draw.rect(b, shade(col, f), (0, y, w, 2))
        dots = shade(col, 0.75)
        for y in range(8, h, 24):
            for x in range(8 + (y // 24 % 2) * 12, w, 24):
                pygame.draw.rect(b, dots, (x, y, 4, 4))
        _look[key] = b
    return _look[key]


def rays(size, cx, cy, t, col):
    """Slowly turning light rays from behind the box."""
    step = (t // 60) % 90
    key = ("rays", size, cx, cy, step, col)
    if key not in _look:
        for k in [k for k in _look if k[0] == "rays"]:
            del _look[k]
        surf = pygame.Surface(size, pygame.SRCALPHA)
        light = shade(col, 1.9) + (46,)
        a0 = step * math.pi / 90 / 6
        far = size[0] + size[1]
        for i in range(12):
            a = a0 + i * math.pi / 6
            pts = [(cx, cy), (cx + far * math.cos(a), cy + far * math.sin(a)),
                   (cx + far * math.cos(a + 0.22), cy + far * math.sin(a + 0.22))]
            pygame.draw.polygon(surf, light, pts)
        for rad, al in ((120, 26), (90, 30), (60, 36)):
            pygame.draw.ellipse(surf, (255, 255, 255, al), (cx - rad, cy - rad * 3 // 4, rad * 2, rad * 3 // 2))
        _look[key] = surf
    return _look[key]


def backdrop_tint():
    if "tint" not in _look:
        t = pygame.Surface((1024, U.SCREEN_H), pygame.SRCALPHA)
        t.fill((8, 10, 28, 190))
        for y in range(0, U.SCREEN_H, 8):
            pygame.draw.rect(t, (40, 44, 96, 60), (0, y, 1024, 2))
        _look["tint"] = t
    return _look["tint"]


PORTRAIT = (1, 24)  # Penny's portrait: column, row on the GB2 profile sheet


def clerk_portrait(scale=4):
    """Penny's portrait at `scale` (4: the size the game's dialogues use)."""
    key = ("portrait", scale)
    if key not in _look:
        import characters
        x, y = PORTRAIT
        small = characters.portrait_sheet_GB2.subsurface(pygame.Rect(x * 48, y * 48, 48, 48))
        _look[key] = pygame.transform.scale(small, (48 * scale, 48 * scale))
    return _look[key]
