"""The protagonist: the boy in the red cap or the girl in the blue bandana, picked on New Game
and kept in the save (PlayerData.hero). Everything that shows the player asks here:

    sprites()          the ten walking frames, x4 (overworld, the FF mirror)
    portrait()         the duel portrait, x4 (duel plate, the FF mirror)
    portrait_small(k)  the 48px portrait (start menu picker)
    card_sprite()      the 16px standing frame (START menu card)

PD is the player's save data, set by overworld.Context. Old saves have no hero: they are the boy.
Portraits: tools/hero_portraits.py.
"""
import os

import pygame

# kind: sprite row in "pokemon tcg2 sprites.png", portrait file, the name a new game starts with
HEROES = {
    "boy": dict(row=0, portrait="boy.png", name="Mark"),
    "girl": dict(row=1, portrait="girl.png", name="Minty"),
}
ORDER = ["boy", "girl"]
PD = None
_cache = {}


def kind(pd=None):
    pd = pd or PD
    k = getattr(pd, "hero", "boy") if pd is not None else "boy"
    return k if k in HEROES else "boy"


def portrait_small(k=None):
    k = k or kind()
    key = ("small", k)
    if key not in _cache:
        _cache[key] = pygame.image.load(os.path.join("assets", "duellists", "player", HEROES[k]["portrait"])).convert()
    return _cache[key]


def portrait(pd=None):
    k = kind(pd)
    key = ("big", k)
    if key not in _cache:
        _cache[key] = pygame.transform.scale(portrait_small(k), (48 * 4, 48 * 4))
    return _cache[key]


def sprites(pd=None):
    import characters
    return characters.load_sprites_from_sheet(characters.spritesheet_tcg2, HEROES[kind(pd)]["row"])


def card_sprite(pd=None, frame=0):
    """The player facing down; frame 1 and 2 are the steps of the walk (the pause card walks in place)."""
    k = kind(pd)
    key = ("card", k, frame)
    if key not in _cache:
        sheet = pygame.image.load(os.path.join("assets", "npc sprites", "pokemon tcg2 sprites.png")).convert_alpha()
        _cache[key] = sheet.subsurface(pygame.Rect(1 + frame * 17, 1 + HEROES[k]["row"] * 17, 16, 16)).copy()
    return _cache[key]
