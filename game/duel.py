"""The duel screen: draws the playmat and lets the player take part in a duel run by tcg.engine.

The engine runs as an asyncio task. Whenever it needs the player, the human
controller parks an asyncio future here; the screen shows a menu and resolves the
future with the answer. Engine hooks (coin flips, hits, attacks...) play short
animations by awaiting asyncio.sleep, so the duel moves at a readable pace.
"""
import asyncio
import math
import os
from types import SimpleNamespace

import pygame
import pixel_font

import attack_fx as AFX
import coin3d
from fx_viewport import expanded
import duel_zoom as DZ
import duel_talk
import audio
import board_gbc as B
import duel_anims as DA
import tcg_ui as U
from tcg import text as T
from tcg.ai import AIController
from tcg.cards import PRIZES
from tcg.engine import Game, can_pay, is_basic

# Animation speed: tests set it to 0 to run duels quickly.
SPEED = 1.0


async def wait(seconds):
    await asyncio.sleep(seconds * SPEED)


# layout, in board units: 512 x 288 (a 1024 x 576 canvas, 16:9; see board_gbc). Left column: the opponent's
# plate and Prizes, the turn, yours, the log. Middle: the field and your hand. Right: piles, stadium, END TURN.
CANVAS = (1024, 576)
MID_X = 192                      # screen x of the 640-wide middle where the pop-ups (zoom, coin, menus) draw
OPP_PLATE = pygame.Rect(2, 2, 88, 32)
OPP_HAND = pygame.Rect(2, 36, 88, 13)
OPP_PRIZES = pygame.Rect(2, 52, 88, 78)
TURN_Y = 134
YOU_PRIZES = pygame.Rect(2, 152, 88, 78)
LOG_BOX = pygame.Rect(2, 232, 90, 54)
OPP_BENCH = pygame.Rect(DA.OPP_BENCH)
YOU_BENCH = pygame.Rect(DA.YOU_BENCH)
OPP_ACTIVE = pygame.Rect(250, 16, 76, 106)
YOU_ACTIVE = pygame.Rect(186, 140, 76, 106)
OPP_PILES = pygame.Rect(DA.OPP_PILES)
YOU_PILES = pygame.Rect(DA.YOU_PILES)
OPP_STADIUM = pygame.Rect(448, 82, 34, 46)
YOU_STADIUM = pygame.Rect(108, 178, 34, 46)
END_BTN = pygame.Rect(420, 138, 46, 26)
FORFEIT_BTN = pygame.Rect(468, 138, 42, 26)
MENU_BTN = pygame.Rect(420, 138, 90, 26)
YOU_PLATE = pygame.Rect(420, 248, 90, 36)
HAND_X, HAND_W, HAND_Y = 96, 320, 252
HAND_CARD = (44, 62)
LIFT_CARD = (58, 80)
# The portrait shell uses a different board, not a scaled or cropped 16:9 image.
# Keep the 640x576 popup coordinate system centered in every version.
_LAYOUT_FIELDS = (
    "CANVAS MID_X OPP_PLATE OPP_HAND OPP_PRIZES TURN_Y YOU_PRIZES LOG_BOX "
    "OPP_BENCH YOU_BENCH OPP_ACTIVE YOU_ACTIVE OPP_PILES YOU_PILES "
    "OPP_STADIUM YOU_STADIUM END_BTN FORFEIT_BTN MENU_BTN YOU_PLATE "
    "HAND_X HAND_W HAND_Y HAND_CARD LIFT_CARD"
).split()
WIDE_LAYOUT = SimpleNamespace(**{k: globals()[k] for k in _LAYOUT_FIELDS}, compact=False)


def _portrait_layout(width):
    dx = (width // 2 - 320) // 2
    specs = {
        "OPP_PLATE": (2, 2, 116, 32), "OPP_HAND": (122, 6, 88, 13),
        "OPP_PRIZES": (2, 39, 62, 70), "OPP_BENCH": (68, 36, 116, 91),
        # Keep the original active card ratio (240x330); only fit it to the
        # compact reserved slot, centered vertically. Never stretch to fill it.
        "OPP_ACTIVE": (186, 38, 56, 77), "OPP_PILES": (244, 2, 74, 64),
        "OPP_STADIUM": (269, 82, 35, 46), "YOU_PILES": (2, 151, 64, 62),
        "YOU_STADIUM": (17, 224, 34, 27), "YOU_ACTIVE": (70, 158, 60, 83),
        "YOU_BENCH": (132, 155, 116, 91), "YOU_PRIZES": (252, 158, 66, 68),
        "LOG_BOX": (225, 231, 93, 55), "YOU_PLATE": (2, 254, 72, 32),
        "END_BTN": (224, 133, 48, 22), "FORFEIT_BTN": (274, 133, 44, 22),
        "MENU_BTN": (224, 133, 94, 22),
    }
    return SimpleNamespace(**{k: pygame.Rect(x + dx, y, w, h)
                              for k, (x, y, w, h) in specs.items()},
                           CANVAS=(width, 576), MID_X=(width - 640) // 2, TURN_Y=132,
                           HAND_X=76 + dx, HAND_W=144, HAND_Y=252,
                           HAND_CARD=(40, 56), LIFT_CARD=(50, 68), compact=True)


PORTRAIT_LAYOUTS = {1: _portrait_layout(768), 2: _portrait_layout(640)}


BOTTOM = pygame.Rect(4, 456, 632, 116)   # screen rect used by the menus' help box
SELECTION_REVIEW_RECT = pygame.Rect(190, 406, 260, 42)
SETUP_REVIEW_RECT = pygame.Rect(190, 14, 260, 42)
TOUCH_CONFIRM_RECT = pygame.Rect(336, 326, 228, 64)
TOUCH_CANCEL_RECT = pygame.Rect(76, 326, 228, 64)
MULLIGAN_RECT = pygame.Rect(190, 406, 260, 42)
LIST_CONFIRM_RECT = pygame.Rect(20, 356, 232, 42)
LIST_BACK_RECT = pygame.Rect(20, 404, 150, 42)
TURN_OPTIONS = ("Hand", "Attack", "Power", "Retreat", "Check", "End Turn")   # the submenus open_sub() knows
COIN_TOSS = 1.7           # seconds in the air
COIN_HOLD = 2.4           # the result stays up: HEADS/TAILS first, then what it does
COIN_SAY = 0.8            # how long HEADS!/TAILS! is up alone before the effect shows
# log lines that are routine (the board already shows them); every other one is an effect and gets a callout
QUIET_LOG = {"log.bench", "log.energy", "log.evolve", "log.drew", "log.drewCard", "log.draw", "log.coin",
             "log.turn", "log.end", "log.attack", "log.prizesSet", "log.prizeCard", "log.prize", "log.first",
             "log.mulligan", "log.mulliganDraw", "log.win", "log.ko", "log.promote", "log.retreat", "log.damage"}
CALLOUT_SECS = 1.5
DRAW_SECS = 0.75      # a drawn card's flight from the deck to the hand
ENERGY_SECS = 1.3     # attaching an Energy (user, 2026-12-16: it was too quick to see)
INTRO_MS = 2100            # the VS screen when a duel starts
OUTRO_MS = 520            # the fade out when it ends


def visible_vs_portrait(face):
    """Real art can be dark; blank, transparent and almost solid black are placeholders."""
    if face is None:
        return False
    sample = pygame.transform.scale(face, (16, 16))
    visible = [sample.get_at((x, y)) for y in range(16) for x in range(16)]
    return sum(c.a and max(c.r, c.g, c.b) >= 50 for c in visible) >= 12


def vs_sprite_pose(source):
    """Fit the original standing sprite with integer scaling and no distortion."""
    if source is None:
        return None
    if source.get_colorkey() is not None:
        source = source.convert_alpha()
    rect = source.get_bounding_rect(min_alpha=128)
    if not rect:
        return None
    im = source.subsurface(rect)
    zoom = max(1, 128 // max(im.get_size()))
    return pygame.transform.scale_by(im, zoom)


def bench_slot(side, i):
    return B.bench_slot_rect(YOU_BENCH if side == 0 else OPP_BENCH, i)


def stadium_slot(stadium):
    return YOU_STADIUM if stadium.owner == 0 else OPP_STADIUM


def discard_slot(side):
    return B.pile_rects(YOU_PILES if side == 0 else OPP_PILES)[1]


def mid_rect(r):
    """A board rect as a rect on the 640-wide middle surface the pop-ups draw on."""
    return B.R(r).move(-MID_X, 0)


def button(s, r, label, on, *, center_label=False, danger=False):
    r = pygame.Rect(r)
    edge = B.GOLD if on else B.PANEL_EDGE
    B.fill(s, r.inflate(-2, 0), edge)
    B.fill(s, r.inflate(0, -2), edge)
    fill = ((126, 53, 67) if on else (70, 39, 58)) if danger else ((56, 64, 128) if on else B.PANEL)
    B.fill(s, r.inflate(-2, -2), fill)
    if pixel_font.SIZE:
        B.label_fit(s,label,B.R(r).inflate(-12,-4),fonts=(B.FONT,U.F24,U.F16),color=B.WHITE)
    elif center_label:
        fit = next((f for f in (B.FONT, U.F24, U.F16) if f.size(label)[0] <= B.R(r).w - 12), U.F16)
        ink = fit.render(label, False, B.WHITE)
        bounds = ink.get_bounding_rect()
        cx, cy = B.R(r).center
        s.blit(ink, (cx - bounds.centerx, cy - bounds.centery))
    else:
        B.text(s, label, (r.centerx, r.y - 1), B.WHITE, center=True)


def card_help(c):
    if c is None:
        return ""
    if c.kind == "pokemon":
        stage = ["Basic", "Stage 1", "Stage 2"][c.stage]
        parts = ["%s %s Pokemon, HP %d." % (stage, c.type, c.hp)]
        if c.evolvesFrom:
            parts.append("Evolves from %s." % c.evolvesFrom)
        if c.power:
            parts.append("Pokemon Power %s: %s" % (c.power.name, c.power.text or ""))
        for a in c.attacks:
            parts.append("%s %s%s" % (a.name, a.damage or "", (" - " + a.text) if a.text else ""))
        parts.append("Weakness %s, Resistance %s, Retreat %d." % (c.weakness or "none", c.resistance or "none", c.retreat or 0))
        return T.clean(" ".join(parts))
    if c.kind == "energy":
        return T.clean(c.text or "%s: attach it to your Pokemon to pay for attacks." % c.name)
    return T.clean(c.text or c.name)


def mon_name(m):
    """The name shown for a Pokemon in play: a Pokemon-ex says so (the engine keeps the plain name,
    so it can still evolve)."""
    return m.name + ("-ex" if m.tool_count("pokemonEx") else "")


def mon_facts(m):
    """For the zoom views' panel, which already shows HP, Energy and conditions: weakness, resistance,
    retreat cost and attached Tools."""
    if m is None:
        return ""
    c = m.card
    parts = []
    parts.append("Weak to %s." % c.weakness if getattr(c, "weakness", None) else "No weakness.")
    if getattr(c, "resistance", None):
        parts.append("Resists %s." % c.resistance)
    rc = len(getattr(c, "retreat", None) or []) if isinstance(getattr(c, "retreat", None), (list, tuple)) \
        else (getattr(c, "retreat", 0) or 0)
    parts.append("Retreat: %s." % (rc if rc else "free"))
    if m.tools:
        parts.append("Holding " + ", ".join(t.card.name for t in m.tools) + ".")
    return T.clean(" ".join(parts))


def mon_help(m):
    if m is None:
        return ""
    parts = ["%s  HP %d/%d." % (mon_name(m), m.hp_left, m.max_hp)]
    if m.energy:
        parts.append("Energy: " + ", ".join(T.card_name(e) for e in m.energy) + ".")
    else:
        parts.append("No Energy.")
    st = [T.t("st." + s) for s in m.conditions()]
    if st:
        parts.append("Status: " + ", ".join(st) + ".")
    if m.tools:
        parts.append("Attached: " + ", ".join(t.card.name for t in m.tools) + ".")
    return T.clean(" ".join(parts))



# ---------------------------------------------------------------- duel backgrounds
# One picture per club or place (assets/duel backgrounds/<name>.png, 640x576); a name whose
# file is not there yet falls back to the city at night.
BG_DIR = os.path.join("assets", "duel backgrounds")
BG_DEFAULT = os.path.join(BG_DIR, "city skyline.jpg")


def background_name(opponent):
    import tcg_decks as TD
    if not opponent:
        return None
    if opponent in (TD.CHAMPION,) + tuple(TD.GRAND_MASTERS):
        return "pokemon_dome"
    if opponent == TD.CUP_CHAMPION:
        return "challenge_hall"
    if opponent.startswith("Imakooky?"):
        return "imakooky"
    if opponent in TD.FF_BASE or opponent == "Malinda":
        return "ff_base"
    club = TD.CLUB_OF.get(opponent)
    if club:
        return ("neo_" if club in TD.NEO_CLUBS else "") + club.lower() + "_club"
    return None


def duel_background(opponent):
    for name in (background_name(opponent), "default"):     # default: everyone without a place
        for ext in (".png", ".jpg"):
            path = os.path.join(BG_DIR, "%s%s" % (name, ext))
            if name and os.path.exists(path):
                return path
    return BG_DEFAULT


def plays(a, c):
    """Does action a play hand card c? Equivalent copies of the same printing can share one action, so a second
    Fire Energy or a second Potion counts as the same card (user, 2026-12-16: 'can't attach my Fire Energy')."""
    for x in (a.card, a.card2):
        if x is c or (x is not None and getattr(x, "id", None) == getattr(c, "id", 0) and x.name == c.name):
            return True
    return False

class HumanController:
    def __init__(self, screen):
        self.screen = screen

    async def choose_action(self, game, p, actions):
        return await self.screen.ask("turn", actions=actions)

    async def choose(self, game, p, prompt):
        return await self.screen.ask("prompt", prompt=prompt)

    async def setup_bench(self, game, p, basics):
        return await self.screen.ask("bench", basics=basics)

    async def call_coin(self, game):
        return await self.screen.ask("call")

    async def mulligan_bonus(self, game, p, maximum):
        return await self.screen.ask("mulligan-bonus", maximum=maximum)


class Context:
    def __init__(self, screen, phase_handler):
        self.picture = screen                                 # the 640x576 picture (the rest of the game)
        self.layout = None
        self.set_layout()

        self.phase_handler = phase_handler
        self.input = U.Input()
        self.bg_cache = {}
        self.reset()

    def set_layout(self):
        import display
        layout = PORTRAIT_LAYOUTS[2] if display.eff_mode() == 3 else WIDE_LAYOUT
        if layout is self.layout:
            return
        self.layout = layout
        self.canvas = pygame.Surface(layout.CANVAS).convert()
        self.screen = self.canvas
        self.mid = self.canvas.subsurface((layout.MID_X, 0, 640, 576))

    def bench_slot(self, side, i):
        r = self.layout.YOU_BENCH if side == 0 else self.layout.OPP_BENCH
        return B.bench_slot_rect(r, i)

    def stadium_slot(self, stadium):
        return self.layout.YOU_STADIUM if stadium.owner == 0 else self.layout.OPP_STADIUM

    def discard_slot(self, side):
        r = self.layout.YOU_PILES if side == 0 else self.layout.OPP_PILES
        return B.pile_rects(r)[1]

    def mid_rect(self, r):
        return B.R(r).move(-self.layout.MID_X, 0)

    def hand_center(self, side):
        if not self.layout.compact:
            return DA.HAND[side]
        x = self.layout.OPP_HAND.centerx if side else self.layout.HAND_X + self.layout.HAND_W // 2
        y = self.layout.OPP_HAND.centery if side else 280
        return B.P(x, y)

    def prize_center(self, side):
        if not self.layout.compact:
            return DA.PRIZES[side]
        return B.P(*(self.layout.YOU_PRIZES if side == 0 else self.layout.OPP_PRIZES).center)

    # ------------------------------------------------------------ lifecycle
    def reset(self):
        self.game = None
        self.achievement_battle = None
        self.task = None
        self.future = None
        self.mode = None
        self.req = {}
        self.menu = None
        self.stack = []      # submenus: (kind, menu, data)
        self.selection_review = None
        self.review_menu = None
        self.touch_confirmation = None
        self.review_index = 0
        self.log = []        # every log line
        self.ticker = []     # recent lines for the message box
        self.coin = None
        self.hits = []
        self.banner = None
        self.zoom = None
        self.hero = None
        self.callouts = []
        self.power_toasts = []
        self.power_revealed = set()
        self.power_pulses = {}
        self.opening_powers_announced = False
        self.glide = {}          # hand cards: where each one is drawn now, easing to where it belongs
        self.ptr = None          # the pointing hand, easing between targets
        self.fx = None
        self.support_fx = None
        self.support_caster = None
        self.mon_rects = {}
        self.anims = []   # board animations (duel_anims)
        self.tool_origin = None
        self.tool_notice = None
        self.turn_index = 0
        self.cursor = ("hand", 0)
        self.hint = ""          # what the pointing hand is over
        self.last_log = 0       # when the newest message came in
        self.result = None
        self.error = None
        self.notice = None       # a text box over the board (the ending's nonsense prize cards)
        self.prize_lines = []
        self.prizes_taken = 0
        self.glitch = False      # the ending's glitch duel: noises and flickers at random moments
        self.glitch_at = 0
        self.glitch_until = 0
        self.intro = None
        self.outro = None
        self.arriving = {}       # hand cards still flying in from the deck: hidden in the hand until they land
        self.next_draw_at = 0
        self.draw_sfx = []
        self.boosts = []
        self.result_t0 = 0

    def start(self):
        self.set_layout()
        d = self.phase_handler.duel
        T.NAMES[1] = d.get("opponent_name") or "Opponent"
        self.opp_name = T.NAMES[1]
        self.portrait = d.get("portrait")
        if self.portrait is None:      # every duellist shows a face next to the name (portraits.py)
            import portraits
            self.portrait = portraits.find(d.get("opponent_name"))
        import hero
        self.my_portrait = hero.portrait()      # the protagonist picked on New Game
        self.intro_sprite = None
        if not visible_vs_portrait(self.portrait):
            import portraits
            sprite = d.get("vs_sprite")
            if sprite is None:
                sprite = portraits.find_sprite(self.opp_name)
            self.intro_sprite = vs_sprite_pose(sprite)

        import tcg_decks
        club = tcg_decks.CLUB_OF.get(self.opp_name)
        self.opp_title = club.upper() if club else d.get("title", "")
        self.prize_lines = list(d.get("prize_lines") or [])
        self.talker = (None if self.prize_lines else
                       d.get("speech_profile") or duel_talk.who(d.get("opponent_name")))
        self.said = set()       # each moment once per duel (lost_mon/took_mon up to twice)
        self.speech = None
        self.prizes_taken = 0
        self.glitch = bool(d.get("glitch"))
        self.glitch_at = pygame.time.get_ticks() + 6000
        if self.opp_name in tcg_decks.BOSS_TITLE:
            self.opp_title = tcg_decks.BOSS_TITLE[self.opp_name]
        elif self.opp_name in tcg_decks.MASTERS:
            self.opp_title = "MASTER"
        if d.get("title"):
            self.opp_title = d["title"]       # the ending's "???", the teacher, the Rangers
        bg = d.get("background") or duel_background(self.opp_name)
        if bg not in self.bg_cache:
            img = pygame.image.load(bg).convert()
            if img.get_size() != (640, 576):
                img = pygame.transform.smoothscale(img, (640, 576))
            self.bg_cache[bg] = img
        self.background = self.bg_cache[bg]
        import tcg_decks as TD
        import difficulty as save_difficulty
        from tcg.ai_profiles import opponent_variant, personality
        from tcg.npc_difficulty_decks import select
        level = save_difficulty.current()
        raw = d["opponent_deck"]
        authored = TD.NPC_DECKS.get(self.opp_name)
        encounter = d.get("achievement_encounter")
        pd = getattr(self.phase_handler, "achievement_pd", None)
        ng_plus = bool(pd and pd.event_flags.get("ng_plus"))
        classroom_rival = (self.opp_name == "Rolando" and encounter == TD.RIVAL_CLASSROOM_ENCOUNTER
                           and raw == TD.RIVAL_CLASSROOM_DECK[1])
        story_deck = TD.story_deck_override(self.opp_name, level, raw, encounter)
        if story_deck is not None:
            candidate, replaced = story_deck, True
        else:
            candidate, replaced = select(self.opp_name, level, raw, authored)
        # Reflection is a literal deck copy (or a deck selected by the player).
        # It learns the same AI and opener, but its deck is part of the puzzle.
        # ProJerry already has an authored list for each encounter and tier.
        # Keep the opponent identity in NG+; its AI still uses NG+ behavior.
        if ng_plus and encounter != "reflection" and not (
                self.opp_name == "ProJerry" and (d.get("speech_profile") or "").startswith("projerry_")):
            from tcg.ng_plus_bosses import signature
            from tcg.ng_plus_decks import select as select_ng_plus
            role = d.get("speech_profile") or encounter
            bespoke = signature(self.opp_name, role, raw, level=level)
            if bespoke is None and self.opp_name in TD.MASTERS:
                from tcg.ng_plus_leaders import signature as leader_signature
                bespoke = leader_signature(self.opp_name, level)
            candidate = (bespoke if bespoke is not None else
                         select_ng_plus(self.opp_name, level, candidate, role, unlimited_mode=TD.unlimited()))
            from tcg.ng_plus_balance import club_curve
            candidate = club_curve(self.opp_name, level, candidate)
            if pd.event_flags.get("credits_done"):
                from tcg.ng_plus_postgame import apply as postgame_deck
                candidate = postgame_deck(self.opp_name, level, candidate, role, encounter)
            replaced = True
        player_deck, opponent_deck, difficulty = TD.duel_rules(d["player_deck"], candidate,
                                                               d.get("difficulty", "standard"))
        source = (TD.forbidden_sit_out(raw) if TD.unlimited() == 2 else raw) if replaced else opponent_deck
        style = "strategist" if classroom_rival else personality(self.opp_name, TD.CLUB_OF.get(self.opp_name), source)
        if not replaced and ((authored and raw == authored[1]) or (
                self.opp_name == "Rolando" and any(raw == dk for _, dk in TD.RIVAL_DECKS))):
            opponent_deck = opponent_variant(opponent_deck, level, style)
        ai = AIController(level, personality=style, veteran=difficulty == "hard", ng_plus=ng_plus)
        ai.on_think = self.ai_think
        hooks = {
            "on_log": self.on_log, "on_coin": self.on_coin, "on_hit": self.on_hit, "on_attack": self.on_attack,
            "on_trainer": self.on_trainer, "on_ko": self.on_ko, "on_prize": self.on_prize, "on_evolve": self.on_evolve,
            "on_attach": self.on_attach, "on_bench": self.on_bench, "on_turn": self.on_turn, "on_mulligan": self.on_mulligan,
            "on_game_over": self.on_game_over, "on_retreat": self.on_retreat,
            "on_retreat_pay": self.on_retreat_pay, "on_draw": self.on_draw,
            "on_tool_used": self.on_tool_used,
        }
        self.game = Game([player_deck, opponent_deck], [HumanController(self), ai], hooks)
        if ng_plus:
            self.game.opening_basic_min = {1: 2}
        # 6 Prize cards only against the big duellists (club leaders, Neo leaders, Grand Masters, Malinda...);
        # everyone else plays with 4, so ordinary duels are quicker
        import tcg_decks
        # (user, 2026-12-15): TCG Island duellists 3, Neo Continent and FF base duellists 4
        name = self.opp_name
        neo = any(name in m for m, _l in tcg_decks.NEO_CLUBS.values()) or name in getattr(tcg_decks, "FF_BASE", ())
        base_prizes = 6 if classroom_rival or name in tcg_decks.BOSSES or name.startswith("Malinda") else (4 if neo else 3)
        self.game.prize_count = save_difficulty.duel_prize_count(level, d.get("encounter_prizes", base_prizes))
        if pd is not None:
            import achievements
            self.achievement_battle=achievements.Battle(pd,self.game,self.opp_name,player_deck,opponent_deck,
                getattr(self.phase_handler,"achievement_place",""),d.get("achievement_encounter",""),
                selected_spec=d["player_deck"],
                copied_deck=encounter == "reflection" and raw == d["player_deck"])
            self.game.hooks["on_achievement"]=self.achievement_battle.event
        audio.sfx("shuffle")
        self.anims = []
        self.task = asyncio.get_event_loop().create_task(self.run_game())

    async def run_game(self):
        try:
            if SPEED > 0:
                self.intro = {"t0": pygame.time.get_ticks()}
                audio.sfx("title_start")
                await asyncio.sleep(INTRO_MS / 1000.0)
                self.intro = None
            await self.game.run()
        except asyncio.CancelledError:
            raise
        except Exception as e:  # keep the game alive; report the problem on screen
            import traceback
            traceback.print_exc()
            self.error = "%s: %s" % (type(e).__name__, e)
            self.result = "error"
            self.mode = "result"

    def finish(self):
        g = self.game
        won = bool(g and g.winner not in (None, "draw") and g.winner.idx == 0)
        if self.achievement_battle is not None:
            self.phase_handler.achievement_round=self.achievement_battle.finish()
        self.phase_handler.won_last_duel = won
        self.phase_handler.last_duel_result = "win" if won else ("draw" if g and g.winner == "draw" else "lose")
        if self.task and not self.task.done():
            self.task.cancel()
        self.reset()
        self.phase_handler.set_game_phase("overworld")

    # ------------------------------------------------------------ asking the player
    def ask(self, mode, **req):
        self.future = asyncio.get_event_loop().create_future()
        self.mode = mode
        self.req = req
        self.stack = []
        self.menu = None
        self.touch_confirmation = None
        self.selection_review = None
        self.review_menu = None
        if mode == "turn" and self.game is not None and getattr(self, "turn_seen", None) != self.game.turn:
            self.turn_seen = self.game.turn          # a new turn of mine: the hand starts on my cards
            me = self.game.players[0]
            self.cursor = ("hand", 0) if me.hand else ("mon", me.active.id) if me.active else ("end",)
        if mode == "prompt":
            self.open_prompt(req["prompt"])
        elif mode == "bench":
            self.bench_pick = {c.uid for c in req["basics"][:5]}
            self.menu = DZ.SetupPicker(list(req["basics"]), [c.uid for c in req["basics"]], bench=True,
                                       picked=[c.uid for c in req["basics"]][:5])
        elif mode == "call":
            self.menu = U.ListMenu([U.Entry("Heads", "heads"), U.Entry("Tails", "tails")], "", cancel=False)
            self.call_t0 = pygame.time.get_ticks()
        elif mode == "mulligan":
            entries = [U.Entry(T.clean(T.card_name(c)), card=c, help=card_help(c)) for c in req["cards"]]
            title = "Your opening hand" if req["side"] == 0 else "%s's revealed hand" % self.opp_name
            self.menu = U.ListMenu(entries, title, cancel=False, row_h=38)
        elif mode == "mulligan-bonus":
            n = req["maximum"]
            entries = [U.Entry("Draw %d card%s" % (i, "" if i == 1 else "s") if i else "Skip extra draw", i)
                       for i in range(n, -1, -1)]
            self.menu = U.ListMenu(entries, "Mulligan bonus", cancel=False)
        # Review the actual opening hand before either setup decision. This is
        # not an answer to the engine; the original picker remains suspended.
        import options
        if self.setup_review_available() and options.VALUES["review_opening_hand"]:
            self.open_selection_review("hand")
        return self.future

    def answer(self, value, *, item_confirmed=False):
        # Funnel ALL player action paths (touch, card view, board targeting
        # and controller) through one gate, before the engine receives it.
        import options
        if (not item_confirmed and options.VALUES["confirm_item_use"]
                and self.mode == "turn" and self.future is not None
                and getattr(value, "kind", None) == "trainer"):
            future = self.future
            card = getattr(value, "card", None)
            title = "Use %s?" % T.clean(T.card_name(card)) if card else "Use this Trainer?"
            def commit():
                if self.future is future and self.mode == "turn":
                    self.answer(value, item_confirmed=True)
            self.confirm_touch(title, commit)
            return
        f = self.future
        self.future = None
        self.aim = None
        self.touch_confirmation = None
        self.mode = None
        self.menu = None
        self.stack = []
        self.selection_review = None
        self.review_menu = None
        if f and not f.done():
            f.set_result(value)

    # ------------------------------------------------------------ engine hooks
    def on_log(self, key, params, kind, pl):
        snd = {"log.status": "status", "log.heal": "heal",
               "log.cured": "heal"}.get(key)
        if snd and SPEED > 0:
            audio.sfx(snd)
        s = T.t(key, params)
        if not s or key.startswith("rule."):
            return
        self.log.append((s, kind))
        self.last_log = pygame.time.get_ticks()
        self.ticker.append(s)
        self.ticker = self.ticker[-6:]
        if key not in QUIET_LOG and SPEED > 0:
            self.callouts.append({"text": T.clean(s), "t0": None})

    def on_draw(self, p, cards):
        """Queue each actual deck draw, even when an effect also spends or resets the hand."""
        if SPEED <= 0 or self.game.phase == "setup":
            return
        side = p.idx
        deck = B.pile_rects(self.layout.YOU_PILES if side == 0 else self.layout.OPP_PILES)[0]
        now = pygame.time.get_ticks()
        duration = max(1, math.ceil(DRAW_SECS * 1000 * SPEED))
        start = max(now, self.next_draw_at)
        for c in cards:
            self.anim("fly", DRAW_SECS, card=c if side == 0 else None, flip=side == 0,
                      start=B.P(*deck.center), end=self.hand_center(side),
                      size=(66, 92) if side == 0 else (28, 40), lift=70, land=side == 0)
            self.anims[-1]["t0"] = start
            if side == 0:
                self.arriving[id(c)] = start + duration
            self.draw_sfx.append(start)
            start += duration
        self.next_draw_at = start

    def play_draw_sounds(self):
        now = pygame.time.get_ticks()
        if self.draw_sfx and self.draw_sfx[0] <= now:
            audio.sfx("draw")
            self.draw_sfx = [t for t in self.draw_sfx if t > now]

    def boost(self, m, text, col):
        """A power-up on a Pokemon: a ring bursts out of it and the words rise (PlusPower, Defender)."""
        if SPEED > 0:
            self.boosts.append({"mon": m.id, "t0": pygame.time.get_ticks(), "text": text, "col": col})

    async def ai_think(self, ms):
        await wait(ms / 1000)

    async def on_coin(self, heads, why, params, h_out, t_out):
        """A real toss: what the coin decides and what each side does, then the coin goes up
        spinning, lands, bounces, and the result stays up long enough to read."""
        await self.flush_callouts()
        out = h_out if heads else t_out
        title = T.clean(T.t("coin.why." + why, params or {})) if why else "Flip a coin!"
        if why not in ("first", "sand"):
            title = "Flip a coin!"            # just that (user, 2026-12-16); what it does is on the plates
        detail = ""
        mon = getattr(self.game, "attacking", None) if self.game else None
        if why in ("attack", "multi", "untilTails") and mon is not None:
            atk = next((x for x in self.game.attacks_of(mon) if x.name == (params or {}).get("atk")), None)
        self.coin = {"t0": pygame.time.get_ticks(), "heads": heads, "title": title, "detail": detail,
                     "h": T.clean(T.label(h_out)) if h_out else "", "t": T.clean(T.label(t_out)) if t_out else "",
                     "label": T.clean(T.label(out)) if out else "", "landed": False}
        audio.sfx("coin")
        if SPEED <= 0:                                  # tests: no waiting
            self.coin = None
            return
        coin = self.coin

        async def wait(secs, key):
            # A or a tap hurries the coin along (user, 2026-12-16): the first lands it, the next moves on
            end = pygame.time.get_ticks() + secs * 1000
            while pygame.time.get_ticks() < end and not coin.get(key):
                await asyncio.sleep(0.02)

        await wait(COIN_TOSS + 0.05, "skip_toss")
        coin["t0"] = min(coin["t0"], pygame.time.get_ticks() - int(COIN_TOSS * 1000) - 50)   # drawn landed
        coin["landed_at"] = pygame.time.get_ticks()
        audio.sfx("heads" if heads else "tails")
        await wait(max(1.6, (COIN_SAY + COIN_HOLD) * max(SPEED, 0.5)), "skip_hold")   # HEADS/TAILS, then the effect
        self.coin = None

    async def on_hit(self, frm, to, n, notes):
        if frm is not None and frm.id == self.support_caster and n == 0 and "miss" in notes:
            to = frm  # A failed self-targeted move doesn't flash the enemy's card.
        if frm is not None and n > 0 and frm.tool_count("plusPower"):
            self.show_tool_notice("PlusPower", "+%d damage" % (10 * frm.tool_count("plusPower")))
        self.hits.append({"mon": to.id, "n": n, "t0": pygame.time.get_ticks(), "notes": notes})
        if n:
            audio.sfx("damage_big" if n >= 60 else "damage")
        await wait(0.55)

    async def on_attack(self, p, a, d, atk):
        await self.flush_callouts()
        title = T.clean("%s used %s!" % (mon_name(a), atk.name))      # (user, 2026-12-16: less text)
        support = AFX.support_kind(atk)
        self.support_caster = a.id if support else None
        if SPEED <= 0:
            await self.show_banner(title, 0)
            return
        if support:
            duration = 0.82
            self.support_fx = {"mon": a.id, "kind": support, "t0": pygame.time.get_ticks(),
                               "dur": max(1, duration * 1000 * SPEED)}
            audio.sfx("select")
            try:
                await self.show_banner(title, duration)
            finally:
                self.support_fx = None
            return
        mine = p.idx == 0
        # TCG Legacy's hero cut-in: the attacker's card fills the screen in front of its energy circle
        self.hero = DZ.Hero(a.card, a.card.type, self.mid_rect(self.layout.YOU_ACTIVE if mine else self.layout.OPP_ACTIVE), title, "")
        audio.sfx("select")
        await wait(self.hero.duration / 1000.0)
        self.hero = None
        fx = AFX.AttackFX.for_attack(a.card.type, atk.name, self.layout.YOU_ACTIVE if mine else self.layout.OPP_ACTIVE,
                                     self.layout.OPP_ACTIVE if mine else self.layout.YOU_ACTIVE, upward=mine)
        self.fx = {"fx": fx, "t0": pygame.time.get_ticks(), "attacker": p.idx}
        audio.sfx("attack")
        # the impact sound lands on the animation's hit frame
        to_hit = (AFX.HIT - AFX.START) * AFX.TICK_MS / 1000
        await wait(to_hit)
        audio.sfx("hit_" + fx.kind.replace("colorless_", ""))
        await wait(AFX.DURATION - to_hit)
        self.fx = None

    def anim(self, kind, secs, **data):
        """Start a board animation (duel_anims) that lasts `secs` at the current duel speed."""
        if SPEED > 0:
            self.anims.append(dict(kind=kind, t0=pygame.time.get_ticks(), dur=max(1.0, secs * 1000 * SPEED), **data))

    async def on_trainer(self, p, card):
        await self.flush_callouts()
        audio.sfx("trainer")
        self.tool_origin = None
        if p.idx == 0 and DA.is_equipment(card) and card in p.hand:
            hand = self.glide.get(id(card))
            rect = (pygame.Rect(*(round(v) for v in hand)) if hand
                    else self.hand_rect(p.hand.index(card), len(p.hand)))
            self.tool_origin = (card, B.R(rect).center)
            return  # the successful attachment supplies its own card animation
        if p.idx == 1:
            self.zoom = {"card": card, "label": T.clean("%s played %s" % (self.opp_name, card.name)),
                         "t0": pygame.time.get_ticks()}
            await wait(1.4)
            self.zoom = None
        else:
            self.anim("trainer", 0.9, card=card, side=0)
            await wait(0.9)

    async def on_ko(self, p, m):
        await self.flush_callouts()
        audio.sfx("ko")
        r = self.mon_rects.get(m.id)
        if r is not None:
            self.anim("ko", 0.95, rect=r)
        await wait(0.95)
        await self.talk("lost_mon" if p.idx == 1 else "took_mon")

    async def talk(self, moment):
        """An important opponent says something (a speech bubble by their name plate)."""
        if not self.talker or SPEED <= 0:
            return
        n = sum(1 for k in self.said if k[0] == moment)
        if n >= (2 if moment in ("lost_mon", "took_mon") else 1):
            return
        text = duel_talk.line(self.talker, moment, occurrence=n)
        if not text:
            return
        self.said.add((moment, n))
        self.speech = {"text": text, "t0": pygame.time.get_ticks()}
        audio.sfx("trainer")
        await asyncio.sleep(max(1.6, 0.045 * len(text) + 1.0))
        self.speech = None

    def speech_panel(self, text):
        """A crisp, portrait-led dialogue box, composed once per spoken line."""
        import ui
        name = ui.render_dialogue_line(T.clean(self.opp_name), ui.white)
        face = B.native_portrait(self.portrait)
        pad, portrait_size, gap = 12, 96, 14
        tx = pad + (portrait_size + gap if face is not None else 0)
        max_w = self.mid.get_width() - 32
        lines = U.wrap(text, ui.font, min(450, max_w - tx - pad))
        ink = [ui.render_dialogue_line(t) for t in lines]
        line_h = ui.font_height
        header_h = ui.font.get_height()
        ty = pad + header_h + 4
        body_h = line_h * max(len(ink) - 1, 0) + ui.font.get_height()
        w = max(312, tx + max(name.get_width() + 16, *(t.get_width() for t in ink)) + pad)
        h = max(portrait_size + 2 * pad if face is not None else 0, ty + body_h + pad)
        w, h = (w + 1) & ~1, (h + 1) & ~1
        surf = pygame.Surface((w + 6, h + 6), pygame.SRCALPHA)
        pygame.draw.rect(surf, (12, 18, 44, 176), (6, 6, w, h))
        B.game_box(surf, (0, 0, w // 2, h // 2))
        pygame.draw.rect(surf, (30, 30, 225), (tx, pad, w - tx - pad, header_h))
        surf.blit(name, (tx + 8, pad))
        if face is not None:
            fy = (h - portrait_size) // 2
            pygame.draw.rect(surf, (29, 46, 106), (pad - 2, fy - 2, portrait_size + 4, portrait_size + 4))
            surf.blit(pygame.transform.scale(face, (portrait_size, portrait_size)), (pad, fy))
        for i, line in enumerate(ink):
            surf.blit(line, (tx, ty + i * line_h))
        return surf

    def draw_speech(self, now):
        sp = self.speech
        panel = sp.get("panel")
        if panel is None:
            panel = sp["panel"] = self.speech_panel(sp["text"])
        # Translate instead of scaling: the text and portrait stay pixel-sharp.
        progress = min(1.0, max(0.0, (now - sp["t0"]) / 160.0))
        dy = int(10 * (1.0 - progress) ** 2)
        self.mid.blit(panel, ((self.mid.get_width() - panel.get_width()) // 2, 10 - dy))

    async def on_prize(self, p, card):
        audio.sfx("prize")
        mine = p.idx == 0
        # My card was shown during selection. Opponent's card is public only if
        # Here Comes Team Rocket! revealed both sets of Prize cards.
        public = self.game is not None and self.game.prizes_face_up
        self.anim("fly", 0.6, card=card if mine or public else None, flip=False, start=self.prize_center(p.idx), end=self.hand_center(p.idx),
                  size=(56, 78) if mine else (28, 40), lift=50)
        await wait(0.6)
        if mine and self.prize_lines:
            self.prizes_taken += 1
            if self.prizes_taken <= len(self.prize_lines):
                await self.show_notice(self.prize_lines[self.prizes_taken - 1])

    async def show_notice(self, text):
        """A text box over the board until A (or a few seconds); the card it names does nothing."""
        audio.sfx("trainer")
        self.notice = {"text": text, "t0": pygame.time.get_ticks(), "done": False}
        t = 0.0
        while not self.notice["done"] and t < 6.0:
            await asyncio.sleep(0.05)
            t += 0.05
        self.notice = None

    def announce_power(self, p, card):
        notice = DZ.power_notice(card)
        if SPEED > 0 and p.idx == 0 and notice and card.uid not in self.power_revealed:
            name, how = notice
            self.power_revealed.add(card.uid)
            self.power_pulses[card.uid] = pygame.time.get_ticks()
            self.power_toasts.append([T.clean(card.name), name, how, None])
            audio.sfx("select")

    async def on_evolve(self, p, m, card):
        audio.sfx("evolve")
        if p.idx == 1:
            self.zoom = {"card": card, "label": T.clean("%s evolved into %s" % (m.name, card.name)),
                         "t0": pygame.time.get_ticks()}
            await wait(1.1)
            self.zoom = None
        r = self.mon_rects.get(m.id)
        if r is not None:
            self.anim("evolve", 1.0, rect=r, card=card)
            await wait(1.0)
        # The evolved card's badge updates with the board. Do not stack a
        # second sound, glow and toast over the evolution as if a power fired.

    def show_tool_notice(self, name, detail):
        # Use the board's existing message panel rather than floating over cards.
        self.tool_notice = (name, detail, pygame.time.get_ticks())

    def tool_notice_lines(self, now):
        if self.tool_notice is None:
            return ()
        name, detail, started = self.tool_notice
        if now - started >= 1650:
            return ()
        width = self.layout.LOG_BOX.w - 8
        return [*B.wrap_mid(name, width), *B.wrap_mid(detail, width)]

    async def on_attach(self, p, m, card):
        if DA.is_equipment(card):
            if card.tkind == "plusPower":
                self.show_tool_notice("PlusPower", "+10 damage")
            elif card.tkind == "defender":
                self.show_tool_notice("Defender", "-20 damage taken")
            rect = self.mon_rects.get(m.id)
            if rect is not None and SPEED > 0:
                start = self.hand_center(p.idx)
                if self.tool_origin and self.tool_origin[0] is card:
                    start = self.tool_origin[1]
                    self.tool_origin = None
                slot = DA.tool_slot(rect, min(len(m.tools), 3))
                self.anim("tool_equip", .72, start=start, slot=slot, card=card)
                audio.sfx("place")
                await wait(.72)
            return
        if getattr(card, "kind", None) != "energy":
            return
        audio.sfx("energy")
        r = self.mon_rects.get(m.id)
        if r is not None:
            self.anim("energy", ENERGY_SECS, start=self.hand_center(p.idx), end=r.center, rect=r,
                      typ=getattr(card, "energyType", None) or "Colorless")
        await wait(ENERGY_SECS)

    async def on_tool_used(self, p, m, card, amount):
        rect = self.mon_rects.get(m.id)
        if rect is not None and SPEED > 0:
            index = next((i for i, t in enumerate(m.tools) if t.card is card), 0)
            self.anim("tool_used", .65, card=card, slot=DA.tool_slot(rect, min(index, 3)),
                      rect=rect, amount=amount)
            audio.sfx("heal")
            await wait(.65)

    async def on_bench(self, p, card):
        audio.sfx("place")
        if p.idx == 1:
            self.zoom = {"card": card, "label": T.clean("%s put %s on the Bench" % (self.opp_name, card.name)),
                         "t0": pygame.time.get_ticks()}
            await wait(0.9)
            self.zoom = None
        self.anim("fly", 0.4, card=card, start=self.hand_center(p.idx), end=B.R(self.bench_slot(p.idx, min(len(p.bench), 4))).center, size=(80, 100),
                  lift=30, ease=True)
        await wait(0.4)
        self.announce_power(p, card)

    async def on_retreat_pay(self, p, mon, cards):
        if SPEED <= 0:
            return
        rect = self.mon_rects.get(mon.id)
        if rect is None:
            rect = B.R(self.layout.YOU_ACTIVE if p.idx == 0 else self.layout.OPP_ACTIVE)
        start, end = rect.center, B.R(self.discard_slot(p.idx)).center
        first = pygame.time.get_ticks()
        for i, card in enumerate(cards):
            self.anim("retreat_pay", 0.58, card=card, start=start, end=end, lift=55, size=(57, 78),
                      typ=card.energyType)
            self.anims[-1]["t0"] = first + round(i * 130 * SPEED)
        audio.sfx("energy")
        await self.show_banner("Paying Retreat Cost", 0.60 + 0.13 * (len(cards) - 1))

    async def on_retreat(self, p):
        audio.sfx("retreat")
        mine = p.idx == 0
        self.anim("retreat", 0.45, side=p.idx, rect=B.R(self.layout.YOU_ACTIVE if mine else self.layout.OPP_ACTIVE), **{"from": 58 if mine else -58})
        await wait(0.45)

    async def on_turn(self, p):
        g = self.game
        await self.flush_callouts()     # finish any previous effect before speech or the next turn banner
        if self.talker and g:
            me, op = g.players
            if ("start", 0) not in self.said:
                await self.talk("start")
            elif len(op.prizes) == 1 and ("near_win", 0) not in self.said:
                await self.talk("near_win")
            elif len(me.prizes) == 1 and ("near_loss", 0) not in self.said:
                await self.talk("near_loss")
        audio.sfx("turn" if p.idx == 0 else "opp_turn")
        await self.show_banner("Your turn!" if p.idx == 0 else "%s's turn" % self.opp_name, 0.8)
        if g is not None and p.idx == 0 and not self.opening_powers_announced:
            self.opening_powers_announced = True
            for mon in g.all_mons(p):
                self.announce_power(p, mon.card)

    async def on_mulligan(self, p):
        # Only failed hands are revealed, never a legal opening or later hand.
        await self.ask("mulligan", cards=list(p.hand), side=p.idx)
        if SPEED > 0:
            audio.sfx("draw")

    async def on_game_over(self, game):
        if self.achievement_battle is not None:
            self.phase_handler.achievement_round=self.achievement_battle.finish()
        self.result = "draw" if game.winner == "draw" else ("win" if game.winner.idx == 0 else "lose")
        self.mode = "result"
        self.result_t0 = pygame.time.get_ticks()
        if SPEED > 0:
            audio.sfx("title_logo" if self.result == "win" else "ko")

    async def flush_callouts(self):
        """Let the effects already on screen finish before the next thing happens."""
        while self.callouts and SPEED > 0:
            await asyncio.sleep(0.05)

    async def show_banner(self, s, dur, sub=""):
        self.banner = {"text": s, "t0": pygame.time.get_ticks(), "dur": dur, "sub": sub}
        await wait(dur)
        self.banner = None

    # ------------------------------------------------------------ menus
    def open_prompt(self, prompt):
        params = prompt.params or {}
        if getattr(prompt, "kind", None) == "prize" and self.game:
            me = self.game.players[0]
            ids = [o.id for o in prompt.options]
            cards = [me.prizes[min(int(i), len(me.prizes) - 1)] for i in ids]
            self.menu = DZ.PrizePicker(cards, ids, face_up=self.game.prizes_face_up)
            return
        if getattr(prompt, "kind", None) == "setup-active" and prompt.options:
            self.menu = DZ.SetupPicker([o.card for o in prompt.options], [o.id for o in prompt.options])
            return
        title = T.t(prompt.text, params) if prompt.text else ""
        entries = []
        for o in prompt.options:
            if o.mon is not None:
                m = o.mon
                if prompt.title == "prompt.promote.title":
                    entries.append(U.Entry(T.clean(mon_name(m)), o.id, card=m.card, mon=m))
                else:
                    side = "Your" if self.game.owner_of(m) is self.game.players[0] else "Opp."
                    entries.append(U.Entry(T.clean("%s %s" % (side, mon_name(m))), o.id, card=m.card, mon=m,
                                           right="%d HP" % m.hp_left, help=mon_help(m)))
            elif o.card is not None:
                right = ("%d Energy" % o.units) if prompt.kind == "retreatEnergy" else ""
                entries.append(U.Entry(T.clean(T.card_name(o.card)), o.id, card=o.card,
                                       help=card_help(o.card), right=right))
            elif o.back:
                entries.append(U.Entry("Prize card %d" % (int(o.id) + 1), o.id, help="Take one of your face-down Prize cards."))
            elif o.label:
                entries.append(U.Entry(T.label(o.label), o.id))
            else:
                entries.append(U.Entry(str(o.id), o.id))
        self.menu = U.ListMenu(entries, title, cancel=prompt.kind == "retreatEnergy")

    # ------------------------------------------------------------ read-only decision review
    def setup_review_available(self):
        return (self.game is not None and self.game.phase == "setup"
                and (self.mode == "bench" or (self.mode == "prompt"
                     and getattr(self.req.get("prompt"), "kind", None) == "setup-active"))
                and not self.stack)

    def selection_review_kind(self):
        """Review shows only the player's hand or public cards on the board."""
        if self.setup_review_available():
            return "hand"
        if self.game is None or self.game.phase in ("setup", "over"):
            return None
        if self.stack:
            # Only selection menus, not read-only card views or forfeit dialogs.
            kind, menu, _ = self.top()
            if kind in ("pick_act", "hand", "attack", "monact") and not getattr(menu, "zoomview", False):
                return "board"
            if isinstance(menu, DZ.AttackPicker):
                return "board"
            return None
        if self.mode == "prompt" and self.menu is not None:
            kind = getattr(self.req.get("prompt"), "kind", None)
            if kind != "prize":
                return "board"
        return None

    def selection_review_rect(self):
        if self.stack and isinstance(self.top()[1], DZ.AttackPicker):
            return pygame.Rect(14, 8, 230, 42)  # clear of the tilted card and action rows
        if self.selection_review_kind() == "hand" or (getattr(self.menu, "zoomview", False) and not self.stack):
            return SETUP_REVIEW_RECT
        return SELECTION_REVIEW_RECT

    def review_button(self, rect, text):
        button(self.mid, pygame.Rect(*(v // B.Z for v in rect)), text, True, center_label=True)

    def open_selection_review(self, kind):
        self.selection_review = kind
        self.review_index = 0
        if kind == "hand":
            hand = self.game.players[0].hand
            # Every actual instance is listed, including duplicate printings,
            # Trainers, Energy and evolutions; do not use prompt.options here.
            entries = [U.Entry(T.clean(T.card_name(c)), card=c, help=card_help(c)) for c in hand]
            if self.mode == "bench":
                for entry in entries:
                    if any(c is entry.card for c in self.req["basics"]):
                        entry.check = entry.card.uid in self.menu.picked
                entries.append(U.Entry("Confirm Bench", "done", help="Start the duel with the selected Basic Pokemon. A or tap again toggles a Basic."))
            self.review_menu = U.ListMenu(entries or [U.Entry("(empty)", enabled=False)],
                                         ("Choose Bench from hand" if self.mode == "bench" else "Choose Active from hand"), row_h=38, cancel=False)
        else:
            self.review_menu = None
            if self.menu and not getattr(self.menu, "zoomview", False):
                m = getattr(self.menu.current, "mon", None)
                self.review_index = next((i for i, row in enumerate(self.board_cards()) if row[1] is m and m is not None), 0)

    def close_selection_review(self):
        self.selection_review = None
        self.review_menu = None
        audio.sfx("back")

    def opening_review_active_card(self):
        """Return the exact eligible Basic highlighted in the real opening hand."""
        if (self.selection_review != "hand" or not self.setup_review_available()
                or self.mode != "prompt" or getattr(self.req.get("prompt"), "kind", None) != "setup-active"
                or self.review_menu is None):
            return None
        current = self.review_menu.current
        card = current.card if current else None
        if card is not None and is_basic(card) and any(c is card for c in self.game.players[0].hand):
            return card
        return None

    def confirm_opening_review(self):
        card = self.opening_review_active_card()
        if card is None:
            return False
        # Engine setup validates the selected UID against its actual Basic
        # cards, including different printings and duplicate copies.
        audio.sfx("select")
        self.answer(str(card.uid))
        return True

    def toggle_opening_bench(self):
        entry = self.review_menu.current
        if entry and entry.value == "done":
            self.answer([c.uid for c in self.req["basics"] if c.uid in self.menu.picked][:5])
            return
        if not entry or not any(c is entry.card for c in self.req["basics"]):
            audio.sfx("error")
            return
        uid = entry.card.uid
        picked = self.menu.picked
        if uid in picked:
            picked.remove(uid)
        elif len(picked) < 5:
            picked.add(uid)
        else:
            audio.sfx("error")
            return
        self.bench_pick = set(picked)
        entry.check = uid in picked
        audio.sfx("move")

    def selection_review_input(self, presses, taps, board_taps):
        if self.selection_review == "hand":
            active = self.mode == "prompt" and getattr(self.req.get("prompt"), "kind", None) == "setup-active"
            # B or START still return to the separate picker without placing a card.
            if any(b in ("cancel", "start") for b in presses):
                self.close_selection_review()
                return
            if any(SELECTION_REVIEW_RECT.collidepoint(p) for p in taps):
                if self.mode == "bench":
                    self.answer([c.uid for c in self.req["basics"] if c.uid in self.menu.picked][:5])
                elif not self.confirm_opening_review():
                    self.close_selection_review()
                return
            if "affirm" in presses:
                if active:
                    if not self.confirm_opening_review():
                        audio.sfx("error")
                else:
                    self.toggle_opening_bench()
                return
            # Touch a row to inspect it. Tapping the highlighted row is
            # deliberate selection; the explicit Choose Active button above
            # also commits directly, never returning to the old picker.
            r = self.review_menu.handle(presses, taps)
            if r and r[0] == "select":
                if active:
                    if not self.confirm_opening_review():
                        audio.sfx("error")
                elif self.mode == "bench":
                    self.toggle_opening_bench()
            return
        if any(b in ("affirm", "cancel", "start") for b in presses) or any(B.R(self.layout.LOG_BOX).collidepoint(p) for p in board_taps):
            self.close_selection_review()
            return
        cards = self.board_cards()
        if cards:
            for b in presses:
                if b in ("left", "up", "right", "down"):
                    self.review_index = (self.review_index + (-1 if b in ("left", "up") else 1)) % len(cards)
                    audio.sfx("move")
            for pos in board_taps:
                for i, row in enumerate(cards):
                    if B.R(row[3]).collidepoint(pos):
                        self.review_index = i
                        audio.sfx("move")
                        break

    def draw_selection_review(self):
        if self.selection_review == "hand":
            U.dim(self.mid, 120)
            menu = self.review_menu
            cur = menu.current
            if cur and cur.card:
                U.gbc_card(self.mid, cur.card, (20, 24))
            menu.draw(self.mid, pygame.Rect(276, 12, 356, 388), style="gbc")
            if self.mode == "bench":
                label = "Confirm Bench (%d)" % len(self.menu.picked)
            elif self.opening_review_active_card():
                label = "Choose Active"
            else:
                label = "Back to choices"
            self.review_button(SELECTION_REVIEW_RECT, label)
            U.gbc_help(self.mid, cur.help if cur and cur.help else "Review each card before choosing.", BOTTOM)
        else:
            cards = self.board_cards()
            if cards:
                _, _, _, rect = cards[self.review_index % len(cards)]
                select_glow(self.canvas, B.R(rect), pygame.time.get_ticks())
            # Existing board log area is the explicit return control. No game
            # actions or hidden data are made accessible by inspecting the board.
            button(self.canvas, self.layout.LOG_BOX, "Back to choice", True, center_label=True)

    def open_bench(self):
        entries = []
        for c in self.req["basics"]:
            e = U.Entry(T.clean(c.name), c.uid, card=c, help=card_help(c))
            e.check = c.uid in self.bench_pick   # drawn as a tick box (the pixel font has no brackets)
            entries.append(e)
        entries.append(U.Entry("Done", "done", help="Start the duel with these Pokemon on your Bench."))
        idx = self.menu.index if self.menu else len(entries) - 1
        self.menu = U.ListMenu(entries, "Choose the Basic Pokemon to put on your Bench (up to 5).", cancel=False, index=idx)

    @staticmethod
    def is_manual_power(action):
        m = action.target
        return (action.kind == "power" and m is not None
                and action.pkind != "xt.drop" and action.pkind == m.card.powerKind
                and bool(DZ.power_notice(m.card)))

    def available_powers(self, mon=None):
        if self.mode != "turn":
            return ()
        return tuple(a for a in self.req.get("actions", ()) if a.kind == "power"
                     and (mon is None or a.target is mon) and self.is_manual_power(a))

    def power_entry(self, act):
        m = act.target
        return U.Entry(T.label(act.label), act, card=m.card, mon=m,
                       help=T.clean(m.card.power.text or "Pokemon Power."))

    def open_power_list(self):
        actions = self.available_powers()
        self.push("pick_act", U.ListMenu(
            [self.power_entry(a) for a in actions]
            or [U.Entry("No powers available", enabled=False,
                        help="Automatic powers work on their own. Manual powers appear only when they can be used.")],
            "Available Pokemon Powers"))

    def turn_options(self):
        acts = self.req.get("actions", [])
        kinds = {a.kind for a in acts}
        ok = {"Hand": True, "Attack": self.game.players[0].active is not None, "Power": bool(kinds & {"power", "stadium"}),
              "Retreat": "retreat" in kinds, "Check": True, "End Turn": True}
        return [(n, ok[n]) for n in TURN_OPTIONS]

    def open_sub(self, which):
        g, me = self.game, self.game.players[0]
        acts = self.req.get("actions", [])
        if which == "Hand":
            entries = []
            for c in me.hand:
                playable = any(plays(a, c) for a in acts)
                entries.append(U.Entry(T.clean(T.card_name(c)), ("card", c), card=c, help=card_help(c),
                                       color=None if playable else U.GREY))
            if not entries:
                entries = [U.Entry("(no cards)", None, enabled=False)]
            self.push("hand", U.ListMenu(entries, "Hand (%d cards)" % len(me.hand)))
        elif which == "Attack":
            a = me.active
            entries = []
            atk_acts = {x.index: x for x in acts if x.kind == "attack"}
            for i, atk in enumerate(g.attacks_of(a)):
                act = atk_acts.get(i)
                dmg = atk.damage or "-"
                if act and g.opp(me).active:
                    lo, hi = g.attack_preview(me, i)
                    dmg = str(lo) if lo == hi else "%d-%d" % (lo, hi)
                why = ""
                if not act:
                    why = " (Not enough Energy.)" if not can_pay(a.pay_types, atk.cost) else " (Can't use it now.)"
                    if g.turn == 1:
                        why = " (No attacks on the first turn of the duel.)"
                entries.append(U.Entry(T.clean(atk.name), act, enabled=bool(act), icons=atk.cost, right=T.clean(dmg), card=a.card,
                                       help=T.clean((atk.text or "No extra effect.") + why)))
            self.push("attack", U.ListMenu(entries, "%s's attacks" % T.clean(mon_name(a))))
        elif which == "Retreat":
            ra = [x for x in acts if x.kind == "retreat"]
            cost = ra[0].cost if ra else 0
            entries = [U.Entry(T.clean(mon_name(x.target)), x, card=x.target.card, mon=x.target, right="%d HP" % x.target.hp_left,
                               help=mon_help(x.target)) for x in ra]
            self.push("pick_act", U.ListMenu(entries, "Retreat costs %d Energy. Switch with which Pokemon?" % cost))
        elif which == "Power":
            pa = [x for x in acts if x.kind in ("power", "stadium")]
            entries = [U.Entry(T.label(x.label), x,
                               card=x.stadium_card if x.kind == "stadium" else x.target.card if x.target else None,
                               mon=x.target if x.kind == "power" else None,
                               help=card_help(x.stadium_card if x.kind == "stadium" else x.target.card)
                               if x.kind == "stadium" or x.target else "") for x in pa]
            self.push("pick_act", U.ListMenu(entries, "Pokemon Powers and Stadium"))
        elif which == "Check":
            self.push("check", U.ListMenu(self.check_entries(), "Check the duel", wrap=False))

    def check_entries(self):
        g = self.game
        me, op = g.players
        e = []
        for side, p in (("Opp.", op), ("Your", me)):
            for i, m in enumerate(g.all_mons(p)):
                slot = "Active" if m is p.active else "Bench %d" % i
                e.append(U.Entry(T.clean("%s %s: %s" % (side, slot, mon_name(m))), ("mon", m), card=m.card, mon=m,
                                 right="%d HP" % m.hp_left, help=mon_help(m)))
            if g.prizes_face_up:
                for i, c in enumerate(p.prizes):
                    e.append(U.Entry(T.clean("%s Prize %d: %s" % (side, i + 1, T.card_name(c))),
                                     ("card", c), card=c, help=card_help(c)))
        e.append(U.Entry("Your discard pile (%d)" % len(me.discard), ("pile", me.discard, "Your discard pile")))
        e.append(U.Entry("%s's discard pile (%d)" % (self.opp_name, len(op.discard)), ("pile", op.discard, "%s's discard pile" % self.opp_name)))
        if g.stadium:
            e.append(U.Entry(T.clean("Stadium: " + g.stadium.card.name), ("card", g.stadium.card), card=g.stadium.card,
                             help=card_help(g.stadium.card)))
        e.append(U.Entry("Duel log", ("log",)))
        if self.mode == "turn":
            e.append(U.Entry("Forfeit duel", ("resign",), help="Give up the duel and lose coins."))
        return e

    def forfeit_cost(self):
        pd = getattr(self.phase_handler, "achievement_pd", None)
        coins = max(0, int(pd.coins)) if pd is not None else 0
        return min(100, max(1, coins // 10)) if coins else 0

    def open_forfeit(self):
        if self.mode != "turn" or self.game.winner:
            return
        cost = self.forfeit_cost()
        title = "Forfeit? Lose the duel and %d coin%s." % (cost, "" if cost == 1 else "s")
        if not cost:
            title = "Forfeit? You lose the duel. No coins to deduct."
        self.push("resign", U.ListMenu([
            U.Entry("Keep playing", False),
            U.Entry("Yes, forfeit", True, help=title),
        ], title))

    def confirm_forfeit(self):
        g = self.game
        end = next((a for a in self.req.get("actions", ()) if a.kind == "end"), None)
        if self.mode != "turn" or g.winner or end is None:
            return
        cost = self.forfeit_cost()
        g.set_winner(g.players[1], "reason.resign", {"coins": cost})
        pd = getattr(self.phase_handler, "achievement_pd", None)
        if pd is not None:
            import achievements
            import player
            pd.coins -= cost
            achievements.confirmed_forfeit(pd)
            try:
                player.write_save(pd)
            except OSError as exc:
                print("Could not save forfeit penalty:", exc)
        self.answer(end)

    def push(self, kind, menu, data=None):
        self.stack.append((kind, menu, data))

    def top(self):
        return self.stack[-1] if self.stack else None

    def pop(self):
        if self.stack:
            self.stack.pop()

    def play_card(self, card):
        acts = [a for a in self.req.get("actions", []) if plays(a, card)]
        if not acts:
            return
        if len(acts) == 1 and acts[0].kind in ("bench", "trainer") and not acts[0].target:
            self.answer(acts[0])
            return
        if all(a.target is not None for a in acts):
            # pick the Pokemon on the board itself, no list of names (user, 2026-12-16)
            self.aim = {"card": card, "acts": {a.target.id: a for a in acts}}
            first = acts[0].target
            self.cursor = ("mon", first.id)
            audio.sfx("select")
            return
        entries = []
        me = self.game.players[0]
        for a in acts:
            t = a.target
            if t is not None:
                # the title already says which card: the row only needs to name the Pokemon
                where = "Active" if t is me.active else "Bench"
                entries.append(U.Entry(T.clean(mon_name(t)), a, card=t.card, mon=t, right=where, help=mon_help(t)))
            else:
                entries.append(U.Entry(T.label(a.label), a, card=card, help=card_help(card)))
        self.push("pick_act", U.ListMenu(entries, T.clean("Play %s:" % T.card_name(card))))

    # ------------------------------------------------------------ update
    def update(self, event_list):
        if self.task is None:
            self.start()
        event_list = self.drag_events(event_list)
        presses, taps = self.input.read(event_list)
        self.handle(presses, taps)
        self.draw()
        if self.glitch:
            self.glitch_tick()

    def glitch_tick(self):
        """Now and then a dial-up screech or a low wahhhnk, and the screen flickers."""
        import random
        now = pygame.time.get_ticks()
        if now >= self.glitch_at and self.mode != "result":
            audio.sfx(random.choice(("dialup", "wahnk")), 0.8)
            self.glitch_until = now + 140
            self.glitch_at = now + random.randint(9000, 22000)
        if now < self.glitch_until:
            import neo_flight
            neo_flight.glitch(self.screen)

    # ------------------------------------------------------------ touch: drag a card from the hand
    DRAG_START = 14         # screen pixels before a press on a card becomes a drag
    HAND_HOLD_MS = 450      # a stationary press previews the card without playing it

    def can_drag(self):
        return (self.mode == "turn" and not self.stack and not self.notice and not self.coin
                and not self.banner and not self.zoom and not self.hero and self.game is not None
                and not self.touch_confirmation and not self.selection_review)

    def drag_events(self, event_list):
        """A finger (or the mouse) can pick up a card in the hand and drop it on a Pokemon or on the
        Bench to choose a play. A short tap or stationary hold reads the card first."""
        drag = getattr(self, "drag", None)
        if not self.can_drag():
            self.drag = None
            return event_list
        out = []
        for e in event_list:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and drag is None:
                bx, by = e.pos[0] / B.Z, e.pos[1] / B.Z
                me = self.game.players[0]
                hit = None
                for i in reversed(range(len(me.hand))):
                    r = self.hand_rect(i, len(me.hand))
                    if self.cursor == ("hand", i):
                        r = pygame.Rect((0, 0) + self.layout.LIFT_CARD); r.midbottom = (self.hand_rect(i, len(me.hand)).centerx, 286)
                    if r.collidepoint(bx, by):
                        hit = i
                        break
                if hit is not None:
                    drag = self.drag = {"i": hit, "card": me.hand[hit], "start": e.pos, "pos": e.pos,
                                        "moved": False, "t0": pygame.time.get_ticks()}
                    self.cursor = ("hand", hit)
                    continue
            elif e.type == pygame.MOUSEMOTION and drag is not None:
                drag["pos"] = e.pos
                if abs(e.pos[0] - drag["start"][0]) + abs(e.pos[1] - drag["start"][1]) > self.DRAG_START:
                    drag["moved"] = True
                continue
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and drag is not None:
                self.drag = None
                card = drag["card"]
                hand = self.game.players[0].hand
                if not any(c is card for c in hand):
                    drag = None
                    continue
                if drag["moved"]:
                    self.drop(card, e.pos)
                elif pygame.time.get_ticks() - drag["t0"] >= self.HAND_HOLD_MS:
                    self.view_hand_card(card, playable=True)
                    return []
                else:
                    i = next(i for i, c in enumerate(hand) if c is card)
                    self.view_hand_card(hand[i], playable=True)
                if not self.can_drag():
                    return []
                drag = None
                continue
            out.append(e)
        if drag and not drag["moved"] and pygame.time.get_ticks() - drag["t0"] >= self.HAND_HOLD_MS:
            self.drag = None                 # releasing now cannot play the previewed card
            self.view_hand_card(drag["card"], playable=True)
            return []
        return out

    def drop_targets(self, card):
        """Where this card can be dropped now: [(board rect, action)]."""
        me = self.game.players[0]
        acts = [a for a in self.req.get("actions", []) if plays(a, card)]
        out = []
        for a in acts:
            t = a.target
            if t is not None:
                if t is me.active:
                    out.append((self.layout.YOU_ACTIVE, a))
                elif t in me.bench:
                    out.append((self.bench_slot(0, me.bench.index(t)), a))
            elif a.kind == "bench":
                out.append((pygame.Rect(self.layout.YOU_BENCH), a))       # anywhere on the Bench
            else:
                out.append((pygame.Rect(60, 120, 200, 132), a))      # a Trainer: anywhere on your side
        return out

    def drop(self, card, pos):
        bx, by = pos[0] / B.Z, pos[1] / B.Z
        spots = self.drop_targets(card)
        hits = [a for r, a in spots if r.inflate(6, 6).collidepoint(bx, by)]
        if len(hits) == 1:
            audio.sfx("select")
            if hits[0].kind == "trainer":
                self.answer(hits[0])
            else:
                self.confirm_touch("Play %s?" % T.clean(T.card_name(card)), lambda: self.answer(hits[0]))
        elif hits and all(a.kind == "trainer" for a in hits):
            self.play_card(card)
        elif hits:
            self.confirm_touch("Play %s?" % T.clean(T.card_name(card)), lambda: self.play_card(card))
        else:
            if by < 250:
                audio.sfx("error")    # dropped somewhere it can't go: it flies back to the hand
            self.glide[id(card)] = [bx - 20.0, by - 48.0, 40.0, 56.0]

    def draw_drag(self, s):
        drag = getattr(self, "drag", None)
        if not drag or not drag["moved"]:
            return
        for r, a in self.drop_targets(drag["card"]):
            pygame.draw.rect(s, B.GOLD, B.R(r).inflate(6, 6), 3)
        bx, by = drag["pos"][0] / B.Z, drag["pos"][1] / B.Z
        big = pygame.Rect((0, 0) + self.layout.LIFT_CARD)
        big.center = (int(bx), int(by) - 20)          # above the finger, so it can be seen
        B.face(s, big, drag["card"], selected=True)

    def confirm_touch(self, title, callback):
        """Park an explicitly selected touch action until Confirm; Back is harmless."""
        self.touch_confirmation = (title, callback)

    def handle(self, presses, taps):
        board_taps = taps
        taps = [(x - self.layout.MID_X, y) for (x, y) in taps]       # the pop-ups live on the 640-wide middle
        if self.touch_confirmation:
            if "cancel" in presses or any(TOUCH_CANCEL_RECT.collidepoint(p) for p in taps):
                self.touch_confirmation = None
                audio.sfx("back")
            elif "affirm" in presses or any(TOUCH_CONFIRM_RECT.collidepoint(p) for p in taps):
                _, callback = self.touch_confirmation
                self.touch_confirmation = None
                audio.sfx("select")
                callback()
            return
        if self.mode == "mulligan":
            if "affirm" in presses or any(MULLIGAN_RECT.collidepoint(p) for p in taps):
                self.answer(True)
            else:
                self.menu.handle(presses, taps)
            return
        if self.mode == "mulligan-bonus":
            r = self.choice_input(self.menu, presses, taps)
            if r and r[0] == "select":
                self.answer(r[1].value)
            return
        if self.mode == "turn" and not self.top() and not (self.coin or self.banner or self.zoom or self.hero
                                                         or self.notice):
            self.handle_turn(presses, board_taps)
            return
        if self.outro is not None:
            if pygame.time.get_ticks() - self.outro >= OUTRO_MS * max(SPEED, 0.01) or SPEED <= 0:
                self.finish()
            return
        if self.mode == "result":
            ready = pygame.time.get_ticks() - self.result_t0 > 900 or SPEED <= 0
            if ready and ("affirm" in presses or "cancel" in presses or taps):
                if SPEED <= 0:
                    self.finish()
                else:
                    self.outro = pygame.time.get_ticks()      # fade out, then back to the map
                    audio.sfx("select")
            return
        if self.notice:
            if ("affirm" in presses or taps) and pygame.time.get_ticks() - self.notice["t0"] > 400:
                self.notice["done"] = True
            return
        if self.coin and ("affirm" in presses or taps):
            if not self.coin.get("landed_at"):
                self.coin["skip_toss"] = True
            elif pygame.time.get_ticks() - self.coin["landed_at"] > 250:   # not the same press twice
                self.coin["skip_hold"] = True
            return
        if self.coin or self.banner or self.zoom or self.hero:
            return
        if self.selection_review:
            self.selection_review_input(presses, taps, board_taps)
            return
        review_kind = self.selection_review_kind()
        if review_kind and ("start" in presses or any(self.selection_review_rect().collidepoint(p) for p in taps)):
            self.open_selection_review(review_kind)
            audio.sfx("select")
            return
        top = self.top()
        if top:
            self.handle_sub(top, presses, taps)
            return
        if self.mode == "turn":
            self.handle_turn(presses, taps)
            return
        if self.mode == "prompt" and getattr(self.menu, "zoomview", False):
            # Tap a card to highlight it; only the dedicated Confirm or mapped A
            # commits the active/prize selection.
            if isinstance(self.menu, (DZ.SetupPicker, DZ.PrizePicker)):
                if not isinstance(self.menu, DZ.PrizePicker) or self.menu.chosen is None:
                    for pos in taps:
                        if (self.menu.done_rect if isinstance(self.menu, DZ.SetupPicker) else LIST_CONFIRM_RECT).collidepoint(pos):
                            presses = list(presses) + ["affirm"]
                            break
                        for i in reversed(range(len(self.menu.rects))):
                            if self.menu.rects[i].inflate(0, 28).collidepoint(pos):
                                self.menu.index = i
                                audio.sfx("move")
                                break
                taps = []
            r = self.menu.handle(presses, taps)
            if r and r[0] == "pick":
                self.answer(r[1])
            return
        if self.mode in ("prompt", "call") and self.menu:
            # Retrieval selections have explicit touch Cancel entries. B also
            # cancels the uncommitted plan; tapping outside a card/list cannot.
            if (self.mode == "prompt" and "cancel" in presses
                    and self.req["prompt"].kind in ("retrievalCost", "retrievalEnergy")):
                self.answer(None)
                audio.sfx("back")
                return
            if "start" in presses and self.mode == "prompt":
                self.push("check", U.ListMenu(self.check_entries(), "Check the duel", wrap=False))
                return
            r = self.choice_input(self.menu, presses, taps) if self.mode == "prompt" else self.menu.handle(presses, taps)
            if r and r[0] == "select":
                self.answer(r[1].value)
            elif r and r[0] == "cancel" and self.req.get("prompt").kind == "retreatEnergy":
                self.answer("cancel")
            return
        if self.mode == "bench" and getattr(self.menu, "zoomview", False):
            r = self.menu.handle(presses, taps)
            if r and r[0] == "pick":
                self.answer(r[1])
            return
        if self.mode == "bench" and self.menu:
            r = self.menu.handle(presses, taps)
            if r and r[0] == "select":
                v = r[1].value
                if v == "done":
                    self.answer(list(self.bench_pick)[:5])
                else:
                    if v in self.bench_pick:
                        self.bench_pick.discard(v)
                    elif len(self.bench_pick) < 5:
                        self.bench_pick.add(v)
                    self.open_bench()
            return
        if "start" in presses and self.game and self.game.phase not in ("setup", "over"):
            self.push("check", U.ListMenu(self.check_entries(), "Check the duel", wrap=False))

    def choice_input(self, menu, presses, taps):
        """Touch selects a list row for reading; Confirm or A makes the choice."""
        if any(LIST_CONFIRM_RECT.collidepoint(p) for p in taps):
            return menu.handle(list(presses) + ["affirm"], [])
        if menu.cancel and any(LIST_BACK_RECT.collidepoint(p) for p in taps):
            return menu.handle(["cancel"], [])
        r = menu.handle(presses, [])
        if r:
            return r
        for pos in taps:
            for i, rect in menu.rows:
                if rect.collidepoint(pos):
                    menu.index = i
                    audio.sfx("move")
                    break
        return None

    def handle_sub(self, top, presses, taps):
        kind, menu, data = top
        if "select" in presses:
            if isinstance(menu, DZ.CardView):
                self.pop()
                audio.sfx("back")
                return
            if isinstance(menu, DZ.AttackPicker):
                self.read_cursor_card(("mon", menu.mon.id))
                return
        if getattr(menu, "zoomview", False):
            if isinstance(menu, DZ.CardView) and data == "stadium_action" and self.stadium_actions():
                explicit = any(menu.use_rect.collidepoint(pos) for pos in taps)
                mapped = "affirm" in presses and menu.page >= len(menu.sheet_rows()) - 1
                if explicit or mapped:
                    self.pop()
                    self.open_stadium_actions()
                    return
            if isinstance(menu, DZ.CardView) and data == "play_hand":
                card = menu.cards[menu.index][0]
                legal = any(plays(a, card) for a in self.req.get("actions", []))
                if legal and any(menu.use_rect.collidepoint(pos) for pos in taps):
                    self.pop()
                    self.play_card(card)
                    return
            r = menu.handle(presses, taps)
            if not r:
                return
            if r[0] == "cancel":
                self.pop()
            elif r[0] == "act":
                if taps and not presses and getattr(r[1], "kind", None) != "trainer":
                    def commit():
                        self.pop()
                        self.answer(r[1])
                    self.confirm_touch("Use this action?", commit)
                else:
                    self.pop()
                    self.answer(r[1])
            elif r[0] == "power_choices":
                options = [self.power_entry(a) for a in r[1]]
                self.push("pick_act", U.ListMenu(options, "Pokemon Power"))
            elif r[0] == "retreat":
                self.pop()
                self.open_sub("Retreat")
            elif r[0] == "check":
                self.pop()
                self.view_card(mon=r[1], show_power=True)
            return
        r = self.choice_input(menu, presses, taps) if kind in ("hand", "attack", "pick_act", "monact", "resign") else menu.handle(presses, taps)
        if not r:
            return
        if r[0] == "cancel":
            self.pop()
            return
        if r[0] != "select":
            return
        v = r[1].value
        if kind == "hand":
            if v:
                self.play_card(v[1])
        elif kind in ("attack", "pick_act"):
            if v:
                self.answer(v)
        elif kind == "monact":
            if not v:
                return
            if v == ("retreat",):
                self.open_sub("Retreat")
            elif isinstance(v, tuple) and v[0] in ("check", "card"):
                c = v[1].card if v[0] == "check" else v[1]
                m = v[1] if v[0] == "check" else None
                self.push("check", U.ListMenu([U.Entry(T.clean(mon_name(m) if m else T.card_name(c)), None, card=c, mon=m,
                                                       help=mon_help(m) if m else card_help(c))], "Check", wrap=False))
            else:
                self.answer(v)
        elif kind == "check":
            if not v:
                return
            if v[0] == "pile":
                self.open_discard(v[1], v[2])
            elif v[0] == "mon":
                self.view_card(mon=v[1], show_power=True)
            elif v[0] == "card":
                self.view_card(card=v[1], cards=[(v[1], None, card_help(v[1]), None)])
            elif v[0] == "log":
                if self.layout.compact:
                    ents = [U.Entry(line, None) for msg, _k in self.log[-200:]
                            for line in U.wrap(msg, U.F32, 512)] or [U.Entry("(empty)", None)]
                    self.push("view", U.ListMenu(ents, "Duel log", font=U.F32, row_h=40, index=len(ents) - 1))
                else:
                    ents = [U.Entry(msg, None) for msg, _k in self.log[-200:]] or [U.Entry("(empty)", None)]
                    self.push("view", U.ListMenu(ents, "Duel log", font=U.F16, row_h=22, index=len(ents) - 1))
            elif v[0] == "resign":
                self.open_forfeit()
        elif kind == "discard":
            if v is not None:
                self.view_card(card=v, cards=[(v, None, card_help(v), None)])
        elif kind == "resign":
            if v:
                self.confirm_forfeit()
            else:
                self.pop()

    def find_mon(self, mid):
        for p in self.game.players:
            for m in self.game.all_mons(p):
                if m.id == mid:
                    return m
        return None

    def hand_rect(self, i, n):
        w, h = self.layout.HAND_CARD
        step = min(w + 6, (self.layout.HAND_W - w) / (n - 1)) if n > 1 else 0
        x0 = self.layout.HAND_X + (self.layout.HAND_W - (w + step * (n - 1))) / 2
        return pygame.Rect(round(x0 + i * step), self.layout.HAND_Y, w, h)

    def targets(self):
        """What the pointing hand can rest on: [(key, board rect)], in reading order."""
        g = self.game
        me, op = g.players
        t = []
        if getattr(self, "aim", None):                 # playing a card: only the Pokemon it can go on
            spots = []
            for side, pl in ((1, op), (0, me)):
                for i, m in enumerate(pl.bench):
                    spots.append((m, self.bench_slot(side, i)))
                if pl.active:
                    spots.append((pl.active, self.layout.OPP_ACTIVE if side == 1 else self.layout.YOU_ACTIVE))
            return [(("mon", m.id), r) for m, r in spots if m.id in self.aim["acts"]]
        if g.prizes_face_up:
            for side, p, panel in ((1, op, self.layout.OPP_PRIZES), (0, me, self.layout.YOU_PRIZES)):
                for i in range(len(p.prizes)):
                    t.append((("prize", side, i), B.prize_slot(panel, i)))
        for i, m in enumerate(op.bench):
            t.append((("mon", m.id), self.bench_slot(1, i)))
        t.append((("discard", 1), self.discard_slot(1)))
        if op.active:
            t.append((("mon", op.active.id), self.layout.OPP_ACTIVE))
        if g.stadium:
            t.append((("stadium",), self.stadium_slot(g.stadium)))
        if me.active:
            t.append((("mon", me.active.id), self.layout.YOU_ACTIVE))
        t.append((("end",), self.layout.END_BTN))
        t.append((("forfeit",), self.layout.FORFEIT_BTN))
        for i, m in enumerate(me.bench):
            t.append((("mon", m.id), self.bench_slot(0, i)))
        t.append((("discard", 0), self.discard_slot(0)))
        n = len(me.hand)
        for i in range(n):
            t.append((("hand", i), self.hand_rect(i, n)))
        return t

    def cursor_rect(self, ts=None):
        ts = ts if ts is not None else self.targets()
        d = dict(ts)
        if self.cursor not in d:
            if self.cursor and self.cursor[0] == "hand":
                hands = [k for k, _ in ts if k[0] == "hand"]
                if hands:
                    self.cursor = hands[min(self.cursor[1], len(hands) - 1)]
                    return d[self.cursor]
            me = self.game.players[0]
            self.cursor = ("mon", me.active.id) if me.active else ("end",)
        return d.get(self.cursor)

    def nav(self, way):
        ts = self.targets()
        cur = self.cursor_rect(ts)
        if cur is None:
            return
        # On the free-action board a lone Active has no Bench to its right.
        # End Turn is the intentional next destination, regardless of hand
        # size, turn number or aspect ratio. Never bypass a forced choice.
        me = self.game.players[0]
        if (way == "right" and self.mode == "turn" and not getattr(self, "aim", None) and not self.stack
                and not self.selection_review and me.active and not me.bench
                and self.cursor == ("mon", me.active.id) and ("end",) in dict(ts)
                and any(a.kind == "end" for a in self.req.get("actions", []))):
            self.cursor = ("end",)
            audio.sfx("move")
            return
        dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[way]
        best, cost = None, None
        for k, r in ts:
            if k == self.cursor:
                continue
            vx, vy = r.centerx - cur.centerx, r.centery - cur.centery
            along = vx * dx + vy * dy
            if along <= 3:
                continue
            c = along + 3 * abs(vx * dy + vy * dx)
            if cost is None or c < cost:
                best, cost = k, c
        if best is not None:
            self.cursor = best
            audio.sfx("move")

    def why_not(self, c):
        """Why a hand card can't be played right now, in a few words (user, 2026-12-16: 'I can't attach my Fire Energy?')."""
        g = self.game
        me = g.players[0]
        if c.kind == "energy" and me.flags.energy:
            return "(You already attached an Energy this turn: one per turn.) "
        if c.kind == "pokemon" and getattr(c, "evolvesFrom", None) and g.turn <= 2:
            return "(Pokemon can't evolve on the first turn.) "
        if c.kind == "pokemon" and len(me.bench) >= 5:
            return "(Your Bench is full.) "
        return "(You can't play this card now.) "

    def handle_turn(self, presses, taps):
        if getattr(self, "aim", None):
            for b in presses:
                if b in ("up", "down", "left", "right"):
                    self.nav(b)
                elif b in ("cancel", "start"):
                    self.aim = None
                    audio.sfx("back")
                    return
                elif b == "select":
                    self.read_cursor_card(self.cursor)
                    return
                elif b == "affirm" and self.cursor and self.cursor[0] == "mon" and self.cursor[1] in self.aim["acts"]:
                    a = self.aim["acts"][self.cursor[1]]
                    self.answer(a)
                    return
            for pos in taps:
                for k, r in self.targets():
                    if B.R(r).collidepoint(pos):
                        a = self.aim["acts"][k[1]]
                        self.cursor = k
                        if a.kind == "trainer":
                            self.answer(a)
                        else:
                            self.confirm_touch("Use on %s?" % T.clean(mon_name(self.find_mon(k[1]))), lambda: self.answer(a))
                        return
                self.aim = None                         # a tap anywhere else: never mind
                audio.sfx("back")
                return
            return
        for b in presses:
            if b in ("up", "down", "left", "right"):
                self.nav(b)
            elif b in ("start", "cancel"):
                audio.sfx("select")
                self.open_sub("Check")
                return
            elif b == "select":
                self.read_cursor_card(self.cursor)
                return
            elif b == "run":  # X on a gamepad, C on the keyboard
                self.open_power_list()
                return
            elif b == "affirm":
                self.use_target(self.cursor)
                return
        for pos in taps:
            # Accept clicks on the Discard label and count as well as the top card.
            for side, panel in enumerate((self.layout.YOU_PILES, self.layout.OPP_PILES)):
                zone = pygame.Rect(panel)
                zone.left = panel.centerx
                zone.width = panel.right - zone.left
                if B.R(zone).collidepoint(pos):
                    self.cursor = ("discard", side)
                    self.use_target(self.cursor)
                    return
            for k, r in reversed(self.targets()):       # the hand's cards overlap: the top one first
                rr = B.R(r.move(0, -12) if k == self.cursor and k[0] == "hand" else r)
                if rr.collidepoint(pos):
                    self.cursor = k
                    if k[0] == "mon":
                        m = self.find_mon(k[1])
                        if m is not None and self.available_powers(m) and B.power_badge_rect(r).inflate(6, 4).collidepoint(pos):
                            self.view_card(mon=m, show_power=True)
                            return
                    if k[0] == "hand":
                        self.view_hand_card(self.game.players[0].hand[k[1]], playable=True)
                    elif k[0] == "end":
                        self.confirm_touch("End your turn?", lambda: self.use_target(k))
                    else:
                        self.use_target(k)
                    return

    def read_cursor_card(self, key):
        """SELECT reads what's highlighted without playing or changing the card."""
        if not key or not self.game:
            return
        kind, *args = key
        index = args[0] if args else None
        if kind == "hand":
            hand = self.game.players[0].hand
            if 0 <= index < len(hand):
                c = hand[index]
                self.view_card(card=c, cards=[(c, None, card_help(c), self.hand_rect(index, len(hand)))])
        elif kind == "mon":
            m = self.find_mon(index)
            if m is not None:
                rows = [row for row in self.board_cards() if row[1] is m]
                if rows:
                    self.view_card(mon=m, cards=rows, show_power=True)
        elif kind == "prize" and self.game.prizes_face_up:
            self.use_target(key)
        elif kind == "stadium" and self.game.stadium:
            self.view_stadium()
        elif kind == "discard":
            self.use_target(key)

    def target_hint(self, key):
        """One line about what the hand is pointing at."""
        g = self.game
        me = g.players[0]
        acts = self.req.get("actions", [])
        if not key:
            return ""
        if key[0] == "hand" and key[1] < len(me.hand):
            c = me.hand[key[1]]
            ok = any(plays(a, c) for a in acts)
            notice = DZ.power_notice(c)
            if notice:
                return T.clean(T.card_name(c)) + " / Power: " + notice[0]
            return T.clean(T.card_name(c)) + ("" if ok else " (can't play it now)")
        if key[0] == "mon":
            m = self.find_mon(key[1])
            if m is None:
                return ""
            mine = g.owner_of(m) is me
            where = "Active" if m in (me.active, g.players[1].active) else "Bench"
            label = T.clean("%s %s %s  %d/%d HP" % ("Your" if mine else "Opp.", where, mon_name(m), m.hp_left, m.max_hp))
            notice = DZ.power_notice(m.card, m)
            if m.tools:
                return label + " / " + T.clean(", ".join(t.card.name for t in m.tools))
            return label + (" / Power: " + notice[0] if notice else "")
        if key[0] == "prize" and g.prizes_face_up:
            pile = g.players[key[1]].prizes
            if 0 <= key[2] < len(pile):
                return T.clean("%s Prize: %s" % ("Your" if key[1] == 0 else "Opp.", T.card_name(pile[key[2]])))
        if key[0] == "discard":
            pile = g.players[key[1]].discard
            return "%s discard (%d): Open pile" % ("Your" if key[1] == 0 else "Opp.", len(pile))
        if key[0] == "stadium":
            return T.clean("Stadium: " + g.stadium.card.name) if g.stadium else ""
        if key[0] == "end":
            return "End your turn"
        if key[0] == "forfeit":
            return "Forfeit the duel and lose coins"
        if key[0] == "menu":
            return "Duel log, check and forfeit"
        return ""

    def use_target(self, key):
        g = self.game
        me = g.players[0]
        acts = self.req.get("actions", [])
        if not key:
            return
        kind = key[0]
        if kind == "end":
            audio.sfx("select")
            self.answer(next(a for a in acts if a.kind == "end"))
        elif kind == "forfeit":
            audio.sfx("select")
            self.open_forfeit()
        elif kind == "menu":
            audio.sfx("select")
            self.open_sub("Check")
        elif kind == "hand":
            if key[1] >= len(me.hand):
                return
            c = me.hand[key[1]]
            if any(plays(a, c) for a in acts):
                audio.sfx("select")
                self.play_card(c)
            elif c.kind == "energy" and me.flags.energy:
                # Reject the extra attachment without opening the card-preview renderer.
                audio.sfx("error")
                message = self.why_not(c).strip().strip("()")
                if not any(box["text"] == message for box in self.callouts):
                    self.callouts.append({"text": message, "t0": None})
            else:
                audio.sfx("error")
                self.view_hand_card(c)
        elif kind == "mon":
            m = self.find_mon(key[1])
            if m is not None:
                audio.sfx("select")
                self.open_mon(m)
        elif kind == "prize" and g.prizes_face_up:
            pile = g.players[key[1]].prizes
            if 0 <= key[2] < len(pile):
                audio.sfx("select")
                self.view_card(card=pile[key[2]])
        elif kind == "discard":
            audio.sfx("select")
            pile = g.players[key[1]].discard
            title = "Your discard pile" if key[1] == 0 else "%s's discard pile" % self.opp_name
            self.open_discard(pile, title)
        elif kind == "stadium" and g.stadium:
            self.view_stadium(allow_actions=True)

    def view_stadium(self, allow_actions=False):
        st = self.game.stadium
        if not st:
            return
        self.view_card(card=st.card, cards=[(st.card, None, card_help(st.card), self.stadium_slot(st))])
        if allow_actions:
            kind, menu, _ = self.stack[-1]
            self.stack[-1] = (kind, menu, "stadium_action")

    def stadium_actions(self):
        return [a for a in self.req.get("actions", []) if a.kind == "stadium"] if self.mode == "turn" else []

    def open_stadium_actions(self):
        st = self.game.stadium
        acts = self.stadium_actions()
        if not st or not acts:
            return
        ents = [U.Entry(T.label(a.label), a, card=st.card, help=card_help(st.card)) for a in acts]
        self.push("monact", U.ListMenu(ents, T.clean("Shared Stadium: " + st.card.name)))

    def open_discard(self, pile, title):
        # A navigable list makes every discarded card accessible by keyboard.
        cards = [U.Entry(T.clean(T.card_name(c)), c, card=c, help=card_help(c)) for c in reversed(pile)]
        if not cards:
            cards = [U.Entry("(empty)", None, enabled=False, help="No discarded cards yet.")]
        self.push("discard", U.ListMenu(cards, T.clean(title), wrap=False))

    def view_hand_card(self, card, playable=False):
        hand = self.game.players[0].hand
        if not any(c is card for c in hand):
            return
        acts = self.req.get("actions", [])
        cards = [(c, None, ("" if any(plays(a, c) for a in acts) else self.why_not(c))
                  + card_help(c), self.hand_rect(i, len(hand))) for i, c in enumerate(hand)]
        self.view_card(card=card, cards=cards)
        if playable:
            kind, menu, _ = self.stack[-1]
            self.stack[-1] = (kind, menu, "play_hand")

    def board_cards(self):
        """Every face-up card on the board, in reading order: [(card, mon, help, board rect)]."""
        g = self.game
        me, op = g.players
        out = []
        for i, m in enumerate(op.bench):
            out.append((m.card, m, mon_facts(m), self.bench_slot(1, i)))
        if op.active:
            out.append((op.active.card, op.active, mon_facts(op.active), self.layout.OPP_ACTIVE))
        if g.stadium:
            out.append((g.stadium.card, None, card_help(g.stadium.card), self.stadium_slot(g.stadium)))
        if me.active:
            out.append((me.active.card, me.active, mon_facts(me.active), self.layout.YOU_ACTIVE))
        for i, m in enumerate(me.bench):
            out.append((m.card, m, mon_facts(m), self.bench_slot(0, i)))
        if g.prizes_face_up:
            for p, panel in ((op, self.layout.OPP_PRIZES), (me, self.layout.YOU_PRIZES)):
                for i, c in enumerate(p.prizes):
                    out.append((c, None, card_help(c), B.prize_slot(panel, i)))
        return out

    def view_card(self, mon=None, card=None, cards=None, rect=None, show_power=False):
        """Zoom a card in so it can be read (TCG Legacy's pocket view)."""
        cards = cards or self.board_cards()
        if show_power and mon is not None and DZ.power_notice(mon.card):
            cards = [row for row in cards if row[1] is mon] or [(mon.card, mon, mon_facts(mon), None)]
        idx = 0
        for i, (c, m, _h, r) in enumerate(cards):
            if (mon is not None and m is mon) or (mon is None and c is card):
                idx, rect = i, rect or r
                break
        powers = self.available_powers()
        self.push("zoom", DZ.CardView(cards, idx, self.mid_rect(rect) if rect else None, powers=powers,
                                     show_power=show_power))

    def attack_row(self, m, foe, i, atk, act):
        """One attack in the picker with the REAL damage against the Defending Pokemon (weakness, resistance
        and every other modifier counted), and a panel text that says why (user, 2026-12-16)."""
        g = self.game
        me = g.players[0]
        name = T.clean(atk.name)
        printed = str(atk.damage or "")
        dmg, lines = printed, []
        tag, tag_col = "", (255, 255, 255)
        if foe is not None and atk.damage:
            try:
                lo, hi = g.attack_preview(me, i)
                blo, bhi = g.base_range(m, foe, atk)
            except Exception:
                lo = hi = blo = bhi = None
            if lo is not None:
                dmg = str(lo) if lo == hi else "%d-%d" % (lo, hi)
                base = str(blo) if blo == bhi else "%d-%d" % (blo, bhi)
                _d, notes = g.damage_calc(m, foe, 100)
                fname = T.clean(mon_name(foe))
                if "weakness" in notes:
                    tag, tag_col = "Weakness! x2", (120, 240, 120)
                    lines.append("%s does %s to %s: %s x2, it's weak to %s!" % (name, dmg, fname, base, m.card.type))
                elif "resistance" in notes:
                    tag, tag_col = "Resistance -%d" % (100 - _d), (250, 130, 120)
                    lines.append("%s does %s to %s: %s - %d, it resists %s." % (name, dmg, fname, base, 100 - _d,
                                                                              m.card.type))
                elif dmg != base:
                    lines.append("%s does %s to %s (printed %s, changed by effects in play)." % (name, dmg, fname, base))
                else:
                    lines.append("%s does %s to %s." % (name, dmg, fname))
                if lo >= foe.hp_left > 0:
                    lines[-1] += " That's a Knock Out!"
                    if not tag:
                        tag, tag_col = "Knock Out!", (255, 220, 90)
        why = ""
        if not act:
            if g.turn == 1:
                why = "No attacks on the first turn"
            elif not can_pay(m.pay_types, atk.cost):
                short = len(atk.cost) - len(m.pay_types)
                why = ("Needs %d more Energy" % short) if short > 0 else "Needs the right Energy type"
            else:
                why = "Can't use it now"
            lines.append(why + ".")
        if atk.text:
            lines.append(T.clean(atk.text))
        row = DZ.Row("attack", name, act, atk.cost, T.clean(dmg) if dmg not in ("0", "") else "",
                     " ".join(lines) or "No extra effect.", bool(act), why)
        row.tag, row.tag_col = tag, tag_col
        return row

    def open_mon(self, m):
        """A Pokemon on the board was picked. Your Active (or a Pokemon with a Power to use) zooms in with what it
        can do, like TCG Legacy's attack picker; any other Pokemon zooms in to be read."""
        g = self.game
        me = g.players[0]
        acts = self.req.get("actions", []) if self.mode == "turn" else []
        rows = []
        if m is me.active and acts:
            atk_acts = {x.index: x for x in acts if x.kind == "attack"}
            foe = g.opp(me).active
            for i, atk in enumerate(g.attacks_of(m)):
                act = atk_acts.get(i)
                row, = [self.attack_row(m, foe, i, atk, act)]
                rows.append(row)
        powers = self.available_powers(m)
        if powers:
            name, _ = DZ.power_notice(m.card)
            rows.append(DZ.Row("use_power", "Use Power", powers, note=name,
                               help=T.clean(m.card.power.text or "Use this Pokemon Power.")))
        # Doll discard is a Trainer action, not the Pokemon Power on a Pokemon card.
        for x in acts:
            if x.kind == "power" and x.target is m and x.pkind == "xt.drop":
                rows.append(DZ.Row("discard_doll", T.label(x.label), x, help=card_help(m.card)))
        if m is me.active and acts:
            retreat = next((x for x in acts if x.kind == "retreat"), None)
            cost = g.retreat_cost(me, m)
            blocked = "" if retreat else (g.retreat_block_reason(me) or "Can't retreat now")
            why = ""
            printed = getattr(m.card, "retreat", cost) or 0
            if cost < printed:              # the card says more: say what lowered it (user, 2026-12-16)
                aid = [b for b in me.bench if getattr(b.card, "powerKind", None) == "retreatAid" and g.power_on(b)]
                if aid:
                    why = " (Card: %d. %s's Retreat Aid lowers it.)" % (printed, T.clean(mon_name(aid[0])))
                elif m.tool_count("balloonBerry"):
                    why = " (Card: %d. Balloon Berry makes it free.)" % printed
                else:
                    why = " (Card: %d. Lowered this turn.)" % printed
            elif cost > printed:
                why = " (Card: %d. Effects in play increase it.)" % printed
            help_text = "Switch it with a Benched Pokemon. Costs %d Energy.%s" % (cost, why)
            if blocked:
                help_text = "%s. %s" % (T.clean(blocked), help_text)
            rows.append(DZ.Row("retreat", "Retreat", None, ["Colorless"] * cost,
                               help=help_text, enabled=bool(retreat), note=T.clean(blocked)))
        if acts and m in me.bench:
            # Only Switch is offered here; Retreat uses its regular menu.
            switch = next((x for x in acts if x.kind == "trainer" and x.target is m
                           and x.card and x.card.name == "Switch"), None)
            if switch:
                rows.append(DZ.Row("bench_switch", "Use Switch card", switch,
                                   help="Play the Switch Trainer from your hand to promote this Pokemon."))
        if not rows:
            self.view_card(mon=m, show_power=True)
            return
        label = "Read card / Power" if DZ.power_notice(m.card) else "Read the card"
        rows.append(DZ.Row("check", label, help=mon_facts(m)))
        rect = self.layout.YOU_ACTIVE if m is me.active else next((r for c, mm, _h, r in self.board_cards() if mm is m), self.layout.YOU_ACTIVE)
        title = ("Pokemon actions" if powers else "Choose an attack") if m is me.active else (
            mon_name(m) if m in me.bench else "What will it do?")
        self.push("zoom", DZ.AttackPicker(m, rows, self.mid_rect(rect), m.card.type, title))

    def turn_rects(self):
        return [B.R(self.layout.END_BTN), B.R(self.layout.FORFEIT_BTN)]

    # ------------------------------------------------------------ drawing
    def draw(self):
        s = self.screen
        if self.game and (self.game.players[0].active is not None or self.game.phase != "setup"):
            self.draw_board()
        else:
            B.background(s, self.background)
            if not self.coin:
                B.panel(s, (196, 122, 120, 22))
                B.text(s, "Shuffling decks...", (256, 124), B.WHITE, shadow=B.INK, center=True)
        # Keep the original popup/wing treatment in classic mode.
        overlay = None if self.selection_review else (self.stack[-1][1] if self.stack else self.menu if self.mode in ("prompt", "bench", "call", "mulligan", "mulligan-bonus") else None)
        if not expanded():
            if overlay or self.mode == "result" or self.notice or self.zoom:
                self.dim_sides(150)
        elif self.notice or (overlay and self.mode != "call" and not getattr(overlay, "zoomview", False)):
            self.dim_sides(150)
        zoom_popup = overlay is not None and getattr(overlay, "zoomview", False)
        if self.mode == "mulligan":
            self.draw_mulligan()
        elif self.mode == "mulligan-bonus":
            self.draw_mulligan_bonus()
        elif self.selection_review:
            self.draw_effects()
            self.draw_selection_review()
        elif zoom_popup:
            # Old hits, floating damage and effects belong behind the picker.
            self.draw_effects()
            overlay.draw(self.mid, pygame.time.get_ticks())
            if self.mode == "prompt" and isinstance(overlay, DZ.SetupPicker) and not overlay.bench:
                self.review_button(overlay.done_rect, "Confirm")
            elif self.mode == "prompt" and isinstance(overlay, DZ.PrizePicker) and overlay.chosen is None:
                self.review_button(LIST_CONFIRM_RECT, "Confirm")
            elif self.stack and self.top()[2] == "stadium_action" and isinstance(overlay, DZ.CardView):
                if self.stadium_actions():
                    self.review_button(overlay.use_rect, "Use Stadium")
            elif self.stack and self.top()[2] == "play_hand" and isinstance(overlay, DZ.CardView):
                card = overlay.cards[overlay.index][0]
                legal = any(plays(a, card) for a in self.req.get("actions", []))
                if legal:
                    self.review_button(overlay.use_rect, "Play card")
        elif self.stack:
            self.draw_overlay(self.stack[-1][1], self.stack[-1][0])
        elif self.mode == "call" and self.menu:
            self.draw_call()
        elif self.mode in ("prompt", "bench", "call") and self.menu:
            self.draw_overlay(self.menu, self.mode)
        if not zoom_popup and not self.selection_review:
            self.draw_effects()
        review_kind = self.selection_review_kind()
        if review_kind and not self.selection_review:
            self.review_button(self.selection_review_rect(), "View Hand" if review_kind == "hand" else "View Board")
        if self.touch_confirmation:
            U.dim(self.mid, 180)
            title, _ = self.touch_confirmation
            U.gbc_help(self.mid, title, pygame.Rect(58, 172, 524, 126))
            self.review_button(TOUCH_CANCEL_RECT, "Cancel")
            self.review_button(TOUCH_CONFIRM_RECT, "Confirm")
        if self.mode == "result":
            self.draw_result()
        if self.intro:
            self.draw_intro()
        if self.outro is not None:
            k = min(1.0, (pygame.time.get_ticks() - self.outro) / float(OUTRO_MS))
            sh = pygame.Surface(self.layout.CANVAS)
            sh.set_alpha(int(255 * k))
            self.canvas.blit(sh, (0, 0))

    def draw_mulligan(self):
        U.dim(self.mid, 150)
        cur = self.menu.current
        if cur and cur.card:
            U.gbc_card(self.mid, cur.card, (20, 24))
        self.menu.draw(self.mid, pygame.Rect(276, 12, 356, 388), style="gbc")
        own = self.req["side"] == 0
        self.review_button(MULLIGAN_RECT, "Mulligan" if own else "Continue")
        U.gbc_help(self.mid, ("No Basic Pokemon! Shuffle this hand back and draw seven cards."
                             if own else "%s has no Basic Pokemon and must take a mulligan." % self.opp_name), BOTTOM)

    def draw_mulligan_bonus(self):
        U.dim(self.mid, 150)
        self.menu.draw(self.mid, pygame.Rect(276, 12, 356, 388), style="gbc")
        self.review_button(LIST_CONFIRM_RECT, "Confirm")
        U.gbc_help(self.mid, "Your opponent took more mulligans. Choose how many extra cards to draw.", BOTTOM)

    def dim_sides(self, alpha):
        """Darken the side columns behind a pop-up in the middle (the pop-up darkens its own part)."""
        if not self.layout.MID_X:
            return
        sh = pygame.Surface((self.layout.MID_X, self.layout.CANVAS[1]), pygame.SRCALPHA)
        sh.fill((0, 0, 0, alpha))
        self.canvas.blit(sh, (0, 0))
        self.canvas.blit(sh, (self.layout.MID_X + 640, 0))

    def fx_tick(self):
        if not self.fx:
            return None
        dt = pygame.time.get_ticks() - self.fx["t0"]
        return AFX.START + int(dt / (AFX.TICK_MS * max(SPEED, 0.01)))

    def draw_board(self):
        g = self.game
        self.play_draw_sounds()
        s = self.screen
        me, op = g.players
        rects = {}
        B.background(s, self.background)
        tick = self.fx_tick()
        st = self.fx["fx"].state(tick) if tick is not None else None
        rect = {0: self.layout.YOU_ACTIVE, 1: self.layout.OPP_ACTIVE}
        for side, off in DA.slide_offsets(self.anims, pygame.time.get_ticks()).items():
            rect[side] = rect[side].move(0, off)
        if st:
            att = self.fx["attacker"]
            rect[att] = rect[att].move(0, st["lunge"])
            rect[1 - att] = rect[1 - att].move(st["shake"], st["shake_y"])
        my_turn = self.mode == "turn" and not self.stack and not self.selection_review
        ready_powers = {a.target.id for a in self.available_powers()} if my_turn and not getattr(self, "aim", None) else set()
        # The card is temporarily in the engine discard while resolving its effect.
        flying = {id(a["card"]) for a in self.anims if a["kind"] == "tool_equip"
                  and 0 <= pygame.time.get_ticks() - a["t0"] < a["dur"]}
        # opponent
        B.plate(s, self.layout.OPP_PLATE, self.portrait, T.clean(self.opp_name).upper(), self.opp_title, (176, 40, 56))
        B.prizes(s, self.layout.OPP_PRIZES, len(op.prizes), getattr(g, "prize_count", PRIZES) - getattr(g, "prize_cut", {}).get(1, 0),
                 revealed=op.prizes if g.prizes_face_up else ())
        oh = self.layout.OPP_HAND
        B.panel(s, oh)
        if pixel_font.SIZE:
            B.label_fit(s, "HAND", B.R((oh.x+2,oh.y,31,oh.h)),color=B.LABEL)
        else:
            B.text(s, "HAND", (oh.x + 4, oh.y - 2), B.LABEL)
        for i in range(min(7, len(op.hand))):
            B.card_back(s, (oh.x + 34 + i * 5, oh.y + 2, 7, 9))
        if pixel_font.SIZE:
            B.label_fit(s,str(len(op.hand)), B.R((oh.right-15,oh.y,13,oh.h)), color=B.GOLD)
        else:
            B.text(s, str(len(op.hand)), (oh.right - 4, oh.y - 2), B.GOLD, right=True)
        B.bench(s, self.layout.OPP_BENCH, op.bench, rects)
        B.piles(s, self.layout.OPP_PILES, len(op.deck),
                [c for c in op.discard if id(c) not in flying] if flying else op.discard)
        # middle
        B.stadium(s, self.layout.OPP_STADIUM, g.stadium.card if g.stadium and g.stadium.owner == 1 else None,
                  compact=self.layout.compact)
        for side, p in ((1, op), (0, me)):
            m = p.active
            r = rect[side]
            if m is None:
                B.dotted(s, r)
                continue
            B.face(s, r, m.card, energies=m.energy_types, ex=bool(m.tool_count("pokemonEx")))
            if st and side != self.fx["attacker"]:
                self.fx["fx"].tint(s, r, st)
            rects[m.id] = r
            B.power_badge(s, r, m.card, m.id in ready_powers)
            card_px = B.R(r)
            hp_label = f"{m.hp_left}/{m.max_hp}"
            hp_font = U.F32 if self.layout.compact and U.F32.size(hp_label)[0] <= card_px.w - 26 else U.F24
            if pixel_font.SIZE:
                hp_font = hp_font.fit_width(hp_label, card_px.w-26, min_size=16)
            hp = hp_font.render(hp_label, False, (255, 226, 124))
            badge = pygame.Rect(0, 0, max(66, hp.get_width() + 10), 26 if hp_font is U.F32 else 22)
            if pixel_font.SIZE:
                badge.h=max(badge.h, hp.get_bounding_rect().h+6)
            badge.topright = (card_px.right - 8, card_px.top + 5)
            pygame.draw.rect(s, (26, 32, 57), badge)
            pygame.draw.rect(s, (132, 153, 214), badge, 2)
            ink = hp.get_bounding_rect()
            s.blit(hp, (badge.centerx - ink.centerx, badge.centery - ink.centery))
            if m.conditions():
                sx = r.x + 2 if self.layout.compact else (r.right + 4 if side == 1 else r.x - 53)
                sy = r.y + 31 if self.layout.compact else r.y + 20
                if self.layout.compact:
                    # A column of status chips cannot run across the compact bench, piles or Stadium.
                    for j, condition in enumerate(m.conditions()):
                        tag_w = r.w - 4
                        if sy + 11 * j + 11 > r.bottom - 4:
                            break
                        chip = pygame.Rect(sx, sy + j * 11, tag_w, 10)
                        name, col = B.STATUS.get(condition, (condition.upper(), (120, 120, 140)))
                        B.fill(s, chip, B.INK)
                        B.fill(s, chip.inflate(-2, -2), col)
                        B.label_fit(s, name, B.R(chip).inflate(-6, -2),
                                    fonts=(B.MID_FONT, B.COMPACT_FONT, B.SMALL_FONT), color=B.WHITE)
                else:
                    B.status_tags(s, sx, sy, m.conditions())
        cur = g.current
        if cur is not None and g.phase != "over":
            mine = cur.idx == 0
            B.turn_banner(s, self.layout.TURN_Y, max(1, g.turn), "YOUR TURN" if mine else T.clean(self.opp_name).upper(), mine)
        if my_turn:
            only_end = all(a.kind == "end" for a in self.req.get("actions", []))
            button(s, self.layout.END_BTN, "END TURN", self.cursor == ("end",) or (only_end and (pygame.time.get_ticks() // 450) % 2 == 0),
                   center_label=True)
            button(s, self.layout.FORFEIT_BTN, "FORFEIT", self.cursor == ("forfeit",),
                   center_label=True, danger=True)
        # you
        B.bench(s, self.layout.YOU_BENCH, me.bench, rects, ready_powers=ready_powers)
        B.piles(s, self.layout.YOU_PILES, len(me.deck),
                [c for c in me.discard if id(c) not in flying] if flying else me.discard)
        B.stadium(s, self.layout.YOU_STADIUM, g.stadium.card if g.stadium and g.stadium.owner == 0 else None,
                  compact=self.layout.compact)
        B.prizes(s, self.layout.YOU_PRIZES, len(me.prizes), getattr(g, "prize_count", PRIZES),
                 revealed=me.prizes if g.prizes_face_up else ())
        n = len(me.hand)
        lifted = None
        dragging = getattr(self, "drag", None) if my_turn else None
        # every card glides to its place (new cards, played cards, the one pointed at rising): smooth, not jumping
        alive = set()
        for i, c in enumerate(me.hand):
            r = self.hand_rect(i, n)
            alive.add(id(c))
            want = r
            if my_turn and self.cursor == ("hand", i):
                want = pygame.Rect((0, 0) + self.layout.LIFT_CARD)
                want.midbottom = (r.centerx, 286)
            cur = self.glide.get(id(c))
            if cur is None:
                cur = [float(want.x), float(want.y) + 30, float(want.w), float(want.h)]   # comes up from below
            for k, v in enumerate((want.x, want.y, want.w, want.h)):
                cur[k] += (v - cur[k]) * 0.35
            self.glide[id(c)] = cur
            if dragging and dragging["moved"] and dragging["card"] is c:
                continue
            if self.arriving.get(id(c), 0) > pygame.time.get_ticks():
                continue
            gr = pygame.Rect(round(cur[0]), round(cur[1]), round(cur[2]), round(cur[3]))
            if my_turn and self.cursor == ("hand", i):
                lifted = (gr, c)
                continue
            B.face(s, gr, c)
            B.power_badge(s, gr, c)
        for k in [k for k in self.glide if k not in alive]:
            del self.glide[k]
        if lifted:     # the card the hand points at comes up, bigger
            B.face(s, lifted[0], lifted[1])
            B.power_badge(s, lifted[0], lifted[1])
            select_glow(s, B.R(lifted[0]), pygame.time.get_ticks())
        # messages: what the hand points at, unless something just happened
        now = pygame.time.get_ticks()
        if my_turn and getattr(self, "aim", None):
            hint = T.clean("%s: choose a Pokemon. B: back" % T.card_name(self.aim["card"]))
            B.log_box(s, self.layout.LOG_BOX, B.wrap_mid(hint, self.layout.LOG_BOX.w - 8)[:3], (40, 40, 110))
        elif modifier := self.tool_notice_lines(now):
            B.log_box(s, self.layout.LOG_BOX, modifier, (50, 45, 103))
        elif my_turn and now - self.last_log > 2500:
            hint = self.target_hint(self.cursor)
            B.log_box(s, self.layout.LOG_BOX, B.wrap_mid(hint, self.layout.LOG_BOX.w - 8)[:3], (40, 40, 110))
        else:
            lines = []
            for msg in self.ticker[-2:]:
                lines += B.wrap_mid(msg, self.layout.LOG_BOX.w - 8)
            B.log_box(s, self.layout.LOG_BOX, lines[-3:])
        B.plate(s, self.layout.YOU_PLATE, self.my_portrait, "YOU", "", (40, 80, 200))
        # attack effect sprites over everything on the board
        if st:
            att = self.fx["attacker"]
            self.fx["fx"].draw(s, tick, rect[1 - att], rect[att])
        using = {id(a["card"]) for a in self.anims if a["kind"] == "tool_used"
                 and 0 <= now - a["t0"] < a["dur"]}
        for p in (op, me):
            for mon in g.all_mons(p):
                if mon.id in rects and mon.tools:
                    DA.draw_equipment(s, B.R(rects[mon.id]), mon.tools, using)
        if my_turn and getattr(self, "aim", None):     # where the card can go: each one framed, breathing
            k = 0.5 + 0.5 * math.sin(now / 160.0)
            for key, r in self.targets():
                if key != self.cursor:
                    pygame.draw.rect(s, (120 + int(100 * k), 200, 255), B.R(r).inflate(8, 8), 3, border_radius=5)
        if my_turn:
            cr = self.cursor_rect()
            if cr is not None:
                bob = int(abs(math.sin(now / 180.0)) * 5)
                if self.cursor[0] == "hand":
                    cr = pygame.Rect((0, 0) + self.layout.LIFT_CARD)
                    cr.midbottom = (self.hand_rect(self.cursor[1], n).centerx, 286)
                sr = B.R(cr)
                if self.ptr is None:
                    self.ptr = [float(sr.x), float(sr.y), float(sr.w), float(sr.h)]
                for k, v in enumerate((sr.x, sr.y, sr.w, sr.h)):
                    self.ptr[k] += (v - self.ptr[k]) * 0.4
                sr = pygame.Rect(round(self.ptr[0]), round(self.ptr[1]), round(self.ptr[2]), round(self.ptr[3]))
                if self.cursor[0] not in ("hand", "end", "menu"):
                    select_glow(s, sr, now)
                if sr.centery < B.MID * B.Z - 40:      # cards at the top: the finger points up at them from below
                    B.pointer(s, (sr.centerx, sr.bottom + 2 + bob), down=False)
                else:
                    B.pointer(s, (sr.centerx, sr.y - 2 - bob), down=True)
        if my_turn:
            self.draw_drag(s)
        self.mon_rects = {k: B.R(v) for k, v in rects.items()}

    def draw_overlay(self, menu, kind):
        s = self.mid
        if menu.font is not U.F16:
            menu.row_h = max(menu.row_h, 44)        # bigger rows, easier to read and to tap (user, 2026-12-16)
        U.dim(s, 120)
        cur = menu.current
        card = cur.card if cur else None
        if card is not None:
            U.gbc_card(s, card, (20, 24))
            m = cur.mon
            if m is not None:
                if m.damage:
                    B.num_pill(s, (122, 22), "-%d" % m.damage)
                if m.energy_types and not (kind == "prompt" and self.req["prompt"].title == "prompt.promote.title"):
                    B.energy_tags(s, 10, 170, m.energy_types, 10)
                if m.conditions():
                    B.status_tags(s, 10, 146, m.conditions())
        confirm = kind in ("prompt", "hand", "attack", "pick_act", "monact", "resign")
        if self.layout.compact and kind == "view" and menu.title == "Duel log":
            list_rect = pygame.Rect(20, 12, 600, 432)
        elif card is not None or confirm or kind in ("hand", "check", "view", "discard", "attack"):
            list_rect = pygame.Rect(276, 12, 356, 388 if self.selection_review_kind() else 432)
        else:
            h = min(380, menu.gbc_height(420)) if self.selection_review_kind() else menu.gbc_height(420)
            list_rect = pygame.Rect(110, max(12, ((400 if self.selection_review_kind() else 440) - h) // 2), 420, h)
        menu.draw(s, list_rect, style="gbc")
        if confirm:
            self.review_button(LIST_CONFIRM_RECT, "Confirm")
            if menu.cancel:
                self.review_button(LIST_BACK_RECT, "Back")
        help_text = cur.help if cur else ""
        if kind == "hand" and cur and cur.value:
            c = cur.value[1]
            if not any(plays(a, c) for a in self.req.get("actions", [])):
                help_text = self.why_not(c) + help_text
        if not help_text:
            help_text = "What will you do?"   # no button letters in the UI (user's rule)
        if kind == "prompt" and self.req["prompt"].title == "prompt.promote.title" and cur and cur.mon is not None:
            self.draw_promote_stats(s, cur.mon)
        else:
            U.gbc_help(s, help_text, BOTTOM)

    def draw_promote_stats(self, s, mon):
        """A text-free readout for the Pokemon selected to replace the Active."""
        r = pygame.Rect(BOTTOM)
        outer, rim, base, inset = (17, 20, 43), (89, 103, 158), (32, 41, 76), (22, 28, 54)
        edge = (143, 166, 223)
        pygame.draw.rect(s, outer, r)
        panel = r.inflate(-8, -8)
        pygame.draw.rect(s, rim, panel, 2)
        s.fill(base, panel.inflate(-4, -4))
        s.fill(edge, (panel.left + 4, panel.top + 4, panel.width - 8, 2))
        left = pygame.Rect(r.x + 17, r.y + 23, 268, r.h - 46)
        right = pygame.Rect(left.right + 10, left.y, r.right - left.right - 27, left.h)
        for slot in (left, right):
            s.fill(inset, slot)
            pygame.draw.rect(s, rim, slot, 2)

        B.hp_box(s, mon.hp_left, mon.max_hp,
                 center=(left.centerx // B.Z, left.centery // B.Z),
                 max_w=left.width // B.Z - 12)

        groups = B.energy_counts(mon.energy_types)
        if not groups:
            cx, cy = right.center
            pygame.draw.circle(s, (118, 131, 173), (cx, cy), 13, 2)
            pygame.draw.line(s, (118, 131, 173), (cx - 8, cy + 8), (cx + 8, cy - 8), 2)
            return

        # One symbol per type, followed by its count only when it is repeated.
        font = U.F24 if len(groups) <= 4 else U.F16
        size = 28 if len(groups) <= 4 else 20
        items = [(typ, font.render(f"{n}x", False, (255, 237, 179)) if n > 1 else None)
                 for typ, n in groups]
        rows = [[]]
        widths = [0]
        for typ, label in items:
            w = size + (label.get_width() + 4 if label is not None else 0)
            gap = 14 if rows[-1] else 0
            if widths[-1] + gap + w > right.width - 16:
                rows.append([])
                widths.append(0)
                gap = 0
            rows[-1].append((typ, label, w))
            widths[-1] += gap + w
        for i, row in enumerate(rows):
            y = right.centery + (2 * i - len(rows) + 1) * (size + 4) // 2
            x = right.centerx - widths[i] // 2
            for typ, label, w in row:
                s.blit(U.energy_icon(typ, size), (x, y - size // 2))
                if label is not None:
                    s.blit(label, label.get_rect(midleft=(x + size + 4, y)))
                x += w + 14

    def draw_effects(self):
        s = self.screen
        now = pygame.time.get_ticks()
        DA.draw(s, self.anims, now)
        if self.game and self.power_pulses:
            self.power_pulses = {uid: t for uid, t in self.power_pulses.items() if now - t < 1350}
            for mon in self.game.all_mons(self.game.players[0]):
                started = self.power_pulses.get(mon.card.uid)
                rect = self.mon_rects.get(mon.id)
                if started is not None and rect is not None:
                    AFX.draw_support(s, rect, "setup", (now - started) / 1350)
        if self.support_fx:
            fx = self.support_fx
            r = self.mon_rects.get(fx["mon"])
            k = (now - fx["t0"]) / fx["dur"]
            if r is not None and 0 <= k < 1:
                AFX.draw_support(s, r, fx["kind"], k)
        if self.hero:
            self.hero.draw(self.mid, now)
        if self.callouts and not self.coin and not self.hero and not self.banner:
            self.draw_callout(now)
        if self.power_toasts and not (self.coin or self.hero or self.banner or self.stack or self.zoom or self.notice):
            self.draw_power_toast(now)
        if self.speech:
            self.draw_speech(now)
        m = self.mid
        if self.zoom:
            U.dim(s if expanded() else m, 120)
            U.gbc_card(m, self.zoom["card"], (200, 36))
            if "t0" in self.zoom:
                DA.shine(m, pygame.Rect(200, 36, 240, 330), (now - self.zoom["t0"]) / (700 * max(SPEED, 0.01)))
            U.gbc_help(m, self.zoom["label"], (40, 384, 560, 60))
        for b in list(self.boosts):
            dt = now - b["t0"]
            if dt > 1000:
                self.boosts.remove(b)
                continue
            r = self.mon_rects.get(b["mon"])
            if not r:
                continue
            k = dt / 1000.0
            ring = pygame.Surface((r.w + 200, r.h + 200), pygame.SRCALPHA)
            c = (ring.get_width() // 2, ring.get_height() // 2)
            for i in range(3):
                rk = (k * 1.6 - i * 0.18)
                if 0 < rk < 1:
                    pygame.draw.ellipse(ring, b["col"] + (int(220 * (1 - rk)),),
                                        pygame.Rect(0, 0, int(r.w + 160 * rk), int(r.h + 160 * rk)).move(
                                            c[0] - int(r.w + 160 * rk) // 2, c[1] - int(r.h + 160 * rk) // 2), 6)
            s.blit(ring, (r.centerx - c[0], r.centery - c[1]))
            if dt < 300 and (dt // 60) % 2 == 0:
                fl = pygame.Surface(r.size, pygame.SRCALPHA)
                fl.fill(b["col"] + (110,))
                s.blit(fl, r.topleft)
            pop = DZ.ease_back(min(1.0, dt / 250.0))
            img = U.F32.render(b["text"], False, (255, 240, 120))
            img = pygame.transform.scale(img, (max(1, int(img.get_width() * 1.3 * pop)), max(1, int(img.get_height() * 1.3 * pop))))
            ink = U.F32.render(b["text"], False, (40, 10, 0))
            ink = pygame.transform.scale(ink, img.get_size())
            pos = img.get_rect(center=(r.centerx, r.centery - 30 - dt // 20))
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                s.blit(ink, pos.move(dx, dy))
            s.blit(img, pos)
        for h in list(self.hits):
            dt = now - h["t0"]
            if dt > 700:
                self.hits.remove(h)
                continue
            r = self.mon_rects.get(h["mon"])
            if not r:
                continue
            if dt < 250 and (dt // 60) % 2 == 0:
                fl = pygame.Surface(r.size, pygame.SRCALPHA)
                fl.fill((255, 60, 60, 140) if h["n"] else (255, 255, 255, 120))
                s.blit(fl, r.topleft)
            label = ("-%d" % h["n"]) if h["n"] else ("Miss" if "miss" in h["notes"] else "0")
            U.text(s, label, (r.centerx, r.centery - 20 - dt // 25), U.F32, (255, 230, 80), center=True, shadow=U.BLACK)
        m = self.mid
        if self.banner:
            b = self.banner
            sub_font = U.F32 if self.layout.compact else U.F24
            sub = U.wrap(b.get("sub") or "", sub_font, 560)
            if self.layout.compact and len(sub) > 5:
                sub_font = U.F24
                sub = U.wrap(b.get("sub") or "", sub_font, 560)
            sub = sub[:(8 if self.layout.compact else 4)]
            line_h = 36 if sub_font is U.F32 else 26
            w = max([U.F32.size(b["text"])[0]] + [sub_font.size(x)[0] for x in sub]) + 60
            r = pygame.Rect(0, 0, min(620, w), 60 + line_h * len(sub) + (6 if sub else 0))
            r.center = (320, 226)
            U.box(m, r)
            U.text(m, U.fit(b["text"], U.F32, 590), (320, r.y + 12), U.F32, U.BLACK, center=True)
            for i, line in enumerate(sub):
                U.text(m, line, (320, r.y + 50 + i * line_h), sub_font, (40, 40, 110), center=True)
        if self.coin:
            self.draw_coin(now)
        if self.notice:
            U.dim(s, 90)
            U.gbc_help(m, self.notice["text"], (40, 196, 560, 150))

    def draw_power_toast(self, now):
        toast = self.power_toasts[0]
        if toast[3] is None:
            toast[3] = now
        if now - toast[3] >= 3400:
            self.power_toasts.pop(0)
            return
        name, power, how, _ = toast
        r = pygame.Rect(81, 8, 478, 90)
        DZ.pill(self.mid, r, (46, 24, 82), (248, 205, 87), 3)
        U.text(self.mid, U.fit("POKEMON POWER  /  " + name, U.F24, 449),
               (r.centerx, r.y + 5), U.F24, (248, 205, 87), center=True)
        U.text(self.mid, U.fit(power + "  /  " + how, U.F32, 449),
               (r.centerx, r.y + 27), U.F32, (248, 248, 240), center=True)
        hint = "Select the Pokemon or press X for powers" if how == "Manual" else "Automatic: no button needed"
        U.text(self.mid, U.fit(hint, U.F24, 449), (r.centerx, r.y + 60), U.F24, (215, 199, 250), center=True)

    def draw_callout(self, now):
        """What an effect just did, in a box over the board: one at a time, each long enough to read."""
        c = self.callouts[0]
        if c["t0"] is None:
            c["t0"] = now
            audio.sfx("move")
        dur = CALLOUT_SECS * 1000 * max(SPEED, 0.5)
        dt = now - c["t0"]
        if dt > dur:
            self.callouts.pop(0)
            return
        s = self.mid
        font = U.F32 if self.layout.compact else U.F24
        lines = U.wrap(c["text"], font, 540)
        if self.layout.compact and len(lines) > 6:
            font = U.F24
            lines = U.wrap(c["text"], font, 540)
        line_h = 36 if font is U.F32 else 28
        if pixel_font.SIZE:
            line_h=max(line_h, font.get_height()+4)
        lines = lines[:(9 if self.layout.compact else 3)]
        h = 24 + line_h * len(lines)
        r = pygame.Rect(0, 0, max(font.size(x)[0] for x in lines) + 48, h)
        slide = DZ.ease_back(dt / 220.0)
        r.center = (320, 236 - int((1 - slide) * 40))
        fade = min(1.0, (dur - dt) / 200.0)
        box = pygame.Surface(r.inflate(8, 8).size, pygame.SRCALPHA)
        pygame.draw.rect(box, (8, 16, 32, int(235 * fade)), box.get_rect(), border_radius=10)
        pygame.draw.rect(box, (248, 200, 48, int(255 * fade)), box.get_rect(), 3, border_radius=10)
        s.blit(box, r.inflate(8, 8).topleft)
        if fade > 0.3:
            for i, line in enumerate(lines):
                U.text(s, line, (r.centerx, r.y + 12 + i * line_h), font, (248, 248, 240), center=True, shadow=U.BLACK)

    # ------------------------------------------------------------ the coin (TCG Legacy's coin screen, a 3D coin)
    def coin_stage(self, now, title, detail=""):
        """The coin screen's backdrop: the board darkened, a spotlight on a round table, and a ribbon
        across the top with what the coin decides."""
        s = self.mid
        full = self.canvas if expanded() else s
        U.dim(full, 170)
        size = full.get_size()
        if not hasattr(self, "_spot") or self._spot.get_size() != size:
            spot = pygame.Surface(size, pygame.SRCALPHA)
            cx = size[0] // 2
            radius = 300  # local spotlight, unchanged at every aspect
            for r in range(radius, 0, -6):
                a = int(70 * (1 - r / float(radius)))
                pygame.draw.ellipse(spot, (255, 236, 170, a), pygame.Rect(cx - r, 300 - int(r * 0.8), r * 2, int(r * 1.6)))
            self._spot = spot
        full.blit(self._spot, (0, 0))
        table = pygame.Rect(0, 0, 360, 84)
        table.center = (320, 372)
        pygame.draw.ellipse(s, (10, 14, 34), table.move(0, 10))
        pygame.draw.ellipse(s, (36, 44, 92), table)
        pygame.draw.ellipse(s, (232, 184, 60), table, 3)
        pygame.draw.ellipse(s, (60, 72, 140), table.inflate(-60, -24), 2)
        # the ribbon
        rib = pygame.Rect(24, 16, 592, 96 if detail else 70)
        pygame.draw.rect(s, (8, 16, 32), rib.move(0, 5), border_radius=12)
        pygame.draw.rect(s, (28, 34, 74), rib, border_radius=12)
        pygame.draw.rect(s, (232, 184, 60), rib, 3, border_radius=12)
        tag = pygame.Rect(0, 0, 150, 26)
        tag.midtop = (320, rib.y - 10)
        pygame.draw.rect(s, (200, 40, 56), tag, border_radius=8)
        pygame.draw.rect(s, (255, 220, 120), tag, 2, border_radius=8)
        U.text(s, "COIN FLIP", (320, tag.y + 1), U.F24, (255, 246, 220), center=True, shadow=(60, 0, 10))
        U.text(s, U.fit(title, U.F32, rib.w - 30), (320, rib.y + 18), U.F32, (255, 255, 255), center=True,
               shadow=(0, 0, 0))
        if detail:
            U.text(s, U.fit(detail, U.F24, rib.w - 30), (320, rib.y + 56), U.F24, (190, 200, 240), center=True)
        return table

    def coin_plates(self, now, heads_txt, tails_txt, landed, heads, t_land):
        """Heads and Tails side by side, each with what it does; the winner lights up when the coin lands."""
        s = self.mid
        for k, (side, txt) in enumerate((("Heads", heads_txt), ("Tails", tails_txt))):
            r = pygame.Rect(36 + k * 292, 446, 276, 92)
            won = landed and ((k == 0) == heads)
            lost = landed and not won
            if won:
                glow = 3 + int(3 * abs(math.sin(now / 160.0)))
                pygame.draw.rect(s, (255, 220, 90), r.inflate(glow * 2, glow * 2), border_radius=16)
            pygame.draw.rect(s, (8, 16, 32), r.move(0, 4), border_radius=14)
            pygame.draw.rect(s, (54, 46, 20) if won else ((26, 28, 44) if lost else (30, 36, 78)), r, border_radius=14)
            pygame.draw.rect(s, (232, 184, 60) if not lost else (70, 74, 100), r, 3, border_radius=14)
            coin3d.draw(s, (r.x + 40, r.centery), 26, 0.0 if k == 0 else math.pi, glint=(now / 1500.0) % 1)
            if lost:
                dark = pygame.Surface((56, 56), pygame.SRCALPHA)
                pygame.draw.circle(dark, (10, 12, 24, 150), (28, 28), 27)
                s.blit(dark, (r.x + 12, r.centery - 28))
            col = (255, 230, 120) if won else ((110, 112, 140) if lost else (255, 255, 255))
            U.text(s, side.upper(), (r.x + 80, r.y + 10), U.F32, col, shadow=(0, 0, 0))
            if txt:
                lines = U.wrap(txt, U.F24, r.w - 92)[:2]
                for i, line in enumerate(lines):
                    U.text(s, line, (r.x + 80, r.y + 44 + i * 22), U.F24, (220, 224, 244) if not lost else (110, 112, 140))

    def draw_call(self):
        """Calling the first toss: the coin turns slowly on the table; Heads or Tails below it."""
        now = pygame.time.get_ticks()
        table = self.coin_stage(now, "Who goes first? Call it!", "")
        t = (now - getattr(self, "call_t0", now)) / 1000.0
        bob = math.sin(t * 2.2) * 8
        coin3d.shadow(self.mid, (320, table.centery + 4), 70, 70 + bob)
        coin3d.draw(self.mid, (320, int(250 + bob)), 70, t * 1.6, tilt=math.sin(t) * 8, glint=(t * 0.4) % 1)
        h = self.menu.gbc_height(260)
        self.menu.draw(self.mid, pygame.Rect(190, 440, 260, h), style="gbc")

    def draw_coin(self, now):
        s = self.mid
        c = self.coin
        t = (now - c["t0"]) / 1000.0
        table = self.coin_stage(now, c["title"], c["detail"])
        landed = t >= COIN_TOSS
        ground = table.centery - 6
        cx = 320
        radius = 72
        # the toss: up, spinning end over end, down onto the table, a little bounce
        k = min(1.0, t / COIN_TOSS)
        height = 165 * 4 * k * (1 - k)
        turns = 8 if c["heads"] else 9                   # half turns: even ends on heads, odd on tails
        ang = (1 - (1 - k) ** 1.6) * turns * math.pi       # fast off the thumb, slowing as it falls
        tilt = math.sin(k * 9) * 14 * (1 - k)
        if landed:
            b = t - COIN_TOSS
            height = 22 * max(0.0, math.sin(min(b, 0.26) / 0.26 * math.pi)) if b < 0.26 else 0
            ang = turns * math.pi + (math.sin(b * 30) * 0.25 * max(0.0, 1 - b / 0.4) if b < 0.4 else 0)
            tilt = 0
            if not c["landed"]:
                c["landed"] = True
        cy = ground - int(radius * 0.55) - int(height)
        if landed:                                       # rays behind the coin and sparkles
            b = t - COIN_TOSS
            grow = min(1.0, b / 0.3)
            full = self.canvas if expanded() else s
            rays = pygame.Surface(full.get_size(), pygame.SRCALPHA)
            fx = full.get_width() // 2
            col = (255, 220, 90) if c["heads"] else (170, 190, 255)
            for i in range(14):
                a = now / 900.0 + i * math.tau / 14
                L = 240 * grow
                pts = [(fx, cy), (fx + L * math.cos(a - 0.09), cy + L * math.sin(a - 0.09)),
                       (fx + L * math.cos(a + 0.09), cy + L * math.sin(a + 0.09))]
                pygame.draw.polygon(rays, col + (int(70 * grow),), pts)
            full.blit(rays, (0, 0))
            for i in range(10):
                a = i * 2.4 + b * 2
                d = 60 + 120 * min(1.0, b / 0.6) + (i % 3) * 12
                px, py = cx + d * math.cos(a), cy + d * math.sin(a) * 0.7
                tw = 2 + int(3 * abs(math.sin(now / 90.0 + i)))
                pygame.draw.line(s, (255, 255, 230), (px - tw * 2, py), (px + tw * 2, py), 2)
                pygame.draw.line(s, (255, 255, 230), (px, py - tw * 2), (px, py + tw * 2), 2)
        coin3d.shadow(s, (cx, ground + 6), radius, height)
        coin3d.draw(s, (cx, cy), radius, ang, tilt=tilt, glint=(now / 1300.0) % 1)
        if landed:
            b = t - COIN_TOSS
            pop = DZ.ease_back(min(1.0, b / 0.25))
            word = "HEADS!" if c["heads"] else "TAILS!"
            img = U.F40.render(word, False, (255, 230, 80) if c["heads"] else (200, 214, 255))
            img = pygame.transform.scale(img, (max(1, int(img.get_width() * 1.6 * pop)), max(1, int(img.get_height() * 1.6 * pop))))
            ink = U.F40.render(word, False, (20, 10, 0))
            ink = pygame.transform.scale(ink, img.get_size())
            pos = img.get_rect(center=(cx, 148 if c["detail"] else 140))
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 4), (3, 4)):
                s.blit(ink, pos.move(dx, dy))
            s.blit(img, pos)
        self.coin_plates(now, c["h"], c["t"], landed and (t - COIN_TOSS) >= 0.15, c["heads"], COIN_TOSS)
        if landed and c["label"] and not (c["h"] or c["t"]) and (t - COIN_TOSS) >= COIN_SAY * max(SPEED, 0.5):
            U.text(s, U.fit(c["label"], U.F24, 600), (cx, 420), U.F24, U.WHITE, center=True, shadow=U.BLACK)

    def draw_intro(self):
        """The duel's start: from black, two plates slam in, the opponent from the right and you from the
        left, VS bursts between them, and they slide away to show the board."""
        s = self.canvas
        now = pygame.time.get_ticks()
        t = (now - self.intro["t0"]) / float(INTRO_MS)
        W, H = self.layout.CANVAS
        IN, OUT = 0.22, 0.82
        if t < IN:
            k = DZ.ease_back(t / IN)
        elif t > OUT:
            k = 1 - DZ.ease_out((t - OUT) / (1 - OUT))
        else:
            k = 1.0
        back = pygame.Surface(self.layout.CANVAS)
        back.fill((6, 8, 20))
        back.set_alpha(int(255 * min(1.0, k * 1.2)) if t > OUT else 255)
        s.blit(back, (0, 0))
        if t <= OUT:                                     # speed lines behind
            for i in range(26):
                y = (i * 47 + int(now * 0.9)) % H
                L = 120 + (i * 37) % 260
                x = (i * 131 + int(now * 1.6)) % (W + L) - L
                pygame.draw.line(s, (40, 50, 110), (x, y), (x + L, y), 2)
        if IN * 0.8 < t < OUT + 0.05:                      # the glow, behind the plates (user, 2026-12-16)
            pop = DZ.ease_back(min(1.0, (t - IN * 0.8) / 0.12))
            c = (W // 2, H // 2)
            ray = pygame.Surface(self.layout.CANVAS, pygame.SRCALPHA)
            for i in range(12):
                a = now / 400.0 + i * math.tau / 12
                pts = [c, (c[0] + 700 * math.cos(a - 0.08), c[1] + 700 * math.sin(a - 0.08)),
                       (c[0] + 700 * math.cos(a + 0.08), c[1] + 700 * math.sin(a + 0.08))]
                pygame.draw.polygon(ray, (255, 220, 120, int(50 * max(0.0, pop))), pts)
            s.blit(ray, (0, 0))
        for side in (1, 0):
            top = side == 1
            col = (176, 40, 56) if top else (40, 80, 200)
            off = int((1 - k) * (W + 200)) * (1 if top else -1)
            band = pygame.Surface((W + 200, 190), pygame.SRCALPHA)
            pygame.draw.polygon(band, col + (255,), [(60, 0), (W + 200, 0), (W + 140, 190), (0, 190)])
            pygame.draw.polygon(band, (255, 220, 120, 255), [(60, 0), (W + 200, 0), (W + 140, 190), (0, 190)], 5)
            y = 70 if top else H - 260
            s.blit(band, (-100 + off, y))
            face = self.portrait if top else self.my_portrait
            img = B.native_portrait(face)
            px = (W - 330 if top else 130) + off
            slot = pygame.Rect(px, y + 15, 160, 160)
            # A 48px GBC portrait fills a 144px inset at clean 3x. Draw the
            # border around that exact inset, never stretch 48 pixels to 160.
            frame = pygame.Rect(0, 0, 144, 144)
            frame.center = slot.center
            pygame.draw.rect(s, (8, 16, 32), frame.inflate(10, 10))
            pygame.draw.rect(s, (255, 220, 120), frame.inflate(6, 6))
            pygame.draw.rect(s, (8, 16, 32), frame)
            sprite = getattr(self, "intro_sprite", None) if top else None
            if sprite is not None:
                # A colored backdrop makes the original sprite readable, rather than a dark silhouette.
                pygame.draw.rect(s, (104, 51, 83), frame)
                pygame.draw.rect(s, (131, 65, 99), frame.inflate(-12, -12))
                base = frame.bottom - 16
                pygame.draw.ellipse(s, (92, 45, 69), (frame.centerx - 44, base - 10, 88, 16))
                s.blit(sprite, sprite.get_rect(midbottom=(frame.centerx, base)))
            elif img is not None:
                s.blit(pygame.transform.scale(img, frame.size), frame.topleft)
            name = T.clean(self.opp_name).upper() if top else "YOU"
            sub = self.opp_title if top else "CHALLENGER"
            tx = slot.x - 40 if top else slot.right + 40
            available = (tx - off if top else W - tx + off) - 22
            font, lines = U.name_lines(name, (U.F40, U.F32, U.F24, U.F16), available, scale=2)
            line_height = font.get_height() * 2
            step = max(26, round(line_height * .62))
            r = None
            for i, line in enumerate(lines):
                img_n = pygame.transform.scale2x(U.render(line, font, U.WHITE))
                ink = pygame.transform.scale2x(U.render(line, font, (8, 8, 20)))
                cy = y + 80 + i * step - (len(lines) - 1) * step // 2
                r = img_n.get_rect(midright=(tx, cy)) if top else img_n.get_rect(midleft=(tx, cy))
                s.blit(ink, r.move(4, 4))
                s.blit(img_n, r)
            if sub and r is not None:
                font = U.F32 if U.F32.size(sub)[0] + 3 <= available else U.F24
                U.text(s, U.fit(sub, font, available - 3), (tx, r.bottom + (4 if len(lines) == 1 else -4)),
                       font, (255, 220, 120), right=top, shadow=(0, 0, 0))
        if IN * 0.8 < t < OUT + 0.05:                      # VS
            v = min(1.0, (t - IN * 0.8) / 0.12)
            pop = DZ.ease_back(v)
            img = U.F40.render("VS", False, (255, 230, 80))
            ink = U.F40.render("VS", False, (120, 20, 20))
            # Keep the VS outline inside the gap between portraits, including near peak bounce.
            scale = min(4 * pop, max(1, H - 486) / max(1, img.get_height()))
            size = (max(1, int(img.get_width() * scale)), max(1, int(img.get_height() * scale)))
            img, ink = pygame.transform.scale(img, size), pygame.transform.scale(ink, size)
            c = (W // 2, H // 2)
            for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 6), (5, 6)):
                s.blit(ink, ink.get_rect(center=(c[0] + dx, c[1] + dy)))
            s.blit(img, img.get_rect(center=c))

    def draw_result(self):
        """Win: gold rays, confetti and a big VICTORY!; lose: a quiet blue DEFEAT. Then the reason, and a tap
        goes on (after a moment, so the last press doesn't skip it)."""
        s = self.mid
        now = pygame.time.get_ticks()
        t = (now - (self.result_t0 or now)) / 1000.0
        stage = self.canvas if expanded() else s
        if self.result == "error":
            U.dim(stage, 150)
            r = pygame.Rect(70, 160, 500, 220)
            B.panel(s, (r.x // 2, r.y // 2, r.w // 2, r.h // 2))
            B.text(s, "The duel stopped", (160, r.y // 2 + 8), B.RED, shadow=B.INK, center=True)
            for i, line in enumerate(U.wrap(self.error or "", B.SMALL_FONT, 460)[:6]):
                B.text(s, line, (r.x // 2 + 10, r.y // 2 + 30 + i * 9), small=True)
            return
        win = self.result == "win"
        U.dim(stage, min(190, int(t * 500)))
        cx, cy = 320, 210
        grow = min(1.0, t / 0.45)
        col = (255, 214, 80) if win else ((120, 140, 220) if self.result == "lose" else (220, 220, 230))
        # the rays and the confetti over the whole wide screen, not just the middle (user, 2026-12-17)
        full = self.canvas
        fw, fh = full.get_size()
        fcx = self.layout.MID_X + cx
        rays = pygame.Surface((fw, fh), pygame.SRCALPHA)
        n = 22 if win else 12
        for i in range(n):
            a = now / (1400.0 if win else 3000.0) + i * math.tau / n
            L = 760 * grow
            pts = [(fcx, cy), (fcx + L * math.cos(a - 0.06), cy + L * math.sin(a - 0.06)),
                   (fcx + L * math.cos(a + 0.06), cy + L * math.sin(a + 0.06))]
            pygame.draw.polygon(rays, col + (int((60 if win else 30) * grow),), pts)
        full.blit(rays, (0, 0))
        if win:                                          # confetti falling
            import random as _r
            rng = _r.Random(7)
            for i in range(110):
                x0 = rng.randrange(0, fw)
                sp = rng.uniform(90, 200)
                y = (rng.uniform(-600, 0) + t * sp) % (fh + 64) - 40
                x = x0 + 18 * math.sin(t * 2 + i)
                c = rng.choice([(255, 90, 90), (90, 200, 255), (255, 220, 80), (130, 230, 120), (240, 130, 255)])
                w = 4 + int(4 * abs(math.sin(t * 6 + i)))
                pygame.draw.rect(full, c, (int(x), int(y), w, 9))
        # Victory and Defeat both belong to the player; leave the draw unchanged.
        face = self.my_portrait if self.result in ("win", "lose") else self.portrait
        img = B.native_portrait(face)
        mr = pygame.Rect(0, 0, 132, 132)
        mr.center = (cx, cy - 10)
        pop = DZ.ease_back(min(1.0, t / 0.35))
        if pop > 0.05:
            ring = pygame.Surface((180, 180), pygame.SRCALPHA)
            pygame.draw.circle(ring, (8, 16, 32), (90, 90), 88)
            pygame.draw.circle(ring, col, (90, 90), 84)
            pygame.draw.circle(ring, (255, 250, 220) if win else (60, 70, 120), (90, 90), 84, 4)
            pygame.draw.circle(ring, (20, 24, 50), (90, 90), 70)
            if img is not None:
                portrait = pygame.transform.scale(img, (120, 120)).convert_alpha()
                if self.result in ("win", "lose"):
                    # Continue the hero's own background all the way to the
                    # round rim, keeping the 120px portrait at its old scale.
                    pic = pygame.Surface((140, 140), pygame.SRCALPHA)
                    pic.fill(img.get_at((0, 0)))
                    pic.blit(portrait, (10, 10))
                    mask = pygame.Surface(pic.get_size(), pygame.SRCALPHA)
                    pygame.draw.circle(mask, (255, 255, 255, 255), (70, 70), 70)
                    pic.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                    ring.blit(pic, (20, 20))
                else:
                    mask = pygame.Surface(portrait.get_size(), pygame.SRCALPHA)
                    pygame.draw.circle(mask, (255, 255, 255, 255), (60, 60), 66)
                    portrait.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                    ring.blit(portrait, (30, 30))
            sz = max(1, int(180 * pop))
            ring = pygame.transform.smoothscale(ring, (sz, sz))
            s.blit(ring, ring.get_rect(center=mr.center))
        # the word
        word = {"win": "VICTORY!", "lose": "DEFEAT", "draw": "DRAW"}[self.result]
        k = DZ.ease_back(min(1.0, max(0.0, (t - 0.2) / 0.35)))
        if k > 0:
            img = U.F40.render(word, False, (255, 236, 120) if win else (200, 210, 255))
            ink = U.F40.render(word, False, (60, 20, 0) if win else (10, 14, 40))
            size = (max(1, int(img.get_width() * 2.4 * k)), max(1, int(img.get_height() * 2.4 * k)))
            img, ink = pygame.transform.scale(img, size), pygame.transform.scale(ink, size)
            pos = img.get_rect(center=(cx, cy + 118))
            for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 5), (4, 5)):
                s.blit(ink, pos.move(dx, dy))
            s.blit(img, pos)
        g = self.game
        if g and g.win_reason and t > 0.6:
            key, params = g.win_reason
            reason = "You forfeited." if key == "reason.resign" else T.t(key, params)
            if key == "reason.resign" and params.get("coins"):
                cost = params["coins"]
                reason += " Lost %d coin%s." % (cost, "" if cost == 1 else "s")
            for i, line in enumerate(U.wrap(T.clean(reason), U.F24, 540)[:2]):
                U.text(s, line, (cx, cy + 172 + i * 26), U.F24, (235, 238, 255), center=True, shadow=(0, 0, 0))
        if t > 0.9 and (now // 500) % 2 == 0:
            U.text(s, "Tap to continue", (cx, 524), U.F24, (255, 220, 120), center=True, shadow=(0, 0, 0))


def select_glow(s, r, now):
    """What the hand points at: a thick gold frame with a soft pulsing glow (user, 2026-12-16: 'too thin')."""
    pulse = (math.sin(now / 170.0) + 1) / 2
    pygame.draw.rect(s, (8, 16, 32), r.inflate(14, 14), 3, border_radius=6)
    pygame.draw.rect(s, (255, 214 + int(36 * pulse), 90 + int(120 * pulse)), r.inflate(10, 10), 5, border_radius=5)

_COIN = {}


def coin_face(heads):
    """assets/coin/coin_heads.png and coin_tails.png (126x126, the coin seen face on); None when
    the file is not there, and the coin is drawn in code."""
    key = "heads" if heads else "tails"
    if key not in _COIN:
        path = os.path.join("assets", "coin", "coin_%s.png" % key)
        try:
            _COIN[key] = pygame.image.load(path).convert_alpha() if os.path.exists(path) else None
        except pygame.error:
            _COIN[key] = None
    return _COIN[key]


def star_points(cx, cy, r1, r2, n=5):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = -math.pi / 2 + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts
