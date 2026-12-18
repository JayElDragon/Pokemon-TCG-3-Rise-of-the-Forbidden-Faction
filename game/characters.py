import pygame
import random
import os
import key_mappings

TILE_SIZE=64
WALK_SPEED=4                    # logical pixels per 60 Hz movement tick
anim_speed=32

spritesheet_yellow_path = os.path.join("assets","npc sprites","pokemon yellow sprites recolored.png")
spritesheet_crystal_path = os.path.join("assets","npc sprites","pokemon crystal sprites recolored.png")
spritesheet_tcg2_path = os.path.join("assets","npc sprites","pokemon tcg2 sprites.png")
spritesheet_gb3_path = os.path.join("assets","npc sprites","GB3 sprites.png")
portrait_sheet_GB2_path=os.path.join("assets","duellists","GB2 profiles.png")
portrait_sheet_GB3_path=os.path.join("assets","duellists","gb3 profile images.png")

spritesheet_yellow=pygame.image.load(spritesheet_yellow_path).convert_alpha()
spritesheet_crystal=pygame.image.load(spritesheet_crystal_path).convert_alpha()
spritesheet_tcg2=pygame.image.load(spritesheet_tcg2_path).convert_alpha()
spritesheet_gb3=pygame.image.load(spritesheet_gb3_path).convert_alpha()

portrait_sheet_GB2=pygame.image.load(portrait_sheet_GB2_path).convert()
portrait_sheet_GB3=pygame.image.load(portrait_sheet_GB3_path).convert()

def load_portrait_from_sheet(portrait_sheet,row,column,max_width=48,max_height=48,image_width=48,image_height=48):
    portrait=portrait_sheet.subsurface(pygame.Rect(row*max_width, column*max_height, image_width, image_height))
    portrait=pygame.transform.scale(portrait, (image_width*4, image_height*4))
    return portrait

def load_portrait_from_sheet_GB3(row, column, max_width=60, max_height=60):
    start_x = row * max_width
    start_y = column * max_height
    temp_surface = portrait_sheet_GB3.subsurface(pygame.Rect(start_x, start_y, max_width, max_height))
    temp_surface = temp_surface.convert()
    actual_width = max_width
    for x in range(max_width - 1, -1, -1):
        column_has_content = False
        for y in range(max_height):
            pixel = temp_surface.get_at((x, y))
            if pixel != (255, 0, 255, 255):
                column_has_content = True
                break
        if column_has_content:
            actual_width = x + 1
            break
    actual_height = max_height
    for y in range(max_height - 1, -1, -1):
        row_has_content = False
        for x in range(actual_width):
            pixel = temp_surface.get_at((x, y))
            if pixel != (255, 0, 255, 255):
                row_has_content = True
                break
        if row_has_content:
            actual_height = y + 1
            break
    portrait = portrait_sheet_GB3.subsurface(pygame.Rect(start_x, start_y, actual_width, actual_height))
    portrait = pygame.transform.scale(portrait, (actual_width * 4, actual_height * 4))
    return portrait

def load_sprites_from_sheet(spritesheet, row):
    sprites = []
    for i in range(10):
        x = i*17 + 1
        y = row*17 + 1
        sprite=spritesheet.subsurface(pygame.Rect(x, y, 16, 16))
        sprite=pygame.transform.scale(sprite, (16*4, 16*4))
        sprites.append(sprite)
    return sprites


_author_sheets = {}


def load_sprites_from_author_sheet(filename, row):
    """The original author's 192x160 Neo character sheets: four characters, one row of twelve 16px
    frames each (back, front, left) x 4 steps. Returns the ten frames Character wants."""
    if filename not in _author_sheets:
        _author_sheets[filename] = pygame.image.load(os.path.join("assets", "npc sprites", filename)).convert_alpha()
    sheet = _author_sheets[filename]
    top = 0 if filename.startswith("cultist") else 16          # that sheet starts at the top edge
    y = top + row * 32
    f = [pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 16, y, 16, 16)), (64, 64)) for i in range(12)]
    flip = lambda img: pygame.transform.flip(img, True, False)
    if filename == "cassandra seymour jack maddie.png" and row == 3:
        # Baddie's last three cells are a different, unfinished palette.
        # Mirror her complete orange walk poses for the other foot.
        frames = [f[4], f[1], flip(f[4]), f[3], f[0], flip(f[3]), f[2], f[5], flip(f[2]), flip(f[5])]
        for frame in frames:
            # Lower orange pixels are part of the outfit, not her hair.
            with pygame.PixelArray(frame.subsurface((0, 0, 64, 44))) as hair:
                hair.replace((255, 162, 37), (204, 103, 25))
        return frames
    return [f[4], f[1], f[10], f[3], f[0], f[9], f[2], f[5], flip(f[2]), flip(f[5])]


def load_portrait_file(filename):
    """A portrait drawn by the original author as its own file (about 60x60), x4."""
    img = pygame.image.load(os.path.join("assets", "duellists", filename)).convert()
    if img.get_width() >= 150:       # already at screen size (the user's drawing, kept exactly as given)
        return img
    if max(img.get_size()) <= 48:
        return pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
    # drawn on a bigger canvas (60x60): x4 made them look too big next to everyone else (user, 2026-12-16).
    # x3 keeps the pixels whole, centred in the same 192x192 frame as the 48x48 portraits
    big = pygame.transform.scale(img, (img.get_width() * 3, img.get_height() * 3))
    out = pygame.Surface((192, 192)).convert()
    out.fill(img.get_at((0, 0)))
    out.blit(big, ((192 - big.get_width()) // 2, 192 - big.get_height()))
    return out


class Character(pygame.sprite.Sprite):
    def __init__(self, x, y, anim_frames,facing_direction):
        pygame.sprite.Sprite.__init__(self)
        self.anim_frames=anim_frames
        self.walking_down_1=anim_frames[0]
        self.facing_down=anim_frames[1]
        self.walking_down_2=anim_frames[2]
        self.walking_up_1=anim_frames[3]
        self.facing_up=anim_frames[4]
        self.walking_up_2=anim_frames[5]
        self.facing_left=anim_frames[6]
        self.walking_left=anim_frames[7]
        self.facing_right=anim_frames[8]
        self.walking_right=anim_frames[9]
        self.move = WALK_SPEED
        self.pixels_remaining=0
        self.walking_side=True
        self.fast_walking=False
        self.up_command=False
        self.down_command=False
        self.left_command=False
        self.right_command=False
        self.accept_key=False
        self.visible=True

        self.facing_direction=facing_direction
        self.map_exit_change_facing()
        self.rect  = self.image.get_rect()
        self.rect.height = min(self.rect.height, 64)     # a taller sprite still stands on one tile
        self.rect.x,self.rect.y = x, y

    def toggle_visibility(self):
        self.visible=not self.visible

    def draw(self, surface, camera_x_offset, camera_y_offset,inner_context):
        clip_top = getattr(self, "clip_top", None)     # a doorway: nothing shows above this map row
        if self.visible and clip_top is not None:
            old = surface.get_clip()
            surface.set_clip(old.clip(pygame.Rect(0, clip_top + camera_y_offset, surface.get_width(), surface.get_height())))
            try:
                self.clip_top = None
                self.draw(surface, camera_x_offset, camera_y_offset, inner_context)
            finally:
                self.clip_top = clip_top
                surface.set_clip(old)
            return
        if self.visible:
            lift = max(0, self.image.get_height() - 64)    # a sprite taller than a tile grows upwards
            point = (self.rect.x + camera_x_offset + getattr(self, "draw_x_offset", 0),
                     self.rect.y + camera_y_offset - lift)
            if inner_context.player_data.currently_greyscale:
                surface.blit(inner_context.perceptual_greyscale(self.image), point)
            else:
                surface.blit(self.image, point)

    def flip_walking_side(self):
        self.walking_side=not self.walking_side

    def cutscene_walk(self,direction):
        self.up_command=False
        self.down_command=False
        self.left_command=False
        self.right_command=False
        
        if direction=="left":
            self.left_command=True
        if direction=="right":
            self.right_command=True
        if direction=="up":
            self.up_command=True
        if direction=="down":
            self.down_command=True

    def still_walking(self):
        return self.pixels_remaining

    def map_exit_change_facing(self):
        if self.facing_direction=="up":
            self.image=self.facing_up
        elif self.facing_direction=="down":
            self.image=self.facing_down
        elif self.facing_direction=="left":
            self.image=self.facing_left
        elif self.facing_direction=="right":
            self.image=self.facing_right
        

    def change_facing(self):
        if self.up_command:
            self.facing_direction="up"
            self.image=self.facing_up
        elif self.down_command:
            self.facing_direction="down"
            self.image=self.facing_down
        elif self.left_command:
            self.facing_direction="left"
            self.image=self.facing_left
        elif self.right_command:
            self.facing_direction="right"
            self.image=self.facing_right

    def change_location(self,x,y,facing="down"):
        self.facing_direction=facing
        self.map_exit_change_facing()
        self.rect.x,self.rect.y = x, y

    def start_walking(self,move_speed):
        self.change_facing()
        if self.up_command:
            self.flip_walking_side()
            self.pixels_remaining=TILE_SIZE
            self.rect.y-=move_speed
            self.pixels_remaining-=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_up
            else:
                if self.walking_side:
                    self.image=self.walking_up_1
                else:
                    self.image=self.walking_up_2
        elif self.down_command:
            self.flip_walking_side()
            self.pixels_remaining=TILE_SIZE
            self.rect.y+=move_speed
            self.pixels_remaining-=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_down
            else:
                if self.walking_side:
                    self.image=self.walking_down_1
                else:
                    self.image=self.walking_down_2
        elif self.left_command:
            self.pixels_remaining=TILE_SIZE
            self.rect.x-=move_speed
            self.pixels_remaining-=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_left
            else:
                self.image=self.walking_left
        elif self.right_command:
            self.pixels_remaining=TILE_SIZE
            self.rect.x+=move_speed
            self.pixels_remaining-=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_right
            else:
                self.image=self.walking_right
        
    def continue_walking(self,move_speed):
        if self.facing_direction=="up":
            self.rect.y-=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_up
            else:
                if self.walking_side:
                    self.image=self.walking_up_1
                else:
                    self.image=self.walking_up_2

        if self.facing_direction=="down":
            self.rect.y+=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_down
            else:
                if self.walking_side:
                    self.image=self.walking_down_1
                else:
                    self.image=self.walking_down_2
        if self.facing_direction=="left":
            self.rect.x-=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_left
            else:
                self.image=self.walking_left
        if self.facing_direction=="right":
            self.rect.x+=move_speed
            if ((TILE_SIZE - self.pixels_remaining) // anim_speed) %2:
                self.image=self.facing_right
            else:
                self.image=self.walking_right

        self.pixels_remaining-=move_speed


    def move_character(self,can_move):
        move_speed=self.move
        if self.fast_walking:
            move_speed=self.move*2
        if self.pixels_remaining<0:
            self.pixels_remaining=0
        if self.pixels_remaining==0:
            self.rect.x=TILE_SIZE*round(self.rect.x/TILE_SIZE)
            self.rect.y=TILE_SIZE*round(self.rect.y/TILE_SIZE)
            if can_move:
                self.start_walking(move_speed)
            else:
                self.change_facing()
        elif self.pixels_remaining>0:
            # Switching between walking and running mid-tile must not overshoot a door or wall.
            self.continue_walking(min(move_speed, self.pixels_remaining))

    def move_npc(self,move_speed):
        if self.pixels_remaining<0:
            self.pixels_remaining=0
        if self.pixels_remaining==0:
            self.start_walking(move_speed)
        elif self.pixels_remaining>0:
            self.continue_walking(move_speed)


class Player(Character):
    def __init__(self, x, y, anim_frames,facing_direction):
        super().__init__(x, y, anim_frames,facing_direction)

    def process_input(self,keys):
        if key_mappings.run_held(keys):
            self.fast_walking=True
        else:
            self.fast_walking=False

        if key_mappings.held(keys,"up"):
            self.up_command=True
        else:
            self.up_command=False

        if key_mappings.held(keys,"down"):
            self.down_command=True
        else:
            self.down_command=False

        if key_mappings.held(keys,"left"):
            self.left_command=True
        else:
            self.left_command=False

        if key_mappings.held(keys,"right"):
            self.right_command=True
        else:
            self.right_command=False

        if key_mappings.held(keys,"affirm"):
            self.accept_key=True
        else:
            self.accept_key=False


class NPC(Character):
    def __init__(self, x, y, anim_frames,facing_direction):
        super().__init__(x, y, anim_frames,facing_direction)
        self.frame_duration=17
        self.loop_counter=random.randint(1,self.frame_duration*4)

    def random_jitter(self):
        movementx=random.choice([-1,1])
        movementy=random.choice([-1,1])
        self.rect.y+=movementy
        self.rect.x+=movementx
        
    def random_input(self):
        self.right_command=False
        self.left_command=False
        self.up_command=False
        self.down_command=False

        rand_choices=random.randint(1,4)
        if rand_choices==1:
            self.right_command=True
        if rand_choices==2:
            self.left_command=True
        if rand_choices==3:
            self.up_command=True
        if rand_choices==4:
            self.down_command=True
        super().move_npc()

    def manual_direction_change(self,direction):
        self.facing_direction=direction

    def walk_in_place(self):
        if self.facing_direction=="down":
            if self.loop_counter>self.frame_duration*4:
                self.loop_counter=1
            if self.loop_counter<=self.frame_duration:
                self.image=self.walking_down_1
            elif self.loop_counter<=self.frame_duration*2:
                self.image=self.facing_down
            elif self.loop_counter<=self.frame_duration*3:
                self.image=self.walking_down_2
            elif self.loop_counter<=self.frame_duration*4:
                self.image=self.facing_down
        if self.facing_direction=="up":
            if self.loop_counter>self.frame_duration*4:
                self.loop_counter=1
            if self.loop_counter<=self.frame_duration:
                self.image=self.walking_up_1
            elif self.loop_counter<=self.frame_duration*2:
                self.image=self.facing_up
            elif self.loop_counter<=self.frame_duration*3:
                self.image=self.walking_up_2
            elif self.loop_counter<=self.frame_duration*4:
                self.image=self.facing_up
        if self.facing_direction=="left":
            if self.loop_counter>self.frame_duration*2:
                self.loop_counter=1
            if self.loop_counter<=self.frame_duration:
                self.image=self.facing_left
            elif self.loop_counter<=self.frame_duration*2:
                self.image=self.walking_left
            elif self.loop_counter<=self.frame_duration*3:
                self.image=self.facing_left
            elif self.loop_counter<=self.frame_duration*4:
                self.image=self.walking_left
        if self.facing_direction=="right":
            if self.loop_counter>self.frame_duration*2:
                self.loop_counter=1
            if self.loop_counter<=self.frame_duration:
                self.image=self.facing_right
            elif self.loop_counter<=self.frame_duration*2:
                self.image=self.walking_right
            elif self.loop_counter<=self.frame_duration*3:
                self.image=self.facing_right
            elif self.loop_counter<=self.frame_duration*4:
                self.image=self.walking_right
        
        self.loop_counter+=1