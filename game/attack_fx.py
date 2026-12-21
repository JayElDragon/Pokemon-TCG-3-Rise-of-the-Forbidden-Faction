"""Attack animations for the duel board: one per type, four styles for Colorless.

An AttackFX runs on a 25-ticks-a-second clock. Its timeline starts when the attacker
lunges (tick 14) and hits at tick HIT; the damage number and HP change come from the
engine's on_hit hook right after. Positions are board units (see board_gbc); sprites are
pixel art from assets/fx/, drawn at 2x.

    fx = AttackFX("fire", attacker_rect, target_rect, upward=True)
    st = fx.state(tick)          # lunge / shake / tint for the two cards
    fx.draw(screen, tick, target_rect_now, attacker_rect_now)
"""
import json
import math
import os
import random

import pygame

import board_gbc as B
import tcg_fx

START = 14
HIT = 26
END = HIT + 22
TICK_MS = 40
DURATION = (END - START) * TICK_MS / 1000

_frames = None


def frames():
    global _frames
    if _frames is None:
        base = os.path.join("assets", "fx")
        with open(os.path.join(base, "index.json")) as f:
            index = json.load(f)
        _frames = {}
        for name, (w, h, n) in index.items():
            sheet = pygame.image.load(os.path.join(base, name + ".png")).convert_alpha()
            _frames[name] = [pygame.transform.scale(sheet.subsurface((i * w, 0, w, h)), (w * B.Z, h * B.Z)) for i in range(n)]
    return _frames


def _core(r):
    c = pygame.Rect(0, 0, min(r.w, 40), min(r.h, 52))
    c.center = r.center
    return c


def lerp(a, b, t):
    return a + (b - a) * t


def shake_for(i, amp=2, length=14):
    if HIT <= i < HIT + length:
        return (amp, -amp, amp // 2 or 1, -(amp // 2 or 1))[i % 4]
    return 0


ADD, MULT = pygame.BLEND_ADD, pygame.BLEND_MULT
LUNGE = {14: -2, 15: -5, 16: -8, 17: -10, 18: -9, 19: -6, 20: -3, 21: -1}


def support_kind(atk):
    """Pure setup moves stay on their own side. Zero damage alone is not enough:
    e.g. Life Drain, Sleep Powder, or attacks that hit the Bench still target the rival."""
    if atk.base or str(atk.damage or "").strip() not in ("", "-", "0"):
        return None
    fx = atk.fx
    keys = set(fx)
    if not keys:
        return None
    if (keys <= {"discard", "healAll", "heal", "flipHeal", "needsCounters", "selfStatus"}
            and keys & {"healAll", "heal", "flipHeal"}):
        return "heal"
    x = fx.get("x")
    if x in {"flipHealN", "healBoth", "healOwnAll", "healBenchByType"} or (
            x == "discardOrFail" and fx.get("healAll")):
        return "heal"
    if x == "coin":
        payload = {key for branch in ("heads", "tails")
                   for key in (fx.get(branch) or {})}
        if payload and payload <= {"heal", "healOne", "healAny", "healBench", "healOpp", "selfStatus"}:
            return "heal"
        if payload and payload <= {"endure", "halve", "shield"}:
            return "guard"
        if payload and payload <= {"attachHand", "attachSelf"}:
            return "charge"
    if keys <= {"discard", "shield", "flipShield", "reduce", "focus", "destinyBond", "mirrorShell"} or x in {"halve", "guard"}:
        return "guard"
    if keys <= {"discard", "attachFromDiscard", "searchAttach", "searchEnergy", "flipRecoverEnergy"}:
        return "charge"
    if keys & {"draw", "flipDraw"} and keys <= {"discard", "draw", "flipDraw"}:
        return "draw"
    if keys <= {"discard", "callFamily", "callFriend", "draw", "flipDraw", "handReset", "helpingHand", "shuffleSelf"} or x == "callType":
        return "setup"
    return None


SUPPORT_COLORS = {"heal": (116, 255, 168), "guard": (116, 216, 255),
                  "charge": (255, 190, 88), "setup": (204, 157, 255),
                  "draw": (240, 211, 120)}


def draw_support(screen, rect, kind, k):
    """Local pixel effect; never moves either card or flashes a target."""
    r = pygame.Rect(rect)
    color = SUPPORT_COLORS[kind]
    pad = 56
    layer = pygame.Surface((r.w + 2 * pad, r.h + 2 * pad), pygame.SRCALPHA)
    if kind == "draw":
        # A card lifts next to its caster instead of lunging toward the rival.
        # It is a cue, not a preview of which card was drawn.
        lift = 1 - (1 - k) ** 2
        alpha = round(255 * max(0, min(1, k * 8, (1 - k) * 5)))
        x = min(layer.get_width() - 24, pad + r.w - 9 + round(12 * lift))
        y = pad + r.h // 2 - 10 - round(32 * lift)
        card = pygame.Rect(x, y, 21, 28)
        pygame.draw.rect(layer, (19, 27, 55, alpha), card.inflate(4, 4))
        pygame.draw.rect(layer, (*color, alpha), card)
        pygame.draw.rect(layer, (62, 94, 160, alpha), card.inflate(-6, -6))
        cx, cy = card.center
        pygame.draw.rect(layer, (233, 243, 255, alpha), (cx - 4, cy - 1, 9, 3))
        pygame.draw.rect(layer, (233, 243, 255, alpha), (cx - 1, cy - 4, 3, 9))
        screen.blit(layer, layer.get_rect(center=r.center))
        return
    cx, cy = layer.get_rect().center
    fade = max(0, min(1, k * 7, (1 - k) * 4))
    for j in range(3):
        q = (k * 1.52 - j * 0.21)
        if not 0 < q < 1:
            continue
        grow = int(14 + 45 * q)
        alpha = int(220 * fade * (1 - q))
        ring = pygame.Rect(0, 0, r.w + grow, r.h + grow)
        ring.center = (cx, cy)
        if kind == "guard":
            pygame.draw.rect(layer, (*color, alpha), ring, 3, border_radius=9)
        else:
            pygame.draw.ellipse(layer, (*color, alpha), ring, 3)
    for i in range(9):
        q = (k + i * 0.13) % 1
        angle = i * math.tau / 9 + k * (2.2 if kind == "charge" else 0.6)
        x = round(cx + (r.w / 2 + 16) * math.cos(angle))
        y = round(cy + (r.h / 2 + 14) * math.sin(angle) - 24 * q)
        sparkle = (*color, int(240 * fade * (1 - q * 0.65)))
        n = 4 + i % 3
        if kind == "heal":
            pygame.draw.rect(layer, sparkle, (x - n, y - 1, 2 * n + 1, 3))
            pygame.draw.rect(layer, sparkle, (x - 1, y - n, 3, 2 * n + 1))
        elif kind == "charge":
            pygame.draw.polygon(layer, sparkle, ((x + 2, y - n), (x + n, y - n), (x, y + 1),
                                                 (x + 3, y + 1), (x - n, y + n), (x - 2, y)))
        else:
            pygame.draw.polygon(layer, sparkle, ((x, y - n), (x + n, y), (x, y + n), (x - n, y)), 2)
    screen.blit(layer, layer.get_rect(center=r.center))


class AttackFX:
    def __init__(self, kind, attacker, target, upward):
        self.kind = kind
        self.dir = 1 if upward else -1  # +1: the attacker is below the target
        self.a0 = pygame.Rect(attacker)
        self.t0 = pygame.Rect(target)
        self.flash = None

    @staticmethod
    def for_attack(pokemon_type, attack_name, attacker, target, upward):
        return AttackFX(tcg_fx.fx_for(pokemon_type, attack_name), attacker, target, upward)

    # ------------------------------------------------------------ state of the cards
    def state(self, i):
        st = {"lunge": LUNGE.get(i, 0), "shake": 0, "shake_y": 0, "tint": None}
        getattr(self, "pre_" + self.kind, lambda i, st: None)(i, st)
        st["lunge"] *= self.dir   # negative lunge = towards the target
        st["shake_y"] *= self.dir
        return st

    # ------------------------------------------------------------ drawing
    def draw(self, s, i, oa, ya):
        """oa / ya: the target's and attacker's board rects as drawn this frame."""
        self.s = s
        self.flash = None
        # the effects were laid out for the old small board cards (about 40x52): centre that box on the cards as
        # they are drawn now, or every effect leans to the card's left (user, 2026-12-16)
        oa, ya = _core(oa), _core(ya)
        getattr(self, "post_" + self.kind)(i, oa, ya, random.Random(i * 7 + 3))
        if self.flash:
            s.fill(self.flash, special_flags=ADD)

    def tint(self, s, rect, st):
        if st.get("tint"):
            col, mode = st["tint"]
            s.fill(col, B.R(rect), special_flags=mode)

    def sprite(self, name, n, pos, flip_x=False, flip_y=False):
        img = frames()[name][n]
        if flip_x or flip_y:
            img = pygame.transform.flip(img, flip_x, flip_y)
        self.s.blit(img, B.P(round(pos[0]), round(pos[1])))

    def towards(self, ya, oa, t):
        """A point between the attacker's leading edge and the target's centre."""
        start_y = ya.y if self.dir > 0 else ya.bottom - 10
        return lerp(start_y, oa.centery, t)

    # ------------------------------------------------------------ fire
    def pre_fire(self, i, st):
        st["shake"] = shake_for(i)
        if i in (HIT, HIT + 1):
            st["tint"] = ((170, 170, 170), ADD)
        elif i in (HIT + 4, HIT + 5, HIT + 8, HIT + 9, HIT + 12, HIT + 13):
            st["tint"] = ((255, 80, 64), MULT)

    def post_fire(self, i, oa, ya, rnd):
        if 17 <= i < HIT:
            t = (i - 17) / (HIT - 17)
            bx, by = oa.centerx - 5, self.towards(ya, oa, t) - 5
            self.sprite("fire_ball", i % 2, (bx, by))
            for k in range(2):
                self.sprite("fire_spark", min(2, k + (i % 2)), (bx + 2 + rnd.randint(-3, 3), by + (10 + k * 6) * self.dir))
        flames = ((oa.x + 3, oa.bottom - 46, HIT + 3), (oa.x + 21, oa.bottom - 48, HIT + 5),
                  (oa.x - 6, oa.bottom - 24, HIT), (oa.x + 12, oa.bottom - 26, HIT + 2), (oa.x + 30, oa.bottom - 24, HIT + 4))
        for n, (fx, fy, start) in enumerate(flames):
            t = i - start
            if 0 <= t < 20:
                self.sprite("fire_flame", 3 if t >= 16 else (t // 2 + n) % 3, (fx, fy))
        if HIT + 6 <= i < END:
            for k in range(4):
                age = (i - HIT - 6 + k * 5) % 12
                self.sprite("fire_spark", min(2, age // 4), (oa.x + 4 + (k * 11 + age) % 36, oa.y + 30 - age * 3))

    # ------------------------------------------------------------ water
    def pre_water(self, i, st):
        st["shake"] = shake_for(i, 1)
        if i in (HIT, HIT + 1):
            st["tint"] = ((150, 150, 170), ADD)
        elif i in (HIT + 4, HIT + 5, HIT + 8, HIT + 9, HIT + 12, HIT + 13):
            st["tint"] = ((110, 160, 255), MULT)

    def post_water(self, i, oa, ya, rnd):
        for k in range(9):
            t = (i - (15 + k)) / 7
            if 0 <= t < 1:
                x = lerp(ya.x + 16, oa.x + 6 + (k * 7) % 26, t)
                y = self.towards(ya, oa, t) - 10 * math.sin(math.pi * t)
                self.sprite("water_drop", k % 2, (x, y), flip_y=self.dir < 0)
        for sx, sy, start in ((oa.x - 4, oa.y + 22, HIT), (oa.x + 16, oa.y + 4, HIT + 2), (oa.x + 26, oa.y + 30, HIT + 4)):
            t = i - start
            if 0 <= t < 10:
                self.sprite("water_splash", (0, 1, 1, 1, 2, 2, 2, 2, 2, 2)[t], (sx, sy))
        if HIT + 6 <= i < END:
            for k in range(5):
                age = (i - HIT - 6 + k * 4) % 16
                self.sprite("water_bubble", k % 2, (oa.x + 2 + k * 8 + 2 * math.sin((age + k) / 2), oa.bottom - 6 - age * 3))

    # ------------------------------------------------------------ lightning
    def pre_lightning(self, i, st):
        st["shake"] = shake_for(i, 2, 18)
        if HIT + 5 <= i < HIT + 16 and (i // 2) % 2:
            st["tint"] = ((255, 236, 96), MULT)

    def post_lightning(self, i, oa, ya, rnd):
        if 18 <= i < HIT:
            for k in range(3):
                a = i * 0.9 + k * 2.1
                self.sprite("bolt_spark", (i + k) % 2, (ya.centerx - 3 + 18 * math.cos(a), ya.y + 20 + 18 * math.sin(a)))
        if HIT - 1 <= i < HIT + 15 and (i - HIT) % 3 != 2:
            flip = (i // 3) % 2 == 1
            n = (i // 3) % 2
            self.sprite("bolt", n, (oa.centerx - 7, oa.y - 50), flip)
            self.sprite("bolt", n, (oa.centerx - 7, oa.y - 23), not flip)
        if i in (HIT, HIT + 3, HIT + 7):
            self.flash = (90, 90, 60)
        if HIT <= i < HIT + 22:
            for k in range(5):
                r2 = random.Random(i // 2 * 13 + k)
                self.sprite("bolt_spark", (i + k) % 2, (oa.x - 6 + r2.randint(0, 46), oa.y + r2.randint(0, 50)))

    # ------------------------------------------------------------ grass
    def pre_grass(self, i, st):
        st["shake"] = shake_for(i, 1)
        if i in (HIT + 3, HIT + 4, HIT + 7, HIT + 8, HIT + 11, HIT + 12):
            st["tint"] = ((140, 255, 140), MULT)

    def post_grass(self, i, oa, ya, rnd):
        for k in range(10):
            t = (i - (15 + k)) / 9
            if 0 <= t < 1:
                x = lerp(ya.centerx - 4, oa.centerx - 4, t) + 14 * math.sin(t * 2 * math.pi + k)
                self.sprite("leaf", (i + k) % 4, (x, self.towards(ya, oa, t) - 4))
        if HIT <= i < HIT + 16:
            t = i - HIT
            for k in range(10):
                a = k * 2 * math.pi / 10 + 0.3
                self.sprite("leaf", (t + k) % 4, (oa.centerx - 4 + math.cos(a) * (6 + t * 2.4),
                                                   oa.centery - 4 + math.sin(a) * (6 + t * 2.0) + t * 0.6))

    # ------------------------------------------------------------ psychic
    def pre_psychic(self, i, st):
        if HIT <= i < HIT + 20:
            st["shake"] = (1, 1, 0, -1, -1, 0)[i % 6]
            if (i - HIT) % 4 < 2:
                st["tint"] = ((210, 140, 255), MULT)

    def post_psychic(self, i, oa, ya, rnd):
        if 16 <= i < HIT:
            t = (i - 16) / (HIT - 16)
            self.sprite("psy_orb", (i // 2) % 2, (oa.centerx - 6 + 5 * math.sin(i / 1.5), self.towards(ya, oa, t) - 6))
        for start in (HIT, HIT + 5, HIT + 10):
            t = i - start
            if 0 <= t < 9:
                self.sprite("psy_ring", t // 3, (oa.centerx - 12, oa.centery - 12))
        if HIT + 4 <= i < END:
            for k in range(3):
                a = (i - HIT) * 0.5 + k * 2.1
                self.sprite("psy_orb", 1, (oa.centerx - 6 + 26 * math.cos(a), oa.centery - 6 + 20 * math.sin(a)))

    # ------------------------------------------------------------ fighting
    def pre_fighting(self, i, st):
        st["shake"] = shake_for(i, 3, 12)
        st["shake_y"] = (0, -2, 0, 2)[i % 4] if HIT <= i < HIT + 6 else 0
        if i in (HIT, HIT + 1):
            st["tint"] = ((120, 120, 120), ADD)
        elif i in (HIT + 4, HIT + 5):
            st["tint"] = ((255, 190, 140), MULT)

    def post_fighting(self, i, oa, ya, rnd):
        if 19 <= i < HIT:
            t = (i - 19) / (HIT - 19)
            y = self.towards(ya, oa, t * t) - 8
            self.sprite("fist", 0, (oa.centerx - 8, y), flip_y=self.dir < 0)
            if i > 20:
                self.sprite("dust", 2, (oa.centerx - 4, y + 18 * self.dir))
        if HIT <= i < HIT + 10:
            t = i - HIT
            self.sprite("pow", 0 if t < 3 or 6 <= t < 8 else 1, (oa.centerx - 12, oa.y + 14))
        if HIT + 2 <= i < HIT + 14:
            t = i - HIT - 2
            for side in (-1, 1):
                self.sprite("dust", min(2, t // 4), (oa.centerx - 4 + side * (16 + t * 2), oa.bottom - 10 - t))

    # ------------------------------------------------------------ colorless: slash
    def pre_colorless_slash(self, i, st):
        st["shake"] = shake_for(i, 1, 10)
        if i in (HIT + 1, HIT + 4, HIT + 7):
            st["tint"] = ((150, 150, 150), ADD)

    def post_colorless_slash(self, i, oa, ya, rnd):
        for k, start in enumerate((HIT - 1, HIT + 2, HIT + 5)):
            t = i - start
            if 0 <= t < 12:
                self.sprite("slash", min(2, t), (oa.x + 4 + k * 6, oa.y + 8 + k * 9))
        if HIT + 3 <= i < HIT + 16:
            for k in range(3):
                r2 = random.Random(i // 3 * 7 + k)
                self.sprite("cut_spark", (i + k) % 2, (oa.x + r2.randint(0, 34), oa.y + 6 + r2.randint(0, 40)))

    # ------------------------------------------------------------ colorless: tackle
    def pre_colorless_tackle(self, i, st):
        path = {16: -4, 17: -10, 18: -18, 19: -28, 20: -38, 21: -46, 22: -50, 23: -52, 24: -50,
                25: -40, HIT: -34, HIT + 1: -26, HIT + 2: -18, HIT + 3: -11, HIT + 4: -6, HIT + 5: -3, HIT + 6: -1}
        st["lunge"] = path.get(i, 0) if i >= 16 else {14: 2, 15: 3}.get(i, 0)
        st["shake"] = shake_for(i, 3, 12)
        st["shake_y"] = -3 if i in (HIT, HIT + 1) else (-1 if i in (HIT + 2, HIT + 3) else 0)
        if i in (HIT, HIT + 1):
            st["tint"] = ((120, 120, 120), ADD)

    def post_colorless_tackle(self, i, oa, ya, rnd):
        if 19 <= i < HIT:
            behind = ya.bottom + 2 if self.dir > 0 else ya.y - 8
            for k in range(2):
                self.sprite("dust", 2, (ya.x + 6 + k * 24, behind + (i % 2) * 3 * self.dir))
        if HIT <= i < HIT + 8:
            edge = oa.bottom - 14 if self.dir > 0 else oa.y - 10
            self.sprite("pow", 0 if (i - HIT) < 3 else 1, (oa.centerx - 12, edge))
        if HIT + 1 <= i < HIT + 14:
            t = i - HIT - 1
            for side in (-1, 1):
                self.sprite("dust", min(2, t // 4), (oa.centerx - 4 + side * (20 + t * 2), oa.bottom - 6 - t // 2))

    # ------------------------------------------------------------ bite: jaws snap shut twice
    def pre_colorless_bite(self, i, st):
        st["shake"] = shake_for(i, 3, 6) or shake_for(i - 7, 2, 6)
        st["shake_y"] = 2 if i in (HIT, HIT + 7) else 0
        if i in (HIT, HIT + 7):
            st["tint"] = ((140, 140, 140), ADD)
        elif i in (HIT + 2, HIT + 3, HIT + 9):
            st["tint"] = ((255, 120, 130), MULT)

    def jaw_gap(self, i):
        if 17 <= i < HIT:
            t = (i - 17) / (HIT - 17)
            return round(lerp(22, 0, t * t))
        t = i - HIT
        return (0, 0, 0, 2, 6, 9, 6, 0, 0, 0, 0, 2, 5)[t] if 0 <= t < 13 else None

    def post_colorless_bite(self, i, oa, ya, rnd):
        gap = self.jaw_gap(i)
        if gap is not None:
            cx, cy = oa.centerx - 12, oa.centery - 4
            self.sprite("fang", 0, (cx, cy - 8 - gap))
            self.sprite("fang", 0, (cx + 3, cy + gap), flip_y=True)   # offset so the teeth interlock
        if HIT <= i < HIT + 4 or HIT + 7 <= i < HIT + 10:
            for k in (-1, 1):
                self.sprite("cut_spark", (i + k) % 2, (oa.centerx - 4 + k * 16, oa.centery - 6 + k * 3))

    # ------------------------------------------------------------ sting: needles fly in
    def pre_colorless_sting(self, i, st):
        st["shake"] = 1 if i in (HIT - 6, HIT - 3) else shake_for(i, 2, 8)
        if i in (HIT, HIT + 1):
            st["tint"] = ((140, 140, 140), ADD)
        elif HIT + 3 <= i < HIT + 12 and (i - HIT) % 3 == 0:
            st["tint"] = ((220, 160, 255), MULT)

    def post_colorless_sting(self, i, oa, ya, rnd):
        for k, land in enumerate((HIT - 6, HIT - 3, HIT)):
            t = (i - (land - 6)) / 6
            dx = (-9, 9, 0)[k]
            if 0 <= t < 1:
                y = self.towards(ya, oa, t) - 6
                self.sprite("needle", 0, (oa.centerx - 3 + dx * t, y), flip_y=self.dir < 0)
            elif 0 <= i - land < 5:
                y = oa.centery - 6 + (4 if self.dir > 0 else -4)
                self.sprite("needle", 0, (oa.centerx - 3 + dx, y), flip_y=self.dir < 0)
                if i - land < 3:
                    self.sprite("cut_spark", (i + k) % 2, (oa.centerx - 4 + dx, y - 4 * self.dir))

    # ------------------------------------------------------------ colorless: wind
    def pre_colorless_wind(self, i, st):
        if HIT <= i < HIT + 16:
            st["shake"] = (3, 4, 3, 1, -1, -2, -1, 1)[i % 8]
        if i in (HIT + 2, HIT + 3, HIT + 8, HIT + 9):
            st["tint"] = ((80, 90, 110), ADD)

    def post_colorless_wind(self, i, oa, ya, rnd):
        for k in range(3):
            t = (i - (16 + k * 3)) / 8
            if 0 <= t < 1:
                self.sprite("gust", (i + k) % 4, (lerp(ya.centerx - 8, oa.centerx - 8 + (k - 1) * 12, t), self.towards(ya, oa, t) - 8))
        if HIT <= i < HIT + 18:
            t = i - HIT
            for k in range(3):
                a = t * 0.7 + k * 2.1
                self.sprite("gust", (t + k) % 4, (oa.centerx - 8 + 22 * math.cos(a), oa.centery - 8 + 16 * math.sin(a)))
        if 18 <= i < END:
            for k in range(5):
                age = (i - 18 + k * 7) % 28
                self.sprite("feather", (age // 3 + k) % 4, (112 + k * 22 + 8 * math.sin((age + k * 3) / 3), 60 + age * 4))

    # ------------------------------------------------------------ colorless: song
    def pre_colorless_song(self, i, st):
        if 14 <= i < HIT + 4:
            st["lunge"] = (0, -1, -2, -1, 0, 1, 0, -1)[i % 8]
        if HIT + 2 <= i < HIT + 20 and (i - HIT) % 6 < 3:
            st["tint"] = ((150, 160, 230), MULT)

    def post_colorless_song(self, i, oa, ya, rnd):
        for k in range(6):
            t = (i - (14 + k * 3)) / 12
            if 0 <= t < 1:
                x = lerp(ya.centerx - 4 + (k % 3 - 1) * 10, oa.centerx - 4 + (k % 3 - 1) * 14, t) + 6 * math.sin(t * 9 + k)
                self.sprite("note", k % 2, (x, self.towards(ya, oa, t) - 4))
        if HIT + 6 <= i:
            for k in range(3):
                age = (i - HIT - 6 + k * 6) % 18
                self.sprite("zz", 0, (oa.right - 4 + age // 3 + k * 3, oa.y + 22 - age))
