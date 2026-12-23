"""START menu on the map: deck editor, card album, medal case, options, save, close."""
import time

import pygame

import tcg_ui as U
from tcg import text as T
from tcg.cards import CARDS, DECK_SIZE

import player
import tcg_decks as D


def sort_key(cid):
    c = CARDS[cid]
    order = {"pokemon": 0, "trainer": 1, "energy": 2}[c.kind]
    return (order, c.type or "", c.stage or 0, c.name, cid)


class PauseMenu:
    def __init__(self, screen, inner_context):
        self.screen = screen
        self.ic = inner_context
        self.pd = inner_context.player_data
        self.input = U.Input()
        self.mode = "main"
        self.message = ""
        self.main = U.ListMenu([U.Entry("Deck", "deck"), U.Entry("Album", "album"), U.Entry("Medals", "medals"),
                                U.Entry("Options", "options"), U.Entry("Save", "save"),
                                U.Entry("Trophies", "achievements"), U.Entry("Quit", "quit")], "", font=U.F32, row_h=42)
        self.quit_armed = False
        self.medal_index = 0
        self.medal_page = 0      # 0: TCG Island, 1: Neo Continent
        self.option_index = 0
        self.controls_draft = None
        self.control_index = 0
        self.open = True
        self.opened_at = time.time()
        import pause_art
        self.main.rows = pause_art.row_rects(len(self.main.entries))   # taps on the drawn rows
        self.main.rect = pause_art.menu_rect()

    # ---------------------------------------------------------------- deck editor
    def open_deck(self):
        if not self.pd.card_pool:
            self.message = "You don't have any cards yet. Talk to Dr. Mason!"
            return
        import deck_slots
        self.slots = deck_slots.DeckSlots(self.pd)         # the four decks first (user, 2026-12-16)
        self.mode = "decks"

    def edit_slot(self, i):
        import deck_editor
        self.editor = deck_editor.DeckEditor(self.pd)     # Master Duel style (user, 2026-12-16)
        if i != self.editor.slot:
            self.editor.set_slot(i)
        self.mode = "deck"

    def build_deck_menu(self, index):
        entries = []
        for cid in sorted(self.pd.card_pool, key=sort_key):
            c = CARDS[cid]
            n, owned = self.work.get(cid, 0), self.pd.card_pool[cid]
            icons = [c.type] if c.kind == "pokemon" else ([c.energyType] if c.kind == "energy" else [])
            entries.append(U.Entry(T.clean(c.name), cid, card=c, icons=icons, right="%d/%d" % (n, owned),
                                   color=U.BLACK if n else U.GREY))
        total = sum(self.work.values())
        self.deck_menu = U.ListMenu(entries, "Deck %d/%d   (Left/Right: -/+)" % (total, DECK_SIZE), index=index)

    def change(self, cid, d):
        c = CARDS[cid]
        n = self.work.get(cid, 0) + d
        cap = D.player_copy_limit(c)        # forbidden cards follow Unlimited mode
        basic_energy = cap is None
        limit = self.pd.card_pool[cid] if basic_energy else min(cap, self.pd.card_pool[cid])
        if n < 0 or n > limit or (d > 0 and sum(self.work.values()) >= DECK_SIZE):
            return
        same_name = sum(v for k, v in self.work.items() if CARDS[k].name == c.name and k != cid)
        if d > 0 and not basic_energy and same_name + n > cap:
            return
        self.work[cid] = n
        if not n:
            del self.work[cid]
        self.build_deck_menu(self.deck_menu.index)

    def close_deck(self):
        total = sum(self.work.values())
        if total == DECK_SIZE:
            if not any(CARDS[k].kind == "pokemon" and CARDS[k].stage == 0 for k in self.work):
                self.message = "Your deck needs at least one Basic Pokemon."
                return
            self.pd.deck = self.work
            self.message = "Deck saved."
        else:
            self.message = "A deck needs exactly %d cards (it had %d). Changes discarded." % (DECK_SIZE, total)
        self.mode = "main"

    # ---------------------------------------------------------------- loop
    def update(self, event_list):
        if self.mode == "decks":
            event_list = self.slots.type_events(event_list)      # naming a deck: letters go to its name
        if self.mode == "deck":
            event_list = self.editor.drag_events(event_list)     # drag & drop cards (user, 2026-12-16)
        presses, taps = self.input.read(event_list)
        if self.mode == "main":
            if "start" in presses:
                self.open = False
                return
            before = self.main.index
            r = self.main.handle(presses, taps)
            if self.main.index != before:
                self.message = ""
                self.quit_armed = False
            if r:
                if r[0] == "cancel":
                    self.open = False
                elif r[1].value == "achievements":
                    import achievements
                    from achievement_ui import Ledger
                    achievements.sync(self.pd, notify=False)
                    self.ledger = Ledger(self.pd)
                    self.mode = "achievements"
                elif r[1].value == "quit":
                    # Quit to the title, after a Yes / No (user, 2026-12-16)
                    import audio
                    audio.sfx("select")
                    self.quit_menu = U.ListMenu([U.Entry("Yes", True), U.Entry("No", False)],
                                                "Do you want to quit to title screen?", font=U.F32, row_h=46, index=1)
                    self.mode = "quit_confirm"
                elif r[1].value == "save":
                    import map_helpers
                    map_helpers.autosave(self.ic)
                    import audio
                    audio.sfx("save")
                    self.message = "Game saved."
                elif r[1].value == "deck":
                    self.message = ""
                    self.open_deck()
                elif r[1].value == "album":
                    self.message = ""
                    import album
                    self.album = album.Album(self.pd)      # a binder of every card (user, 2026-12-16)
                    self.mode = "album"
                elif r[1].value == "medals":
                    self.message = ""
                    self.mode = "medals"
                elif r[1].value == "options":
                    self.message = ""
                    self.option_index = 0
                    self.mode = "options"
        elif self.mode == "quit_confirm":
            r = self.quit_menu.handle(presses, taps)
            if r and r[0] == "select" and r[1].value:
                self.open = False
                self.ic.phase_handler.set_game_phase("quit_title")
            elif r and (r[0] == "cancel" or r[0] == "select"):
                self.mode = "main"
        elif self.mode == "achievements":
            shoulders=0
            for event in event_list:
                if event.type == getattr(pygame,"CONTROLLERBUTTONDOWN",-1):
                    if event.button == getattr(pygame,"CONTROLLER_BUTTON_LEFTSHOULDER",-2): shoulders-=1
                    if event.button == getattr(pygame,"CONTROLLER_BUTTON_RIGHTSHOULDER",-2): shoulders+=1
            self.ledger.update(presses,taps,shoulders)
            if self.ledger.done:
                self.mode = "main"
        elif self.mode == "medals":
            self.update_medals(presses, taps)
        elif self.mode == "album":
            self.album.update(presses, taps)
            if self.album.done:
                self.mode = "main"
        elif self.mode == "options":
            self.update_options(presses, taps)
        elif self.mode == "decks":
            self.slots.update(presses, taps)
            r = self.slots.result
            self.slots.result = None
            if r == "back":
                self.mode = "main"
            elif r and r[0] == "edit":
                self.edit_slot(r[1])
        elif self.mode == "deck":
            self.editor.update(presses, taps)
            if self.editor.result:
                if self.editor.result == "save":
                    ed = self.editor                     # the four slots; the saved one is in use
                    import achievements
                    achievements.edited(self.pd,[d for i,d in enumerate(ed.works) if d != self.pd._slots()[i]])
                    self.pd.decks = [dict(x) for x in ed.works]
                    self.pd.deck_slot = ed.active
                    self.pd.deck = dict(ed.works[ed.active])
                    self.message = ed.saved_note
                    self.slots.say(ed.saved_note)
                self.mode = "decks"                       # back to the four decks
        self.draw()

    def draw(self):
        s = self.screen
        if self.mode == "main":
            import pause_art
            holder = getattr(self.ic, "map_holder", None)
            place = pause_art.place_name(getattr(holder, "current_map", None))
            entries = [(e.value, e.label) for e in self.main.entries]
            fits = pause_art.draw(s, self.pd, place, entries, self.main.index, self.message,
                                  time.time() - self.opened_at)
            if self.message and not fits:
                U.gbc_help(s, self.message, (4, 456, 632, 116))
        elif self.mode == "quit_confirm":
            import pause_art
            holder = getattr(self.ic, "map_holder", None)
            place = pause_art.place_name(getattr(holder, "current_map", None))
            entries = [(e.value, e.label) for e in self.main.entries]
            pause_art.draw(s, self.pd, place, entries, self.main.index, "Unsaved progress will be lost.",
                           time.time() - self.opened_at, modal=True)
            self.quit_menu.draw(s, pygame.Rect(40, 180, 560, 170))
        elif self.mode == "achievements":
            self.ledger.draw(s)
        elif self.mode == "medals":
            self.draw_medals()
        elif self.mode == "album":
            import display
            display.want_canvas(self.album.draw())
        elif self.mode == "options":
            self.draw_options()
        elif self.mode == "decks":
            import display
            display.want_canvas(self.slots.draw())
        elif self.mode == "deck":
            import display
            display.want_canvas(self.editor.draw())
        else:
            from pause_art import shade_map
            shade_map(s)
            cur = self.deck_menu.current
            if cur and cur.card is not None:
                U.card_panel(s, cur.card, (16, 20))
            self.deck_menu.draw(s, pygame.Rect(270, 12, 362, 436))
            U.help_box(s, "Add or remove copies. The deck must have exactly 60 cards.", (4, 456, 632, 116))

    # ---------------------------------------------------------------- album
    def album_entries(self):
        """(label, set id) for each island set."""
        import shop
        return [(shop.D.SET_NAMES[sid], sid) for sid in shop.SHOP_SETS]

    def draw_album(self):
        import shop
        import pack_art
        s = self.screen
        U.dim(s, 170)
        for e in self.album.entries:
            have, total = shop.owned(self.pd, e.value)
            e.right = "%d/%d" % (have, total)
        self.album.draw(s, pygame.Rect(16, 20, 300, 300))
        sid = self.album.current.value
        rect = pygame.Rect(328, 20, 296, 300)
        U.box(s, rect)
        art = pack_art.set_pack_sprites(sid)[0]
        if art.get_height() > rect.h - 24:
            f = (rect.h - 24) / art.get_height()
            art = pygame.transform.scale(art, (int(art.get_width() * f), int(art.get_height() * f)))
        s.blit(art, art.get_rect(center=rect.center))
        have, total = shop.owned(self.pd, sid)
        bar = pygame.Rect(36, 352, 568, 20)
        U.box(s, pygame.Rect(16, 332, 608, 232))
        pygame.draw.rect(s, (200, 204, 228), bar)
        pygame.draw.rect(s, (56, 168, 80), (bar.x, bar.y, bar.w * have // max(1, total), bar.h))
        pygame.draw.rect(s, U.NAVY, bar, 2)
        copies = sum(n for k, n in self.pd.card_pool.items() if CARDS[k].set == sid)
        lines = ["%s: %d of %d different cards (%d%%)." % (shop.D.SET_NAMES[sid], have, total, 100 * have // max(1, total)),
                 "%d copies in all." % copies,
                 "Buy its packs at the airport card shop, or win them in duels."]
        y = 388
        for line in lines:
            for part in U.wrap(line, U.F24, 568):
                U.text(s, part, (36, y), U.F24)
                y += 30

    # ---------------------------------------------------------------- medal case
    SLOTS = None

    MEDAL_PAGES = ["TCG ISLAND", "NEO CONTINENT"]

    def medal_slots(self):
        """(name, got, center) for the 8 club medals, the Cup and the Crown; on the Neo page, the
        8 Neo club medals ("Neo Flying"...)."""
        import tcg_decks
        pd = self.pd
        if self.medal_page == 1:
            got = set(tcg_decks.neo_medals(pd.beaten))
            return [("Neo " + club, club in got, (116 + (i % 4) * 136, 124 + (i // 4) * 150))
                    for i, club in enumerate(tcg_decks.NEO_CLUBS)]
        got = set(tcg_decks.medals(pd.beaten))
        out = []
        for i, club in enumerate(tcg_decks.CLUBS):
            out.append((club, club in got, (116 + (i % 4) * 136, 104 + (i // 4) * 120)))
        out.append(("Cup", bool(pd.event_flags.get("cup_wins")), (252, 344)))
        out.append(("Crown", bool(pd.event_flags.get("champion")), (388, 344)))
        return out

    def update_medals(self, presses, taps):
        import audio
        slots = self.medal_slots()
        n = len(slots)
        i = self.medal_index
        for b in presses:
            if b in ("cancel", "start"):
                audio.sfx("back")
                self.mode = "main"
                return
            # left on the first column and right on the last turn the page
            if (b == "left" and i in (0, 4, 8)) or (b == "right" and i in (3, 7, 9)):
                self.medal_page = 1 - self.medal_page
                audio.sfx("move")
                slots = self.medal_slots()
                n = len(slots)
                row = i // 4 if i < 8 else 2
                row = min(row, (n - 1) // 4)
                i = row * 4 + (3 if b == "left" else 0)
                if i >= n:
                    i = n - 1
                continue
            if b == "left":
                i = i - 1
            elif b == "right":
                i = i + 1
            elif b == "up":
                i = {8: 1, 9: 2}.get(i, i - 4 if i >= 4 else i)
            elif b == "down":
                i = {4: 8, 5: 8, 6: 9, 7: 9}.get(i, i + 4 if i + 4 < n else i)
        for pos in taps:
            if pos[1] < 60 and (pos[0] < 200 or pos[0] > 440):   # the page arrows
                self.medal_page = 1 - self.medal_page
                self.medal_index = 0
                audio.sfx("move")
                return
            for k, (_n, _g, c) in enumerate(slots):
                if abs(pos[0] - c[0]) < 60 and abs(pos[1] - c[1]) < 56:
                    i = k
        i = max(0, min(n - 1, i))
        if i != self.medal_index:
            audio.sfx("move")
        self.medal_index = i

    def medal_text(self, name, got):
        import tcg_decks
        pd = self.pd
        if name.startswith("Neo "):
            club = name[4:]
            members, leader = tcg_decks.NEO_CLUBS[club]
            if got:
                return "%s Medal of Neo Continent. Won from %s, Club Leader of the %s Club." % (club, leader, club)
            left = tcg_decks.neo_members_left(club, pd.beaten)
            if left:
                return "%s Club on Neo Continent: beat its members (%d of %d left), then the Club Leader, %s." % (
                    club, len(left), len(members), leader)
            return "%s Club: every member is beaten. Only the Club Leader is left: %s!" % (club, leader)
        if name == "Cup":
            wins = pd.event_flags.get("cup_wins", 0)
            if got:
                return "Challenge Cup trophy. You have won the Cup %d time%s." % (wins, "" if wins == 1 else "s")
            return ("Win three duels in a row at the Challenge Hall to take the Cup. You need at least %d medals "
                    "to enter." % tcg_decks.CUP_MEDALS)
        if name == "Crown":
            if got:
                return "Champion of TCG Island! You beat the four Grand Masters and Celeste at the Pokemon Dome."
            return "Collect all %d medals, then beat the four Grand Masters and the Champion at the Pokemon Dome." % len(tcg_decks.CLUBS)
        members, master = tcg_decks.CLUBS[name]
        if got:
            return "%s Medal. Won from %s, master of the %s Club." % (name, master, name)
        left = tcg_decks.members_left(name, pd.beaten)
        if left:
            return "%s Club: beat its members (%d of %d left), then the master, %s." % (name, len(left), len(members), master)
        return "%s Club: every member is beaten. Only the master is left: %s!" % (name, master)

    def draw_medals(self):
        import board_gbc as B
        import medal_art
        s = self.screen
        from pause_art import shade_map
        shade_map(s)
        B.panel(s, (6, 6, 308, 216))
        B.text(s, "MEDALS", (14, 6), B.GOLD, shadow=B.INK)
        import tcg_decks
        if self.medal_page == 1:
            n, total = len(tcg_decks.neo_medals(self.pd.beaten)), len(tcg_decks.NEO_CLUBS)
        else:
            n, total = len(tcg_decks.medals(self.pd.beaten)), len(tcg_decks.CLUBS)
        B.text(s, "%d / %d" % (n, total), (306, 6), B.LABEL, right=True)
        B.text(s, "< %s >" % self.MEDAL_PAGES[self.medal_page], (160, 6), B.WHITE, shadow=B.INK, center=True)
        slots = self.medal_slots()
        for k, (name, got, (cx, cy)) in enumerate(slots):
            img = medal_art.icon(name, got)
            r = img.get_rect(center=(cx, cy - 10))
            if k == self.medal_index:
                box = r.inflate(28, 76).move(0, 28)
                pygame.draw.rect(s, B.GOLD, box, 4)
                pygame.draw.rect(s, (56, 64, 128), box.inflate(-8, -8))
            s.blit(img, r.topleft)
            label = {"Cup": "Cup", "Crown": "Champion"}.get(name, name.replace("Neo ", ""))
            img_t = B.FONT.render(label, False, B.WHITE if got else (104, 104, 140))
            s.blit(img_t, (cx - img_t.get_width() // 2, cy + 22))
        name, got, _c = slots[self.medal_index]
        U.gbc_help(s, self.medal_text(name, got), (4, 456, 632, 116))

    # ---------------------------------------------------------------- options
    BASE_OPTIONS = [("music", "Music"), ("sfx", "Sound FX"), ("trophy_alerts", "Trophy alerts"),
                    ("text", "Text speed"), ("bold_text", "Text Weight"), ("text_size", "Text Size"), ("duel", "Duel speed"), ("review_opening_hand", "Review Opening Hand"), ("confirm_item_use", "Confirm Item Use"),
                    ("screen", "Screen"), ("pixel_scale", "Pixel scale"), ("hdcards", "Cards"), ("orient", "View"), ("portrait_size", "Game picture"), ("fps", "FPS counter"), ("touch", "Touch pad"),
                    ("controls", "Controls")]
    ACTIONS = ("controls", "done")          # rows that do something instead of holding a value

    @property
    def OPTIONS(self):
        """The rows: Unlimited mode once the game is beaten, and the Grand Master level with it on."""
        import options
        rows = list(self.BASE_OPTIONS)
        if options.UNLOCKED:
            rows.append(("unlimited", "Unlimited"))
        if getattr(self.ic, "map_holder", None) is not None:     # in a game, not on the start menu
            rows.append(("difficulty", "Difficulty"))       # (Grand Master is now the Very Hard difficulty)
        return rows + [("done", "Done")]

    OPTION_PAGE_SIZE = 7
    OPTION_PREV = pygame.Rect(454, 12, 68, 40)
    OPTION_NEXT = pygame.Rect(540, 12, 68, 40)

    def option_paged(self):
        import display
        import pixel_font
        # A large font requires the spacious touch-friendly paged layout.
        # Keep the familiar landscape normal-size menu when all rows fit.
        return display.eff_mode() == 3 or bool(pixel_font.SIZE) or len(self.OPTIONS) > 17

    def option_page_indices(self):
        if not self.option_paged():
            return range(len(self.OPTIONS))
        start = (self.option_index // self.OPTION_PAGE_SIZE) * self.OPTION_PAGE_SIZE
        return range(start, min(len(self.OPTIONS), start + self.OPTION_PAGE_SIZE))

    @property
    def ROW_H(self):
        if self.option_paged():
            return 23   # 46 px rows: original large glyphs and full touch targets
        n = len(self.OPTIONS)
        return min(30, (216 - self.ROW_Y0 - 4) // n)
    OPTION_HELP = {
        "music": "Music volume. Left/Right to change it, 0 turns the music off.",
        "sfx": "Sound effect volume. Left/Right to change it, 0 turns the sounds off.",
        "trophy_alerts": "Show the trophy pop-up and play its jingle. Off still unlocks and saves trophies.",
        "text": "How fast the words appear in a conversation. A shows the whole page at once.",
        "bold_text": "Bold is the default. Normal restores the original pixel stroke. Text Size is separate.",
        "text_size": "Normal keeps the original size. Large increases readable game text. Tight labels stay fitted.",
        "review_opening_hand": "On: see every card in your hand before choosing Active and Bench Pokemon. Off: use the original Basic picker; View Hand stays available.",
        "confirm_item_use": "On: confirm before playing a Trainer or Item. Cancel keeps the card. Off: use the original action flow.",
        "duel": "How long the pauses and animations in a duel last. Turbo is for seasoned duellists!",
        "screen": "The game's shape on your screen. Full: all of it. 4:3: a classic frame. 10:9: the "
                  "Game Boy Color picture alone. Use View to switch the layout on Android.",
        "hdcards": "HD: sharp card pictures in duels, the deck editor, packs and the album. Normal: lighter, "
                   "for a smoother game on slower phones.",
        "orient": "Lock the Android view. Horizontal stays sideways. Vertical stays upright.",
        "portrait_size": "Vertical: more game picture means less red shell. Left/Right previews 70-100% live. Controls stay below.",
        "pixel_scale": "Integer keeps pixels uniform. Fit fills the screen. Fast lowers render resolution on Android.",
        "fps": "Show measured frames per second away from rounded screen corners.",
        "touch": "The buttons on the screen. On: always there. Auto: hidden while you use a gamepad. "
                 "Off: never.",
        "controls": "Customize confirm, back, run and select on controller or keyboard, or edit the touch pad.",
        "done": "Save the options and go back.",
        "unlimited": "Unlimited mode. Off: forbidden cards stay forbidden. Symmetric: no limits, for you and the "
                     "CPU. Asymmetric: no limits for you only.",
        "difficulty": "Left makes the game easier. It can never be made harder again in this save!",
    }
    ROW_Y0 = 40          # board units

    def option_row_rect(self, i):
        # Board text is anchored at the top; the visible font ink is centered 18 px lower.
        visible = self.option_page_indices()
        if i not in visible:
            return pygame.Rect(0, 0, 0, 0)
        y = (self.ROW_Y0 + (i - visible.start) * self.ROW_H) * 2
        row = pygame.Rect(14 * 2, 0, 292 * 2, self.ROW_H * 2 - 2)
        row.centery = y + 18
        return row

    def close_options(self):
        import audio
        import options
        options.save()
        audio.sfx("back")
        self.mode = "main"
        self.message = "Options saved."

    def option_action(self, key):
        import audio
        if key == "done":
            self.close_options()
        elif key == "controls":
            import options
            self.controls_draft = {k: options.VALUES[k] for k in ("gamepad_layout", "keyboard_layout")}
            self.control_index = 0
            audio.sfx("select")

    def update_options(self, presses, taps):
        if self.controls_draft is not None:
            self.update_controls(presses, taps)
            return
        import audio
        import options
        i = self.option_index
        for b in presses:
            if b in ("cancel", "start"):
                self.close_options()
                return
            key = self.OPTIONS[i][0]
            if b == "up" and i > 0:
                i -= 1
                audio.sfx("move")
            elif b == "down" and i < len(self.OPTIONS) - 1:
                i += 1
                audio.sfx("move")
            elif b in ("left", "right") and key not in self.ACTIONS:
                if options.change(key, -1 if b == "left" else 1):
                    audio.sfx("move" if key != "sfx" else "select")
            elif b == "affirm":
                if key in self.ACTIONS:
                    self.option_index = i
                    self.option_action(key)
                    return
                if options.change(key, 1) or options.change(key, -99):
                    audio.sfx("select")
        self.option_index = i
        for pos in taps:
            if self.option_paged():
                if self.OPTION_PREV.collidepoint(pos):
                    i = max(0, self.option_page_indices().start - self.OPTION_PAGE_SIZE)
                    self.option_index = i
                    audio.sfx("move")
                    continue
                if self.OPTION_NEXT.collidepoint(pos):
                    end = self.option_page_indices().stop
                    i = end if end < len(self.OPTIONS) else i
                    self.option_index = i
                    audio.sfx("move")
                    continue
            for k in self.option_page_indices():
                r = self.option_row_rect(k)
                if r.collidepoint(pos):
                    i = k
                    key = self.OPTIONS[k][0]
                    if key in self.ACTIONS:
                        self.option_index = i
                        self.option_action(key)
                        return
                    # the left half of the value turns it down, the right half up
                    if pos[0] > r.x + 300:
                        options.change(key, -1 if pos[0] < r.x + 300 + (r.w - 300) // 2 else 1)
                        audio.sfx("move")
        self.option_index = i

    def draw_options(self):
        if self.controls_draft is not None:
            self.draw_controls()
            return
        import board_gbc as B
        import options
        self.option_index = min(self.option_index, len(self.OPTIONS) - 1)
        s = self.screen
        from pause_art import shade_map
        shade_map(s)
        B.panel(s, (6, 6, 308, 210))
        B.text(s, "OPTIONS", (14, 6), B.GOLD, shadow=B.INK)
        visible = self.option_page_indices()
        if self.option_paged():
            page = visible.start // self.OPTION_PAGE_SIZE + 1
            pages = (len(self.OPTIONS) + self.OPTION_PAGE_SIZE - 1) // self.OPTION_PAGE_SIZE
            B.text(s, "%d/%d" % (page, pages), (194, 6), B.WHITE, center=True)
            for r, name, enabled in ((self.OPTION_PREV, "<", page > 1), (self.OPTION_NEXT, ">", page < pages)):
                pygame.draw.rect(s, (56, 64, 128) if enabled else (34, 38, 70), r)
                pygame.draw.rect(s, B.GOLD if enabled else B.PANEL_EDGE, r, 2)
                B.text(s, name, (r.centerx // 2, r.y // 2 - 1), B.WHITE if enabled else B.LABEL, center=True)
        for i in visible:
            key, name = self.OPTIONS[i]
            y = self.ROW_Y0 + (i - visible.start) * self.ROW_H
            sel = i == self.option_index
            if sel:
                r = self.option_row_rect(i)
                pygame.draw.rect(s, (56, 64, 128), r)
                pygame.draw.rect(s, B.GOLD, r, 2)
            if key in self.ACTIONS:
                B.text(s, name, (160, y), B.WHITE if sel else B.LABEL, shadow=B.INK, center=True)
                continue
            B.text(s, name, (22, y), B.WHITE if sel else B.LABEL, shadow=B.INK)
            if key == "difficulty":
                # Difficulty belongs to this save, not to the global settings.
                import difficulty
                can_lower = difficulty.current(self.pd) != difficulty.ORDER[0]
                B.text(s, "<", (160, y), B.WHITE if can_lower else (72, 72, 110))
                B.text(s, difficulty.name(self.pd), (229, y), B.WHITE, shadow=B.INK, center=True)
                continue
            v = options.VALUES[key]
            lo, hi = 0, options.top(key)
            arrow_l = B.WHITE if v > lo else (72, 72, 110)
            arrow_r = B.WHITE if v < hi else (72, 72, 110)
            B.text(s, "<", (160, y), arrow_l)
            B.text(s, ">", (296, y), arrow_r, right=True)
            if key in ("music", "sfx"):
                # ten little blocks, lit up to the volume
                for k in range(options.VOLUME_STEPS):
                    on = k < v
                    x = 174 + k * 11
                    h = 2 + k
                    bar_y = y + 14 - h
                    B.fill(s, (x, bar_y, 8, h), B.GOLD if on else (48, 48, 88))
                    if on:
                        B.fill(s, (x, bar_y, 8, 1), (255, 240, 160))
            else:
                B.text(s, options.label(key), (229, y), B.WHITE, shadow=B.INK, center=True)
        key = self.OPTIONS[self.option_index][0]
        import options
        import display
        if key == "orient" and display.ANDROID and options.VALUES["orient"] != display.VIEW:
            U.gbc_help(s, "Save Options to lock this view.", (4, 456, 632, 116))
        else:
            U.gbc_help(s, self.OPTION_HELP[key], (4, 456, 632, 116))


    # Controls uses the same board art and logical input as the rest of Options.
    # Edits are staged until Apply, so confirm/back never change mid-navigation.
    CONTROL_ROWS = (("gamepad_layout", 0, "Pad Confirm"), ("gamepad_layout", 1, "Pad Back"),
                    ("gamepad_layout", 2, "Pad Run"), ("gamepad_layout", 3, "Pad Select"),
                    ("keyboard_layout", 0, "Key Confirm"), ("keyboard_layout", 1, "Key Back"),
                    ("keyboard_layout", 2, "Key Run"), ("keyboard_layout", 3, "Key Select"),
                    ("touch", 0, "Edit touch pad"), ("reset", 0, "Reset defaults"),
                    ("apply", 0, "Apply / Back"))

    def control_row_rect(self, i):
        return pygame.Rect(28, 70+i*32, 584, 30)

    def control_action(self, i, step=1):
        import audio
        import key_mappings as K
        import options
        key, action, _ = self.CONTROL_ROWS[i]
        if key in self.controls_draft:
            self.controls_draft[key] = K.swap_face(self.controls_draft[key], action, step)
        elif key == "reset":
            self.controls_draft.update(gamepad_layout=0, keyboard_layout=0)
        elif key == "touch":
            import controls
            controls.open_editor()
        elif key == "apply":
            options.VALUES.update(self.controls_draft)
            options.apply()
            options.save()
            self.controls_draft = None
        audio.sfx("select")

    def update_controls(self, presses, taps):
        import audio
        for b in presses:
            if b in ("cancel", "start"):
                self.controls_draft = None
                audio.sfx("back")
                return
            if b in ("up", "down"):
                self.control_index = max(0, min(len(self.CONTROL_ROWS)-1, self.control_index + (-1 if b=="up" else 1)))
                audio.sfx("move")
            elif b == "affirm" or (b in ("left", "right") and self.control_index < 8):
                self.control_action(self.control_index, -1 if b=="left" else 1)
                return
        for pos in taps:
            for i in range(len(self.CONTROL_ROWS)):
                if self.control_row_rect(i).collidepoint(pos):
                    self.control_index = i
                    if i >= 8 or pos[0] >= 300:
                        self.control_action(i, -1 if i<8 and pos[0]<465 else 1)
                    return

    def draw_controls(self):
        import board_gbc as B
        import key_mappings as K
        import pixel_font
        from pause_art import shade_map
        s = self.screen
        shade_map(s)
        B.panel(s, (6, 6, 308, 210))
        B.text(s, "CONTROLS", (14, 6), B.GOLD, shadow=B.INK)
        def row_text(value, x, y, color, center=False, right=False, shadow=None, width=250):
            if not pixel_font.SIZE:
                B.text(s, value, (x,y), color, center=center, right=right, shadow=shadow)
                return
            font = B.FONT.at_most(width, 30, value, min_size=24)
            img = font.render(value, False, color)
            px = 2*x - (img.get_width()//2 if center else img.get_width() if right else 0)
            py = 2*y + (30-img.get_height())//2
            if shadow is not None:
                s.blit(font.render(value, False, shadow), (px+2,py+2))
            s.blit(img,(px,py))
        for i, (key, action, name) in enumerate(self.CONTROL_ROWS):
            r = self.control_row_rect(i)
            y = (r.y + 1)//2
            sel = i == self.control_index
            if sel:
                pygame.draw.rect(s, (56,64,128), r)
                pygame.draw.rect(s, B.GOLD, r, 2)
            if key in self.controls_draft:
                row_text(name,22,y,B.WHITE if sel else B.LABEL,shadow=B.INK,width=252)
                labels = K.PAD_GROUP_NAMES if key=="gamepad_layout" else K.KEY_GROUP_NAMES
                text = labels[K.face_layout(self.controls_draft[key])[action]]
                row_text("<",153,y,B.WHITE)
                row_text(text,229,y,B.WHITE,shadow=B.INK,center=True,width=250)
                row_text(">",296,y,B.WHITE,right=True)
            else:
                row_text(name,160,y,B.WHITE if sel else B.LABEL,shadow=B.INK,center=True,width=560)
        if self.control_index < 8:
            help_text = "Left/Right swaps a button with its current action. Touch A/B and game hints stay logical. Apply to save."
        elif self.control_index == 8:
            help_text = "Move and resize the existing touch buttons. Their actions do not change."
        elif self.control_index == 9:
            help_text = "Restore all keyboard and gamepad defaults. Apply to save."
        else:
            help_text = "Apply and save your layout. Back or Start cancels unapplied changes."
        U.gbc_help(s, help_text, (4,456,632,116))
