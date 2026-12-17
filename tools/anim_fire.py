"""Fire attack animation test on the Legacy-style board: Charmeleon uses Flamethrower on
Machoke. Writes tools/mockups/fire_attack.gif (and a frame strip PNG).

    python tools/anim_fire.py
"""
import os
import random

import pygame
from PIL import Image

import mockup_assets as MA
import mockup_board as M
import fx_fire
from mockup_board import W, H, INK, WHITE, GOLD, RED, card, text, panel

MA_Z = MA.Z
FX = fx_fire.build(os.path.join(M.GAME, "assets", "fx"))
TICK_MS = 40


def sprite(surf, pos):
    """Blit a pixel-art sprite at 2x (crisp), canvas position."""
    MA.F.img(pygame.transform.scale(surf, (surf.get_width() * MA_Z, surf.get_height() * MA_Z)), pos)


def tint(rect, color, mode):
    MA.F.flush()
    r = pygame.Rect(rect)
    MA.F.out.fill(color, (r.x * MA_Z, r.y * MA_Z, r.w * MA_Z, r.h * MA_Z), special_flags=mode)


def board(st):
    F = MA.F
    MA.background()
    MA.plate((2, 2, 88, 32), "tyler", "TYLER", "FIGHTING", (176, 40, 56))
    MA.prizes((2, 37, 88, 34), 5)
    MA.bench((94, 2, 163, 52), [(card("Machop"), 50, []), (card("Hitmonchan"), 70, ["Fighting"])])
    MA.piles((260, 2, 58, 52), 42, 2, card("PlusPower"))
    M.stadium_slot(F.s, (100, 104, 30, 40))
    oa = pygame.Rect(140 + st.get("shake", 0), 84, 40, 55)
    MA.face(oa, card("Machoke"), energies=["Fighting"] * 3)
    if st.get("flash") == "white":
        tint(oa, (170, 170, 170), pygame.BLEND_ADD)
    elif st.get("flash") == "red":
        tint(oa, (255, 80, 64), pygame.BLEND_MULT)
    MA.hp_box((160, 70), st.get("opp_hp", 60), 80)
    ya = pygame.Rect(140, 142 + st.get("lunge", 0), 40, 55)
    MA.face(ya, card("Charmeleon"), energies=st.get("my_energy", ["Fire", "Fire", "Fire"]))
    MA.hp_box((ya.x - 52 if ya.x > 0 else 0, 172), 50, 80)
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


def big_number(s, txt, center):
    img = M.FONT.render(txt, False, WHITE)
    x, y = center[0] - img.get_width() // 2, center[1]
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        s.blit(M.FONT.render(txt, False, INK), (x + dx, y + dy))
    s.blit(M.FONT.render(txt, False, RED), (x, y))


def frame(i, rnd_state):
    st = {"log": ["", ""]}
    rnd = random.Random(i * 7 + 3)
    # timeline
    if i < 14:
        st["log"] = ["Your turn.", ""]
    lunge = {14: -2, 15: -5, 16: -8, 17: -10, 18: -9, 19: -6, 20: -3, 21: -1}
    st["lunge"] = lunge.get(i, 0)
    st["my_energy"] = ["Fire", "Fire", "Fire"] if i < 15 else ["Fire", "Fire"]
    st["disc"] = 3 if i < 21 else 4
    hit = 26
    if hit <= i < hit + 18:
        st["shake"] = (2, -2, 1, -1)[i % 4] if i < hit + 14 else 0
    if i in (hit, hit + 1):
        st["flash"] = "white"
    elif i in (hit + 4, hit + 5, hit + 8, hit + 9, hit + 12, hit + 13):
        st["flash"] = "red"
    drain = max(0, (i - (hit + 8)) // 3)
    st["opp_hp"] = max(10, 60 - 10 * drain) if i >= hit + 8 else 60
    if i >= hit + 8:
        st["log"] = ["Machoke took", "50 damage!"]
    elif i >= 14:
        st["log"] = ["Charmeleon used", "Flamethrower!"]

    oa, ya = board(st)
    F = MA.F
    if 2 <= i < 14:
        banner("Charmeleon used Flamethrower!")
    # the discarded Fire Energy floats off Charmeleon to the discard pile
    if 15 <= i < 21:
        t = (i - 15) / 5
        x = ya.x + 17 + (281 - (ya.x + 17)) * t
        y = ya.bottom - 5 + (214 - (ya.bottom - 5)) * t - 14 * (1 - (2 * t - 1) ** 2)
        MA.energy("Fire", (x, y), 8)
    # fireball: from Charmeleon up to Machoke
    if 17 <= i < hit:
        t = (i - 17) / (hit - 17)
        bx, by = 155, (ya.y + 4) + (oa.centery - 5 - (ya.y + 4)) * t
        sprite(FX["fire_ball"][i % 2], (bx, by))
        for k in range(2):
            sprite(FX["fire_spark"][min(2, k + (i % 2))], (bx + 2 + rnd.randint(-3, 3), by + 10 + k * 6))
    # burst: three flames rising over Machoke, staggered
    flames = ((oa.x + 3, oa.bottom - 46, hit + 3), (oa.x + 21, oa.bottom - 48, hit + 5),
              (oa.x - 6, oa.bottom - 24, hit), (oa.x + 12, oa.bottom - 26, hit + 2), (oa.x + 30, oa.bottom - 24, hit + 4))
    for n, (fx, fy, start) in enumerate(flames):
        t = i - start
        if 0 <= t < 20:
            fr = 3 if t >= 16 else (t // 2 + n) % 3
            sprite(FX["fire_flame"][fr], (fx, fy))
    # sparks drifting up afterwards
    if hit + 6 <= i < hit + 30:
        for k in range(4):
            age = (i - hit - 6 + k * 5) % 12
            sx = oa.x + 4 + (k * 11 + age) % 36
            sy = oa.y + 30 - age * 3
            sprite(FX["fire_spark"][min(2, age // 4)], (sx, sy))
    # damage number
    if hit + 2 <= i < hit + 34:
        t = min(1.0, (i - hit - 2) / 8)
        big_number(F.s, "-50", (oa.centerx, oa.y + 18 - 16 * t))
    F.flush()
    return F.out


def main():
    MA.F = MA.Frame()
    MA.background()  # load caches
    frames = []
    total = 72
    for i in range(total):
        MA.F = MA.Frame()
        surf = frame(i, None)
        frames.append(Image.frombytes("RGB", surf.get_size(), pygame.image.tobytes(surf, "RGB")))
    out = os.path.join(M.OUT, "fire_attack.gif")
    durations = [TICK_MS] * total
    durations[-1] = 1200
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=False)
    # strip of key frames for a quick look
    keys = [8, 17, 22, 27, 31, 40]
    strip = Image.new("RGB", (320 * len(keys), 288))
    for j, k in enumerate(keys):
        strip.paste(frames[k].resize((320, 288), Image.NEAREST), (320 * j, 0))
    strip.save(os.path.join(M.OUT, "fire_attack_keys.png"))
    print("saved", out)


if __name__ == "__main__":
    main()
