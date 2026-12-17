"""Build the soundtrack release for itch.io: release/soundtrack/

    python tools/music/build_soundtrack.py           # everything
    python tools/music/build_soundtrack.py --cover   # only the cover
    python tools/music/build_soundtrack.py --text    # only the texts and zips (audio already built)

Every track the game plays (game/assets/music) as a listening version: the intro once, the loop
twice and an 8-second fade into a third pass. Jingles play once. OGG Vorbis (q10), MP3 320 kbps CBR and FLAC 16-bit,
tagged, with the cover embedded, a tracklist, a readme, and one zip per format.
Needs soundfile (libsndfile >= 1.1 for MP3), numpy, Pillow and mutagen. No ffmpeg.
"""
import io
import json
import os
import shutil
import sys
import zipfile

import numpy as np
import soundfile as sf
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MUSIC = os.path.join(ROOT, "game", "assets", "music")
OUT = os.path.join(ROOT, "release", "soundtrack")

ALBUM = "Pulse & Quest Music Pack"
ARTIST = "JayElDragon"
YEAR = "2026"
GENRE = "Soundtrack"
FADE = 8.0          # seconds of fade at the end of a looping track
JINGLE_MAX = 12.0   # loops shorter than this are jingles: played once

# Folders inside the zip, by use, each with (file in game/assets/music, title). Generic titles any
# game developer can use: nothing named after this game's characters or places.
# Tracks are numbered 01-77 across the whole album. No trademarked names.
FOLDERS = [
    ("01 - Title & Menus", [
        ("opening", "Prologue"),
        ("title", "Title Screen"),
        ("menu", "Main Menu"),
    ]),
    ("02 - Story & Cutscenes", [
        ("malinda_theme", "Villainess Theme"),
        ("rolando", "Cocky Rival March"),
        ("mason_reveal", "Shocking Reveal"),
        ("credits", "Ending Credits"),
        ("jay_goodbye", "Farewell"),
        ("minigame", "Minigame"),
    ]),
    ("03 - Towns & Overworld", [
        ("island", "Tropical Island"),
        ("lab", "Laboratory"),
        ("ishihara", "Cozy House"),
        ("challenge_hall", "Tournament Hall"),
        ("dome", "Grand Arena"),
        ("airport", "Airport"),
        ("plane_day", "In Flight"),
        ("neo_continent", "New Continent"),
        ("neo_stadium", "Stadium"),
        ("gull_pier", "Seaside Pier"),
        ("old_temple", "Jungle Temple"),
        ("trading_post", "Market Town"),
        ("desert", "Desert Wanderer"),
        ("malinda_school", "Schoolhouse"),
    ]),
    ("04 - Themed Areas", [
        ("club", "Lobby A"),
        ("neo_club", "Lobby B"),
        ("club_fighting", "Dojo"),
        ("club_rock", "Rocky Quarry"),
        ("club_water", "Ocean Waves"),
        ("club_lightning", "Electric Zone"),
        ("club_grass", "Garden Stroll"),
        ("club_science", "Science Facility"),
        ("club_fire", "Hot Zone"),
        ("club_psychic", "Mystic Chamber"),
        ("club_flying", "Sky Zone"),
        ("club_bug", "Buzzing Woods"),
        ("club_colorless", "Retro Handheld"),
        ("club_ghost", "Haunted Hall"),
        ("club_metal", "Factory"),
        ("club_ice", "Ice Cavern"),
        ("club_dark", "Shadow Club"),
        ("dance_dark", "Disco Night"),
        ("club_ground", "Tribal Earth"),
    ]),
    ("05 - Castles & Villain Lairs", [
        ("ff_invasion", "Enemy Invasion"),
        ("ff_base", "Villain Base"),
        ("ff_lounge", "Villains' Lounge"),
        ("mirror_room", "Hall of Mirrors"),
        ("malinda_throne", "Throne Room"),
    ]),
    ("06 - Battles", [
        ("duel", "Battle 1"),
        ("duel_neo", "Battle 2"),
        ("retro_duel", "Retro Battle"),
        ("cup_vega", "Tournament Battle"),
        ("ff_singers", "Showtime Battle"),
        ("dance", "Silly Disco Battle"),
        ("rangers", "Team Battle"),
        ("mirror_duel", "Mirror Battle"),
        ("master", "Boss Battle 1"),
        ("master_neo", "Boss Battle 2"),
        ("retro_master", "Retro Boss Battle"),
        ("master_midnight", "Midnight Boss Battle"),
        ("malinda_dome", "Villain Battle 1"),
        ("malinda_teacher", "Villain Battle 2"),
        ("grandmaster_tcg", "Elite Battle 1"),
        ("grandmaster_neo", "Elite Battle 2"),
        ("champion_celeste", "Champion Battle"),
        ("ff_leader", "Final Boss Battle"),
        ("mason_duel", "Glitch Boss Battle"),
        ("god_imakooky", "Secret Boss Battle"),
        ("postgame_tournament", "Rematch Battle"),
    ]),
    ("07 - Jingles", [
        ("duel_start", "Battle Start"),
        ("victory", "Victory Fanfare"),
        ("defeat", "Defeat"),
        ("medal", "Medal Get"),
        ("booster", "Item Get"),
        ("ex_obtained", "Rare Item Get"),
        ("champion_win", "Championship Fanfare"),
        ("story_clear", "Quest Complete"),
        ("bash_sting", "Comedy Sting"),
    ]),
]
TRACKS = [(name, title) for _f, tracks in FOLDERS for name, title in tracks]
FOLDER_OF = {name: folder for folder, tracks in FOLDERS for name, _t in tracks}
# How each track was made (the license lists them). All of them with AI tools, under the artist's
# direction, selection and mixing: Claude wrote the scores in tools/music (drafts.py, songs.py);
# the rest came from the ChatGPT pack (PENDIENTES.md, 2026-12-15).
CLAUDE_TRACKS = {"victory", "defeat", "medal", "booster", "duel_start", "rangers", "postgame_tournament",
                 "old_temple", "malinda_school", "airport", "ishihara", "island", "retro_duel", "minigame",
                 "bash_sting",                                   # drafts.py (CLAUDE set in master_mix.py)
                 "title", "menu", "duel", "lab"} | {
                 "club_" + k for k in ("fighting", "rock", "water", "lightning", "grass", "science", "fire",
                                       "psychic", "flying", "bug", "colorless", "ghost", "metal", "ice",
                                       "dark", "ground")}       # songs.py

FORMATS = {"OGG": ".ogg", "MP3 320": ".mp3", "FLAC": ".flac"}


def safe(name):
    return "".join(c for c in name if c not in '<>:"/\\|?*').strip()


# ------------------------------------------------------------------ audio
def listening_version(name, info):
    loop, sr = sf.read(os.path.join(MUSIC, name + ".ogg"), dtype="float64", always_2d=True)
    intro_path = os.path.join(MUSIC, name + "_intro.ogg")
    intro = sf.read(intro_path, dtype="float64", always_2d=True)[0] if os.path.exists(intro_path) else loop[:0]
    if not info.get("loop") or info["length"] < JINGLE_MAX:
        return np.concatenate([intro, loop]), sr
    n_fade = int(FADE * sr)
    tail = np.concatenate([loop] * (1 + n_fade // len(loop) + 1))[:n_fade]
    tail = tail * np.cos(np.linspace(0, np.pi / 2, n_fade))[:, None] ** 2
    return np.concatenate([intro, loop, loop, tail]), sr


def tag_mp3(path, num, total, title, cover_jpg):
    from mutagen.id3 import APIC, ID3, TALB, TCON, TDRC, TIT2, TPE1, TPE2, TRCK
    tags = ID3()
    tags.add(TIT2(encoding=3, text=title))
    tags.add(TPE1(encoding=3, text=ARTIST))
    tags.add(TPE2(encoding=3, text=ARTIST))
    tags.add(TALB(encoding=3, text=ALBUM))
    tags.add(TRCK(encoding=3, text="%d/%d" % (num, total)))
    tags.add(TDRC(encoding=3, text=YEAR))
    tags.add(TCON(encoding=3, text=GENRE))
    tags.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="Cover", data=cover_jpg))
    tags.save(path, v2_version=3)


def tag_flac(path, num, total, title, cover_jpg):
    from mutagen.flac import FLAC, Picture
    f = FLAC(path)
    f.delete()
    f.update({"TITLE": title, "ARTIST": ARTIST, "ALBUMARTIST": ARTIST, "ALBUM": ALBUM,
              "TRACKNUMBER": str(num), "TRACKTOTAL": str(total), "DATE": YEAR, "GENRE": GENRE})
    pic = Picture()
    pic.type, pic.mime, pic.desc, pic.data = 3, "image/jpeg", "Cover", cover_jpg
    pic.width = pic.height = 1000
    pic.depth = 24
    f.clear_pictures()
    f.add_picture(pic)
    f.save()


def tag_ogg(path, num, total, title, cover_jpg):
    import base64
    from mutagen.flac import Picture
    from mutagen.oggvorbis import OggVorbis
    f = OggVorbis(path)
    f.update({"TITLE": title, "ARTIST": ARTIST, "ALBUMARTIST": ARTIST, "ALBUM": ALBUM,
              "TRACKNUMBER": str(num), "TRACKTOTAL": str(total), "DATE": YEAR, "GENRE": GENRE})
    pic = Picture()
    pic.type, pic.mime, pic.desc, pic.data = 3, "image/jpeg", "Cover", cover_jpg
    pic.width = pic.height = 1000
    pic.depth = 24
    f["METADATA_BLOCK_PICTURE"] = [base64.b64encode(pic.write()).decode("ascii")]
    f.save()


def fmt_time(s):
    s = int(round(s))
    return "%d:%02d" % (s // 60, s % 60)


# ------------------------------------------------------------------ cover
FONT = {  # 5x7 pixel font, drawn for this cover
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    " ": ["00000"] * 7,
}

NAVY, PURPLE, VIOLET, LAVENDER, CREAM, RED = ((20, 16, 51), (60, 38, 104), (128, 92, 190),
                                              (210, 198, 238), (254, 245, 225), (255, 13, 0))


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(px, s, x, y, scale, color, shadow=None):
    for i, ch in enumerate(s):
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            X, Y = x + i * 6 * scale + c * scale + dx, y + r * scale + dy
                            if shadow:
                                px[X + 1, Y + 1] = shadow
    for i, ch in enumerate(s):
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            px[x + i * 6 * scale + c * scale + dx, y + r * scale + dy] = color


def make_cover():
    W = 160
    im = Image.new("RGB", (W, W), NAVY)
    px = im.load()
    rng = np.random.default_rng(3)
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    for y in range(W):                     # a dithered glow rising from the bottom
        t = max(0.0, (y - 70) / 90)
        for x in range(W):
            if t * 16 > bayer[y % 4][x % 4] + 2:
                px[x, y] = PURPLE
    for _ in range(40):                    # stars
        x, y = rng.integers(2, W - 2, 2)
        if 3 < y < 66 and 4 < x < 154:     # keep the title clear
            continue
        px[int(x), int(y)] = LAVENDER if rng.random() < 0.7 else CREAM
    for x, y in [(14, 60), (153, 24), (146, 60)]:   # sparkles
        for d in (-2, -1, 1, 2):
            px[x + d, y] = LAVENDER
            px[x, y + d] = LAVENDER
        px[x, y] = CREAM

    for line, y in (("PULSE &", 6), ("QUEST", 31)):
        draw_text(px, line, (W - text_width(line, 3)) // 2, y, 3, CREAM, shadow=VIOLET)
    draw_text(px, "MUSIC PACK", (W - text_width("MUSIC PACK", 1)) // 2, 56, 1, LAVENDER)

    # the scope: the four Game Boy channels
    x0, x1, y0, y1 = 10, 150, 68, 120
    for x in range(x0, x1 + 1):
        px[x, y0] = px[x, y1] = VIOLET
    for y in range(y0, y1 + 1):
        px[x0, y] = px[x1, y] = VIOLET
    for x in range(x0 + 1, x1):
        for y in range(y0 + 1, y1):
            px[x, y] = NAVY
    lanes = [y0 + 7, y0 + 20, y0 + 33, y0 + 45]
    prev = None
    for x in range(x0 + 3, x1 - 2):        # pulse 1: square wave, 50% duty
        y = lanes[0] - 3 if (x // 8) % 2 else lanes[0] + 3
        if prev is not None and prev != y:
            for yy in range(min(prev, y), max(prev, y) + 1):
                px[x, yy] = CREAM
        px[x, y] = CREAM
        prev = y
    prev = None
    for x in range(x0 + 3, x1 - 2):        # pulse 2: 25% duty
        y = lanes[1] - 3 if (x % 16) < 4 else lanes[1] + 3
        if prev is not None and prev != y:
            for yy in range(min(prev, y), max(prev, y) + 1):
                px[x, yy] = RED
        px[x, y] = RED
        prev = y
    for x in range(x0 + 3, x1 - 2):        # wave: a stepped triangle
        p = (x % 24) / 24
        tri = 1 - 4 * abs(p - 0.5)
        px[x, lanes[2] - int(round(tri * 4))] = LAVENDER
    for x in range(x0 + 3, x1 - 2, 2):     # noise
        h = int(rng.integers(-4, 5)) if (x // 12) % 2 == 0 else int(rng.integers(-1, 2))
        for yy in range(min(0, h), max(0, h) + 1):
            px[x, lanes[3] + yy] = VIOLET

    logo = Image.open(os.path.join(ROOT, "game", "assets", "maps", "FF logo.png")).convert("RGB")
    im.paste(logo, (10, 125))              # the Forbidden Faction's emblem, the game's own art
    draw_text(px, "JAYELDRAGON", 48, 131, 1, CREAM)
    draw_text(px, "SOUNDTRACK", 48, 143, 1, LAVENDER)
    big = im.resize((W * 9, W * 9), Image.NEAREST)        # 1440 x 1440
    return big


# ------------------------------------------------------------------ main
README = """{album}
by {artist} ({year})

{n} tracks of retro handheld-style chiptune (two pulse channels, a wave channel and noise)
for RPGs and adventure games: title and menus, cutscenes, towns, themed areas, villain lairs,
battles and jingles. Each looping track plays its loop twice and fades out; the short jingles
play once.

Format: {fmt}. Cover art (cover.png) and the full tracklist (tracklist.txt) included.
You may use it in your own games and videos: read LICENSE.txt for the details.

FOLDERS
-------
{folders}
"""

LICENSE = """{album} - License
by {artist}, {year}

Copyright (c) {year} {artist}. All rights reserved.
Buying this pack gives the buyer (a person or a studio) a license to use the music as
described below. It does not transfer the copyright.

WHAT YOU MAY DO (once you have bought the pack)
- Use the music in your own games and apps, free or commercial, on any platform, with no
  royalties and no limit on copies sold.
- Use it in trailers, videos, streams and podcasts, including your own monetized ones.
- Loop, cut, fade, edit and remix it to fit your project.
- Credit is appreciated but not required:
      Music: {artist} - {album}

WHAT YOU MAY NOT DO
- Share, re-upload, sell, give away or redistribute the files themselves, alone or inside
  other music, sound or asset packs, even if you edit them.
- Ship the files in a form that lets players take them out as a music pack (a game's own
  data files are fine; a separate "soundtrack" download of this music is not).
- Register the music, or works that use it, with Content ID or any similar system.
- Claim the music as your own composition.

HOW THE MUSIC WAS MADE
All {n} tracks were made with AI tools, under {artist}'s direction, selection and mixing.

Made with Claude (Anthropic), {n_claude} tracks:
{claude}

Made with ChatGPT (OpenAI), {n_gpt} tracks:
{gpt}

None of the tracks are arrangements or covers of music from any other game.

The files are provided as they are, without warranty of any kind.
Questions or licensing requests: contact {artist} through the itch.io page.
"""

FORMAT_NAMES = {"OGG": "OGG Vorbis (highest quality)", "MP3 320": "MP3 320 kbps",
                "FLAC": "FLAC 16-bit / 44.1 kHz (lossless)"}


def license_body(numbers):
    titles = dict(TRACKS)

    def listing(names):
        return "\n".join("  %02d. %s" % (numbers[n], titles[n]) for n in sorted(names, key=numbers.get))
    claude = [n for n, _t in TRACKS if n in CLAUDE_TRACKS]
    gpt = [n for n, _t in TRACKS if n not in CLAUDE_TRACKS]
    return LICENSE.format(album=ALBUM, artist=ARTIST, year=YEAR, n=len(TRACKS), n_claude=len(claude),
                          claude=listing(claude), n_gpt=len(gpt), gpt=listing(gpt))


def write_texts_and_zips(tracklist, license_text, cover):
    """README, LICENSE, tracklist and cover into each format's folder, then one zip per format."""
    folders = "\n".join("%-30s %2d tracks" % (f + "/", len(t)) for f, t in FOLDERS)
    for f in FORMATS:
        d = os.path.join(OUT, ALBUM + " (" + f + ")")
        readme = README.format(album=ALBUM, artist=ARTIST, year=YEAR, n=len(TRACKS), fmt=FORMAT_NAMES[f],
                               folders=folders)
        for fname, body in (("tracklist.txt", tracklist), ("README.txt", readme), ("LICENSE.txt", license_text)):
            with open(os.path.join(d, fname), "w", encoding="utf8", newline="\r\n") as fo:
                fo.write(body)
        cover.save(os.path.join(d, "cover.png"))
        z = os.path.join(OUT, "%s (%s).zip" % (ALBUM, f))
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for here, _subdirs, files in sorted(os.walk(d)):
                for fn in sorted(files):
                    full = os.path.join(here, fn)
                    zf.write(full, os.path.join(os.path.basename(d), os.path.relpath(full, d)))
        print("zip", z, "%.1f MB" % (os.path.getsize(z) / 1e6))
    for fname, body in (("tracklist.txt", tracklist), ("LICENSE.txt", license_text)):
        with open(os.path.join(OUT, fname), "w", encoding="utf8", newline="\r\n") as fo:
            fo.write(body)


def main():
    cover = make_cover()
    os.makedirs(OUT, exist_ok=True)
    cover.save(os.path.join(OUT, "cover.png"))
    if "--cover" in sys.argv:
        return
    if "--text" in sys.argv:       # only the texts and the zips, from the audio already built
        numbers = {n: i for i, (n, _t) in enumerate(TRACKS, 1)}
        with open(os.path.join(OUT, "tracklist.txt"), encoding="utf8") as fi:
            tracklist = fi.read()
        write_texts_and_zips(tracklist, license_body(numbers), cover)
        return
    buf = io.BytesIO()
    cover.resize((1000, 1000), Image.LANCZOS).save(buf, "JPEG", quality=92)
    cover_jpg = buf.getvalue()

    lengths = json.load(open(os.path.join(MUSIC, "lengths.json"), encoding="utf8"))
    missing = set(lengths) - {n for n, _ in TRACKS}
    assert not missing, "tracks the game has that the album does not: %s" % missing
    assert len(TRACKS) == len(set(n for n, _ in TRACKS)), "a track is listed twice"
    total = len(TRACKS)
    dirs = {f: os.path.join(OUT, ALBUM + " (" + f + ")") for f in FORMATS}
    for d in dirs.values():
        shutil.rmtree(d, ignore_errors=True)
        for folder, _t in FOLDERS:
            os.makedirs(os.path.join(d, folder))
    rows, total_s, numbers, last_folder = [], 0.0, {}, None
    for num, (name, title) in enumerate(TRACKS, 1):
        numbers[name] = num
        folder = FOLDER_OF[name]
        if folder != last_folder:
            rows.append(("" if last_folder is None else "\n") + folder[5:])
            last_folder = folder
        a, sr = listening_version(name, lengths[name])
        peak = np.abs(a).max()
        if peak > 0.989:
            a = a * (0.989 / peak)
        base = "%02d - %s" % (num, safe(title))
        mp3 = os.path.join(dirs["MP3 320"], folder, base + ".mp3")
        flac = os.path.join(dirs["FLAC"], folder, base + ".flac")
        ogg = os.path.join(dirs["OGG"], folder, base + ".ogg")
        with sf.SoundFile(ogg, "w", sr, a.shape[1], format="OGG", subtype="VORBIS",
                          compression_level=0.0) as fo:      # Vorbis at its highest quality
            for i in range(0, len(a), 8192):
                fo.write(a[i:i + 8192])
        sf.write(mp3, a, sr, format="MP3", subtype="MPEG_LAYER_III",
                 bitrate_mode="CONSTANT", compression_level=0.0)
        sf.write(flac, a, sr, format="FLAC", subtype="PCM_16")
        tag_mp3(mp3, num, total, title, cover_jpg)
        tag_flac(flac, num, total, title, cover_jpg)
        tag_ogg(ogg, num, total, title, cover_jpg)
        dur = len(a) / sr
        total_s += dur
        rows.append("  %02d. %-32s %6s" % (num, title, fmt_time(dur)))
        print(rows[-1])
    tracklist = "%s\n%s\n\n%s\n\nTotal: %d tracks, %s\n" % (
        ALBUM, ARTIST, "\n".join(rows), total, "%d:%02d:%02d" % (total_s // 3600, total_s % 3600 // 60,
                                                                   total_s % 60))
    write_texts_and_zips(tracklist, license_body(numbers), cover)


if __name__ == "__main__":
    main()
