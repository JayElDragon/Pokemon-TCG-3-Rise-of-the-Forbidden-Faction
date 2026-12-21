import json
import os
import sys
import tempfile

import mapinfo

'''
Contains player name, player decks, collection, beaten duellists and event flags,
plus save/load (a JSON file on PC, browser localStorage in the web/Android build).
'''

SAVE_KEY = "gb3_save"
# Android (python-for-android): the app's private folder; PC: the user's home folder
SAVE_DIR = os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")
SAVE_FILE = os.path.join(SAVE_DIR, ".pokemon_tcg_gb3_save.json")     # slot 1 (the save from before the slots)
SLOTS = 4                       # four save files (user, 2026-12-16)
SLOT = 0                        # the one in play
SLOT_FILE = os.path.join(SAVE_DIR, ".pokemon_tcg_gb3_slot.txt")      # the slot played last


def slot_path(i):
    return SAVE_FILE if i == 0 else SAVE_FILE.replace("_save.json", "_save%d.json" % (i + 1))


def _key(i):
    return SAVE_KEY if i == 0 else "%s%d" % (SAVE_KEY, i + 1)


def last_slot():
    try:
        with open(SLOT_FILE, encoding="utf8") as f:
            return max(0, min(SLOTS - 1, int(f.read().strip() or 0)))
    except (OSError, ValueError):
        return 0


def use_slot(i):
    global SLOT
    SLOT = max(0, min(SLOTS - 1, int(i)))
    try:
        with open(SLOT_FILE, "w", encoding="utf8") as f:
            f.write(str(SLOT))
    except OSError:
        pass


def slot_info(i):
    """What the save-file list shows for slot i, or None if it is empty."""
    try:
        s = read_save(i)
        if not s:
            return None
        d = json.loads(s)
    except Exception:
        return None
    import time as _t
    import tcg_decks
    flags = d.get("flags", {}) or {}
    beaten = d.get("beaten", {}) or {}
    try:
        when = _t.strftime("%m/%d", _t.localtime(os.path.getmtime(slot_path(i))))
    except OSError:
        when = ""
    medals = len(tcg_decks.medals(beaten)) + len(tcg_decks.neo_medals(beaten))
    return {"name": d.get("name", "?"), "hero": d.get("hero", "boy"), "difficulty": flags.get("difficulty") or "normal",
            "medals": medals, "cards": sum((d.get("pool") or {}).values()), "coins": d.get("coins", 0), "when": when,
            "cleared": bool(flags.get("credits_done")),
            "crown": bool(flags.get("cleared_veryhard") or flags.get("cleared_imakooky")), "json": s}


def slot_exists(i):
    store = _storage()
    # Even an unreadable or empty file is occupied and must not be overwritten.
    return store.getItem(_key(i)) is not None if store is not None else os.path.exists(slot_path(i))


def copy_slot(src, dst):
    s = read_save(src)
    if s:
        _write(s, dst)


class PlayerData:
    def __init__(self, card_pool=None, event_flags=None, player_name="Mark", removed_npcs=None, currently_greyscale=False, current_map_class=mapinfo.MasonCenter):
        self.achievement_run = None
        self.card_pool = {}      # card id -> copies owned
        self.event_flags = {
            "opening_cutscene": False,   # the Malinda intro plays once, at the start of a new game
            "mason disappeared": False,
            "coins_x10": True,           # a game started after the x10 economy (2026-12-16)
        }
        if event_flags:
            self.event_flags.update(event_flags)
        self.player_name = player_name
        self.removed_npcs = removed_npcs if removed_npcs is not None else set()
        self.currently_greyscale = currently_greyscale
        self.current_map_class = current_map_class
        self.deck = {}           # card id -> copies in the current deck
        self.deck_name = ""
        self.decks = [{}, {}, {}, {}]  # four deck slots (user, 2026-12-16); self.deck is the one in use
        self.deck_slot = 0
        self.deck_covers = ["", "", "", ""]   # the type each deck's box shows (deck_slots.py)
        self.deck_names = ["", "", "", ""]    # names the player gave the decks ("" = named after the type)
        self.deck_marks = [None, None, None, None]   # where each box's Energy emblem sits, (u, v) 0..1
        self.beaten = {}         # duellist name -> wins
        import economy
        self.coins = economy.starting_coins(self)  # loading a save restores its own balance
        self.x, self.y, self.facing = None, None, "up"
        self.hero = "boy"       # the protagonist: "boy" or "girl" (hero.py)

    def _slots(self):
        """The four slots as saved: the deck in use (which other code changes directly) in its own slot."""
        self.decks[self.deck_slot] = dict(self.deck)
        return [dict(x) for x in self.decks]

    def set_flag(self, flagname):
        self.event_flags[flagname] = True

    def add_cards(self, cards):
        if not isinstance(cards, list):
            raise TypeError("expected a list")
        from tcg.cards import JAY_GIFTS
        for card in cards:
            if card not in JAY_GIFTS:
                self.card_pool[card] = self.card_pool.get(card, 0) + 1

    def claim_jay_gift(self, card, save):
        # Commit the card and its once-per-campaign marker before awarding
        # profile-wide trophies. A failed disk write leaves the gift retryable.
        from tcg.cards import JAY_GIFTS
        flag = JAY_GIFTS[card]
        if self.event_flags.get(flag):
            return False
        had_card = card in self.card_pool
        count = self.card_pool.get(card, 0)
        had_flag = flag in self.event_flags
        old_flag = self.event_flags.get(flag)
        self.card_pool[card] = count + 1
        self.event_flags[flag] = True
        if not save():
            if had_card:
                self.card_pool[card] = count
            else:
                self.card_pool.pop(card, None)
            if had_flag:
                self.event_flags[flag] = old_flag
            else:
                self.event_flags.pop(flag, None)
            return False
        import achievements
        achievements.sync(self)
        return True

    def set_name(self, name):
        self.player_name = name

    def remove_npc(self, npc):
        self.removed_npcs.add(npc)

    def undelete_npc(self, npc):
        self.removed_npcs.remove(npc)

    def toggle_greyscale(self):
        self.currently_greyscale = not self.currently_greyscale

    # ------------------------------------------------------------ save / load
    def to_json(self):
        return json.dumps({
            "v": 1, "achievement_run": self.achievement_run, "name": self.player_name, "flags": self.event_flags, "pool": self.card_pool,
            "deck": self.deck, "deck_name": self.deck_name, "decks": self._slots(), "deck_slot": self.deck_slot, "covers": self.deck_covers, "names": self.deck_names, "marks": self.deck_marks, "beaten": self.beaten, "coins": self.coins,
            "map": self.current_map_class.__name__, "x": self.x, "y": self.y, "facing": self.facing,
            "hero": self.hero,
        })

    def load_json(self, s):
        d = json.loads(s)
        key = d.get("achievement_run")
        self.achievement_run = key if isinstance(key, str) and len(key) == 32 else None
        self.player_name = d.get("name", self.player_name)
        self.event_flags.update(d.get("flags", {}))
        self.card_pool = d.get("pool", {})
        self.deck = d.get("deck", {})
        self.deck_name = d.get("deck_name", "")
        decks = [dict(x) for x in (d.get("decks") or [])][:4]
        self.deck_slot = max(0, min(3, int(d.get("deck_slot", 0) or 0)))
        if not decks:                       # a save from before the slots: its deck goes in slot 1
            decks, self.deck_slot = [dict(self.deck)], 0
        self.decks = decks + [{} for _ in range(4 - len(decks))]
        covers = [str(x or "") for x in (d.get("covers") or [])][:4]
        self.deck_covers = covers + ["" for _ in range(4 - len(covers))]
        names = [str(x or "")[:18] for x in (d.get("names") or [])][:4]
        self.deck_names = names + ["" for _ in range(4 - len(names))]
        marks = [(list(m)[:2] if m else None) for m in (d.get("marks") or [])][:4]
        self.deck_marks = marks + [None for _ in range(4 - len(marks))]
        self.beaten = d.get("beaten", {})
        if "Vega" in self.beaten:  # name used by older saves for the Cup champion
            from tcg_decks import CUP_CHAMPION
            legacy_wins = self.beaten.pop("Vega")
            self.beaten[CUP_CHAMPION] = max(self.beaten.get(CUP_CHAMPION, 0), legacy_wins)
        self.coins = d.get("coins", 0)
        if not d.get("flags", {}).get("coins_x10"):        # the economy went x10 (2026-12-16): old saves too
            self.coins *= 10
            self.event_flags["coins_x10"] = True
        self.current_map_class = find_map_class(d.get("map", ""), self.current_map_class)
        self.x, self.y, self.facing = d.get("x"), d.get("y"), d.get("facing", "up")
        self.hero = d.get("hero", "boy")   # saves from before the choice are the boy
        if not self.event_flags.get("difficulty"):     # saves from before the difficulty: Normal, or Very Hard if
            import options                              # they played on the old Grand Master level
            self.event_flags["difficulty"] = "veryhard" if options.had_grand_master() else "normal"
        sync_ex_cards(self)


# every file with rooms in it: a save made in any of them must load back into that room
ROOM_MODULES = ("mapinfo", "ff_base", "neo_places", "neo_flight", "trading_post", "postgame", "ending",
                "dome_midpoint")


def find_map_class(name, default):
    """The room class a save names, from whichever file defines it (default if none does)."""
    import importlib
    if not name:
        return default
    if name == "TradingPost":
        # Saves store just the class name; skip mapinfo's abandoned room prototype.
        from trading_post import TradingPost
        return TradingPost
    for m in ROOM_MODULES:
        try:
            cls = getattr(importlib.import_module(m), name, None)
        except ImportError:
            continue
        if isinstance(cls, type):
            return cls
    return default


def sync_ex_cards(pd):
    """The Pokemon-ex cards in the collection follow the story's count (event_flags ex_cards):
    saves from before the card existed get theirs."""
    from tcg.cards import EX_CARD
    n = int(pd.event_flags.get("ex_cards", 0) or 0)
    if pd.card_pool.get(EX_CARD, 0) < n:
        pd.card_pool[EX_CARD] = n


def _storage():
    if sys.platform == "emscripten":
        import platform as _p
        return _p.window.localStorage
    return None


def _write(s, slot):
    st = _storage()
    if st is not None:
        st.setItem(_key(slot), s)
    else:
        path = slot_path(slot)
        # Write beside the destination so replace is atomic on the same filesystem.
        # If the device loses power during the write, the previous save still exists.
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=SAVE_DIR, prefix=".tcg3-slot-",
                                             encoding="utf8", delete=False) as f:
                temp = f.name
                f.write(s)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, path)
        finally:
            if temp is not None and os.path.exists(temp):
                os.unlink(temp)


def write_save(data, slot=None):
    _write(data.to_json(), SLOT if slot is None else slot)


def read_save(slot=None):
    slot = SLOT if slot is None else slot
    st = _storage()
    if st is not None:
        return st.getItem(_key(slot))
    path = slot_path(slot)
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            return f.read()
    return None


def delete_save(slot=None):
    slot = SLOT if slot is None else slot
    st = _storage()
    if st is not None:
        st.removeItem(_key(slot))
    elif os.path.exists(slot_path(slot)):
        os.remove(slot_path(slot))


SLOT = last_slot()
