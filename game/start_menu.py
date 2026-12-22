"""The menu after the title screen: Continue, New Game, Options. Same look as the START menu
(pause_art.py), drawn at Game Boy Color size 160x144 and shown at x4, over the title's turning rays.

- left: the menu, and under it where the save was made, coins and deck;
- right: the saved player as a trading card (name, sprite, medals, cards), or an empty card;
- bottom: a text box about the entry under the cursor.

New Game over an existing save asks first; the old save stays on disk until the new game saves.
Picks: phase "overworld" (Continue), "new_game" (main.py builds a fresh overworld), Options opens
the same options screen as the START menu.
"""
import time

import pygame

import pause_art as A
import tcg_ui as U

W, H = 160, 144
MENU = (4, 26, 78, 48)
ROW0, ROW_H = 30, 14
INFO = (4, 77, 78, 41)
CARD = (88, 26)
BOX = (2, 120, 156, 22)

ENTRIES = [("continue", "Continue"), ("new", "New Game"), ("options", "Options")]
# once the game is beaten (the save's credits_done): New Game+ starts again with every card collected
ENTRIES_PLUS = [("continue", "Continue"), ("new", "New Game"), ("plus", "New Game+"), ("options", "Options")]
HERO_WIN = (16, 8, 128, 108)     # the protagonist picker on New Game
HERO_X, HERO_Y = (28, 84), 24
# the name entry after it: a Game Boy letter grid, then DEL and END
NAME_WIN = (4, 4, 152, 112)
NAME_ROWS = ["ABCDEFGHI", "JKLMNOPQR", "STUVWXYZ-", "abcdefghi", "jklmnopqr", "stuvwxyz."]
NAME_X0, NAME_DX, NAME_Y0, NAME_DY = 22, 14, 34, 11
NAME_MAX = 8
NAME_KEYS = [("DEL", 34), ("END", 98)]      # bottom row: label, x
HELP = {
    "continue": "Pick up your adventure where you saved it.",
    "new": "Start a new adventure from the very beginning.",
    "options": "Music, sound, text, duel speed, screen and touch pad.",
    "nosave": "There is no saved game yet. Start a New Game!",
    "plus": "Keep your cards. Face stronger decks from the start.",
    "confirm": "There is a game in this file! Overwrite it?",
    "slots_continue": "Which save file do you want to play?",
    "slots_new": "Where should your new adventure be saved?",
    "slots_plus": "Pick a finished game: its cards come with you.",
    "slots_plus_target": "Choose an empty file. Your finished game stays as it is.",
    "slots_copy": "Copy it to which empty file?",
    "delete": "Delete this save file? It can't be undone!",
    "empty": "That save file is empty.",
    "notdone": "New Game+ needs a game you have finished.",
    "nofree": "Every save file is in use. Delete one first.",
    "plus_full": "New Game+ needs an empty file. No saves were changed.",
    "plus_occupied": "That file is in use. Choose an empty file.",
}
SLOT_WIN = (4, 4, 152, 112)            # the save-file list
SLOT_Y0, SLOT_DY = 18, 23
SLOT_MENU = ["Play", "Copy", "Delete", "Back"]
SLOT_MENU_WIN = (96, 52, 52, 52)


def menu_layout(width):
    """Expand the panels, not the pixel art; 10:9 keeps the original coordinates."""
    if width == W:
        return MENU, INFO, CARD, BOX
    margin = 8 + (width - W) // 8
    card_x = width - margin - 68
    panel_w = card_x - margin - 9
    footer_x = margin - 2
    return ((margin, MENU[1], panel_w, MENU[3]),
            (margin, INFO[1], panel_w, INFO[3]),
            (card_x, CARD[1]),
            (footer_x, BOX[1], width - footer_x * 2, BOX[3]))


DIFF_WIN = (16, 8, 128, 108)
DIFF_Y0, DIFF_DY = 26, 16
STAR = """
    ..g..
    .ggg.
    ggggg
    .ggg.
    .g.g."""

def backup_save():
    """Copy the save file aside (save.json -> save.backup.json) before a New Game can write over it."""
    import os
    import shutil
    import player
    try:
        path = player.slot_path(player.SLOT)
        if os.path.exists(path):
            shutil.copyfile(path, path.replace(".json", ".backup.json"))
    except OSError:
        pass


# 10x10 icons for the entries that the START menu does not have
ICONS = {
    "continue": ("""
        ..kkkkkk..
        .kkwwwwkk.
        kkwwrwwwkk
        kwwwrrwwwk
        kwwwrrrwwk
        kwwwrrrwwk
        kwwwrrwwwk
        kkwwrwwwkk
        .kkwwwwkk.
        ..kkkkkk..""", {"k": A.NAVY, "w": A.CREAM, "r": A.RED}),
    "new": ("""
        kkkkk.kkkk
        kwwwwkwwwk
        kwkkwkwkkk
        kwwwwkwwwk
        kwkkwkwkkk
        kwwwwkwwwk
        kwkkwkwkkk
        kwwwwkwwwk
        kkkkkkkkkk
        ....kk....""", {"k": A.INK, "w": A.PAPER}),
    "options": A.ICONS["options"],
}
ICONS["plus"] = ICONS["new"]


class _Shim:
    """What PauseMenu needs to run only its options screen."""
    def __init__(self, pd):
        self.player_data = pd
        self.map_holder = None


class Context:
    def __init__(self, screen, phase_handler, title, player_data, has_save):
        self.screen = screen
        self.phase_handler = phase_handler
        self.title = title                       # its turning rays are the background
        self.pd = player_data
        self.has_save = has_save
        self.input = U.Input()
        self.index = 0 if has_save else 1
        self.plus = False                        # New Game+ (main.new_game keeps the cards)
        self.mode = "menu"                       # menu, confirm, hero, options, leaving
        self.hero_index = 0                      # the protagonist picker (New Game)
        self.hero_kind = None
        self.hero_name = ""
        self.name_pos = (0, 0)                  # (column, row) on the letter grid; row 6 is DEL/END
        self.confirm_yes = False
        self.message = ""
        self.t0 = None
        self.left_at = None
        self.go_to = None
        self.opts = None
        self.canvas = pygame.Surface((W, H))
        self._menu_native = self._menu_surface = None
        self._menu_width = W
        self._large_labels = []
        self._large_active = False
        self.ball = None
        import player
        self.infos = [player.slot_info(i) for i in range(player.SLOTS)]
        self.purpose = None                      # the save-file list: continue, new, plus or copy
        self.slot_index = player.SLOT
        self.slot_from = None                    # Copy: the file being copied
        self.slot_action = 0                     # the little Play / Copy / Delete menu
        self.diff_index = 1                      # the difficulty list starts on Normal
        self.difficulty = "normal"
        self.carry = None                        # New Game+: the finished game whose cards come along
        self.plus_from = self.plus_destination = None
        self.confirm_kind = "overwrite"
        if not has_save and any(self.infos):    # the last file was deleted: show one that has a game
            self.has_save = True

    # ------------------------------------------------------------------ input
    def row_rect(self, i):
        (x, y, w, h), _, _, _ = menu_layout(self._menu_width)
        return pygame.Rect((x + 3) * 4, (ROW0 - 1 + i * self.row_h) * 4, (w - 6) * 4, (self.row_h - 1) * 4)

    @property
    def entries(self):
        beaten = any(info and info["cleared"] for info in self.infos)
        return ENTRIES_PLUS if beaten else ENTRIES

    @property
    def row_h(self):
        return ROW_H if len(self.entries) <= 3 else 10

    def confirm_rects(self):
        return [pygame.Rect(98 * 4, (92 + k * 12) * 4, 48 * 4, 11 * 4) for k in range(2)]

    def choose(self):
        import audio
        key = self.entries[self.index][0]
        if key == "continue":
            if not any(self.infos):
                audio.sfx("error")
                self.message = HELP["nosave"]
                return
            self.open_slots("continue")
        elif key in ("new", "plus"):
            self.plus = key == "plus"
            self.carry = self.plus_from = self.plus_destination = None
            if self.plus and not any(self.slot_empty(i) for i in range(len(self.infos))):
                audio.sfx("error")
                self.message = HELP["plus_full"]
                return
            self.open_slots(key)
        elif key == "options":
            import pause_menu
            audio.sfx("select")
            self.opts = pause_menu.PauseMenu(self.screen, _Shim(self.pd))
            self.opts.mode = "options"
            self.opts.option_index = 0
            self.mode = "options"

    # ---- the save files (user, 2026-12-16: four of them)
    def open_slots(self, purpose):
        import audio
        audio.sfx("select")
        self.purpose = purpose
        self.mode = "slots"
        ok = [i for i in range(len(self.infos)) if self.slot_ok(i)]
        if ok and not self.slot_ok(self.slot_index):
            self.slot_index = ok[0]

    @staticmethod
    def slot_empty(i):
        import player
        return not player.slot_exists(i)

    def slot_ok(self, i):
        info = self.infos[i]
        if self.purpose == "continue":
            return info is not None
        if self.purpose == "plus":
            return info is not None and info["cleared"]
        if self.purpose == "copy":
            return info is None
        if self.purpose == "plus_target":
            return self.slot_empty(i)
        return True

    def slot_rects(self):
        x, y, w, h = SLOT_WIN
        return [pygame.Rect((x + 3) * 4, (SLOT_Y0 + k * SLOT_DY - 2) * 4, (w - 6) * 4, (SLOT_DY - 1) * 4)
                for k in range(len(self.infos))]

    def take_slot(self, k):
        import audio
        import player
        if not self.slot_ok(k):
            audio.sfx("error")
            self.message = {"continue": HELP["empty"], "plus": HELP["notdone"], "copy": HELP["nofree"],
                            "plus_target": HELP["plus_occupied"]}.get(self.purpose, "")
            return
        self.message = ""
        if self.purpose == "continue":
            audio.sfx("select")
            self.mode = "slotmenu"
            self.slot_action = 0
        elif self.purpose == "copy":
            player.copy_slot(self.slot_from, k)
            audio.sfx("select")
            self.refresh()
            self.purpose = "continue"
            self.message = "Copied to file %d." % (k + 1)
        elif self.purpose == "plus":
            self.carry = player.PlayerData()
            self.carry.load_json(self.infos[k]["json"])
            self.plus_from = k
            self.plus_destination = None
            self.open_slots("plus_target")
            if not any(self.slot_empty(i) for i in range(len(self.infos))):
                self.message = HELP["plus_full"]
        elif self.purpose == "plus_target":
            self.plus_destination = k
            self.pick_difficulty()
        else:
            player.use_slot(k)
            if self.infos[k] is not None:
                audio.sfx("select")
                self.confirm_kind = "overwrite"
                self.mode = "confirm"
                self.confirm_yes = False
            else:
                self.pick_difficulty()

    def slot_menu_rects(self):
        x, y, w, h = SLOT_MENU_WIN
        return [pygame.Rect((x + 3) * 4, (y + 4 + k * 12 - 1) * 4, (w - 6) * 4, 11 * 4) for k in range(len(SLOT_MENU))]

    def slot_menu_pick(self, k):
        import audio
        import player
        what = SLOT_MENU[k]
        if what == "Play":
            player.use_slot(self.slot_index)
            self.leave("load_slot")
        elif what == "Copy":
            if all(self.infos):
                audio.sfx("error")
                self.message = HELP["nofree"]
                self.mode = "slots"
                return
            self.slot_from = self.slot_index
            self.purpose = "copy"
            self.mode = "slots"
            self.slot_index = [i for i in range(len(self.infos)) if self.infos[i] is None][0]
            audio.sfx("select")
        elif what == "Delete":
            audio.sfx("select")
            self.confirm_kind = "delete"
            self.mode = "confirm"
            self.confirm_yes = False
        else:
            audio.sfx("back")
            self.mode = "slots"

    def refresh(self):
        import player
        self.infos = [player.slot_info(i) for i in range(player.SLOTS)]
        self.has_save = any(self.infos)

    # ---- the difficulty
    def pick_difficulty(self):
        import audio
        audio.sfx("select")
        self.mode = "difficulty"
        self.diff_index = 1

    def diff_rects(self):
        x, y, w, h = DIFF_WIN
        return [pygame.Rect((x + 3) * 4, (DIFF_Y0 + k * DIFF_DY - 3) * 4, (w - 6) * 4, (DIFF_DY - 2) * 4) for k in range(5)]

    def take_difficulty(self, k):
        import audio
        import difficulty
        key = difficulty.ORDER[k]
        if key == "imakooky" and not difficulty.unlocked_imakooky():
            audio.sfx("error")
            return
        self.difficulty = key
        self.pick_hero()

    def pick_hero(self):
        import audio
        audio.sfx("select")
        self.mode = "hero"
        self.hero_index = 0

    def hero_rects(self):
        """The two portraits of the picker, on the 640x576 screen (for taps)."""
        return [pygame.Rect((HERO_X[k] - 2) * 4, (HERO_Y - 2) * 4, 52 * 4, 52 * 4) for k in range(2)]

    def take_hero(self, k):
        import audio
        import hero
        audio.sfx("select")
        self.hero_kind = hero.ORDER[k]
        self.hero_name = hero.HEROES[self.hero_kind]["name"]
        self.name_pos = (1, len(NAME_ROWS))     # on END: the suggested name is one press away
        self.mode = "name"

    # ---- the name entry
    def name_cells(self):
        """(column, row, label, rect on the 640x576 screen) for every key."""
        out = []
        for r, row in enumerate(NAME_ROWS):
            for col, ch in enumerate(row):
                x, y = NAME_X0 + col * NAME_DX, NAME_Y0 + r * NAME_DY
                out.append((col, r, ch, pygame.Rect((x - 4) * 4, (y - 2) * 4, NAME_DX * 4, NAME_DY * 4)))
        y = NAME_Y0 + len(NAME_ROWS) * NAME_DY + 3
        for col, (label, x) in enumerate(NAME_KEYS):
            out.append((col, len(NAME_ROWS), label, pygame.Rect((x - 6) * 4, (y - 2) * 4, 34 * 4, 11 * 4)))
        return out

    def name_move(self, b):
        col, row = self.name_pos
        rows = len(NAME_ROWS) + 1
        if b in ("up", "down"):
            was_bottom = row == len(NAME_ROWS)
            row = (row + (-1 if b == "up" else 1)) % rows
            if row == len(NAME_ROWS):
                col = 0 if col < 4 else 1
            elif was_bottom:
                col = 2 if col == 0 else 6
        else:
            width = len(NAME_KEYS) if row == len(NAME_ROWS) else len(NAME_ROWS[row])
            col = (col + (-1 if b == "left" else 1)) % width
        self.name_pos = (col, row)

    def name_key(self, label):
        import audio
        import hero
        if label == "DEL":
            if self.hero_name:
                self.hero_name = self.hero_name[:-1]
                audio.sfx("back")
            else:
                audio.sfx("error")
        elif label == "END":
            if not self.hero_name.strip():
                self.hero_name = hero.HEROES[self.hero_kind]["name"]
            self.hero_name = self.hero_name.strip()
            if self.plus:
                import player
                k = self.plus_destination
                if k is None or not self.slot_empty(k):
                    self.plus_destination = None
                    self.refresh()
                    self.open_slots("plus_target")
                    self.message = (HELP["plus_occupied"] if any(self.slot_empty(i) for i in range(len(self.infos)))
                                    else HELP["plus_full"])
                    return
                player.use_slot(k)
            self.leave("new_game")
        elif len(self.hero_name) < NAME_MAX:
            self.hero_name += label
            audio.sfx("move")
            if len(self.hero_name) == NAME_MAX:
                self.name_pos = (1, len(NAME_ROWS))   # full: jump to END
        else:
            audio.sfx("error")

    def leave(self, phase):
        import title_screen
        title_screen._sfx("title_start")
        self.go_to = phase
        self.left_at = time.time()
        self.mode = "leaving"

    def update(self, event_list):
        import audio
        if self.t0 is None:
            self.t0 = time.time()
        if self.mode == "options":
            self.draw()
            self.opts.update(event_list)
            self.present_submenu(max(0.0, time.time() - self.t0))
            if self.opts.mode != "options":
                self.mode = "menu"
                self.message = "Options saved."
            return
        presses, taps = self.input.read(event_list)
        if self.mode == "menu":
            for b in presses:
                if b in ("up", "down"):
                    i = max(0, min(len(self.entries) - 1, self.index + (-1 if b == "up" else 1)))
                    if i != self.index:
                        self.index = i
                        self.message = ""
                        audio.sfx("move")
                elif b in ("affirm", "start"):
                    self.choose()
                    break
            for pos in taps:
                for i in range(len(self.entries)):
                    if self.row_rect(i).collidepoint(pos):
                        if i == self.index:
                            self.choose()
                        else:
                            self.index = i
                            self.message = ""
                            audio.sfx("move")
        elif self.mode in ("slots", "slotmenu", "difficulty"):
            self.update_lists(presses, taps)
        elif self.mode == "hero":
            for b in presses:
                if b in ("left", "right", "up", "down"):
                    self.hero_index = 1 - self.hero_index
                    audio.sfx("move")
                elif b in ("affirm", "start"):
                    self.take_hero(self.hero_index)
                    break
                elif b == "cancel":
                    audio.sfx("back")
                    self.mode = "difficulty"
                    self.hero_kind = None
                    break
            for pos in taps:
                for k, r in enumerate(self.hero_rects()):
                    if r.collidepoint(pos):
                        if k == self.hero_index:
                            self.take_hero(k)
                        else:
                            self.hero_index = k
                            audio.sfx("move")
        elif self.mode == "name":
            for b in presses:
                if b in ("up", "down", "left", "right"):
                    self.name_move(b)
                    audio.sfx("move")
                elif b == "affirm":
                    col, row = self.name_pos
                    self.name_key(NAME_KEYS[col][0] if row == len(NAME_ROWS) else NAME_ROWS[row][col])
                elif b == "start":
                    self.name_key("END")
                elif b == "cancel":
                    if self.hero_name:
                        self.name_key("DEL")
                    else:
                        audio.sfx("back")
                        self.mode = "hero"     # nothing left to erase: back to the picker
                if self.mode != "name":
                    break
            for pos in taps:
                for col, row, label, r in self.name_cells():
                    if r.collidepoint(pos) and self.mode == "name":
                        self.name_pos = (col, row)
                        self.name_key(label)
        elif self.mode == "confirm":
            for b in presses:
                if b in ("up", "down", "left", "right"):
                    self.confirm_yes = not self.confirm_yes
                    audio.sfx("move")
                elif b in ("affirm", "start"):
                    self.answer(self.confirm_yes)
                    break
                elif b == "cancel":
                    self.answer(False)
                    break
            for pos in taps:
                for k, r in enumerate(self.confirm_rects()):
                    if r.collidepoint(pos):
                        self.answer(k == 0)
        self.draw()
        if self.mode == "leaving" and time.time() - self.left_at > 0.6:
            import title_screen
            title_screen._set_border(None)
            self.phase_handler.set_game_phase(self.go_to)

    def answer(self, yes):
        import audio
        import player
        if self.confirm_kind == "delete":
            if yes:
                player.delete_save(self.slot_index)
                audio.sfx("select")
                self.refresh()
                self.message = "File %d deleted." % (self.slot_index + 1)
            else:
                audio.sfx("back")
            self.mode = "slots" if any(self.infos) else "menu"
            return
        if yes:
            backup_save()          # the old save is kept as a backup, never just lost (user, 2026-12-16)
            self.pick_difficulty()
        else:
            audio.sfx("back")
            self.mode = "slots"

    def update_lists(self, presses, taps):
        """The save-file list, its little menu and the difficulty list."""
        import audio
        import difficulty
        if self.mode == "slots":
            n, idx = len(self.infos), self.slot_index
        elif self.mode == "slotmenu":
            n, idx = len(SLOT_MENU), self.slot_action
        else:
            n, idx = len(difficulty.ORDER), self.diff_index
        for b in presses:
            if b in ("up", "down"):
                idx = (idx + (-1 if b == "up" else 1)) % n
                audio.sfx("move")
                self.message = ""
            elif b in ("affirm", "start"):
                self.set_index(idx)
                self.list_pick(idx)
                return
            elif b == "cancel":
                audio.sfx("back")
                self.message = ""
                if self.mode == "slotmenu":
                    self.mode = "slots"
                elif self.mode == "slots" and self.purpose == "copy":
                    self.purpose = "continue"
                elif self.mode == "slots" and self.purpose == "plus_target":
                    self.slot_index = self.plus_from
                    self.carry = self.plus_from = self.plus_destination = None
                    self.open_slots("plus")
                elif self.mode == "difficulty" and self.plus:
                    self.plus_destination = None
                    self.open_slots("plus_target")
                else:
                    self.mode = "menu"
                return
        self.set_index(idx)
        rects = (self.slot_rects() if self.mode == "slots" else
                 self.slot_menu_rects() if self.mode == "slotmenu" else self.diff_rects())
        for pos in taps:
            for k, r in enumerate(rects):
                if r.collidepoint(pos):
                    if k == idx:
                        self.list_pick(k)
                    else:
                        self.set_index(k)
                        audio.sfx("move")
                    return

    def set_index(self, k):
        if self.mode == "slots":
            self.slot_index = k
        elif self.mode == "slotmenu":
            self.slot_action = k
        else:
            self.diff_index = k

    def list_pick(self, k):
        if self.mode == "slots":
            self.take_slot(k)
        elif self.mode == "slotmenu":
            self.slot_menu_pick(k)
        else:
            self.take_difficulty(k)

    # ------------------------------------------------------------------ drawing
    def _wide_background(self, w, t):
        if self._menu_native is None or self._menu_native.get_width() != w:
            self._menu_native = pygame.Surface((w, H)).convert()
            self._menu_surface = pygame.Surface((w * 4, H * 4)).convert()
        c, title = self._menu_native, self.title
        title.draw_wide_rays(c, t)
        if title.wide_center_frame is None:
            from title_screen import _load
            title.wide_center_frame = _load("bg_frame_wide_center")
        c.blit(title.wide_center_frame, ((w - W) // 2, 0))
        return c

    def _wide_fade(self, page, level):
        if level:
            from title_screen import _dither_veil
            key = (page.get_width(), level)
            cache = self.title.wide_veils
            if key not in cache:
                cache[key] = _dither_veil(level, page.get_width())
            page.blit(cache[key], (0, 0))

    def present_submenu(self, t, level=0):
        """Original centered layout on a sharp background, including Options."""
        import display
        from opening_canvas import width
        w = width()
        if w <= W:
            return
        c = self._wide_background(w, t)
        self._wide_fade(c, level)
        page = self._menu_surface
        pygame.transform.scale(c, page.get_size(), page)
        page.blit(self.screen, ((page.get_width() - self.screen.get_width()) // 2, 0))
        display.want_canvas(page, center_input=True)

    def label(self, c, words, x, y, col, width=None, height=None, align="left"):
        """Queue large glyphs only on the visible foreground; normal mode is untouched."""
        if self._large_active:
            self._large_labels.append((words, x, y, col, width, height, align))
        else:
            offset = A.text_w(words)/2 if align == "center" else A.text_w(words) if align == "right" else 0
            A.text(c, words, int(x-offset), y, col)

    def draw_large_labels(self, screen):
        for words, x, y, col, width, height, align in self._large_labels:
            A.scaled_label(screen, words, x, y, col, zoom=4, width=width, height=height, align=align)

    def draw(self):
        t = time.time() - self.t0
        import pixel_font
        self._large_labels = []
        large = bool(pixel_font.SIZE and t >= 0.4 and self.mode != "leaving")
        self._large_active = large and self.mode == "menu"
        title = self.title
        import display
        from opening_canvas import width
        w_native = width() if self.mode == "menu" else W
        self._menu_width = w_native
        wide = w_native != W
        if wide:
            c = self._wide_background(w_native, t)
        else:
            title.draw_rays(t)
            c = self.canvas
            c.blit(title.canvas, (0, 0))
        logo_x = (w_native - W) // 2
        c.blit(title.tcg, (13 + logo_x, 3))
        c.blit(title.three, (132 + logo_x, 4))

        # the menu
        menu, info, card, footer = menu_layout(w_native)
        mx, my, mw, mh = menu
        A.window(c, menu)
        for i, (key, label) in enumerate(self.entries):
            ry = ROW0 + i * self.row_h
            sel = i == self.index
            if sel:
                pygame.draw.rect(c, A.NAVY, (mx + 3, ry - 1, mw - 6, self.row_h - 1))
                pygame.draw.rect(c, A.BLUE, (mx + 3, ry - 1, mw - 6, 1))
            rows, pal = ICONS[key]
            A.grid(c, rows, mx + 12, ry + 1, pal)
            off = key == "continue" and not self.has_save
            colour = A.GREY if off else (A.CREAM if sel else A.INK)
            self.label(c, label, mx + 25, ry + 2, colour, mw-28, self.row_h-3)
        A.grid(c, A.CURSOR[int(t * 4) % 2], mx + 3, ROW0 + self.index * self.row_h + 2, A.CURSOR_PAL)

        # where the save was made
        x, y, w, h = info
        A.window(c, info)
        if self.has_save:
            pin = """
                .rrr.
                rrwrr
                rwwwr
                rrwrr
                .rrr.
                ..r..
                ..r.."""
            A.grid(c, pin, x + 5, y + 5, {"r": A.RED, "w": A.CREAM})
            place = A.place_name(self.pd.current_map_class)
            self.label(c, A.fit(place, w-18), x+12, y+5, A.INK, w-18, 10)
            A.grid(c, """
                .kkkk.
                kggggk
                kgwggk
                kgwggk
                kggggk
                .kkkk.""", x + 5, y + 17, {"k": A.GOLD_D, "g": A.GOLD, "w": A.GOLD_L})
            self.label(c, str(self.pd.coins), x+13, y+16, A.INK, w-18, 11)
            deck = self.pd.deck_name or ("%d cards" % sum(self.pd.deck.values()) if self.pd.deck else "No deck")
            A.grid(c, A.ICONS["deck"][0], x + 4, y + 27, A.ICONS["deck"][1])
            self.label(c, A.fit(deck, w-19), x+16, y+28, A.INK, w-19, 10)
        else:
            self.label(c, "No save yet", x+w/2, y+16, A.GREY_D, w-8, 11, "center")

        # the saved player as a card, or an empty card
        if self.has_save:
            A._card(c, card[0], card[1], self.pd)
        else:
            self.empty_card(c, *card)

        # the text box
        picking = self.mode in ("hero", "name") or (self.mode == "leaving" and self.hero_kind)
        if not picking:                               # the picker and the name entry need no help text
            A.window(c, footer)
            if self.mode == "confirm":
                text = HELP["delete"] if self.confirm_kind == "delete" else HELP["confirm"]
            elif self.mode in ("slots", "slotmenu"):
                text = self.message or HELP["slots_" + ("continue" if self.mode == "slotmenu" else self.purpose)]
            elif self.mode == "difficulty":
                import difficulty
                key = difficulty.ORDER[self.diff_index]
                locked = key == "imakooky" and not difficulty.unlocked_imakooky()
                text = difficulty.HELP["locked" if locked else key]
            else:
                text = self.message or HELP[self.entries[self.index][0]]
            self._large_active = large
            lines = A.wrap(text, footer[2] - 14)[:2]
            for k, line in enumerate(lines):
                # Two lines are tightly packed; one-line help can scale fully.
                self.label(c, line, footer[0]+5, 123+k*9, A.INK,
                           footer[2]-10, 9 if len(lines)>1 else 11)

        self._large_active = large and self.mode == "slots"
        if self.mode in ("slots", "slotmenu") or (self.mode == "confirm" and self.purpose):
            self.draw_slots(c, t)
        self._large_active = large
        if self.mode == "slotmenu":
            self.draw_slot_menu(c, t)
        if self.mode == "difficulty":
            self.draw_difficulty(c, t)

        if self.mode == "confirm":
            A.window(c, (94, 88, 56, 30))
            for k, label in enumerate(("Yes", "No")):
                ry = 92 + k * 12
                sel = (k == 0) == self.confirm_yes
                if sel:
                    pygame.draw.rect(c, A.NAVY, (97, ry - 1, 50, 11))
                self.label(c, label, 110, ry+1, A.CREAM if sel else A.INK, 35, 10)
            A.grid(c, A.CURSOR[int(t * 4) % 2], 99, 92 + (0 if self.confirm_yes else 12) + 1, A.CURSOR_PAL)

        if self.mode == "hero":
            self.draw_heroes(c, t)
        elif self.mode == "name" or (self.mode == "leaving" and self.hero_kind):
            self.draw_name(c, t)

        level = max(0, 16-int(t/0.4*16)) if t < 0.4 else 0
        if self.mode == "leaving":
            k = (time.time()-self.left_at)/0.5
            level = max(level,min(16,max(0,int(k*16)+1)))
        if wide:
            self._wide_fade(c, level)
            pygame.transform.scale(c, self._menu_surface.get_size(), self._menu_surface)
            self.draw_large_labels(self._menu_surface)
            display.want_canvas(self._menu_surface)  # click coordinates match the expanded rows
            return
        if level:
            c.blit(title.veils[level],(0,0))
        pygame.transform.scale(c, self.screen.get_size(), self.screen)
        self.draw_large_labels(self.screen)
        if self.mode == "menu":
            # Full in a narrow window still uses the classic frame, not a fake 16:9 background.
            display.want_canvas(self.screen)
        elif self.mode != "options":
            self.present_submenu(t, level)

    def draw_slots(self, c, t):
        """The four save files: name, difficulty (a gold star once it was finished on Very Hard or harder),
        medals, cards and the day it was last saved."""
        import difficulty
        x0, y0, w, h = SLOT_WIN
        A.window(c, SLOT_WIN)
        title = {"continue": "Continue", "new": "New Game", "plus": "New Game+ source",
                 "plus_target": "New Game+ destination", "copy": "Copy to..."}[self.purpose]
        self.label(c, title, x0+w/2, y0+4, A.INK, w-10, 10, "center")
        for k, info in enumerate(self.infos):
            y = SLOT_Y0 + k * SLOT_DY
            sel = k == self.slot_index and self.mode in ("slots", "slotmenu", "confirm")
            ok = self.slot_ok(k)
            if sel:
                pygame.draw.rect(c, A.NAVY, (x0 + 3, y - 2, w - 6, SLOT_DY - 1))
                pygame.draw.rect(c, A.BLUE, (x0 + 3, y - 2, w - 6, 1))
            else:
                pygame.draw.rect(c, A.GREY if not ok else A.CREAM, (x0 + 3, y + SLOT_DY - 3, w - 6, 1))
            ink = A.CREAM if sel else (A.INK if ok else A.GREY)
            self.label(c, str(k+1), x0+12, y+1, A.RED if not sel else A.GOLD_L, 9, 10)
            if info is None:
                self.label(c, "Empty", x0+22, y+6, A.GREY_D if not sel else A.CREAM, w-30, 11)
                continue
            self.label(c, A.fit(info["name"], 52), x0+22, y+1, ink, 52, 10)
            dname = difficulty.NAMES.get(info["difficulty"], "Normal")
            dx = x0 + w - 8 - A.text_w(dname)
            A.text(c, dname, dx, y + 1, ink)
            if info["crown"]:
                A.grid(c, STAR, dx - 8, y + 2, {"g": A.GOLD})
            line = "Medals %d  Cards %d" % (info["medals"], info["cards"])
            if self._large_active:
                date = info["when"]
                date_width = A.text_w(date) * 1.125
                room = w - 36 - date_width
                self.label(c, A.fit(line, 96), x0+22, y+11, ink, room, 10)
                self.label(c, date, x0+w-8, y+11, ink, date_width, 10, "right")
            else:
                A.text(c, A.fit(line, 96), x0 + 22, y + 11, ink)
                A.text(c, info["when"], x0 + w - 8 - A.text_w(info["when"]), y + 11, ink)
        if self.mode == "slots":
            A.grid(c, A.CURSOR[int(t * 4) % 2], x0 + 4, SLOT_Y0 + self.slot_index * SLOT_DY + 1, A.CURSOR_PAL)

    def draw_slot_menu(self, c, t):
        x0, y0, w, h = SLOT_MENU_WIN
        A.window(c, SLOT_MENU_WIN)
        for k, label in enumerate(SLOT_MENU):
            y = y0 + 4 + k * 12
            sel = k == self.slot_action
            if sel:
                pygame.draw.rect(c, A.NAVY, (x0 + 3, y - 1, w - 6, 11))
            self.label(c, label, x0+14, y+1, A.CREAM if sel else (A.RED if label == "Delete" else A.INK), w-18, 10)
        A.grid(c, A.CURSOR[int(t * 4) % 2], x0 + 4, y0 + 4 + self.slot_action * 12 + 1, A.CURSOR_PAL)

    def draw_difficulty(self, c, t):
        import difficulty
        x0, y0, w, h = DIFF_WIN
        A.window(c, DIFF_WIN)
        title = "Difficulty"
        self.label(c, title, x0+w/2, y0+5, A.INK, w-10, 11, "center")
        open_ = difficulty.unlocked_imakooky()
        for k, key in enumerate(difficulty.ORDER):
            y = DIFF_Y0 + k * DIFF_DY
            sel = k == self.diff_index
            locked = key == "imakooky" and not open_
            if sel:
                pygame.draw.rect(c, A.NAVY, (x0 + 3, y - 3, w - 6, DIFF_DY - 2))
                pygame.draw.rect(c, A.BLUE, (x0 + 3, y - 3, w - 6, 1))
            label = "? ? ?" if locked else difficulty.NAMES[key]
            self.label(c, label, x0+18, y+1, A.CREAM if sel else (A.GREY if locked else A.INK), w-64, 11)
            # pips: how hard, one to five
            for p in range(5):
                col = (A.RED if p >= 3 else A.GOLD) if p <= k and not locked else A.GREY
                pygame.draw.rect(c, col, (x0 + w - 44 + p * 7, y + 2, 5, 5))
        A.grid(c, A.CURSOR[int(t * 4) % 2], x0 + 5, DIFF_Y0 + self.diff_index * DIFF_DY + 1, A.CURSOR_PAL)

    def draw_heroes(self, c, t):
        """New Game: the boy and the girl side by side; the chosen one framed in gold."""
        import hero
        A.window(c, HERO_WIN)
        title = "Who are you?"
        self.label(c, title, HERO_WIN[0]+HERO_WIN[2]/2, HERO_WIN[1]+5, A.INK, HERO_WIN[2]-10, 11, "center")
        for k, kind in enumerate(hero.ORDER):
            x, y = HERO_X[k], HERO_Y
            sel = k == self.hero_index
            if sel:
                pygame.draw.rect(c, A.GOLD_D, (x - 3, y - 3, 54, 54))
                pygame.draw.rect(c, A.GOLD_L if int(t * 3) % 2 else A.GOLD, (x - 2, y - 2, 52, 52))
            else:
                pygame.draw.rect(c, A.INK, (x - 1, y - 1, 50, 50))
            c.blit(hero.portrait_small(kind), (x, y))
            label = "Boy" if kind == "boy" else "Girl"
            A.text(c, label, x + (48 - A.text_w(label)) // 2, y + 53, A.INK)

    def draw_name(self, c, t):
        """The name entry: the small portrait, the name so far, the letter grid."""
        import hero
        x0, y0, w, h = NAME_WIN
        A.window(c, NAME_WIN)
        face = pygame.transform.scale(hero.portrait_small(self.hero_kind), (24, 24))
        pygame.draw.rect(c, A.INK, (x0 + 7, y0 + 4, 26, 26))
        c.blit(face, (x0 + 8, y0 + 5))
        self.label(c, "Your name?", x0+40, y0+6, A.INK, 90, 10)
        # the name on slots, the next one blinking
        for i in range(NAME_MAX):
            sx = x0 + 40 + i * 9
            pygame.draw.rect(c, A.GREY_D if i != len(self.hero_name) or int(t * 3) % 2 else A.RED, (sx, y0 + 25, 7, 1))
            if i < len(self.hero_name):
                ch = self.hero_name[i]
                A.text(c, ch, sx + (7 - A.text_w(ch)) // 2, y0 + 17, A.NAVY)
        col, row = self.name_pos
        for r, letters in enumerate(NAME_ROWS):
            for k, ch in enumerate(letters):
                x, y = NAME_X0 + k * NAME_DX, NAME_Y0 + r * NAME_DY
                if (k, r) == (col, row):
                    pygame.draw.rect(c, A.NAVY, (x - 3, y - 2, 11, 11))
                A.text(c, ch, x + (5 - A.text_w(ch)) // 2, y, A.CREAM if (k, r) == (col, row) else A.INK)
        y = NAME_Y0 + len(NAME_ROWS) * NAME_DY + 3
        for k, (label, x) in enumerate(NAME_KEYS):
            sel = (k, len(NAME_ROWS)) == (col, row)
            if sel:
                pygame.draw.rect(c, A.NAVY, (x - 4, y - 2, 28, 11))
            A.text(c, label, x + (20 - A.text_w(label)) // 2, y, A.CREAM if sel else (A.RED if label == "END" else A.INK))

    def empty_card(self, c, x, y):
        w, h = 68, 92
        pygame.draw.rect(c, A.INK, (x + 1, y, w - 2, h))
        pygame.draw.rect(c, A.INK, (x, y + 1, w, h - 2))
        pygame.draw.rect(c, A.NAVY, (x + 1, y + 1, w - 2, h - 2))
        pygame.draw.rect(c, A.BLUE, (x + 4, y + 4, w - 8, h - 8), 1)
        if self.ball is None:                      # the user's Poke Ball, snapped to the grid
            import title_screen
            self.ball = title_screen._load("pokeball_menu")
        b = self.ball
        c.blit(b, (x + (w - b.get_width()) // 2, y + (h - 16 - b.get_height()) // 2 + 2))
        label = "Welcome!"
        A.text(c, label, x + (w - A.text_w(label)) // 2, y + h - 14, A.CREAM)
