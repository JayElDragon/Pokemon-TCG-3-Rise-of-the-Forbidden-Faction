"""Every duellist's portrait by name, for the plate next to the opponent's name in a duel
(user, 2026-12-09: all characters must show their portrait there).

duel.py asks find(name) when the duel was started without a portrait. It looks through every
NPC class (all subclasses of map_npcs.ClubDuellist, including the Neo club members, the FF Base
members and the post-game ones, which are built at import or by a function) and keeps the first
portrait found for each name. "Malinda (Dome)" and "Malinda (Teacher)" are Malinda.
"""
import importlib

_cache = None
_sprites = {}

MODULES = ("map_npcs", "ff_base", "neo_places", "neo_clubs", "trading_post", "townsfolk", "postgame",
           "dome_midpoint", "ending")
def _file(f):
    import characters
    return lambda: characters.load_portrait_file(f)


def _ranger(kind):
    def get():
        import postgame
        return postgame.ranger_portrait(kind)
    return get


# name -> function returning a portrait, for duellists with no NPC class of their own
EXTRA = {"Malinda": _file("neo/malinda_throne.png"), "Malinda (Dome)": _file("neo/malinda_dome.png"),
         "Malinda (Teacher)": _file("neo/malinda_teacher.png"), "Jumbo Stevo": _file("jumbo steve.png"), "Imakooky?": _file("imakuni portrait.png"),
         "Red Trooper": _ranger("Red"), "Blue Trooper": _ranger("Blue"), "Yellow Trooper": _ranger("Yellow"),
         "Pink Trooper": _ranger("God")}


def _subclasses(cls):
    out = []
    for c in cls.__subclasses__():
        out.append(c)
        out += _subclasses(c)
    return out


def _build():
    import map_npcs
    for m in MODULES:
        try:
            importlib.import_module(m)
        except Exception:      # a module that can't load here must not break duels
            pass
    try:
        for club in map_npcs.NEO_DUELLISTS:
            map_npcs.neo_club_npcs(club)
    except Exception:
        pass
    found = {}
    _sprites.clear()

    def read(name, cls):
        try:
            npc = cls()
            pose = getattr(getattr(npc, "sprite", None), "facing_down", None)
            if pose is not None:
                _sprites.setdefault(name, pose)
            return getattr(npc, "portrait", None)
        except Exception:
            return None

    # the author's own island classes (Tyler, Norton...): plain classes named after the person
    for cname, cls in vars(map_npcs).items():
        if isinstance(cls, type) and hasattr(cls, "interact_object") and not issubclass(cls, map_npcs.ClubDuellist):
            face = read(cname, cls)
            if face is not None:
                found.setdefault(cname, face)
    for cls in _subclasses(map_npcs.ClubDuellist):
        name = getattr(cls, "name", None) or cls.__name__    # the old island classes are named after the person
        if not isinstance(name, str) or not name or found.get(name) is not None:
            continue
        found[name] = read(name, cls)
    return found


def base_name(name):
    """'Malinda (Dome)' -> 'Malinda'."""
    return name.split(" (")[0] if name else name


def find(name):
    global _cache
    if not name:
        return None
    if _cache is None:
        _cache = _build()
    for n in (name, base_name(name)):
        if n in EXTRA:              # chosen by hand: before any NPC class of the same name
            try:
                return EXTRA[n]()
            except Exception:
                pass
        if _cache.get(n) is not None:
            return _cache[n]
        if n in EXTRA:
            try:
                return EXTRA[n]()
            except Exception:
                return None
    return None


def find_sprite(name):
    """Standing front pose of the actual map actor, including sprite-only NPCs."""
    global _cache
    if _cache is None:
        _cache = _build()
    return _sprites.get(name) or _sprites.get(base_name(name))
