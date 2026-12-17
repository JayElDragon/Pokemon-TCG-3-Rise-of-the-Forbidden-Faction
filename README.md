# Pokemon TCG GB3: Rise of the Forbidden Faction

A fan-made sequel to the Pokemon Trading Card Game for the Game Boy Color, written in Python with pygame.
Explore TCG Island and the Neo Continent, beat the club masters, collect over a thousand cards and stop
the Forbidden Faction.

Runs on Windows, Linux, macOS and Android (phones and handhelds, touch or gamepad).

## Running the game

1. Install Python 3.11 or newer.
2. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
3. Start it from the `game` folder:
   ```
   cd game
   python main.py
   ```

## Folders

| Folder | What is in it |
| --- | --- |
| `game/` | The whole game: every module, plus `assets/` (maps, sprites, music, sound effects, card scans). |
| `game/tcg/` | The card game engine: card data, rules, effects and the duel AI. |
| `game/assets/cards/` | Card scans used on the board (240x330). |
| `game/assets/cards_hd/` | HD card scans (480x660) for the deck editor, album, packs and close-ups. |
| `tools/` | Build scripts, test runners and the scripts that record GIFs of each feature. |
| `tools/android/` | The Android build (python-for-android, run inside WSL Ubuntu). |
| `tools/music/` | The chiptune engine and the scores of the original soundtrack. |

## Main modules

- `main.py`: start-up and the main loop.
- `display.py`: window, scaling, orientation and the HD card overlay.
- `overworld.py`, `mapinfo.py`, `map_npcs.py`: the maps and the people on them.
- `duel.py`, `duel_zoom.py`, `duel_anims.py`, `attack_fx.py`: the duel screen and its animations.
- `deck_editor.py`, `deck_slots.py`, `album.py`: decks and the card collection.
- `booster_fx.py`, `shop.py`: opening packs and the shop.
- `audio.py`: music (intro once, then a seamless loop) and sound effects.
- `player.py`: the save file.

## Building

- **PC folder and zip:** `python tools/build_release.py pc`
- **Android APK:**
  ```
  python tools/build_release.py stage
  wsl -d Ubuntu -- bash tools/android/build_apk.sh
  ```
  The first time, set up WSL with `tools/android/setup_wsl.sh`. The APK is written to `dist/`.

`build_release.py stage` copies only what the game needs into `dist/stage`: no design files, tests or
assets the game never loads.

## Tests

The tools run the game without a window:

```
set SDL_VIDEODRIVER=dummy
set SDL_AUDIODRIVER=dummy
python tools/menu_shots.py 8
```

Note: these runs use the normal save folder, so back up your save first.

## Credits and licence

Original game by BrendanRGB (https://brendanrgb.itch.io/pokemon-gb3). Continued by JayElDragon.
See `LICENSE.md` and `THIRD_PARTY_LICENSES.md`.

This is a non-commercial fan project. Pokemon and all related names, card images and text belong to
Nintendo, Creatures Inc., GAME FREAK inc. and The Pokemon Company. It is not affiliated with or
endorsed by them.
