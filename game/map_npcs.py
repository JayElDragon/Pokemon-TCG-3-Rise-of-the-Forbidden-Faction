import os
import characters
import map_helpers
import pygame
import ui



vertical_modifier=-192

def _water_scene(sheet_index, x, y, facing, still=False):
    """Malinda's report at the Water Club (user, 2026-12-16: the scene had nobody in it)."""
    class Scene:
        def __init__(self):
            self.loaded_sprites = characters.load_sprites_from_sheet(characters.spritesheet_gb3, sheet_index)
            self.sprite = characters.NPC(x, y, self.loaded_sprites, facing)
            self.sprite.still = still          # Malinda doesn't walk in place
            self.rect = self.sprite.rect
    return Scene


WaterSceneMalinda = _water_scene(1, 416, 576, "down", still=True)
WaterSceneGrass = _water_scene(2, 352, 704, "up")
WaterSceneLightning = _water_scene(3, 480, 704, "up")


class OpeningCutsceneMalinda():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,1)
        self.sprite=characters.NPC(288,128+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect


class OpeningCutsceneGrass():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,2)
        self.sprite=characters.NPC(256,0+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutsceneNormal():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,10)
        self.sprite=characters.NPC(320,0+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutsceneFire():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,4)
        self.sprite=characters.NPC(256,-64+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutsceneWater():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,5)
        self.sprite=characters.NPC(320,-64+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutsceneGround():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,6)
        self.sprite=characters.NPC(256,-128+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutscenePoison():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,7)
        self.sprite=characters.NPC(320,-128+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutsceneFlying():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,8)
        self.sprite=characters.NPC(256,-192+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutscenePsychic():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,9)
        self.sprite=characters.NPC(320,-192+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect

class OpeningCutsceneLightning():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,3)
        self.sprite=characters.NPC(256,-832+vertical_modifier, self.loaded_sprites,"down")
        self.sprite.clip_top=24   # they come out of the FF base's door, not through its wall
        self.rect=self.sprite.rect


#Mason's Lab



class DrMason():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_gb3,0)
        self.sprite=characters.NPC(448,192, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,2,0)
        self.text="Good luck! We're all counting on you!"

    '''def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Dr. Máson",profile_image=self.portrait,duel=False)
       ''' 
    
    def interact_object(self,inner_context):
        import tcg_decks
        pd = inner_context.player_data
        if pd.deck:
            map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Dr. Máson",profile_image=self.portrait,duel=False)
            return
        em = inner_context.event_manager
        kw = {"name_text": "Dr. Máson", "profile_image": self.portrait}
        em.add_event(map_helpers.dialogue_facing,[inner_context.player_character,self])
        for line in ["Ah, good, you're here! I'm afraid we have something of a situation. Hooligans from a criminal organization have taken over the card clubs here on TCG Island!",
                     "They call themselves the Forbidden Faction, and they use powerful forbidden cards in their decks. You beat Team Great Rocket last time, so you're the perfect person for the job!",
                     "Now, which deck did you bring to TCG Island?"]:
            map_helpers.queue_text(inner_context, line, kw)
        brought = ui.OverworldChoice(inner_context.screen, [("Ferocious Charizard Deck", 0), ("Mighty Venusaur Deck", 1), ("Unstoppable Blastoise Deck", 2)])
        em.add_event(brought.reset)
        em.add_event(brought.render, [inner_context.event_list], persistent_condition=brought.active)

        def remember():     # the deck the player "brought": the impostor plays it in part C (ending_story.md)
            pd.event_flags["brought_deck"] = ("fire", "grass", "water")[brought.result]
        em.add_event(remember)
        map_helpers.queue_text(inner_context, "...what do you mean, you can't find your deck? Oh, dear. Well... help yourself to anything in the desk drawer. It's not much, but it's better than nothing.", kw)
        pick = ui.OverworldChoice(inner_context.screen, [(tcg_decks.STARTERS[k][0], k) for k in ("fire", "grass", "water")], "Take which deck from the drawer?")
        em.add_event(pick.reset)
        em.add_event(pick.render, [inner_context.event_list], persistent_condition=pick.active)

        def give():
            from tcg.cards import deck_list
            # Existing saves without a creation marker keep the original starter.
            tier = pd.event_flags.get("starter_difficulty", "normal")
            name, spec = tcg_decks.starter_deck(pick.result, tier)
            lst = deck_list(spec)
            pd.deck = dict(lst)
            pd.deck_name = name
            import achievements
            achievements.starter(pd)
            for cid, n in tcg_decks.starter_collection(lst, tier).items():
                pd.card_pool[cid] = max(pd.card_pool.get(cid, 0), n)
            map_helpers.autosave(inner_context)

        em.add_event(give)
        map_helpers.queue_text(inner_context, lambda: "%s obtained the %s!" % (pd.player_name, tcg_decks.STARTERS[pick.result][0]))
        map_helpers.queue_text(inner_context, "The clubs are still open. Beat their members and the masters will face you.", kw)
        map_helpers.queue_text(inner_context, "Their medals unlock new booster sets at the shops. Start with a club that looks interesting.", kw)
        em.add_event(inner_context.map_input_lock.unlock)
        inner_context.map_input_lock.lock()

class Sam():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(2*64,7*64, self.loaded_sprites,"right")
        self.rect=self.sprite.rect
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,0,1)
        self.text = ["Start with a Basic Pokemon in the Active Spot.",
                     "Put a spare Basic on your Bench. If your Active goes down and nobody can take its place, the duel's over."]
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Sam",profile_image=self.portrait,duel=False)
        
class LabTechCenterTopRight():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(11*64,4*64, self.loaded_sprites,"left")
        self.rect=self.sprite.rect
        self.text = "I gave away all our spare Energy. Great for the duellists. Less great for my inventory."
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Lab Tech",duel=False)
        
class LabTechCenterBottomRight():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(10*64,10*64, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        self.text="Thanks to recent card science breakthroughs, the same card can now be placed in multiple decks at the same time! I realize this breaks the laws of physics, but it's so convenient!"
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Lab Tech",duel=False)

class LabTechCenterBottomLeft():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(5*64,11*64, self.loaded_sprites,"right")
        self.rect=self.sprite.rect
        text1="One of the other technicians called me an NPC with only two lines."
        text2="What did he mean by that?"
        self.text=[text1,text2]
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Lab Tech",duel=False)

class Aaron():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(4*64,4*64, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        self.text="This room holds the auto deck system, but it's completely broken. Nobody ever used it, though, so it was months before anybody noticed."
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,1,1)
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Aaron",profile_image=self.portrait,duel=False)

class LabTechRightBottom():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(5*64,8*64, self.loaded_sprites,"left")
        self.rect=self.sprite.rect
        self.text="Dr. Mason? I thought he already left for his vacation."
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Lab Tech",duel=False)

class LabTechLeftTop():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(2*64,4*64, self.loaded_sprites,"left")
        self.rect=self.sprite.rect
        self.text1="Shhh! Don't tell anyone; I'm taking a break."
        self.text2="The air has a pungent odor..."
    
    def interact_object(self,inner_context):
        '''Note that this one doesn't use the helper function, because I 
        need the first box to have his name and the second one to 
        not have his name.'''
        inner_context.event_manager.add_event(map_helpers.dialogue_facing,[inner_context.player_character,self])
        inner_context.event_manager.add_event(inner_context.current_dialogue.__init__,[inner_context.screen,self.text1],{"name_text":"Lab Tech"})
        inner_context.event_manager.add_event(inner_context.current_dialogue.render,[inner_context.event_list],persistent_condition=inner_context.current_dialogue.check_remaining_text)
        inner_context.event_manager.add_event(inner_context.current_dialogue.__init__,[inner_context.screen,self.text2])
        inner_context.event_manager.add_event(inner_context.current_dialogue.render,[inner_context.event_list],persistent_condition=inner_context.current_dialogue.check_remaining_text)
        inner_context.event_manager.add_event(inner_context.map_input_lock.unlock)
        inner_context.map_input_lock.lock()

class LabTechLeftBottom():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,4)
        self.sprite=characters.NPC(10*64,7*64, self.loaded_sprites,"left")
        self.rect=self.sprite.rect
        self.text="""We finally got these numbered ping-pong tables installed! Too bad the paddles are still on back-order.
Well, at least I can still practice on the cutting-edge computer simulation in the other room."""

    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Lab Tech",duel=False)


#Fighting Club


class Tyler():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,14)
        self.sprite=characters.NPC(7*64,7*64, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        text1="""The first rule of the Fighting Club is: you don't talk about the Fighting Club."""
        text2="""I mean, unless you really want to.
We don't really enforce that rule."""
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,0,9)
        self.text=[text1,text2]
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Tyler",profile_image=self.portrait,reward=["tylercard"])
        
class Norton():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,14)
        self.sprite=characters.NPC(9*64,5*64, self.loaded_sprites,"up")
        self.rect=self.sprite.rect
        text1="""(So he was a hallucination the entire time. What a twist!)"""
        text2="""Oh, hello! I was just playing this video game. Did you want to duel?"""
        self.text=[text1,text2]
        self.post_duel_text="Maybe I'M not real! Whooo-ooo-ooo! Spooky!"
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,1,9)
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Norton",profile_image=self.portrait,post_duel_text=self.post_duel_text,reward=["nortoncard"])

class Helena():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,18)
        self.sprite=characters.NPC(3*64,6*64, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        self.text="""We are a generation of duelists, raised by Pokemon cards. And I'm wondering if more Pokemon cards are really the answer."""
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,2,9)
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Helena",profile_image=self.portrait,reward=["helenacard"])


class Brad():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,33)
        self.sprite=characters.NPC(5*64,3*64, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        self.text="""Do you know what a Supporter is? It's just a trainer card. So why do people like you and me know what a Supporter is?"""
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,3,9)
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Brad",profile_image=self.portrait)
        
        
        
#Water Club


class Sara():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,22)
        self.sprite=characters.NPC(5*64,11*64, self.loaded_sprites,"right")
        self.rect=self.sprite.rect
        self.text="""My water deck will sweep you away like a raging tsunami!"""
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,0,5)
        self.player_won_text="Oh. It was more like a sprinkle."
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Sara",profile_image=self.portrait,player_won_text=self.player_won_text)

class Joshua():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,24)
        self.sprite=characters.NPC(8*64,7*64, self.loaded_sprites,"left")
        self.rect=self.sprite.rect
        self.text="""I love swimming... but why do my cards keep getting wet?"""
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,1,5)
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Joshua",profile_image=self.portrait)


class Amanda():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,23)
        self.sprite=characters.NPC(10*64,10*64, self.loaded_sprites,"left")
        self.rect=self.sprite.rect
        self.text = "Everyone here talks about going with the flow. I prefer making you swim against it."
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,2,5)
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self, inner_context, self.text, name_text="Amanda", profile_image=self.portrait,
                                  player_won_text="You waited for the right turn. I didn't.",
                                  player_lost_text="You don't have to take every opening I give you.")


class Amy():
    def __init__(self):
        self.loaded_sprites=characters.load_sprites_from_sheet(characters.spritesheet_tcg2,29)
        self.sprite=characters.NPC(10*64,4*64, self.loaded_sprites,"down")
        self.rect=self.sprite.rect
        self.text="""Warm sands and a cool drink. It doesn't get much better than this."""
        self.portrait=characters.load_portrait_from_sheet(characters.portrait_sheet_GB2,3,5)
        #note: still needs "Oh hell, yes." if you select "yes" to duel her.
    
    def interact_object(self,inner_context):
        map_helpers.dialogue_duel(self,inner_context,self.text,name_text="Amy",profile_image=self.portrait)


# ---------------------------------------------------------------- club duellists (new clubs)
# Each one: sprite row on the TCG2 sheet, portrait cell on the GB2 profile sheet, tile, facing,
# lines before the duel and what they say when the player wins. Masters hand out the club medal
# (see tcg_decks.CLUBS and map_helpers.dialogue_duel).

# walking sprites the user drew (tools/user_sprites.py): name -> strip in assets/npc sprites/neo
HD_SPRITES = {"Greeter": "greeter_hd", "Juno": "juno_hd", "Kit": "kit_hd", "Pupil Timmy": "timmy_hd",
              "Scholar Ingrid": "ingrid_hd", "Stadium Fan": "stadiumfan_hd", "Traveller": "traveller_hd",
              "Cyrus": "cyrus_hd", "Pupil Benji": "benji_hd", "Pupil Rosa": "rosa_hd",
              "King Vanillicci": "vanillicci_hd", "Rolando": "rolando_hd",
              "Blaise": "blaise_hd"}          # the user's grid drawing (tools/art/blaise_src)


class ClubDuellist():
    portrait_sheet = "GB2"   # or "GB3"; portrait_cell None means no portrait
    name = ""
    sprite_row = 4
    portrait_cell = (0, 0)
    tile = (1, 1)
    facing = "down"
    text = ""
    won = None
    lost = None

    sprite_sheet = "tcg2"    # "gb3", or ("author sheet.png", row) for the author's Neo sheets
    portrait_file = None     # a portrait of its own in assets/duellists

    def __init__(self):
        if self.name in HD_SPRITES and not isinstance(self.sprite_sheet, tuple):
            self.sprite_sheet = ("hd", HD_SPRITES[self.name])
        if isinstance(self.sprite_sheet, tuple) and self.sprite_sheet[0] == "hd":
            # already at screen size: 10 frames 68 px apart, 64 wide, as tall as the strip
            strip = pygame.image.load(os.path.join("assets", "npc sprites", "neo", self.sprite_sheet[1] + ".png")).convert_alpha()
            self.loaded_sprites = [strip.subsurface((i * 68 + 4, 0, 64, strip.get_height())) for i in range(10)]
        elif isinstance(self.sprite_sheet, tuple) and self.sprite_sheet[0] == "neo":
            strip = pygame.image.load(os.path.join("assets", "npc sprites", "neo", self.sprite_sheet[1] + ".png")).convert_alpha()
            self.loaded_sprites = characters.load_sprites_from_sheet(strip, 0)
        elif isinstance(self.sprite_sheet, tuple):
            self.loaded_sprites = characters.load_sprites_from_author_sheet(*self.sprite_sheet)
        else:
            sheet = characters.spritesheet_gb3 if self.sprite_sheet == "gb3" else characters.spritesheet_tcg2
            self.loaded_sprites = characters.load_sprites_from_sheet(sheet, self.sprite_row)
        recolor = getattr(self, "sprite_recolor", None)
        if recolor:
            for frame in self.loaded_sprites:
                with pygame.PixelArray(frame) as pixels:
                    pixels.replace(*recolor)
        self.sprite = characters.NPC(self.tile[0] * 64, self.tile[1] * 64, self.loaded_sprites, self.facing)
        self.rect = self.sprite.rect
        if self.portrait_file:
            self.portrait = characters.load_portrait_file(self.portrait_file)
        elif self.portrait_cell is None:
            self.portrait = None
        elif self.portrait_sheet == "GB3":
            self.portrait = characters.load_portrait_from_sheet_GB3(*self.portrait_cell)
        else:
            self.portrait = characters.load_portrait_from_sheet(characters.portrait_sheet_GB2, *self.portrait_cell)

    def interact_object(self, inner_context):
        map_helpers.dialogue_duel(self, inner_context, self.text, name_text=self.name, profile_image=self.portrait,
                                  player_won_text=self.won, player_lost_text=self.lost)


def club_duellist(name, sprite_row, portrait_cell, tile, facing, text, won=None, lost=None, sheet="GB2",
                  portrait_file=None):
    return type(name.replace(" ", "").replace(".", ""), (ClubDuellist,), dict(
        name=name, sprite_row=sprite_row, portrait_cell=portrait_cell, tile=tile, facing=facing,
        text=text, won=won, lost=lost, portrait_sheet=sheet, portrait_file=portrait_file))


class JayIshiharaGuest(ClubDuellist):
    name = "Jay"
    tile = (7, 3)
    facing = "down"
    sprite_sheet = ("hd", "jay_hd")
    portrait_file = "neo/jay.png"
    greeted_flag = "met_jay_at_ishiharas_house"
    four_flag = "jay_four_medal_gift"
    eight_flag = "jay_eight_medal_gift"
    four_card = "base1-74"  # Item Finder
    eight_card = "basep-41"  # Lucky Stadium (promo)

    def __init__(self):
        super().__init__()
        self.talking = characters.load_portrait_file("neo/jay_talk.png")
        self.smile = characters.load_portrait_file("neo/jay_laugh.png")
        self.doubt = characters.load_portrait_file("neo/jay_doubt.png")
        self.tongue = characters.load_portrait_file("neo/jay_wink.png")
        # Paint on the portrait's native 4x pixel grid without changing the shared wink.
        for y, x, w, ink in (
            (29, 22, 5, (106, 32, 68)),
            (30, 22, 5, (106, 32, 68)),
            (30, 24, 2, (252, 116, 145)),
            (31, 23, 4, (252, 116, 145)),
            (32, 23, 4, (229, 81, 120)),
            (33, 24, 2, (213, 67, 107)),
            (31, 24, 1, (255, 164, 169)),
        ):
            pygame.draw.rect(self.tongue, ink, (x * 4, y * 4, w * 4, 4))

    def interact_object(self, inner_context):
        from gauntlet import Gauntlet
        import tcg_decks
        from tcg.cards import CARDS

        g = Gauntlet(inner_context)
        pd = inner_context.player_data
        flags = pd.event_flags
        medals = len(tcg_decks.medals(pd.beaten))
        left_island = flags.get("neo_arrived") or flags.get("nightmare_done")

        def say(text, face=None, *, kooky=None, plus=None):
            if ng_plus and plus is not None:
                text = plus
            elif imakooky and kooky is not None:
                text = kooky
            g.steps.append(g.say(text, self.name, face if face is not None else self.talking))

        def give(card):
            def grant(gt):
                save = lambda: map_helpers.autosave(inner_context, record_trophies=False)
                if pd.claim_jay_gift(card, save):
                    import audio
                    audio.sfx("select")
                    gt.insert([gt.say("You received " + CARDS[card].name + "!")])
                else:
                    gt.stop()
                    gt.insert([gt.say("That didn't save. Talk to me again and I'll try once more.",
                                      self.name, self.doubt)])
            g.steps.append(("call", grant))

        import difficulty
        imakooky = difficulty.imakooky(pd)
        ng_plus = bool(flags.get("ng_plus"))
        if imakooky and not ng_plus and not flags.get("jay_imakooky_greeted"):
            say("Oh, you're back! On Imakooky this time?", self.smile)
            say("You reallly like a good challenge huh?", self.tongue)
            g.steps.append(("call", lambda _g: flags.update({"jay_imakooky_greeted": True})))

        first_visit = not flags.get(self.greeted_flag)
        missed_visit = bool(flags.get("jay_missed_island_visit"))
        if first_visit and left_island and not (flags.get(self.four_flag) or flags.get(self.eight_flag)):
            missed_visit = True
        if first_visit:
            if ng_plus:
                if imakooky:
                    say("Back for another run? And you picked Imakooky? You really like a good challenge, huh?", self.tongue)
                    g.steps.append(("call", lambda _g: flags.update({"jay_imakooky_greeted": True})))
                else:
                    say("Look who's back. New run, same song. What, you thought I'd change it?", self.smile)
            elif not imakooky:
                say("Hey! I'm Jay. I made this game.")
                say("That world you're living in? Yeah, I built that too.", self.smile)
            if not missed_visit:
                def remember_visit(_g):
                    flags[self.greeted_flag] = True
                    map_helpers.autosave(inner_context)

                g.steps.append(("call", remember_visit))
        if missed_visit:
            if first_visit:
                say("Two exclusive cards and a shiny trophy.", self.smile,
                    kooky="Two exclusive cards and a shiny trophy. Sound familiar?",
                    plus="You came all the way back from Neo to check on my cards, didn't you?")
                say("That's what you could've walked out of here with if you'd stopped by before your flight.", self.doubt, kooky="You had to talk to me BEFORE flying to Neo. Imakooky doesn't get a do-over.",
                    plus="I set aside two cards each run. You had to come see me before your first flight to Neo.")
                say("Guess someone isn't getting that trophy", self.tongue,
                    kooky="Guess someone still isn't getting that trophy.",
                    plus="I'd make an exception, but then I'd have to admit I make the rules.")

                def remember_missed_visit(_g):
                    flags.update({self.greeted_flag: True, "jay_missed_island_visit": True})
                    map_helpers.autosave(inner_context)

                g.steps.append(("call", remember_missed_visit))
            else:
                say("That deal ended when your plane took off.", self.doubt, plus="You can come back from Neo. The offer can't.")
        elif medals >= 4 and not flags.get(self.four_flag):
            say("Well, look at you, Mr. Main Character. Four medals and everything!", self.smile, kooky="Four medals on Imakooky? Look at you, Mr. Main Character.",
                plus="Four medals already? Here I was, still on the same song.")
            say("Here, you've earned this.", kooky="Here. No, this doesn't mean I'm going easy on you.", plus="There's your first card. If you kept the last one, now you've got a spare.")
            give(self.four_card)
            if left_island:
                say("The second gift? You caught that flight before coming to see me.", self.doubt, kooky="You already flew to Neo. The second card was a before-you-leave kinda deal.", plus="You checked in before Neo, so the first card's still yours. The second one had a deadline.")
            else:
                if medals >= 8:
                    say("Wait, you've got all eight? Talk to me again. I've got one more card for you.", self.smile, plus="Wait, all eight? Talk to me again. I had the other card ready, I swear.")
                else:
                    say("Come back with eight medals, and I've got something special for you.", kooky="Bring me eight medals and I'll give you the other card.", plus="Bring me all eight and I'll hand over the other card. I promise it's not another Item Finder.")
                say("Catch that flight before you talk to me and the deal's off. Chop-chop!", self.tongue, kooky="Talk to me BEFORE you fly to Neo. No do-overs, even on Imakooky.", plus="Come collect it before you fly to Neo. Coming back won't count, even if you bring me a souvenir.")
        elif flags.get(self.eight_flag):
            say("I don't even know who Ishihara is.", self.doubt, kooky="I still don't know who Ishihara is.", plus="All these trips and I still haven't met Ishihara.")
            say("I just like the song that plays when we enter his house.", self.smile, kooky="The music's good. That's all the backstory I need.", plus="At this point I think he just leaves the house open so I can listen to the song.")
            if imakooky:
                say("I told Tammy no freebies this time. She got awfully quiet. That's never a good sign.", self.tongue, plus="I told Tammy no boosters this run. She suddenly got very interested in the bookshelf.")
            else:
                say("Tammy's so sweet. The booster packs were her idea. Hey, lucky you, right?", self.tongue, plus="Tammy's the reason you're getting boosters again, by the way. I just sit here and take absolutely no credit. It's exhausting.")
        elif medals >= 8:
            if left_island:
                say("You took that flight without me! I warned you about the special card.", self.doubt, kooky="You flew to Neo without stopping by. Told you that second card had a deadline.", plus="You got the first card, but the second had to be picked up before Neo. The plane wasn't kidding about last call.")
            else:
                say("Eight medals and you still remembered me? Okay, you've earned this.", self.smile, kooky="Eight medals on Imakooky? Okay, I'm actually impressed.",
                    plus="Eight medals, and the plane's still here. Look at you remembering things.")
                give(self.eight_card)
                say("Well, that's all I'm gonna give you.", kooky="That's both cards. Don't ask me for a third.", plus="That's both cards for this run. Anything else you want, take it up with the booster packs.")
                say("I think I'm gonna stay here in Ishihara's house. I like the music.", self.smile, kooky="I'm staying here. Even Imakooky can't make me turn this song off.", plus="I'll be right here if you need me. Same chair, same song. I take requests; I just don't play them.")
        elif first_visit:
            say("Come back with four medals. I've got a pretty cool card for you.", kooky="Bring me four club medals. I've got something that might help.",
                plus="Bring me four island medals from this run. The ones from last time don't count. Nice try, though.")
        else:
            say("You wanna duel me?", self.doubt, kooky="You wanna duel me on Imakooky, too?", plus="Oh, you thought I'd duel you this time?")
            say("Nah, I'd win.", self.tongue, kooky="Nah, I'd still win.", plus="Nah. I'd still win.")
        g.start(self)


# Fighting and Water Club masters
Duke = club_duellist("Duke", 35, (1, 10), (6, 1), "down", [
    "So you made it past all four of my members. Not bad, kid.",
    "I'm Duke, master of the Fighting Club. My cards hit hard and they never back down!"],
    won="Ha! You've got a real fighter's spirit. The Fighting Medal is yours.",
    lost="Keep training. Come back when your punches land.")
Marlow = club_duellist("Marlow", 52, (2, 10), (12, 1), "left", [
    "Ahoy there! Captain Marlow, master of the Water Club.",
    "Forty years at sea taught me one thing: the tide always turns. Let's see which way!"],
    won="I've seen rougher seas. Can't remember when. Take the Water Medal.",
    lost="The sea is patient, and so am I. Come back anytime.")

# Fire Club
Rory = club_duellist("Rory", 35, (1, 4), (2, 9), "right",
    "My Ponyta and I run laps around the island every morning. Want to race... in a duel?",
    won="Whoa, you're even faster than us!")
Hiro = club_duellist("Hiro", 2, (2, 4), (11, 9), "left",
    "Fire burns brightest right before a comeback. Remember that when I'm losing!",
    won="...Okay, the comeback didn't come.")
Hiro.sprite_recolor = ((48, 120, 200), (240, 40, 72))  # red shirt, matching his portrait
Dex = club_duellist("Dex", 8, (0, 4), (7, 6), "down",
    "I calculated it: Fire beats Grass ninety-four percent of the time. What's your type?",
    won="My numbers didn't include you. I'll recalculate.")
Blaise = club_duellist("Blaise", 14, (3, 4), (6, 2), "down", [
    "I am Blaise, master of the Fire Club.",
    "Every card in my deck has been through the flame. Show me yours can take the heat!"],
    won="You didn't flinch once. The Fire Medal is yours.",
    lost="You didn't make me work for that. Come back when you can.", portrait_file="blaise.png")   # the user's portrait, matching his sprite

# Grass Club
Fern = club_duellist("Fern", 26, (2, 2), (1, 10), "right",
    "Bugs are the best! They're small, they're fast, and there are so many of them!",
    won="You didn't give my bugs much time, did you?")
Willow = club_duellist("Willow", 10, (1, 2), (12, 10), "left",
    "I water my plants and my deck every day. Well, not the deck. Not anymore.",
    won="Your deck grew strong, just like a good garden.")
Willow.sprite_recolor = ((120, 64, 208), (48, 152, 72))
Tobias = club_duellist("Tobias", 12, (0, 2), (6, 9), "up",
    "Poison is the patient way to win. A little damage, every single turn...",
    won="Ugh. I think I got poisoned by my own strategy.")
Rosalind = club_duellist("Rosalind", 37, (3, 2), (6, 2), "down", [
    "Welcome to my garden. I'm Rosalind, master of the Grass Club.",
    "A seed looks weak, but give it time and it cracks stone. Let's duel!"],
    won="You didn't give me time to get comfortable. Take the Grass Medal.",
    lost="Nothing grows without patience. Come back when you're ready.")

# Lightning Club
Ollie = club_duellist("Ollie", 53, (2, 6), (2, 8), "right",
    "My Pikachu ate a battery once. It's been like this ever since. Bzzt!",
    won="Bzzt... I'm out of charge.")
Wendell = club_duellist("Wendell", 21, (0, 6), (11, 8), "left",
    "I built a machine that shuffles cards at the speed of light. It only burned three decks!",
    won="I should build a machine that wins, too.")
Zeke = club_duellist("Zeke", 2, (1, 6), (5, 12), "up",
    "You feel that? The air's all crackly. That's the sound of me about to win!",
    won="Huh. That crackle was you, wasn't it?")
Thane = club_duellist("Thane", 23, (3, 6), (7, 3), "down", [
    "The name's Thane. I run the Lightning Club.",
    "Lightning never strikes the same place twice. It doesn't need to. Ready?"],
    won="I left you one opening. That was enough. The Lightning Medal is yours.",
    lost="Don't wait for a perfect hand. Come back and play the one you draw.")

# Psychic Club
Orin = club_duellist("Orin", 10, (0, 7), (3, 7), "right",
    "I already know how this duel ends. ...Actually, no, I don't. Let's find out!",
    won="I did not see that coming. At all.")
Luna = club_duellist("Luna", 31, (2, 7), (10, 9), "left",
    "The stars told me I'd meet a strong duellist today. Are you the one?",
    won="The stars were right about you.")
Felix = club_duellist("Felix", 30, (1, 7), (10, 4), "down",
    "Shhh. My Gastly is sleeping in my deck box. Let's duel quietly.",
    won="You woke up Gastly. And you beat me. Twice the bad luck.")
Cassius = club_duellist("Cassius", 50, (3, 7), (7, 2), "down", [
    "I sensed you coming from the docks. I am Cassius, master of the Psychic Club.",
    "Your next move is already in my mind. Can you surprise me?"],
    won="My mind is silent... You win. Take the Psychic Medal.",
    lost="Just as I foresaw. Clear your thoughts and return.")

# Rock Club
Gus = club_duellist("Gus", 6, (0, 8), (2, 8), "right",
    "Rocks don't move, and neither do I. You'll have to knock me out of here!",
    won="Oof. I guess even rocks can roll.")
Milo = club_duellist("Milo", 7, (1, 8), (11, 5), "left",
    "I polish my Onix card every night. Look how shiny it is!",
    won="Hey, careful with Onix!")
Dante = club_duellist("Dante", 13, (2, 8), (4, 12), "right",
    "Sandshrew digs, Geodude rolls, and I win. Simple!",
    won="Not so simple after all.")
OldShale = club_duellist("Old Shale", 20, (3, 8), (6, 2), "down", [
    "Heh heh. They call me Old Shale. I've led the Rock Club since before you were born.",
    "Mountains are built one grain at a time. So are victories. Let's begin."],
    won="Solid as bedrock. The Rock Medal is yours, youngster.",
    lost="Heh heh. Not yet, not yet.")

# Science Club
Quentin = club_duellist("Quentin", 3, (0, 3), (4, 5), "left",
    "Hypothesis: my poison deck beats you. Let's run the experiment!",
    won="Hypothesis rejected. Back to the lab.")
Theo = club_duellist("Theo", 5, (1, 3), (10, 4), "down",
    "Magnets, bats and gas clouds. My deck is a science fair!",
    won="I'll get a participation ribbon at least.")
Calvin = club_duellist("Calvin", 11, (2, 3), (6, 12), "up",
    "Team Rocket's cards are mean, but in the name of science I must study them!",
    won="Further study is required.")
DrHelix = club_duellist("Dr. Helix", 17, (3, 3), (6, 2), "down", [
    "Ah, a test subject! I'm Dr. Helix, head of the Science Club.",
    "Every duel is data. Let's see what yours tells me."],
    won="Fascinating results! You've earned the Science Medal.",
    lost="The data says: practice more. Come back soon!")


# ---------------------------------------------------------------- the eight Neo clubs (part B)
# Lines from the part B script. Sprites: the original author's own Neo sheets where he drew the
# character ("sheet.png", row), his GB3 sheet ("gb3", row), else "neo". Portraits: his portrait
# files where he drew one, else "neo". "neo" pieces are made by tools/neo_npc_art.py from GB2/TCG2
# pieces nobody else uses, recoloured to match each other. Spots come from neo_club_cells: members
# stand at the club's three duel tables in order, the Club Leader on the leader spot.
FLOWERS = "Tad-Florinda-Mayor-Melanie.png"
FENTONS = "cassandra seymour jack maddie.png"
STEEL = "giselle_samurai_chopper_tyra.png"
EARTH = "cultist_malinda_andrew_aj.png"

NEO_DUELLISTS = {
    "Flying": [
        ("Melonie", (FLOWERS, 3), None, "neo",
         "I like standing on the painted tiles and looking down. It's like I'm staring down into the sky. Very trippy.", None, None),
        ("Hippie", "neo", None, "neo", "I am the son of wind, the child of spirit.", None, None),
        ("Florinda Flowers", (FLOWERS, 1), None, "neo",
         "Scyther is a Flying Pokemon but Beedrill isn't. How does that make any sense?", None, None),
        ("Mayor", (FLOWERS, 2), None, "neo",
         "The essence of flying is freedom. Moving unconstrained. Going wherever you want and not worrying about anything.",
         "Nice.", None),
    ],
    "Bug": [
        ("Tad", ("gb3", 15), None, "neo", [
            "What should you call somebody who plays the Pokemon TCG? We don't actually train any Pokemon, so we're not trainers.",
            "Duellists, maybe? But that term kind of belongs to that OTHER card game...",
            "It's time to d-d-d... Never mind. Draw your cards."], None, None),
        ("Cassandra", ("gb3", 16), None, "neo", ["Blaaarp! Sorry, I was drinking a fizzy soda.", "Phew! It went up my nose!"],
         None, None),
        ("Samuraisin", ("gb3", 17), None, "samurai.png", [
            "I found a rare misprint card! It's gonna be worth a fortune! The image is upside down.",
            "...and the text.", "...and the layout.", "Wait, no, I'm just holding it upside down."], None, None),
        ("Stella", ("gb3", 18), None, "stella_rework.png", [
            "They say the Bug Club is full of a bunch of weirdos. And they're not wrong! But we've got heart.",
            "And also actual bug collections. But mostly heart."], None, None),
    ],
    "Colorless": [
        ("Jowey", "neo", None, "neo",
         "My deck is different from regular decks. It's like my deck is in the top percentage of all decks.", None, None),
        ("Shorts Kid", "neo", None, "neo", "I like shorts! They're comfy and easy to wear!", None, None),
        ("Rocket Cosplayer", "neo", None, "neo", "Oh no! I dropped the LIFT KEY!", "Are you dissing TEAM ROCKET?", None),
        ("Garry", "neo", None, "neo",
         "You're going after the Forbidden Faction? Medals won't help if you can't get past me.",
         "I lost? Impossible!", None),
    ],
    "Ghost": [
        ("Razz Penton", "neo", None, "neo", [
            "People say they feel a chill in here. My brother insists it's just the AC, but...",
            "I thought this building didn't have AC."], None, None),
        ("Baddie Penton", (FENTONS, 3), None, "neo", "My deck's haunted. Can you hear their ghostly wails? Woo~~~~~~oo!",
         None, None),
        ("Jock Penton", (FENTONS, 2), None, "jack fenton.png", "Ghost?! Where?!", None, None),
        ("Manny Penton", 49, None, "danny phantom.png", "I'm going ghost-ly! ...that sounded cooler in my head.", None, None),
    ],
    "Metal": [
        ("Chopper", (STEEL, 2), None, "chopper.png", "Just try to defeat my defensive wall deck! You can't; it's too tough!",
         "Oh... you could.", None),
        ("Kay", "neo", None, "neo", "Did you know that Metal Pokemon are weak to Fire Pokemon? ...I hope you didn't know that.",
         None, None),
        ("Tyra", (STEEL, 3), None, "tyra.png",
         "Metal Pokemon are awesome. Steelix? Skarmory? Scizor? All awesome. Magnemite, however...",
         "And don't get me started on Magneton. That's just three Magnemite stuck together!", None),
        ("Seemore", (FENTONS, 1), None, "neo",
         "My favorite Metal Pokemon is Meltan, but it doesn't actually exist yet. Don't think too hard about it.", None, None),
    ],
    "Ice": [
        ("Daymian", "neo", None, "neo", [
            "The floor is actually made of glass, because ice physics are the worst. It still looks cool, though, right?",
            "No pun intended."], None, None),
        ("Nastyna", "neo", None, "neo", "I get that we're the Ice Club, but do we have to keep the thermostat so low? Brr!",
         None, None),
        ("Brendan", "neo", None, "neo", [
            "I was making this game once... Until Jay took over.",
            "Now I'm stuck in the Ice Club on some random island.",
            "I asked for a cooler role. I should've been more specific."],
         "Jay, I found a bug. Apparently I can lose.",
         "Hey, Jay! Your random Ice Club NPC just beat the main character."),
        ("Gizelle", (STEEL, 0), None, "giselle.png", "Dare you face my elegant ice deck?", None, None),
    ],
    "Dark": [
        ("Com Tardy Fan", "neo", None, "neo", ["Sing it with me!", "Draw time! Gravity!", "Prize cards! Re-al-i-tee-ee!",
                                               "Move to the beat of the Transcendental Card Card Card!"], None, None),
        ("Craven", "neo", None, "neo", ["Everything's pointless.", "...A duel? ...sure, why not."], None, None),
        ("Yusay", "neo", None, "neo", "Hear me out... card games on motorcycles.", None, None),
        ("Midnight", "neo", None, "neo", "Hear that? Nothing. Good. Let's duel.", None, None),
    ],
    "Ground": [
        ("Anthonie", (EARTH, 2), None, "Anthony.png", [
            "The Ground Club meets outdoors so that we can really get a feel for the dirt. You know? Really be one with the land.",
            "(And also because it's WAY cheaper for me.)"], None, None),
        ("RedVelvetBite", "neo", None, "neo", "It would be really funny if you let me win!", "Drat!", None),
        ("Tara Taramie", "neo", None, "neo", "All this room, and we still squeeze around one table.", None, None),
        ("J.A.", (EARTH, 3), None, "neo/ja.png", "Play hard, train hard! That's my motto!", None, None),
    ],
}


def neo_club_npcs(club):
    """The four duellists of a Neo club, placed from neo_club_cells: members at the tables, the
    Club Leader on the leader spot facing down."""
    import neo_club_cells
    cells = neo_club_cells.CLUBS[club.lower()]
    spots = list(cells["seats"]) + [cells["leader"] + ("down",)]
    out = []
    for (name, sprite, cell, pfile, text, won, lost), (x, y, facing) in zip(NEO_DUELLISTS[club], spots):
        attrs = dict(name=name, portrait_cell=cell, portrait_file=pfile, tile=(x, y), facing=facing,
                     text=text, won=won, lost=lost, portrait_sheet="GB2")
        slug = "".join(c for c in name.lower() if c.isalnum())
        if pfile == "neo":                  # made by tools/neo_npc_art.py
            attrs["portrait_file"] = "neo/%s.png" % slug
        if sprite == "neo":
            attrs["sprite_sheet"] = ("neo", slug)
        elif isinstance(sprite, int):
            attrs["sprite_row"] = sprite
        elif sprite[0] == "gb3":
            attrs.update(sprite_sheet="gb3", sprite_row=sprite[1])
        else:
            attrs["sprite_sheet"] = sprite
        out.append(type("Neo" + "".join(c for c in name if c.isalnum()), (ClubDuellist,), attrs))
    return out


# ---------------------------------------------------------------- Challenge Hall and Pokemon Dome
# People who talk through tournaments.py instead of duelling on the spot. portrait_sheet "GB3"
# takes the cell from the GB3 profile sheet; portrait_cell None means no portrait.
class StoryNPC(ClubDuellist):
    # talk: a function called with (npc, inner_context), "func" in tournaments.py or "module.func"
    talk = None

    def interact_object(self, inner_context):
        import importlib
        mod, _, fn = self.talk.rpartition(".")
        getattr(importlib.import_module(mod or "tournaments"), fn)(self, inner_context)


def story_npc(name, sprite_row, portrait_cell, tile, facing, talk, sheet="GB2", portrait_file=None):
    return type(name.replace(" ", "").replace(".", ""), (StoryNPC,), dict(
        name=name, sprite_row=sprite_row, portrait_cell=portrait_cell, tile=tile, facing=facing,
        talk=talk, portrait_sheet=sheet, portrait_file=portrait_file))


# Challenge Hall
Pip = story_npc("Pip", 77, (1, 0), (7, 9), "down", "cup_host", portrait_file="pip.png")
class Valeria(story_npc("Valeria", 0, None, (8, 4), "left", "cup_champion",
                        portrait_file="valeria.png")):
    sprite_sheet = ("neo", "valeria")

    def __init__(self):
        super().__init__()
        self.sprite.still = True  # the provided sheet has four standing views

# Pokemon Dome
class DomeGuard(story_npc("Dome Guard", 95, None, (3, 1), "down", "dome_guard")):
    def __init__(self):
        super().__init__()
        self.sprite.still = True

Herald = story_npc("Herald", 76, None, (9, 10), "down", "dome_herald")
Scarlet = story_npc("Scarlet", 15, (0, 10), (3, 6), "right", "grand_master")
Ivy = story_npc("Ivy", 9, (3, 2), (6, 6), "left", "grand_master")
Gorman = story_npc("Gorman", 92, (2, 1), (9, 6), "right", "grand_master", portrait_file="neo/gorman.png")
Silas = story_npc("Silas", 64, (3, 10), (12, 6), "left", "grand_master")
Celeste = story_npc("Celeste", 67, (3, 4), (7, 3), "down", "champion", sheet="GB3", portrait_file="neo/celeste.png")


# Airport (flights are grounded while the Forbidden Faction is about)
class Marisol(story_npc("Marisol", 34, None, (9, 6), "left", "townsfolk.gate_agent", portrait_file="neo/marisol.png")):
    """She stands in the gate while flights are grounded, and steps aside once they run again."""
    def place(self, player_data):
        if player_data.event_flags.get("midpoint"):
            self.sprite.rect.x, self.sprite.rect.y = 8 * 64, 7 * 64
            self.sprite.facing_direction = "up"
            self.sprite.map_exit_change_facing()
Nadia = story_npc("Nadia", 78, None, (6, 9), "up", "townsfolk.pilot", portrait_file="neo/nadia.png")
Rowan = club_duellist("Rowan", 60, (0, 11), (2, 7), "right", [
    "Name's Rowan. I've been to every island on the map, and I bought one card on each of them.",
    "My flight home got cancelled, so I'm stuck here with a deck full of souvenirs. Want to see them?"],
    won="Ha! Beaten by the locals. That's a story for the trip home... whenever that is.",
    lost="Souvenirs with a bite! Come back for a rematch, I'm not going anywhere.", sheet="GB3")

# Travellers stuck by the grounded flights, with decks of the two Gym sets (Penny sells them)
Juno = club_duellist("Juno", 71, None, (4, 4), "down", [
    "I flew in for one tournament and now I can't fly out! At least I packed my Gym Heroes deck.",
    "Every card in it belongs to a Gym Leader. Electric ones, mostly. Want to feel the spark?"],
    won="Shocking! You read every move I made.",
    lost="Gym Heroes packs are on sale at Penny's counter, you know. Just saying!", portrait_file="neo/juno.png")
Cyrus = club_duellist("Cyrus", 80, None, (9, 10), "left", [
    "Gym Challenge is the newest set back home. Nobody here has seen these cards yet!",
    "Blaine's Fire Pokemon burn hotter than the ordinary kind. Shall I show you?"],
    won="Extinguished! Next time I'll bring a hotter deck.",
    lost="Heh. Penny sells Gym Challenge packs too, if you want to fight fire with fire.", portrait_file="neo/cyrus.png")

# Neo Airport (neo_flight.py)
# portraits: tools/place_portraits.py
NeoGreeter = story_npc("Greeter", 52, None, (7, 10), "left", "neo_flight.greeter", portrait_file="neo/greeter.png")
StadiumFan = story_npc("Stadium Fan", 23, None, (10, 3), "left", "neo_flight.stadium_fan",
                       portrait_file="neo/stadiumfan.png")
Traveller = story_npc("Traveller", 5, None, (4, 10), "right", "neo_flight.traveller",
                      portrait_file="neo/traveller.png")
NeoNadia = type("NeoNadia", (story_npc("Nadia", 78, None, (4, 8), "up", "neo_flight.neo_pilot",
                                       portrait_file="neo/nadia.png"),), {})

# The airport card shop: Penny stands behind the counter; the counter (map_objects) talks to her.
Penny = story_npc("Penny", 18, None, (7, 3), "down", "shop.clerk")
Polly = story_npc("Polly", 18, None, (4, 3), "down", "shop.neo_clerk")

# Neo card shops: off the main aisles, with the same clerk art as Polly.
NeoTradingClerk = story_npc("Perrie", 18, None, (7, 5), "down", "shop.neo_outpost_clerk")
NeoStadiumClerk = story_npc("Pansy", 18, None, (11, 10), "up", "shop.neo_outpost_clerk")
NeoLakesideClerk = story_npc("Petunia", 18, None, (8, 8), "left", "shop.neo_outpost_clerk")

# Ishihara's house (the owner is away; Tammy looks after his card library)
Tamsin = story_npc("Tammy", 94, None, (2, 2), "down", "townsfolk.librarian", sheet="GB3", portrait_file="neo/tammy_ishihara.png")


class Kit(ClubDuellist):
    name = "Kit"
    tile = (8, 10)
    facing = "left"
    sprite_row = 12
    portrait_sheet = "GB3"
    portrait_cell = None
    portrait_file = "neo/kit_ishihara.png"
    text = [
        "I asked Jay for a duel. He said, 'Nah, I'd win.' Then he turned the music back up.",
        "Anyway, my Bug Pokemon are up for a duel. Wanna play? Just keep it quiet.",
    ]
    won = "Aww... my bugs need to grow up a little more."
    lost = "See? Bugs are the best! Told you!"

    def __init__(self):
        super().__init__()
        self.sprite.still = True



class RivalRolando(ClubDuellist):
    """Rolando in a club lobby while one of his rival duels is due (tcg_decks.RIVAL_AT); off the map otherwise."""
    name = "Rolando"
    sprite_row = 1
    portrait_cell = None
    portrait_file = "neo/rolando.png"
    tile = (6, 4)
    facing = "left"
    TALK = [["Everybody's counting medals. I want to see what you do when a duel goes wrong."],
            ["I replayed our last duel in my head. Turns out the mistake was mine.",
             "I changed my deck. Show me if I fixed the right thing."]]
    WON = ["You didn't panic when I took the lead. I should've paid more attention.",
           "Fair and square. Go win the Dome. I want my next rematch with the Champion."]
    LOST = ["I got away with a risky play. Next time you know what to look for.",
            "That was close. You made me use the plan I was saving for the Dome."]

    def place(self, player_data):
        import tcg_decks
        self.due = tcg_decks.rival_due(player_data.beaten)
        if self.due is None:
            self.sprite.rect.x, self.sprite.rect.y = -4096, -4096

    def interact_object(self, inner_context):
        import tcg_decks
        due = tcg_decks.rival_due(inner_context.player_data.beaten)
        if due is None:
            return
        import duel_talk
        tcg_decks.NPC_DECKS["Rolando"] = tcg_decks.RIVAL_DECKS[due]
        map_helpers.dialogue_duel(self, inner_context, self.TALK[due], name_text=self.name,
                                  profile_image=self.portrait, player_won_text=self.WON[due],
                                  player_lost_text=self.LOST[due], mandatory=True,
                                  speech_profile=duel_talk.rival_profile(due))
