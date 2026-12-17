"""Attack animations for every type on the Legacy-style board. One GIF per type in
tools/mockups/fx_<type>.gif, plus fx_keys.png (a key frame of each).

    python tools/anim_fx.py [type ...]
"""
import math
import os
import random
import sys

import pygame
from PIL import Image

import mockup_assets as MA
import mockup_board as M
import fx_art
from mockup_board import W, INK, WHITE, RED, card, text

FX = fx_art.build(os.path.join(M.GAME, "assets", "fx"))
Z = MA.Z
TICK_MS = 40
HIT = 26
TOTAL = 66

ATTACKS = {
    # type: (attacker, attack, damage, attached energy, discards one?)
    "fire": ("Charmeleon", "Flamethrower", 50, ["Fire", "Fire", "Fire"], True),
    "water": ("Gyarados", "Bubblebeam", 40, ["Water", "Water", "Water", "Water"], False),
    "lightning": ("Pikachu", "Thunder Jolt", 30, ["Lightning", "Colorless"], False),
    "grass": ("Ivysaur", "Vine Whip", 30, ["Grass", "Grass", "Grass"], False),
    "psychic": ("Kadabra", "Super Psy", 50, ["Psychic", "Psychic", "Psychic"], False),
    "fighting": ("Hitmonchan", "Special Punch", 40, ["Fighting", "Fighting", "Fighting"], False),
    "colorless_slash": ("Persian", "Scratch", 20, ["Colorless", "Colorless"], False),
    "colorless_tackle": ("Brock's Lickitung", "Slam", 30, ["Colorless", "Colorless", "Colorless"], False),
    "colorless_wind": ("Pidgeotto", "Whirlwind", 20, ["Colorless", "Colorless"], False),
    "colorless_song": ("Jigglypuff", "Lullaby", 0, ["Colorless"], False),
}
SYM = {"Colorless": "Colorless"}


def sprite(surf, pos, flip=False):
    if flip:
        surf = pygame.transform.flip(surf, True, False)
    MA.F.img(pygame.transform.scale(surf, (surf.get_width() * Z, surf.get_height() * Z)), (round(pos[0]), round(pos[1])))


def tint(rect, color, mode):
    MA.F.flush()
    r = pygame.Rect(rect)
    MA.F.out.fill(color, (r.x * Z, r.y * Z, r.w * Z, r.h * Z), special_flags=mode)


def screen_flash(color):
    MA.F.flush()
    MA.F.out.fill(color, special_flags=pygame.BLEND_ADD)


def board(st, attacker, energies):
    F = MA.F
    MA.background()
    MA.plate((2, 2, 88, 32), "tyler", "TYLER", "FIGHTING", (176, 40, 56))
    MA.prizes((2, 37, 88, 34), 5)
    MA.bench((94, 2, 163, 52), [(card("Machop"), 50, []), (card("Hitmonchan"), 70, ["Fighting"])])
    MA.piles((260, 2, 58, 52), 42, 2, card("PlusPower"))
    M.stadium_slot(F.s, (100, 104, 30, 40))
    oa = pygame.Rect(140 + st.get("shake", 0), 84 + st.get("shake_y", 0), 40, 55)
    MA.face(oa, card("Machoke"), energies=["Fighting"] * 3)
    if st.get("tint"):
        tint(oa, *st["tint"])
    MA.hp_box((160, 70), st.get("opp_hp", 60), 80)
    if st.get("status"):
        tag = pygame.Rect(212, 64, M.FONT.size(st["status"])[0] + 8, 12)
        pygame.draw.rect(F.s, INK, tag)
        pygame.draw.rect(F.s, (64, 80, 200), tag.inflate(-2, -2))
        text(F.s, st["status"], (tag.x + 4, tag.y - 2), WHITE)
    ya = pygame.Rect(140, 142 + st.get("lunge", 0), 40, 55)
    a = card(attacker)
    MA.face(ya, a, energies=st.get("my_energy", energies))
    MA.hp_box((ya.x - 52, 172), a.hp - 10 if a.hp > 10 else a.hp, a.hp)
    M.turn_banner(F.s, 133, 3, "YOUR TURN")
    MA.bench((94, 200, 163, 52), [(card("Charmander"), 50, ["Fire"]), (card("Vulpix"), 30, []), (card("Ponyta"), 40, [])])
    MA.piles((260, 200, 58, 52), 38, st.get("disc", 3), card("Fire Energy") if st.get("disc", 3) > 3 else card("Potion"))
    MA.prizes((2, 216, 88, 34), 6)
    for i, c in enumerate([card("Charmander"), card("Potion"), card("Bill"), card("PlusPower")]):
        MA.face((108 + i * 24, 256, 30, 42), c)
    lg = pygame.Rect(2, 252, 92, 34)
    MA.game_box(lg)
    for j, line in enumerate(st.get("log", ["", ""])):
        text(F.s, line, (lg.x + 5, lg.y + 2 + j * 13), INK)
    MA.plate((230, 254, 88, 32), "mark", "MARK", "YOU", (40, 80, 200))
    return oa, ya


def banner(msg):
    w = M.FONT.size(msg)[0] + 24
    r = pygame.Rect(0, 0, w, 22)
    r.center = (W // 2 + 30, 112)
    MA.game_box(r)
    text(MA.F.s, msg, (r.centerx, r.y + 3), INK, center=True)


def big_number(txt, center):
    s = MA.F.s
    img = M.FONT.render(txt, False, RED)
    x, y = center[0] - img.get_width() // 2, center[1]
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        s.blit(M.FONT.render(txt, False, INK), (x + dx, y + dy))
    s.blit(M.FONT.render(txt, False, WHITE), (x + 1, y))
    s.blit(img, (x, y))


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- per-type effects
# Each returns state tweaks (before drawing) via pre(i, st) and draws over the board via post(i, oa, ya, rnd).
def shake_for(i, amp=2, length=14):
    if HIT <= i < HIT + length:
        return (amp, -amp, amp // 2 or 1, -(amp // 2 or 1))[i % 4]
    return 0


def pre_fire(i, st):
    st["shake"] = shake_for(i)
    if i in (HIT, HIT + 1):
        st["tint"] = ((170, 170, 170), pygame.BLEND_ADD)
    elif i in (HIT + 4, HIT + 5, HIT + 8, HIT + 9, HIT + 12, HIT + 13):
        st["tint"] = ((255, 80, 64), pygame.BLEND_MULT)


def post_fire(i, oa, ya, rnd):
    if 15 <= i < 21:  # the discarded Fire Energy arcs off to the discard pile
        t = (i - 15) / 5
        x = lerp(ya.x + 17, 290, t)
        y = lerp(ya.bottom - 5, 214, t) - 14 * (1 - (2 * t - 1) ** 2)
        MA.energy("Fire", (x, y), 8)
    if 17 <= i < HIT:
        t = (i - 17) / (HIT - 17)
        bx, by = 155, lerp(ya.y + 4, oa.centery - 5, t)
        sprite(FX["fire_ball"][i % 2], (bx, by))
        for k in range(2):
            sprite(FX["fire_spark"][min(2, k + (i % 2))], (bx + 2 + rnd.randint(-3, 3), by + 10 + k * 6))
    flames = ((oa.x + 3, oa.bottom - 46, HIT + 3), (oa.x + 21, oa.bottom - 48, HIT + 5),
              (oa.x - 6, oa.bottom - 24, HIT), (oa.x + 12, oa.bottom - 26, HIT + 2), (oa.x + 30, oa.bottom - 24, HIT + 4))
    for n, (fx, fy, start) in enumerate(flames):
        t = i - start
        if 0 <= t < 20:
            sprite(FX["fire_flame"][3 if t >= 16 else (t // 2 + n) % 3], (fx, fy))
    if HIT + 6 <= i < HIT + 30:
        for k in range(4):
            age = (i - HIT - 6 + k * 5) % 12
            sprite(FX["fire_spark"][min(2, age // 4)], (oa.x + 4 + (k * 11 + age) % 36, oa.y + 30 - age * 3))


def pre_water(i, st):
    st["shake"] = shake_for(i, 1)
    if i in (HIT, HIT + 1):
        st["tint"] = ((150, 150, 170), pygame.BLEND_ADD)
    elif i in (HIT + 4, HIT + 5, HIT + 8, HIT + 9, HIT + 12, HIT + 13):
        st["tint"] = ((110, 160, 255), pygame.BLEND_MULT)


def post_water(i, oa, ya, rnd):
    for k in range(9):  # a stream of drops arcing up
        start = 15 + k
        t = (i - start) / 7
        if 0 <= t < 1:
            tx = oa.x + 6 + (k * 7) % 26
            x = lerp(ya.x + 16, tx, t)
            y = lerp(ya.y, oa.y + 22, t) - 10 * math.sin(math.pi * t)
            sprite(FX["water_drop"][k % 2], (x, y))
    for n, (sx, sy, start) in enumerate(((oa.x - 4, oa.y + 22, HIT), (oa.x + 16, oa.y + 4, HIT + 2), (oa.x + 26, oa.y + 30, HIT + 4))):
        t = i - start
        if 0 <= t < 10:
            sprite(FX["water_splash"][(0, 1, 1, 1, 2, 2, 2, 2, 2, 2)[t]], (sx, sy))
    if HIT + 6 <= i < HIT + 34:
        for k in range(5):
            age = (i - HIT - 6 + k * 4) % 16
            x = oa.x + 2 + k * 8 + 2 * math.sin((age + k) / 2)
            sprite(FX["water_bubble"][1 if k % 2 else 0], (x, oa.bottom - 6 - age * 3))


def pre_lightning(i, st):
    st["shake"] = shake_for(i, 2, 18)
    if HIT + 5 <= i < HIT + 16 and (i // 2) % 2:
        st["tint"] = ((255, 236, 96), pygame.BLEND_MULT)


def post_lightning(i, oa, ya, rnd):
    if 18 <= i < HIT:  # charge: sparks gather on the attacker
        for k in range(3):
            a = (i * 0.9 + k * 2.1)
            sprite(FX["bolt_spark"][(i + k) % 2], (ya.centerx - 3 + 18 * math.cos(a), ya.y + 20 + 18 * math.sin(a)))
    if HIT - 1 <= i < HIT + 15 and (i - HIT) % 3 != 2:
        flip = (i // 3) % 2 == 1
        bolt = FX["bolt"][(i // 3) % 2]
        sprite(bolt, (oa.centerx - 7, oa.y - 50), flip)
        sprite(bolt, (oa.centerx - 7, oa.y - 23), not flip)
    if i in (HIT, HIT + 3, HIT + 7):
        screen_flash((90, 90, 60))
    if HIT <= i < HIT + 22:
        for k in range(5):
            r2 = random.Random(i // 2 * 13 + k)
            sprite(FX["bolt_spark"][(i + k) % 2], (oa.x - 6 + r2.randint(0, 46), oa.y + r2.randint(0, 50)))


def pre_grass(i, st):
    st["shake"] = shake_for(i, 1)
    if i in (HIT + 3, HIT + 4, HIT + 7, HIT + 8, HIT + 11, HIT + 12):
        st["tint"] = ((140, 255, 140), pygame.BLEND_MULT)


def post_grass(i, oa, ya, rnd):
    for k in range(10):  # leaves spiral up to the target
        start = 15 + k
        t = (i - start) / 9
        if 0 <= t < 1:
            x = lerp(ya.centerx - 4, oa.centerx - 4, t) + 14 * math.sin(t * 2 * math.pi + k)
            y = lerp(ya.y + 6, oa.y + 24, t)
            sprite(FX["leaf"][(i + k) % 4], (x, y))
    if HIT <= i < HIT + 16:
        t = i - HIT
        for k in range(10):
            a = k * 2 * math.pi / 10 + 0.3
            sprite(FX["leaf"][(t + k) % 4], (oa.centerx - 4 + math.cos(a) * (6 + t * 2.4), oa.centery - 4 + math.sin(a) * (6 + t * 2.0) + t * 0.6))


def pre_psychic(i, st):
    if HIT <= i < HIT + 20:
        st["shake"] = (1, 1, 0, -1, -1, 0)[i % 6]
    if HIT <= i < HIT + 20 and (i - HIT) % 4 < 2:
        st["tint"] = ((210, 140, 255), pygame.BLEND_MULT)


def post_psychic(i, oa, ya, rnd):
    if 16 <= i < HIT:
        t = (i - 16) / (HIT - 16)
        sprite(FX["psy_orb"][(i // 2) % 2], (oa.centerx - 6 + 5 * math.sin(i / 1.5), lerp(ya.y + 10, oa.centery - 6, t)))
    for start in (HIT, HIT + 5, HIT + 10):
        t = i - start
        if 0 <= t < 9:
            sprite(FX["psy_ring"][t // 3], (oa.centerx - 12, oa.centery - 12))
    if HIT + 4 <= i < HIT + 26:
        for k in range(3):
            a = (i - HIT) * 0.5 + k * 2.1
            sprite(FX["psy_orb"][1], (oa.centerx - 6 + 26 * math.cos(a), oa.centery - 6 + 20 * math.sin(a)))


def pre_fighting(i, st):
    st["shake"] = shake_for(i, 3, 12)
    st["shake_y"] = (0, -2, 0, 2)[i % 4] if HIT <= i < HIT + 6 else 0
    if i in (HIT, HIT + 1):
        st["tint"] = ((120, 120, 120), pygame.BLEND_ADD)
    elif i in (HIT + 4, HIT + 5):
        st["tint"] = ((255, 190, 140), pygame.BLEND_MULT)


def post_fighting(i, oa, ya, rnd):
    if 19 <= i < HIT:
        t = (i - 19) / (HIT - 19)
        y = lerp(ya.y + 4, oa.y + 22, t * t)
        sprite(FX["fist"][0], (oa.centerx - 8, y))
        if i > 20:
            sprite(FX["dust"][2], (oa.centerx - 4, y + 18))
    if HIT <= i < HIT + 10:
        t = i - HIT
        sprite(FX["pow"][0 if t < 3 or 6 <= t < 8 else 1], (oa.centerx - 12, oa.y + 14))
    if HIT + 2 <= i < HIT + 14:
        t = i - HIT - 2
        for side in (-1, 1):
            sprite(FX["dust"][min(2, t // 4)], (oa.centerx - 4 + side * (16 + t * 2), oa.bottom - 10 - t))


def pre_colorless_slash(i, st):
    st["shake"] = shake_for(i, 1, 10)
    if i in (HIT + 1, HIT + 4, HIT + 7):
        st["tint"] = ((150, 150, 150), pygame.BLEND_ADD)


def post_colorless_slash(i, oa, ya, rnd):
    for k, start in enumerate((HIT - 1, HIT + 2, HIT + 5)):
        t = i - start
        if 0 <= t < 12:
            sprite(FX["slash"][min(2, t)], (oa.x + 4 + k * 6, oa.y + 8 + k * 9))
    if HIT + 3 <= i < HIT + 16:
        for k in range(3):
            r2 = random.Random(i // 3 * 7 + k)
            sprite(FX["cut_spark"][(i + k) % 2], (oa.x + r2.randint(0, 34), oa.y + 6 + r2.randint(0, 40)))


def pre_colorless_tackle(i, st):
    # the attacker itself charges into the target and bounces back
    path = {16: -4, 17: -10, 18: -18, 19: -28, 20: -38, 21: -46, 22: -50, 23: -52, 24: -50,
            25: -40, HIT: -34, HIT + 1: -26, HIT + 2: -18, HIT + 3: -11, HIT + 4: -6, HIT + 5: -3, HIT + 6: -1}
    st["lunge"] = path.get(i, 0) if i >= 16 else {14: 2, 15: 3}.get(i, 0)
    st["shake"] = shake_for(i, 3, 12)
    st["shake_y"] = -3 if i in (HIT, HIT + 1) else (-1 if i in (HIT + 2, HIT + 3) else 0)
    if i in (HIT, HIT + 1):
        st["tint"] = ((120, 120, 120), pygame.BLEND_ADD)


def post_colorless_tackle(i, oa, ya, rnd):
    if 19 <= i < HIT:
        for k in range(2):  # speed lines behind the charging card
            sprite(FX["dust"][2], (ya.x + 6 + k * 24, ya.bottom + 2 + (i % 2) * 3))
    if HIT <= i < HIT + 8:
        sprite(FX["pow"][0 if (i - HIT) < 3 else 1], (oa.centerx - 12, oa.bottom - 14))
    if HIT + 1 <= i < HIT + 14:
        t = i - HIT - 1
        for side in (-1, 1):
            sprite(FX["dust"][min(2, t // 4)], (oa.centerx - 4 + side * (20 + t * 2), oa.bottom - 6 - t // 2))


def pre_colorless_wind(i, st):
    if HIT <= i < HIT + 16:  # pushed back and forth by the gale
        st["shake"] = (3, 4, 3, 1, -1, -2, -1, 1)[i % 8]
    if i in (HIT + 2, HIT + 3, HIT + 8, HIT + 9):
        st["tint"] = ((80, 90, 110), pygame.BLEND_ADD)


def post_colorless_wind(i, oa, ya, rnd):
    for k in range(3):  # gusts spin up from the attacker
        start = 16 + k * 3
        t = (i - start) / 8
        if 0 <= t < 1:
            sprite(FX["gust"][(i + k) % 4], (lerp(ya.centerx - 8, oa.centerx - 8 + (k - 1) * 12, t), lerp(ya.y, oa.y + 20, t)))
    if HIT <= i < HIT + 18:  # the gale circles the target
        t = i - HIT
        for k in range(3):
            a = t * 0.7 + k * 2.1
            sprite(FX["gust"][(t + k) % 4], (oa.centerx - 8 + 22 * math.cos(a), oa.centery - 8 + 16 * math.sin(a)))
    if 18 <= i < HIT + 30:  # feathers drift down
        for k in range(5):
            age = (i - 18 + k * 7) % 28
            x = 112 + k * 22 + 8 * math.sin((age + k * 3) / 3)
            sprite(FX["feather"][(age // 3 + k) % 4], (x, 60 + age * 4))


def pre_colorless_song(i, st):
    if 14 <= i < HIT + 4:  # the singer sways
        st["lunge"] = (0, -1, -2, -1, 0, 1, 0, -1)[i % 8]
    if i >= HIT + 6:
        st["status"] = "ASLEEP"
    if HIT + 2 <= i < HIT + 20 and (i - HIT) % 6 < 3:
        st["tint"] = ((150, 160, 230), pygame.BLEND_MULT)
    if i >= HIT + 20:
        st["tint"] = ((200, 205, 235), pygame.BLEND_MULT)


def post_colorless_song(i, oa, ya, rnd):
    for k in range(6):  # notes float up on a wave
        start = 14 + k * 3
        t = (i - start) / 12
        if 0 <= t < 1:
            x = lerp(ya.centerx - 4 + (k % 3 - 1) * 10, oa.centerx - 4 + (k % 3 - 1) * 14, t) + 6 * math.sin(t * 9 + k)
            sprite(FX["note"][k % 2], (x, lerp(ya.y + 4, oa.y + 26, t)))
    if HIT + 6 <= i:  # Zzz rising from the sleeper
        for k in range(3):
            age = (i - HIT - 6 + k * 6) % 18
            sprite(FX["zz"][0], (oa.right - 4 + age // 3 + k * 3, oa.y + 22 - age))


LUNGE = {14: -2, 15: -5, 16: -8, 17: -10, 18: -9, 19: -6, 20: -3, 21: -1}


def frame(typ, i):
    attacker, atk, dmg, energies, discards = ATTACKS[typ]
    st = {"log": ["", ""]}
    st["lunge"] = LUNGE.get(i, 0)
    if discards:
        st["my_energy"] = energies if i < 15 else energies[:-1]
        st["disc"] = 3 if i < 21 else 4
    drain = max(0, (i - (HIT + 8)) // 3)
    st["opp_hp"] = max(60 - dmg, 60 - 10 * drain) if i >= HIT + 8 else 60
    if i >= HIT + 8 and not dmg:
        st["log"] = ["Machoke fell", "asleep!"]
    elif i >= HIT + 8:
        st["log"] = ["Machoke took", "%d damage!" % dmg]
    elif i >= 14:
        st["log"] = ["%s used" % attacker, atk + "!"]
    else:
        st["log"] = ["Your turn.", ""]
    globals()["pre_" + typ](i, st)
    oa, ya = board(st, attacker, energies)
    if 2 <= i < 14:
        banner("%s used %s!" % (attacker, atk))
    globals()["post_" + typ](i, oa, ya, random.Random(i * 7 + 3))
    if dmg and HIT + 2 <= i < HIT + 34:
        t = min(1.0, (i - HIT - 2) / 8)
        big_number("-%d" % dmg, (oa.centerx, oa.y + 18 - 16 * t))
    MA.F.flush()
    return MA.F.out


def render(typ):
    frames = []
    for i in range(TOTAL):
        MA.F = MA.Frame()
        surf = frame(typ, i)
        frames.append(Image.frombytes("RGB", surf.get_size(), pygame.image.tobytes(surf, "RGB")))
    durations = [TICK_MS] * TOTAL
    durations[-1] = 1200
    out = os.path.join(M.OUT, "fx_%s.gif" % typ)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0)
    return frames


def main(types):
    keys = []
    for typ in types:
        fr = render(typ)
        keys.append(fr[HIT + 4].crop((180, 100, 460, 420)))
        print("ok", typ)
    sheet = Image.new("RGB", (280 * len(keys), 320))
    for j, k in enumerate(keys):
        sheet.paste(k, (280 * j, 0))
    sheet.save(os.path.join(M.OUT, "fx_keys.png"))


if __name__ == "__main__":
    main(sys.argv[1:] or list(ATTACKS))
