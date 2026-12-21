"""Check the Bold pixel-text option in a temporary profile on PC and phone layouts."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="TCG3-bold-text-") as profile:
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile)
    if "--android" in sys.argv:
        os.environ["ANDROID_ARGUMENT"] = profile
    sys.path.insert(0, str(ROOT / "game"))
    os.chdir(ROOT / "game")

    import pygame
    pygame.init()
    pygame.display.set_mode((640, 576))

    import board_gbc as B
    import display
    import options
    import pixel_font
    import player
    import tcg_ui as U
    import ui
    from pause_menu import PauseMenu

    screen = pygame.Surface((640, 576)).convert()
    active = ("--android" in sys.argv)
    assert options.DEFAULTS["bold_text"] == active
    options.apply()
    assert pixel_font.BOLD == active

    # Compare font widths, line heights, and visible ink at physical phone size.
    text = "Switch / Retreat"
    fonts = (B.SMALL_FONT, B.MID_FONT, B.FONT, U.F24, ui.font)
    for resolution, source, portrait in (
        ((360, 800), (640, 576), True),
        ((412, 915), (768, 576), True),
        ((800, 360), (1024, 576), False),
        ((1024, 576), (1024, 576), False),
    ):
        display._state.update(window=pygame.display.set_mode(resolution), surface=screen)
        display.VIEW = int(portrait)
        display.relayout()
        display.set_canvas(pygame.Surface(source))
        k = display.picture_rect().width / source[0]
        display.set_canvas(None)
        for f in fonts:
            inks = []
            boxes = []
            for mode in (0, 1):
                pixel_font.set_bold(mode)
                s = f.render(text, False, (255, 255, 255))
                boxes.append(s.get_size())
                raw = pygame.Surface(s.get_size(), pygame.SRCALPHA)
                raw.blit(s, (0, 0))
                small = pygame.transform.scale(raw, tuple(max(1, round(n * k)) for n in raw.get_size()))
                inks.append(pygame.mask.from_surface(small).count())
            assert boxes[0] == boxes[1] == f.size(text), (resolution, boxes)
            assert inks[1] > inks[0] > 0, (resolution, inks)

    # Existing wrapped text and menu hitboxes are stable, and the option changes
    # the shared text surfaces even when a prior size/colour was cached.
    opt = PauseMenu(screen, SimpleNamespace(player_data=player.PlayerData()))
    opt.mode = "options"
    opt.option_index = next(i for i, (key, _) in enumerate(opt.OPTIONS) if key == "bold_text")
    options.VALUES["bold_text"] = 0
    options.apply()
    row = opt.option_row_rect(opt.option_index)
    before = U.render(text, U.F24)
    lines = U.wrap("The new weights keep lines wrapped exactly as they did before.", U.F24, 155)
    opt.update_options(["right"], [])
    assert options.label("bold_text") == "Bold" and pixel_font.BOLD
    assert U.render(text, U.F24) is not before
    assert opt.option_row_rect(opt.option_index) == row and row.height >= 18
    assert U.wrap("The new weights keep lines wrapped exactly as they did before.", U.F24, 155) == lines
    display.ANDROID = False  # persist without asking for a native orientation API
    options.save()
    options.VALUES["bold_text"] = 0
    options.load()
    assert options.label("bold_text") == "Bold"

    pygame.quit()
print("PASS: Text weight default, menu, persistence, cached text, wrapping, and ink at phone and PC sizes")
