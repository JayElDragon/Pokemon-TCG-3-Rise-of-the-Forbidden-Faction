"""Keyboard regression for the deck editor's filters and card search."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tcg3-editor-keyboard-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    sys.path.insert(0, str(ROOT / "game"))
    os.chdir(ROOT / "game")
    import pygame

    pygame.init()
    screen = pygame.display.set_mode((1024, 576))
    from pause_menu import PauseMenu
    from player import PlayerData
    from tcg.cards import CARDS

    pd = PlayerData()
    from deck_editor import TYPES
    pool = [next(cid for cid, card in CARDS.items() if card.kind == "pokemon" and card.type == typ)
            for typ in TYPES]
    pool += [next(cid for cid, card in CARDS.items() if card.kind == k) for k in ("trainer", "energy")]
    pd.card_pool = dict.fromkeys(pool, 4)
    pause = PauseMenu(screen, SimpleNamespace(player_data=pd))
    pause.edit_slot(0)
    ed = pause.editor

    def key(k):
        pause.update([pygame.event.Event(pygame.KEYDOWN, key=k)])
        pygame.event.clear()

    def type_text(string):
        pause.update([pygame.event.Event(pygame.TEXTINPUT, text=string)])

    key(pygame.K_UP)
    assert ed.win == "types"
    ed.draw()
    while ed.ti:
        key(pygame.K_LEFT)
    key(pygame.K_z)
    assert ed.filter == 1 and ed.tfilter == "Fire" and ed.list == [pool[0]]
    key(pygame.K_RIGHT)
    key(pygame.K_z)
    assert ed.tfilter == "Water" and ed.list == [pool[1]]
    key(pygame.K_z)
    assert ed.tfilter is None and len(ed.list) == len(TYPES)
    key(pygame.K_UP)
    assert ed.win == "tabs"
    while ed.fi < 3:
        key(pygame.K_RIGHT)
    key(pygame.K_SPACE)
    assert ed.filter == 3 and ed.list == [pool[-1]]
    key(pygame.K_LEFT)
    key(pygame.K_z)
    assert ed.filter == 2 and ed.list == [pool[-2]]
    key(pygame.K_UP)
    assert ed.win == "search" and not ed.typing
    key(pygame.K_z)
    assert ed.typing
    type_text("No such card")
    assert not ed.list
    key(pygame.K_RETURN)
    assert not ed.typing and ed.result is None and pause.mode == "deck"
    key(pygame.K_DOWN)
    key(pygame.K_DOWN)
    key(pygame.K_DOWN)
    assert ed.win == "list" and not ed.list
    key(pygame.K_UP)
    key(pygame.K_UP)
    key(pygame.K_UP)
    assert ed.win == "search"
    key(pygame.K_z)
    for _ in ed.query:
        key(pygame.K_BACKSPACE)
    type_text(CARDS[pool[-2]].name)
    key(pygame.K_ESCAPE)
    assert not ed.typing and ed.list == [pool[-2]]
    key(pygame.K_DOWN)
    key(pygame.K_DOWN)
    key(pygame.K_DOWN)
    key(pygame.K_z)
    assert ed.work[pool[-2]] == 1
    key(pygame.K_LEFT)
    key(pygame.K_z)
    assert not ed.work
    # Clicking an Energy icon still picks Pokemon of that type.
    ed.set_query("")
    ed.update([], [ed.buttons()["t0"].center])
    assert ed.win == "list" and ed.tfilter == "Fire" and ed.list == [pool[0]]
    pygame.quit()
print("PASS: PC keyboard category tabs, type filters, text search, empty result recovery, deck editing and touch filter")

