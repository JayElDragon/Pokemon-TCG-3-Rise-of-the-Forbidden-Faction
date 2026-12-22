"""Compact GBC achievement ledger and queued, non-interactive unlock toasts."""
import os
from functools import lru_cache
import pygame
import achievements as A
import tcg_ui as U
import pause_art as P
import pixel_font

COLORS={"COMMON":(233,235,232),"UNCOMMON":(116,225,139),"RARE":(103,178,251),
        "EPIC":(194,146,250),"LEGENDARY":(255,207,69),"MYTHICAL":(255,115,123)}
BG=(20,25,55)
INK=(12,17,43)
BORDER=(77,116,197)
PAPER=(248,240,213)
GOLD=(249,205,82)
LIGHT=(252,248,232)
TINT=(240,232,208)
NAVY=(32,48,136)
SKY=(168,200,248)
GOLD_D=(192,128,24)
TROPHY=(
    "...........",".kgggggggk.","kgkgggggkgk","kgkgggggkgk",".kkgghgkk..",
    "...kgkgk...","....kgk....","....kgk....","...kgggk...","..kkkkkkk..")
F20=pygame.font.Font(U.FONT_PATH,20)
TEXT_LINE=10  # 9-pixel glyphs, including descenders, plus a clear row.
PREVIEW_TOP, PREVIEW_BOTTOM = 105, 142
ROW=17
TOP=47
VISIBLE=3
CATEGORIES=("All categories","Story","Duels","Collection","Exploration","Tournaments","Deck & Difficulty","Secrets")
RARITIES=("All rarities",*COLORS,"ULTIMATE")
STATES=("All","Earned","Pending")


def color(a,t):
    if a["rarity"]!="ULTIMATE":
        return COLORS[a["rarity"]]
    c=pygame.Color(0)
    c.hsva=((t/9)%360,73,100,100)
    return tuple(c)[:3]


def label(s, string, xy, font, col=PAPER, maxw=None):
    if maxw:
        while font.size(string)[0]>maxw and len(string)>3:
            string=string[:-4]+"..." if string.endswith("...") else string[:-1]+"..."
    U.text(s,string,xy,font,col)


def bar(s,r,x,col):
    pygame.draw.rect(s,INK,r)
    pygame.draw.rect(s,col,(r.x,r.y,int(r.w*max(0,min(1,x))),r.h))


def icon(s,x,y,scale,col=GOLD,hidden=False):
    if hidden:
        pygame.draw.rect(s,BORDER,(x+scale,y+scale,9*scale,8*scale),scale)
        label(s,"?",(x+2*scale,y-scale),U.F24,BORDER)
    else:
        for i,row in enumerate(TROPHY):
            for j,k in enumerate(row):
                if k!=".":
                    pygame.draw.rect(s,{"k":INK,"g":col,"h":PAPER}[k],(x+j*scale,y+i*scale,scale,scale))



# Layout is deliberately authored on the 160x144 GBC pixel grid. Wider
# modes add columns without changing glyphs, icons, row height or tap targets.
ICONS = {
    'Story': ('.rr..rr.', '.rk..kr.', '..kkkk..', '.kyyyyk.', '.kywyck.', '.kyyyyk.', '..kkkk..'),
    'Duels': ('...kkkk.', '.k.kywk.', 'kykkywk.', 'kywkkwk.', 'kywykkk.', 'kwwk....', '.kk.....'),
    'Collection': ('.kkkkkk.', '.kyyyyw.', '.krwcck.', '.krrcck.', '.kcwwck.', '.kyyyyk.', '.kkkkkk.'),
    'Exploration': ('..kkkk..', '.kcwwck.', 'kcwwwwck', 'kwwrywwk', 'kcwywwck', '.kcwwck.', '..kkkk..'),
    'Tournaments': ('kkkkkkkk', 'kykyykyk', '.kkyykk.', '..kyyk..', '...yk...', '...yk...', '..kyyk..'),
    'Deck & Difficulty': ('..kkkkk.', '.kkccck.', 'kkcyyck.', 'kcywyck.', 'kcccykk.', 'kcccck..', 'kkkkkk..'),
    'Secrets': ('...kk...', '..kcck..', '.kcwwck.', 'kccwwcck', '.kcwwck.', '..kcck..', '...kk...'),
    'lock': ('..kkkk..', '.kcccck.', '.kc..ck.', 'kkkkkkkk', 'kwwccwwk', 'kwwkkwwk', 'kkkkkkkk'),
    'prized': ('...k....', '..kyk...', 'kkkykkk.', '.kyyyk..', '..kyk...', '..k.k...', '........'),
    'box': ('..kkk...', '.kwwwkk.', 'kwwwwkyk', 'kkkkkyyk', 'kyyykykk', 'kyyykk..', 'kkkkk...'),
    'temple': ('...kk...', '..kyyk..', '.kyyyyyk', 'kkkkkkkk', '.ykkyky.', '.ykkyky.', 'kkkkkkkk'),
    'oasis': ('...kkkk.', '..kgkgk.', '..kgggk.', '...knk..', '...knk..', '.bbbbbb.', '..bwbw..'),
    'gobi': ('..kk....', '.knnkk..', '.knywnk.', '.knkynnk', '.knnywwk', '.knwkkk.', '.knwk...'),
    'jumbo': ('.kkkkkk.', 'kyyyyywk', 'kycccywk', 'kycwcwwk', 'kycccywk', 'kyyyyywk', '.kkkkkk.'),
    'fish': ('..kkkk.k', '.kbbbwkk', 'kbkwbbwk', '.kbbbwkk', '..kkkk.k', '...b....', '......b.'),
    'mirror': ('..kkkk..', '.kbbbwk.', 'kbwwbwck', 'kwwkbwck', 'kwkwwbck', '.kbbcck.', '..kkkk..'),
    'heart': ('.kk..kk.', 'krrkkrrk', 'krwrrrrk', 'krrrrrrk', '.krrrrk.', '..krrk..', '...kk...'),
    'crown': ('k..kk..k', 'ykkyykky', 'kyrwwryk', '.kyyyyk.', '.kyyyyk.', 'kkkkkkkk', '........'),
    'jester': ('..kk.kk.', '.krkckck', 'krrrccck', '.kwwwwk.', '.kwkkwk.', '.kwwwwk.', '..kkkk..'),
    'pink': ('..kkkk..', '.krrrrk.', 'krrwrrrk', 'kwkkkkwk', 'krrrrrrk', '.krrrrk.', '..kkkk..'),
    'ultimate': ('...kk...', '..kyyk..', 'kkkyykkk', 'kyywwyyk', '.kywwyk.', '..kyyk..', '..k..k..'),
    'completionist': ('kyyyyyyk', 'kykyykyk', '.kkyykk.', '..kyyk..', '...yk...', '..kyyk..', '.kkkkkk.'),
    'cry': ('...kk...', '..kbbk..', '..kbwk..', '.kbwbbk.', '.kbbbbk.', '.kbbbbk.', '..kkkk..'),
    'queen': ('k.k..k.k', 'kckkckck', 'kccrycck', '.kccck..', '..kwwk..', '..kcck..', '.kkkkkk.'),
}
SPECIAL_ICONS = {21: 'prized', 22: 'box', 27: 'temple', 29: 'oasis', 42: 'gobi', 43: 'jumbo', 44: 'fish', 45: 'mirror', 46: 'heart', 48: 'crown', 89: 'queen', 90: 'jester', 99: 'pink', 100: 'ultimate', 101: 'heart', 102: 'completionist', 103: 'cry'}
BADGES={"COMMON":(136,151,184),"UNCOMMON":(82,171,101),"RARE":(66,122,213),
        "EPIC":(143,103,183),"LEGENDARY":(215,149,42),"MYTHICAL":(200,60,85)}
PALE=(255,237,182)
DONE=(37,119,61)
PALE_GREEN=(209,232,190)


def ink(s,text,x,y,c=P.INK,width=None):
    if width is not None:
        text=P.fit(text,width)
    P.text(s,text,x,y,c)


def center(s,text,x,y,c=P.INK,width=None):
    if width is not None:
        text=P.fit(text,width)
    ink(s,text,x-P.text_w(text)//2,y,c)


def right(s,text,x,y,c=P.INK):
    ink(s,text,x-P.text_w(text),y,c)


def glyph(s,x,y,rows,accent):
    for yy,row in enumerate(rows):
        for xx,v in enumerate(row):
            if v!=".":
                s.set_at((x+xx,y+yy),{"k":P.INK,"y":P.GOLD,"c":accent,
                                        "w":P.CREAM,"r":P.RED,"n":(185,111,54),
                                        "g":(67,153,77),"b":(52,128,200)}[v])


def arrow(s,x,y,r,c):
    points=((x,y-2),(x+2,y),(x,y+2)) if r else ((x+2,y-2),(x,y),(x+2,y+2))
    pygame.draw.polygon(s,c,points)


def badge(s,x,y,a,selected=False,big=False):
    side=17 if big else 14
    rect=(x,y,side,side)
    c=a.get("color",P.GREY_D)
    P.window(s,rect,PALE if selected else P.PAPER,P.GOLD_D if selected else c,P.GOLD_L if selected else P.CREAM)
    glyph(s,x+(side-8)//2,y+(side-7)//2,ICONS[a.get("art","Tournaments")],c)


def trophy_sprite():
    return P.trophy_icon()


COLS, ROWS = 4, 3
PAGE_SIZE = COLS * ROWS
GRID_Y, GRID_BOTTOM = 36, 129
LOCKED_FILL = (221, 222, 215)
LOCKED_EDGE = (132, 145, 176)
CATEGORIES_SHORT = {"All categories": "All categories", "Deck & Difficulty": "Deck & Difficulty"}
SECRET_HINT = "Hidden. Earn this trophy to reveal it."


def clean(value):
    return value.replace("Pokémon", "Pokemon").replace("’", "'").replace("—", "-").replace("…", "...")


@lru_cache(maxsize=512)
def tile_lines(title, width):
    lines = P.wrap(title, width)
    if len(lines) <= 3 and all(P.text_w(line) <= width for line in lines):
        return tuple(lines)
    return tuple(P.fit(line + ("..." if i == 2 else ""), width)
                 for i, line in enumerate(lines[:3]))


class Ledger:
    def __init__(self, pd):
        self.pd = pd
        self.index = 0
        self.category = self.rarity = self.status = 0
        self.rows = []
        self.detail = False
        self.done = False
        self.w = 160
        self.stage = None
        self.frame = None
        self._detail_labels = []
        self.refresh()

    @property
    def pages(self):
        return max(1, (len(self.rows) + PAGE_SIZE - 1) // PAGE_SIZE)

    @property
    def page(self):
        return self.index // PAGE_SIZE

    def refresh(self):
        self.owned = A.earned()
        self.rows = [a for a in A.CATALOG.values()
                     if (not self.category or a["category"] == CATEGORIES[self.category])
                     and (not self.rarity or (a["rarity"] == RARITIES[self.rarity] and not self.hidden(a)))
                     and (not self.status or (self.earned(a) == (self.status == 1)))]
        self.index = max(0, min(self.index, len(self.rows) - 1))

    def earned(self, a):
        return str(a["id"]) in self.owned

    def hidden(self, a):
        return a["secret"] and not self.earned(a)

    def status_text(self, a):
        return "Hidden" if self.hidden(a) else ("Earned" if self.earned(a) else "Locked")

    def trophy_name(self, a):
        return "???" if self.hidden(a) else clean(a["name"])

    def summary(self, a):
        return SECRET_HINT if self.hidden(a) else clean(a["requirement"])

    def progress(self, a):
        if self.hidden(a) or self.earned(a):
            return None
        if a["id"] == A.COMPLETIONIST:
            return sum(have == total for have, total in A.completionist_progress()), 3
        return A.run(self.pd)["progress"].get(str(a["id"]))

    def cycle(self, k, d=1):
        attr, maxi = (("category", len(CATEGORIES)), ("rarity", len(RARITIES)),
                      ("status", len(STATES)))[k]
        setattr(self, attr, (getattr(self, attr) + d) % maxi)
        self.index = 0
        self.refresh()

    def page_step(self, direction):
        if self.rows and self.pages > 1:
            target = (self.page + direction) % self.pages
            self.index = min(target * PAGE_SIZE + self.index % PAGE_SIZE, len(self.rows) - 1)

    def move(self, direction):
        if not self.rows:
            return
        off = self.index % PAGE_SIZE
        if direction == "left":
            self.index = (self.index - 1) % len(self.rows)
        elif direction == "right":
            self.index = (self.index + 1) % len(self.rows)
        elif direction == "up":
            self.index = (min(8 + off % COLS, len(self.rows) - 1)
                          if self.index < COLS and self.pages == 1 else
                          min((self.pages - 1) * PAGE_SIZE + 8 + off % COLS, len(self.rows) - 1)
                          if self.index < COLS else self.index - COLS)
        elif direction == "down":
            if self.index + COLS < len(self.rows):
                self.index += COLS
            elif off // COLS < ROWS - 1 and self.index // COLS < (len(self.rows) - 1) // COLS:
                self.index = len(self.rows) - 1
            else:
                self.index = off % COLS if off % COLS < len(self.rows) else 0

    def geometry(self):
        w = self.w
        side = max(61, round(w * .30))
        grid = pygame.Rect(2, GRID_Y, w - side - 6, GRID_BOTTOM - GRID_Y)
        preview = pygame.Rect(grid.right + 2, GRID_Y, side, GRID_BOTTOM - GRID_Y)
        tiles = []
        for row in range(ROWS):
            for col in range(COLS):
                start = grid.x + 3 + (grid.w - 6) * col // COLS
                end = grid.x + 3 + (grid.w - 6) * (col + 1) // COLS
                tiles.append(pygame.Rect(start, GRID_Y + 3 + row * 29, end - start - 2, 27))
        return grid, preview, tiles

    def detail_panel(self):
        width = min(self.w - 12, 184)
        return pygame.Rect((self.w - width) // 2, 9, width, 126)

    def update(self, presses, taps, shoulders=0):
        import audio
        import opening_canvas
        self.w = opening_canvas.width()
        taps = [(x // 4, y // 4) for x, y in taps]
        if "cancel" in presses:
            if self.detail:
                self.detail = False
            else:
                self.done = True
            audio.sfx("back")
            return
        if self.detail:
            panel = self.detail_panel()
            if "affirm" in presses or any(panel.right - 46 <= x < panel.right
                                         and panel.bottom - 16 <= y < panel.bottom for x, y in taps):
                self.detail = False
                audio.sfx("back")
            return
        self.refresh()
        for key, slot in (("select", 1), ("start", 2)):
            if key in presses:
                self.cycle(slot)
                audio.sfx("move")
        if shoulders:
            self.cycle(0, shoulders)
            audio.sfx("move")
        for direction in ("left", "right", "up", "down"):
            if direction in presses and self.rows:
                self.move(direction)
                audio.sfx("move")
                break
        _grid, preview, tiles = self.geometry()
        for x, y in taps:
            if 21 <= y < 34:
                if x < self.w // 2:
                    self.cycle(0, -1 if x < 16 else 1)
                else:
                    self.cycle(1 if x < self.w * 3 // 4 else 2)
            elif 131 <= y < 144:
                if x < 29 and self.rows:
                    self.detail = True
                elif x >= self.w - 27:
                    self.done = True
                elif x < self.w // 2:
                    self.page_step(-1)
                else:
                    self.page_step(1)
            elif preview.collidepoint(x, y) and self.rows:
                self.detail = True
            else:
                idx = next((self.page * PAGE_SIZE + i for i, r in enumerate(tiles)
                            if r.collidepoint(x, y)), -1)
                if not 0 <= idx < len(self.rows):
                    continue
                # One tap selects and fills the live pane; the second opens the full view.
                self.detail = idx == self.index
                self.index = idx
            audio.sfx("select")
            return
        if "affirm" in presses and self.rows:
            self.detail = True
            audio.sfx("select")

    def art(self, a, hide):
        n = a["id"]
        return dict(color=P.GREY_D if hide else BADGES.get(a["rarity"], color(a, pygame.time.get_ticks())),
                    art="lock" if hide else SPECIAL_ICONS.get(n, a["category"]))

    def draw(self, screen):
        import display
        import opening_canvas
        self.refresh()
        w = self.w = opening_canvas.width()
        if self.stage is None or self.stage.get_width() != w:
            self.stage = pygame.Surface((w, 144), pygame.SRCALPHA)
            self.small = pygame.Surface((w * 2, 288), pygame.SRCALPHA)
            self.ui_frame = pygame.Surface((w * 4, 576), pygame.SRCALPHA)
            self.small_frame = pygame.Surface((w * 4, 576), pygame.SRCALPHA)
            self.frame = pygame.Surface((w * 4, 576)).convert()
        self.stage.fill((0, 0, 0, 0))
        self.small.fill((0, 0, 0, 0))
        self.draw_album(self.stage)
        s = self.stage
        if w == 160:
            self.frame.blit(screen, (0, 0))
        else:
            self.frame.blit(display.wide_backdrop(screen, self.frame.get_size()), (0, 0))
        U.dim(self.frame, U.PACK_SHADE_ALPHA)
        pygame.transform.scale(s, self.ui_frame.get_size(), self.ui_frame)
        pygame.transform.scale(self.small, self.small_frame.get_size(), self.small_frame)
        self.ui_frame.blit(self.small_frame, (0, 0))
        if self.detail and self.rows:
            # Draw on its own layer, so finer label pixels are dimmed as well.
            s.fill((0, 0, 0, 0))
            self._detail_labels = []
            self.draw_detail(s, self.rows[self.index])
            pygame.transform.scale(s, self.small_frame.get_size(), self.small_frame)
            self.ui_frame.blit(self.small_frame, (0, 0))
            for words,x,y,col,width,height in self._detail_labels:
                P.scaled_label(self.ui_frame, words,x,y,col,zoom=4,width=width,height=height)
        self.frame.blit(self.ui_frame, (0, 0))
        if w == 160:
            screen.blit(self.frame, (0, 0))
        else:
            display.want_canvas(self.frame)

    def draw_album(self, s):
        w = self.w
        grid, preview, tiles = self.geometry()
        total = sum(str(n) in self.owned for n in A.CATALOG)
        P.window(s, (2, 2, w-4, 17), P.NAVY, P.INK, P.GOLD_D)
        pygame.draw.line(s, P.GOLD, (4, 4), (w-5, 4))
        s.blit(trophy_sprite(), (6, 6))
        ink(s, "Trophies", 21, 6, P.CREAM)
        if w >= 192:
            center(s, "Album", w//2, 6, P.SKY)
        right(s, f"{total}/{len(A.CATALOG)}", w-8, 6, P.GOLD_L)
        bar(s, pygame.Rect(w-39, 15, 31, 2), total / max(1, len(A.CATALOG)), P.GOLD)

        # All three touchable filter controls remain distinct at the narrowest ratio.
        for x1, x2, text in ((2, w//2, CATEGORIES[self.category]),
                             (w//2 + 1, w*3//4, RARITIES[self.rarity].title()),
                             (w*3//4 + 1, w-2, STATES[self.status])):
            P.window(s, (x1, 21, x2-x1, 13))
            center(s, text, (x1+x2)//2, 24, P.NAVY, x2-x1-5)
        P.window(s, grid, P.CREAM, P.NAVY, P.SKY)
        for i, r in enumerate(tiles, self.page * PAGE_SIZE):
            if i >= len(self.rows):
                P.window(s, r, P.PAPER, LOCKED_EDGE, P.CREAM)
                continue
            a = self.rows[i]
            done = self.earned(a)
            hidden = self.hidden(a)
            art = self.art(a, hidden)
            active = self.index == i
            fill = P.NAVY if active else PALE if done else LOCKED_FILL
            edge = P.GOLD_D if active else art["color"] if done else LOCKED_EDGE
            P.window(s, r, fill, edge, P.GOLD_L if active else P.CREAM)
            accent = art["color"] if done else LOCKED_EDGE
            glyph(s, r.centerx-4, r.y+3, ICONS[art["art"]], accent)
            # Draw labels at 2x the GBC grid, using the game's original pixel glyphs.
            # Icons and borders remain on their original 4x scale.
            lines = tile_lines(self.trophy_name(a), (r.w-4)*2)
            for line_no, line in enumerate(lines):
                if pixel_font.SIZE:
                    P.scaled_label(self.small, line, r.centerx*2, (r.y+12)*2+line_no*(10 if len(lines)<3 else 9),
                                   P.CREAM if active else P.INK, width=(r.w-4)*2,
                                   height=10 if len(lines)<3 else 9, align="center")
                else:
                    center(self.small, line, r.centerx*2, (r.y+12)*2+line_no*9,
                           P.CREAM if active else P.INK)
            if done:
                pygame.draw.rect(s, P.GREEN if active else DONE, (r.right-4, r.y+3, 2, 2))
        if self.rows:
            self.draw_preview(s, preview, self.rows[self.index])
        else:
            P.window(s, preview, PALE, P.NAVY, P.GOLD_D)
            for i, line in enumerate(P.wrap("No matching trophies.", preview.w-10)):
                center(s, line, preview.centerx, 63+i*TEXT_LINE, P.NAVY)
        P.window(s, (2, 131, w-4, 12), P.NAVY, P.INK, P.BLUE)
        ink(s, "A Info", 6, 133, P.CREAM)
        right(s, "B Back", w-6, 133, P.CREAM)
        center(s, f"{self.page+1:02}/{self.pages:02}", w//2, 133, P.GOLD_L)
        arrow(s, w//2-23, 137, False, P.GOLD_L)
        arrow(s, w//2+21, 137, True, P.GOLD_L)

    def draw_preview(self, s, r, a):
        hide = self.hidden(a)
        done = self.earned(a)
        art = self.art(a, hide)
        P.window(s, r, PALE, P.NAVY, P.GOLD_D)
        P.window(s, (r.x+3, r.y+3, r.w-6, 12), P.NAVY, P.INK, P.GOLD_D)
        center(s, "Secret" if hide else a["category"], r.centerx, r.y+5, P.CREAM, r.w-12)
        badge(s, r.centerx-8, r.y+18, art, big=True)
        micro_width = (r.w - 10) * 2
        short_title = tile_lines(self.trophy_name(a), micro_width)
        for i, line in enumerate(short_title):
            if pixel_font.SIZE:
                P.scaled_label(self.small, line, r.centerx*2, (r.y+38)*2+i*10, P.NAVY,
                               width=micro_width, height=10, align="center")
            else:
                center(self.small, line, r.centerx*2, (r.y+38)*2+i*10, P.NAVY, micro_width)
        body_y = (r.y+42)*2 + len(short_title)*10
        summary = P.wrap(self.summary(a), micro_width)
        limit = max(0, ((r.bottom-14)*2 - body_y) // 10)
        for i, line in enumerate(summary[:limit]):
            ellipsis = "..." if i == limit-1 and limit < len(summary) else ""
            if pixel_font.SIZE:
                P.scaled_label(self.small, P.fit(line+ellipsis,micro_width), r.centerx*2,
                               body_y+i*10, P.INK, width=micro_width, height=10, align="center")
            else:
                center(self.small, line+ellipsis, r.centerx*2, body_y+i*10, P.INK, micro_width)
        center(s, self.status_text(a), r.centerx, r.bottom-11,
               DONE if done else P.NAVY, r.w-10)

    def detail_label(self,s,words,x,y,col,width,height=11):
        if pixel_font.SIZE:
            self._detail_labels.append((words,x,y,col,width,height))
        else:
            ink(s,words,x,y,col,width)

    def draw_detail(self, s, a):
        P.dim_background(s, 145)
        panel = self.detail_panel()
        hide = self.hidden(a)
        done = self.earned(a)
        art = self.art(a, hide)
        x, top, w, height = panel
        P.window(s, panel, PALE, P.NAVY, P.GOLD_D)
        pygame.draw.rect(s, P.NAVY, (x+2, top+2, w-4, 24))
        badge(s, x+5, top+5, art, big=True)
        title = P.wrap(self.trophy_name(a), w-34)
        for i, line in enumerate(title[:2]):
            self.detail_label(s,line,x+27,top+5+i*TEXT_LINE,P.CREAM,w-34,10)
        status = self.status_text(a) if hide else f'{a["rarity"].title()} / {self.status_text(a)}'
        self.detail_label(s,status,x+7,top+30,DONE if done else P.NAVY,w-14)
        y = top+44
        progress = self.progress(a)
        unavailable = None if hide or done else A.UNAVAILABLE.get(a["id"])
        lines = [(line,P.INK) for line in P.wrap(self.summary(a),w-14)]
        if unavailable:
            lines.extend((line,P.RED_D) for line in P.wrap(clean(unavailable),w-14))
        if pixel_font.SIZE:
            end = panel.bottom-(24 if progress and progress[1]>1 else 17)
            step = min(11, (end-y)/max(1,len(lines)))
            for line,col in lines:
                self.detail_label(s,line,x+7,y,col,w-14,step)
                y += step
        else:
            for line,col in lines:
                ink(s,line,x+7,y,col,w-14)
                y += TEXT_LINE
        if progress and progress[1] > 1:
            value, goal = progress
            bar(s, pygame.Rect(x+7, panel.bottom-22, w-14, 4), value/goal, P.GOLD)
            ink(s, f"{value}/{goal}", x+7, panel.bottom-13, P.NAVY)
        P.window(s, (panel.right-45, panel.bottom-15, 41, 12), P.CREAM)
        center(s, "B Back", panel.right-25, panel.bottom-13, P.NAVY)



def toast(win,pic,now=None,sound=True):
    """Draw on the final fitted viewport so the position is consistent in every scene."""
    import options
    if not options.trophy_alerts_enabled():
        A.clear_notifications()
        A.flush()
        return
    import audio
    now=pygame.time.get_ticks() if now is None else now
    if A.ACTIVE is not None and now-A.ACTIVE[1]>=A.ACTIVE[2]:
        A.ACTIVE=None
    if A.ACTIVE is None and A.PENDING:
        n=A.PENDING.pop(0)
        variant=0 if n not in A.CATALOG else (
            {"LEGENDARY":1,"MYTHICAL":2,"ULTIMATE":3}.get(A.CATALOG[n]["rarity"],0))
        A.ACTIVE=(n,now,3000+variant*350)
        A.flush()
        if sound:
            audio.sfx("trophy_shine",0.85)
    if A.ACTIVE is None:
        return
    n,start,length=A.ACTIVE
    age=now-start
    a=A.CATALOG[n]
    col=color(a,now)
    # Same blue title strip, cream paper and squared bevel as the GBC ledger.
    # Layout and glyphs are drawn once on a native GB-size pixel grid.
    title="Trophy unlocked!"
    name=a["name"].replace("Pokémon","Pokemon")
    width=max(84,min(122,max(P.text_w(title)+13,P.text_w(name)+28)))
    lines=P.wrap(name,width-29)
    height=max(34,23+TEXT_LINE*len(lines))
    panel=pygame.Surface((width,height),pygame.SRCALPHA)
    pygame.draw.rect(panel,(16,20,48,210),(2,2,width-2,height-2))
    P.window(panel,(0,0,width-2,height-2),P.CREAM,P.NAVY,P.SKY)
    pygame.draw.rect(panel,P.NAVY,(2,2,width-6,12))
    pygame.draw.line(panel,P.GOLD,(3,2),(width-6,2))
    ink(panel,title,6,5,P.GOLD_L,width-12)
    panel.blit(trophy_sprite(),(7,16))
    for i,line in enumerate(lines):
        ink(panel,line,25,18+i*TEXT_LINE,P.INK,width-29)
    if a["rarity"] in ("LEGENDARY","MYTHICAL","ULTIMATE"):
        sparkle=(int(age/20)%(width-8))+3
        panel.set_at((sparkle,height-4),col)
        if sparkle>4:
            panel.set_at((sparkle-1,height-4),P.GOLD_L)
    zoom=max(.1,min(pic.h/192,pic.w/(width+8)))
    dims=tuple(max(1,round(v*zoom)) for v in panel.get_size())
    margin=max(1,round(3*zoom))
    phase=min(1,max(0,age/210),max(0,(length-age)/180))
    x=pic.right-dims[0]-margin
    y=pic.y+margin-int((1-phase)**3*(dims[1]+margin))
    clip=win.get_clip()
    win.set_clip(clip.clip(pic))
    win.blit(pygame.transform.scale(panel,dims),(x,y))
    win.set_clip(clip)
