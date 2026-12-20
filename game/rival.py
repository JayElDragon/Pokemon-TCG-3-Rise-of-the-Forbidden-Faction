"""Rolando, the rival, as a sudden challenge (user, 2026-12-16): twice in the game (tcg_decks.RIVAL_AT
medals), as you walk into a club lobby he comes out of the club door, walks up to you, has his say and
duels you on the spot. A loss: he leaves, and waits in the next lobby you walk into.
"""
import audio
import duel_talk
import map_npcs
import tcg_decks
from gauntlet import Gauntlet

T = 64

def ambush(ic):
    pd = ic.player_data
    due = tcg_decks.rival_due(pd.beaten)
    if due is None or getattr(ic, "_rival_busy", False):
        return
    import ending
    ic._rival_busy = True
    pc = ic.player_character
    px, py = pc.rect.x // T, pc.rect.y // T
    r = map_npcs.RivalRolando()
    r.sprite.rect.x, r.sprite.rect.y = px * T, 0
    r.sprite.facing_direction = "down"
    r.sprite.map_exit_change_facing()
    face = r.portrait
    g = Gauntlet(ic)
    say = lambda t: g.say(t, "Rolando", face)

    def come_out(gt):
        ending._add(ic, r)
        audio.sfx("door")
        pc.facing_direction = "up"
        pc.map_exit_change_facing()
        cells = [(px, y) for y in range(1, py)]
        gt.insert([("overlay", lambda: ending.WalkCells(r.sprite, cells))])

    def after(gt, result):
        if result == "win":
            pd.coins += tcg_decks.win_coins("Rolando", rematch=pd.beaten.get("Rolando", 0) > 1, pd=pd)
            line = ("Guess I missed my chance to beat you before you took the Dome. Rematch someday, Champ?"
                    if due == 1 and pd.event_flags.get("champion") else r.WON[due])
            gt.insert([say(line), ("call", leave)])
        else:
            pd.coins += tcg_decks.loss_coins(pd)
            line = "A draw. Guess neither of us gets to brag." if result == "draw" else r.LOST[due]
            gt.insert([say(line), ("call", leave)])

    def leave(gt):
        cells = [(px, y) for y in range(py - 2, -1, -1)]

        def gone():
            if r in ic.current_npcs.current_npcs:
                ic.current_npcs.current_npcs.remove(r)
            if r.sprite.rect in ic.collision_manager.obstacles:
                ic.collision_manager.obstacles.remove(r.sprite.rect)
            audio.sfx("door")
            ic._rival_busy = False
        gt.insert([("overlay", lambda: ending.WalkCells(r.sprite, cells, gone))])

    difficulty, deck = tcg_decks.RIVAL_DECKS[due]
    greeting = ["Hey! Wait up. I'm Rolando."] if due == 0 else []
    g.steps = [("call", come_out)] + [say(t) for t in greeting + r.TALK[due]] + [
        ("duel", dict(name="Rolando", deck=deck, difficulty=difficulty, portrait=face, after=after,
                      extra=dict(speech_profile=duel_talk.rival_profile(due))))]
    g.start()
