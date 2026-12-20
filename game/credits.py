"""The credits, at the very end of the story (ending_story.md, sections 6, 7 and 9). The Pokemon
Dome no longer rolls them: ending.py starts them after Rolando's scene.

main.py runs Context.update() while phase_handler.game_phase == "credits". In order:

    roll       like a film: the ten pictures of credits_art.py fade in and out in a frame on the
               left while the names roll up on the right, then THE END. Holding A makes it all
               go faster.
    brendan    a black screen: Brendan walks on from the right, stops in the middle and turns to
               face the player and starts his message; during his third line Jay (the user,
               JayElDragon, who finished the game) runs in, shoulder-bashes him off the screen and
               says their own goodbye, one box at a time (A), each with its own face.
    unlimited  "Unlimited mode unlocked!", then the game goes back to the map (ending.after_credits
               puts the player at the Neo Airport and saves).
"""
import os

import pygame

import board_gbc as B
import audio
import characters
import credits_art
import key_mappings
import tcg_decks
import ui

FADE = 30           # frames to fade a picture in or out of white
HOLD = 300          # frames a picture stays
FAST = 4            # how much faster while A is held
MUSIC = "credits"                  # what audio.wanted_track plays: the karaoke picture and Jay have their own
CYCLE = HOLD + 2 * FADE             # one picture
PICTURES_END = 10 * CYCLE           # the roll lasts as long as the ten pictures
END_HOLD = 200      # then THE END, alone
PIC_X, PIC_Y, PIC_W, PIC_H = 12, 144, 320, 288     # the pictures, at half size, on the left
COL_X, COL_W = 488, 296                             # the names roll up on the right
# the credits' own lettering, a size up from the game's (user, 2026-12-16: "the text looks small")
_FONT_PATH = os.path.join("assets", "pokemon-emerald.otf")
CFONT = pygame.font.Font(_FONT_PATH, 48)
CSMALL = pygame.font.Font(_FONT_PATH, 32)
PAPER = (14, 14, 30)        # the film's background: a deep night blue, like a cinema
INK = (236, 236, 228)       # names
NAVY = (248, 200, 88)       # headings, in gold
SMALL = (150, 160, 200)     # notes
FRAME = (236, 236, 228)     # the frame round the pictures

# every entry is one text box: each one must fit a single page (tools/part_c_test.py checks)
BRENDAN = [
    "I told the Ice Club I'd be back in five minutes.",
    "They said to leave my deck as collateral.",
    "Before I go rescue it, there's one more duellist you should meet.",
    "I wouldn't call it a fair fight.",
    "You could take on God Imako-",                          # cut off: Jay bursts in
]
CUT_AT = 4          # Brendan gets this many lines out; Jay bursts in during the next one
# Jay shoulder-bashes Brendan off the screen before his own goodbye.
JAY = [
    ("Back in the freezer, Buttercup.", "wink"),
    ("Hey, I'm JayElDragon. I made this game.", "talk"),
    ("It took three years to get here. Brendan left the project unfinished.", "talk"),
    ('So I took over and finished it. I call that a "corporate takeover."', "wink"),
    ("Thank you for playing all the way to the end. It means a lot to me.", "laugh"),
    ("If you're not done yet, you can earn every trophy and collect every card.", "talk"),
    ("And some of the toughest duellists are still waiting for you.", "talk"),
    ("Try Lakeside Hall, or stop by Malinda's classroom. Rolando's there, too.", "wink"),
    ("Take care. Love you all!", "laugh"),
]
JAY_NG_PLUS = [
    ("Back in the freezer, Buttercup.", "wink"),
    ("You beat Malinda again? I figured the clubs might slow you down this time.", "talk"),
    ("I gave them better decks. You brought your whole collection. Fair enough.", "wink"),
    ("You already heard my corporate takeover story. Brendan's heard it twice now. Poor guy.", "wink"),
    ("Seriously, thanks for coming back. Finishing it once is plenty. You didn't have to do it again.", "laugh"),
    ("If your album still has gaps or you've got trophies left, they're not going anywhere.", "talk"),
    ("And if you're still looking for trouble, try Lakeside Hall or Malinda's classroom. Rolando's still there.", "wink"),
    ("See you around. Love you all!", "laugh"),
]
UNLIMITED = ["Unlimited mode unlocked!",
             "Forbidden cards have no limits now.",
             "Want one last challenge? Try the Pink Trooper at Lakeside Hall.",
             "Good luck!"]


def jay_goodbye(pd):
    """Remember the two cards only if Jay gave both to this player in this campaign."""
    flags = pd.event_flags if pd is not None else {}
    ng_plus = bool(flags.get("ng_plus"))
    lines = list(JAY_NG_PLUS if ng_plus else JAY)
    if flags.get("jay_four_medal_gift") and flags.get("jay_eight_medal_gift"):
        if ng_plus:
            lines.insert(3, ("You came back for both my cards, too. I take it last time wasn't a fluke.", "talk"))
        else:
            lines.insert(1, ("I gave you two exclusive cards, and you still came all the way here to see me?", "talk"))
    outro = UNLIMITED
    if ng_plus and flags.get("unlimited"):
        outro = UNLIMITED[2:]
    return lines + [(u, None) for u in outro]


def underscored(font, txt, col):
    """The text, with any "_" drawn as a line (the pixel font has no underscore: Pure_R3tr0gamer)."""
    if "_" not in txt:
        return font.render(txt, False, col)
    parts = [font.render(p, False, col) for p in txt.split("_")]
    gap = max(6, font.size("a")[0])
    h = max(p.get_height() for p in parts)
    out = pygame.Surface((sum(p.get_width() for p in parts) + gap * (len(parts) - 1), h), pygame.SRCALPHA)
    x = 0
    for i, p in enumerate(parts):
        out.blit(p, (x, 0))
        x += p.get_width()
        if i < len(parts) - 1:
            pygame.draw.rect(out, col, (x + 1, h - max(2, h // 8) - 1, gap - 2, max(2, h // 10)))
            x += gap
    return out


class Context:
    def __init__(self, screen, phase_handler, player_data=None):
        self.screen = screen
        self.phase_handler = phase_handler
        self.player_data = player_data
        self.started = False

    # ---------------------------------------------------------------- content
    def roll_lines(self):
        """The credits as one column, top to bottom, that rolls up beside the pictures."""
        pd = self.player_data
        name = (pd.player_name if pd else "") or "You"
        masters = [m for _c, (_mm, m) in tcg_decks.CLUBS.items()]
        neo = [l for _m, l in tcg_decks.NEO_CLUBS.values()]
        g = ("gap", 56)
        out = [("title", "POKEMON TCG GB3"), ("text", "Rise of the Forbidden Faction"), g,
               ("label", "THE HERO"), ("big", name.upper()), ("small", "Champion of TCG Island"), g,
               ("label", "A GAME BY"), ("text", "JayElDragon"), g,
               ("label", "ORIGINAL IDEA"), ("text", "BrendanRGB"), ("small", "brendanrgb.itch.io/pokemon-gb3"), g,
               ("label", "STORY"), ("text", "JayElDragon"), g,
               ("label", "PROGRAMMING"), ("text", "JayElDragon"), g,
               ("label", "ART"), ("text", "JayElDragon"), g,
               ("label", "ADDITIONAL SPRITES"), ("text", "ayubhimdad"), g,
               ("label", "MUSIC AND SOUND"), ("text", "JayElDragon"), ("small", "Original Game Boy chiptunes"), g,
               ("label", "DUEL ENGINE"), ("text", "Pokemon TCG Academy"), ("small", "Made by JayElDragon"), g,
               # (the engine's MIT notice for Fatih Kadir Akin travels with the game: THIRD_PARTY_LICENSES.md)
               ("label", "PLANE CABIN TILES"), ("text", "Pocket RPG Indoors"), ("small", "itch.io"), g,
               ("label", "PLAYTESTING"), ("text", "Darreon Collins"), ("text", "Pure_R3tr0gamer"), g,
               ("label", "CLUB MASTERS")] + [("small", m) for m in masters] + [g,
               ("label", "NEO CLUB LEADERS")] + [("small", m) for m in neo] + [g,
               ("label", "GRAND MASTERS")] + [("small", m) for m in tcg_decks.GRAND_MASTERS] + [g,
               ("label", "CHAMPION"), ("small", tcg_decks.CHAMPION), g,
               ("label", "CUP CHAMPION"), ("small", tcg_decks.CUP_CHAMPION), g,
               ("label", "NEO GRANDMASTERS")] + [("small", m) for m in tcg_decks.NEO_GRANDMASTERS] + [g,
               ("small", "Pokemon and all related names, cards and art are (c) Nintendo, Creatures Inc. and "
                         "GAME FREAK. This is a free fan game, not affiliated with them.")]
        wrapped = []                                # anything wider than the column breaks into lines
        for k, d in out:
            if k == "gap" or k == "title":
                wrapped.append((k, d))
                continue
            font = CSMALL if k == "small" else CFONT
            line = ""
            for w in d.split(" "):
                if line and font.size(line + " " + w)[0] > COL_W:
                    wrapped.append((k, line))
                    line = w
                else:
                    line = (line + " " + w).strip()
            wrapped.append((k, line))
        return wrapped

    def build(self):
        """The beats: the roll (pictures and names together), then Brendan."""
        self.beats = [("roll", None), ("brendan", None)]
        self.column = self.roll_lines()
        self.column_h = sum(self.height(k, d) for k, d in self.column)
        self.index = 0
        self.frame = 0.0
        self.box = None
        self.box_for = None
        self.film = pygame.Surface(self.screen.get_size())
        self.brendan = None
        self.lines = []
        self.started = True

    # ---------------------------------------------------------------- loop
    def update(self, event_list):
        if not self.started:
            self.build()
        kind, data = self.beats[self.index]
        global MUSIC
        if kind == "brendan":
            b = self.brendan
            MUSIC = "jay_goodbye" if b and b["phase"] not in ("brendan", "bash") else "credits"
            self.update_brendan(event_list)
            return
        keys = pygame.key.get_pressed()
        self.frame += FAST if key_mappings.held(keys, "affirm") else 1
        if kind == "roll":                   # the FF karaoke picture (8) gets the singers' song
            MUSIC = "ff_singers" if self.picture_now()[0] == 8 else "credits"
        if self.frame >= self.length(kind):
            self.index += 1
            self.frame = 0.0
            self.box = None
            self.screen.fill((0, 0, 0))
            return
        self.draw()

    def present_wide(self):
        """Surround the roll/cinematic with its own color, not a blurred 640px duplicate."""
        import display
        from opening_canvas import width
        w=width()*4
        h=self.screen.get_height()
        if w==self.screen.get_width():
            return
        wide=getattr(self,"_wide",None)
        if wide is None or wide.get_size()!=(w,h):
            wide=self._wide=pygame.Surface((w,h)).convert()
        # The outer pixel of the frame is the scene's exact background,
        # including paper for the roll and black for the dialogue scene.
        wide.fill(self.screen.get_at((0,0)))
        wide.blit(self.screen,((w-self.screen.get_width())//2,0))
        display.want_canvas(wide, center_input=True)

    def length(self, kind):
        return PICTURES_END + END_HOLD if kind == "roll" else 0

    def picture_now(self):
        """(n, t): the picture on screen and how far into it, or (None, 0) once they are over."""
        if self.frame >= PICTURES_END:
            return None, 0
        n = int(self.frame // CYCLE)
        return n + 1, self.frame - n * CYCLE

    def draw(self):
        s = self.screen
        f = self.frame
        s.fill(PAPER)
        # the column rolls up at a steady pace: its last line reaches the middle as the last picture ends
        speed = (576 + self.column_h - 288) / PICTURES_END
        y = 576 - speed * min(f, PICTURES_END)
        for k, d in self.column:
            h = self.height(k, d)
            if -h < y < 576:
                self.draw_line(k, d, y)
            y += h
        n, t = self.picture_now()
        if n is not None:                          # the picture, in its frame, fading in and out of white
            film = self.film
            film.blit(credits_art.picture(n, t=t), (0, 0))
            pic = pygame.transform.scale(film, (PIC_W, PIC_H))
            w = 1 - t / FADE if t < FADE else (max(0.0, (t - (CYCLE - FADE)) / FADE))
            if w > 0:
                veil = pygame.Surface(pic.get_size())
                veil.fill(PAPER)
                veil.set_alpha(int(255 * w))
                pic.blit(veil, (0, 0))
            pygame.draw.rect(s, FRAME, (PIC_X - 4, PIC_Y - 4, PIC_W + 8, PIC_H + 8), border_radius=4)
            s.blit(pic, (PIC_X, PIC_Y))
        else:                                      # THE END, in the middle, as everything else fades
            self.box = None
            k = min(1.0, (f - PICTURES_END) / FADE)
            veil = pygame.Surface(s.get_size())
            veil.fill(PAPER)
            veil.set_alpha(int(255 * k))
            s.blit(veil, (0, 0))
            img = B.FONT.render("THE END", False, NAVY)
            img = pygame.transform.scale(img, (img.get_width() * 2, img.get_height() * 2))
            img.set_alpha(int(255 * k))
            s.blit(img, (320 - img.get_width() // 2, 288 - img.get_height() // 2))

    def height(self, kind, data):
        return {"gap": data or 0, "title": 64, "big": 60, "label": 56, "text": 52, "small": 40}[kind]

    def centered(self, txt, y, col, font=None):
        font = font or CFONT
        img = underscored(font, txt, col)
        self.screen.blit(img, (COL_X - img.get_width() // 2, int(y)))

    def draw_line(self, kind, data, y):
        if kind == "title":
            img = B.FONT.render(data, False, (120, 200, 248))
            img = pygame.transform.scale(img, (img.get_width() * 3 // 2 // 2 * 2, img.get_height() * 3 // 2 // 2 * 2))
            self.screen.blit(img, (COL_X - img.get_width() // 2, int(y)))
        elif kind in ("big", "text"):
            self.centered(data, y, INK)
        elif kind == "label":
            self.centered(data, y, NAVY)
        elif kind == "small":
            self.centered(data, y, SMALL, CSMALL)

    # ---------------------------------------------------------------- Brendan, then Jay (section 7)
    def update_brendan(self, event_list):
        """Brendan walks on and starts his goodbye; during his third line Jay runs in from the left,
        shoulder-bashes him off the screen, takes the middle and says their own goodbye."""
        s = self.screen
        if self.brendan is None:
            strip = pygame.image.load(os.path.join("assets", "npc sprites", "neo", "brendan.png")).convert_alpha()
            jay = pygame.image.load(os.path.join("assets", "npc sprites", "neo", "jay_hd.png")).convert_alpha()
            self.brendan = {"frames": characters.load_sprites_from_sheet(strip, 0), "x": 640, "k": 0, "wait": 40,
                            "said": 0, "cut": 0, "phase": "brendan", "fly": None,
                            "jay": [jay.subsurface((i * 68 + 4, 0, 64, jay.get_height())) for i in range(10)],
                            "jx": -70, "jwait": 0}
            self.face = characters.load_portrait_file("neo/brendan.png")
            self.faces = {k: characters.load_portrait_file("neo/jay%s.png" % ("_" + k if k else ""))
                          for k in ("", "talk", "wink", "laugh", "doubt")}
            self.lines = jay_goodbye(self.player_data)
        b = self.brendan
        s.fill((0, 0, 0))
        y = 248
        jframes = b["jay"]
        jy = y + 64 - jframes[1].get_height()
        # ---- Brendan
        if b["fly"] is not None:                   # knocked flying, spinning off to the right
            f = b["fly"]
            f["x"] += 14; f["vy"] += 0.8; f["y"] += f["vy"]; f["rot"] -= 24
            img = pygame.transform.rotate(b["frames"][6], f["rot"])
            if f["x"] < 700:
                s.blit(img, img.get_rect(center=(int(f["x"]) + 32, int(f["y"]) + 32)))
            f["t"] += 1
            if f["t"] < 10:                        # the impact stars
                for dx, dy in ((-10, -20), (6, -30), (14, 4), (-4, 18)):
                    pygame.draw.rect(s, (248, 216, 64), (f["hx"] + dx * f["t"] // 4, f["hy"] + dy * f["t"] // 4, 6, 6))
        elif b["phase"] == "brendan" or b["phase"] == "bash":
            if b["x"] > 288:                       # walking on from the right
                b["x"] = max(288, b["x"] - 4)
                b["k"] += 1
                img = b["frames"][7 if (b["k"] // 8) % 2 else 6]
            elif b["wait"] > 0:                    # stops, then turns to face you
                b["wait"] -= 1
                img = b["frames"][6 if b["wait"] > 20 else 1]
            else:
                img = b["frames"][1]
            s.blit(img, (b["x"], y))
        # ---- Jay
        if b["phase"] == "bash":                   # the run-up
            b["jx"] += 11
            b["k"] += 1
            s.blit(jframes[9 if (b["k"] // 4) % 2 else 8], (b["jx"], jy))
            if b["jx"] + 44 >= b["x"]:             # bash!
                b["fly"] = {"x": b["x"], "y": y, "vy": -9, "rot": 0, "t": 0, "hx": b["x"], "hy": y + 24}
                b["phase"] = "jay"
                audio.sfx("bash_thud")
                audio.jingle("bash_sting", then="jay_goodbye")   # a cartoon sting, then Jay's goodbye theme
                b["jwait"] = 50
            return
        if b["phase"] == "jay":
            if b["jx"] < 288:                      # slides on to the middle, then turns to you
                b["jx"] = min(288, b["jx"] + 3)
                img = jframes[8]
            elif b["jwait"] > 0:
                b["jwait"] -= 1
                img = jframes[8 if b["jwait"] > 25 else 1]
            else:
                img = jframes[1]
            s.blit(img, (b["jx"], jy))
            if b["jx"] < 288 or b["jwait"] > 0:
                return
        elif b["x"] > 288 or b["wait"] > 0:
            return
        # ---- the text boxes
        if self.box is None:
            if b["phase"] == "brendan":
                line = BRENDAN[b["said"]]
                self.box = ui.Dialogue(s, line, name_text="Brendan", profile_image=self.face)
            else:
                if not self.lines:
                    self.finish()
                    return
                line, face = self.lines.pop(0)
                self.box = ui.Dialogue(s, line) if face is None else ui.Dialogue(s, line, name_text="Jay",
                                                                                 profile_image=self.faces[face])
        if b["phase"] == "brendan" and b["said"] == CUT_AT:
            b["cut"] += 1                          # he barely gets started on this one
            if b["cut"] > 70:
                self.box = None
                b["phase"] = "bash"
                return
        self.box.render(event_list)
        if not self.box.check_remaining_text():
            self.box = None
            if b["phase"] == "brendan":
                if b["said"] == CUT_AT:            # cut off: in comes Jay
                    b["phase"] = "bash"
                else:
                    b["said"] += 1

    def jump_to_brendan(self):
        """For tests and recordings: skip the pictures."""
        if not self.started:
            self.build()
        self.index = len(self.beats) - 1
        self.box = None

    def finish(self):
        pd = self.player_data
        if pd is not None:
            import postgame
            pd.event_flags["credits_done"] = True
            pd.event_flags["unlimited"] = True
            postgame.unlock(pd)          # Unlimited mode on, four of each forbidden card
            import difficulty
            difficulty.finished(pd)      # the title screen's star / Imakooky? marks
        self.started = False
        self.phase_handler.set_game_phase("overworld")
