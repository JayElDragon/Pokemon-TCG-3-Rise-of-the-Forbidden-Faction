"""GIF of the deck slots screen (game/deck_slots.py): choose up to 3 Energies for a box, move them, rename a deck.
Out: tools/shots/new_gifs/deck_slots.gif"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1024, 576))
CLOCK = [10000]
pygame.time.get_ticks = lambda: CLOCK[0]
from PIL import Image  # noqa: E402
import deck_slots as DS  # noqa: E402
import tcg_decks  # noqa: E402
import tcg.cards as TC  # noqa: E402


class PD:
    pass


def deck(k):
    d = {}
    for c in TC.deck_list(tcg_decks.STARTERS[k][1]):
        d[c] = d.get(c, 0) + 1
    return d


pd = PD()
pd.card_pool = {}
pd.deck = deck("fire")
pd.decks = [deck("fire"), deck("water"), {}, deck("grass")]
pd.deck_slot = 0
ds = DS.DeckSlots(pd)
frames = []


def run(n, presses=(), taps=(), events=()):
    for k in range(n):
        if k == 0:
            if events:
                ds.type_events(list(events))
            ds.update(list(presses), list(taps))
        img = pygame.transform.smoothscale(ds.draw(), (768, 432))
        frames.append(Image.frombytes("RGB", img.get_size(), pygame.image.tobytes(img, "RGB")).quantize(200))
        CLOCK[0] += 50


run(14)
box = DS.CARD_RECTS[1]
run(16, taps=[(box.x + 70, box.centery)])          # tap deck 2's box: the picker
tr = ds.theme_rects()
for t in (3, 2):                                    # Water + Lightning + Grass
    run(14, taps=[tr[t].center])
pr = ds.preview_rect()
run(16, taps=[(pr.x + pr.w * 0.38, pr.y + pr.h * 0.64)])
run(14, taps=[ds.done_rect().center])
name = ds.name_rect(DS.CARD_RECTS[1])
run(8, taps=[name.center])
for ch in "Storm Surge":
    run(2, events=[pygame.event.Event(pygame.TEXTINPUT, text=ch)])
run(4, events=[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, mod=0, unicode="")] * 0)
run(30, events=[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode="")])
out = os.path.join(ROOT, "tools", "shots", "new_gifs", "deck_slots.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=50, loop=0, optimize=True)
print(out, len(frames))
