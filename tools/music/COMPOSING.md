# Composing music for Pokemon TCG GB3

Instructions for any agent (Codex, Dot, Claude...) writing or changing music for this game.
The owner LOVES the current soundtrack: new pieces must sound like they belong to it.

## Hard rules

1. **Everything original.** Never copy, transcribe or "recreate" a melody, bass line or chord
   progression from any existing game, show or song (not the official TCG games either).
   Ripped official audio may be *measured* for inspiration (tempo, length, mood), never shipped
   or transcribed.
2. **Game Boy sound only.** Four channels: 2 pulse, 1 wave (bass), 1 noise (drums). No samples,
   no extra instruments. The synth is `tools/music/gbsynth.py`; do not add new sound sources.
3. **Natural loops.** Intro plays once, then the body loops seamlessly forever. A loop must
   never audibly restart; the last bar must lead back into the first. Check the seam.
4. **Back up before replacing.** Copy the old `.ogg` (and its `_intro.ogg`) to
   `tools/music_old_backup/<name>_<date>/` and keep the old score in `RETIRED` in `songs.py`.
5. **The owner approves.** Render, send the `.ogg` to listen, change what they ask. Do not
   build an APK until they say they like it.

## Where things are

| File | What it does |
| --- | --- |
| `tools/music/songs.py` | Every score, as Python data (`SONGS["name"] = dict(...)`). Write here. |
| `tools/music/gbsynth.py` | The Game Boy synth: pulse, wave tables, noise drums, envelopes. |
| `tools/music/build_music.py` | Renders scores to `game/assets/music/<name>.ogg` (+ `_intro.ogg`) and `lengths.json`. |
| `tools/music/build_soundtrack.py` | The "Pulse & Quest Music Pack" album (generic track titles, `FOLDERS`). |
| `game/audio.py` | Plays the music: intro once, then the loop; resumes map music where it was. |

## The score format

```python
SONGS["my_song"] = dict(
    bpm=150, key=("C#", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.09, floor=8),   # pulse 1: duty 0.125/0.25/0.5, volume 0-15
    bass=dict(table="tri"),                           # wave channel table: "tri" (soft) or "saw" (bright)
    fill="s . s s t . t t",                           # drum fill at the end of each section
    form=["intro", "A", "A2", "B", "C"],             # play order; sections with intro=True play once
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["C#m"],
            lead=[". . . . G#4 C#5 E5 G#5 . . . . . . . ."],
            p2="arp", bass="octave", drums="k . h . s . h . k . h . s . h h"),
        A=dict(
            chords=["C#m", "A", "B", "G#7"],          # one chord per bar; "Am|B7" = half a bar each
            lead=["...16 steps...", "...", "...", "..."],   # one string per bar
            p2="echo", bass="drive", drums="k . h . s . h . k . h k s . h ."),
    ),
)
```

- **A bar is 16 steps** (sixteenth notes). Each step is separated by a space.
  `C#5` starts a note, `-` holds the previous note, `.` is a rest. Every bar needs exactly 16.
- **Chords** drive the bass, arpeggios and harmony, so you only hand-write the melody
  (and optionally a counter-line).
- **Channel 2 (`p2`)** changes job per section:
  `echo` (melody repeated a bit later, quieter), `harm` (harmony from the chord),
  `arp` (broken chords in sixteenths), `chip` (fast frame arpeggios), `counter`
  (hand-written line in `p2_bars`, same 16-step format).
- **Bass (`bass`)** patterns: `octave`, `drive`, `gallop`, `walk`, `syncop`.
- **Drums** (16 steps): `k` kick, `K` heavy kick, `s` snare, `S` big snare/clap,
  `h` closed hat, `o` open hat, `m` metallic tick, `t` tom, `.` nothing.
- **Jingles** (victory, medal...) use `loop=False`.

Read two or three existing songs in `songs.py` before writing (for example `title`, `duel`,
`duel_neo`, `master_neo`): copy their *structure*, not their notes.

## Style that works for this game

- Strong, singable lead in pulse 1 at duty 0.5 or 0.25; short phrases that answer each other.
- Sections of 4 or 8 bars. Typical form: `intro, A, A2, B, C, A3` (A2/A3 = A varied).
- Battles: 150-175 BPM, minor keys, driving bass (`drive`/`gallop`), busy hats.
- Towns and clubs: 100-140 BPM, major or modal, `walk`/`octave` bass, lighter drums.
- Bosses: faster, `saw` bass, `chip`/`counter` on channel 2, a B section that lifts.
- Keep the lead between about C4 and C7; `build_music.py --check` reports the range.

## Workflow

```
python tools/music/build_music.py --check my_song    # 16 steps per bar, range, passing notes
python tools/music/build_music.py my_song             # renders game/assets/music/my_song.ogg
```

1. Write the score in `songs.py`.
2. `--check` must show no `steps` problems.
3. Render and listen. Measure the loop seam (last samples of the loop vs. the first):
   the jump should be similar to the approved songs (about 0.10-0.13).
4. Send the `.ogg` to the owner. Iterate.
5. When approved: to use it in a place, find where the track name is played
   (`grep -rn "\"my_song\"" game/`) or add it there. For the album, add it to `FOLDERS`
   in `build_soundtrack.py` with a **generic** title (no game, character or place names,
   no trademarks) and rerun that script.
