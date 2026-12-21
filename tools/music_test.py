"""Checks that the right music plays where it should, without a window or speakers:
maps -> track, a duel -> call jingle then duel/master music, result -> fanfare, then back.

    python tools/music_test.py
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((640, 576))

import audio  # noqa: E402
import mapinfo  # noqa: E402

fails = 0


def expect(what, got, want):
    global fails
    ok = got == want
    fails += not ok
    print("%-34s %-12s %s" % (what, got, "ok" if ok else "WANTED %s" % want))


class Map:
    def __init__(self, cls):
        self.current_map = cls.__new__(cls)


class PD:
    def __init__(self):
        self.event_flags = {"opening_cutscene": True}


class OW:
    def __init__(self, cls):
        self.player_data = PD()
        self.map_holder = Map(cls)


class PH:
    def __init__(self):
        self.game_phase = "overworld"
        self.duel = {}


class Duel:
    def __init__(self):
        self.game = None
        self.mode = "setup"
        self.result = None


def tick(ph, ow, d, n=3):
    for _ in range(n):
        audio.update(ph, ow, d)
        time.sleep(0.01)


needed = {"title", "island", "lab", "club_fighting", "duel", "grandmaster_tcg", "duel_start", "victory", "defeat", "medal", "booster"}
expect("all tracks on disk", needed <= {f[:-4] for f in os.listdir(audio.MUSIC_DIR)}, True)
for retired in ("club", "master", "master_intro"):
    expect("retired music absent: " + retired, os.path.exists(audio._path(retired)), False)
for club_room, club_name in audio.ISLAND_CLUBS.items():
    theme = "club_" + club_name.lower()
    expect(club_room + " track", audio.MAP_TRACKS.get(club_room), theme)
    expect(club_room + " loop exists", os.path.isfile(audio._path(theme)), True)

ph, d = PH(), Duel()
ow = OW(mapinfo.MasonCenter)
ow.player_data.event_flags["opening_cutscene"] = False
tick(ph, ow, d)
expect("opening", audio._state["track"], "opening")
ow.player_data.event_flags["opening_cutscene"] = True
for cls, want in ((mapinfo.MasonCenter, "lab"), (mapinfo.TcgIsland, "island"), (mapinfo.FireClub, "club_fire"),
                  (mapinfo.AirportTcg, "airport")):
    ow = OW(cls)
    tick(ph, ow, d)
    expect(cls.__name__, audio._state["track"], want)
    expect("  busy", pygame.mixer.music.get_busy(), True)

for opp, want in (("Rory", "duel"), ("Blaise", "grandmaster_tcg")):
    ph.game_phase = "duel"
    ph.duel = {"opponent_name": opp}
    d = Duel()
    d.game = object()
    tick(ph, ow, d, 1)
    expect("duel vs %s: call" % opp, audio._state["jingle"], "duel_start")
    expect("  then", audio._state["after"], want)
    pygame.mixer.music.stop()          # pretend the jingle ended
    tick(ph, ow, d)
    expect("  music", audio._state["track"], want)
    d.mode, d.result = "result", "win"
    tick(ph, ow, d, 1)
    expect("  result", audio._state["jingle"], "victory")
    pygame.mixer.music.stop()
    tick(ph, ow, d)
    expect("  after the fanfare", pygame.mixer.music.get_busy(), False)
    ph.game_phase = "overworld"
    tick(ph, ow, d)
    expect("  back on the map", audio._state["track"], "airport")

audio.jingle("medal")
expect("medal jingle", audio._state["jingle"], "medal")
pygame.mixer.music.stop()
tick(ph, ow, d)
expect("  music back", audio._state["track"], "airport")
# the opening plays once and the loop is queued behind it
audio.play(None)
ph.game_phase = "title"
tick(ph, ow, d)
expect("title starts with its opening", audio._state["offset"] < 0, True)
ph.game_phase = "overworld"
# map music carries on after a duel instead of starting over
audio._state["pos"].clear()
ow = OW(mapinfo.TcgIsland)
tick(ph, ow, d)
time.sleep(1.5)
ph.game_phase = "duel"
ph.duel = {"opponent_name": "Rory"}
d = Duel()
d.game = object()
tick(ph, ow, d, 1)
kept = audio._state["pos"].get("island")
expect("island position kept", kept is not None and 1.3 < kept < 2.5, True)
pygame.mixer.music.stop()
tick(ph, ow, d)
d.mode, d.result = "result", "lose"
tick(ph, ow, d, 1)
pygame.mixer.music.stop()
tick(ph, ow, d)
ph.game_phase = "overworld"
tick(ph, ow, d)
expect("island resumes where it was", round(audio._state["offset"], 1) == round(kept, 1), True)


# ---- the new soundtrack (2026-12-15): every listed track is on disk, and who gets what
import json, tcg_decks, neo_places, ff_base, credits
L = json.load(open(os.path.join(audio.MUSIC_DIR, "lengths.json")))
missing = [n for n, e in L.items() if not os.path.exists(audio._path(n)) or
           (e.get("intro") and not os.path.exists(audio._path(n + "_intro")))]
expect("every track in lengths.json is on disk", missing, [])
used = set(v for v in audio.MAP_TRACKS.values() if v) | set(audio.DUEL_TRACKS.values())
expect("every map/duel track exists", sorted(used - set(L)), [])
class FakeOW:
    def __init__(self, cls, **flags):
        self.map_holder = type("M", (), {"current_map": cls.__new__(cls)})()
        self.player_data = type("P", (), {"event_flags": dict(opening_cutscene=True, **flags)})()
for opp, cls, flags, want in (
        ("Rory", mapinfo.FireClub, {}, "duel"), ("Blaise", mapinfo.FireClub, {}, "grandmaster_tcg"),
        ("Valeria", mapinfo.ChallengeHall, {}, "cup_vega"), ("Scarlet", mapinfo.PokemonDomeInterior, {}, "grandmaster_tcg"),
        ("Celeste", mapinfo.PokemonDomeInterior, {}, "champion_celeste"),
        ("Malinda", mapinfo.PokemonDomeInterior, {}, "malinda_dome"),
        ("Malinda", ff_base.FfThroneRoom, {}, "ff_leader"),
        ("Malinda (Teacher)", ff_base.FfThroneRoom, {"credits_done": True}, "malinda_teacher"),
        ("Tad", mapinfo.NeoBugClub, {}, "duel_neo"), ("Stella", mapinfo.NeoBugClub, {}, "master_neo"),
        ("Midnight", mapinfo.NeoDarkClub, {}, "master_midnight"), ("Jowey", mapinfo.NeoColorlessClub, {}, "retro_duel"),
        ("Garry", mapinfo.NeoColorlessClub, {}, "retro_master"), ("Krona", neo_places.NeoStadium, {}, "grandmaster_neo"),
        ("Sarah", ff_base.FfLounge, {}, "ff_singers"), ("FF Fire", ff_base.FfLounge, {}, "duel_neo"),
        ("Fisher Ned", neo_places.GullPier, {}, "duel_neo"), ("Imakooky?", neo_places.WanderingImakooky, {}, "dance"),
        ("M̷áson", ff_base.FfThroneRoom, {}, "mason_duel"), ("Pink Trooper", mapinfo.TcgIsland, {}, "god_imakooky"),
        ("Red Trooper", mapinfo.TcgIsland, {}, "rangers"),
        ("Blaise", mapinfo.FireClub, {"credits_done": True}, "postgame_tournament")):
    expect("duel %s in %s" % (opp, cls.__name__), audio.duel_track(opp, FakeOW(cls, **flags)), want)
for cls, want in ((mapinfo.NeoContinent, "neo_continent"), (neo_places.GullPier, "gull_pier"),
                  (neo_places.OldTemple, "old_temple"), (neo_places.NeoStadium, "neo_stadium"),
                  (mapinfo.NeoIceClub, "club_ice"), (mapinfo.WaterClub, "club_water"), (mapinfo.WaterClubLounge, "club_water"), (mapinfo.FireClubLobby, "club_fire"), (ff_base.FfLounge, "ff_lounge"),
                  (ff_base.FfThroneRoom, "malinda_throne"), (mapinfo.IshiharasHouse, "ishihara")):
    expect("map %s" % cls.__name__, audio.MAP_TRACKS.get(cls.__name__), want)
# each TCG Island club plays its own theme, before and after its master is beaten (user, 2026-12-15)
ph.game_phase = "overworld"
for beaten, flags, want in (({}, {}, "club_fire"), ({"Blaise": 1}, {}, "club_fire"), ({}, {"midpoint": True}, "club_fire")):
    o = FakeOW(mapinfo.FireClub, **flags)
    o.player_data.beaten = beaten
    expect("Fire Club, beaten %s %s" % (list(beaten), list(flags)), audio.wanted_track(ph, o), want)
o = FakeOW(mapinfo.NeoBugClub)
o.player_data.beaten = {}
expect("Neo clubs never get the FF march", audio.wanted_track(ph, o), "club_bug")
ph.game_phase = "credits"
credits.MUSIC = "ff_singers"
expect("credits karaoke picture", audio.wanted_track(ph, None), "ff_singers")
credits.MUSIC = "credits"
for ph_name, want in (("start_menu", "menu"), ("paddlewar", "minigame"), ("title", "title")):
    ph.game_phase = ph_name
    expect("phase " + ph_name, audio.wanted_track(ph, None), want)
print("FAILS:", fails)
