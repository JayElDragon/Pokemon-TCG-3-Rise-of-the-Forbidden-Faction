"""Real game entrypoint + portrait sizing, and exhaustive card reader page bounds."""
import inspect, os, runpy, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
profile = tempfile.TemporaryDirectory(prefix="TCG3-portrait-entry-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile.name)
os.chdir(ROOT / "game")
sys.path.insert(0, str(ROOT / "game"))
import pygame
pygame.init()
pygame.display.set_mode((1080, 2400))
import display, player, options, tcg_decks, duel, duel_zoom as DZ, tcg_ui as U
from tcg.cards import CARDS, BY_NAME
from tcg.engine import Mon, make_card
import tcg.text as T
from types import SimpleNamespace

def card(name):
    return make_card(BY_NAME[name])

# Give the ordinary Continue UI a valid, isolated local save. Real user saves
# and options are never touched.
pd = player.PlayerData()
pd.event_flags.update(opening_cutscene=True, brought_deck="fire")
pd.deck = dict(tcg_decks.STARTERS["fire"][1])
player.write_save(pd)
original_init, original_present = display.init, display.present
def portrait_init():
    original_init()
    display._state["window"] = pygame.display.set_mode((1080, 2400))
    display._layout()
    return display._state["surface"]
display.init = portrait_init
seen = {}
stages = set()
frame = 0
def press(key=pygame.K_z):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
def drive(notification=None):
    global frame
    original_present(notification)
    frame += 1
    assert frame < 1000, (seen, stages)
    env = inspect.currentframe().f_back.f_globals
    ph = env["phase_handler"]
    phase = ph.game_phase
    if phase == "boot":
        if frame == 5:
            env["boot_context"].t0 -= 2
        if frame % 15 == 0:
            press()
        return
    if phase == "title":
        seen["title"] = display.picture_rect().copy()
        if frame % 6 == 0:
            press()
        return
    if phase == "start_menu":
        mode = env["start_menu_context"].mode
        seen[mode] = display.picture_rect().copy()
        if frame % 6 == 0 and mode != "leaving":
            press()
        return
    if phase == "overworld":
        seen["overworld"] = display.picture_rect().copy()
        if "overworld" not in stages:
            stages.add("overworld")
            ph.set_duel_data(player_deck=tcg_decks.STARTERS["fire"][1], opponent_deck=tcg_decks.STARTERS["grass"][1], opponent_name="Tyler")
            ph.set_game_phase("duel")
        return
    if phase != "duel":
        return
    ctx = env["duel_context"]
    seen["duel"] = display.picture_rect().copy()
    if "title" not in seen or "slots" not in seen:
        return
    assert seen["title"] == seen["slots"] == seen["overworld"] == seen["duel"], seen
    assert ctx.layout.compact and ctx.canvas.get_size() == (640, 576)
    print("REAL main.py entrypoint: title, save slots, overworld and duel", seen, flush=True)
    # Test the public card-reading routes directly using real card data.
    samples = 0
    large_font, line_h, nlines = DZ.CardView.reader_style()
    assert large_font is U.F32 and nlines == 5
    for source in CARDS.values():
        c = make_card(source.id)
        model = (c, None, c.text or "", pygame.Rect(0,0,50,70))
        viewer = DZ.CardView([model], 0)
        for i in range(len(viewer._sections)):
            viewer.select_section(i)
            rows = viewer.sheet_rows()
            for heading, lines, cost, side in rows:
                assert len(lines) <= 5 and all(large_font.size(line)[0] <= 328 for line in lines)
                assert (232 if heading else 156) + max(0, len(lines)-1)*line_h + large_font.get_height() <= 440
            samples += 1
    print("REAL card catalogue:", len(CARDS), "cards,", samples, "sections checked for portrait reflow and no clipping", flush=True)
    c = card("Pikachu")
    viewer = DZ.CardView([(c,None,c.text or "",pygame.Rect(0,0,50,70))],0)
    viewer.select_section(1)
    viewer.draw(ctx.mid, pygame.time.get_ticks()+350)
    display.set_canvas(ctx.canvas)
    original_present()
    if os.environ.get("PORTRAIT_CAPTURE"):
        pygame.image.save(display._state["window"], os.environ["PORTRAIT_CAPTURE"])
    assert display.picture_rect() == seen["title"]
    # Orientation reflow must clamp a page that no longer exists.
    viewer.page = 999
    viewer.sheet_rows()
    assert viewer.page < max(1,len(viewer.sheet_rows()))
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    display.present = original_present

display.present = drive
runpy.run_path(str(ROOT / "game" / "main.py"),run_name="__main__")
assert "duel" in seen, seen
