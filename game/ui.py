import pygame
import time
import key_mappings
from pixel_font import Font
import pixel_font

font_height=45
font = Font("./assets/pokemon-emerald.otf", font_height)
club_font = Font("./assets/pokemon-emerald.otf", 60)


white = (255, 255, 255)
blue = (0, 0, 255)
black=(0,0,0)

vert_margin=6
hor_margin=16

box_width = 600
box_height = 150
box_x = (640 - box_width) // 2
box_y = 576 - box_height - 20


class ChoiceOptions:
    def __init__(self, inner_context):
        self.inner_context = inner_context
        self.still_active = True
        self.option_manager = OptionManager(["choice 1", "choice 2", "choice 3"])
        self.input_processor = InputProcessor()
    
    def check_still_active(self):
        return self.still_active
    
    def render_ui(self):
        pygame.draw.rect(self.inner_context.screen, (255, 0, 255), (20, 20, 100, 100))
        current_choice = self.option_manager.get_current()
        #print(f"Current: {current_choice}")
    
    def process_input(self):
        actions = self.input_processor.process_events(
            self.inner_context.event_list, 
            self.option_manager.current_index
        )
        
        for action in actions:
            if action == "move_up":
                self.option_manager.move_up()
                print(f"index {self.option_manager.current_index}: {self.option_manager.get_current()}")
            elif action == "move_down":
                self.option_manager.move_down()
                print(f"index {self.option_manager.current_index}: {self.option_manager.get_current()}")
            elif action == "select":
                print(f"Selected: {self.option_manager.get_current()}")
            elif action == "cancel":
                self.still_active = False
    
    def display_choices(self):
        self.render_ui()
        self.process_input()


class InputProcessor:
    
    def process_events(self, event_list, current_state):
        """Process events and return actions"""
        actions = []
        for event in event_list:
            if event.type == pygame.KEYDOWN:
                if key_mappings.is_key(event.key,"up"):
                    actions.append("move_up")
                elif key_mappings.is_key(event.key,"down"):
                    actions.append("move_down")
                elif key_mappings.is_key(event.key,"affirm"):
                    actions.append("select")
                elif key_mappings.is_key(event.key,"cancel"):
                    actions.append("cancel")
        return actions

class OptionManager:
    def __init__(self, options):
        self.options = options
        self.current_index = 0
    
    def move_up(self):
        if self.current_index > 0:
            self.current_index -= 1
            return True
        return False
    
    def move_down(self):
        if self.current_index + 1 < len(self.options):
            self.current_index += 1
            return True
        return False
    
    def get_current(self):
        return self.options[self.current_index]
    
    def get_all_options(self):
        return self.options



# letters a second for the dialogue box; 0 shows the page at once. options.load() sets it at
# start-up (tests that don't load the options get whole pages)
TEXT_CPS = 0


PORTRAIT_SIZE = 175         # dialogue portraits: the 192 px pictures (48x48 art at 4x) shown at 175 (user, 2026-12-16: too big)
_small_portraits = {}


def small_portrait(img):
    """The portrait as the dialogue box shows it: PORTRAIT_SIZE tall, nearest neighbour (no blur)."""
    if img is None or img.get_height() <= PORTRAIT_SIZE:
        return img
    key = id(img)
    if key not in _small_portraits or _small_portraits[key][0] is not img:
        size = (round(img.get_width() * PORTRAIT_SIZE / img.get_height()), PORTRAIT_SIZE)
        _small_portraits[key] = (img, pygame.transform.scale(img, size))
    return _small_portraits[key][1]


def render_dialogue_line(text, color=black, selected_font=None):
    """Original dialogue font, with the chosen size and independent weight."""
    return (selected_font or font).render(text, True, color)


class Dialogue:
    '''
    Note: "dialogue" here refers to both dialogue boxes and non-dialogue
    text boxes that lock the player's input in the same way as a dialogue
    box does.
    I couldn't think of a good term that would refer to both of those but
    wouldn't also include menu text or duel text.'''
    def __init__(self, screen, dialogue_text, name_text=None, profile_image=None,greyscale=False):
        self.screen=screen
        self.name_text=name_text
        self.profile_image=small_portrait(profile_image)
        self.remaining_text=self.preprocess(dialogue_text)
        self.creation_time = time.time()
        self.page_t0 = time.time()
        self.process_current_window()
        self.greyscale=greyscale

    def check_remaining_text(self):
        return self.remaining_text

    def preprocess(self,dialogue_string):
        # Split by spaces, then by newlines, keeping track of the \n characters
        if dialogue_string:
            parts = dialogue_string.split(" ")
            words = []
            temp = []
            for part in parts:
                if '\n' in part:
                    split_part = part.split('\n')
                    for i, sub_part in enumerate(split_part):
                        if i > 0: 
                            words.append("\n")
                        words.append(sub_part)
                else:
                    words.append(part)
            return words
        else:
            return ""

    def elapsed_time(self):
        return time.time() - self.creation_time

    def __bool__(self):
        return len(self.remaining_text)>0

    def geometry(self):
        """(surface, x offset of the picture on it, box x, box width): across the whole wide view when the
        screen is wider than the picture (user, 2026-12-16: 16:9), else the picture's own box."""
        import display
        wide = display.wide_frame() if self.screen is getattr(display, "_state", {}).get("surface") else None
        if wide is not None:
            extra = (wide.get_width() - display.W) // 2
            if extra >= 48:
                return wide, extra, 24, wide.get_width() - 48
        return self.screen, 0, box_x, box_width

    def display_text(self):
        surf, extra, bx, bw = self.geometry()
        if (getattr(self, "_wrap_w", None) != bw or
                getattr(self, "_wrap_size", None) != font.point_size):
            self._wrap_w = bw
            self._wrap_size = font.point_size
            self.process_current_window()
        real_screen = self.screen
        self.screen = surf
        try:
            self._full_bottom = surf is not real_screen    # wide view: the box runs down to the screen's edge
            self._draw_box(bx, bw)
        finally:
            self.screen = real_screen
        if surf is not real_screen:
            # the part over the picture goes on the picture too (the picture is what shows in the middle)
            top = box_y - 46 - (self.profile_image.get_height() if self.profile_image else 0)
            band = pygame.Rect(extra, max(0, top), 640, 576 - max(0, top))
            real_screen.blit(surf, (0, band.y), band)

    def _draw_box(self, box_x, box_width):
        # in the wide view the box reaches the bottom edge: the map showed in the gap under it (user, 2026-12-17)
        bg_box(self.screen,box_x,box_y,box_width,box_height + (28 if getattr(self, "_full_bottom", False) else 0),
               greyscale=False)

        if self.profile_image:
            if self.name_text:
                self.screen.blit(self.profile_image, (box_x+2, box_y-self.profile_image.get_height()-46))
            else:
                self.screen.blit(self.profile_image, (box_x+2, box_y-self.profile_image.get_height()))

        if self.name_text:
            # a name with U+0337 in it (the ending's "M̷áson"): the mark is not drawn as a letter;
            # the letter before it is broken up like a glitch instead
            name_text = self.name_text.replace("̷", "")
            name_font = font.at_most(box_width - 32, 46, name_text, min_size=24) if pixel_font.SIZE else font
            name_surface = render_dialogue_line(name_text, white, name_font)
            if "̷" in self.name_text:
                k = self.name_text.index("̷") - 1
                name_surface = glitch_letter(name_surface, name_font.size(name_text[:k])[0], name_font.size(name_text[k])[0])
            if self.profile_image:
                name_x = box_x+6
                name_y = box_y - 46
                name_box_width=max(name_surface.get_width()+22,self.profile_image.get_width())
                if self.greyscale:
                    pygame.draw.rect(self.screen, (180,180,180), (name_x-5, name_y, name_box_width+3, 48)) 
                else:
                    pygame.draw.rect(self.screen, (30,30,225), (name_x-5, name_y, name_box_width+3, 48)) 
                pygame.draw.rect(self.screen, black, (name_x - 7, name_y, name_box_width + 5, 48),width=2)
                self.screen.blit(name_surface, (name_x+8, name_y))
               
            else:
                name_x = box_x + 15
                name_y = box_y - 46
                if self.greyscale:
                    pygame.draw.rect(self.screen, (180,180,180), (name_x - 10, name_y, name_surface.get_width() + 20, 48),border_top_left_radius=7,border_top_right_radius=7) 
                else:
                    pygame.draw.rect(self.screen, (30,30,225), (name_x - 10, name_y, name_surface.get_width() + 20, 48),border_top_left_radius=7,border_top_right_radius=7) 
                pygame.draw.rect(self.screen, black, (name_x - 12, name_y, name_surface.get_width() + 22, 48),width=2,border_top_left_radius=7,border_top_right_radius=7)
                self.screen.blit(name_surface, (name_x, name_y+2))


        left = self.shown_letters()
        for i, line in enumerate(self.lines):
            if left is not None:
                if left <= 0:
                    break
                line, left = line[:left], left - len(line) - 1
            text_surface = render_dialogue_line(line)
            text_x = box_x + hor_margin
            text_y = box_y + vert_margin + i * self.line_height()
            self.screen.blit(text_surface, (text_x, text_y))

    def shown_letters(self):
        """How many letters of this page are out so far (None: all of them)."""
        if TEXT_CPS <= 0:
            return None
        n = int((time.time() - self.page_t0) * TEXT_CPS)
        return None if n >= sum(len(l) + 1 for l in self.lines) else n

    def page_done(self):
        return self.shown_letters() is None

    def line_height(self):
        return max(font.point_size, font.get_height()) if pixel_font.SIZE else 45

    def process_current_window(self):
        '''checks to see how much will fit in the current window, adds
        that to... self.lines? I guess? while taking the word off of 
        self.words. self.words isn't used, unless the player presses 
        a button and render() sets self.remaining text equal to self.words'''
        self.words = self.remaining_text[:]
        self.lines = []
        current_line = ""
        max_lines = max(1, (box_height - 2 * vert_margin) // self.line_height())
        max_width = (getattr(self, "_wrap_w", None) or box_width) - 2 * hor_margin

        while self.words:
            word = self.words.pop(0)
            
            if word == "\n":
                if current_line:
                    self.lines.append(current_line)
                    current_line = ""
                if len(self.lines) >= max_lines:
                    break
                continue

            if current_line:
                box_width_check_line=current_line+" "+word

            if not current_line:
                box_width_check_line=word 

            if font.size(box_width_check_line)[0] <= max_width:
                current_line = box_width_check_line
            else:
                if current_line:
                    self.lines.append(current_line)
                    current_line = ""
                    if len(self.lines) >= max_lines:
                        self.words.insert(0, word)
                        break
                # Long unbroken tokens must never clip or produce empty pages.
                if font.size(word)[0] > max_width:
                    fit = 1
                    while fit < len(word) and font.size(word[:fit+1])[0] <= max_width:
                        fit += 1
                    self.lines.append(word[:fit])
                    if word[fit:]:
                        self.words.insert(0, word[fit:])
                    if len(self.lines) >= max_lines:
                        break
                else:
                    current_line = word

        if current_line and len(self.lines) < max_lines:
            self.lines.append(current_line)


    def render(self,event_list):

        self.display_text()

        for event in event_list:
            tap = event.type==pygame.MOUSEBUTTONDOWN and getattr(event,"button",0)==1   # a tap anywhere turns the page
            if event.type==pygame.KEYDOWN or tap:
                if tap or key_mappings.is_key(event.key,"affirm") or key_mappings.is_key(event.key,"cancel"):
                    if not self.page_done():
                        # the first press shows the rest of the page, the next one turns it
                        self.page_t0 = 0
                        break
                    import audio
                    audio.sfx("text")
                    self.remaining_text=self.words
                    self.page_t0 = time.time()
                    self.process_current_window()


def glitch_letter(surface, x0, w):
    """Shift thin slices of one letter of a rendered name sideways, a little differently each
    tenth of a second, and drop a stray slice beside it."""
    import random
    out = pygame.Surface((surface.get_width() + 12, surface.get_height()), pygame.SRCALPHA)
    out.blit(surface, (0, 0))
    h = surface.get_height()
    out.fill((0, 0, 0, 0), (x0, 0, w, h))
    rnd = random.Random(int(time.time() * 10))
    for y in range(0, h, 4):
        part = surface.subsurface(pygame.Rect(x0, y, w, min(4, h - y)))
        out.blit(part, (x0 + rnd.choice((-4, -2, 0, 0, 2, 4)), y))
    y = rnd.randrange(0, max(1, h - 4), 4)
    out.blit(surface.subsurface(pygame.Rect(x0, y, w, min(4, h - y))), (x0 + w + 2, y))
    return out


def bg_box(screen,box_x,box_y,box_width,box_height,greyscale=False):
    pygame.draw.rect(screen, (255, 255, 255), (box_x + 4, box_y + 4, box_width - 8, box_height - 8))  # White background
    if greyscale:
        pygame.draw.rect(screen, (70,70,70), (box_x, box_y, box_width, box_height), width=6)  # grey border
        pygame.draw.rect(screen, (150,150,150), (box_x+2, box_y+2, box_width-4, box_height-4), width=2)  # lighter grey middle
    else:
        pygame.draw.rect(screen, (0,0,200), (box_x, box_y, box_width, box_height), width=6)  # Blue border
        pygame.draw.rect(screen, (125,125,255), (box_x+2, box_y+2, box_width-4, box_height-4), width=2)  # light blue middle


def club_name_render(screen, text, border=None):
    keys = pygame.key.get_pressed()
    if not key_mappings.held(keys,"up") and not key_mappings.held(keys,"down") and not key_mappings.held(keys,"right") and not key_mappings.held(keys,"left"):
        f = club_font.fit_width(text, min(552, screen.get_width()-88), min_size=28) if pixel_font.SIZE else club_font
        name_surface = f.render(text, True,(0,0,0))
        w=name_surface.get_width()
        h=name_surface.get_height()
        box_x,box_y,box_width,box_height=48,28,w+40,h+20
        pygame.draw.rect(screen, (255, 255, 255), (box_x + 4, box_y + 4, box_width - 8, box_height - 8))  # White background
        pygame.draw.rect(screen, (0,0,0), (box_x, box_y, box_width, box_height), width=4)  # Black border
        if border:      # the post-game tent: a second border that cycles through colours
            pygame.draw.rect(screen, border, (box_x + 4, box_y + 4, box_width - 8, box_height - 8), width=4)
        screen.blit(name_surface, (68, 40))
    

class OverworldChoice:
    """A list of options drawn over the map, used inside the event queue:
    add_event(choice.render, [event_list], persistent_condition=choice.active).
    `result` holds the chosen value afterwards."""

    def __init__(self, screen, options, prompt="", cancel_value=None):
        import tcg_ui
        self.screen = screen
        self.prompt = prompt
        self.entries = [tcg_ui.Entry(label, value) for label, value in options]
        self.menu = None
        self.result = None
        self.done = False
        self.cancel_value = cancel_value
        self.input = tcg_ui.Input()

    def reset(self):
        import tcg_ui
        self.menu = tcg_ui.ListMenu(self.entries, self.prompt, cancel=self.cancel_value is not None, font=tcg_ui.F32, row_h=40)
        self.done = False
        self.result = None

    def active(self):
        return not self.done

    def render(self, event_list):
        import tcg_ui
        if self.menu is None:
            self.reset()
        presses, taps = self.input.read(event_list)
        r = self.menu.handle(presses, taps)
        h = 40 * len(self.entries) + 30 + 26 * len(tcg_ui.wrap(self.prompt, tcg_ui.F24, 380)) if self.prompt else 40 * len(self.entries) + 24
        rect = pygame.Rect(200, 576 - 24 - h, 420, h)
        self.menu.draw(self.screen, rect)
        if r:
            if r[0] == "select":
                self.result = r[1].value
                self.done = True
            elif r[0] == "cancel":
                self.result = self.cancel_value
                self.done = True
        if self.done:
            self.menu = None
