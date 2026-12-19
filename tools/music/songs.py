"""Original music for Pokémon TCG GB3, written for the Game Boy channels (see gbsynth.py).

Each bar is 16 sixteenth steps: a note starts a sound, '-' holds it, '.' is a rest.
Chords per bar ('Am|B7' = two chords, half a bar each) drive the bass, the arpeggios and the
harmony line, so the hand-written parts are the melodies and the odd counter-line.

Channel 1 (pulse) sings the melody. Channel 2 (pulse) changes job from section to section:
  echo    - repeats the melody a few steps later, quieter (the handheld echo)
  harm    - a harmony line under the melody, taken from the chord
  arp     - broken chords in sixteenths
  chip    - chords as fast frame arpeggios on a rhythm
  counter - a hand-written line (section key 'p2_bars')
Wave channel: the bass, in one of a few patterns. Noise channel: drums, with a fill at the end of
every section.

All melodies, bass lines and progressions here are original.
"""

R = ". . . . . . . . . . . . . . . ."

SONGS = {}
RETIRED = {}   # earlier versions the user asked to replace (kept, not built)

# =============================================================================================
# Title: G major, 152 BPM. A short fanfare, a singing A section that answers itself, a minor
# B section that climbs back home through A7 and D7.
# =============================================================================================
SONGS["title"] = dict(
    bpm=152, key=("G", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.09, floor=8),
    bass=dict(table="tri"),
    fill="s . s s t . t t",
    sections=dict(
        # the opening, bar by bar with the title screen (game/title_screen.py):
        # 1 the energies swirl in, 2 the ball lands on beat 2 and bounces on beat 3,
        # 3 the lettering lands on the downbeat and the 3 on beat 4, 4 the subtitle
        intro=dict(intro=True, nofill=True,
            chords=["G"],
            lead=[". . . . G4 B4 D5 G5 B4 D5 G5 B5 D5 G5 B5 D6"],
            p2="arp", bass="octave", drums=". . . . h . h . h . h . h h h h"),
        intro2=dict(intro=True, nofill=True,
            chords=["C"],
            lead=[". . . . G5 - - - E6 - - - C6 - D6 -"],
            p2="arp", bass="octave", drums=". . . . k . . . k . h . s . h h"),
        intro3=dict(intro=True, nofill=True,
            chords=["D"],
            lead=["D6 - - - - - - - F#5 - A5 - A6 - - -"],
            p2="arp", bass="octave", drums="k . . . s . h . k . h . k . s ."),
        intro4=dict(intro=True,
            chords=["D7"],
            lead=["F#6 - - - - - E6 - D6 - - - A5 - - -"],
            p2="echo", bass="octave", drums="k . h . s . h . k . h k s . h ."),
        A=dict(
            chords=["G", "Bm", "C", "D", "Em", "C", "Am", "D"],
            lead=["B5 - - - G5 - D5 - - - G5 - B5 - D6 -",
                  "D6 - - - B5 - - A5 B5 - - - F#5 - - -",
                  "E5 - G5 - C6 - - - B5 - C6 - E6 - - -",
                  "D6 - - - - - C6 - B5 - A5 - F#5 - A5 -",
                  "G5 - - - E5 - G5 - B5 - - - A5 - G5 -",
                  "E5 - - - C5 - E5 - G5 - - - F#5 - E5 -",
                  "A5 - - - C6 - - - B5 - A5 - G5 - E5 -",
                  "F#5 - - - - - - - D5 - E5 - F#5 - A5 -"],
            p2="echo", bass="bounce", drums="k . h . s . h . k . h k s . h ."),
        A2=dict(
            chords=["G", "Bm", "C", "D", "Em", "C", "Am|D", "G"],
            lead=["B5 - - - G5 - D5 - - - G5 - B5 - D6 -",
                  "D6 - - - B5 - - A5 B5 - - - F#5 - - -",
                  "E5 - G5 - C6 - - - B5 - C6 - E6 - - -",
                  "D6 - - - - - C6 - B5 - A5 - F#5 - A5 -",
                  "G5 - - - B5 - E6 - - - D6 - B5 - - -",
                  "C6 - - - E6 - - - D6 - C6 - B5 - A5 -",
                  "A5 - C6 - - - B5 - A5 - - - F#5 - - -",
                  "G5 - - - - - - - . . . . D5 - G5 -"],
            p2="harm", bass="bounce", drums="k . h . s . h . k . h k s . h ."),
        B=dict(
            chords=["Em", "C", "G", "D", "Em", "C", "A7", "D7"],
            lead=["B5 - - - - - B5 - C6 - B5 - A5 - G5 -",
                  "C6 - - - G5 - - - E5 - G5 - C6 - E6 -",
                  "D6 - - - - - B5 - G5 - - - D5 - G5 -",
                  "A5 - - - - - - - F#5 - G5 - A5 - - -",
                  "B5 - - - E6 - - - D6 - B5 - G5 - B5 -",
                  "C6 - - - - - E6 - D6 - C6 - B5 - C6 -",
                  "C#6 - - - E6 - - - A5 - - - C#6 - E6 -",
                  "D6 - - - - - - - C6 - - - A5 - F#5 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", lead_duty=0.25,
            bass="walk", drums="k . h . s . h . k . h . s . h h"),
        A3=dict(
            base="A2", p2="arp", bass="octave", drums="k . h k s . h . k . h k s . h ."),
    ),
    form=["intro", "intro2", "intro3", "intro4", "A", "A2", "B", "A3"],
)

# =============================================================================================
# TCG Island: D major, 138 BPM with a light shuffle. Walking music: dotted-eighth hooks, a B
# section that leans on F#m and Gmaj7, and a playful call-and-answer section between the pulses.
# =============================================================================================
SONGS["island"] = dict(
    bpm=138, key=("D", "major"), swing=0.12,
    lead=dict(duty=0.5, vol=12, per=0.1, floor=8),
    bass=dict(table="tri"),
    fill="s . t . t t s s",
    sections=dict(
        A=dict(
            chords=["D", "G", "D", "A", "Bm", "G", "Em7|A7", "D"],
            lead=["F#5 - - A5 - - D6 - - - C#6 - B5 - A5 -",
                  "B5 - - - G5 - - - - - D5 - E5 - G5 -",
                  "F#5 - - A5 - - D6 - - - E6 - F#6 - - -",
                  "E6 - - - C#6 - A5 - - - B5 - C#6 - E6 -",
                  "D6 - - - - - B5 - F#5 - - - B5 - D6 -",
                  "B5 - - - G5 - - - D5 - G5 - B5 - A5 -",
                  "G5 - - - B5 - E5 - C#6 - - - A5 - G5 -",
                  "F#5 - - - D5 - - - . . . . D5 - E5 -"],
            p2="echo", bass="bounce", drums="k . h . s . h k . k h . s . h ."),
        A2=dict(
            chords=["D", "G", "D", "A", "Bm", "G", "Em7|A7", "D"],
            lead=["F#5 - - A5 - - D6 - - - C#6 - B5 - A5 -",
                  "B5 - - - G5 - - - - - D5 - E5 - G5 -",
                  "F#5 - - A5 - - D6 - - - E6 - F#6 - - -",
                  "E6 - - - C#6 - A5 - - - B5 - C#6 - E6 -",
                  "D6 - - - F#6 - - - E6 - D6 - B5 - - -",
                  "D6 - - - B5 - G5 - - - A5 - B5 - - -",
                  "G5 - B5 - E6 - - - C#6 - - - E6 - - -",
                  "D6 - - - - - - - - - - - . . . ."],
            p2="harm", bass="bounce", drums="k . h . s . h k . k h . s . h ."),
        B=dict(
            chords=["G", "A", "F#m", "Bm", "Em", "A", "Gmaj7", "A7"],
            lead=["B5 - - - - - - - D6 - - - B5 - - -",
                  "C#6 - - - - - - - A5 - - - E5 - - -",
                  "A5 - - - - - F#5 - C#6 - - - A5 - - -",
                  "B5 - - - - - - - . . F#5 - A5 - B5 -",
                  "G5 - - - - - B5 - E6 - - - D6 - B5 -",
                  "C#6 - - - - - E6 - A5 - - - . . C#6 -",
                  "D6 - - - F#6 - - - D6 - B5 - G5 - - -",
                  "A5 - - - G5 - - - E5 - C#5 - D5 - E5 -"],
            p2="arp", lead_duty=0.25, bass="walk", drums="k . h . s . h . k . h . s . h ."),
        C=dict(
            chords=["D", "D", "G", "G", "Em", "A", "D", "A7"],
            lead=["A5 . F#5 . A5 . D6 - - - . . . . . .",
                  "B5 . A5 . F#5 . A5 - - - . . . . . .",
                  "B5 . G5 . B5 . D6 - - - . . . . . .",
                  "C6 . B5 . G5 . E5 - - - . . . . . .",
                  "G5 - - - B5 - - - E6 - - - D6 - - -",
                  "C#6 - - - - - - - A5 - - - E5 - - -",
                  "F#5 - - - A5 - - - D6 - - - F#6 - - -",
                  "E6 - - - - - - - C#6 - A5 - D5 - E5 -"],
            p2="counter",
            p2_bars=[". . . . . . . . . . A4 . D5 . F#5 .",
                     ". . . . . . . . . . F#5 . E5 . D5 .",
                     ". . . . . . . . . . B4 . D5 . G5 .",
                     ". . . . . . . . . . G5 . A5 . B5 .",
                     "E5 - - - G5 - - - B5 - - - A5 - - -",
                     "A5 - - - - - - - E5 - - - C#5 - - -",
                     "D5 - - - F#5 - - - A5 - - - D6 - - -",
                     "C#6 - - - - - - - A5 - E5 - . . . ."],
            bass="march", drums="k . h . s . h . k . h . s . h h"),
    ),
    form=["A", "A2", "B", "C"],
)

# =============================================================================================
# Dr. Mason's lab: F major, 104 BPM, swung and soft. Seventh chords, a curious rising question
# and a falling answer, and a music-box bridge.
# =============================================================================================
RETIRED["lab_104"] = dict(
    bpm=104, key=("F", "major"), swing=0.16,
    lead=dict(duty=0.25, vol=11, per=0.12, floor=6),
    bass=dict(table="soft", gain=0.6),
    drum_vol=0.8,
    fill="h . h h s . h .",
    sections=dict(
        A=dict(
            chords=["Fmaj7", "Am7", "Bbmaj7", "C7", "Fmaj7", "Dm7", "Gm7", "C7"],
            lead=["C5 - F5 - A5 - - - G5 - - - - - . .",
                  "E5 - G5 - C6 - - - - - A5 - G5 - - -",
                  "D5 - F5 - Bb5 - - - A5 - - - - - . .",
                  "G5 - - - E5 - - - C5 - - - Bb4 - - -",
                  "C5 - F5 - A5 - - - C6 - - - - - A5 -",
                  "D6 - - - C6 - A5 - - - F5 - - - A5 -",
                  "Bb5 - - - A5 - G5 - - - F5 - - - D5 -",
                  "E5 - - - - - - - G5 - - - . . . ."],
            p2="echo", echo=4, bass="walk", drums="k . h . s . h . k . h . s . h ."),
        B=dict(
            chords=["Dm", "Bb", "F", "C", "Dm", "Bb", "Gm7", "C7"],
            lead=["F5 - - - - - A5 - D6 - - - C6 - A5 -",
                  "Bb5 - - - - - - - F5 - - - D5 - - -",
                  "A5 - - - - - C6 - F6 - - - E6 - C6 -",
                  "D6 - - - C6 - - - - - - - . . G5 -",
                  "A5 - - - - - D6 - F6 - - - E6 - D6 -",
                  "D6 - - - - - Bb5 - F5 - - - G5 - A5 -",
                  "Bb5 - - - A5 - - - G5 - - - F5 - - -",
                  "E5 - - - G5 - - - C6 - - - Bb5 - - -"],
            p2="harm", bass="walk", drums="k . h . s . h k . . h . s . h ."),
        bridge=dict(
            chords=["Bbmaj7", "Am7", "Gm7", "Fmaj7", "Bbmaj7", "Am7", "Gm7", "C7"],
            lead=["D6 - - - - - - - - - - - C6 - - -",
                  "C6 - - - - - - - - - - - . . . .",
                  "Bb5 - - - - - - - A5 - - - F5 - - -",
                  "A5 - - - - - - - - - - - . . . .",
                  "F6 - - - - - - - E6 - - - D6 - - -",
                  "E6 - - - - - - - C6 - - - . . . .",
                  "D6 - - - Bb5 - - - G5 - - - D5 - - -",
                  "E5 - - - - - - - G5 - - - Bb5 - - -"],
            p2="arp", lead_duty=0.125, bass="half", drums="m . . . m . . . m . . . m . h ."),
    ),
    form=["A", "B", "bridge"],
)

# =============================================================================================
# Club rooms: C major with a mixolydian Bb, 124 BPM, swung. A cocky hook, a smoother B section
# with an Ab surprise, and a breakdown where the second pulse plays a bluesy riff.
# =============================================================================================
RETIRED["club"] = dict(
    bpm=124, key=("C", "major"), swing=0.15,
    lead=dict(duty=0.5, vol=12, per=0.1, floor=7),
    bass=dict(table="tri"),
    fill="s . s . t t s s",
    sections=dict(
        A=dict(
            chords=["C", "Bb", "F", "C", "Am", "D7", "F", "G7"],
            lead=["E5 - G5 - - C6 - - Bb5 - G5 - - - . .",
                  "F5 - - - D5 - F5 - - Bb5 - - . . . .",
                  "A5 - - - C6 - A5 - F5 - - - G5 - A5 -",
                  "G5 - - - E5 - - - C5 - - - . . . .",
                  "C6 - - - - - A5 - E5 - - - A5 - B5 -",
                  "C6 - - - A5 - F#5 - - - D5 - F#5 - A5 -",
                  "C6 - - - A5 - - - F5 - - - G5 - A5 -",
                  "B5 - - - - - D6 - - - B5 - G5 - F5 -"],
            p2="chip", chip=". . x . . . x . . . x . . x . .", bass="funk",
            drums="k . h k s . h . . k h . s . h h"),
        A2=dict(
            chords=["C", "Bb", "F", "C", "Am", "D7", "F|G7", "C"],
            lead=["E5 - G5 - - C6 - - Bb5 - G5 - - - . .",
                  "F5 - - - D5 - F5 - - Bb5 - - . . . .",
                  "A5 - - - C6 - A5 - F5 - - - G5 - A5 -",
                  "G5 - - - E5 - - - C5 - - - . . . .",
                  "E6 - - - D6 - C6 - - - A5 - - - C6 -",
                  "D6 - - - - - F#5 - A5 - - - C6 - - -",
                  "A5 - - - F5 - - - G5 - - - B5 - D6 -",
                  "C6 - - - - - - - . . . . . . . ."],
            p2="harm", bass="funk", drums="k . h k s . h . . k h . s . h h"),
        B=dict(
            chords=["Fmaj7", "Em7", "Dm7", "G7", "Fmaj7", "Em7", "Ab", "G7"],
            lead=["A5 - - - - - C6 - E6 - - - D6 - C6 -",
                  "B5 - - - - - G5 - E5 - - - G5 - - -",
                  "F5 - - - A5 - - - C6 - - - D6 - - -",
                  "B5 - - - - - - - G5 - A5 - B5 - D6 -",
                  "E6 - - - - - C6 - A5 - - - C6 - E6 -",
                  "D6 - - - B5 - - - G5 - - - E5 - G5 -",
                  "C6 - - - Eb6 - - - Ab5 - - - C6 - Eb6 -",
                  "D6 - - - - - - - B5 - - - G5 - - -"],
            p2="arp", lead_duty=0.25, bass="walk", drums="k . h . s . h . k . h . s . h o"),
        breakdown=dict(
            chords=["C7", "C7", "Bb7", "Bb7", "F", "F", "G", "G7"],
            lead=[R, R, R, R,
                  "C6 - - - - - - - A5 - C6 - - F6 - -",
                  "E6 - - - D6 - C6 - - - A5 - - - . .",
                  "B5 - - - D6 - - - G6 - - - F6 - - -",
                  "D6 - - - B5 - G5 - F5 - - - D5 - - -"],
            p2="counter",
            p2_bars=["C5 . . Eb5 E5 . G5 . . . Bb5 - G5 . E5 .",
                     "C5 . . Eb5 E5 . G5 . . . Bb5 - G5 . . .",
                     "Bb4 . . Db5 D5 . F5 . . . Ab5 - F5 . D5 .",
                     "Bb4 . . Db5 D5 . F5 . . . Ab5 - F5 . . .",
                     "A4 - - - - - - - F5 - A5 - - C6 - -",
                     "C6 - - - Bb5 - A5 - - - F5 - - - . .",
                     "G5 - - - B5 - - - D6 - - - B5 - - -",
                     "B5 - - - G5 - D5 - D5 - - - B4 - - -"],
            bass="funk", drums="k . h . s . h . k . h . s . h ."),
    ),
    form=["A", "A2", "B", "breakdown"],
)

# =============================================================================================
# Duel: E minor, 164 BPM. A 3+3+2 hook over a driving bass, a relative-major lift that soars, a
# darker section that leans on Am and B7, and long notes over a gallop before it starts again.
# =============================================================================================
RETIRED["duel_164"] = dict(
    bpm=164, key=("E", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.08, floor=8),
    bass=dict(table="tri"),
    fill="s s s . s s t t",
    sections=dict(
        intro=dict(intro=True, chords=["Em", "Em"], lead=[R, R], p2="arp", bass="drive",
                   drums="k . h . k . h . k . h . s . s s"),
        A=dict(
            chords=["Em", "C", "D", "B7", "Em", "C", "Am", "B7"],
            lead=["E5 - - B4 - - E5 - G5 - - F#5 - - E5 -",
                  "G5 - - - E5 - - - C5 - E5 - G5 - - -",
                  "F#5 - - D5 - - F#5 - A5 - - G5 - - F#5 -",
                  "D#5 - - - - - - - B4 - D#5 - F#5 - A5 -",
                  "G5 - - E5 - - G5 - B5 - - A5 - - G5 -",
                  "E5 - - - - - G5 - C6 - - - B5 - G5 -",
                  "A5 - - - C6 - - - B5 - A5 - G5 - F#5 -",
                  "F#5 - - - - - - - D#5 - - - B4 - - -"],
            p2="echo", bass="drive", drums="k . h k s . h . k . h k s . h h"),
        A2=dict(
            chords=["Em", "C", "D", "B7", "Em", "C", "Am|B7", "Em"],
            lead=["E5 - - B4 - - E5 - G5 - - F#5 - - E5 -",
                  "G5 - - - E5 - - - C5 - E5 - G5 - - -",
                  "F#5 - - D5 - - F#5 - A5 - - G5 - - F#5 -",
                  "D#5 - - - F#5 - - - A5 - - - B5 - - -",
                  "B5 - - G5 - - B5 - E6 - - D6 - - B5 -",
                  "C6 - - - - - E6 - D6 - C6 - B5 - G5 -",
                  "A5 - - - C6 - - - B5 - - - D#6 - - -",
                  "E6 - - - - - - - - - - - . . . ."],
            p2="harm", bass="drive", drums="k . h k s . h . k . h k s . h h"),
        B=dict(
            chords=["G", "D", "Em", "C", "G", "D", "C", "D"],
            lead=["D6 - - - B5 - D6 - G6 - - - F#6 - D6 -",
                  "A5 - - - - - - - F#5 - A5 - D6 - - -",
                  "B5 - - - G5 - B5 - E6 - - - D6 - B5 -",
                  "C6 - - - - - - - G5 - - - E5 - - -",
                  "D6 - - - G6 - - - B6 - - - A6 - G6 -",
                  "F#6 - - - - - - - D6 - E6 - F#6 - - -",
                  "E6 - - - - - D6 - C6 - - - G5 - - -",
                  "A5 - - - - - - - D6 - C6 - A5 - F#5 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", lead_duty=0.25,
            bass="octave", drums="k . h . s . h . k . h . s . h k"),
        C=dict(
            chords=["Am", "Em", "Am", "B7", "C", "G", "Am", "B7"],
            lead=["A5 - - - E5 - - A5 - C6 - - B5 - A5 -",
                  "G5 - - - - - - - B4 - E5 - G5 - - -",
                  "A5 - - - C6 - - - E6 - - - D6 - C6 -",
                  "B5 - - - - - - - A5 - - - F#5 - D#5 -",
                  "E5 - - - G5 - - - C6 - - - E6 - - -",
                  "D6 - - - - - B5 - G5 - - - D5 - - -",
                  "C6 - - - B5 - - - A5 - - - G5 - - -",
                  "F#5 - - - A5 - - - D#6 - - - F#6 - - -"],
            p2="echo", echo=2, bass="syncop", drums="k . h k s . h . k . h k s . h h"),
        D=dict(
            chords=["Em", "D", "C", "B7", "Em", "D", "C", "B7"],
            lead=["B5 - - - - - - - - - - - G5 - - -",
                  "A5 - - - - - - - - - - - F#5 - - -",
                  "G5 - - - - - - - E5 - - - G5 - - -",
                  "F#5 - - - - - - - D#5 - - - F#5 - - -",
                  "E6 - - - - - - - - - - - B5 - - -",
                  "D6 - - - - - - - - - - - A5 - - -",
                  "C6 - - - - - - - E6 - - - C6 - - -",
                  "B5 - - - - - - - D#6 - - - F#6 - - -"],
            p2="arp", bass="gallop", drums="k . h . S . h . k . h k S . h ."),
    ),
    form=["intro", "A", "A2", "B", "C", "D"],
)

# =============================================================================================
# Club themes of their own (the original author's wish, GB3 midi.zip/README.TXT: an Electric, a
# Water, a Metal and a Flying club theme). Original tunes in the handheld club style: a short
# count-in, a hook that repeats with a twist, a lift, and a section that winds back to the top.
# =============================================================================================

# Lightning Club: A major, 168 BPM. Zappy repeated-note stabs, octave bass, fast chip chords.
SONGS["club_lightning"] = dict(
    bpm=168, key=("A", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.07, floor=7),
    bass=dict(table="tri"),
    fill="s s . s t t s s",
    sections=dict(
        intro=dict(intro=True, chords=["A", "E"], lead=[R, R], p2="arp", bass="octave",
                   drums="k . h . k . h . k . h . s s s s"),
        A=dict(
            chords=["A", "A", "F#m", "F#m", "D", "E", "A", "E"],
            lead=["E5 E5 . E5 A5 - E5 . C#6 - - B5 - A5 - .",
                  "B5 - - - A5 - E5 - C#5 - E5 - A5 - - .",
                  "F#5 F#5 . F#5 C#6 - F#5 . E6 - - C#6 - A5 - .",
                  "C#6 - - - B5 - A5 - F#5 - - - . . . .",
                  "D6 - - - A5 - F#5 - D6 - E6 - F#6 - - -",
                  "E6 - - - D6 - C#6 - B5 - G#5 - E5 - - -",
                  "A5 - C#6 - E6 - - - C#6 - A5 - E6 - - -",
                  "D6 - - - C#6 - B5 - G#5 - - - E5 - - -"],
            p2="chip", chip="x . x . . x . x x . x . . x . x", bass="octave",
            drums="k . h k s . h . k . h k s . h h"),
        A2=dict(base="A",
            chords=["A", "A", "F#m", "F#m", "D", "E", "D|E", "A"],
            lead=["E5 E5 . E5 A5 - E5 . C#6 - - B5 - A5 - .",
                  "B5 - - - A5 - E5 - C#5 - E5 - A5 - - .",
                  "F#5 F#5 . F#5 C#6 - F#5 . E6 - - C#6 - A5 - .",
                  "C#6 - - - B5 - A5 - F#5 - - - . . . .",
                  "F#6 - - - E6 - D6 - A5 - D6 - F#6 - - -",
                  "G#6 - - - E6 - B5 - G#5 - B5 - E6 - - -",
                  "F#6 - - - E6 - D6 - B5 - - - G#5 - B5 -",
                  "A5 - - - - - - - . . . . E5 - A5 -"],
            p2="echo"),
        B=dict(
            chords=["D", "E", "C#m", "F#m", "Bm", "E", "D", "E7"],
            lead=["A5 - - D6 - - F#6 - - - E6 - D6 - - -",
                  "E6 - - B5 - - G#5 - - - B5 - E6 - - -",
                  "G#5 - - C#6 - - E6 - - - C#6 - G#5 - - -",
                  "A5 - - - - - C#6 - F#6 - - - E6 - C#6 -",
                  "D6 - - - F#6 - D6 - B5 - - - F#5 - B5 -",
                  "E6 - - - - - - - G#6 - - - B6 - - -",
                  "A6 - - - F#6 - - - D6 - - - A5 - - -",
                  "G#5 - B5 - D6 - E6 - G#6 - - - E6 - D6 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", lead_duty=0.25, bass="octave",
            drums="k . h . s . h . k . h k s . h h"),
        C=dict(
            chords=["F#m", "D", "A", "E", "F#m", "D", "Bm", "E7"],
            lead=["C#6 - - - - - - - A5 - C#6 - F#6 - - -",
                  "F#6 - - - E6 - D6 - - - A5 - - - . .",
                  "E6 - - - C#6 - - - A5 - - - C#6 - E6 -",
                  "B5 - - - - - - - G#5 - - - E5 - - -",
                  "A5 A5 . A5 C#6 - A5 . F#6 - - E6 - C#6 - .",
                  "D6 - - - - - F#6 - A6 - - - F#6 - D6 -",
                  "B5 - - - D6 - - - F#6 - - - E6 - D6 -",
                  "E6 - - - - - - - G#6 - - - B6 - - -"],
            p2="echo", echo=2, bass="drive", drums="k . h k s . h . k . h k s . s s"),
    ),
    form=["intro", "A", "A2", "B", "C"],
)

# Water Club: F major, 132 BPM, a light swing. Rolling arpeggios like waves, a lyrical tune, and a
# D minor middle where the tide pulls harder.
SONGS["club_water"] = dict(
    bpm=132, key=("F", "major"), swing=0.12,
    lead=dict(duty=0.5, vol=12, per=0.12, floor=7),
    bass=dict(table="tri"),
    fill="s . s . t . t t",
    sections=dict(
        intro=dict(intro=True, chords=["F", "C"], lead=[R, R], p2="arp", bass="bounce",
                   drums=". . . . . . . . k . . h s . h h"),
        A=dict(
            chords=["F", "Am", "Bb", "C", "Dm", "Bb", "Gm", "C"],
            lead=["A5 - - - C6 - - - F6 - - - E6 - C6 -",
                  "E6 - - - - - C6 - A5 - - - . . . .",
                  "D6 - - - - - Bb5 - F5 - - - D6 - F6 -",
                  "E6 - - - - - - - G5 - - - C6 - - -",
                  "F6 - - - E6 - D6 - A5 - - - D6 - - -",
                  "F6 - - - D6 - - - Bb5 - - - F5 - - -",
                  "G5 - - - Bb5 - - - D6 - - - C6 - Bb5 -",
                  "C6 - - - - - - - E5 - - - G5 - - -"],
            p2="arp", bass="bounce", drums="k . . h s . . h k . h . s . . h"),
        A2=dict(base="A",
            chords=["F", "Am", "Bb", "C", "Dm", "Bb", "Gm|C", "F"],
            lead=["A5 - - - C6 - - - F6 - - - E6 - C6 -",
                  "E6 - - - - - C6 - A5 - - - . . . .",
                  "D6 - - - - - Bb5 - F5 - - - D6 - F6 -",
                  "E6 - - - - - - - G5 - - - C6 - - -",
                  "A6 - - - G6 - F6 - D6 - - - A5 - D6 -",
                  "F6 - - - - - D6 - Bb5 - - - D6 - F6 -",
                  "G6 - - - F6 - D6 - E6 - - - C6 - - -",
                  "F6 - - - - - - - . . . . C6 - - -"],
            p2="echo"),
        B=dict(
            chords=["Dm", "Dm", "Bb", "C", "Dm", "Am", "Bb", "A7"],
            lead=["D6 - - A5 - - F5 - - - A5 - D6 - - -",
                  "F6 - - E6 - - D6 - - - A5 - - - . .",
                  "D6 - - Bb5 - - F5 - - - Bb5 - D6 - F6 -",
                  "E6 - - - - - G6 - - - E6 - C6 - - -",
                  "F6 - - D6 - - A5 - - - D6 - F6 - A6 -",
                  "G6 - - - E6 - - - C6 - - - E6 - - -",
                  "F6 - - - D6 - - - Bb5 - - - D6 - F6 -",
                  "E6 - - - - - - - C#6 - - - A5 - - -"],
            p2="chip", chip="x . . x . . x . . x . . x . . .", lead_duty=0.25, bass="syncop",
            drums="k . h . s . h k . k h . s . h ."),
    ),
    form=["intro", "A", "A2", "B"],
)

# Neo Metal Club: D minor, 150 BPM. A hammering hook, a Neapolitan Eb, a heroic F major answer,
# and long notes over a galloping bass before it starts again.
SONGS["club_metal"] = dict(
    bpm=150, key=("D", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.08, floor=8),
    bass=dict(table="tri"),
    fill="s s s . s s t t",
    sections=dict(
        intro=dict(intro=True, chords=["Dm", "Dm"],
                   lead=[R, "D5 . D5 . D5 . F5 . G5 . A5 . C6 . D6 ."],
                   p2="arp", bass="drive", drums="k . h . k . h . k . k . s s s s"),
        A=dict(
            chords=["Dm", "Dm", "Bb", "C", "Dm", "Dm", "Eb", "A7"],
            lead=["D6 - . D6 - . A5 - C6 - . D6 - . F6 -",
                  "E6 - - - D6 - - - A5 - - - . . . .",
                  "D6 - . D6 - . Bb5 - F5 - . Bb5 - . D6 -",
                  "C6 - - - E6 - - - G6 - - - E6 - - -",
                  "F6 - . F6 - . D6 - A5 - . D6 - . F6 -",
                  "A6 - - - G6 - F6 - E6 - - - D6 - - -",
                  "Eb6 - - - - - Bb5 - G5 - - - Bb5 - Eb6 -",
                  "C#6 - - - - - - - E6 - - - A5 - - -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", bass="drive",
            drums="k . h k s . h . k . h k s . h h"),
        A2=dict(base="A",
            chords=["Dm", "Dm", "Bb", "C", "Dm", "Dm", "Eb|A7", "Dm"],
            lead=["D6 - . D6 - . A5 - C6 - . D6 - . F6 -",
                  "E6 - - - D6 - - - A5 - - - . . . .",
                  "D6 - . D6 - . Bb5 - F5 - . Bb5 - . D6 -",
                  "C6 - - - E6 - - - G6 - - - E6 - - -",
                  "A6 - . A6 - . F6 - D6 - . F6 - . A6 -",
                  "Bb6 - - - A6 - G6 - F6 - - - E6 - - -",
                  "G6 - - - Eb6 - - - E6 - - - C#6 - - -",
                  "D6 - - - - - - - . . . . . . . ."],
            p2="harm"),
        B=dict(
            chords=["F", "C", "Bb", "F", "Gm", "Dm", "Eb", "A7"],
            lead=["A5 - - - C6 - F6 - - - E6 - F6 - A6 -",
                  "G6 - - - - - E6 - C6 - - - . . . .",
                  "F6 - - - D6 - Bb5 - - - D6 - F6 - - -",
                  "A6 - - - - - - - F6 - - - C6 - - -",
                  "Bb6 - - - G6 - - - D6 - - - G6 - - -",
                  "A6 - - - F6 - - - D6 - - - A5 - - -",
                  "G6 - - - Eb6 - - - Bb5 - - - G5 - - -",
                  "A5 - - - C#6 - - - E6 - - - A6 - - -"],
            p2="echo", lead_duty=0.25, bass="octave", drums="k . h . s . h . k . h . s . h k"),
        C=dict(
            chords=["Dm", "C", "Bb", "A7", "Dm", "C", "Bb", "A7"],
            lead=["D6 - - - - - - - - - - - A5 - - -",
                  "E6 - - - - - - - - - - - G5 - - -",
                  "F6 - - - - - - - D6 - - - Bb5 - - -",
                  "E6 - - - - - - - C#6 - - - A5 - - -",
                  "A6 - - - - - - - - - - - F6 - - -",
                  "G6 - - - - - - - - - - - E6 - - -",
                  "F6 - - - - - - - D6 - - - F6 - - -",
                  "E6 - - - - - - - C#6 - - - E6 - - -"],
            p2="arp", bass="gallop", drums="k . h . S . h . k . h k S . h ."),
    ),
    form=["intro", "A", "A2", "B", "C"],
)

# Neo Flying Club: D major, 160 BPM. Wide leaps that climb like a glider, a galloping bass, and a
# minor-tinged middle that drops and soars back.
SONGS["club_flying"] = dict(
    bpm=160, key=("D", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.09, floor=8),
    bass=dict(table="tri"),
    fill="s . s s t . t t",
    sections=dict(
        intro=dict(intro=True, chords=["D", "A"],
                   lead=["A5 - - - D6 - - - F#6 - - - A6 - - -",
                         "G6 - - - F#6 - - - E6 - - - . . . ."],
                   p2="arp", bass="octave", drums=". . . . . . . . k . h . s s s s"),
        A=dict(
            chords=["D", "A", "Bm", "G", "D", "A", "G", "A"],
            lead=["F#6 - - - - - D6 - A5 - - - D6 - F#6 -",
                  "E6 - - - - - C#6 - A5 - - - E5 - - -",
                  "D6 - - - F#6 - - - B6 - - - A6 - F#6 -",
                  "G6 - - - - - D6 - B5 - - - . . . .",
                  "A6 - - - F#6 - - - D6 - E6 - F#6 - A6 -",
                  "E6 - - - - - - - C#6 - E6 - A6 - - -",
                  "B6 - - - A6 - G6 - D6 - - - G6 - B6 -",
                  "A6 - - - - - - - E6 - - - C#6 - - -"],
            p2="echo", bass="gallop", drums="k . h k s . h . k . h k s . h h"),
        A2=dict(base="A",
            chords=["D", "A", "Bm", "G", "D", "A", "G|A", "D"],
            lead=["F#6 - - - - - D6 - A5 - - - D6 - F#6 -",
                  "E6 - - - - - C#6 - A5 - - - E5 - - -",
                  "D6 - - - F#6 - - - B6 - - - A6 - F#6 -",
                  "G6 - - - - - D6 - B5 - - - . . . .",
                  "A6 - - - D6 - - - F#6 - - - A6 - - -",
                  "G6 - - - E6 - - - C#6 - - - E6 - - -",
                  "D6 - - - G6 - B6 - C#6 - E6 - A6 - - -",
                  "D6 - - - - - - - . . . . A5 - D6 -"],
            p2="harm"),
        B=dict(
            chords=["Em", "A", "F#m", "Bm", "G", "D", "Em", "A7"],
            lead=["G5 - - B5 - - E6 - - - D6 - B5 - - -",
                  "C#6 - - - E6 - - - A6 - - - G6 - E6 -",
                  "F#6 - - C#6 - - A5 - - - C#6 - F#6 - - -",
                  "D6 - - - - - - - B5 - - - F#5 - - -",
                  "G5 - - B5 - - D6 - - - G6 - B6 - - -",
                  "A6 - - - - - F#6 - D6 - - - A5 - - -",
                  "B5 - - - E6 - - - G6 - - - B6 - - -",
                  "A6 - - - - - - - G6 - E6 - C#6 - A5 -"],
            p2="chip", chip="x . . x . . x . x . . x . x . .", lead_duty=0.25, bass="octave",
            drums="k . h . s . h . k . h . s . h k"),
    ),
    form=["intro", "A", "A2", "B"],
)

# =============================================================================================
# Club master duel: C minor, 178 BPM. A stabbing repeated-note hook, a Neapolitan Db that makes
# it feel bigger, a heroic Eb major answer, and a section that slides down through Fm and Db.
# =============================================================================================
RETIRED["master"] = dict(
    bpm=178, key=("C", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.07, floor=8),
    bass=dict(table="saw"),
    fill="S . s s S s t t",
    sections=dict(
        intro=dict(intro=True, 
            chords=["Cm", "Cm", "Ab", "G"],
            lead=[R, R, ". . . . . . . . G4 - C5 - Eb5 - G5 -", "B5 - - - - - - - . . . . . . . ."],
            p2="arp", bass="drive", drums="K . h . K . h . K . h . S . S S"),
        A=dict(
            chords=["Cm", "Ab", "Fm", "G7", "Cm", "Ab", "Db", "G7"],
            lead=["G5 - G5 - Ab5 - G5 - - - Eb5 - - - C5 -",
                  "Eb5 - - - - - C5 - Ab4 - - - C5 - Eb5 -",
                  "F5 - F5 - G5 - Ab5 - - - C6 - - - Ab5 -",
                  "B5 - - - - - - - G5 - F5 - D5 - B4 -",
                  "G5 - G5 - Ab5 - G5 - - - C6 - - - Eb6 -",
                  "C6 - - - - - Ab5 - Eb5 - - - Ab5 - C6 -",
                  "Db6 - - - - - F5 - Ab5 - - - Db6 - F6 -",
                  "D6 - - - - - - - B5 - - - G5 - F5 -"],
            p2="echo", bass="drive", drums="K . h k S . h k K . h k S . h h"),
        A2=dict(
            chords=["Cm", "Ab", "Fm", "G7", "Cm", "Ab", "Db|G7", "Cm"],
            lead=["G5 - G5 - Ab5 - G5 - - - Eb5 - - - C5 -",
                  "Eb5 - - - - - C5 - Ab4 - - - C5 - Eb5 -",
                  "F5 - F5 - G5 - Ab5 - - - C6 - - - Ab5 -",
                  "B5 - - - D6 - - - F6 - - - G6 - - -",
                  "Eb6 - - - - - D6 - C6 - - - G5 - - -",
                  "Ab5 - - - C6 - - - Eb6 - - - D6 - C6 -",
                  "Db6 - - - - - - - B5 - - - D6 - - -",
                  "C6 - - - - - - - - - - - . . . ."],
            p2="harm", bass="drive", drums="K . h k S . h k K . h k S . h h"),
        B=dict(
            chords=["Eb", "Bb", "Cm", "Ab", "Eb", "Bb", "Ab", "G"],
            lead=["G5 - - - - - Bb5 - Eb6 - - - D6 - Bb5 -",
                  "F5 - - - - - - - D5 - F5 - Bb5 - - -",
                  "C6 - - - - - Eb6 - G6 - - - F6 - Eb6 -",
                  "Eb6 - - - - - - - C6 - - - Ab5 - - -",
                  "G5 - - - Bb5 - - - Eb6 - - - G6 - - -",
                  "F6 - - - - - - - D6 - - - Bb5 - - -",
                  "C6 - - - Eb6 - - - Ab6 - - - G6 - F6 -",
                  "G6 - - - - - - - D6 - - - B5 - - -"],
            p2="chip", chip="x . x . . x . x x . x . . x . x", lead_duty=0.25,
            bass="gallop", drums="K . h k S . h . K . h k S . h k"),
        C=dict(
            chords=["Fm", "Cm", "Fm", "Cm", "Ab", "Db", "G", "G7b9"],
            lead=["Ab5 - - - G5 - - - F5 - - - C5 - - -",
                  "Eb5 - - - D5 - - - C5 - - - G4 - - -",
                  "Ab5 - - - C6 - - - F6 - - - Eb6 - - -",
                  "D6 - - - C6 - - - G5 - - - Eb5 - - -",
                  "C6 - - - - - Eb6 - Ab6 - - - G6 - Eb6 -",
                  "F6 - - - - - Db6 - Ab5 - - - F5 - - -",
                  "B5 - - - D6 - - - G6 - - - F6 - - -",
                  "Ab6 - - - - - - - G6 - F6 - D6 - B5 -"],
            p2="harm", bass="syncop", drums="K . h . S . h . K . h . S . h h"),
        A3=dict(base="A", p2="arp", bass="gallop", drums="K . h k S . h k K . h k S . h h"),
    ),
    form=["intro", "A", "A2", "B", "C", "A3"],
)

# =============================================================================================
# Colorless Club duel (Neo): D minor, 160 BPM. The old-handheld "trainer on the road" feel the
# script asks for: a thin 12.5% lead, a racing arpeggio intro, a hook that keeps falling back to D,
# and an F major answer that climbs. Original melodies.
# =============================================================================================
SONGS["retro_duel"] = dict(
    bpm=160, key=("D", "minor"), swing=0.0,
    lead=dict(duty=0.125, vol=12, per=0.08, floor=8),
    bass=dict(table="tri"),
    fill="s s . s t . t t",
    sections=dict(
        intro=dict(intro=True,
            chords=["Dm", "A7"],
            lead=["D5 . F5 . A5 . D6 . F5 . A5 . D6 . F6 .",
                  "E6 - - - - - - - C#6 - - - A5 - - -"],
            p2="arp", bass="drive", drums="k . h . k . h . k . h . s . s s"),
        A=dict(
            chords=["Dm", "Bb", "C", "A7", "Dm", "Bb", "Gm", "A7"],
            lead=["D5 - - A4 - - D5 - F5 - E5 - D5 - C5 -",
                  "D5 - - - Bb4 - - - F4 - Bb4 - D5 - F5 -",
                  "E5 - - C5 - - E5 - G5 - F5 - E5 - D5 -",
                  "C#5 - - - - - - - A4 - C#5 - E5 - G5 -",
                  "F5 - - D5 - - F5 - A5 - G5 - F5 - E5 -",
                  "D5 - - - - - F5 - Bb5 - - - A5 - F5 -",
                  "G5 - - - Bb5 - - - A5 - G5 - F5 - E5 -",
                  "E5 - - - - - - - C#5 - - - A4 - - -"],
            p2="echo", bass="drive", drums="k . h k s . h . k . h k s . h h"),
        B=dict(
            chords=["F", "C", "Dm", "Bb", "F", "C", "Bb", "A7"],
            lead=["A5 - - - F5 - A5 - C6 - - - A5 - F5 -",
                  "G5 - - - - - E5 - C5 - - - E5 - G5 -",
                  "F5 - - - D5 - F5 - A5 - - - D6 - - -",
                  "D6 - - - C6 - Bb5 - - - F5 - - - . .",
                  "A5 - - - C6 - - - F6 - - - E6 - C6 -",
                  "E6 - - - - - - - C6 - D6 - E6 - - -",
                  "D6 - - - - - Bb5 - F5 - - - Bb5 - D6 -",
                  "C#6 - - - - - - - E5 - - - A5 - C#6 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", bass="octave",
            drums="k . h . s . h . k . h . s . h k"),
    ),
    form=["intro", "A", "B"],
)

# =============================================================================================
# Colorless Club Leader (Neo): G minor, 170 BPM. The old-handheld "gym leader" feel: a proud
# leaping hook over a galloping bass, then a Bb major section that rises to a high Bb and lands on
# D to start again. Original melodies.
# =============================================================================================
SONGS["retro_master"] = dict(
    bpm=170, key=("G", "minor"), swing=0.0,
    lead=dict(duty=0.125, vol=12, per=0.07, floor=8),
    bass=dict(table="saw"),
    fill="S . s s S s t t",
    sections=dict(
        intro=dict(intro=True,
            chords=["Gm", "D"],
            lead=[R, "D5 - - - - - - - F#5 - A5 - D6 - - -"],
            p2="arp", bass="drive", drums="K . h . K . h . K . h . S . S S"),
        A=dict(
            chords=["Gm", "Eb", "F", "D7", "Gm", "Eb", "Cm|D7", "Gm"],
            lead=["G5 - - D5 - - G5 - Bb5 - - A5 - G5 - -",
                  "G5 - - - Eb5 - - - Bb4 - Eb5 - G5 - Bb5 -",
                  "A5 - - - F5 - - - C5 - F5 - A5 - C6 -",
                  "F#5 - - - - - - - D5 - F#5 - A5 - C6 -",
                  "D6 - - Bb5 - - D6 - G6 - - F6 - D6 - -",
                  "Eb6 - - - - - Bb5 - G5 - - - Eb5 - G5 -",
                  "C6 - - - Eb6 - - - D6 - - - A5 - F#5 -",
                  "G5 - - - - - - - . . . . D5 - G5 -"],
            p2="echo", bass="gallop", drums="K . h k S . h k K . h k S . h h"),
        B=dict(
            chords=["Bb", "F", "Gm", "Eb", "Bb", "F", "Eb", "D"],
            lead=["D6 - - - F6 - - - Bb6 - - - A6 - F6 -",
                  "C6 - - - - - A5 - F5 - - - A5 - C6 -",
                  "D6 - - - Bb5 - - - G5 - - - D6 - - -",
                  "Eb6 - - - - - - - G6 - - - F6 - Eb6 -",
                  "F6 - - - D6 - - - Bb5 - - - D6 - F6 -",
                  "A6 - - - - - - - F6 - G6 - A6 - - -",
                  "G6 - - - - - Eb6 - Bb5 - - - G5 - - -",
                  "F#5 - - - A5 - - - D6 - - - F#6 - - -"],
            p2="harm", bass="drive", drums="K . h k S . h . K . h k S . h k"),
    ),
    form=["intro", "A", "B"],
)

# =============================================================================================
# The Dark Club dance floor: A minor, 118 BPM disco. Kick on every beat, open hats on the
# off-beats, an octave-jumping bass and a bouncy syncopated hook. Original melodies.
# =============================================================================================
SONGS["dance"] = dict(
    bpm=118, key=("A", "minor"), swing=0.0,
    lead=dict(duty=0.25, vol=12, per=0.1, floor=7),
    bass=dict(table="tri"),
    fill="k . s s k s s s",
    sections=dict(
        A=dict(
            chords=["Am7", "Dm7", "G", "C", "Fmaj7", "Dm7", "E7", "E7"],
            lead=["A5 - . A5 . C6 - . A5 . G5 - E5 - . .",
                  "F5 - . F5 . A5 - . F5 . E5 - D5 - . .",
                  "D5 - . G5 . B5 - . D6 - - - B5 - . .",
                  "C6 - - - G5 - - - E5 - G5 - C6 - - -",
                  "A5 - . A5 . C6 - . E6 - - - D6 - C6 -",
                  "D6 - - - A5 - - - F5 - - - A5 - - -",
                  "B5 - - - G#5 - - - E5 - - - G#5 - B5 -",
                  "D6 - - - - - - - B5 - - - G#5 - - -"],
            p2="chip", chip=". . x . . . x . . . x . . . x .", bass="octave",
            drums="k . h o k . h o k . h o k . h o"),
        B=dict(
            chords=["Fmaj7", "G", "Em7", "Am7", "Fmaj7", "G", "E7", "E7"],
            lead=["C6 - - - A5 - - - F5 - A5 - C6 - E6 -",
                  "D6 - - - B5 - - - G5 - - - B5 - D6 -",
                  "E6 - - - - - B5 - G5 - - - E5 - G5 -",
                  "A5 - - - - - - - C6 - - - E6 - - -",
                  "F6 - - - E6 - - - C6 - - - A5 - - -",
                  "B5 - - - D6 - - - G6 - - - F6 - - -",
                  "E6 - - - - - - - D6 - C6 - B5 - G#5 -",
                  "B5 - - - - - - - . . . . E5 - G#5 -"],
            p2="echo", bass="octave", drums="k . h o k . h o k . h o k . h o"),
    ),
    form=["A", "B"],
)

# =============================================================================================
# The FF Base: E minor, 100 BPM. Creeping and cold: a Phrygian half step (E-F) in the bass, the
# melody hangs on long notes and slips down by semitones; the B section climbs over C and D
# and drops back on B7. Original.
# =============================================================================================
SONGS["ff_base"] = dict(
    bpm=100, key=("E", "minor"), swing=0.0,
    lead=dict(duty=0.25, vol=11, per=0.12, floor=6),
    bass=dict(table="tri"),
    fill="s . . s . s s s",
    sections=dict(
        A=dict(
            chords=["Em", "F", "Em", "F", "Am", "F", "B7", "Em"],
            lead=["E5 - - - - - - - G5 - - - F#5 - - -",
                  "F5 - - - - - - - A5 - - - C6 - - -",
                  "B5 - - - - - G5 - E5 - - - - - . .",
                  "F5 - - - E5 - - - C5 - - - A4 - - -",
                  "A5 - - - - - C6 - E6 - - - D6 - C6 -",
                  "C6 - - - - - A5 - F5 - - - - - . .",
                  "D#5 - - - F#5 - - - A5 - - - B5 - - -",
                  "G5 - - - F#5 - - - E5 - - - . . . ."],
            p2="echo", bass="march", drums="k . . . s . . . k . k . s . . h"),
        B=dict(
            chords=["C", "D", "Bm", "Em", "C", "D", "B7", "B7"],
            lead=["E6 - - - - - C6 - G5 - - - C6 - E6 -",
                  "F#6 - - - - - D6 - A5 - - - D6 - F#6 -",
                  "D6 - - - - - B5 - F#5 - - - B5 - D6 -",
                  "E6 - - - - - - - . . . . G5 - B5 -",
                  "C6 - - - - - E6 - G6 - - - F#6 - E6 -",
                  "D6 - - - - - - - A5 - - - F#5 - D5 -",
                  "D#5 - - - - - - - F#5 - - - A5 - - -",
                  "B5 - - - - - - - . . . . A5 - F#5 -"],
            p2="arp", bass="octave", drums="k . h . s . h . k . h k s . h ."),
    ),
    form=["A", "B"],
)

# =============================================================================================
# The FF leader's duel: B minor, 176 BPM. An alarm-like intro of stabbing octaves, a
# driving A section that circles B-D-F#, and a B section that breaks into G and A before the
# Phrygian C pulls it back down. Original.
# =============================================================================================
SONGS["ff_leader"] = dict(
    bpm=176, key=("B", "minor"), swing=0.0,
    lead=dict(duty=0.125, vol=12, per=0.07, floor=8),
    bass=dict(table="saw"),
    fill="S s S s S s t t",
    sections=dict(
        intro=dict(intro=True,
            chords=["Bm", "C"],
            lead=["B5 . B4 . B5 . B4 . B5 . B4 . D6 - C6 -",
                  "C6 . C5 . C6 . C5 . E6 - - - F#6 - - -"],
            p2="arp", bass="drive", drums="K . K . K . K . K . K . S S S S"),
        A=dict(
            chords=["Bm", "G", "C", "F#7", "Bm", "G", "Em|F#7", "Bm"],
            lead=["B5 - - F#5 - - B5 - D6 - - C#6 - B5 - -",
                  "B5 - - - G5 - - - D5 - G5 - B5 - D6 -",
                  "C6 - - - E6 - - - G6 - - - E6 - C6 -",
                  "A#5 - - - - - - - F#5 - A#5 - C#6 - E6 -",
                  "F#6 - - D6 - - F#6 - B6 - - A6 - F#6 - -",
                  "G6 - - - - - D6 - B5 - - - G5 - B5 -",
                  "E6 - - - G6 - - - F#6 - - - C#6 - A#5 -",
                  "B5 - - - - - - - . . . . F#5 - B5 -"],
            p2="echo", bass="gallop", drums="K . h k S . h k K . h k S . h h"),
        B=dict(
            chords=["G", "A", "F#m", "Bm", "G", "A", "C", "F#7"],
            lead=["D6 - - - G6 - - - B6 - - - A6 - G6 -",
                  "E6 - - - - - C#6 - A5 - - - C#6 - E6 -",
                  "F#6 - - - - - - - C#6 - D6 - E6 - - -",
                  "D6 - - - B5 - - - F#5 - - - B5 - D6 -",
                  "G6 - - - - - - - B6 - - - A6 - G6 -",
                  "A6 - - - E6 - - - C#6 - - - A5 - - -",
                  "G6 - - - - - E6 - C6 - - - E6 - G6 -",
                  "F#6 - - - E6 - - - C#6 - - - A#5 - - -"],
            p2="harm", bass="drive", drums="K . h k S . h . K . h k S . h k"),
    ),
    form=["intro", "A", "B"],
)

# =============================================================================================
# Jingles (they do not loop; each ends on a held chord).
# =============================================================================================
# =============================================================================================
# Pokemon Dome: C minor, 112 BPM, a slow march. Long notes over Ab and Eb for the hall, a B
# section that rises through Bb and Gm and lands on G to call the theme back.
# =============================================================================================
SONGS["dome"] = dict(
    bpm=112, key=("C", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.12, floor=7),
    bass=dict(table="tri"),
    fill="s . s . s s t t",
    sections=dict(
        A=dict(
            chords=["Cm", "Ab", "Eb", "Bb", "Cm", "Ab", "Fm|G", "Cm"],
            lead=["C5 - - - G5 - - - Eb5 - D5 - C5 - G4 -",
                  "Ab4 - - - C5 - Eb5 - Ab5 - - - G5 - F5 -",
                  "G5 - - - - - Bb5 - G5 - Eb5 - - - Bb4 -",
                  "D5 - - - F5 - - - Bb5 - - - - - . .",
                  "C6 - - - G5 - - - Eb5 - D5 - C5 - Eb5 -",
                  "F5 - - - Eb5 - D5 - C5 - - - Ab5 - - -",
                  "G5 - F5 - Eb5 - D5 - B4 - - - D5 - F5 -",
                  "Eb5 - - - D5 - - - C5 - - - . . G4 -"],
            p2="harm", bass="march", drums="k . . k s . . . k . k . s . . ."),
        B=dict(
            chords=["Ab", "Bb", "Gm", "Cm", "Ab", "Bb", "G", "G7"],
            lead=["Ab5 - - - Ab5 - G5 - Ab5 - - - C6 - - -",
                  "Bb5 - - - - - F5 - D5 - F5 - Bb5 - - -",
                  "G5 - - - Bb5 - - - D6 - - - C6 - Bb5 -",
                  "C6 - - - - - Bb5 - G5 - - - Eb5 - - -",
                  "Ab5 - - - C6 - - - Eb6 - - - D6 - C6 -",
                  "D6 - - - - - Bb5 - F5 - - - D6 - - -",
                  "B5 - - - D6 - - - G6 - - - F6 - D6 -",
                  "B5 - - - - - - - G5 - A5 - B5 - D6 -"],
            p2="arp", lead_duty=0.25, bass="octave", drums="k . h k s . h . k . h k s . s s"),
        A2=dict(
            base="A", p2="echo", bass="gallop", drums="k . h k s . h . k . h k s . h ."),
    ),
    form=["A", "B", "A2"],
)

# =============================================================================================
# Credits: F major, 128 BPM. A warm, looking-back tune: the melody walks down from C6 over
# F-C-Dm-Bb, a B section that opens up through Am and Gm, then the theme once more with the
# harmony underneath.
# =============================================================================================
SONGS["credits"] = dict(
    bpm=128, key=("F", "major"), swing=0.1,
    lead=dict(duty=0.5, vol=12, per=0.11, floor=7),
    bass=dict(table="tri"),
    fill="s . s s t . t t",
    sections=dict(
        intro=dict(intro=True,
            chords=["F", "C"],
            lead=["C5 . F5 . A5 . C6 - - - A5 - C6 - F6 -",
                  "E6 - - - - - - - . . . . . . . ."],
            p2="arp", bass="half", drums="k . . . s . . . k . . . s . s s"),
        A=dict(
            chords=["F", "C", "Dm", "Bb", "F", "C", "Bb|C", "F"],
            lead=["A5 - - - C6 - - - A5 - G5 - F5 - - -",
                  "E5 - - - G5 - - - C6 - - - Bb5 - A5 -",
                  "A5 - - - F5 - - - D5 - F5 - A5 - D6 -",
                  "D6 - - - C6 - - - Bb5 - A5 - G5 - - -",
                  "A5 - - - C6 - - - F6 - - - E6 - D6 -",
                  "C6 - - - - - Bb5 - A5 - G5 - E5 - - -",
                  "F5 - G5 - A5 - Bb5 - G5 - - - E5 - - -",
                  "F5 - - - - - - - . . C5 - F5 - A5 -"],
            p2="echo", bass="bounce", drums="k . h . s . h . k . h k s . h ."),
        B=dict(
            chords=["Bb", "C", "Am", "Dm", "Gm", "C", "F|Dm", "Gm|C"],
            lead=["D6 - - - - - C6 - Bb5 - - - F5 - - -",
                  "E6 - - - - - D6 - C6 - - - G5 - - -",
                  "C6 - - - E6 - - - A5 - - - C6 - E6 -",
                  "F6 - - - - - E6 - D6 - - - A5 - - -",
                  "Bb5 - - - D6 - - - G6 - - - F6 - E6 -",
                  "E6 - - - - - - - C6 - D6 - E6 - G6 -",
                  "F6 - - - E6 - - - D6 - - - C6 - A5 -",
                  "Bb5 - - - A5 - - - G5 - - - C6 - - -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", lead_duty=0.25,
            bass="walk", drums="k . h . s . h . k . h . s . h h"),
        A2=dict(
            base="A", p2="harm", bass="octave", drums="k . h k s . h . k . h k s . h ."),
    ),
    form=["intro", "A", "B", "A2"],
)

# =============================================================================================
# Rolando's theme (Part C): D major, 132 BPM, a cocky little march. The melody struts up the
# triad, overshoots and lands on a proud held note; the B section shows off in B minor. Original.
# =============================================================================================
SONGS["rolando"] = dict(
    bpm=132, key=("D", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.1, floor=7),
    bass=dict(table="tri"),
    fill="s . s . s s s s",
    sections=dict(
        A=dict(
            chords=["D", "G", "D", "A7", "D", "G", "Em|A7", "D"],
            lead=["D5 - . D5 F#5 - . F#5 A5 - - - D6 - - -",
                  "B5 - - - G5 - - - D5 - - - G5 - B5 -",
                  "A5 - . A5 F#5 - . F#5 D5 - - - F#5 - A5 -",
                  "G5 - - - E5 - - - C#5 - - - A4 - - -",
                  "D5 - . D5 F#5 - . F#5 A5 - - - D6 - E6 -",
                  "F#6 - - - D6 - - - B5 - - - G5 - - -",
                  "E5 - - - G5 - - - C#6 - - - E6 - - -",
                  "D6 - - - - - - - . . A5 - D6 - . ."],
            p2="echo", bass="march", drums="k . h . s . h . k . h . s . h h"),
        B=dict(
            chords=["Bm", "G", "A", "D", "Bm", "G", "Em", "A7"],
            lead=["B5 - - - D6 - - - F#6 - - - D6 - B5 -",
                  "G5 - - - B5 - - - D6 - - - B5 - G5 -",
                  "A5 - - - C#6 - - - E6 - - - C#6 - A5 -",
                  "F#5 - - - - - - - D5 - - - F#5 - A5 -",
                  "B5 - - - D6 - - - F#6 - - - B6 - - -",
                  "G6 - - - - - D6 - B5 - - - G5 - - -",
                  "E6 - - - G6 - - - E6 - - - B5 - - -",
                  "A5 - - - C#6 - - - E6 - - - G6 - - -"],
            p2="harm", bass="octave", drums="k . h k s . h . k . h k s . s s"),
    ),
    form=["A", "B"],
)

SONGS["duel_start"] = dict(
    bpm=150, key=("E", "minor"), loop=False,
    lead=dict(duty=0.5, vol=13, per=0.1, floor=7), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["Em", "B7"],
        lead=["E5 . G5 . B5 . E6 - - - D6 - B5 - - -", "D#6 - - - - - - - - - - - . . . ."],
        p2="harm", bass="octave", drums="k . . . s . . . k . s . s s s s")),
    form=["J"])

SONGS["victory"] = dict(
    bpm=140, key=("C", "major"), loop=False,
    lead=dict(duty=0.5, vol=13, per=0.12, floor=7), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["C", "G", "F|G", "C"],
        lead=["G5 . G5 . G5 . E5 - G5 - - - C6 - - -",
              "B5 - - - A5 - G5 - A5 - - - D6 - - -",
              "C6 - - - E6 - - - G6 - - - E6 - G6 -",
              "C7 - - - - - - - - - - - . . . ."],
        p2="harm", bass="bounce", drums="k . h . s . h . k . h . s . s s")),
    form=["J"])

SONGS["defeat"] = dict(
    bpm=88, key=("A", "minor"), loop=False,
    lead=dict(duty=0.25, vol=11, per=0.14, floor=5), bass=dict(table="soft"), fill=None,
    sections=dict(J=dict(
        chords=["Am", "F|E", "Am"],
        lead=["E5 - - - D5 - - - C5 - - - B4 - - -",
              "A4 - - - C5 - - - B4 - - - G#4 - - -",
              "A4 - - - - - - - - - - - . . . ."],
        p2="harm", bass="half", drums=R)),
    form=["J"])

SONGS["medal"] = dict(
    bpm=126, key=("Eb", "major"), loop=False,
    lead=dict(duty=0.5, vol=13, per=0.12, floor=7), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["Eb", "Ab|Bb", "Eb|Bb", "Eb"],
        lead=["Bb4 . Eb5 . G5 . Bb5 - - - G5 - Bb5 - - -",
              "C6 - - - - - Ab5 - F5 - - - D5 - Bb4 -",
              "Eb5 - - - G5 - - - Bb5 - - - D6 - - -",
              "Eb6 - - - - - - - - - - - . . . ."],
        p2="harm", bass="bounce", drums="k . . . s . . . k . h . s . s s")),
    form=["J"])

SONGS["booster"] = dict(
    bpm=150, key=("G", "major"), loop=False,
    lead=dict(duty=0.25, vol=12, per=0.1, floor=6), bass=dict(table="tri"), fill=None,
    sections=dict(J=dict(
        chords=["G", "G"],
        lead=["G5 . B5 . D6 . G6 - - - - - - - . .", R],
        p2="arp", bass="half", drums="m . m . m . s . . . . . . . . .")),
    form=["J"])


# =============================================================================================
# 2026-12-15: the user found the 164 BPM duel theme too fast and grating, and the lab theme
# annoying, and every island club shared one theme. New pieces below.
# =============================================================================================

# Duel: D minor, 132 BPM. Steadier: a hook of long notes over a syncopated bass, a lift to the
# relative major, and a darker turn through Gm and E7 before the loop.
SONGS["duel"] = dict(
    bpm=132, key=("D", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=11, per=0.1, floor=7),
    bass=dict(table="tri"),
    fill="s . s . s s t t",
    sections=dict(
        intro=dict(intro=True, chords=["Dm", "A7"], lead=[R, R], p2="arp", bass="syncop",
                   drums="k . h . s . h . k . h . s . s s"),
        A=dict(
            chords=["Dm", "Bb", "C", "A7", "Dm", "Bb", "Gm", "A7"],
            lead=["D5 - - - A4 - D5 - F5 - - - E5 - D5 -",
                  "F5 - - - - - D5 - Bb4 - - - D5 - F5 -",
                  "E5 - - - C5 - E5 - G5 - - - F5 - E5 -",
                  "C#5 - - - - - - - A4 - C#5 - E5 - - -",
                  "F5 - - - D5 - F5 - A5 - - - G5 - F5 -",
                  "D5 - - - - - F5 - Bb5 - - - A5 - F5 -",
                  "G5 - - - Bb5 - - - A5 - G5 - F5 - E5 -",
                  "E5 - - - - - - - C#5 - - - A4 - - -"],
            p2="echo", bass="syncop", drums="k . h . s . h k . k h . s . h ."),
        A2=dict(base="A",
            chords=["Dm", "Bb", "C", "A7", "Dm", "Bb", "Gm|A7", "Dm"],
            lead=["D5 - - - A4 - D5 - F5 - - - E5 - D5 -",
                  "F5 - - - - - D5 - Bb4 - - - D5 - F5 -",
                  "E5 - - - C5 - E5 - G5 - - - F5 - E5 -",
                  "C#5 - - - - - - - A4 - C#5 - E5 - - -",
                  "A5 - - - F5 - A5 - D6 - - - C6 - A5 -",
                  "Bb5 - - - - - D6 - F6 - - - E6 - D6 -",
                  "C6 - - - Bb5 - A5 - G5 - - - C#6 - - -",
                  "D6 - - - - - - - - - - - . . . ."],
            p2="harm"),
        B=dict(
            chords=["F", "C", "Dm", "Bb", "F", "C", "Bb", "A7"],
            lead=["A5 - - - C6 - - - F6 - - - E6 - C6 -",
                  "G5 - - - - - - - E5 - G5 - C6 - - -",
                  "A5 - - - - - F5 - D5 - - - F5 - A5 -",
                  "Bb5 - - - A5 - - - F5 - - - D5 - - -",
                  "C6 - - - A5 - C6 - F6 - - - G6 - A6 -",
                  "G6 - - - - - E6 - C6 - - - E6 - G6 -",
                  "F6 - - - D6 - - - Bb5 - - - F5 - - -",
                  "E5 - - - G5 - - - C#6 - - - E6 - - -"],
            p2="arp", lead_duty=0.25, bass="octave", drums="k . h . s . h . k . h . s . h ."),
        C=dict(
            chords=["Gm", "Dm", "Bb", "A", "Gm", "Dm", "E7", "A7"],
            lead=["Bb5 - - - - - - - G5 - - - D5 - - -",
                  "F5 - - - - - - - A5 - - - D6 - - -",
                  "D6 - - - - - C6 - Bb5 - - - F5 - - -",
                  "E5 - - - - - - - C#5 - E5 - A5 - - -",
                  "G5 - - - Bb5 - - - D6 - - - C6 - Bb5 -",
                  "A5 - - - - - - - F5 - A5 - D6 - - -",
                  "E5 - - - G#5 - - - B5 - - - D6 - - -",
                  "C#6 - - - - - - - E6 - - - A5 - - -"],
            p2="echo", echo=2, bass="walk", drums="k . . . s . . . k . h . s . . ."),
    ),
    form=["intro", "A", "A2", "B", "C"],
)

# Mason Lab: G major, 92 BPM, gently swung. Quiet and curious: a sparse tune over rippling arpeggios,
# a warmer middle on Cmaj7 and Bm7, and a cadence home.
SONGS["lab"] = dict(
    bpm=92, key=("G", "major"), swing=0.1,
    lead=dict(duty=0.25, vol=10, per=0.14, floor=6),
    bass=dict(table="soft", gain=0.55),
    drum_vol=0.6,
    fill="h . h . h h h .",
    sections=dict(
        A=dict(
            chords=["G", "Em", "C", "D", "G", "Em", "Am7", "D7"],
            lead=["B4 - - - D5 - G5 - - - F#5 - G5 - - -",
                  "E5 - - - - - - - B4 - - - . . . .",
                  "C5 - - - E5 - G5 - - - A5 - G5 - E5 -",
                  "F#5 - - - - - - - D5 - - - . . . .",
                  "B5 - - - A5 - G5 - - - D5 - G5 - B5 -",
                  "C6 - - - B5 - - - G5 - - - E5 - - -",
                  "A5 - - - - - C6 - B5 - A5 - G5 - E5 -",
                  "F#5 - - - - - - - A5 - - - . . . ."],
            p2="arp", bass="half", drums="k . . . h . . . s . . . h . . ."),
        B=dict(
            chords=["Cmaj7", "Bm7", "Am7", "D7", "Cmaj7", "Bm7", "E7", "Am7|D7"],
            lead=["E5 - - - G5 - - - B5 - - - - - - -",
                  "D5 - - - F#5 - - - A5 - - - - - - -",
                  "C5 - - - E5 - - - G5 - - - A5 - - -",
                  "F#5 - - - - - - - . . . . D5 - E5 -",
                  "G5 - - - - - E5 - B5 - - - A5 - G5 -",
                  "F#5 - - - D5 - - - A5 - - - B5 - - -",
                  "G#5 - - - B5 - - - D6 - - - B5 - - -",
                  "A5 - - - - - - - F#5 - - - D5 - - -"],
            p2="harm", bass="walk", drums="k . . . h . . . s . . . h . h ."),
        A2=dict(base="A",
            chords=["G", "Em", "C", "D", "G", "Em", "Am7|D7", "G"],
            lead=["B4 - - - D5 - G5 - - - F#5 - G5 - - -",
                  "E5 - - - - - - - B4 - - - . . . .",
                  "C5 - - - E5 - G5 - - - A5 - G5 - E5 -",
                  "F#5 - - - - - - - D5 - - - . . . .",
                  "B5 - - - A5 - G5 - - - D5 - G5 - B5 -",
                  "C6 - - - B5 - - - G5 - - - E5 - - -",
                  "A5 - - - C6 - - - B5 - - - A5 - F#5 -",
                  "G5 - - - - - - - . . . . . . . ."],
            p2="echo", echo=6),
    ),
    form=["A", "B", "A2"],
)

# Fighting Club: A minor, 140 BPM. Punchy stabs over a marching bass, a heavier B section and a
# breakdown where the second pulse throws jabs.
SONGS["club_fighting"] = dict(
    bpm=140, key=("A", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.08, floor=8),
    bass=dict(table="tri"),
    fill="S . S . t t S S",
    sections=dict(
        A=dict(
            chords=["Am", "Am", "G", "G", "F", "E7", "Am", "E7"],
            lead=["A4 . A4 . C5 - E5 - A5 - - - G5 - E5 -",
                  "C5 - - - - - D5 - E5 - - - . . . .",
                  "G4 . G4 . B4 - D5 - G5 - - - F5 - D5 -",
                  "B4 - - - - - C5 - D5 - - - . . . .",
                  "A5 - - - G5 - F5 - - - C5 - F5 - A5 -",
                  "G#5 - - - - - E5 - B4 - - - D5 - E5 -",
                  "A5 - - - E5 - C5 - A4 - - - C5 - E5 -",
                  "G#5 - - - - - - - B5 - - - E5 - - -"],
            p2="chip", chip=". x . . x . . x . x . . x . . x", bass="march",
            drums="K . h . S . h . K . h K S . h ."),
        A2=dict(base="A",
            chords=["Am", "Am", "G", "G", "F", "E7", "Dm|E7", "Am"],
            lead=["A4 . A4 . C5 - E5 - A5 - - - G5 - E5 -",
                  "C5 - - - - - D5 - E5 - - - . . . .",
                  "G4 . G4 . B4 - D5 - G5 - - - F5 - D5 -",
                  "B4 - - - - - C5 - D5 - - - . . . .",
                  "A5 - - - G5 - F5 - - - C5 - F5 - A5 -",
                  "G#5 - - - - - E5 - B4 - - - D5 - E5 -",
                  "D6 - - - C6 - B5 - A5 - - - G#5 - - -",
                  "A5 - - - - - - - . . . . E5 . A5 ."],
            p2="harm"),
        B=dict(
            chords=["F", "G", "Em", "Am", "Dm", "G", "C", "E7"],
            lead=["C6 - - - A5 - - - F5 - - - A5 - C6 -",
                  "B5 - - - - - - - G5 - - - D5 - - -",
                  "E5 - - - G5 - - - B5 - - - E6 - - -",
                  "C6 - - - - - - - A5 - - - E5 - - -",
                  "F5 - - - A5 - - - D6 - - - F6 - - -",
                  "D6 - - - - - B5 - G5 - - - B5 - D6 -",
                  "E6 - - - - - - - C6 - - - G5 - - -",
                  "G#5 - - - B5 - - - E6 - - - D6 - - -"],
            p2="harm", bass="drive", drums="k . h k s . h . k . h k s . h h"),
        C=dict(
            chords=["Am", "Am", "Dm", "Dm", "F", "G", "E", "E7"],
            lead=[R, R, R, R,
                  "C6 - - - - - - - A5 - - - F5 - - -",
                  "B5 - - - - - - - D6 - - - G6 - - -",
                  "G#5 - - - - - - - B5 - - - E6 - - -",
                  "D6 - - - C6 - - - B5 - - - G#5 - - -"],
            p2="counter",
            p2_bars=["A4 . . A4 C5 . E5 . . . D5 - C5 . A4 .",
                     "A4 . . A4 C5 . E5 . . . G5 - E5 . . .",
                     "D5 . . D5 F5 . A5 . . . G5 - F5 . D5 .",
                     "D5 . . D5 F5 . A5 . . . C6 - A5 . . .",
                     "F4 - - - - - - - A4 - - - C5 - - -",
                     "G4 - - - - - - - B4 - - - D5 - - -",
                     "E4 - - - - - - - G#4 - - - B4 - - -",
                     "B4 - - - G#4 - - - E4 - - - D5 - - -"],
            bass="half", drums="K . . . S . . . K . K . S . . ."),
    ),
    form=["A", "A2", "B", "C"],
)

# Fire Club: G minor, 150 BPM. A hot, Spanish-tinged tune (Eb and F#) over a galloping bass, a
# blazing relative-major lift, and a smouldering Cm-Ab section.
SONGS["club_fire"] = dict(
    bpm=150, key=("G", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.08, floor=8),
    bass=dict(table="saw", gain=0.8),
    fill="s s . s t t s s",
    sections=dict(
        intro=dict(intro=True, chords=["Gm", "D7"], lead=[R, R], p2="arp", bass="gallop",
                   drums="k . h . k . h . k . h . s s s s"),
        A=dict(
            chords=["Gm", "Gm", "Eb", "D", "Cm", "D7", "Gm", "D7"],
            lead=["G5 - - - D5 - G5 - Bb5 - - - A5 - G5 -",
                  "F#5 - - - - - G5 - A5 - - - . . . .",
                  "Eb5 - - - G5 - Bb5 - Eb6 - - - D6 - C6 -",
                  "D6 - - - - - - - A5 - - - F#5 - - -",
                  "C6 - - - Bb5 - A5 - G5 - - - Eb5 - G5 -",
                  "F#5 - - - A5 - - - D6 - - - C6 - A5 -",
                  "Bb5 - - - A5 - G5 - - - D5 - G5 - Bb5 -",
                  "A5 - - - - - - - F#5 - - - D5 - - -"],
            p2="echo", bass="gallop", drums="k . h k s . h . k . h k s . h h"),
        A2=dict(base="A",
            chords=["Gm", "Gm", "Eb", "D", "Cm", "D7", "Cm|D7", "Gm"],
            lead=["G5 - - - D5 - G5 - Bb5 - - - A5 - G5 -",
                  "F#5 - - - - - G5 - A5 - - - . . . .",
                  "Eb5 - - - G5 - Bb5 - Eb6 - - - D6 - C6 -",
                  "D6 - - - - - - - A5 - - - F#5 - - -",
                  "C6 - - - Bb5 - A5 - G5 - - - Eb5 - G5 -",
                  "F#5 - - - A5 - - - D6 - - - C6 - A5 -",
                  "Eb6 - - - D6 - C6 - Bb5 - - - A5 - - -",
                  "G5 - - - - - - - . . . . D5 . G5 ."],
            p2="harm"),
        B=dict(
            chords=["Bb", "F", "Gm", "Eb", "Bb", "F", "Eb", "D7"],
            lead=["D6 - - - - - F6 - Bb5 - - - D6 - F6 -",
                  "C6 - - - - - - - A5 - - - F5 - - -",
                  "Bb5 - - - D6 - - - G6 - - - F6 - D6 -",
                  "Eb6 - - - - - - - G5 - - - Bb5 - - -",
                  "F6 - - - D6 - Bb5 - F6 - - - G6 - F6 -",
                  "F6 - - - - - - - C6 - - - A5 - - -",
                  "G5 - - - Bb5 - - - Eb6 - - - G6 - - -",
                  "F#6 - - - - - - - D6 - - - A5 - - -"],
            p2="arp", lead_duty=0.25, bass="octave", drums="k . h . s . h . k . h . s . h k"),
        C=dict(
            chords=["Cm", "Gm", "Ab", "D7", "Cm", "Gm", "Ab", "D7"],
            lead=["C6 - - - - - - - Eb6 - - - G6 - - -",
                  "D6 - - - - - - - Bb5 - - - G5 - - -",
                  "Ab5 - - - C6 - - - Eb6 - - - C6 - - -",
                  "D6 - - - - - - - F#5 - A5 - C6 - - -",
                  "Eb6 - - - D6 - C6 - - - G5 - C6 - Eb6 -",
                  "D6 - - - - - Bb5 - G5 - - - D5 - - -",
                  "Ab5 - - - - - C6 - Eb6 - - - Ab6 - - -",
                  "F#6 - - - - - - - D6 - - - A5 - F#5 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", bass="drive",
            drums="K . h K S . h . K . h K S . S S"),
    ),
    form=["intro", "A", "A2", "B", "C"],
)

# Grass Club: C major, 116 BPM, a light swing. A bouncy garden tune, a sunny B section, and a
# dreamy bridge of long notes over soft arpeggios.
SONGS["club_grass"] = dict(
    bpm=116, key=("C", "major"), swing=0.12,
    lead=dict(duty=0.25, vol=11, per=0.12, floor=6),
    bass=dict(table="soft", gain=0.7),
    fill="s . h s . s h h",
    sections=dict(
        A=dict(
            chords=["C", "Am", "F", "G", "C", "Em", "F", "G"],
            lead=["E5 - G5 - C6 - - - G5 - E5 - G5 - - -",
                  "A5 - - - - - - - E5 - - - . . . .",
                  "F5 - A5 - C6 - - - A5 - F5 - A5 - - -",
                  "G5 - - - - - - - D5 - - - . . . .",
                  "E5 - G5 - C6 - - - E6 - D6 - C6 - - -",
                  "B5 - - - - - G5 - E5 - - - G5 - - -",
                  "A5 - - - C6 - - - F6 - - - E6 - D6 -",
                  "D6 - - - - - - - B5 - - - G5 - - -"],
            p2="arp", bass="bounce", drums="k . h . s . h . k . h k s . h ."),
        A2=dict(base="A",
            chords=["C", "Am", "F", "G", "C", "Em", "F|G", "C"],
            lead=["E5 - G5 - C6 - - - G5 - E5 - G5 - - -",
                  "A5 - - - - - - - E5 - - - . . . .",
                  "F5 - A5 - C6 - - - A5 - F5 - A5 - - -",
                  "G5 - - - - - - - D5 - - - . . . .",
                  "E5 - G5 - C6 - - - E6 - D6 - C6 - - -",
                  "B5 - - - - - G5 - E5 - - - G5 - - -",
                  "A5 - - - F5 - - - D6 - - - B5 - - -",
                  "C6 - - - - - - - . . . . . . . ."],
            p2="echo"),
        B=dict(
            chords=["F", "G", "Em", "Am", "Dm", "Em", "F", "G7"],
            lead=["A5 - - - - - G5 - F5 - - - A5 - C6 -",
                  "B5 - - - - - - - D6 - - - B5 - - -",
                  "G5 - - - - - E5 - B5 - - - G5 - - -",
                  "A5 - - - - - - - C6 - - - E6 - - -",
                  "F6 - - - E6 - D6 - - - A5 - F5 - - -",
                  "G5 - - - - - B5 - E6 - - - D6 - B5 -",
                  "C6 - - - A5 - - - F5 - - - A5 - C6 -",
                  "B5 - - - - - - - G5 - A5 - B5 - D6 -"],
            p2="harm", bass="walk", drums="k . h . s . h . k . h . s . h h"),
        C=dict(
            chords=["Am", "F", "C", "G", "Am", "F", "Dm7", "G7"],
            lead=["E6 - - - - - - - - - - - C6 - - -",
                  "C6 - - - - - - - A5 - - - . . . .",
                  "G5 - - - - - - - - - - - E5 - - -",
                  "D5 - - - - - - - G5 - - - B5 - - -",
                  "C6 - - - - - - - - - - - E6 - - -",
                  "F6 - - - - - - - E6 - - - C6 - - -",
                  "D6 - - - - - - - - - - - F6 - - -",
                  "D6 - - - - - - - B5 - - - G5 - - -"],
            p2="arp", lead_duty=0.125, bass="half", drums="m . . . m . . . m . . . m . h ."),
    ),
    form=["A", "A2", "B", "C"],
)

# Psychic Club: F# minor, 120 BPM. A floating, slightly eerie tune with a long echo, a dreamy
# B section on major-seventh chords, and a section where the second pulse circles in arpeggios.
SONGS["club_psychic"] = dict(
    bpm=120, key=("F#", "minor"), swing=0.0,
    lead=dict(duty=0.125, vol=11, per=0.16, floor=6),
    bass=dict(table="soft", gain=0.75),
    fill="m . m . m m s s",
    sections=dict(
        A=dict(
            chords=["F#m", "D", "Bm", "C#7", "F#m", "D", "G", "C#7"],
            lead=["F#5 - - - C#6 - - - A5 - - - G#5 - F#5 -",
                  "F#5 - - - - - - - D5 - - - . . . .",
                  "B5 - - - D6 - - - F#6 - - - E6 - D6 -",
                  "C#6 - - - - - - - F5 - - - G#5 - - -",
                  "A5 - - - C#6 - - - F#6 - - - E6 - C#6 -",
                  "D6 - - - - - A5 - F#5 - - - A5 - - -",
                  "B5 - - - D6 - - - G6 - - - F#6 - D6 -",
                  "C#6 - - - - - - - G#5 - - - F5 - - -"],
            p2="echo", echo=6, bass="syncop", drums="k . . h s . . h k . . h s . h ."),
        A2=dict(base="A",
            chords=["F#m", "D", "Bm", "C#7", "F#m", "D", "G|C#7", "F#m"],
            lead=["F#5 - - - C#6 - - - A5 - - - G#5 - F#5 -",
                  "F#5 - - - - - - - D5 - - - . . . .",
                  "B5 - - - D6 - - - F#6 - - - E6 - D6 -",
                  "C#6 - - - - - - - F5 - - - G#5 - - -",
                  "A5 - - - C#6 - - - F#6 - - - E6 - C#6 -",
                  "D6 - - - - - A5 - F#5 - - - A5 - - -",
                  "B5 - - - G5 - - - G#5 - - - C#6 - - -",
                  "F#5 - - - - - - - . . . . . . . ."],
            p2="arp"),
        B=dict(
            chords=["Dmaj7", "C#m7", "Bm7", "C", "Dmaj7", "C#m7", "Bm7", "C#7"],
            lead=["F#6 - - - - - - - E6 - - - C#6 - - -",
                  "E6 - - - - - - - G#5 - - - B5 - - -",
                  "D6 - - - - - - - A5 - - - F#5 - - -",
                  "E5 - - - G5 - - - C6 - - - B5 - - -",
                  "A6 - - - - - - - F#6 - - - D6 - - -",
                  "G#6 - - - - - - - E6 - - - C#6 - - -",
                  "D6 - - - F#6 - - - A6 - - - F#6 - - -",
                  "F6 - - - - - - - C#6 - - - G#5 - - -"],
            p2="harm", bass="walk", drums="m . h . m . h . m . h . m . h ."),
        C=dict(
            chords=["F#m", "F#m", "Em", "Em", "D", "C#7", "Bm", "C#7"],
            lead=[R, R, R, R,
                  "A5 - - - - - - - F#5 - - - D5 - - -",
                  "F5 - - - - - - - G#5 - - - C#6 - - -",
                  "D6 - - - - - - - B5 - - - F#5 - - -",
                  "G#5 - - - - - - - F5 - - - C#5 - - -"],
            p2="counter",
            p2_bars=["F#4 . A4 . C#5 . F#5 . C#5 . A4 . F#4 . . .",
                     "F#4 . A4 . C#5 . F#5 . A5 . F#5 . C#5 . . .",
                     "E4 . G4 . B4 . E5 . B4 . G4 . E4 . . .",
                     "E4 . G4 . B4 . E5 . G5 . E5 . B4 . . .",
                     "D4 - - - - - - - F#4 - - - A4 - - -",
                     "C#4 - - - - - - - F4 - - - G#4 - - -",
                     "B3 - - - - - - - D4 - - - F#4 - - -",
                     "C#4 - - - - - - - F4 - - - G#4 - - -"],
            bass="half", drums="k . . . s . . . k . . . s . h ."),
    ),
    form=["A", "A2", "B", "C"],
)

# Rock Club: E mixolydian, 128 BPM. A chunky riff over a driving saw bass, an open-sky B section,
# and a heavy half-time section with long notes.
SONGS["club_rock"] = dict(
    bpm=128, key=("E", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.1, floor=8),
    bass=dict(table="saw", gain=0.85),
    fill="K . S . K K S S",
    sections=dict(
        A=dict(
            chords=["E", "D", "A", "E", "E", "D", "A", "B7"],
            lead=["E5 - - - G#5 - B5 - - - E6 - D6 - B5 -",
                  "A5 - - - - - F#5 - D5 - - - . . . .",
                  "C#5 - - - E5 - A5 - - - C#6 - B5 - A5 -",
                  "G#5 - - - - - - - E5 - - - . . . .",
                  "B5 - - - G#5 - B5 - E6 - - - F#6 - G#6 -",
                  "F#6 - - - - - D6 - A5 - - - F#5 - - -",
                  "E5 - - - A5 - - - C#6 - - - E6 - C#6 -",
                  "D#6 - - - - - - - B5 - - - F#5 - - -"],
            p2="chip", chip="x . . x . . x . . . x . x . . .", bass="drive",
            drums="K . h . S . h K . K h . S . h ."),
        A2=dict(base="A",
            chords=["E", "D", "A", "E", "E", "D", "A|B7", "E"],
            lead=["E5 - - - G#5 - B5 - - - E6 - D6 - B5 -",
                  "A5 - - - - - F#5 - D5 - - - . . . .",
                  "C#5 - - - E5 - A5 - - - C#6 - B5 - A5 -",
                  "G#5 - - - - - - - E5 - - - . . . .",
                  "B5 - - - G#5 - B5 - E6 - - - F#6 - G#6 -",
                  "F#6 - - - - - D6 - A5 - - - F#5 - - -",
                  "C#6 - - - A5 - - - B5 - - - D#6 - - -",
                  "E6 - - - - - - - . . . . B4 . E5 ."],
            p2="harm"),
        B=dict(
            chords=["A", "E", "F#m", "C#m", "D", "A", "B", "B7"],
            lead=["C#6 - - - - - E6 - A6 - - - G#6 - E6 -",
                  "B5 - - - - - - - G#5 - - - E5 - - -",
                  "A5 - - - C#6 - - - F#6 - - - E6 - C#6 -",
                  "E6 - - - - - - - C#6 - - - G#5 - - -",
                  "F#5 - - - A5 - - - D6 - - - F#6 - - -",
                  "E6 - - - - - C#6 - A5 - - - C#6 - E6 -",
                  "D#6 - - - - - - - F#6 - - - B6 - - -",
                  "A6 - - - - - - - F#6 - - - D#6 - - -"],
            p2="echo", echo=2, bass="octave", drums="k . h k s . h . k . h k s . h h"),
        C=dict(
            chords=["E", "G", "A", "E", "E", "G", "A", "B7"],
            lead=["E5 - - - - - - - - - - - B4 - - -",
                  "D5 - - - - - - - B4 - - - G4 - - -",
                  "A4 - - - C#5 - - - E5 - - - A5 - - -",
                  "G#5 - - - - - - - - - - - . . . .",
                  "B5 - - - - - - - G#5 - - - E5 - - -",
                  "D6 - - - - - - - B5 - - - G5 - - -",
                  "C#6 - - - E6 - - - A6 - - - E6 - - -",
                  "F#6 - - - - - - - D#6 - - - B5 - - -"],
            p2="arp", bass="half", drums="K . . . S . . . K . . K S . . ."),
    ),
    form=["A", "A2", "B", "C"],
)

# Science Club: Bb lydian, 136 BPM. Precise and bright: a tune that climbs in neat steps over
# octave bass, a warmer B section, and an "experiment" where the second pulse runs arpeggios.
SONGS["club_science"] = dict(
    bpm=136, key=("Bb", "major"), swing=0.0,
    lead=dict(duty=0.125, vol=11, per=0.08, floor=7),
    bass=dict(table="tri"),
    fill="m m s . m m s s",
    sections=dict(
        A=dict(
            chords=["Bb", "C", "Bb", "C", "Gm", "A7", "Dm", "C"],
            lead=["D5 - F5 - Bb5 - - - C6 - Bb5 - F5 - - -",
                  "E5 - G5 - C6 - - - D6 - C6 - G5 - - -",
                  "F5 - Bb5 - D6 - - - E6 - D6 - Bb5 - - -",
                  "C6 - - - - - - - G5 - - - E5 - - -",
                  "D5 - - - G5 - Bb5 - D6 - - - C6 - Bb5 -",
                  "C#6 - - - - - - - A5 - - - E5 - - -",
                  "F5 - - - A5 - - - D6 - - - F6 - - -",
                  "E6 - - - - - - - C6 - - - G5 - - -"],
            p2="arp", bass="octave", drums="k . m . s . m . k . m k s . m ."),
        A2=dict(base="A",
            chords=["Bb", "C", "Bb", "C", "Gm", "A7", "Gm|C", "F"],
            lead=["D5 - F5 - Bb5 - - - C6 - Bb5 - F5 - - -",
                  "E5 - G5 - C6 - - - D6 - C6 - G5 - - -",
                  "F5 - Bb5 - D6 - - - E6 - D6 - Bb5 - - -",
                  "C6 - - - - - - - G5 - - - E5 - - -",
                  "D5 - - - G5 - Bb5 - D6 - - - C6 - Bb5 -",
                  "C#6 - - - - - - - A5 - - - E5 - - -",
                  "D6 - - - Bb5 - - - G5 - - - E5 - - -",
                  "F5 - - - - - - - . . . . . . . ."],
            p2="chip", chip="x . x . x . x . x . x . x . x ."),
        B=dict(
            chords=["Ebmaj7", "F", "Dm7", "Gm7", "Ebmaj7", "F", "Cm7", "F7"],
            lead=["G5 - - - - - Bb5 - D6 - - - G6 - - -",
                  "F6 - - - - - - - C6 - - - A5 - - -",
                  "A5 - - - - - C6 - F6 - - - D6 - - -",
                  "D6 - - - - - - - Bb5 - - - G5 - - -",
                  "Eb6 - - - D6 - - - Bb5 - - - G5 - - -",
                  "A5 - - - C6 - - - F6 - - - A6 - - -",
                  "G6 - - - - - - - Eb6 - - - C6 - - -",
                  "A5 - - - - - - - C6 - - - Eb6 - - -"],
            p2="harm", bass="walk", drums="k . h . s . h . k . h . s . h k"),
        C=dict(
            chords=["Bb", "Bb", "C", "C", "Dm", "Dm", "Eb", "F7"],
            lead=[R, R, R, R,
                  "F5 - - - - - - - A5 - - - D6 - - -",
                  "F6 - - - - - - - D6 - - - A5 - - -",
                  "Eb6 - - - - - - - Bb5 - - - G5 - - -",
                  "A5 - - - - - - - C6 - - - Eb6 - - -"],
            p2="counter",
            p2_bars=["Bb4 D5 F5 Bb5 D5 F5 Bb5 D6 F5 Bb5 D6 F6 Bb5 D6 F6 .",
                     "Bb4 D5 F5 A5 C6 A5 F5 D5 Bb4 D5 F5 A5 C6 A5 F5 .",
                     "C5 E5 G5 C6 E5 G5 C6 E6 G5 C6 E6 G6 C6 E6 G6 .",
                     "C5 E5 G5 Bb5 D6 Bb5 G5 E5 C5 E5 G5 Bb5 D6 Bb5 G5 .",
                     "D4 - - - - - - - F4 - - - A4 - - -",
                     "D4 - - - - - - - A4 - - - D5 - - -",
                     "Eb4 - - - - - - - G4 - - - Bb4 - - -",
                     "F4 - - - - - - - A4 - - - Eb5 - - -"],
            bass="half", drums="m . m . s . m . m . m . s . m ."),
    ),
    form=["A", "A2", "B", "C"],
)


# =============================================================================================
# Club ROOM feel (user, 2026-12-15: "the club themes must go with their theme, not sound like the
# battle theme"). The melodies above stay; every TCG Island club is re-arranged as a place to walk
# around in: slower, swung where it suits, soft percussion, a walking or bouncing bass, and a second
# voice that fits the type. Leader duels use "grandmaster_tcg"; ordinary duels keep "duel".
# =============================================================================================
ROOM_FEEL = {
    #             bpm swing  bass      p2        drums (one bar of 16ths)                fill
    "fighting": (104, 0.00, "march", "harm",   "k . . . s . . . k . k . s . . .",     ". . s . . . S ."),   # a dojo drum
    "fire":     (112, 0.08, "bounce", "arp",   "k . h . s . h . k . h . s . h .",     ". . s . . . t ."),   # a warm hearth
    "grass":    (98,  0.15, "walk",  "counter", "k . . h . . h . k . . h . . h .",    ". . . . . . t ."),   # a garden stroll
    "lightning": (120, 0.05, "bounce", "chip", "k . h . s . h . . k h . s . h .",     ". . s . . s t ."),   # sparks, but no rush
    "psychic":  (88,  0.00, "half",  "echo",   ". . . . s . . . . . . . s . . h",     ". . . . . . t ."),   # quiet, floating
    "rock":     (100, 0.00, "walk",  "harm",   "k . h . s . h . k k h . s . h .",     ". . s . . . t ."),   # steady as stone
    "science":  (112, 0.10, "syncop", "chip",  "k . h . s . h h . k h . s . h .",     ". . s . . s t ."),   # lab beeps
    "water":    (96,  0.15, "bounce", "arp",   "k . . h s . . h . k . h s . . h",     ". . . . . . t ."),   # waves
}
for _club, (_bpm, _swing, _bass, _p2, _drums, _fill) in ROOM_FEEL.items():
    _song = SONGS["club_" + _club]
    _song["bpm"], _song["swing"], _song["fill"] = _bpm, _swing, _fill
    _song["lead"] = dict(_song["lead"], vol=max(9, _song["lead"].get("vol", 12) - 2))
    for _name, _sec in _song["sections"].items():
        _sec["bass"] = _bass
        _sec["drums"] = _drums
        if not _sec.get("intro"):
            _sec["p2"] = _p2
            if _p2 == "chip" and "chip" not in _sec:
                _sec["chip"] = ". . x . . . x . . . x . . x . ."


# =============================================================================================
# Neo Continent club rooms (user, 2026-12-15): one theme per club, room music, not battle music.
# Each is A (8 bars), A2 (the same with an ending) and B. Metal and Flying keep their tunes above
# and get the room feel at the end of this file.
# =============================================================================================
def _room(bpm, key, swing, duty, per, bass_table, p2s, bass, drums, fill, A, A_chords, A2_end, A2_chords, B, B_chords,
          chip=". . x . . . x . . . x . . x . ."):
    pa, pa2, pb = p2s
    return dict(
        bpm=bpm, key=key, swing=swing,
        lead=dict(duty=duty, vol=10, per=per, floor=6),
        bass=dict(table=bass_table, gain=0.75),
        fill=fill,
        sections=dict(
            A=dict(chords=A_chords, lead=A, p2=pa, chip=chip, bass=bass, drums=drums),
            A2=dict(base="A", chords=A2_chords, lead=A[:6] + A2_end, p2=pa2),
            B=dict(chords=B_chords, lead=B, p2=pb, chip=chip, bass=bass, drums=drums),
        ),
        form=["A", "A2", "B"],
    )


# Bug Club: E dorian, 108 BPM. Short chirping notes hopping like crickets, a buzzing chip line.
SONGS["club_bug"] = _room(
    108, ("E", "minor"), 0.10, 0.125, 0.10, "soft", ("chip", "echo", "harm"), "bounce",
    "k . . h s . . h k . . h s . h .", ". . s . . s t .",
    ["E5 . G5 . B5 . E6 . D6 . B5 . A5 - - .",
     "C#6 - - . A5 . F#5 . E5 - - - . . . .",
     "E5 . G5 . B5 . E6 . F#6 . E6 . D6 - - .",
     "C#6 - - - - - - - . . A5 . B5 . C#6 .",
     "D6 - B5 - G5 - - - B5 . D6 . G6 - - .",
     "F#6 - - - D6 - A5 - F#5 - - - . . . .",
     "E6 . E6 . G6 - E6 - C6 - - - G5 - - .",
     "F#5 - - - D#6 - - - B5 - - - . . . ."],
    ["Em", "A", "Em", "A", "G", "D", "C", "B7"],
    ["E6 . G6 . E6 . C6 . B5 - - - F#5 - - -",
     "E5 - - - - - - - . . . . . . . ."],
    ["Em", "A", "Em", "A", "G", "D", "C|B7", "Em"],
    ["G5 - - - C6 - - - E6 - - - D6 - C6 -",
     "D6 - - - - - - - A5 - - - F#5 - - -",
     "B5 - - - D6 - - - F#6 - - - E6 - D6 -",
     "E6 - - - - - - - B5 - - - . . . .",
     "A5 - - - C6 - - - E6 - - - C6 - A5 -",
     "F#5 - - - A5 - - - D6 - - - C6 - A5 -",
     "B5 - - - D6 - - - G6 - - - F#6 - E6 -",
     "D#6 - - - - - - - F#6 - - - B5 - - -"],
    ["C", "D", "Bm", "Em", "Am", "D", "G", "B7"])

# Ghost Club: C minor, 84 BPM. A slow, floating tune with a long echo and a wobbly vibrato.
SONGS["club_ghost"] = _room(
    84, ("C", "minor"), 0.0, 0.125, 0.22, "soft", ("echo", "echo", "arp"), "half",
    ". . . . s . . . . . . . s . . h", ". . . . . . t .",
    ["G5 - - - - - Eb5 - C5 - - - Eb5 - G5 -",
     "Ab5 - - - - - - - C6 - - - . . . .",
     "F5 - - - - - Ab5 - C6 - - - Bb5 - Ab5 -",
     "G5 - - - - - - - B4 - - - D5 - F5 -",
     "G5 - - - C6 - - - Eb6 - - - D6 - C6 -",
     "C6 - - - - - Ab5 - Eb5 - - - . . . .",
     "Db6 - - - - - F5 - Ab5 - - - Db6 - C6 -",
     "B5 - - - - - - - G5 - - - . . . ."],
    ["Cm", "Ab", "Fm", "G", "Cm", "Ab", "Db", "G7"],
    ["Db6 - - - Ab5 - - - B5 - - - D6 - - -",
     "C6 - - - - - - - . . . . . . . ."],
    ["Cm", "Ab", "Fm", "G", "Cm", "Ab", "Db|G7", "Cm"],
    ["C6 - - - Eb6 - - - Ab6 - - - G6 - Eb6 -",
     "F6 - - - - - - - D6 - - - Bb5 - - -",
     "D6 - - - Bb5 - - - G5 - - - Bb5 - D6 -",
     "C6 - - - - - - - G5 - - - . . . .",
     "Ab5 - - - C6 - - - F6 - - - Eb6 - C6 -",
     "D6 - - - - - Bb5 - F5 - - - . . . .",
     "Eb6 - - - G6 - - - Bb6 - - - G6 - Eb6 -",
     "D6 - - - - - - - B5 - - - G5 - - -"],
    ["Ab", "Bb", "Gm", "Cm", "Fm", "Bb", "Eb", "G7"])

# Ice Club: E major, 92 BPM. High, glassy notes over sparkling arpeggios, like frost on a window.
SONGS["club_ice"] = _room(
    92, ("E", "major"), 0.0, 0.125, 0.14, "tri", ("arp", "echo", "arp"), "half",
    "k . . . . . h . . . . . s . . .", ". . . . . . t .",
    ["B5 - - - E6 - - - G#6 - - - F#6 - E6 -",
     "C#6 - - - - - - - G#5 - - - . . . .",
     "A5 - - - C#6 - - - E6 - - - D#6 - C#6 -",
     "B5 - - - - - - - F#5 - - - . . . .",
     "G#5 - B5 - E6 - - - G#6 - - - B6 - - -",
     "D#6 - - - - - - - B5 - - - G#5 - - -",
     "C#6 - - - E6 - - - A6 - - - G#6 - F#6 -",
     "F#6 - - - - - - - D#6 - - - . . . ."],
    ["E", "C#m", "A", "B", "E", "G#m", "A", "B7"],
    ["C#6 - - - A5 - - - B5 - - - D#6 - - -",
     "E6 - - - - - - - . . . . . . . ."],
    ["E", "C#m", "A", "B", "E", "G#m", "A|B7", "E"],
    ["E6 - - - - - C#6 - A5 - - - C#6 - E6 -",
     "F#6 - - - - - - - D#6 - - - B5 - - -",
     "B5 - - - D#6 - - - G#6 - - - F#6 - D#6 -",
     "E6 - - - - - - - C#6 - - - . . . .",
     "A5 - - - C#6 - - - F#6 - - - E6 - C#6 -",
     "D#6 - - - - - - - F#6 - - - A6 - - -",
     "G#6 - - - - - E6 - B5 - - - E6 - G#6 -",
     "F#6 - - - - - - - D#6 - - - B5 - - -"],
    ["A", "B", "G#m", "C#m", "F#m", "B", "E", "B7"])

# Dark Club: D minor, 100 BPM, heavy swing. A sly, sneaking tune on a walking bass.
SONGS["club_dark"] = _room(
    100, ("D", "minor"), 0.22, 0.5, 0.08, "tri", ("harm", "echo", "harm"), "walk",
    "k . . h s . . h k . . h s . . h", ". . s . . . t .",
    ["D5 - F5 . A5 - - . G#5 - A5 - . . . .",
     "F5 - - - D5 - - - Bb4 - - - . . . .",
     "G5 - Bb5 . D6 - - . C#6 - D6 - . . . .",
     "E6 - - - C#6 - - - A5 - - - G5 - E5 -",
     "D5 - F5 . A5 - - . D6 - - - C6 - A5 -",
     "C6 - - - - - A5 - F5 - - - . . . .",
     "G5 - - - Bb5 - - - D6 - - - Bb5 - G5 -",
     "A5 - - - - - C#6 - E6 - - - . . . ."],
    ["Dm", "Bb", "Gm", "A7", "Dm", "F", "Gm", "A7"],
    ["Bb5 - - - G5 - - - E5 - - - C#5 - - -",
     "D5 - - - - - - - . . . . . . . ."],
    ["Dm", "Bb", "Gm", "A7", "Dm", "F", "Gm|A7", "Dm"],
    ["Bb5 - - - D6 - - - G6 - - - F6 - D6 -",
     "E6 - - - - - C6 - G5 - - - . . . .",
     "A5 - - - C6 - - - F6 - - - E6 - C6 -",
     "D6 - - - - - - - Bb5 - - - . . . .",
     "G5 - - - B5 - - - E6 - - - D6 - B5 -",
     "C#6 - - - - - - - E6 - - - G6 - - -",
     "F6 - - - - - D6 - A5 - - - D6 - F6 -",
     "E6 - - - - - - - C#6 - - - A5 - - -"],
    ["Gm", "C", "F", "Bb", "Em", "A7", "Dm", "A7"])

# Ground Club: A minor with a Bb (phrygian colour), 100 BPM. Dusty and steady, a desert walk.
SONGS["club_ground"] = _room(
    100, ("A", "minor"), 0.0, 0.5, 0.08, "saw", ("harm", "echo", "arp"), "walk",
    "k . . . s . . . k . k . s . . .", ". . s . . . S .",
    ["A4 - - - C5 - E5 - A5 - - - G5 - E5 -",
     "F5 - - - - - D5 - Bb4 - - - . . . .",
     "A4 - - - C5 - E5 - A5 - - - B5 - C6 -",
     "B5 - - - - - G5 - D5 - - - . . . .",
     "C6 - - - A5 - F5 - C6 - - - A5 - - -",
     "G#5 - - - - - E5 - B4 - - - E5 - G#5 -",
     "A5 - - - E5 - - - C5 - - - E5 - A5 -",
     "G#5 - - - - - - - B5 - - - . . . ."],
    ["Am", "Bb", "Am", "G", "F", "E", "Am", "E7"],
    ["F5 - - - A5 - - - G#5 - - - B5 - - -",
     "A5 - - - - - - - . . . . . . . ."],
    ["Am", "Bb", "Am", "G", "F", "E", "F|E7", "Am"],
    ["D5 - - - F5 - - - A5 - - - F5 - D5 -",
     "E5 - - - - - - - C5 - - - . . . .",
     "D5 - - - G5 - - - B5 - - - A5 - G5 -",
     "E5 - - - - - - - G5 - - - C6 - - -",
     "A5 - - - - - F5 - C5 - - - F5 - A5 -",
     "D6 - - - - - - - A5 - - - F5 - - -",
     "E5 - - - G#5 - - - B5 - - - D6 - - -",
     "E6 - - - - - - - B5 - - - G#5 - - -"],
    ["Dm", "Am", "G", "C", "F", "Dm", "E", "E7"])

# Colorless Club: G major, 110 BPM, a light swing. A cosy old-handheld tune, simple and friendly.
SONGS["club_colorless"] = _room(
    110, ("G", "major"), 0.10, 0.5, 0.10, "tri", ("chip", "echo", "harm"), "bounce",
    "k . h . s . h . k . h . s . h .", ". . s . . . t .",
    ["D5 - G5 - B5 - - - A5 - G5 - E5 - - -",
     "G5 - - - - - - - B4 - - - . . . .",
     "C5 - E5 - G5 - - - A5 - G5 - E5 - - -",
     "F#5 - - - - - - - A5 - - - . . . .",
     "B5 - - - D6 - B5 - G5 - - - B5 - D6 -",
     "D#6 - - - - - B5 - F#5 - - - . . . .",
     "E6 - - - C6 - - - G5 - - - E6 - D6 -",
     "C6 - - - - - - - A5 - - - F#5 - - -"],
    ["G", "Em", "C", "D", "G", "B7", "C", "D7"],
    ["E6 - - - C6 - - - A5 - - - F#5 - - -",
     "G5 - - - - - - - . . . . . . . ."],
    ["G", "Em", "C", "D", "G", "B7", "C|D7", "G"],
    ["E5 - - - G5 - - - C6 - - - B5 - A5 -",
     "A5 - - - - - - - F#5 - - - D5 - - -",
     "D5 - - - F#5 - - - B5 - - - A5 - F#5 -",
     "G5 - - - - - - - E5 - - - . . . .",
     "C6 - - - - - A5 - E5 - - - A5 - C6 -",
     "D6 - - - - - - - F#5 - - - A5 - - -",
     "B5 - - - G5 - - - D6 - - - B5 - G5 -",
     "A5 - - - - - - - C6 - - - F#5 - - -"],
    ["C", "D", "Bm", "Em", "Am", "D", "G", "D7"])

# Metal and Flying keep their melodies, as rooms
for _name, (_bpm, _swing, _bass, _p2, _drums, _fill) in {
        "club_metal": (104, 0.0, "march", "harm", "k . h . S . h . k . h . S . h .", ". . s . . . S ."),
        "club_flying": (112, 0.08, "bounce", "arp", "k . . h s . . h k . . h s . h .", ". . . . . . t ."),
}.items():
    _song = SONGS[_name]
    _song["bpm"], _song["swing"], _song["fill"] = _bpm, _swing, _fill
    _song["lead"] = dict(_song["lead"], vol=10)
    for _sec in _song["sections"].values():
        _sec["bass"], _sec["drums"] = _bass, _drums
        if not _sec.get("intro"):
            _sec["p2"] = _p2


# =============================================================================================
# Duel, third version (user, 2026-12-15: "compose another battle theme"). E minor, 144 BPM. A
# count-in, a heroic hook that answers itself, a G major lift, and a C section that builds over a
# pedal before it loops. Driving drums, but the lead sits in the middle register (no shrill top).
# =============================================================================================
RETIRED["duel_132"] = SONGS["duel"]
SONGS["duel"] = dict(
    bpm=144, key=("E", "minor"), swing=0.0,
    lead=dict(duty=0.25, vol=11, per=0.07, floor=7),
    bass=dict(table="tri"),
    fill="s s . s t t S S",
    sections=dict(
        intro=dict(intro=True, chords=["Em", "B7"],
                   lead=[R, "B4 . B4 . B4 . D5 . E5 . F#5 . G5 . A5 ."],
                   p2="arp", bass="octave", drums="k . . . k . . . k . k . s s s s"),
        A=dict(
            chords=["Em", "C", "D", "B7", "Em", "C", "Am", "B7"],
            lead=["E5 - - B4 E5 - G5 - B5 - - - A5 - G5 -",
                  "E5 - - - - - G5 - C6 - - - B5 - A5 -",
                  "F#5 - - D5 F#5 - A5 - D6 - - - C6 - A5 -",
                  "B5 - - - - - - - D#5 - F#5 - A5 - B5 -",
                  "E5 - - B4 E5 - G5 - B5 - - - E6 - D6 -",
                  "C6 - - - B5 - A5 - G5 - - - E5 - G5 -",
                  "A5 - - - C6 - - - E6 - - - D6 - C6 -",
                  "B5 - - - - - - - F#5 - - - D#5 - - -"],
            p2="harm", bass="drive", drums="k . h k s . h . k . h k s . h h"),
        A2=dict(base="A",
            chords=["Em", "C", "D", "B7", "Em", "C", "Am|B7", "Em"],
            lead=["E5 - - B4 E5 - G5 - B5 - - - A5 - G5 -",
                  "E5 - - - - - G5 - C6 - - - B5 - A5 -",
                  "F#5 - - D5 F#5 - A5 - D6 - - - C6 - A5 -",
                  "B5 - - - - - - - D#5 - F#5 - A5 - B5 -",
                  "E5 - - B4 E5 - G5 - B5 - - - E6 - D6 -",
                  "C6 - - - B5 - A5 - G5 - - - E5 - G5 -",
                  "C6 - - - A5 - - - B5 - - - D#6 - - -",
                  "E6 - - - - - - - . . . . E5 - G5 -"],
            p2="echo"),
        B=dict(
            chords=["G", "D", "Em", "C", "G", "D", "C", "B7"],
            lead=["B5 - - - D6 - - - G6 - - - F#6 - D6 -",
                  "A5 - - - - - F#5 - D6 - - - . . . .",
                  "G5 - - - B5 - - - E6 - - - D6 - B5 -",
                  "C6 - - - - - - - E5 - G5 - C6 - E6 -",
                  "D6 - - - B5 - - - G5 - - - B5 - D6 -",
                  "F#6 - - - - - D6 - A5 - - - . . . .",
                  "E6 - - - - - C6 - G5 - - - C6 - E6 -",
                  "D#6 - - - - - - - F#6 - - - B5 - - -"],
            p2="harm", bass="gallop", drums="k . h . s . h k k . h . s . h h"),
        C=dict(
            chords=["Am", "Am", "Em", "Em", "F", "F", "B7", "B7"],
            lead=["A5 - - - - - - - C6 - - - E6 - - -",
                  "D6 - - - C6 - - - B5 - - - A5 - - -",
                  "G5 - - - - - - - B5 - - - E6 - - -",
                  "D6 - - - B5 - - - G5 - - - E5 - - -",
                  "F5 - - - A5 - - - C6 - - - F6 - - -",
                  "E6 - - - C6 - - - A5 - - - F5 - - -",
                  "F#5 - - - A5 - - - B5 - - - D#6 - - -",
                  "F#6 - - - - - - - D#6 - B5 - F#5 - B4 -"],
            p2="arp", bass="octave", drums="k . h . s . h . k . h . s . s s"),
    ),
    form=["intro", "A", "A2", "B", "C"],
)

# =============================================================================================
# New title and menu themes (user, 2026-12-16). The title keeps the old one's four opening bars in
# time with the title screen (same tempo, same hits), with a new tune in D major.
# =============================================================================================
RETIRED["title_152"] = SONGS["title"]
SONGS["title"] = dict(
    bpm=152, key=("D", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.09, floor=8),
    bass=dict(table="tri"),
    fill="s . s s t . t t",
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["D"],
            lead=[". . . . D5 F#5 A5 D6 F#5 A5 D6 F#6 A5 D6 F#6 A6"],
            p2="arp", bass="octave", drums=". . . . h . h . h . h . h h h h"),
        intro2=dict(intro=True, nofill=True,
            chords=["G"],
            lead=[". . . . B5 - - - G6 - - - D6 - E6 -"],
            p2="arp", bass="octave", drums=". . . . k . . . k . h . s . h h"),
        intro3=dict(intro=True, nofill=True,
            chords=["A"],
            lead=["E6 - - - - - - - C#6 - E6 - A6 - - -"],
            p2="arp", bass="octave", drums="k . . . s . h . k . h . k . s ."),
        intro4=dict(intro=True,
            chords=["A7"],
            lead=["G6 - - - - - F#6 - E6 - - - C#6 - - -"],
            p2="echo", bass="octave", drums="k . h . s . h . k . h k s . h ."),
        A=dict(
            chords=["D", "F#m", "G", "A", "Bm", "G", "Em", "A"],
            lead=["F#5 - - - A5 - D6 - - - F#6 - E6 - D6 -",
                  "C#6 - - - A5 - - - F#5 - A5 - C#6 - - -",
                  "B5 - - - D6 - G6 - - - F#6 - E6 - D6 -",
                  "E6 - - - - - - - C#6 - D6 - E6 - A5 -",
                  "F#6 - - - D6 - B5 - - - D6 - F#6 - - -",
                  "G6 - - - E6 - - - D6 - B5 - G5 - - -",
                  "E6 - - - G6 - - - F#6 - E6 - D6 - B5 -",
                  "A5 - - - - - - - C#6 - E6 - A6 - - -"],
            p2="echo", bass="bounce", drums="k . h . s . h . k . h k s . h ."),
        A2=dict(
            chords=["D", "F#m", "G", "A", "Bm", "G", "Em|A", "D"],
            lead=["F#5 - - - A5 - D6 - - - F#6 - E6 - D6 -",
                  "C#6 - - - A5 - - - F#5 - A5 - C#6 - - -",
                  "B5 - - - D6 - G6 - - - F#6 - E6 - D6 -",
                  "E6 - - - - - - - C#6 - D6 - E6 - A5 -",
                  "F#6 - - - A6 - - - G6 - F#6 - D6 - - -",
                  "E6 - - - G6 - - - B6 - - - G6 - E6 -",
                  "E6 - - - D6 - C#6 - - - A5 - C#6 - E6 -",
                  "D6 - - - - - - - . . . . A5 - D6 -"],
            p2="harm", bass="bounce", drums="k . h . s . h . k . h k s . h ."),
        B=dict(
            chords=["Bm", "G", "D", "A", "Bm", "G", "E7", "A7"],
            lead=["D6 - - - - - F#6 - B5 - - - D6 - F#6 -",
                  "G6 - - - - - - - D6 - B5 - G5 - B5 -",
                  "A5 - - - F#5 - A5 - D6 - - - F#6 - A6 -",
                  "E6 - - - - - - - C#6 - - - A5 - - -",
                  "B5 - - - D6 - F#6 - B6 - - - A6 - F#6 -",
                  "G6 - - - - - E6 - D6 - B5 - D6 - G6 -",
                  "G#6 - - - E6 - - - B5 - D6 - E6 - G#6 -",
                  "A6 - - - - - - - G6 - - - E6 - C#6 -"],
            p2="chip", chip="x . . x . . x . x . . x . . x .", lead_duty=0.25,
            bass="walk", drums="k . h . s . h . k . h . s . h h"),
        A3=dict(
            base="A2", p2="arp", bass="octave", drums="k . h k s . h . k . h k s . h ."),
    ),
    form=["intro", "intro2", "intro3", "intro4", "A", "A2", "B", "A3"],
)

# Main menu: F major, 104 BPM with a little swing. Calm "pick your file" music, warm and unhurried.
SONGS["menu"] = _room(
    104, ("F", "major"), 0.12, 0.25, 0.08, "soft", ("harm", "echo", "arp"), "bounce",
    "k . . . s . . h k . . . s . . .", ". . s . . s t .",
    ["A5 - - - C6 - - - F6 - - - E6 - C6 -",
     "D6 - - - - - - - A5 - - - F5 - - -",
     "D6 - - - F6 - - - Bb5 - - - D6 - - -",
     "C6 - - - - - - - G5 - A5 - Bb5 - - -",
     "A5 - - - F5 - A5 - C6 - - - F6 - - -",
     "E6 - - - - - C6 - A5 - - - E5 - - -",
     "F5 - - - Bb5 - - - D6 - - - F6 - D6 -",
     "E6 - - - - - - - G5 - - - . . . ."],
    ["F", "Dm", "Bb", "C", "F", "Am", "Bb", "C"],
    ["D6 - - - Bb5 - - - C6 - - - E6 - - -",
     "F6 - - - - - - - . . . . . . . ."],
    ["F", "Dm", "Bb", "C", "F", "Am", "Bb|C", "F"],
    ["D6 - - - - - F6 - D6 - - - Bb5 - - -",
     "C6 - - - E6 - - - G6 - - - E6 - - -",
     "A5 - - - C6 - - - E6 - - - C6 - A5 -",
     "D6 - - - - - - - F5 - A5 - D6 - - -",
     "G5 - - - Bb5 - - - D6 - - - G6 - - -",
     "E6 - - - - - - - C6 - - - G5 - - -",
     "A5 - - - C6 - - - F6 - - - A6 - - -",
     "G6 - - - - - - - E6 - - - Bb5 - - -"],
    ["Bb", "C", "Am", "Dm", "Gm", "C", "F", "C7"])

# =============================================================================================
# Neo Continent duel (user, 2026-12-16: redesign): C# minor, 156 BPM. A new land: a hook that leaps up
# a sixth and keeps running, an E major answer that climbs, a stop-start breakdown. Original melodies.
# =============================================================================================
SONGS["duel_neo"] = dict(
    bpm=156, key=("C#", "minor"), swing=0.0,
    lead=dict(duty=0.25, vol=11, per=0.07, floor=7),
    bass=dict(table="tri"),
    fill="s s . s t t S S",
    sections=dict(
        intro=dict(intro=True, chords=["C#m", "G#7"],
                   lead=[R, "G#4 - C#5 - E5 - G#5 - B5 - - - C6 - - -"],
                   p2="arp", bass="drive", drums="K . h . K . h . K . h . S . S S"),
        A=dict(
            chords=["C#m", "A", "E", "B", "C#m", "A", "F#m", "G#7"],
            lead=["C#6 - - - G#5 - - - E5 - G#5 - C#6 - D#6 -",
                  "E6 - - - - - C#6 - A5 - - - C#6 - E6 -",
                  "B5 - - - G#5 - E5 - - - G#5 - B5 - E6 -",
                  "D#6 - - - - - - - B5 - - - F#5 - - -",
                  "C#6 - - - G#5 - - - E5 - G#5 - C#6 - E6 -",
                  "A6 - - - - - E6 - C#6 - - - E6 - A6 -",
                  "F#6 - - - E6 - - - C#6 - - - A5 - - -",
                  "C6 - - - D#6 - - - G#6 - - - F#6 - D#6 -"],
            p2="echo", bass="drive", drums="K . h k S . h k K . h k S . h h"),
        A2=dict(base="A", p2="harm", bass="syncop"),
        B=dict(
            chords=["A", "B", "G#m", "C#m", "F#m", "B", "E", "G#7"],
            lead=["C#6 - - - - - E6 - A6 - - - G#6 - E6 -",
                  "F#6 - - - - - - - D#6 - - - B5 - - -",
                  "B5 - - - D#6 - - - G#6 - - - F#6 - D#6 -",
                  "E6 - - - - - - - C#6 - - - G#5 - - -",
                  "A5 - - - C#6 - - - F#6 - - - E6 - C#6 -",
                  "D#6 - - - F#6 - - - B6 - - - A6 - F#6 -",
                  "G#6 - - - - - E6 - B5 - - - E6 - G#6 -",
                  "C6 - - - - - - - D#6 - - - G#6 - - -"],
            p2="chip", chip="x . x . . x . x x . x . . x . x", lead_duty=0.5,
            bass="gallop", drums="K . h k S . h . K . h k S . h k"),
        C=dict(
            chords=["F#m", "G#m", "A", "B", "F#m", "G#m", "A", "G#7"],
            lead=["A5 - . A5 - . C#6 - F#6 - - - E6 - C#6 -",
                  "B5 - . B5 - . D#6 - G#6 - - - F#6 - D#6 -",
                  "C#6 - . C#6 - . E6 - A6 - - - G#6 - E6 -",
                  "D#6 - . D#6 - . F#6 - B6 - - - A6 - F#6 -",
                  "A6 - - - G#6 - - - F#6 - - - C#6 - - -",
                  "G#6 - - - F#6 - - - D#6 - - - B5 - - -",
                  "C#6 - - - E6 - - - A6 - - - G#6 - F#6 -",
                  "G#6 - - - - - - - - - - - . . . ."],
            p2="harm", bass="syncop", drums="K . . . S . . . K . K . S . h h"),
        A3=dict(base="A", p2="arp", bass="gallop", drums="K . h k S . h k K . h k S . h h"),
    ),
    form=["intro", "A", "A2", "B", "C", "A3"],
)

# =============================================================================================
# Neo club leaders (user, 2026-12-16: redesign): F minor, 172 BPM. A rumbling call, a hook that jumps
# a fifth, a heroic A-flat major middle and a dark stop-start break that drops back home. Original.
# =============================================================================================
SONGS["master_neo"] = dict(
    bpm=172, key=("F", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.07, floor=8),
    bass=dict(table="saw"),
    fill="S . s s S s t t",
    sections=dict(
        intro=dict(intro=True,
            chords=["Fm", "Fm", "Db", "C7"],
            lead=[R, "C5 . . C5 . . C5 . Db5 . . Db5 . . C5 .",
                  "F5 . F5 . Ab5 . F5 . C6 - - - Bb5 - Ab5 -",
                  "G5 - - - - - - - E5 - - - G5 - Bb5 -"],
            p2="arp", bass="drive", drums="K . h . K . h . K . h . S . S S"),
        A=dict(
            chords=["Fm", "Db", "Bbm", "C", "Fm", "Db", "Eb", "C7"],
            lead=["F5 - - - C6 - - - Ab5 - F5 - C6 - Db6 -",
                  "C6 - - - - - Ab5 - F5 - - - Ab5 - Db6 -",
                  "Bb5 - - - Db6 - - - F6 - - - Eb6 - Db6 -",
                  "C6 - - - - - - - E5 - - - G5 - Bb5 -",
                  "F5 - - - C6 - - - Ab5 - F5 - C6 - F6 -",
                  "Ab6 - - - - - F6 - Db6 - - - F6 - Ab6 -",
                  "G6 - - - - - Eb6 - Bb5 - - - G5 - Bb5 -",
                  "E6 - - - G6 - - - Bb6 - - - G6 - E6 -"],
            p2="echo", bass="drive", drums="K . h k S . h k K . h k S . h h"),
        A2=dict(
            chords=["Fm", "Db", "Bbm", "C", "Db", "Bbm", "Gdim|C7", "Fm"],
            lead=["F5 - - - C6 - - - Ab5 - F5 - C6 - Db6 -",
                  "C6 - - - - - Ab5 - F5 - - - Ab5 - Db6 -",
                  "Bb5 - - - Db6 - - - F6 - - - Eb6 - Db6 -",
                  "C6 - - - - - - - E5 - - - G5 - Bb5 -",
                  "F6 - - - - - Eb6 - Db6 - - - C6 - - -",
                  "Db6 - - - F6 - - - Bb6 - - - Ab6 - - -",
                  "Bb5 - - - Db6 - - - E6 - - - G6 - - -",
                  "F6 - - - - - - - - - - - . . . ."],
            p2="harm", bass="drive", drums="K . h k S . h k K . h k S . h h"),
        B=dict(
            chords=["Ab", "Eb", "Fm", "Db", "Bbm", "Eb", "C", "C7"],
            lead=["C6 - - - - - Eb6 - Ab6 - - - G6 - Eb6 -",
                  "G6 - - - - - - - Eb6 - - - Bb5 - - -",
                  "Ab5 - - - C6 - - - F6 - - - Eb6 - C6 -",
                  "Db6 - - - - - - - F6 - - - Ab6 - - -",
                  "Bb6 - - - Ab6 - - - F6 - - - Db6 - - -",
                  "Eb6 - - - G6 - - - Bb6 - - - G6 - Eb6 -",
                  "E6 - - - G6 - - - C6 - - - - - - -",
                  "Bb5 - - - C6 - - - E6 - - - G6 - - -"],
            p2="chip", chip="x . x . . x . x x . x . . x . x", lead_duty=0.25,
            bass="gallop", drums="K . h k S . h . K . h k S . h k"),
        C=dict(
            chords=["Db", "C", "Bbm", "C", "Db", "Eb", "C", "C7b9"],
            lead=["Ab5 - . Ab5 - . Db6 - F6 - - - Eb6 - Db6 -",
                  "C6 - . C6 - . E6 - G6 - - - F6 - E6 -",
                  "Db6 - . Db6 - . F6 - Bb6 - - - Ab6 - F6 -",
                  "E6 - - - - - - - G6 - - - Bb6 - - -",
                  "F6 - - - Db6 - - - Ab5 - - - F5 - - -",
                  "G5 - - - Bb5 - - - Eb6 - - - G6 - - -",
                  "E6 - - - - - - - C6 - - - G5 - - -",
                  "Db6 - - - - - - - C6 - Bb5 - G5 - E5 -"],
            p2="harm", bass="syncop", drums="K . . . S . . . K . K . S . h h"),
        A3=dict(base="A", p2="arp", bass="gallop", drums="K . h k S . h k K . h k S . h h"),
    ),
    form=["intro", "A", "A2", "B", "C", "A3"],
)


# Trading Post listening demo: Counter Offer. Original score, not used by the game.
# A short pulse call at the card counter leaves space for its answer. The last bar
# of the body echoes the intro's F7 pickup, so both resolve naturally to the Bb hook.
SONGS["trading_post_counter_offer_preview"] = dict(
    bpm=116, key=("Bb", "major"), swing=0.06,
    lead=dict(duty=0.25, vol=10, per=0.105, floor=5),
    bass=dict(table="soft", gain=0.55), drum_vol=0.36,
    form=["intro", "A", "A2", "B", "C", "A3"],
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["Eb6","Cm7","Bb6","F7"],
            lead=[". . . . G4 - Bb4 - - - Eb5 - - - . .",
                  "G4 - - - C5 - Eb5 - - - . . . . . .",
                  "F4 - Bb4 - - - D5 - - - - - . . . .",
                  "A4 - - - C5 - - Eb5 - - C5 - . . . ."],
            p2="counter", p2_bars=[". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . Bb4 - C5 -",
                                  ". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . . . . ."],
            bass="half", drums=". . . . . . . . . . . . . . . ."),
        A=dict(nofill=True,
            chords=["Bb6","Gm7","Ebmaj7","F7"],
            lead=["D5 - - F5 G5 - F5 - - - . . . . . .",
                  "Bb4 - - D5 G5 - F5 - - - . . . . . .",
                  "Eb5 - - - G5 - Bb5 - G5 - - - . . . .",
                  "A5 - - F5 Eb5 - - C5 - - . . . . . ."],
            p2="counter", p2_bars=[". . . . . . . . . . . Bb4 - C5 - .",
                                  ". . . . . . . . . . . G4 - Bb4 - .",
                                  ". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . A4 - C5 - ."],
            bass="half", drums="k . . . . . . . . . h . . . . ."),
        A2=dict(nofill=True,
            chords=["Bb6","Gm7","Cm7","F7"],
            lead=["D5 - - F5 G5 - F5 - - - . . . . . .",
                  "Bb4 - - D5 G5 - F5 - - - . . . . . .",
                  "Eb5 - - G5 Bb5 - G5 - - - . . . . . .",
                  "A4 - - C5 Eb5 - - D5 - C5 - . . . . ."],
            p2="counter", p2_bars=[". . . . . . . . . . . Bb4 - C5 - .",
                                  ". . . . . . . . . . . G4 - Bb4 - .",
                                  ". . . . . . . . . . . Eb4 - G4 - .",
                                  ". . . . . . . . . . . . . . . ."],
            bass="half", drums="k . . . . . . . . . h . . . . ."),
        B=dict(nofill=True,
            chords=["Gm7","Dm7","Eb6","F7"],
            lead=[". . G4 - - - Bb4 - D5 - - - - - . .",
                  "F5 - - - A5 - F5 - - D5 - - . . . .",
                  "Bb4 - - - Eb5 - - - G5 - F5 - Eb5 - . .",
                  "C5 - - - A4 - - - C5 - - - . . . ."],
            p2="counter", p2_bars=[". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . . Eb4 - ."],
            bass="half", drums="k . . . . . h . . . . . s . . ."),
        C=dict(nofill=True,
            chords=["Cm7","Ebmaj7","Bb6","F7"],
            lead=[". . C5 - G5 - - - Eb5 - - - . . . .",
                  ". . Bb4 - Eb5 - - - G5 - - - . . . .",
                  "D5 - - - F5 - - D5 Bb4 - - - - . . .",
                  "A4 - - - C5 - - Eb5 - - C5 - . . . ."],
            p2="counter", p2_bars=[". . . . . . . . . . . . Bb4 - G4 -",
                                  ". . . . . . . . . . . . G4 - Bb4 -",
                                  ". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . . . . ."],
            bass="half", drums=". . . . . . . . . . . . . . . ."),
        A3=dict(nofill=True,
            chords=["Bb6","Gm7","Eb6","F7"],
            lead=["D5 - - F5 G5 - F5 - - - . . . . . .",
                  "Bb4 - - D5 G5 - F5 - - - . . . . . .",
                  "G5 - - - Eb5 - - - C5 - Bb4 - . . . .",
                  "A4 - - - C5 - - Eb5 - - C5 - . . . ."],
            p2="counter", p2_bars=[". . . . . . . . . . . Bb4 - C5 - .",
                                  ". . . . . . . . . . . G4 - Bb4 - .",
                                  ". . . . . . . . . . . . . . . .",
                                  ". . . . . . . . . . . . . . . ."],
            bass="half", drums="k . . . . . . . . . h . . . . ."),
    ),
)


# Grandmaster Stadium area, original full redesign: Standard of the Grandmasters.
# One-time procession; lower pulse responses, stately walking bass,
# vaulted gallery detour, and a leading-tone return to the main crest.
SONGS["neo_stadium_elite_preview"] = dict(
    bpm=136, key=("G", "minor"), swing=0.0,
    lead=dict(duty=0.5, vol=11, per=0.11, floor=7),
    bass=dict(table="tri", gain=1.04),
    drum_vol=0.67,
    fill="k . . . s . t .",
    form=["intro", "A", "B", "C", "A2"],
    sections=dict(
        intro=dict(
        intro=True, nofill=True,
        chords=["Gm","Eb","Cm","D7"],
        lead=[
            "G4 - - - - - D5 - G5! - - - - - . .",
            "Bb4 - - - Eb5 - - - G5 - - - - - . .",
            "C5 - - - Eb5 - G5 - C6! - - - Bb5 - - -",
            "A5 - - - - - C6 - A5 - - - F#5 - - -",
        ],
        p2="harm", bass="octave", drums="k . . . . . . . k . . . . . . ."
        ),
        A=dict(
        chords=["Gm","Cm","Eb","D7","Gm","Bb","Cm","D7"],
        lead=[
            "G5! - - - - D5 G5 - Bb5! - - - A5 - . .",
            "G5 - - - Eb5 - C5 - Eb5 - - - - - . .",
            "Bb4 - - Eb5 G5! - - - F5 - Eb5 - Bb4 - - -",
            "D5! - - - A5 - G5 - F#5 - - - - - C5 -",
            "G5! - - - - D5 G5 - Bb5! - - - D6 - . .",
            "C6 - Bb5 - F5 - - - G5 - F5 - D5 - - -",
            "Eb5 - - - G5 - C6! - Bb5 - G5 - Eb5 - - -",
            "D5! - - - F#5 - A5 - C6 - - - A5 - F#5 -",
        ],
        p2="counter", bass="walk", drums="k . . . . . h . k . . . s . . .",
        p2_bars=[
            "G4 - - - . . . . D4 - - - C5 - Bb4 -",
            "C4 - - - . . . . Eb4 - - - G4 - - -",
            "Eb4 - - - G4 - Bb4 - Eb4 - - - . . . .",
            "D4 - - - F#4 - A4 - D4 - - - A4 - F#4 -",
            "G4 - - - . . . . D4 - - - Bb4 - D5 -",
            "Bb3 - - - F4 - - - D4 - - - F4 - - -",
            "C4 - - - Eb4 - - - G4 - - - C5 - - -",
            "A3 - - - D4 - - - F#4 - - - A4 - - -",
        ]
        ),
        B=dict(
        lead_duty=0.25,
        chords=["Bb","F","Eb","Cm","Gm","Ab","Gm","D7"],
        lead=[
            "D5 - - - F5 - - - Bb5! - - - - - A5 -",
            "G5 - F5 - C5 - - - A4 - - - C5 - - -",
            "Eb5 - - - Bb4 - Eb5 - G5 - - - - - F5 -",
            "Eb5 - C5 - G5 - - - Eb5 - - - C5 - - -",
            "D5 - - - G5 - - - Bb5 - - - G5 - - -",
            "Ab5! - - - - - Eb5 - C5 - - - Eb5 - - -",
            "D5 - - - Bb4 - D5 - G5! - - - Bb5 - - -",
            "A5 - - - - - G5 - F#5 - - - D5 - - -",
        ],
        p2="harm", bass="walk", drums="k . . . . . . . k . . . . . h ."
        ),
        C=dict(
        lead_duty=0.25, echo=4,
        chords=["Cm","Eb","Gm","D7","Cm","Bb","Eb","D7"],
        lead=[
            "G4 - - - C5 - - - Eb5 - - - - - . .",
            "Bb4 - - - G5 - - - F5 - - - Eb5 - - -",
            "D5 - - - G5 - D5 - Bb4 - - - D5 - - -",
            "A4 - - - D5 - - - F#5 - - - - - . .",
            "G4 - - - C5 - - - Eb5 - - - G5 - - -",
            "F5 - - - D5 - - - Bb4 - - - F5 - - -",
            "G5! - - - - - Eb5 - Bb5 - - - G5 - - -",
            "A5! - - - - - G5 - F#5 - - - A5 - - -",
        ],
        p2="echo", bass="octave", drums="k . . . . . h . . . . . s . . ."
        ),
        A2=dict(
        chords=["Gm","Cm","Eb","D7","Gm","Bb","Cm","D7"],
        lead=[
            "G5! - - - - D5 G5 - Bb5! - - - A5 - . .",
            "G5 - - - Eb5 - C5 - Eb5 - - - - - . .",
            "Bb4 - - Eb5 G5! - - - F5 - Eb5 - Bb4 - - -",
            "D5! - - - A5 - G5 - F#5 - - - - - C5 -",
            "G5! - - - - D5 G5 - Bb5! - - - D6 - . .",
            "C6 - Bb5 - F5 - - - G5 - Bb5 - D6! - - -",
            "C6 - - - Bb5 - - - G5 - Eb5 - C5 - - -",
            "D5! - - - A4 - - - F#5 - - - A5 - F#5 -",
        ],
        p2="harm", bass="octave", drums="k . . . . . h . k . h . s . . ."
        ),
    ),
)


# Schooner Shade (Gull Pier audition): softly swaying Ab major and a harbour motif.
SONGS["gull_pier_shore_preview"] = dict(
    bpm=200, key=("Ab", "major"), swing=0.14,
    lead=dict(duty=0.25, vol=10, per=0.073, floor=5),
    bass=dict(table="tri", gain=0.52), drum_vol=0.18,
    form=["intro", "A", "A2", "B", "A3"],
    sections=dict(
        intro=dict(intro=True, nofill=True, p2="echo", echo=5, bass="walk", drums=". . . . . . . . . . h . . . . .",
            chords=["Abadd9","Fm7","Dbmaj7","Eb7"],
            lead=[
                "Bb4 - - - - . . Eb5 - - Ab5 - - - . .",
                "G5 - - - - . Eb5 - - - C5 - - . . .",
                "F5 - - - Eb5 - - - Bb4 - - - - . . .",
                "C5 - - - Bb4 - - G4 - - - - . . Bb4 -",
            ],
        ),
        A=dict(nofill=True, p2="echo", echo=5, bass="walk", drums=". . . . . . h . . . . . . . . .",
            chords=["Abadd9","Dbmaj7","Fm7","Cm7","Bbm7","Ab/C","Dbadd9","Eb7"],
            lead=[
                "Eb5 - - - . . Bb5 - - G5 - F5 - - . .",
                "Ab5 - - - - . F5 - - Eb5 - - Db5 - - .",
                "C5 - - - . . Eb5 - - F5 - Ab5 - - . .",
                "G5 - - - - Eb5 - - C5 - - - Bb4 - . .",
                "Db5 - - - . . C5 - - Bb4 - - F4 - - .",
                "Eb5 - - C5 - - . . Eb5 - - - Ab5 - - .",
                "F5 - - - - Ab5 - - Bb5 - - Ab5 - - . .",
                "G5 - - - . . F5 - Eb5 - - Bb4 - - . .",
            ],
        ),
        A2=dict(nofill=True, p2="harm", bass="walk", drums=". . . . . . . . . . . . h . . .",
            chords=["Abmaj7","Dbadd9","Fm7","Cm7","Bbm7","Ab/C","Dbadd9|Bbm7","Ebsus4|Eb7"],
            lead=[
                "Eb5 - - - . . Bb5 - - Ab5 - G5 - - . .",
                "F5 - - - - . Eb5 - - Bb4 - - Db5 - - .",
                "C5 - - - . . Ab5 - - F5 - Eb5 - - . .",
                "G5 - - - - Eb5 - - C5 - - - Bb4 - . .",
                "F5 - - - . . Db5 - - C5 - - Bb4 - - .",
                "Eb5 - - C5 - - . . Eb5 - - - Bb5 - - .",
                "Ab5 - - - - F5 - - Db5 - - F5 - - . .",
                "Bb5 - - - . . Ab5 - G5 - - Eb5 - - . .",
            ],
        ),
        B=dict(nofill=True, p2="echo", echo=7, bass="walk", drums=". . . . . . . . h . . . . . . .",
            chords=["Fm7","Bbm7","Dbmaj7","Cm7","Bbm7","Fm/Ab","Dbadd9","Eb7"],
            lead=[
                "C5 - - - - . F5 - - - - Eb5 - - . .",
                "Db5 - - - . . Ab4 - - - - Bb4 - - . .",
                "F5 - - - - Ab5 - - C6 - - - Bb5 - - .",
                "G5 - - - . . Eb5 - - G5 - - C5 - - .",
                "F5 - - - Db5 - - - . . Ab4 - - - . .",
                "C5 - - - F5 - - Eb5 - - C5 - - - . .",
                "Bb4 - - - F5 - - - Eb5 - - Db5 - - . .",
                "Bb4 - - - Eb5 - - F5 - - G5 - - - . .",
            ],
        ),
        A3=dict(nofill=True, p2="echo", echo=5, bass="walk", drums=". . . . . . . . . . h . . . . .",
            chords=["Abadd9","Dbmaj7","Bbm7|Dbadd9","Ebsus4|Eb7"],
            lead=[
                "Eb5 - - - . . Bb5 - - G5 - F5 - - . .",
                "Ab5 - - - - . F5 - - Eb5 - - Db5 - - .",
                "C5 - - Db5 - - F5 - - Eb5 - - - . . .",
                "Bb4 - - - C5 - G4 - - - Eb5 - - - . .",
            ],
        ),
    ),
)


# Gull Pier audition: Coconut Boardwalk. Original breezy syncopated beach loop.
# Reference roles: Island's bounce, Water Club's bright pulse color; no notes borrowed.
SONGS["gull_pier_coconut_boardwalk_preview"] = dict(
    bpm=138, key=("G", "major"), swing=0.09,
    lead=dict(duty=0.25, vol=10, per=0.109, floor=6),
    bass=dict(table="tri", gain=0.55), drum_vol=0.40,
    form=["intro", "A", "A2", "B", "C", "A3"],
    sections=dict(
        intro=dict(intro=True, nofill=True,
            chords=["Cadd9","G6","Am7","D7"],
            lead=[". . E5 G5 - - E5 - D5 - . . . . . .",
                  ". . D5 G5 - - B5 - A5 - G5 - . . . .",
                  ". . C5 - E5 - A5 - - G5 E5 - . . . .",
                  "F#5 - - E5 D5 - - C5 A4 - . . . . . ."],
            p2="counter", p2_bars=[". . . E4 . . . . G4 . . . E4 . . .",
                                  ". . . B4 . . . . D5 . . . . . . .",
                                  ". . . C4 . . . . E4 . . . C4 . . .",
                                  ". . . F#4 . . . . C5 . . . . . . ."],
            bass="bounce", drums="k . . . . . h . . . . . . . h ."),
        A=dict(nofill=True,
            chords=["G6","Cadd9","Em7","Am7|D7"],
            lead=[". . B4 - D5 E5 - - D5 - B4 - . . . .",
                  ". . C5 - E5 G5 - - A5 - G5 - E5 - . .",
                  ". . B4 - E5 G5 - - D5 - E5 - - . . .",
                  "C5 - - E5 G5 - A5 - F#5 - - E5 D5 - . ."],
            p2="counter", p2_bars=[". . . B4 . . . . D5 . . . B4 . . .",
                                  ". . . E4 . . . . G4 . . . . . . .",
                                  ". . . G4 . . . . B4 . . . G4 . . .",
                                  ". . . E4 . . . . C5 . . . . . . ."],
            bass="bounce", drums="k . . h . . m . k . . h s . h ."),
        A2=dict(nofill=True,
            chords=["G6","Cadd9","Bm7","Am7|D7"],
            lead=[". . B4 - D5 E5 - - D5 - B4 - . . . .",
                  ". . C5 - E5 G5 - - B5 - A5 - G5 - . .",
                  "F#5 - - A5 B5 - - A5 F#5 - D5 - F#5 - . .",
                  "E5 - - G5 A5 - C6 - A5 - F#5 - D5 - . ."],
            p2="counter", p2_bars=[". . . B4 . . . . D5 . . . B4 . . .",
                                  ". . . E4 . . . . G4 . . . . . . .",
                                  ". . . D4 . . . . A4 . . . D4 . . .",
                                  ". . . C5 . . . . F#4 . . . . . . ."],
            bass="bounce", drums="k . . h . . m . k . . h s . h ."),
        B=dict(nofill=True,
            chords=["Cmaj7","G6","Bm7","D7"],
            lead=["E5 - G5 - B5 - - - G5 - E5 - G5 - . .",
                  "D5 - E5 - G5 - - - D5 - B4 - D5 - . .",
                  ". . F#5 - D5 - B4 - - A4 D5 - F#5 - . .",
                  "A5 - - C6 A5 - - F#5 D5 - - - . . . ."],
            p2="counter", p2_bars=[". . . E4 . . . . B4 . . . E4 . . .",
                                  ". . . B4 . . . . E4 . . . . . . .",
                                  ". . . F#4 . . . . D4 . . . F#4 . . .",
                                  ". . . A4 . . . . C5 . . . . . . ."],
            bass="bounce", drums="k . . h . . m . k . . h s . h ."),
        C=dict(nofill=True,
            chords=["Em7","C6","Am7","D7"],
            lead=["B4 - E5 - G5 - B5 - D6 - - - B5 - . .",
                  "G5 - - - E5 - C5 - A4 - - E5 G5 - . .",
                  "C6 - - A5 G5 - - E5 C5 - E5 - G5 - . .",
                  "F#5 - - E5 D5 - - C5 A4 - . . . . . ."],
            p2="counter", p2_bars=[". . . G4 . . . . D5 . . . G4 . . .",
                                  ". . . E4 . . . . A4 . . . . . . .",
                                  ". . . C4 . . . . G4 . . . C4 . . .",
                                  ". . . F#4 . . . . C5 . . . . . . ."],
            bass="bounce", drums="k . . . . . h . k . . . . . h ."),
        A3=dict(nofill=True,
            chords=["G6","Cadd9","Em7","Am7|D7"],
            lead=[". . B4 - D5 E5 - - D5 - B4 - . . . .",
                  ". . C5 - E5 G5 - - A5 - G5 - E5 - . .",
                  ". . B4 - E5 G5 - - B5 - A5 - G5 - . .",
                  "E5 - - G5 A5 - C6 - A5 - F#5 - D5 - . ."],
            p2="counter", p2_bars=[". . . B4 . . . . D5 . . . B4 . . .",
                                  ". . . E4 . . . . G4 . . . . . . .",
                                  ". . . G4 . . . . D5 . . . G4 . . .",
                                  ". . . C5 . . . . F#4 . . . . . . ."],
            bass="bounce", drums="k . . h . . m . k . . h s . h ."),
    ),
)


# Sea-Glass Steps: original Gull Pier audition; preview only.
SONGS["gull_pier_seaglass_preview"] = dict(
    bpm=132, key=("D", "major"), swing=0.16,
    lead=dict(duty=0.25, vol=11, per=0.074, floor=6), bass=dict(table="tri", gain=0.67), drum_vol=0.3,
    form=["intro", "A", "A2", "B", "A3"],
    sections=dict(
        intro=dict(
            chords=["Gmaj7", "Asus4"],
            lead=[
                "B4 - . D5 - . F#5 - - - . . E5 - . .",
                "D5 - - - . . E5 - - . . A4 - - . .",
            ],
            bass="half",
            drums=". . . . . . h . . . . . . . m .",
            nofill=True,
            intro=True,
            lead_duty=0.125,
            p2="counter",
            p2_bars=[
                ". . . . . . . . . . G4 - . . . .",
                ". . . . E4 - . . . D4 - . . . E4 .",
            ],
        ),
        A=dict(
            chords=["Dadd9", "Gmaj7", "Em7", "A6", "D6", "G6", "F#m7", "Em7|A7"],
            lead=[
                ". . F#5 - . A5 - - . E5 - . F#5 - - .",
                "D5 - - - - . . F#5 B5 - . . A5 - . .",
                ". . E5 - . G5 - - . D5 - . E5 - - .",
                "C#5 - - . E5 - . . B4 - . C#5 . . E5 -",
                ". . F#5 - . A5 - - . E5 - . F#5 - - .",
                "D5 - - - . . B4 - D5 . G5 - - - . .",
                "F#5 - - . A5 - - . D6 - - . C#6 - . .",
                "B5 - . G5 - . E5 - . C#5 - - - . . .",
            ],
            bass="syncop",
            drums="k . . h . . m . . . h . s . . h",
            nofill=True,
            p2="counter",
            p2_bars=[
                "A4 - . . . . . . D5 . . A4 . . . D5",
                ". . . . . B4 - . . . D5 - . . F#4 -",
                "B4 - . . . . . . G4 . . B4 . . . G4",
                ". . . A4 . . F#4 - . . A4 . E4 - . .",
                "A4 - . . . . . . D5 . . A4 . . . D5",
                ". . . . B4 - . . . . . . . . D5 -",
                ". . . C#5 . . . E5 . . . F#4 . . A4 -",
                ". . B4 . . G4 . . E4 . . . . A4 - .",
            ],
        ),
        A2=dict(
            chords=["D6", "Bm7", "Gmaj7", "A6", "Dadd9", "Gmaj7", "Em7", "A7"],
            lead=[
                ". . F#5 - . A5 - - . E5 - . F#5 - - .",
                "D5 - - - - . . F#5 B5 - . . A5 - . .",
                ". . G5 - . E5 - - . G5 - . B5 - - .",
                "A5 - - - - . . E5 - . F#5 - . E5 - .",
                ". . F#5 - . A5 - - . E5 - . F#5 - - .",
                "D5 - - . F#5 - . . B5 - - - . A5 - .",
                ". G5 - . . B5 - - . A5 - . F#5 - - .",
                "E5 - - . C#5 - - . . B4 - . C#5 - - .",
            ],
            bass="syncop",
            drums="k . h . . . m . . k h . s . h .",
            nofill=True,
            p2="harm",
            lead_duty=0.5,
        ),
        B=dict(
            chords=["Gmaj7", "D6", "Bm7", "F#m7", "Em7", "G6", "Dadd9", "E7|A7"],
            lead=[
                "B5 - - - - - . A5 - . . F#5 - - - .",
                ". . ~E5 - . . F#5 - - . . D5 - - . .",
                "F#5 - - - . . B5 - . ~C#6 - - - . . .",
                "A5 - - - - . . F#5 - . . E5 - - . .",
                "G5 - - . B5 - . D6 - - - . . B5 - .",
                ". . A5 - - . G5 - - - . . D5 - - .",
                "F#5 - - - - - . . A5 - - . E5 - . .",
                "D5 - - . . G#5 - . E5 - - . . C#5 - .",
            ],
            bass="walk",
            drums=". . . . . . h . . . . . . . m .",
            nofill=True,
            lead_duty=0.125,
            p2="counter",
            p2_bars=[
                ". . . . . . D5 . . F#4 - . . . . D5",
                "A4 - . . D5 - . . . A4 - . . . F#4 -",
                ". . . . D5 - . . A4 . . . . B4 - .",
                ". . . . . C#5 - . . A4 - . . . F#4 -",
                ". . . B4 . . E5 . . . . G4 - . . D5",
                "B4 - . . . D5 . . . . E5 - . . . B4",
                ". . . . . . A4 - . . . D5 . . F#4 -",
                ". . . B4 - . . G#4 . . . A4 - . . E4",
            ],
        ),
        A3=dict(
            chords=["Dadd9", "Gmaj7", "Em7|G6", "Asus4|A7"],
            lead=[
                ". . F#5 - . A5 - - . E5 - . F#5 - - .",
                "D5 - - - - . . F#5 B5 - . . A5 - . .",
                ". . E5 - . G5 - - . B5 - . A5 - - .",
                "G5 - . E5 - . D5 - . C#5 - . . E5 C#5 .",
            ],
            bass="syncop",
            drums="k . . h . . m . . . h . s . . h",
            nofill=True,
            p2="counter",
            p2_bars=[
                "A4 - . . . . . . D5 . . A4 . . . D5",
                ". . . . . B4 - . . . D5 - . . F#4 -",
                "B4 - . . . . . . G4 . . B4 . . . D5",
                ". . D4 . . A4 . . E4 . . A4 - . . .",
            ],
        ),
    ),
)



# =============================================================================================
# Places redone (user, 2026-12-17). All three original.
# Gull Pier: D major, 112 BPM, a lazy breeze over the boards; the echo is the gulls answering.
# =============================================================================================
SONGS["gull_pier"] = dict(
    bpm=112, key=("D", "major"), swing=0.1,
    lead=dict(duty=0.25, vol=11, per=0.1, floor=6),
    bass=dict(table="tri"),
    fill="s . . s t . t .",
    sections=dict(
        intro=dict(intro=True,
            chords=["D", "A"],
            lead=[". . . . . . . . A4 - D5 - F#5 - A5 -",
                  "G5 - F#5 - E5 - - - C#5 - - - A4 - - -"],
            p2="arp", bass="octave", drums="k . . . h . . . k . . . s . h ."),
        A=dict(
            chords=["D", "Bm", "G", "A", "D", "Bm", "Em", "A7"],
            lead=["F#5 - - - A5 - - - D6 - - - C#6 - B5 -",
                  "B5 - - - F#5 - - - - - D5 - F#5 - - -",
                  "G5 - - - B5 - D6 - - - B5 - G5 - E5 -",
                  "E5 - - - - - - - C#5 - E5 - A5 - - -",
                  "F#5 - - - A5 - - - D6 - - - E6 - F#6 -",
                  "D6 - - - B5 - - - F#5 - - - B5 - - -",
                  "G5 - - - E5 - G5 - B5 - - - A5 - G5 -",
                  "E5 - - - - - - - . . . . A4 - C#5 -"],
            p2="echo", bass="walk", drums="k . h . s . h . k . h k s . h ."),
        B=dict(
            chords=["G", "A", "F#m", "Bm", "G", "A", "Bm|G", "A7"],
            lead=["B5 - - - - - A5 - G5 - - - D5 - - -",
                  "C#6 - - - - - B5 - A5 - - - E5 - - -",
                  "A5 - - - C#6 - - - F#6 - - - E6 - C#6 -",
                  "D6 - - - - - - - B5 - - - F#5 - - -",
                  "B5 - - - D6 - - - G6 - - - F#6 - E6 -",
                  "E6 - - - C#6 - - - A5 - - - C#6 - E6 -",
                  "F#6 - - - D6 - - - B5 - - - D6 - - -",
                  "C#6 - - - - - - - . . . . A5 - - -"],
            p2="harm", bass="octave", drums="k . h . s . h . k . h . s . o ."),
        A2=dict(base="A", p2="harm", bass="syncop", drums="k . h h s . h . k . h k s . h h"),
    ),
    form=["intro", "A", "B", "A2"],
)

# Trading Post: F major, 128 BPM, a busy market; the B section is the haggling in D minor.
SONGS["trading_post"] = dict(
    bpm=128, key=("F", "major"), swing=0.08,
    lead=dict(duty=0.5, vol=11, per=0.09, floor=6),
    bass=dict(table="tri"),
    fill="s s . s t t s .",
    sections=dict(
        intro=dict(intro=True,
            chords=["F", "C7"],
            lead=["F5 . A5 . C6 . A5 . F5 . . . C5 - - -",
                  "D5 . E5 . G5 . Bb5 . A5 - G5 - E5 - C5 -"],
            p2="chip", bass="octave", drums="k . h . s . h . k . h . s s s s"),
        A=dict(
            chords=["F", "Dm", "Bb", "C", "F", "Am", "Gm|C7", "F"],
            lead=["A5 - C6 - . . A5 - F5 - G5 - A5 - - -",
                  "D6 - - - C6 - A5 - F5 - - - . . . .",
                  "D6 - . D6 - . F6 - D6 - Bb5 - G5 - - -",
                  "E6 - - - C6 - - - G5 - - - Bb5 - - -",
                  "A5 - C6 - . . A5 - F5 - G5 - A5 - C6 -",
                  "E6 - - - - - C6 - A5 - - - E5 - - -",
                  "Bb5 - A5 - G5 - Bb5 - E6 - D6 - C6 - Bb5 -",
                  "A5 - - - - - - - F5 . . . . . . ."],
            p2="echo", bass="walk", drums="k . h . s . h k k . h . s . h ."),
        B=dict(
            chords=["Dm", "A7", "Dm", "A7", "Bb", "F", "Gm", "C7"],
            lead=["D6 - . D6 . . F6 - E6 - D6 - A5 - - -",
                  "E6 - - - - - C#6 - A5 - - - . . . .",
                  "F5 - . F5 . . A5 - D6 - - - F6 - E6 -",
                  "E6 - - - - - - - . . . . A5 - C#6 -",
                  "D6 - - - F6 - - - D6 - Bb5 - F5 - - -",
                  "C6 - - - A5 - - - F5 - - - A5 - - -",
                  "Bb5 - - - D6 - - - G6 - - - F6 - D6 -",
                  "E6 - - - - - - - G5 - Bb5 - C6 - E6 -"],
            p2="harm", bass="syncop", drums="k . h k s . h . k . h k s . h ."),
        A2=dict(base="A", p2="chip", bass="drive", drums="k . h k s . h k k . h k s . h h"),
    ),
    form=["intro", "A", "B", "A2"],
)

# Neo Stadium: E major, 140 BPM, the big arena before the big names; a wide fanfare hook.
SONGS["neo_stadium"] = dict(
    bpm=140, key=("E", "major"), swing=0.0,
    lead=dict(duty=0.5, vol=12, per=0.09, floor=7),
    bass=dict(table="saw"),
    fill="s . s s S . S S",
    sections=dict(
        intro=dict(intro=True,
            chords=["E", "B"],
            lead=["E5 - - - B4 - E5 - G#5 - B5 - E6 - - -",
                  "D#6 - - - B5 - - - F#5 - - - B5 - D#6 -"],
            p2="arp", bass="octave", drums="K . . . S . . . K . K . S . S S"),
        A=dict(
            chords=["E", "C#m", "A", "B", "E", "G#m", "A|B", "E"],
            lead=["E6 - - - - - B5 - G#5 - B5 - E6 - F#6 -",
                  "G#6 - - - E6 - - - C#6 - - - E6 - - -",
                  "C#6 - - - E6 - A6 - - - G#6 - F#6 - E6 -",
                  "F#6 - - - - - - - D#6 - - - B5 - - -",
                  "E6 - - - - - B5 - G#5 - B5 - E6 - G#6 -",
                  "B6 - - - G#6 - - - D#6 - - - B5 - - -",
                  "C#6 - - - E6 - - - D#6 - - - F#6 - - -",
                  "E6 - - - - - - - . . . . B5 - D#6 -"],
            p2="echo", bass="drive", drums="k . h . s . h . k . h k s . h ."),
        B=dict(
            chords=["C#m", "G#m", "A", "E", "F#m", "B", "C#m|A", "B7"],
            lead=["C#6 - - - E6 - - - G#6 - - - E6 - C#6 -",
                  "D#6 - - - - - B5 - G#5 - - - B5 - - -",
                  "C#6 - - - A5 - C#6 - E6 - - - A6 - - -",
                  "G#6 - - - - - E6 - B5 - - - E6 - - -",
                  "F#6 - - - C#6 - - - A5 - - - C#6 - F#6 -",
                  "D#6 - - - - - - - F#6 - - - B6 - - -",
                  "G#6 - - - E6 - C#6 - A6 - - - E6 - C#6 -",
                  "B5 - - - - - - - D#6 - - - F#6 - - -"],
            p2="harm", bass="gallop", drums="K . h . S . h . K . h K S . h h"),
        A2=dict(base="A", p2="chip", bass="gallop", drums="K . h k S . h k K . h k S . h h"),
    ),
    form=["intro", "A", "B", "A2"],
)
