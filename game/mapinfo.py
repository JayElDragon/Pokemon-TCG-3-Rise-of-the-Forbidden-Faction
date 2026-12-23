import pygame
import os
import ui
import map_helpers
import map_objects
import map_npcs
import animation


class BaseExitClass:
    
    def step_on(self, inner_context):
        inner_context.player_character.rect.x = self.new_x
        inner_context.player_character.rect.y = self.new_y
        if hasattr(self, "facing_direction"):
            inner_context.player_character.facing_direction = self.facing_direction
            inner_context.player_character.map_exit_change_facing()
        map_helpers.reload_map(inner_context,self.replacement_map)



class BaseOverworldClubClass:
    def step_on(self, inner_context):
        ui.club_name_render(inner_context.screen,self.club_text)
    def interact_self(self, inner_context):
        inner_context.player_character.rect.x = self.new_x
        inner_context.player_character.rect.y = self.new_y
        if hasattr(self, "facing_direction"):
            inner_context.player_character.facing_direction = self.facing_direction
            inner_context.player_character.map_exit_change_facing()
        map_helpers.reload_map(inner_context,self.replacement_map)
        



class TestMap:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "FF entrance.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
        ]

        self.step_triggers=[]


class TcgIsland:
    def __init__(self):
        art = pygame.image.load(os.path.join("assets", "maps", "tcg island.png"))
        # A handful of translucent pixels made SDL alpha-blend the whole map
        # and every animated sea tile every frame. Composite once on sea blue.
        opaque = pygame.Surface(art.get_size()).convert()
        opaque.fill(art.get_at((0, 0))[:3])
        opaque.blit(art, (0, 0))
        self.bg_image = pygame.transform.scale(opaque, (opaque.get_width() * 4, opaque.get_height() * 4))
        self.obstacles=[
            pygame.Rect(0, 0, 640, 64),
            pygame.Rect(0, 64, 64, 512),
            pygame.Rect(64, 512, 576, 64),
            pygame.Rect(64, 64, 320, 64),
            pygame.Rect(576, 384, 64, 128),
            pygame.Rect(576, 64, 64, 64),
            pygame.Rect(64, 192, 64, 64),
            pygame.Rect(64, 384, 64, 64)]
        self.step_triggers=[
            MasonsLabOverworldEntrance,
            FightingClubOverworldEntrance,
            FireClubOverworldEntrance,
            GrassClubOverworldEntrance,
            LightningClubOverworldEntrance,
            PsychicClubOverworldEntrance,
            RockClubOverworldEntrance,
            ScienceClubOverworldEntrance,
            WaterClubOverworldEntrance,
            AirportOverworldEntrance,
            ChallengeHallOverworldEntrance,
            IshiharasHouseOverworldEntrance,
            PokemonDomeOverworldEntrance,
        ]
        self.interact_self_triggers=self.step_triggers
        self.npcs=[]



class CutsceneFfEntrance:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "FF entrance.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
        ]

        self.npcs=[
        map_npcs.OpeningCutsceneMalinda,
        map_npcs.OpeningCutsceneGrass,
        map_npcs.OpeningCutsceneLightning,
        map_npcs.OpeningCutsceneFire,
        map_npcs.OpeningCutsceneWater,
        map_npcs.OpeningCutsceneGround,
        map_npcs.OpeningCutscenePoison,
        map_npcs.OpeningCutsceneFlying,
        map_npcs.OpeningCutscenePsychic,
        map_npcs.OpeningCutsceneNormal
        ]


        
class CutsceneWaterClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "water club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
        ]


        self.npcs=[map_npcs.WaterSceneMalinda, map_npcs.WaterSceneGrass, map_npcs.WaterSceneLightning]

        self.step_triggers=[
        ]





class MasonsLabOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):
        self.rect=pygame.Rect(64, 448, 64, 64)
        self.new_x=448
        self.new_y=832
        self.replacement_map=MasonCenter
        self.facing_direction="up"
        self.club_text="Mason Lab"

class FightingClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):
        self.rect=pygame.Rect(192, 448, 64, 64)
        self.new_x=320
        self.new_y=640
        self.replacement_map=FightingClub
        self.facing_direction="up"
        self.club_text="Fighting Club"

class FireClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(448, 64, 64, 64)
        self.new_x=384
        self.new_y=896
        self.replacement_map=FireClub
        self.facing_direction="up"
        self.club_text="Fire Club"
    
class GrassClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):
        self.rect=pygame.Rect(512, 256, 64, 64)
        self.new_x=384
        self.new_y=832
        self.replacement_map=GrassClub
        self.facing_direction="up"
        self.club_text="Grass Club"
    
class LightningClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(128, 320, 64, 64)
        self.new_x=384
        self.new_y=896
        self.replacement_map=LightningClub
        self.facing_direction="up"
        self.club_text="Lightning Club"
    
class PsychicClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(384, 192, 64, 64)
        self.new_x=384
        self.new_y=768
        self.replacement_map=PsychicClub
        self.facing_direction="up"
        self.club_text="Psychic Club"
    
class RockClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(64, 256, 64, 64)
        self.new_x=384
        self.new_y=832
        self.replacement_map=RockClub
        self.facing_direction="up"
        self.club_text="Rock Club"
    
class ScienceClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(512, 128, 64, 64)
        self.new_x=384
        self.new_y=896
        self.replacement_map=ScienceClub
        self.facing_direction="up"
        self.club_text="Science Club"
    
class WaterClubOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(448, 384, 64, 64)
        self.new_x=384
        self.new_y=896
        self.replacement_map=WaterClub
        self.facing_direction="up"
        self.club_text="Water Club"
    
class AirportOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(320, 448, 64, 64)
        self.new_x=320
        self.new_y=704
        self.replacement_map=AirportTcg
        self.facing_direction="up"
        self.club_text="Airport"
    
class ChallengeHallOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(256, 128, 64, 64)
        self.new_x=384
        self.new_y=832
        self.replacement_map=ChallengeHall
        self.facing_direction="up"
        self.club_text="Challenge Hall"
    
class IshiharasHouseOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(64, 128, 64, 64)
        self.new_x=256
        self.new_y=704
        self.replacement_map=IshiharasHouse
        self.facing_direction="up"
        self.club_text="Ishihara's House"
    
class PokemonDomeOverworldEntrance(BaseOverworldClubClass):
    def __init__(self):    
        self.rect=pygame.Rect(256, 256, 64, 64)
        self.new_x=256
        self.new_y=448
        self.replacement_map=PokemonDomeEntrance
        self.facing_direction="up"
        self.club_text="Pokemon Dome"
    



class MasonCenter:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "mason center.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 896, 64),
            pygame.Rect(0, 448, 64, 512),
            pygame.Rect(832, 448, 64, 512),
            pygame.Rect(64, 832, 384, 64),
            pygame.Rect(64, 896, 384, 64),
            pygame.Rect(0, 64, 320, 64),
            pygame.Rect(576, 64, 320, 64),
            pygame.Rect(576, 832, 256, 64),
            pygame.Rect(576, 896, 256, 64),
            pygame.Rect(640, 448, 192, 64),
            pygame.Rect(0, 128, 64, 192),
            pygame.Rect(832, 128, 64, 192),
            pygame.Rect(192, 448, 128, 64),
            pygame.Rect(192, 512, 128, 64),
            pygame.Rect(64, 704, 64, 128),
        ]
       
        
        self.interact_object_triggers=[
            map_objects.MasonCenterTree,
            map_objects.MasonCenterBlackboard,
            map_objects.MasonCenterPC,
            map_objects.MasonCenterBooks1,
            map_objects.MasonCenterBooks2,
            ]
              
        self.step_triggers=[
            MasonCenterLeftExit1,
            MasonCenterLeftExit2,
            MasonCenterBottomExit,
            MasonCenterRightExit1,
            MasonCenterRightExit2
            ]

        self.npcs=[
            map_npcs.DrMason,
            map_npcs.LabTechCenterTopRight,
            map_npcs.Sam,
            map_npcs.LabTechCenterBottomRight,
            map_npcs.LabTechCenterBottomLeft,
            ]


class MasonCenterLeftExit1(BaseExitClass):
    def __init__(self):
        self.new_x = 704-64
        self.new_y = 640
        self.replacement_map = MasonLeft
        self.rect = pygame.Rect(0, 320, 64, 64)

class MasonCenterLeftExit2(BaseExitClass):
    def __init__(self):
        self.new_x = 704-64
        self.new_y = 640+64
        self.replacement_map = MasonLeft
        self.rect = pygame.Rect(0, 320+64, 64, 64)

class MasonCenterBottomExit(BaseExitClass):
    def __init__(self):
        self.new_x = 1*64
        self.new_y = 7*64
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(448, 896, 128, 64)
    
class MasonCenterRightExit1(BaseExitClass):
    def __init__(self):
        self.new_x = 1*64
        self.new_y = 5*64
        self.replacement_map = MasonRight
        self.rect=pygame.Rect(832, 320, 64, 64)

class MasonCenterRightExit2(BaseExitClass):
    def __init__(self):
        self.new_x = 1*64
        self.new_y = 6*64
        self.replacement_map = MasonRight
        self.rect=pygame.Rect(832, 384, 64, 64)


class MasonLeft:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "mason left.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 960),
            pygame.Rect(64, 0, 704, 64),
            pygame.Rect(64, 896, 704, 64),
            pygame.Rect(64, 832, 704, 64),
            pygame.Rect(704, 64, 64, 576),
            pygame.Rect(192, 512, 384, 64),
            pygame.Rect(192, 576, 384, 64),
            pygame.Rect(192, 256, 384, 64),
            pygame.Rect(192, 192, 384, 64),
            pygame.Rect(704, 768, 64, 64),
            ]

        self.npcs=[
        map_npcs.LabTechLeftTop,
        map_npcs.LabTechLeftBottom,
        ]

        self.step_triggers=[
            MasonLeftExit1,
            MasonLeftExit2
            ]

class MasonLeftExit1(BaseExitClass):
    def __init__(self):
        self.new_x = 64
        self.new_y = 320
        self.replacement_map = MasonCenter
        self.rect=pygame.Rect(704, 640, 64, 64)

class MasonLeftExit2(BaseExitClass):
    def __init__(self):
        self.new_x = 64
        self.new_y = 320+64
        self.replacement_map = MasonCenter
        self.rect=pygame.Rect(704, 640+64, 64, 64)



class MasonRight:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "mason right.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))
        
        self.obstacles=[
            pygame.Rect(704, 0, 64, 960),
            pygame.Rect(0, 0, 704, 64),
            pygame.Rect(0, 64, 704, 64),
            pygame.Rect(0, 896, 704, 64),
            pygame.Rect(0, 832, 704, 64),
            pygame.Rect(0, 448, 64, 384),
            pygame.Rect(448, 256, 256, 64),
            pygame.Rect(448, 320, 256, 64),
            pygame.Rect(448, 512, 256, 64),
            pygame.Rect(448, 576, 256, 64),
            pygame.Rect(0, 128, 64, 192),
            pygame.Rect(64, 512, 128, 64),
            pygame.Rect(64, 576, 128, 64),
            ]
        
        self.step_triggers=[
            MasonRightExit1,
            MasonRightExit2
            ]
        
        self.npcs=[
            map_npcs.LabTechRightBottom,
            map_npcs.Aaron,
            ]
    
class MasonRightExit1(BaseExitClass):
    def __init__(self):
        self.new_x = 12*64
        self.new_y = 5*64
        self.replacement_map = MasonCenter
        self.rect=pygame.Rect(0*64,5*64, 64, 64)

class MasonRightExit2(BaseExitClass):
    def __init__(self):
        self.new_x = 12*64
        self.new_y = 6*64
        self.replacement_map = MasonCenter
        self.rect=pygame.Rect(0*64,6*64, 64, 64)




class FightingClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "fighting club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 768, 64),
            pygame.Rect(0, 64, 64, 704),
            pygame.Rect(704, 64, 64, 704),
            pygame.Rect(64, 640, 256, 64),
            pygame.Rect(64, 704, 256, 64),
            pygame.Rect(448, 640, 256, 64),
            pygame.Rect(448, 704, 256, 64),
            pygame.Rect(64, 64, 192, 64),
            pygame.Rect(512, 64, 192, 64),
            pygame.Rect(640, 320, 64, 192),
            pygame.Rect(64, 320, 64, 128),
            pygame.Rect(64, 128, 64, 128),
            pygame.Rect(640, 128, 64, 128),
            ]

        
        self.interact_object_triggers=[
            map_objects.FightingClubSign
            ]
              
        self.step_triggers=[
            FightingClubExit,
            ]

        self.npcs=[
            map_npcs.Tyler,
            map_npcs.Norton,
            map_npcs.Helena,
            map_npcs.Brad,
            map_npcs.Duke,
            ]


class FightingClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 3*64
        self.new_y = 7*64
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(320, 640+64, 128, 64)



class FireClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "fire club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 1024),
            pygame.Rect(832, 0, 64, 1024),
            pygame.Rect(64, 0, 768, 64),
            pygame.Rect(64, 960, 320, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(512, 960, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(576, 448, 64, 320),
            pygame.Rect(256, 448, 64, 320),
            pygame.Rect(576, 64, 64, 256),
            pygame.Rect(256, 64, 64, 256),
            pygame.Rect(320, 64, 64, 192),
            pygame.Rect(512, 64, 64, 192),
            pygame.Rect(640, 128, 64, 128),
            pygame.Rect(192, 128, 64, 128),
            ]

        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            FireClubExit
            ]

        self.npcs=[
            map_npcs.Rory,
            map_npcs.Hiro,
            map_npcs.Dex,
            map_npcs.Blaise,
            ]

class FireClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 448
        self.new_y = 64
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 960, 128, 64)




class GrassClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "grass club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 960),
            pygame.Rect(832, 0, 64, 960),
            pygame.Rect(64, 0, 768, 64),
            pygame.Rect(256, 448, 384, 64),
            pygame.Rect(256, 320, 384, 64),
            pygame.Rect(256, 384, 384, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(64, 832, 320, 64),
            pygame.Rect(512, 832, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(64, 64, 256, 64),
            pygame.Rect(576, 64, 256, 64),
            pygame.Rect(128, 192, 256, 64),
            pygame.Rect(512, 192, 256, 64),
            pygame.Rect(512, 640, 256, 64),
            pygame.Rect(128, 640, 256, 64),
            pygame.Rect(128, 256, 64, 128),
            pygame.Rect(704, 256, 64, 128),
            pygame.Rect(704, 512, 64, 128),
            pygame.Rect(128, 512, 64, 128),
        ]

        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            GrassClubExit
            ]

        self.npcs=[
            map_npcs.Fern,
            map_npcs.Willow,
            map_npcs.Tobias,
            map_npcs.Rosalind,
            ]


class GrassClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 512
        self.new_y = 256
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 896, 128, 64)



class LightningClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "lightning club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 1024),
            pygame.Rect(832, 0, 64, 1024),
            pygame.Rect(64, 0, 768, 64),
            pygame.Rect(256, 64, 384, 64),
            pygame.Rect(64, 960, 320, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(512, 960, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(256, 448, 64, 320),
            pygame.Rect(576, 448, 64, 320),
            pygame.Rect(704, 128, 64, 64),
            pygame.Rect(128, 128, 64, 64),
        ]


        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            LightningClubExit
            ]

        self.npcs=[
            map_npcs.Ollie,
            map_npcs.Wendell,
            map_npcs.Zeke,
            map_npcs.Thane,
            ]

class LightningClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 128
        self.new_y = 320
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 960, 128, 64)



class PsychicClub:
    def __init__(self):
        # The Psychic PNG is fully opaque. Match the game surface once, not at every blit.
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "psychic club.png")).convert()
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 896, 64),
            pygame.Rect(0, 64, 64, 832),
            pygame.Rect(832, 64, 64, 832),
            pygame.Rect(64, 768, 320, 64),
            pygame.Rect(64, 832, 320, 64),
            pygame.Rect(512, 832, 320, 64),
            pygame.Rect(512, 768, 320, 64),
            pygame.Rect(512, 512, 64, 128),
            pygame.Rect(704, 448, 64, 128),
            pygame.Rect(704, 192, 64, 128),
            pygame.Rect(512, 128, 64, 128),
            pygame.Rect(320, 128, 64, 128),
            pygame.Rect(128, 192, 64, 128),
            pygame.Rect(128, 448, 64, 128),
            pygame.Rect(320, 512, 64, 128),
        ]

        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            PsychicClubExit
            ]

        self.npcs=[
            map_npcs.Orin,
            map_npcs.Luna,
            map_npcs.Felix,
            map_npcs.Cassius,
            ]

class PsychicClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 384
        self.new_y = 192
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 832, 128, 64)



class RockClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "rock club.png")).convert()  # Fully opaque PNG: avoid alpha-blending the whole room every frame.
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 960),
            pygame.Rect(832, 0, 64, 960),
            pygame.Rect(64, 0, 768, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(64, 832, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(512, 832, 320, 64),
            pygame.Rect(640, 448, 128, 64),
            pygame.Rect(576, 128, 128, 64),
            pygame.Rect(128, 640, 128, 64),
            pygame.Rect(256, 64, 64, 128),
            pygame.Rect(640, 704, 64, 64),
            pygame.Rect(640, 384, 64, 64),
            pygame.Rect(576, 64, 64, 64),
            pygame.Rect(128, 320, 64, 64),
            pygame.Rect(192, 576, 64, 64),
        ]

        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            RockClubExit
            ]

        self.npcs=[
            map_npcs.Gus,
            map_npcs.Milo,
            map_npcs.Dante,
            map_npcs.OldShale,
            ]


class RockClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 64
        self.new_y = 256
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 896, 128, 64)



class ScienceClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "science club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 1024),
            pygame.Rect(832, 0, 64, 1024),
            pygame.Rect(64, 0, 768, 64),
            pygame.Rect(256, 64, 576, 64),
            pygame.Rect(448, 640, 384, 64),
            pygame.Rect(448, 576, 384, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(64, 960, 320, 64),
            pygame.Rect(512, 960, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(512, 128, 64, 320),
            pygame.Rect(64, 256, 64, 256),
            pygame.Rect(128, 256, 64, 256),
            pygame.Rect(128, 576, 192, 64),
            pygame.Rect(128, 640, 192, 64),
            pygame.Rect(384, 384, 128, 64),
            pygame.Rect(64, 64, 128, 64),
            pygame.Rect(192, 384, 64, 64),
        ]

        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            ScienceClubExit
            ]

        self.npcs=[
            map_npcs.Quentin,
            map_npcs.Theo,
            map_npcs.Calvin,
            map_npcs.DrHelix,
            ]

class ScienceClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 512
        self.new_y = 128
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 960, 128, 64)



class WaterClub:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "water club.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 1024),
            pygame.Rect(832, 0, 64, 1024),
            pygame.Rect(64, 0, 768, 64),
            pygame.Rect(64, 256, 512, 64),
            pygame.Rect(64, 192, 512, 64),
            pygame.Rect(64, 128, 512, 64),
            pygame.Rect(64, 64, 512, 64),
            pygame.Rect(64, 448, 448, 64),
            pygame.Rect(64, 384, 448, 64),
            pygame.Rect(64, 320, 448, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(64, 960, 320, 64),
            pygame.Rect(512, 960, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(64, 704, 64, 192),
            pygame.Rect(128, 704, 64, 192),
            pygame.Rect(768, 256, 64, 192),
            pygame.Rect(704, 256, 64, 192),
            pygame.Rect(768, 704, 64, 128),
            pygame.Rect(640, 64, 64, 64),
            pygame.Rect(768, 576, 64, 64),
            pygame.Rect(768, 128, 64, 64),
            pygame.Rect(192, 576, 64, 64),
            pygame.Rect(320, 640, 64, 64),
        ]


            
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            WaterClubExit
            ]

        self.npcs=[
            map_npcs.Sara,
            map_npcs.Joshua,
            map_npcs.Amy,
            map_npcs.Amanda,
            map_npcs.Marlow,
            ]

class WaterClubExit(BaseExitClass):
    def __init__(self):
        self.new_x = 448
        self.new_y = 384
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 960, 128, 64)



class AirportTcg:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "airport tcg side.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 832),
            pygame.Rect(64, 0, 704, 64),
            pygame.Rect(320, 256, 448, 64),
            pygame.Rect(448, 704, 320, 64),
            pygame.Rect(448, 768, 320, 64),
            pygame.Rect(64, 768, 256, 64),
            pygame.Rect(64, 704, 256, 64),
            pygame.Rect(576, 320, 192, 64),
            pygame.Rect(576, 448, 192, 64),
            pygame.Rect(704, 64, 64, 192),
            pygame.Rect(320, 64, 64, 192),
            pygame.Rect(704, 448, 64, 256),
            pygame.Rect(192, 64, 64, 64),
        ]

        
        self.interact_object_triggers=[
            map_objects.AirportStatue,
            map_objects.AirportShopCounter,
            ]
              
        self.step_triggers=[
            AirportTcgBottomExit,
            AirportTcgPlaneGate,
            ]

        self.npcs=[
            map_npcs.Marisol,
            map_npcs.Nadia,
            map_npcs.Rowan,
            map_npcs.Penny,
            map_npcs.Juno,
            map_npcs.Cyrus,
            ]

class AirportTcgBottomExit(BaseExitClass):
    def __init__(self):
        self.new_x = 320
        self.new_y = 448
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(320, 768, 128, 64)

class AirportTcgRightExit(BaseExitClass):
    def __init__(self):
        self.new_x = 320
        self.new_y = 448
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(704, 384, 64, 128)



class ChallengeHall:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "challenge hall.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 960),
            pygame.Rect(832, 0, 64, 960),
            pygame.Rect(64, 0, 704, 64),
            pygame.Rect(256, 64, 384, 64),
            pygame.Rect(64, 896, 320, 64),
            pygame.Rect(64, 832, 320, 64),
            pygame.Rect(512, 832, 320, 64),
            pygame.Rect(512, 896, 320, 64),
            pygame.Rect(128, 64, 64, 320),
            pygame.Rect(704, 64, 64, 320),
            pygame.Rect(384, 192, 64, 192),
            pygame.Rect(448, 192, 64, 192),
            pygame.Rect(384, 512, 128, 64),
            pygame.Rect(192, 384, 64, 64),
            pygame.Rect(320, 448, 64, 64),
            pygame.Rect(512, 448, 64, 64),
            pygame.Rect(640, 384, 64, 64),
        ]

        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            ChallengeHallBottomExit,
            ChallengeHallTopExit
            ]

        self.npcs=[
            map_npcs.Pip,
            map_npcs.Valeria,
            ]
        # This first take is at the Hall; ProJerry's later duels are postgame scenes.
        import ff_base
        if not ff_base.flag("credits_done"):
            self.npcs.append(ff_base.ProJerryEarly)


class ChallengeHallBottomExit(BaseExitClass):
    def __init__(self):
        self.new_x = 256
        self.new_y = 128
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(384, 896, 128, 64)


class ChallengeHallTopExit(BaseExitClass):
    def __init__(self):
        self.new_x = 256
        self.new_y = 128
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(768, 0, 64, 64)



class IshiharasHouse:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "ishiharas house.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 832),
            pygame.Rect(576, 0, 64, 832),
            pygame.Rect(64, 64, 512, 64),
            pygame.Rect(64, 0, 512, 64),
            pygame.Rect(512, 320, 64, 256),
            pygame.Rect(64, 768, 192, 64),
            pygame.Rect(64, 704, 192, 64),
            pygame.Rect(64, 512, 192, 64),
            pygame.Rect(64, 448, 192, 64),
            pygame.Rect(384, 768, 192, 64),
            pygame.Rect(384, 704, 192, 64),
            pygame.Rect(384, 448, 128, 64),
            pygame.Rect(384, 512, 128, 64),
        ]

        
        self.interact_object_triggers=[
            map_objects.IshiharaShelfTop,
            map_objects.IshiharaShelfLeft,
            map_objects.IshiharaShelfRight,
            ]
              
        self.step_triggers=[
            IshiharasHouseExit
            ]

        self.npcs=[
            map_npcs.Tamsin,
            map_npcs.Kit,
            map_npcs.JayIshiharaGuest,
            ]

class IshiharasHouseExit(BaseExitClass):
    def __init__(self):
        self.new_x = 64
        self.new_y = 128
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(256, 768, 128, 64)


class PokemonDomeEntrance:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "pokemon dome entrance.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 576),
            pygame.Rect(576, 0, 64, 576),
            pygame.Rect(64, 448, 192, 64),
            pygame.Rect(64, 512, 192, 64),
            pygame.Rect(64, 0, 192, 64),
            pygame.Rect(384, 0, 192, 64),
            pygame.Rect(384, 448, 192, 64),
            pygame.Rect(384, 512, 192, 64),
        ]


        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            PokemonDomeEntranceBottomExit,
            DomeGuardLine,
            PokemonDomeEntranceTopLeftExit,
            PokemonDomeEntranceTopRightExit
            ]

        self.npcs=[
            map_npcs.DomeGuard,
            ]


class PokemonDomeEntranceBottomExit(BaseExitClass):
    def __init__(self):
        self.new_x = 256
        self.new_y = 256
        self.replacement_map = TcgIsland
        self.rect=pygame.Rect(256, 512, 128, 64)

class DomeGate(BaseExitClass):
    """The way into the Dome: only with every club medal. Otherwise the guard turns you back."""
    def step_on(self, inner_context):
        import tournaments
        if tournaments.dome_open(inner_context):
            return BaseExitClass.step_on(self, inner_context)
        pc = inner_context.player_character
        pc.rect.y += 64
        pc.facing_direction = "down"
        pc.map_exit_change_facing()
        guard = next((n for n in inner_context.current_npcs.current_npcs if n.name == "Dome Guard"), None)
        if guard is not None:
            tournaments.dome_guard(guard, inner_context, stopping=True)


class RivalAmbush:
    """The lobby's walk up from the door: Rolando's sudden challenge when one is due (rival.py)."""
    def __init__(self):
        self.rect = pygame.Rect(256, 320, 128, 128)

    def step_on(self, inner_context):
        import rival
        rival.ambush(inner_context)


class DomeGuardLine(DomeGate):
    """The cells right beside the guard: he stops you only as you pass him, not a row early (user, 2026-12-16)."""
    def __init__(self):
        self.rect = pygame.Rect(256, 64, 128, 64)         # the guard's own row (he stands at x 192, y 64), the step before the doorway

    def step_on(self, inner_context):
        import tournaments
        if not tournaments.dome_open(inner_context):
            DomeGate.step_on(self, inner_context)


class PokemonDomeEntranceTopLeftExit(DomeGate):
    def __init__(self):
        self.new_x = 448
        self.new_y = 896
        self.replacement_map = PokemonDomeInterior
        self.rect=pygame.Rect(256, 0, 64, 64)


class PokemonDomeEntranceTopRightExit(DomeGate):
    def __init__(self):
        self.new_x = 448+64
        self.new_y = 896
        self.replacement_map = PokemonDomeInterior
        self.rect=pygame.Rect(256+64, 0, 64, 64)



class PokemonDomeInterior:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "pokemon dome interior.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 1024, 64),
            pygame.Rect(960, 64, 64, 960),
            pygame.Rect(0, 64, 64, 960),
            pygame.Rect(896, 192, 64, 448),
            pygame.Rect(64, 192, 64, 448),
            pygame.Rect(64, 960, 384, 64),
            pygame.Rect(64, 896, 384, 64),
            pygame.Rect(576, 960, 384, 64),
            pygame.Rect(576, 896, 384, 64),
            pygame.Rect(576, 192, 320, 64),
            pygame.Rect(128, 192, 320, 64),
            pygame.Rect(640, 640, 192, 64),
            pygame.Rect(192, 640, 192, 64),
            pygame.Rect(256, 320, 64, 192),
            pygame.Rect(320, 320, 64, 192),
            pygame.Rect(640, 320, 64, 192),
            pygame.Rect(704, 320, 64, 192),
            pygame.Rect(832, 576, 64, 64),
            pygame.Rect(576, 704, 64, 64),
            pygame.Rect(384, 704, 64, 64),
            pygame.Rect(128, 576, 64, 64),
        ]


        
        self.interact_object_triggers=[
            ]
              
        self.step_triggers=[
            PokemonDomeInteriorExitLeft,
            PokemonDomeInteriorExitRight
            ]

        self.npcs=[
            map_npcs.Herald,
            map_npcs.Scarlet,
            map_npcs.Ivy,
            map_npcs.Gorman,
            map_npcs.Silas,
            map_npcs.Celeste,
            ]


class PokemonDomeInteriorExitLeft(BaseExitClass):
    def __init__(self):
        self.new_x = 256
        self.new_y = 64
        self.replacement_map = PokemonDomeEntrance
        self.rect=pygame.Rect(448, 960, 64, 64)

class PokemonDomeInteriorExitRight(BaseExitClass):
    def __init__(self):
        self.new_x = 256+64
        self.new_y = 64
        self.replacement_map = PokemonDomeEntrance
        self.rect=pygame.Rect(448+64, 960, 64, 64)



class TradingPost:
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "trading post.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))

        self.obstacles=[
            pygame.Rect(0, 0, 64, 768),
            pygame.Rect(576, 0, 64, 768),
            pygame.Rect(64, 256, 512, 64),
            pygame.Rect(64, 64, 512, 64),
            pygame.Rect(64, 128, 512, 64),
            pygame.Rect(64, 192, 512, 64),
            pygame.Rect(64, 0, 512, 64),
            pygame.Rect(64, 704, 512, 64),
            pygame.Rect(64, 384, 64, 320),
            pygame.Rect(512, 384, 64, 320),
            pygame.Rect(448, 576, 64, 128),
            pygame.Rect(128, 576, 64, 128),
        ]


        self.step_triggers=[]

        self.interact_object_triggers=[
        map_objects.TradingPostJumboSteve,
        map_objects.TradingPostCharity,
        ]




# ---------------------------------------------------------------- Neo Continent
# The map is drawn by tools/neo_gbc_map.py (160x144, shown x4). Walking works like TCG Island:
# 64px cells, the sea and the lake blocked, one cell per place. Places 15 and 18 were removed.

def neo_open(inner_context):
    """The flight to Neo Continent opens at the midpoint of the story: Malinda's visit to the
    Pokemon Dome after the player becomes Champion (dome_midpoint.py)."""
    return bool(inner_context.player_data.event_flags.get("midpoint"))


NEO_GULL_PIER_TILE = (0, 7)
NEO_GULL_PIER_ICON_POS = (8, 116)  # original-scale pixels on the grassy point


def _move_gull_pier_icon(image):
    """Place the original blue-roof icon on the southwest grassy point."""
    src = image.subsurface((0, 113, 17, 14)).copy()
    house = pygame.Surface(src.get_size(), pygame.SRCALPHA)
    terrain = {(72, 24, 248), (64, 208, 0), (8, 120, 0)}
    for y in range(src.get_height()):
        for x in range(src.get_width()):
            color = src.get_at((x, y))[:3]
            if color not in terrain:
                house.set_at((x, y), (*color, 255))
    # Rejoin the shore behind the old icon. A short staircase matches its two original ends.
    for dy, edge in enumerate((15, 14, 13, 13, 12, 12, 11, 11, 10, 10, 9, 9, 9, 8, 8)):
        y = 112 + dy
        image.fill((72, 24, 248), (0, y, edge - 1, 1))
        image.set_at((edge - 1, y), (248, 248, 248))
        image.set_at((edge, y), (8, 0, 40))
        image.fill((64, 208, 0), (edge + 1, y, 16 - edge, 1))
    image.blit(house, NEO_GULL_PIER_ICON_POS)


class NeoContinent:
    # The door is shifted within its road tile. Align the player's feet to the icon,
    # while keeping collisions, exit placement and route lookup on the tile grid.
    road_draw_offsets = {NEO_GULL_PIER_TILE: (
        4 * (NEO_GULL_PIER_ICON_POS[0] - 16 * NEO_GULL_PIER_TILE[0]),
        4 * (NEO_GULL_PIER_ICON_POS[1] + 14 - 16 * (NEO_GULL_PIER_TILE[1] + 1)),
    )}

    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "neo continent.png"))
        _move_gull_pier_icon(self.bg_image)
        # Desert (3, 6): use the plain neighboring sand tile instead of the old tent icon.
        sand = self.bg_image.subsurface((64, 96, 16, 16)).copy()
        self.bg_image.blit(sand, (48, 96))
        # The north shoreline of the FF peninsula: connect its two original ends.
        pygame.draw.line(self.bg_image, (248, 248, 248), (113, 95), (134, 95))
        pygame.draw.line(self.bg_image, (8, 0, 40), (114, 96), (134, 96))
        # Clear leftover white marks in the interior Desert sand, not the coast or buildings.
        for y in range(96, 113):
            for x in range(43, 75):
                if self.bg_image.get_at((x, y))[:3] == (248, 248, 248):
                    self.bg_image.set_at((x, y), (200, 144, 48))
        # Bridge over cell (6, 7): repeat the Lakeside Hall plank art, at the original pixel scale.
        planks = self.bg_image.subsurface((144, 70, 8, 5)).copy()
        self.bg_image.blit(planks, (97, 118))
        self.bg_image.blit(planks, (105, 118))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))
        self.obstacles=[
            pygame.Rect(0, 0, 192, 64),
            pygame.Rect(512, 0, 128, 64),
            pygame.Rect(0, 64, 64, 64),
            pygame.Rect(576, 64, 64, 64),
            pygame.Rect(0, 128, 64, 64),
            pygame.Rect(0, 192, 64, 64),
            pygame.Rect(512, 192, 64, 64),
            pygame.Rect(0, 256, 64, 64),
            pygame.Rect(448, 256, 64, 64),
            pygame.Rect(448, 320, 128, 64),
            pygame.Rect(0, 384, 64, 64),
            pygame.Rect(384, 384, 64, 64),      # the lake north of the new Dark Club bridge
            pygame.Rect(576, 448, 64, 64),
            pygame.Rect(0, 512, 256, 64),
            pygame.Rect(384, 512, 256, 64),
        ]
        self.step_triggers=[NeoAirportEntrance] + NEO_PLACES
        self.interact_self_triggers=self.step_triggers
        self.npcs=[]


class NeoAirportEntrance(BaseOverworldClubClass):
    def __init__(self):
        self.rect=pygame.Rect(64, 128, 64, 64)
        self.new_x=320
        self.new_y=704
        self.replacement_map=AirportNeo
        self.facing_direction="up"
        self.club_text="Neo Airport"


class NeoPlaceEntrance(BaseOverworldClubClass):
    """A place whose rooms aren't built yet: its name shows, the door stays shut."""
    def interact_self(self, inner_context):
        from gauntlet import Gauntlet
        g = Gauntlet(inner_context)
        g.steps.append(g.say(getattr(self, "closed_text", "") or
                             "The doors of the %s are shut. Nobody answers." % self.club_text))
        g.start()


def _neo_place(name, cell_x, cell_y, closed_text=""):
    def __init__(self):
        self.rect=pygame.Rect(cell_x * 64, cell_y * 64, 64, 64)
        self.club_text=name
        self.closed_text=closed_text
    return type("Neo" + "".join(c for c in name if c.isalnum()) + "Entrance", (NeoPlaceEntrance,), {"__init__": __init__})


class NeoStadiumEntrance(BaseOverworldClubClass):
    """The Grandmaster Stadium: neo_places.py has the room and the four Grandmasters."""
    def __init__(self):
        self.rect=pygame.Rect(4 * 64, 3 * 64, 64, 64)
        self.club_text="Grandmaster Stadium"

    def interact_self(self, inner_context):
        import neo_places
        neo_places.enter_stadium(inner_context)


class NeoGullPierEntrance(BaseOverworldClubClass):
    """Gull Pier: neo_places.py has the room, Fisher Ned and Sailor Bea."""
    enter_on_road_arrival = True

    def __init__(self):
        x, y = NEO_GULL_PIER_TILE
        self.rect=pygame.Rect(x * 64, y * 64, 64, 64)
        self.club_text="Gull Pier"

    def interact_self(self, inner_context):
        import neo_places
        neo_places.enter_gull_pier(inner_context)


class NeoTradingPostEntrance(BaseOverworldClubClass):
    """The Trading Post: trading_post.py has the room, Charity's trades and Jumbo Stevo."""
    def __init__(self):
        self.rect=pygame.Rect(5 * 64, 1 * 64, 64, 64)
        self.club_text="Trading Post"

    def interact_self(self, inner_context):
        import trading_post
        trading_post.enter(inner_context)


class NeoImakookyEntrance(BaseOverworldClubClass):
    """The unmarked Desert entrance; Imakooky is still inside."""
    def __init__(self):
        self.rect=pygame.Rect(3 * 64, 6 * 64, 64, 64)
        self.club_text="Desert"

    def step_on(self, inner_context):
        import postgame
        border = postgame.tent_border() if postgame.done(inner_context.player_data) else None
        ui.club_name_render(inner_context.screen, self.club_text, border)

    def interact_self(self, inner_context):
        import neo_places
        neo_places.enter_desert(inner_context)


class NeoLakesideHallEntrance(BaseOverworldClubClass):
    """Locked until the credits have rolled; then postgame.py has the Troopers."""
    def __init__(self):
        self.rect=pygame.Rect(8 * 64, 4 * 64, 64, 64)
        self.club_text="Lakeside Hall"

    def interact_self(self, inner_context):
        import postgame
        postgame.enter_hall(inner_context)


class NeoOldTempleEntrance(BaseOverworldClubClass):
    """neo_places.py has the temple, its carving, the Sealed Stone and Ingrid."""
    def __init__(self):
        self.rect=pygame.Rect(5 * 64, 7 * 64, 64, 64)
        self.club_text="Old Temple"

    def interact_self(self, inner_context):
        import neo_places
        neo_places.enter_temple(inner_context)


class NeoFFBaseEntrance(BaseOverworldClubClass):
    """The Forbidden Faction's steel door: ff_base.py does the medal check and the rooms."""
    def __init__(self):
        self.rect=pygame.Rect(8 * 64, 6 * 64, 64, 64)
        self.club_text="FF Base"

    def interact_self(self, inner_context):
        import ff_base
        ff_base.FfBaseDoor().interact_self(inner_context)


# ---- the eight Neo clubs (tools/neo_club_maps.py): cells of 64px
# Each room has its own size; its blocked cells, door, arrival spot, leader and tables come from
# game/neo_club_cells.py, written by the same tool.

def _neo_club_data(kind):
    import neo_club_cells
    return neo_club_cells.CLUBS[kind.lower()]


def _neo_club_obstacles(kind):
    """Every cell of that club's room you can't walk on: frame, walls and furniture."""
    return [pygame.Rect(x * 64, y * 64, 64, 64) for x, y in _neo_club_data(kind)["blocked"]]


NEO_CLUBS = [  # (type, cell on the Neo map)
    ("Flying", 3, 1), ("Bug", 7, 1), ("Colorless", 6, 4), ("Ghost", 3, 5),
    ("Metal", 1, 4), ("Ice", 8, 2), ("Dark", 7, 7), ("Ground", 5, 5),
]


def _make_neo_club(kind, cell_x, cell_y):
    room_name, exit_name, door_name = "Neo%sClub" % kind, "Neo%sClubExit" % kind, "Neo%sClubEntrance" % kind
    picture = "neo %s club.png" % kind.lower()

    def room_init(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", picture))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))
        self.obstacles=_neo_club_obstacles(kind)
        import neo_clubs   # vanes, control panels, the Colorless sight and the dance floor
        self.interact_object_triggers=neo_clubs.objects(kind)
        self.step_triggers=neo_clubs.watchers(kind) + [globals()[exit_name]]
        self.npcs=map_npcs.neo_club_npcs(kind) + neo_clubs.extra_npcs(kind)

    def exit_init(self):
        self.new_x=cell_x * 64
        self.new_y=cell_y * 64
        self.facing_direction="down"
        self.replacement_map=NeoContinent
        cells = _neo_club_data(kind)["exit"]
        x0, y0 = min(c[0] for c in cells), min(c[1] for c in cells)
        self.rect=pygame.Rect(x0 * 64, y0 * 64, (max(c[0] for c in cells) - x0 + 1) * 64, 64)

    def door_init(self):
        self.rect=pygame.Rect(cell_x * 64, cell_y * 64, 64, 64)
        sx, sy = _neo_club_data(kind)["spawn"]
        self.new_x=sx * 64
        self.new_y=sy * 64
        self.facing_direction="up"
        self.replacement_map=globals()[room_name]
        self.club_text="%s Club" % kind

    globals()[room_name] = type(room_name, (), {"__init__": room_init, "__module__": __name__})
    globals()[exit_name] = type(exit_name, (BaseExitClass,), {"__init__": exit_init, "__module__": __name__})
    globals()[door_name] = type(door_name, (BaseOverworldClubClass,), {"__init__": door_init, "__module__": __name__})
    return globals()[door_name]


NEO_CLUB_DOORS = [_make_neo_club(*c) for c in NEO_CLUBS]


# (name, cell) as in tools/neo_gbc_map.py PLACES and the Part B script
NEO_PLACES = NEO_CLUB_DOORS + [
    NeoGullPierEntrance,
    NeoStadiumEntrance,
    NeoTradingPostEntrance,
    NeoLakesideHallEntrance,
    NeoImakookyEntrance,
    NeoOldTempleEntrance,
    NeoFFBaseEntrance,
]


def _mirror(r, width=768):
    return pygame.Rect(width - r.x - r.w, r.y, r.w, r.h)


class AirportNeo:
    """The Neo side of the airport: the author's picture is the TCG side mirrored, so are the walls."""
    def __init__(self):
        self.bg_image=pygame.image.load(os.path.join("assets", "maps", "airport neo side.png"))
        self.bg_image=pygame.transform.scale(self.bg_image, (self.bg_image.get_width() * 4, self.bg_image.get_height() * 4))
        self.obstacles=[_mirror(r) for r in AirportTcg().obstacles]
        self.step_triggers=[AirportNeoBottomExit, AirportNeoPlaneGate, neo_flight_GreeterBlock()]
        self.interact_object_triggers=[neo_flight_statue(), map_objects.NeoAirportShopCounter]
        self.npcs=[map_npcs.NeoGreeter, map_npcs.StadiumFan, map_npcs.Traveller, map_npcs.NeoNadia, map_npcs.Polly]


def neo_flight_GreeterBlock():
    import neo_flight
    return neo_flight.GreeterBlock


def neo_flight_statue():
    import neo_flight
    return neo_flight.NeoAirportStatue


class AirportNeoBottomExit(BaseExitClass):
    def __init__(self):
        self.new_x = 64
        self.new_y = 128
        self.replacement_map = NeoContinent
        self.rect=pygame.Rect(320, 768, 128, 64)


class AirportNeoPlaneGate(BaseExitClass):
    """The gate to the plane: asks, then flies back to TCG Island (neo_flight.py)."""
    def __init__(self):
        self.new_x = 640
        self.new_y = 384
        self.facing_direction = "left"
        self.replacement_map = AirportTcg
        self.rect=pygame.Rect(0, 384, 64, 128)

    def step_on(self, inner_context):
        import neo_flight
        pc = inner_context.player_character
        pc.rect.x += 64
        pc.facing_direction = "left"
        pc.map_exit_change_facing()
        neo_flight.fly_home(inner_context)


class AirportTcgPlaneGate(BaseExitClass):
    """The gate to the plane: Neo Continent once flights are back, otherwise the agent turns you round."""
    def __init__(self):
        self.new_x = 64
        self.new_y = 384
        self.facing_direction = "right"
        self.replacement_map = AirportNeo
        self.rect=pygame.Rect(704, 384, 64, 64)

    def step_on(self, inner_context):
        pc = inner_context.player_character
        pc.rect.x -= 64
        pc.facing_direction = "left"
        pc.map_exit_change_facing()
        if neo_open(inner_context):
            import neo_flight
            neo_flight.boarding(inner_context)     # the flight, and the nightmare the first time
            return
        from gauntlet import Gauntlet
        g = Gauntlet(inner_context)
        g.steps.append(g.say("The gate is closed. All flights are grounded for now."))
        g.start()


# ---------------------------------------------------------------- club lounges
# Every TCG Island club has a lounge at its door (tools/make_lounges.py draws them): the island
# door leads into the lounge, the lounge's top door into the club, and the club's way out back to
# the lounge. One of Penny's sisters keeps a card counter in each one.
# the two receptionists of each club lounge (Penny's sisters and cousins), who run the card shop
LOUNGE_CLERKS = {"Fighting": ("Patty", "Paula"), "Fire": ("Pepper", "Paprika"), "Grass": ("Posy", "Petal"),
                 "Lightning": ("Pixie", "Pippa"), "Psychic": ("Poppy", "Prue"), "Rock": ("Pebble", "Pearlite"),
                 "Science": ("Petri", "Piper"), "Water": ("Pearl", "Puddle")}


def _grid_obstacles(rows):
    """Blocked cells of a club_rooms grid as rects (one per run of '#' in a row), at 64 px a cell."""
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            if row[x] == "#":
                x0 = x
                while x < len(row) and row[x] == "#":
                    x += 1
                out.append(pygame.Rect(x0 * 64, y * 64, (x - x0) * 64, 64))
            else:
                x += 1
    return out


def _visitor_spots(grid):
    """Three free spots in a lounge for visitors, none of them in the way from the door to the counter:
    one each side of the duel table, one more in the open."""
    H, W = len(grid), len(grid[0])
    free = lambda x, y: 0 <= x < W and 0 <= y < H and grid[y][x] == "."
    block = set()

    def reachable(extra):
        from collections import deque
        seen = {(15, 7)}; q = deque([(15, 7)])
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in seen and free(*n) and n not in extra:
                    seen.add(n); q.append(n)
        return all((x, 4) in seen for x in range(1, 8) if free(x, 4))

    cands = []
    for y in (10, 9, 11):                                   # beside the duel table
        row = [x for x in range(2, 11) if grid[y][x] == "#"]
        if row:
            cands += [(min(row) - 1, y, "right"), (max(row) + 1, y, "left")]
            break
    cands += [(12, 10, "down"), (11, 5, "left"), (3, 7, "right"), (12, 8, "up"), (2, 11, "up")]
    out = []
    for x, y, f in cands:
        if len(out) == 3:
            break
        if free(x, y) and (x, y) not in block and reachable(block | {(x, y)}):
            block.add((x, y)); out.append((x, y, f))
    return out


class LoungeCounter(map_objects.BaseMapObjectClass):
    """The reception counter of a club lounge: the two receptionists behind it run the card shop."""
    def def_rect(self):
        self.rect = pygame.Rect(64, 192, 448, 64)

    def interact_object(self, inner_context):
        clerks = [n for n in inner_context.current_npcs.current_npcs if getattr(n, "talk", "") == "shop.lounge_clerk"]
        if clerks:
            px = inner_context.player_character.rect.centerx
            clerk = min(clerks, key=lambda n: abs(n.sprite.rect.centerx - px))
            import shop
            shop.lounge_clerk(clerk, inner_context)


def _make_lounge(club):
    """GB2 layout: island -> lobby -> (up) the club hall; the lobby's left door -> the lounge with the shop."""
    import club_rooms
    entrance = globals()[club + "ClubOverworldEntrance"]
    club_exit = globals()[club + "ClubExit"]
    club_map = globals()[club + "Club"]
    e0, x0 = entrance(), club_exit()
    island_xy, club_xy = (x0.new_x, x0.new_y), (e0.new_x, e0.new_y)
    names = LOUNGE_CLERKS[club]
    clerks = [type(n, (map_npcs.story_npc(n, 18, None, tile, "down", "shop.lounge_clerk"),), {"club": club})
              for n, tile in zip(names, ((2, 2), (4, 2)))]

    def picture(kind):
        img = pygame.image.load(os.path.join("assets", "maps", "%s %s.png" % (kind, club.lower())))
        if kind == "lounge":
            club_rooms.restore_lounge_stools(img, club)
        if club == "Psychic":                  # both Psychic side-room pictures are opaque
            img = img.convert()
        return pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))

    holder = {}

    def exit_class(rect, xy, facing, target):
        class Exit(BaseExitClass):
            def __init__(self):
                self.new_x, self.new_y = xy
                self.facing_direction = facing
                self.replacement_map = target() if callable(target) and not isinstance(target, type) else target
                self.rect = pygame.Rect(*rect)
        return Exit

    def lobby_init(self):
        self.bg_image = picture("lobby")
        self.obstacles = _grid_obstacles(club_rooms.movement_rows(club, "Lobby"))
        self.interact_object_triggers = []
        self.step_triggers = [
            exit_class((256, 512, 128, 64), island_xy, "down", TcgIsland),
            exit_class((256, 0, 128, 64), club_xy, "up", club_map),
            exit_class((0, 256, 64, 64), (14 * 64, 7 * 64), "left", lambda: holder["lounge"]),
            RivalAmbush,
        ]
        self.npcs = []

    import townsfolk
    grid = [list(r) for r in club_rooms.ROOMS[club, "Lounge"]]
    spots = _visitor_spots(grid)
    visitors = [type(n.replace(" ", "").replace("'", ""), (map_npcs.story_npc(n, row, None, spot[:2], spot[2],
                                                                          "townsfolk.lounge_visitor"),),
                     {"club": club})
                for (n, row, _), spot in zip(townsfolk.LOUNGE_VISITORS[club], spots)]

    def lounge_init(self):
        self.bg_image = picture("lounge")
        self.obstacles = _grid_obstacles(club_rooms.movement_rows(club, "Lounge"))
        self.interact_object_triggers = [LoungeCounter]
        self.step_triggers = [exit_class((960, 448, 64, 64), (64, 4 * 64), "right", lambda: holder["lobby"])]
        self.npcs = clerks + visitors

    lobby = type(club + "ClubLobby", (), {"__init__": lobby_init})
    lounge = type(club + "ClubLounge", (), {"__init__": lounge_init})
    holder.update(lobby=lobby, lounge=lounge)
    globals()[lobby.__name__] = lobby
    globals()[lounge.__name__] = lounge

    old_entrance = entrance.__init__

    def entrance_init(self):
        old_entrance(self)
        self.replacement_map = lobby
        self.new_x, self.new_y = 4 * 64, 7 * 64
        self.facing_direction = "up"
    entrance.__init__ = entrance_init

    old_exit = club_exit.__init__

    def exit_init(self):
        old_exit(self)
        self.replacement_map = lobby
        self.new_x, self.new_y = 4 * 64, 2 * 64
        self.facing_direction = "down"
    club_exit.__init__ = exit_init
    return lounge


LOUNGES = {club: _make_lounge(club) for club in LOUNGE_CLERKS}
