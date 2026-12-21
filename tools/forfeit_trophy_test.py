"""Check Cry Baby unlocks on the 11th confirmed forfeit in one save."""
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"
os.chdir(GAME)
sys.path.insert(0, str(GAME))
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")

with tempfile.TemporaryDirectory(prefix="TCG3-cry-baby-") as save_dir:
    os.environ["ANDROID_PRIVATE"] = save_dir
    import pygame
    pygame.init()
    pygame.display.set_mode((640, 576))
    import achievements as A
    import achievement_ui
    import player

    assert len(A.CATALOG) == 103 and A.CATALOG[103]["name"] == "Cry Baby"
    assert A.COMPLETIONIST == 102 and "103" in A.completionist_requirements()[2]
    first, other = player.PlayerData(), player.PlayerData()
    A.start_campaign(first)
    A.start_campaign(other)
    A.confirmed_forfeit(None)
    for _ in range(5):
        A.confirmed_forfeit(first)
    for _ in range(7):
        A.confirmed_forfeit(other)
    assert "103" not in A.earned()  # different campaigns do not pool losses
    assert other.event_flags[A.FORFEIT_FLAG] == 7
    player.write_save(first, slot=0)
    first = player.PlayerData()
    first.load_json(player.read_save(slot=0))
    assert first.event_flags[A.FORFEIT_FLAG] == 5
    for _ in range(5):
        A.confirmed_forfeit(first)
    assert "103" not in A.earned()
    album = achievement_ui.Ledger(first)
    assert album.progress(A.CATALOG[103]) == [10, 11]

    A.confirmed_forfeit(first)
    assert first.event_flags[A.FORFEIT_FLAG] == 11
    with open(Path(save_dir) / A.TROPHY_FILE, encoding="utf8") as f:
        assert "103" in json.load(f)["earned"]
    n = A.PENDING.count(103)
    A.confirmed_forfeit(first)
    assert A.PENDING.count(103) == n
    assert str(103) in A.earned()
    pygame.quit()
    print("PASS: 103 trophies; earn Cry Baby exactly on forfeit 11; per-save and persisted")

