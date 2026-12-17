"""Headless: start menu -> New Game -> pick the girl -> overworld uses her sprite; duel portrait; save round trip."""
import os, sys, shutil, time
GAME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game")
ROOT = os.path.dirname(GAME)
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(GAME); sys.path.insert(0, GAME)
import pygame
from PIL import Image
pygame.init(); screen = pygame.display.set_mode((640, 576))
import player
BAK = player.SAVE_FILE + ".bak_hero"
if os.path.exists(player.SAVE_FILE): shutil.move(player.SAVE_FILE, BAK)
FAILS = []
def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok: FAILS.append(what)
try:
    import key_mappings as K, start_menu, title_screen, overworld, hero, duel
    class PH:
        game_phase = "start_menu"; duel = {}; last_duel_result = None; won_last_duel = False
        def set_game_phase(self, p): self.game_phase = p
        def set_duel_data(self, **d): self.duel = d
    ph = PH()
    pd0 = player.PlayerData(); pd0.event_flags["opening_cutscene"] = True; player.write_save(pd0)
    tc = title_screen.Context(screen, ph) if "phase_handler" in title_screen.Context.__init__.__code__.co_varnames else title_screen.Context(screen, ph)
    sm = start_menu.Context(screen, ph, tc, pd0, True)
    frames = []
    def grab():
        frames.append(Image.frombytes("RGB", (640, 576), pygame.image.tobytes(screen, "RGB")).resize((320, 288), Image.NEAREST))
    def run(n, ev=()):
        for i in range(n):
            sm.update(list(ev) if i == 0 else [])
            if i % 2 == 0: grab()
            time.sleep(1 / 60)
    def press(b, n=12):
        run(n, [pygame.event.Event(pygame.KEYDOWN, key=getattr(K, b.upper())[0])])
    run(40)
    press("down"); press("affirm")            # New Game
    check(sm.mode == "confirm", "confirm over the old save")
    press("up"); press("affirm", 30)          # Yes
    check(sm.mode == "hero", "the picker opens")
    run(20); press("right", 30)
    check(sm.hero_index == 1, "right picks the girl")
    press("affirm", 30)
    check(sm.mode == "name" and sm.hero_name == "Minty", "the name entry opens with Minty")
    for _ in range(5):
        press("cancel", 8)
    check(sm.hero_name == "", "B erases the name")
    def goto(col, row):
        for _ in range(40):
            c, r = sm.name_pos
            if (c, r) == (col, row):
                return
            if r != row:
                press("up" if r > row else "down", 6)
            else:
                press("left" if c > col else "right", 6)
    for ch in "Lia":
        row = next(i for i, rr in enumerate(start_menu.NAME_ROWS) if ch in rr)
        goto(start_menu.NAME_ROWS[row].index(ch), row)
        press("affirm", 10)
    check(sm.hero_name == "Lia", "typed Lia (%r)" % sm.hero_name)
    run(30)
    press("start", 50)
    check(ph.game_phase == "new_game" and sm.hero_kind == "girl", "girl chosen (%s, %s)" % (ph.game_phase, sm.hero_kind))
    ow = overworld.Context(screen, ph, fresh=True, hero_kind=sm.hero_kind, hero_name=sm.hero_name)
    pd = ow.player_data
    check(pd.hero == "girl" and pd.player_name == "Lia", "new game is the girl called Lia")
    # a tap on a key types it; END with nothing typed falls back to the suggested name
    sm2 = start_menu.Context(screen, ph, tc, pd0, False)
    sm2.hero_kind, sm2.hero_name, sm2.mode = "boy", "", "name"
    ph.game_phase = "start_menu"
    cell = next(c for c in sm2.name_cells() if c[2] == "Q")
    sm2.update([pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=cell[3].center, button=1),
                pygame.event.Event(pygame.MOUSEBUTTONUP, pos=cell[3].center, button=1)])
    check(sm2.hero_name == "Q", "a tap types a letter (%r)" % sm2.hero_name)
    sm2.hero_name = ""
    sm2.name_key("END")
    check(sm2.hero_name == "Mark", "END on an empty name gives the suggested one")
    ph.game_phase = "overworld"
    for _ in range(30):
        ow.update([]); grab()
    import characters
    girl = characters.load_sprites_from_sheet(characters.spritesheet_tcg2, 1)
    same = pygame.image.tobytes(ow.player_character.image, "RGB") in [pygame.image.tobytes(f, "RGB") for f in girl]
    check(same, "the overworld player is the girl sprite")
    check(hero.portrait() is hero.portrait(pd) and hero.kind() == "girl", "duel portrait follows the save")
    d = player.PlayerData(); d.load_json(pd.to_json())
    check(d.hero == "girl", "the choice is saved")
    old = player.PlayerData(); old.load_json('{"v":1,"name":"Mark"}')
    check(old.hero == "boy", "old saves are the boy")
    out = os.path.join(ROOT, "tools", "shots", "hero_pick.gif")
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=33, loop=0, optimize=True)
    print("gif", len(frames), out)
finally:
    if os.path.exists(player.SAVE_FILE): os.remove(player.SAVE_FILE)
    if os.path.exists(BAK): shutil.move(BAK, player.SAVE_FILE)
print("ALL OK" if not FAILS else "%d FAILED" % len(FAILS))
