"""DRAFTS for a redesign of some of the new soundtrack (2026-12-15). Nothing here is used by the game:
render them with

    python tools/music/drafts.py            # all, into tools/music_drafts/
    python tools/music/drafts.py victory    # just some

Same format and Game Boy channels as songs.py. All melodies and progressions are original.
"""
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_music as BM  # noqa: E402

R = ". . . . . . . . . . . . . . . ."
D = {}

# =============================================================================================
# JINGLES: longer than the ChatGPT ones (4-7 s), each ends on a held chord.
# =============================================================================================
# Victory: C major, 150 BPM. A bright pickup, a climbing answer, and a ringing high C.
D["victory"] = dict(
    bpm=150, key=("C", "major"), loop=False,
    lead=dict(duty=0.5, vol=13, per=0.1, floor=7), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["C", "F|G", "C"],
        lead=["C5 . E5 . G5 . C6 - - - B5 - C6 - D6 -",
              "E6 - - - D6 - C6 - D6 - - - G6 - - -",
              "C7! - - - - - - - - - - - . . . ."],
        p2="harm", bass="bounce", drums="k . h . s . h . k . h . s . s s")),
    form=["J"])

# Defeat: A minor, 84 BPM. A falling line that lifts at the end: "next time!"
D["defeat"] = dict(
    bpm=84, key=("A", "minor"), loop=False,
    lead=dict(duty=0.25, vol=11, per=0.15, floor=5), bass=dict(table="soft"), fill=None,
    sections=dict(J=dict(
        chords=["Am|G", "F|E", "Am|Fmaj7"],
        lead=["E5 - - - C5 - - - D5 - - - B4 - - -",
              "C5 - - - A4 - - - G#4 - - - B4 - - -",
              "A4 - - - - - - - C5 - - - - - - -"],
        p2="echo", bass="half", drums=R)),
    form=["J"])

# Medal: Bb major, 132 BPM. Proud and steady: a fanfare that rises in three steps.
D["medal"] = dict(
    bpm=132, key=("Bb", "major"), loop=False,
    lead=dict(duty=0.5, vol=13, per=0.12, floor=7), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["Bb", "Eb|F", "Gm|Eb", "F|Bb"],
        lead=["F5 . F5 . Bb5 - - - D6 - - - C6 - Bb5 -",
              "G5 - - - Bb5 - Eb6 - - - D6 - C6 - - -",
              "D6 - - - Bb5 - D6 - G6 - - - F6 - Eb6 -",
              "F6 - - - - - - - Bb6! - - - - - - -"],
        p2="harm", bass="march", drums="k . . . s . . . k . k . s . s s")),
    form=["J"])

# Booster: G major, 160 BPM. Sparkles climbing while the pack opens, then a "surprise" chord.
D["booster"] = dict(
    bpm=160, key=("G", "major"), loop=False,
    lead=dict(duty=0.125, vol=12, per=0.06, floor=5), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["G", "C|D", "Eb|G"],
        lead=["D5 G5 B5 D6 G5 B5 D6 G6 B5 D6 G6 B6 . . . .",
              "E6 - C6 - E6 - G6 - F#6 - D6 - F#6 - A6 -",
              "G6! - - - - - - - B6 - - - - - - -"],
        p2="arp", bass="half", drums="m . m . m . m . s . m . s . s s")),
    form=["J"])

# Duel start: D minor, 160 BPM. Two stabs, a rising run and a hit: "let's duel!"
D["duel_start"] = dict(
    bpm=160, key=("D", "minor"), loop=False,
    lead=dict(duty=0.5, vol=13, per=0.08, floor=7), bass=dict(table="saw"), fill=None,
    sections=dict(J=dict(
        chords=["Dm", "Bb|C", "D"],
        lead=["D5! . . D5! . . A5 - - - G5 - F5 - E5 -",
              "F5 - G5 - A5 - Bb5 - C6 - D6 - E6 - F6 -",
              "F#6! - - - - - - - - - - - . . . ."],
        p2="harm", bass="drive", drums="K . . K . . s . k . k . s s s s")),
    form=["J"])

# =============================================================================================
# The Troopers (Red, Blue, Yellow Trooper): G major, 176 BPM. A goofy heroic roll call: a "transformation" intro,
# a hero tune that jumps by octaves, each Ranger's little three-note call (B), a serious-sounding
# minor bridge that keeps tripping into major, then back.
# =============================================================================================
D["rangers"] = dict(
    bpm=176, key=("G", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.08, floor=7), bass=dict(table="tri"),
    fill="s s . s t t s s",
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["G", "Eb|F"],
            lead=["G4 . G5 . G4 . G5 . D5 - D5 - G5 - - -",
                  "G5 - - - Bb5 - - - A5 - - - C6 - D6 -"],
            p2="chip", chip="x . x . x . x . x . x . x . x .", bass="octave",
            drums="k . s . k . s . k k s . s s s s"),
        A=dict(
            chords=["G", "G", "C", "D", "Em", "C", "A7", "D7"],
            lead=["G5 - - - D5 - G5 - - - B5 - D6 - - -",
                  "D6 - B5 - G5 - - - G6! - - - . . . .",
                  "E6 - - - C6 - E6 - G6 - - - E6 - C6 -",
                  "D6 - - - A5 - - - F#5 - A5 - D6 - - -",
                  "B5 - - - G5 - B5 - E6 - - - D6 - B5 -",
                  "C6 - - - E6 - - - G6 - - - E6 - C6 -",
                  "C#6 - - - E6 - - - A6 - - - G6 - E6 -",
                  "F#6 - - - - - E6 - D6 - - - C6 - A5 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", bass="drive",
            drums="k . h k s . h . k . h k s . h h"),
        B=dict(
            chords=["Em", "Em", "C", "C", "Am", "Am", "D", "D7"],
            lead=["E5 . E5 . B5 - - - . . . . . . . .",
                  "E6 - - - D6 - B5 - - - . . . . . .",
                  "C5 . C5 . G5 - - - . . . . . . . .",
                  "C6 - - - B5 - G5 - - - . . . . . .",
                  "A4 . A4 . E5 - - - . . . . . . . .",
                  "A5 - - - G5 - E5 - - - . . . . . .",
                  "D5 - F#5 - A5 - D6 - F#6 - - - A6 - - -",
                  "F#6 - E6 - D6 - C6 - A5 - - - . . . ."],
            p2="counter",
            p2_bars=["G4 - - - . . . . E5 . E5 . G5 . B4 .",
                     "B4 - - - . . . . G5 . G5 . B5 . E5 .",
                     "E4 - - - . . . . C5 . C5 . E5 . G4 .",
                     "G4 - - - . . . . E5 . E5 . G5 . C5 .",
                     "C4 - - - . . . . A4 . A4 . C5 . E4 .",
                     "E4 - - - . . . . C5 . C5 . E5 . A4 .",
                     "A4 - - - - - - - D5 - - - F#5 - - -",
                     "C5 - - - - - - - F#5 - - - . . . ."],
            bass="march", drums="k . . . S . . . k . k . S . . ."),
        C=dict(
            chords=["Em", "B7", "Em", "C|D", "Am", "D", "G", "Eb|F"],
            lead=["G5 - - - - - F#5 - E5 - - - B4 - - -",
                  "D#5 - - - F#5 - - - B5 - - - A5 - - -",
                  "G5 - - - B5 - - - E6 - - - D6 - - -",
                  "E6 - - - D6 - C6 - D6 - - - F#6 - - -",
                  "E6 - - - C6 - A5 - E5 - - - A5 - C6 -",
                  "D6 - - - F#6 - - - A6 - - - F#6 - D6 -",
                  "G6! - - - - - D6 - B5 - - - G5 - - -",
                  "G5 - - - Bb5 - - - A5 - - - C6 - D6 -"],
            p2="harm", bass="gallop", drums="k . h . s . h . k . h . s . s s"),
    ),
    form=["intro", "A", "B", "A", "C"],
)

# =============================================================================================
# Post-game tournament: E minor, 168 BPM. Serious, nothing goofy: a thin 25% lead that stabs on the
# off-beats over a driving bass, a G major lift (B) with long notes, and a climb over C-D-B7 (C).
# =============================================================================================
D["postgame_tournament"] = dict(
    bpm=168, key=("E", "minor"), swing=0.0,
    lead=dict(duty=0.25, vol=12, per=0.06, floor=7), bass=dict(table="saw"),
    fill=". s . s s s t t",
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["Em", "C|B7"],
            lead=["E5! . . E5! . . E5! . G5 - - - F#5 - - -",
                  "E5 - - - G5 - - - F#5 - - - D#5 - - -"],
            p2="harm", bass="drive", drums="K . . K . . s . K . . K s s s s"),
        A=dict(
            chords=["Em", "Em", "C", "D", "Em", "Em", "Am|B7", "Em"],
            lead=[". E5 . G5 . B5 . E6 - - - D6 - B5 - -",
                  "C6 - - - B5 - A5 - G5 - - - F#5 - E5 -",
                  ". E5 . G5 . C6 . E6 - - - G6 - E6 - -",
                  "F#6 - - - E6 - D6 - A5 - - - D6 - - -",
                  ". B5 . E6 . G6 . B6 - - - A6 - G6 - -",
                  "F#6 - - - E6 - - - B5 - - - D6 - - -",
                  "C6 - - - E6 - - - D#6 - - - F#6 - - -",
                  "E6 - - - - - - - . . . . . . . ."],
            p2="echo", echo=2, bass="drive", drums="k . h . s . h k k . h . s . h h"),
        B=dict(
            chords=["G", "D", "C", "G|D", "Em", "Bm", "C", "D"],
            lead=["B5 - - - - - - - D6 - - - G6 - - -",
                  "F#6 - - - - - E6 - D6 - - - A5 - - -",
                  "G5 - - - - - - - E6 - - - C6 - - -",
                  "D6 - - - B5 - - - A5 - - - D6 - - -",
                  "E6 - - - - - - - G6 - - - E6 - - -",
                  "F#6 - - - - - D6 - B5 - - - F#5 - - -",
                  "G5 - - - C6 - - - E6 - - - G6 - - -",
                  "F#6 - - - - - - - A6 - - - - - - -"],
            p2="arp", bass="gallop", drums="k . h . s . h . k . h . s . h o"),
        C=dict(
            chords=["C", "D", "B7", "Em", "C", "D", "B7", "B7"],
            lead=["G5 - E5 - G5 - C6 - - - B5 - C6 - E6 -",
                  "F#6 - D6 - F#6 - A6 - - - G6 - F#6 - D6 -",
                  "D#6 - B5 - D#6 - F#6 - - - A6 - - - B6 -",
                  "G6 - - - E6 - - - B5 - - - E6 - - -",
                  "E6 - C6 - E6 - G6 - - - E6 - G6 - C7 -",
                  "A6 - F#6 - A6 - D7 - - - C7 - A6 - F#6 -",
                  "F#6 - - - - - - - D#6 - - - - - - -",
                  "B5 - - - - - - - . . . . . . . ."],
            p2="harm", bass="drive", drums="K . h K s . h . K . h K s . s s"),
    ),
    form=["intro", "A", "B", "A", "C"],
)

# =============================================================================================
# Old Temple (v2): D minor (Dorian, with the B natural), 96 BPM. Mysterious, almost jungle: tribal
# toms in a 3+3+2 pattern, shaker hats, a bass ostinato that never lets go, and a flute-like lead
# (round 50% pulse, long notes) that calls out and gets an answer from far away (a long echo).
# The middle drops the drums to toms only and the lead climbs to the high D like a bird.
# =============================================================================================
D["old_temple"] = dict(
    bpm=96, key=("D", "minor"), swing=0.08,
    lead=dict(duty=0.5, vol=11, per=0.16, floor=5), bass=dict(table="tri"),
    fill="t . t . t t t t",
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["Dm", "Dm"],
            lead=[R, "A4 - - - - - - - D5 - - - E5 - - -"],
            p2="rest", bass="syncop", drums="t . . t . . t . k . h . t . h ."),
        A=dict(
            chords=["Dm", "G", "Dm", "C|G", "Dm", "G", "F|C", "Dm"],
            lead=["A5 - - - - - - - G5 - A5 - . . . .",
                  "B5 - - - - - A5 - G5 - - - D5 - - -",
                  "F5 - - - A5 - - - D6 - - - C6 - A5 -",
                  "G5 - - - - - - - E5 - - - . . . .",
                  "D6 - - - - - - - C6 - D6 - . . . .",
                  "B5 - - - - - G5 - A5 - - - F5 - - -",
                  "F5 - - - A5 - - - C6 - - - E6 - - -",
                  "D6 - - - - - - - . . . . . . . ."],
            p2="echo", echo=6, bass="syncop", drums="t . h t . h t . k . h . t . h h"),
        B=dict(
            chords=["Bb", "C", "Dm", "Am", "Bb", "C", "G|A7", "Dm"],
            lead=["D6 - - - F6 - - - - - - - D6 - - -",
                  "E6 - - - G6 - - - - - - - E6 - C6 -",
                  "D6 - - - A6 - - - - - - - F6 - - -",
                  "E6 - - - - - - - C6 - - - A5 - - -",
                  "Bb5 - - - D6 - - - F6 - - - Bb6 - - -",
                  "A6 - - - G6 - - - E6 - - - C6 - - -",
                  "B5 - - - D6 - - - C#6 - - - E6 - - -",
                  "D6 - - - - - - - . . . . . . . ."],
            p2="arp", bass="half", drums="t . . t . . t . t . . . t . t ."),
    ),
    form=["intro", "A", "B", "A"],
)

# =============================================================================================
# Malinda's school: F major, 116 BPM, a light swing. A friendly bell-like tune (the second pulse
# rings the "school bell" on the off-beats), a playful B section, chalk-tap drums.
# =============================================================================================
D["malinda_school"] = dict(
    bpm=116, key=("F", "major"), swing=0.16,
    lead=dict(duty=0.5, vol=11, per=0.1, floor=6), bass=dict(table="soft"),
    fill="m . m . s . s s",
    sections=dict(
        A=dict(
            chords=["F", "C", "Dm", "Bb|C", "F", "Am", "Bb|C", "F"],
            lead=["A5 - - - C6 - A5 - F5 - - - G5 - A5 -",
                  "G5 - - - E5 - - - C5 - - - . . . .",
                  "D5 - F5 - A5 - - - D6 - - - C6 - A5 -",
                  "Bb5 - - - - - G5 - C6 - - - . . . .",
                  "A5 - - - C6 - F6 - - - E6 - D6 - C6 -",
                  "E6 - - - C6 - - - A5 - - - . . . .",
                  "D6 - - - Bb5 - - - G5 - A5 - Bb5 - E5 -",
                  "F5 - - - - - - - . . . . . . . ."],
            p2="chip", chip=". . x . . . x . . . x . . . x .", bass="bounce",
            drums="m . . . s . . . m . m . s . . ."),
        B=dict(
            chords=["Bb", "Bb", "F", "F", "Gm", "C", "Am|Dm", "Gm|C7"],
            lead=["D6 . D6 . C6 . Bb5 . C6 - - - . . . .",
                  "D6 . D6 . F6 . D6 . C6 - - - . . . .",
                  "A5 . A5 . G5 . F5 . G5 - - - . . . .",
                  "A5 . A5 . C6 . A5 . F5 - - - . . . .",
                  "Bb5 - - - D6 - - - G6 - - - F6 - D6 -",
                  "E6 - - - C6 - - - G5 - - - - - - -",
                  "C6 - - - E6 - - - D6 - - - F6 - - -",
                  "D6 - - - - - - - E6 - - - G6 - - -"],
            p2="harm", bass="walk", drums="m . m . s . m . m . m . s . m m"),
    ),
    form=["A", "B", "A"],
)

# =============================================================================================
# Airport: A major, 100 BPM, a light swing. Calm "departure lounge": long notes over a walking bass,
# soft seventh chords, a lift in the middle like a plane leaving the ground.
# =============================================================================================
D["airport"] = dict(
    bpm=100, key=("A", "major"), swing=0.12,
    lead=dict(duty=0.25, vol=11, per=0.15, floor=6), bass=dict(table="soft"),
    fill=". . h . s . s s",
    sections=dict(
        A=dict(
            chords=["Amaj7", "F#m7", "Dmaj7", "E7", "Amaj7", "C#m7", "Dmaj7", "E7"],
            lead=["C#6 - - - - - B5 - A5 - - - E5 - - -",
                  "F#5 - - - A5 - - - C#6 - - - B5 - - -",
                  "A5 - - - - - F#5 - D5 - - - F#5 - A5 -",
                  "G#5 - - - - - - - B5 - - - . . . .",
                  "C#6 - - - - - E6 - A6 - - - G#6 - E6 -",
                  "E6 - - - - - C#6 - G#5 - - - . . . .",
                  "F#5 - - - A5 - - - D6 - - - C#6 - B5 -",
                  "B5 - - - - - - - . . . . . . . ."],
            p2="harm", bass="walk", drums="h . . . s . . h h . . . s . . ."),
        B=dict(
            chords=["Dmaj7", "E", "C#m7", "F#m7", "Bm7", "E7", "Amaj7", "E7"],
            lead=["F#6 - - - - - - - A6 - - - F#6 - - -",
                  "E6 - - - - - - - B5 - - - - - - -",
                  "E6 - - - G#6 - - - C#7 - - - B6 - - -",
                  "A6 - - - - - - - F#6 - - - - - - -",
                  "D6 - - - F#6 - - - B6 - - - A6 - - -",
                  "G#6 - - - - - - - D6 - - - B5 - - -",
                  "C#6 - - - - - - - E6 - - - A6 - - -",
                  "G#6 - - - - - - - . . . . . . . ."],
            p2="arp", bass="half", drums="h . . . s . . . h . . . s . . ."),
    ),
    form=["A", "B"],
)

# =============================================================================================
# Ishihara's house (v2): G major, 108 BPM, swung. Visiting an old friend: warm and a little
# nostalgic. A round 50% lead that "chats" in short friendly phrases, a walking bass, soft brush
# drums, and the borrowed C minor (iv) that gives the "it's been a while" feeling before the
# friendly turnaround home.
# =============================================================================================
D["ishihara"] = dict(
    bpm=108, key=("G", "major"), swing=0.2,
    lead=dict(duty=0.5, vol=11, per=0.12, floor=6), bass=dict(table="soft"),
    fill="h . s . h . s s",
    sections=dict(
        A=dict(
            chords=["G", "Em7", "Am7", "D7", "G", "B7", "C|Cm", "G|D7"],
            lead=["B5 - - - D6 - B5 - G5 - - - A5 - B5 -",
                  "G5 - - - E5 - - - D5 - - - . . . .",
                  "C6 - - - - - A5 - E5 - G5 - C6 - B5 -",
                  "A5 - - - - - - - F#5 - - - . . . .",
                  "B5 - - - D6 - G6 - - - F#6 - E6 - D6 -",
                  "D#6 - - - B5 - - - F#5 - - - A5 - - -",
                  "G5 - - - E6 - - - Eb6 - - - C6 - - -",
                  "B5 - - - - - - - A5 - - - . . . ."],
            p2="harm", bass="walk", drums="h . . h s . h . h . . h s . h ."),
        B=dict(
            chords=["Cmaj7", "Bm7", "Am7", "G", "Cmaj7", "Bm7", "Am7|D7", "G"],
            lead=["E6 - - - - - D6 - E6 - - - G6 - - -",
                  "F#6 - - - - - D6 - B5 - - - . . . .",
                  "C6 - - - - - B5 - C6 - - - E6 - - -",
                  "D6 - - - B5 - - - G5 - - - . . . .",
                  "G5 - C6 - E6 - - - G6 - - - E6 - - -",
                  "F#6 - - - - - D6 - B5 - - - D6 - - -",
                  "C6 - - - A5 - - - F#5 - A5 - C6 - - -",
                  "B5 - - - - - - - . . . . . . . ."],
            p2="arp", bass="walk", drums="h . . h s . h . h . . h s . h h"),
    ),
    form=["A", "B"],
)

# =============================================================================================
# TCG Island: D major, 128 BPM, swung. Sunny and easy: a syncopated calypso bass, the second pulse
# strums off-beat chords, a melody that skips and leaves room to breathe. Different from the title:
# no fanfare, lower energy, swung, and the lead is the thin 25% pulse.
# =============================================================================================
D["island"] = dict(
    bpm=128, key=("D", "major"), swing=0.18,
    lead=dict(duty=0.25, vol=12, per=0.1, floor=6), bass=dict(table="tri"),
    fill="h . s . h s s s",
    sections=dict(
        A=dict(
            chords=["D", "G", "D", "A7", "D", "G", "Em|A7", "D"],
            lead=["F#5 - A5 - . D6 - - B5 - A5 - - - . .",
                  "G5 - B5 - . D6 - - E6 - D6 - B5 - - -",
                  "A5 - F#5 - . A5 - - D6 - - - C#6 - B5 -",
                  "A5 - - - - - - - . . . . E5 - G5 -",
                  "F#5 - A5 - . D6 - - F#6 - E6 - D6 - - -",
                  "B5 - D6 - . G6 - - F#6 - E6 - D6 - B5 -",
                  "G5 - - - B5 - - - E6 - - - C#6 - - -",
                  "D6 - - - - - - - . . . . . . . ."],
            p2="chip", chip=". . x . . . x . . . x . . . x .", bass="syncop",
            drums="k . h . s . h k . k h . s . h ."),
        B=dict(
            chords=["Bm", "F#m", "G", "D", "Em", "Bm", "G", "A7"],
            lead=["D6 - - - F#6 - - - B5 - - - - - - -",
                  "C#6 - - - E6 - - - A5 - - - - - - -",
                  "B5 - D6 - G6 - - - F#6 - E6 - D6 - - -",
                  "A5 - - - - - - - F#5 - - - - - - -",
                  "G5 - B5 - E6 - - - D6 - B5 - G5 - - -",
                  "F#5 - B5 - D6 - - - C#6 - B5 - F#5 - - -",
                  "G5 - - - B5 - - - D6 - - - G6 - - -",
                  "E6 - - - - - - - C#6 - - - A5 - - -"],
            p2="harm", bass="bounce", drums="k . h . s . h . k . h . s . h o"),
    ),
    form=["A", "B", "A"],
)

# =============================================================================================
# Colorless Club duels: D minor, 168 BPM. An "older cartridge": almost two channels only, a thin
# 12.5% lead, no echo or harmony (p2 rests most of the time), bare kick/snare.
# =============================================================================================
D["retro_duel"] = dict(
    bpm=168, key=("D", "minor"), swing=0.0,
    lead=dict(duty=0.125, vol=13, per=0.05, floor=8), bass=dict(table="tri"),
    fill="s . s . s s s s",
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["Dm", "A"],
            lead=["D5 F5 A5 D6 F5 A5 D6 F6 A5 D6 F6 A6 . . . .",
                  "A5 - - - E5 - - - C#5 - - - A4 - - -"],
            p2="rest", bass="octave", drums="k . . . s . . . k . . . s . s s"),
        A=dict(
            chords=["Dm", "Dm", "Bb", "C", "Dm", "Dm", "Gm|A", "Dm"],
            lead=["D5 - - - F5 - A5 - - - G5 - F5 - E5 -",
                  "D5 - - - A4 - - - D5 - F5 - A5 - - -",
                  "Bb5 - - - A5 - G5 - F5 - - - D5 - - -",
                  "E5 - - - G5 - - - C6 - - - Bb5 - A5 -",
                  "A5 - - - D6 - - - C6 - Bb5 - A5 - - -",
                  "F5 - - - A5 - - - D5 - - - . . . .",
                  "G5 - - - Bb5 - - - A5 - - - C#6 - - -",
                  "D6 - - - - - - - . . . . . . . ."],
            p2="rest", bass="octave", drums="k . . . s . . . k . k . s . . ."),
        B=dict(
            chords=["F", "C", "Bb", "F", "Gm", "C", "A", "A7"],
            lead=["A5 - - - - - C6 - F6 - - - E6 - C6 -",
                  "E6 - - - D6 - - - C6 - - - G5 - - -",
                  "F5 - - - Bb5 - - - D6 - - - C6 - Bb5 -",
                  "A5 - - - - - - - F5 - - - - - - -",
                  "G5 - Bb5 - D6 - G6 - - - F6 - D6 - - -",
                  "E6 - - - C6 - - - G5 - - - Bb5 - - -",
                  "A5 - - - C#6 - - - E6 - - - A6 - - -",
                  "G6 - - - - - - - E6 - - - C#6 - - -"],
            p2="harm", bass="octave", drums="k . . . s . . . k . . . s . s ."),
        # a darker turn: the bass gallops, the lead stabs short notes on the beat
        C=dict(
            chords=["Gm", "Dm", "Gm", "A", "Bb", "F", "Gm", "A7"],
            lead=["G5 . G5 . Bb5 . D6 . C6 - Bb5 - A5 - G5 -",
                  "A5 - - - F5 - - - D5 - - - . . . .",
                  "G5 . G5 . Bb5 . D6 . G6 - - - F6 - D6 -",
                  "E6 - - - C#6 - - - A5 - - - . . . .",
                  "D6 . D6 . F6 . D6 . Bb5 - - - D6 - F6 -",
                  "F6 - - - C6 - - - A5 - - - C6 - - -",
                  "Bb5 - - - G5 - - - D6 - - - Bb5 - - -",
                  "C#6 - - - - - - - E6 - - - A5 - - -"],
            p2="rest", bass="gallop", drums="k . k . s . . . k . k . s . s ."),
        # the climb back: a long run up over Bb-C-D, the second pulse finally joins in
        D=dict(
            chords=["Bb", "C", "Dm", "Dm", "Bb", "C", "A", "A7"],
            lead=["D5 - F5 - Bb5 - - - D6 - - - Bb5 - - -",
                  "E5 - G5 - C6 - - - E6 - - - C6 - - -",
                  "F5 - A5 - D6 - - - F6 - - - A6 - - -",
                  "G6 - - - F6 - - - E6 - - - D6 - - -",
                  "F6 - - - D6 - - - Bb5 - - - F5 - - -",
                  "G5 - - - C6 - - - E6 - - - G6 - - -",
                  "A6 - - - - - - - E6 - - - C#6 - - -",
                  "A5 - - - - - - - . . . . . . . ."],
            p2="echo", echo=3, bass="drive", drums="k . h . s . h . k . h . s . s s"),
    ),
    form=["intro", "A", "B", "C", "A", "D", "B"],
)

# =============================================================================================
# The paddle minigame: C major, 176 BPM. An arcade bleep tune: the ball's back-and-forth in the
# melody (wide hops), a "score!" pickup at the end of each half.
# =============================================================================================
D["minigame"] = dict(
    bpm=176, key=("C", "major"), swing=0.0,
    lead=dict(duty=0.25, vol=12, per=0.05, floor=7), bass=dict(table="tri"),
    fill="s . s . s s s s",
    sections=dict(
        A=dict(
            chords=["C", "C", "F", "G", "C", "Am", "F|G", "C"],
            lead=["C5 . C6 . G5 . C6 . E5 . C6 . G5 . E6 .",
                  "D6 - C6 - G5 - E5 - C5 - - - . . . .",
                  "F5 . F6 . C6 . F6 . A5 . F6 . C6 . A6 .",
                  "G6 - F6 - D6 - B5 - G5 - - - . . . .",
                  "E5 . E6 . C6 . E6 . G5 . E6 . C6 . G6 .",
                  "A6 - G6 - E6 - C6 - A5 - - - . . . .",
                  "F5 - A5 - C6 - F6 - G5 - B5 - D6 - G6 -",
                  "C7! - - - . . . . G6 . E6 . C6 . . ."],
            p2="chip", chip="x . x . x . x . x . x . x . x .", bass="drive",
            drums="k . h . s . h . k . h . s . h h"),
        B=dict(
            chords=["Am", "Em", "F", "C", "Dm", "G", "Am|F", "G7"],
            lead=["A5 - - - E6 - - - C6 - B5 - A5 - - -",
                  "G5 - - - B5 - - - E6 - - - . . . .",
                  "F5 - - - A5 - - - C6 - F6 - E6 - C6 -",
                  "E6 - - - - - - - G5 - - - . . . .",
                  "D6 - - - F6 - - - A6 - G6 - F6 - D6 -",
                  "B5 - - - D6 - - - G6 - - - . . . .",
                  "A5 - C6 - E6 - A6 - F6 - E6 - C6 - A5 -",
                  "B5 - D6 - F6 - G6 - B6 - - - G6 - - -"],
            p2="arp", bass="octave", drums="k . h . s . h k k . h . s . h h"),
    ),
    form=["A", "B"],
)


OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "music_drafts")


def listen_copy(name, path):
    """A copy for listening: the intro once (if any) and the loop twice, so the seam is heard."""
    a, sr = sf.read(path)
    ip = path.replace(".ogg", "_intro.ogg")
    parts = [sf.read(ip)[0]] if os.path.exists(ip) else []
    parts += [a, a] if D[name].get("loop", True) else [a]
    x = np.concatenate(parts)
    lp = os.path.join(OUT, "ESCUCHAR", name + ".ogg")
    os.makedirs(os.path.dirname(lp), exist_ok=True)
    with sf.SoundFile(lp, "w", sr, x.shape[1], format="OGG", subtype="VORBIS") as f:
        for i in range(0, len(x), 8192):
            f.write(x[i:i + 8192])
    return len(x) / sr


def main(names):
    BM.SONGS = D
    BM.OUT = OUT
    for name in names or list(D):
        problems, _ = BM.check(name, D[name])
        if problems:
            print(name, "PROBLEMS:", problems)
        path, secs = BM.build(name)
        print("%-20s loop %5.1f s, listening copy %5.1f s" % (name, secs, listen_copy(name, path)))


if __name__ == "__main__":
    main(sys.argv[1:])
