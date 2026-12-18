"""Game Boy Color skin for the four deck slots. Uses the same input rectangles as DeckSlots."""
import pygame
import pause_art as P
import tcg_ui as U
import deck_slots as D

W, H = 256, 144
GOLD = (255, 237, 182)


def rect(r):
    return pygame.Rect(r.x//4, r.y//4, (r.right+2)//4-r.x//4, (r.bottom+2)//4-r.y//4)


def txt(s,value,x,y,col=P.INK,width=None):
    P.text(s,P.fit(value,width) if width is not None else value,x,y,col)


def center(s,value,x,y,col=P.INK,width=None):
    if width is not None:
        value=P.fit(value,width)
    txt(s,value,x-P.text_w(value)//2,y,col)


def right(s,value,x,y,col=P.INK):
    txt(s,value,x-P.text_w(value),y,col)


def panel(s,r,selected=False,fill=P.CREAM):
    P.window(s,r,fill,P.NAVY,P.SKY)
    if selected:
        pygame.draw.rect(s,P.GOLD_D,r.inflate(-2,-2),1)
        pygame.draw.line(s,P.GOLD,(r.x+2,r.y+2),(r.right-3,r.y+2))


def strip(s,r,fill=P.NAVY):
    pygame.draw.rect(s,fill,r)


def flag(s,x,y,direction=1,col=P.GOLD_L):
    pygame.draw.polygon(s,col,((x,y-3),(x+direction*4,y),(x,y+3)))


def card_icon(s,r,kind,enabled,selected):
    panel(s,r,selected,P.NAVY if selected else P.PAPER)
    x,y=r.center
    fg=P.GOLD_L if selected else P.NAVY if enabled else P.GREY
    if kind=="edit":
        pygame.draw.line(s,fg,(x-3,y+3),(x+3,y-3),2)
        s.set_at((x-4,y+4),fg)
    elif kind=="copy":
        pygame.draw.rect(s,fg,(x-4,y-4,5,6),1)
        pygame.draw.rect(s,fg,(x-1,y-1,5,6),1)
    else:
        pygame.draw.rect(s,fg,(x-2,y-1,5,5),1)
        pygame.draw.line(s,fg,(x-3,y-2),(x+3,y-2))
        pygame.draw.line(s,fg,(x-1,y-3),(x+1,y-3))


def dim(s):
    P.dim_background(s)


def draw(slots):
    s=getattr(slots,"_gbc_stage",None)
    if s is None:
        s=slots._gbc_stage=pygame.Surface((W,H)).convert()
    s.fill(P.INK)
    now=pygame.time.get_ticks()
    top=pygame.Rect(3,3,W-6,19)
    panel(s,top,True,P.NAVY)
    rows,pal=P.ICONS["deck"]
    P.grid(s,rows,12,8,pal)
    txt(s,"Decks",27,9,P.CREAM)
    count=f"{sum(bool(d) for d in slots.pd.decks)}/4 Slots"
    right(s,count,top.right-8,9,P.GOLD_L)

    for i,original in enumerate(D.CARD_RECTS):
        r=rect(original)
        x,y=r.topleft
        deck=slots.pd.decks[i]
        selection=i==slots.i
        active=bool(deck) and i==slots.pd.deck_slot
        panel(s,r,selection,P.CREAM)
        title_color=P.NAVY if selection else P.PAPER
        strip(s,(x+2,y+3,r.w-4,12),title_color)
        if selection:
            flag(s,x+6,y+8)
        txt(s,f"{i+1}",x+15,y+5,P.GOLD_L if selection else P.NAVY)
        name=slots.name_of(i) if deck else "Empty slot"
        name_x=x+40
        name_color=P.CREAM if selection else P.INK
        if slots.naming and slots.naming["slot"]==i:
            name=slots.pd.deck_names[i]
            if (now//400)%2==0:
                pygame.draw.line(s,P.GOLD_D,(name_x+min(P.text_w(name),r.w-47)+1,y+5),
                                 (name_x+min(P.text_w(name),r.w-47)+1,y+12))
        txt(s,name,name_x,y+5,name_color,r.w-45)
        col=D.TYPE_COL.get(D.theme_of(slots.pd,i),D.DIM)
        box=D.box_image(col,tuple(D.emblems_of(slots.pd,i)),empty=not deck,mark=slots.mark_of(i))
        height=27 if active else 30
        img=pygame.transform.scale(box,(round(box.get_width()*height/box.get_height()),height))
        s.blit(img,img.get_rect(midtop=(x+20,y+14 if active else y+16)))
        if active:
            label="In Use"
            tw=P.text_w(label)+5
            strip(s,(x+20-tw//2,y+41,tw,8),(213,236,201))
            center(s,label,x+20,y+41,P.GREEN_D)
        if deck:
            kinds={"pokemon":0,"trainer":0,"energy":0}
            for key,n in deck.items():
                if key in D.CARDS:
                    kinds[D.CARDS[key].kind]+=n
            for j,t in enumerate(D.deck_types(deck)[:2]):
                en=U.energy_icon(t,9)
                s.blit(en,(name_x+j*11,y+17))
            for j,(kind,letter,shade) in enumerate((("pokemon","P",P.RED_D),("trainer","T",P.NAVY),("energy","E",P.GREEN_D))):
                txt(s,f"{letter}{kinds[kind]}",x+63+j*18,y+19,shade)
            n=sum(deck.values())
            txt(s,f"{n}/60",name_x,y+36,P.NAVY if n==D.DECK_SIZE else P.RED_D)
        else:
            txt(s,"Press A to build",name_x,y+20,P.GREY_D)
        for kind,b in D.button_rects(original).items():
            card_icon(s,rect(b),kind,bool(deck) or kind=="edit",selection and slots.part==kind)

    b=rect(D.BACK)
    panel(s,b,False,P.NAVY)
    flag(s,b.x+10,b.centery,-1,P.CREAM)
    txt(s,"Back",b.x+19,b.y+3,P.CREAM)
    helpbox=pygame.Rect(b.right+4,b.y,W-b.right-10,b.h)
    panel(s,helpbox,False,GOLD)
    msg=slots.note if slots.note and now-slots.note_t<3500 else "D-Pad: Choose   A: Options   B: Back"
    txt(s,msg,helpbox.x+4,helpbox.y+3,P.INK,helpbox.w-8)

    if slots.pick:
        draw_themes(s,slots)
    if slots.menu:
        dim(s)
        i=slots.menu["slot"]
        outer,rows=slots.menu_rects()
        outer=rect(outer)
        panel(s,outer,True)
        strip(s,(outer.x+2,outer.y+3,outer.w-4,12))
        center(s,slots.name_of(i),outer.centerx,outer.y+5,P.CREAM,outer.w-13)
        for j,(key,row) in enumerate(zip(slots.menu_items(i),rows)):
            r=rect(row)
            sel=j==slots.menu["k"]
            if sel:
                strip(s,r,P.RED_D if key=="delete" else P.NAVY)
                flag(s,r.x+4,r.centery)
            else:
                pygame.draw.line(s,P.PAPER,(r.x+1,r.bottom),(r.right-2,r.bottom))
            txt(s,slots.MENU_LABELS[key],r.x+12,r.y+2,P.CREAM if sel else P.INK,r.w-15)
    if slots.ask:
        dim(s)
        box=rect(pygame.Rect(292,200,440,200))
        panel(s,box,True)
        strip(s,(box.x+2,box.y+3,box.w-4,12))
        center(s,f"Delete Deck {slots.ask['slot']+1}?",box.centerx,box.y+5,P.CREAM)
        center(s,"Your cards stay in the album.",box.centerx,box.y+20,P.INK,box.w-8)
        for b,label,on in zip(slots.ask_buttons(),("Delete","Keep"),(slots.ask["yes"],not slots.ask["yes"])):
            r=rect(b)
            panel(s,r,on,(P.RED_D if label=="Delete" else P.NAVY) if on else P.PAPER)
            center(s,label,r.centerx,r.y+3,P.CREAM if on else P.INK)
    pygame.transform.scale(s,(D.W,D.H),slots.canvas)
    return slots.canvas


def draw_themes(s,slots):
    dim(s)
    b=rect(slots.pick_box())
    panel(s,b,True)
    strip(s,(b.x+2,b.y+3,b.w-4,12))
    center(s,f"Deck {slots.pick['slot']+1}: Box & Type",b.centerx,b.y+6,P.CREAM,b.w-12)
    chosen=slots.pick["chosen"]
    for j,(typ,btn) in enumerate(zip(D.THEMES,slots.theme_rects())):
        r=rect(btn)
        selected=slots.pick["row"]=="types" and j==slots.pick["k"]
        panel(s,r,selected or typ in chosen,P.NAVY if selected else P.PAPER)
        icon=U.energy_icon(typ,11)
        s.blit(icon,icon.get_rect(center=r.center))
        if typ in chosen:
            txt(s,str(chosen.index(typ)+1),r.right-6,r.y+2,P.GOLD_L if selected else P.RED_D)
    pr=rect(slots.preview_rect())
    box=D.box_image(D.TYPE_COL[chosen[0]],tuple(chosen),mark=slots.mark_of(slots.pick["slot"]))
    s.blit(pygame.transform.scale(box,pr.size),pr)
    if slots.pick["row"]=="mark":
        mx,my=D.mark_point(slots.mark_of(slots.pick["slot"]))
        pygame.draw.circle(s,P.GOLD_D,(pr.x+int(mx*D.DeckSlots.PREVIEW_K/2),
                                      pr.y+int(my*D.DeckSlots.PREVIEW_K/2)),12,1)
    x=pr.right+8
    txt(s,D.TYPE_WORD[chosen[0]]+" Deck",x,53,P.NAVY,b.right-x-4)
    for n,line in enumerate(("Pick up to 3 Energies.","The first sets the box colour.",
                            "Tap the box to move the icons.","Pad: A picks. SELECT moves.")):
        txt(s,line,x,65+n*10,P.INK,b.right-x-4)
    r=rect(slots.done_rect())
    panel(s,r,True,P.NAVY)
    center(s,"Done",r.centerx,r.y+3,P.CREAM)
