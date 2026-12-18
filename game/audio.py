"""Music: picks the track for where the player is and plays the jingles.

The tracks are original Game Boy style pieces rendered by tools/music/build_music.py into
assets/music/*.ogg. A loop is cut from one continuous take, so it wraps without a seam. Songs
with an opening (title, duel, master) have <name>_intro.ogg: it plays once, then the loop follows
and never goes back to the opening.

Map music resumes after duels or jingles in the same area. Crossing into an
area with its own theme starts it from the beginning; rooms sharing a theme stay seamless.

main.py calls update() once a frame; the rest of the game only calls jingle() for one-off moments
(a medal, a booster pack).
"""
import json
import os

import pygame

MUSIC_DIR = os.path.join("assets", "music")
VOLUME = 0.7

# map class name -> track (anything else outdoors is the island theme)
MAP_TRACKS = {
    "MasonCenter": "lab", "MasonLeft": "lab", "MasonRight": "lab", "IshiharasHouse": "ishihara",
    "ChallengeHall": "challenge_hall",
    "PokemonDomeEntrance": "dome", "PokemonDomeInterior": "dome",
    "AirportTcg": "airport", "AirportNeo": "airport",
    "PlaneCabinNight": None,          # no music in the nightmare, only the white noise (neo_flight.py)
    "PlaneCabinDay": "plane_day",
    "NeoContinent": "neo_continent", "NeoStadium": "neo_stadium", "GullPier": "gull_pier",
    "OldTemple": "old_temple", "WanderingImakooky": "desert", "TradingPost": "trading_post",
    "FfBaseOutside": "ff_base", "FfLounge": "ff_lounge", "FfMirrorRoom": "mirror_room",
    "FfThroneRoom": "malinda_throne",
    "LakesideHall": "dance",          # the Troopers (postgame.py)
}
# one theme for every club on TCG Island, one for every club on the Neo Continent
MAP_TRACKS.update({k: "club" for k in ("FightingClub", "WaterClub", "FireClub", "GrassClub",
                                       "LightningClub", "PsychicClub", "RockClub", "ScienceClub")})
# every Neo club has its own room theme too (user, 2026-12-15)
MAP_TRACKS.update({"Neo%sClub" % k + suffix: "club_" + k.lower() for k in
                   ("Flying", "Bug", "Colorless", "Ghost", "Metal", "Ice", "Dark", "Ground")
                   for suffix in ("", "Lobby", "Lounge")})
# TCG Island's clubs (map class -> club): until its master is beaten (and before the FF leaves the
# island at the Dome midpoint) the club plays the FF's march instead of the club theme
ISLAND_CLUBS = {k + "Club": k for k in ("Fighting", "Water", "Fire", "Grass", "Lightning", "Psychic", "Rock",
                                        "Science")}
ISLAND_CLUBS.update({k + suffix: v for k, v in list(ISLAND_CLUBS.items()) for suffix in ("Lounge", "Lobby")})     # the lounge at each club's door
# every island club (and its lounge) has a theme of its own (user, 2026-12-15)
MAP_TRACKS.update({k: "club_" + v.lower() for k, v in ISLAND_CLUBS.items()})
# duels with a theme of their own, by the opponent's name (the rest: see duel_track)
DUEL_TRACKS = {
    "Vega": "cup_vega", "Celeste": "champion_celeste", "Midnight": "master_midnight",
    "Malinda (Teacher)": "malinda_teacher", "Máson": "mason_duel", "M̷áson": "mason_duel",
    "Imakooky?": "dance", "Pink Trooper": "god_imakooky",
    "Red Trooper": "rangers", "Blue Trooper": "rangers", "Yellow Trooper": "rangers",
}
# tracks that pick up where they left off when they come back
RESUME = {"ff_invasion", "title", "menu", "island", "lab", "ishihara", "club", "neo_club", "club_fighting", "club_fire", "club_grass", "club_lightning", "club_psychic", "club_rock", "club_science", "club_water", "club_flying", "club_bug", "club_colorless", "club_ghost", "club_metal", "club_ice", "club_dark", "club_ground", "challenge_hall", "dome",
          "airport", "neo_continent", "neo_stadium", "gull_pier", "old_temple", "desert", "trading_post",
          "ff_base", "ff_lounge", "mirror_room", "malinda_throne", "malinda_school", "credits"}

try:
    with open(os.path.join(MUSIC_DIR, "lengths.json"), encoding="utf8") as _f:
        LENGTHS = json.load(_f)
except Exception:
    LENGTHS = {}

_state = {"track": None, "jingle": None, "after": None, "duel_seen": None, "result_played": False,
          "ok": None, "muted": False, "t0": 0, "offset": 0.0, "pos": {}, "map_theme": None}


def _ready():
    if _state["ok"] is None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 1024)
            _state["ok"] = True
        except Exception as e:   # no audio device: play silently
            print("audio off:", e)
            _state["ok"] = False
    return _state["ok"]


def _path(name):
    return os.path.join(MUSIC_DIR, name + ".ogg")


def _position():
    """Seconds into the current track's loop, or None while its opening is still playing."""
    name = _state["track"]
    info = LENGTHS.get(name)
    if not name or not info or _state["jingle"] is not None:
        return None
    t = (pygame.time.get_ticks() - _state["t0"]) / 1000 + _state["offset"]
    if t < 0:
        return None
    return t % info["length"]


def _remember():
    name = _state["track"]
    if name in RESUME:
        pos = _position()
        if pos is not None:
            _state["pos"][name] = pos
        else:
            _state["pos"].pop(name, None)


def play(name, fade_ms=350, *, restart=False):
    """Loop a track, optionally discarding any saved point in its loop."""
    if not _ready() or _state["muted"]:
        _state["track"] = name
        return
    if not restart and name == _state["track"] and _state["jingle"] is None and (pygame.mixer.music.get_busy() or
                                                                   (name or "").endswith("!once")):
        return
    _remember()
    _state["track"] = name
    _state["jingle"] = None
    if not name:
        pygame.mixer.music.fadeout(fade_ms)
        return
    info = LENGTHS.get(name, {})
    pos = _state["pos"].pop(name, None) if name in RESUME else None
    if restart:
        pos = None
    try:
        if name.endswith("!once") or name.endswith("!loop"):
            # "x!once": the file once, then silence (a stinger); "x!loop": straight into the loop, no intro
            # (the opening: Malinda's intro as she walks in, her theme from her first line; user, 2026-12-16)
            once = name.endswith("!once")
            pygame.mixer.music.load(_path(name[:-5]))
            pygame.mixer.music.set_volume(VOLUME)
            pygame.mixer.music.play(loops=0 if once else -1, fade_ms=min(fade_ms, 60) if once else fade_ms)
            _state["offset"] = 0.0
        elif pos is not None:
            # carry on from where it was; later passes loop from the top of the loop
            pygame.mixer.music.load(_path(name))
            pygame.mixer.music.set_volume(VOLUME)
            pygame.mixer.music.play(loops=-1, start=pos, fade_ms=fade_ms)
            _state["offset"] = pos
        elif info.get("intro") and os.path.exists(_path(name + "_intro")):
            # the opening once, then the loop queued right behind it
            pygame.mixer.music.load(_path(name + "_intro"))
            pygame.mixer.music.set_volume(VOLUME)
            pygame.mixer.music.play(loops=0, fade_ms=min(fade_ms, 60))
            pygame.mixer.music.queue(_path(name), loops=-1)
            _state["offset"] = -info["intro"]
        else:
            pygame.mixer.music.load(_path(name))
            pygame.mixer.music.set_volume(VOLUME)
            pygame.mixer.music.play(loops=-1, fade_ms=fade_ms)
            _state["offset"] = 0.0
        _state["t0"] = pygame.time.get_ticks()
    except Exception as e:
        print("music:", e)


DUEL_END_JINGLES = ("victory", "defeat")


def jingle(name, then=None):
    """Play a short piece once; then `then` (or the track that was playing) comes back.
    then="" means silence afterwards."""
    if not _ready() or _state["muted"]:
        return
    _remember()
    _state["after"] = then if then is not None else _state["track"]
    _state["jingle"] = name
    try:
        pygame.mixer.music.load(_path(name))
        pygame.mixer.music.set_volume(VOLUME)
        pygame.mixer.music.play(loops=0)
    except Exception as e:
        print("music:", e)
        _state["jingle"] = None


def end_jingle(name):
    """Cut a jingle short when what it belongs to is over (the pack opening closed, 2026-12-16): it fades
    out and the music it interrupted comes back."""
    if not _ready() or _state["jingle"] != name:
        return
    pygame.mixer.music.fadeout(300)
    _state["jingle"] = None
    nxt, _state["after"] = _state["after"], None
    _state["track"] = None
    if nxt:
        play(nxt, fade_ms=400)


SFX_DIR = os.path.join("assets", "sfx")
SFX_VOLUME = 0.8
# quieter ones (they repeat a lot)
SFX_GAIN = {"move": 0.7, "text": 0.6, "draw": 0.8}
_sounds = {}


def sfx(name, volume=1.0):
    """Play a sound effect from assets/sfx. A cursor blip cuts the previous one off so
    holding a direction never piles them up."""
    if not _ready() or _state["muted"]:
        return
    s = _sounds.get(name)
    if s is None:
        try:
            if pygame.mixer.get_num_channels() < 16:
                pygame.mixer.set_num_channels(16)
            ext = ".ogg" if name in ("trophy_shine", "area_door") else ".wav"
            s = pygame.mixer.Sound(os.path.join(SFX_DIR, name + ext))
        except Exception as e:
            print("sfx:", e)
            s = False
        _sounds[name] = s
    if not s:
        return
    if name in ("move", "text"):
        s.stop()
    s.set_volume(SFX_VOLUME * SFX_GAIN.get(name, 1.0) * volume)
    s.play()


def stop_sfx(name):
    """Stop this sound effect alone, if it has already been loaded."""
    sound = _sounds.get(name)
    if sound and pygame.mixer.get_init():
        sound.stop()


def set_volumes(music, sound):
    """From the options screen: 0..1 each; the music changes at once."""
    global VOLUME, SFX_VOLUME
    VOLUME, SFX_VOLUME = music, sound
    if _state["ok"] and pygame.mixer.get_init():
        pygame.mixer.music.set_volume(VOLUME)


def set_muted(on):
    _state["muted"] = bool(on)
    if _ready():
        if on:
            _remember()
            pygame.mixer.music.stop()
        else:
            t, _state["track"] = _state["track"], None
            play(t)


def duel_track(name, overworld_context=None):
    """The theme of a duel, from the opponent's name and where it happens."""
    import tcg_decks
    cls = flags = None
    if overworld_context is not None:
        cls = overworld_context.map_holder.current_map.__class__.__name__
        flags = overworld_context.player_data.event_flags
    if name == "Malinda":       # three duels, three themes
        if cls in ("PokemonDomeEntrance", "PokemonDomeInterior"):
            return "malinda_dome"
        if cls == "FfThroneRoom" and flags and flags.get("credits_done"):
            return "malinda_teacher"
        return "ff_leader"
    if name in DUEL_TRACKS:
        return DUEL_TRACKS[name]
    if cls == "FfMirrorRoom":
        return "mirror_duel"
    if name in tcg_decks.FF_TABLE_TWO:
        return "ff_singers"     # the four singers in the FF lounge
    members, leader = tcg_decks.NEO_CLUBS["Colorless"]
    if name == leader:
        return "retro_master"   # the Colorless Club sounds like an old handheld game
    if name in members:
        return "retro_duel"
    if flags and flags.get("credits_done") and name in tcg_decks.BOSSES:
        return "postgame_tournament"
    if name in tcg_decks.NEO_GRANDMASTERS:
        return "grandmaster_neo"
    if name in tcg_decks.GRAND_MASTERS:
        return "grandmaster_tcg"
    if name in tcg_decks.NEO_MASTERS:
        return "master_neo"
    if name in tcg_decks.BOSSES:
        return "master"
    neo = any(name in m for m, _l in tcg_decks.NEO_CLUBS.values()) or name in tcg_decks.FF_BASE
    if not neo and cls:
        neo = cls.startswith("Neo") or cls in ("AirportNeo", "GullPier", "OldTemple", "TradingPost",
                                               "WanderingImakooky", "LakesideHall", "FfBaseOutside",
                                               "FfLounge", "FfMirrorRoom", "FfThroneRoom")
    return "duel_neo" if neo else "duel"


def wanted_track(phase_handler, overworld_context, duel_context=None):
    phase = phase_handler.game_phase
    if phase == "credits":
        import credits
        return credits.MUSIC
    if phase == "title":
        return "title"
    if phase in ("start_menu", "new_game", "load_slot"):
        return "menu"
    if phase == "paddlewar":
        return "minigame"
    if phase == "duel":
        return duel_track((phase_handler.duel or {}).get("opponent_name"), overworld_context)
    if phase != "overworld" or overworld_context is None:
        return None
    pd = overworld_context.player_data
    import cutscenes
    if cutscenes.MUSIC:            # the opening's own music (Malinda); the flag is set as the opening starts
        return cutscenes.MUSIC
    if not pd.event_flags.get("opening_cutscene"):
        return "opening"
    import neo_clubs
    if neo_clubs.DANCE_TRACK:
        return neo_clubs.DANCE_TRACK
    import dome_midpoint
    if dome_midpoint.MUSIC:
        return dome_midpoint.MUSIC
    cls = overworld_context.map_holder.current_map.__class__.__name__
    import ending
    over = ending.track(cls)
    if over is not None:
        return over or None             # the ending's silences and its scene themes
    if cls == "FfThroneRoom" and pd.event_flags.get("credits_done"):
        return "malinda_school"         # Malinda's school is a friendly place now
    # (island clubs used to play the FF march until their master was beaten: every club sounded the
    # same, so each now plays its own theme from the start)
    return MAP_TRACKS.get(cls, "island")


def update(phase_handler, overworld_context=None, duel_context=None):
    if not _ready() or _state["muted"]:
        return
    phase = phase_handler.game_phase
    want = wanted_track(phase_handler, overworld_context)
    current_map_theme = None
    restart_map = False
    if phase == "overworld" and overworld_context is not None:
        room = type(overworld_context.map_holder.current_map).__name__
        normal = MAP_TRACKS.get(room, "island")
        current_map_theme = (room, normal)
        previous = _state["map_theme"]
        if previous is not None and previous[0] != room and want == normal and want:
            # Keep e.g. the lab's side rooms seamless, but play the house
            # and the outdoors from the top each time the door is crossed.
            restart_map = previous[1] != normal or "House" in room or "House" in previous[0]
    elif phase in ("title", "start_menu", "new_game", "load_slot"):
        _state["map_theme"] = None
    # a jingle that has finished hands back to the music
    if _state["jingle"] is not None:
        if _state["jingle"] in DUEL_END_JINGLES and phase_handler.game_phase != "duel":
            pygame.mixer.music.fadeout(250)     # the duel is over and left: its fanfare goes with it
            _state["jingle"] = None
            _state["after"] = None
            _state["track"] = None
        elif pygame.mixer.music.get_busy():
            return
        _state["jingle"] = None
        nxt, _state["after"] = _state["after"], None
        _state["track"] = None
        if nxt and not restart_map:
            play(nxt, fade_ms=200)
    if current_map_theme is not None:
        _state["map_theme"] = current_map_theme
    # the duel: a call to arms first, a fanfare (or not) at the end
    if phase_handler.game_phase == "duel" and duel_context is not None:
        d = duel_context
        game = getattr(d, "game", None)
        if game is not None and _state["duel_seen"] is not game:
            _state["duel_seen"] = game
            _state["result_played"] = False
            jingle("duel_start", then=want)
            return
        if d.mode == "result":
            if not _state["result_played"]:
                _state["result_played"] = True
                jingle("victory" if d.result == "win" else "defeat", then="")
            return
    if restart_map:
        play(want, restart=True)
    elif want != _state["track"] or (want and not pygame.mixer.music.get_busy()):
        play(want)
