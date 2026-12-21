"""Retreat, Rolando rematches and mobile presentation regressions."""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
profile = tempfile.TemporaryDirectory(prefix="TCG3-mobile-report-")
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ANDROID_PRIVATE=profile.name)
sys.path.insert(0, str(ROOT / "game"))
os.chdir(ROOT / "game")

import pygame
pygame.init()
pygame.display.set_mode((1600, 720))
import achievements
import display
import options
import mapinfo
import map_helpers
import overworld
import player
import tcg_decks as TD
from gauntlet import Gauntlet
from tcg import engine as EN
from tcg.ai import AIController
from tcg.cards import BY_NAME
from tcg.engine import Game, Mon, make_card
pygame.key.get_pressed = lambda: __import__("collections").defaultdict(bool)


def card(name):
    return make_card(BY_NAME[name])


def mon(name, *energy):
    m = Mon(card(name), 1)
    m.energy = [card(t) for t in energy]
    return m


async def retreat():
    seq = iter([False, False, True, True, False])
    old_coin = EN.coin
    EN.coin = lambda: next(seq)
    calls = []
    async def coin(heads, why, _p, _h, _t):
        calls.append((heads, why))
    g = Game([TD.STARTERS["fire"][1]] * 2, [AIController()] * 2, {"on_coin": coin})
    g.phase, g.turn = "main", 5
    choose = lambda p, m: next(a for a in g.legal_actions(p) if a.kind == "retreat" and a.target is m)
    try:
        for side in g.players:
            g.current = side
            side.flags = EN.Obj()
            side.discard.clear()
            side.active, side.bench = mon("Pikachu", "Lightning Energy", "Water Energy"), [mon("Squirtle")]
            old, new = side.active, side.bench[0]
            old.status.confused = True
            await g.perform(side, choose(side, new))
            assert side.active is old and len(old.energy) == 1 and len(side.discard) == 1
            assert old.status.confused and not any(a.kind == "retreat" for a in g.legal_actions(side))
            # The block is per Pokemon, not per player. Switch effects still work.
            g.swap_active(side, new)
            assert any(a.kind == "retreat" for a in g.legal_actions(side)) == bool(new.energy or g.retreat_cost(side, new) == 0)
            side.flags = EN.Obj()
        for side in g.players:
            g.current = side
            old = mon("Pikachu", "Lightning Energy", "Water Energy")
            new = mon("Squirtle", "Water Energy")
            side.active, side.bench = old, [new]
            old.status.confused = True
            await g.perform(side, choose(side, new))
            assert side.active is new and not old.status.confused
            await g.perform(side, choose(side, old))
            assert side.active is old and not new.energy and len(old.energy) == 1
        side = g.players[0]
        g.current = side
        side.flags = EN.Obj()
        zero = next(name for name, cid in BY_NAME.items() if EN.CARDS[cid].kind == "pokemon"
                    and EN.CARDS[cid].stage == 0 and EN.CARDS[cid].retreat == 0)
        old, new = mon(zero), mon("Squirtle")
        side.active, side.bench = old, [new]
        old.status.confused = True
        await g.perform(side, choose(side, new))
        assert side.active is old and side.flags.retreat_failed == {old.id}
        assert calls == [(False, "confusedRetreat")]*2 + [(True, "confusedRetreat")]*2 + [(False, "confusedRetreat")]
    finally:
        EN.coin = old_coin
    print("OK: player/CPU heads and tails, paid and free retreat, twice in the same turn")


def presentation():
    old_android = display.ANDROID
    old_mode = display.MODE
    surface = display.init()
    for shape in ((1600, 720), (2400, 1080), (900, 1600), (1080, 2400), (550, 450)):
        display.ANDROID = False
        display._state["window"] = pygame.display.set_mode(shape)
        display.set_pixel_scale(1)
        display._layout()
        r = display.picture_rect()
        assert r.w % 160 == 0 and r.h % 144 == 0 and r.w // 160 == r.h // 144, (shape, r)
        display.set_canvas(pygame.Surface((1024, 576)))
        c = display.picture_rect()
        assert c.w % 256 == 0 and c.h % 144 == 0 and c.w // 256 == c.h // 144, (shape, c)
        display.set_canvas(None)
        display.ANDROID = True
        test = pygame.Surface(shape, pygame.SRCALPHA)
        test.fill((0, 0, 0, 0))
        display.set_fps_counter(True)
        display._fps_overlay(test)
        box = test.get_bounding_rect()
        assert abs(box.centerx - shape[0]//2) < 2 and box.y >= min(shape) * .04, (shape, box)
        options.VALUES["hdcards"] = 0
        assert display._logical(shape) == shape
        options.VALUES["hdcards"] = 1
        display.set_pixel_scale(2)
        lo = display._logical(shape)
        assert lo[0] <= shape[0] and lo[1] <= shape[1]
        if shape == (2400, 1080):
            assert lo != shape
    display.ANDROID = old_android
    display.set_fps_counter(False)
    display.set_pixel_scale(0)
    display.set_screen_mode(old_mode)
    print("OK: Integer / Fast render, integer canvas & portrait, rounded-corner-safe FPS")
    return surface


def rival_flow(screen):
    pd = player.PlayerData()
    pd.event_flags.update(opening_cutscene=True, brought_deck="water")
    pd.deck = dict(TD.STARTERS["fire"][1])
    pd.beaten.update({name: 1 for _others, name in list(TD.CLUBS.values())[:2]})
    assert TD.rival_due(pd.beaten) == 0
    player.write_save(pd)
    options.VALUES["text"] = 3
    options.apply()

    class PH:
        game_phase = "overworld"
        last_duel_result = None
        def set_duel_data(self, **d): self.duel = d
        def set_game_phase(self, phase): self.game_phase = phase

    def build():
        ph = PH()
        ow = overworld.Context(screen, ph)
        ic = ow.inner_context
        ic.player_character.rect.topleft = (256, 384)
        map_helpers.reload_map(ic, mapinfo.RockClubLobby)
        return ow, ph

    def drive(ow, ph, outcome="lose", accept=False):
        ic = ow.inner_context
        choices = duels = 0
        for i in range(1000):
            if ph.game_phase == "duel":
                duels += 1
                ph.last_duel_result = outcome
                ph.game_phase = "overworld"
            g = next((x[0].__self__ for x in ic.event_manager.event_queue
                      if isinstance(getattr(x[0], "__self__", None), Gauntlet)), None)
            is_choice = g and g.entered and g.i < len(g.steps) and g.steps[g.i][0] == "choice"
            if is_choice:
                choices += 1
            k = "affirm" if not is_choice or accept else "cancel"
            key = getattr(__import__("key_mappings"), k.upper())[0]
            ow.update([pygame.event.Event(pygame.KEYDOWN, key=key)] if i % 4 == 0 else [])
            if i > 5 and not ic.map_input_lock and not ic.event_manager.event_queue:
                return duels, choices
        raise AssertionError("Rolando trapped the player")

    ow, ph = build()
    assert drive(ow, ph) == (1, 0)
    assert not ow.player_data.beaten.get("Rolando")
    assert ow.player_data.event_flags["rolando_retry_0"]
    for _ in range(30):
        ow.update([])
        assert not ow.inner_context.map_input_lock and ph.game_phase == "overworld"
    ow, ph = build()   # save/reload: refusing the rematch is safe
    duels, choices = drive(ow, ph, accept=False)
    assert duels == 0 and choices
    ow, ph = build()
    duels, choices = drive(ow, ph, outcome="win", accept=True)
    assert duels == 1 and choices and ow.player_data.beaten["Rolando"] == 1
    print("OK: Rolando loss releases movement, reload offers a choice, decline is safe, accepted rematch records a win")
    assert not (mapinfo.RockClub().bg_image.get_flags() & pygame.SRCALPHA)
    print("OK: Rock Club's fully opaque floor is rendered without alpha blending")


if __name__ == "__main__":
    asyncio.run(retreat())
    rival_flow(presentation())

