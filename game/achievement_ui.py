"""Compact GBC achievement ledger and queued, non-interactive unlock toasts."""
import os
from functools import lru_cache
import pygame
import achievements as A
import tcg_ui as U
import pause_art as P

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
    'queen': ('k.k..k.k', 'kckkckck', 'kccrycck', '.kccck..', '..kwwk..', '..kcck..', '.kkkkkk.'),
}
SPECIAL_ICONS = {21: 'prized', 22: 'box', 27: 'temple', 29: 'oasis', 42: 'gobi', 43: 'jumbo', 44: 'fish', 45: 'mirror', 46: 'heart', 48: 'crown', 89: 'queen', 90: 'jester', 99: 'pink', 100: 'ultimate', 101: 'heart', 102: 'completionist'}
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


class Ledger:
    def __init__(self,pd):
        self.pd=pd
        self.index=self.top=0
        self.category=self.rarity=self.status=0
        self.rows=[]
        self.detail=False
        self.done=False
        self.w=160
        self.stage=None
        self.frame=None
        self.refresh()

    def refresh(self):
        owned=A.earned()
        self.rows=[a for a in A.CATALOG.values()
                   if (not self.category or a["category"]==CATEGORIES[self.category])
                   and (not self.rarity or (a["rarity"]==RARITIES[self.rarity]
                                            and (not a["secret"] or str(a["id"]) in owned)))
                   and (not self.status or ((str(a["id"]) in owned)==(self.status==1)))]
        self.index=min(self.index,max(0,len(self.rows)-1))
        self.top=max(0,min(self.top,self.index,max(0,len(self.rows)-VISIBLE)))
        if self.index>=self.top+VISIBLE:
            self.top=self.index-VISIBLE+1

    def cycle(self,k,d=1):
        attr,maxi=(("category",len(CATEGORIES)),("rarity",len(RARITIES)),("status",len(STATES)))[k]
        setattr(self,attr,(getattr(self,attr)+d)%maxi)
        self.index=self.top=0
        self.refresh()

    def update(self,presses,taps,shoulders=0):
        import audio
        taps=[(x//4,y//4) for x,y in taps]
        if "cancel" in presses or (self.detail and any(x>=self.w-33 and y>=132 for x,y in taps)):
            if self.detail: self.detail=False
            else: self.done=True
            audio.sfx("back")
            return
        if self.detail:
            if "affirm" in presses: self.detail=False
            return
        self.refresh()
        for key,j,d in (("left",0,-1),("right",0,1),("select",1,1),("start",2,1)):
            if key in presses:
                self.cycle(j,d)
                audio.sfx("move")
        if shoulders:
            self.cycle(0,shoulders)
            audio.sfx("move")
        for k,y in (("up",-1),("down",1)):
            if k in presses and self.rows:
                self.index=(self.index+y)%len(self.rows)
                self.refresh()
                audio.sfx("move")
        for x,y in taps:
            if 26<=y<42:
                if x<24 or x>=self.w-24:
                    self.cycle(0,-1 if x<24 else 1)
                else:
                    self.cycle(1)
                audio.sfx("select")
                return
            i=self.top+(y-TOP)//ROW
            if 5<=x<self.w-5 and TOP<=y<TOP+VISIBLE*ROW and 0<=i<len(self.rows):
                if self.index==i: self.detail=True
                self.index=i
                audio.sfx("select")
            elif PREVIEW_TOP<=y<PREVIEW_BOTTOM and self.rows:
                self.detail=True
                audio.sfx("select")
        if "affirm" in presses and self.rows:
            self.detail=True
            audio.sfx("select")

    def art(self,a,hide):
        n=a["id"]
        return dict(color=P.GREY_D if hide else BADGES.get(a["rarity"],color(a,pygame.time.get_ticks())),
                    art="lock" if hide else SPECIAL_ICONS.get(n,a["category"]))

    def draw(self,screen):
        import display
        import opening_canvas
        self.refresh()
        w=self.w=opening_canvas.width()
        if self.stage is None or self.stage.get_width()!=w:
            self.stage=pygame.Surface((w,144),pygame.SRCALPHA)
            self.ui_frame=pygame.Surface((w*4,576),pygame.SRCALPHA)
            self.frame=pygame.Surface((w*4,576)).convert()
        s=self.stage
        unlocked=A.earned()
        total=A.count()
        s.fill((0,0,0,0))

        P.window(s,(2,2,w-4,21),P.NAVY,P.INK,P.GOLD_D)
        pygame.draw.line(s,P.GOLD,(4,4),(w-5,4))
        s.blit(trophy_sprite(),(8,7))
        ink(s,"Trophies",24,7,P.CREAM)
        rx=w-11
        maximum=len(A.CATALOG)
        right(s,f"{total}/{maximum}",rx,7,P.GOLD_L)
        pygame.draw.rect(s,P.BLUE,(rx-28,16,28,2))
        pygame.draw.rect(s,P.GOLD,(rx-28,16,round(28*total/max(1,maximum)),2))

        P.window(s,(2,26,w-4,16))
        for x,letter in ((6,"L"),(w-21,"R")):
            P.window(s,(x,29,15,10),P.TINT if hasattr(P,"TINT") else P.PAPER,P.NAVY,P.SKY)
            center(s,letter,x+7,30,P.NAVY)
        arrow(s,26,34,False,P.NAVY)
        arrow(s,w-29,34,True,P.NAVY)
        cat=CATEGORIES[self.category]
        if self.rarity: cat+=" / "+RARITIES[self.rarity].title()
        if self.status: cat+=" / "+STATES[self.status]
        center(s,cat,w//2,29,P.INK,w-65)

        P.window(s,(2,45,w-4,57))
        r=2
        for j,a in enumerate(self.rows[self.top:self.top+VISIBLE]):
            i=self.top+j
            y=TOP+j*ROW
            active=self.index==i
            key=str(a["id"])
            done=key in unlocked
            hide=a["secret"] and not done
            pygame.draw.line(s,P.PAPER,(7,y+16),(w-8,y+16))
            if active:
                P.window(s,(5,y,w-10,16),P.NAVY,P.GOLD_D,P.GOLD_L)
                arrow(s,8,y+8,True,P.GOLD_L)
            badge(s,15,y+1,self.art(a,hide),active)
            prog=A.run(self.pd)["progress"].get(key)
            if key == str(A.COMPLETIONIST) and not done:
                prog = (sum(have == total for have, total in A.completionist_progress()), 3)
            state="Done" if done else "Secret" if hide else (
                f"{prog[0]}/{prog[1]}" if prog and prog[1]>1 else "Locked")
            state_c=P.GOLD_L if active else DONE if done else P.GREY_D if hide else P.NAVY
            sw=P.text_w(state)
            if done and not active:
                pygame.draw.rect(s,PALE_GREEN,(w-14-sw,y+4,sw+6,9))
                pygame.draw.lines(s,DONE,False,[(w-18-sw,y+9),(w-16-sw,y+11),(w-13-sw,y+6)])
            right(s,state,w-11,y+5,state_c)
            ink(s,"???" if hide else a["name"],33,y+5,P.CREAM if active else P.INK,w-50-sw)

        P.window(s,(2,PREVIEW_TOP,w-4,PREVIEW_BOTTOM-PREVIEW_TOP),PALE,P.NAVY,P.GOLD_D)
        if self.rows:
            a=self.rows[self.index]
            key=str(a["id"])
            done=key in unlocked
            hide=a["secret"] and not done
            badge(s,6,(PREVIEW_TOP+PREVIEW_BOTTOM-18)//2,self.art(a,hide),False,big=True)
            requirement=a["requirement"].replace("Pokémon","Pokemon")
            lines=P.wrap(requirement,w-35)
            prog=A.run(self.pd)["progress"].get(key)
            if key == str(A.COMPLETIONIST) and not done:
                prog = (sum(have == total for have, total in A.completionist_progress()), 3)
            visible=lines[:3]
            if len(lines)>3:
                visible[-1]=P.fit(visible[-1]+"...",w-35)
            show_progress = len(lines)<=1 and prog and prog[1]>1
            content_height = max(1, len(visible))*TEXT_LINE - 1 + (11 if show_progress else 0)
            text_y = (PREVIEW_TOP + PREVIEW_BOTTOM - content_height)//2
            for j,line in enumerate(visible):
                ink(s,line,29,text_y+j*TEXT_LINE,P.INK,w-35)
            if show_progress:
                value,goal=prog
                for j in range(10):
                    rect=pygame.Rect(30+j*8,text_y+13,7,5)
                    pygame.draw.rect(s,P.NAVY,rect)
                    pygame.draw.rect(s,P.GOLD if (goal if done else value)*10>=(j+1)*goal else P.GREY,rect.inflate(-2,-2))
                right(s,f"{goal if done else value}/{goal}",w-10,text_y+11,P.NAVY)
        else:
            ink(s,"No matching achievements.",7,115,P.INK,w-15)

        if self.detail and self.rows:
            self.draw_detail(s,self.rows[self.index])
        from tcg_ui import PACK_SHADE_ALPHA, dim
        if w==160:
            self.frame.blit(screen,(0,0))
        else:
            self.frame.blit(display.wide_backdrop(screen,self.frame.get_size()),(0,0))
        dim(self.frame, PACK_SHADE_ALPHA)
        # Scale only the interface; the map keeps its native pixels in all modes.
        pygame.transform.scale(s,self.ui_frame.get_size(),self.ui_frame)
        self.frame.blit(self.ui_frame,(0,0))
        if w==160:
            screen.blit(self.frame,(0,0))
        else:
            display.want_canvas(self.frame)

    def draw_detail(self,s,a):
        P.dim_background(s, 145)
        n=a["id"]
        done=str(n) in A.earned()
        hide=a["secret"] and not done
        w=self.w
        off=max(6,(w-187)//2)
        available_width=w-2*off-13
        requirements=P.wrap(a["requirement"].replace("Pokémon","Pokemon"),available_width)
        unavailable=A.UNAVAILABLE.get(n)
        note=P.wrap(unavailable,available_width) if unavailable and not done else []
        height=max(80,44+TEXT_LINE*(len(requirements)+len(note))+(3 if note else 0))
        top=(144-height)//2
        panel=(off,top,w-2*off,height)
        P.window(s,panel,PALE,P.NAVY,P.GOLD_D)
        pygame.draw.rect(s,P.NAVY,(off+2,top+2,panel[2]-4,23))
        badge(s,off+5,top+5,self.art(a,hide),False,big=True)
        ink(s,"???" if hide else a["name"],off+27,top+6,P.CREAM,panel[2]-33)
        ink(s,("Secret" if hide else a["rarity"].title())+" / "+("Done" if done else "Locked"),
            off+27,top+16,P.GOLD_L,panel[2]-33)
        y=top+28
        for line in requirements:
            ink(s,line,off+6,y,P.INK,available_width)
            y+=TEXT_LINE
        if note:
            y+=3
            for line in note:
                ink(s,line,off+6,y,P.RED_D,available_width)
                y+=TEXT_LINE
        right(s,"B Back",w-off-6,top+height-12,P.NAVY)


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
