import ui
import random
import numpy as np

with open("profanity_dict.txt", 'r') as file:
    profanity_words=file.read().splitlines()

vowels="aeiou"

first_consonants=['B', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'M', 'N',
'P', 'R', 'S', 'T', 'V', 'W', 'X', 'Z',"Bl", "Cl", "Fl", "Gl", "Pl",
"Sl", "Br", "Cr", "Dr", "Fr", "Gr", "Pr", "Tr", "Sk", "Sm", "Sn",
"Sp", "St", "Sw", "Tw",'Sh', 'Ch','Th']

second_consonants=['b', 'd', 'f', 'g', 'h', 'j', 'k', 'l', 'm', 'n',
'p', 'r', 's', 't', 'v', 'w', 'x', 'z',"bb","bl", "cl", "fl", "gg","gl", "pl",
"sl", "br", "cr", "dr", "fr", "gr", "pr", "pt", "tr", "sc", "sk", "sm", "sn",
"sp", "st", "sw", "tw",'sh', 'ch','th','ng', 'nt', 'rs', 'll', 'ns', 'ss',
'nd', 'nk', 'ct', 'tt', 'rt', 'ck', 'rr']

third_consonants=['b', 'c', 'd', 'f', 'g', 'h', 'j', 'k', 'l', 'm', 'n',
'p', 'r', 's', 't', 'v', 'w', 'x', 'z',"bl", "cl", "fl", "gl", "pl",
"sk", "sp", "st", 'sh', 'ch','th','ng', 'nt', 'rs', 'll', 'ns', 'ss',
'nd', 'nk', 'ct', 'tt', 'rt', 'ck', 'rr']


#Note: the lists *are* different from each other.
#Don't combine them.

def word_is_safe(string):
        return not any(word in string for word in profanity_words)

def gen_word():
    while True:
        word=""
        word+=random.choice(first_consonants)
        word+=random.choice(vowels)
        word+=random.choice(second_consonants)
        word+=random.choice(vowels)
        if random.randint(0,1):
            word+=random.choice(vowels)
        if random.randint(0,1):
            word+=random.choice(third_consonants)
        if len(word)==4 and word[3]=="e":
            word+="h"
        if word_is_safe(word):
            return word


def reload_map(inner_context,replacement_map, *, transition=True):
    import audio
    import display
    import room_fade
    leaving = type(inner_context.map_holder.current_map).__name__
    cinematic = replacement_map.__name__.startswith("Cutscene") or leaving.startswith("Cutscene")
    if not cinematic:
        # The Gen I cue is for exiting a location onto an island map.
        islands = ("TcgIsland", "NeoContinent")
        exits_to_map = transition and leaving not in islands and replacement_map.__name__ in islands
        audio.sfx("area_door" if exits_to_map else "door")
    if transition and not cinematic:
        room_fade.start(inner_context.screen, display.wide_frame())
    else:
        room_fade.reset()
    inner_context.map_holder.__init__(replacement_map)
    if inner_context.player_data.currently_greyscale:
        inner_context.map_holder.current_map.bg_image.blit(inner_context.perceptual_greyscale(inner_context.map_holder.current_map.bg_image),(0,0))

    inner_context.temp_exit_list.__init__(inner_context.map_holder,inner_context.player_character)
    inner_context.current_npcs.reset(replacement_map)
    inner_context.collision_manager.__init__(inner_context.map_holder.current_map.bg_image, inner_context.player_character, inner_context.screen, inner_context.current_dialogue, inner_context.event_manager, inner_context.map_input_lock, obstacles=inner_context.map_holder.current_map.obstacles, npcs=inner_context.current_npcs)
    import achievements
    achievements.enter_map(inner_context.player_data, replacement_map.__name__)


def award_rewards(inner_context,reward):
    if inner_context.phase_handler.won_last_duel:
        print(f"{reward=}")
        inner_context.player_data.card_pool.extend(reward)
        inner_context.phase_handler.won_last_duel=False



class GlitchEffect:
    def __init__(self):
        self.time_remaining=0

    def process_glitch(self,screen):
        screen_copy = screen.copy()
        array = pygame.surfarray.array3d(screen_copy)
        transposed = np.transpose(array, (1, 0, 2))[:array.shape[0], :array.shape[1]]
        result = np.clip(array[:transposed.shape[0], :transposed.shape[1]] - transposed, 0, 255).astype(np.uint8)
        glitch_surface = pygame.surfarray.make_surface(result)
        screen.blit(glitch_surface, (0, 0))    
        

    def pulse_glitch(self, screen):
        if self.time_remaining>=80 or 30>=self.time_remaining>=0:
            self.process_glitch(screen)
        self.time_remaining -= 1

    def steady_glitch(self,screen):
        self.process_glitch(screen)
        self.time_remaining -= 1

    def start_glitch(self,duration=150):
        self.time_remaining=duration
        
    def check_time_remaining(self):
        return self.time_remaining


class EmptyEvent():
    def __init__(self,loops_left):
        self.loops_left=loops_left
    def decrement_loops(self):
        self.loops_left-=1
    def check_still_looping(self):
        return self.loops_left


def dialogue_facing(player_character,npc):
    if player_character.facing_direction=="down":
        npc.sprite.manual_direction_change("up")
    if player_character.facing_direction=="up":
        npc.sprite.manual_direction_change("down")
    if player_character.facing_direction=="left":
        npc.sprite.manual_direction_change("right")
    if player_character.facing_direction=="right":
        npc.sprite.manual_direction_change("left")


class FFCutsceneHelpers:

    def __init__(self,inner_context):
        self.inner_context=inner_context

    def group_move(self,inner_context,speed):
        for npc in inner_context.current_npcs.current_npcs:
            npc.sprite.cutscene_walk("down")
            npc.sprite.move_npc(speed)

    def check_bottom(self,y_coord):
        lowest=0
        for npc in self.inner_context.current_npcs.current_npcs:
            if npc.rect.bottom>lowest:
                lowest=npc.rect.bottom
        if lowest>y_coord:
            return False
        else:
            return True


def queue_text(inner_context, text, kwargs=None):
    """Queue one dialogue box (text may also be a function returning the text when it shows)."""
    kwargs = kwargs or {}
    em = inner_context.event_manager

    def show():
        t = text() if callable(text) else text
        inner_context.current_dialogue.__init__(inner_context.screen, t, **kwargs)

    em.add_event(show)
    em.add_event(inner_context.current_dialogue.render, [inner_context.event_list], persistent_condition=inner_context.current_dialogue.check_remaining_text)


def autosave(inner_context, *, record_trophies=True):
    import player
    pd = inner_context.player_data
    pc = inner_context.player_character
    pd.current_map_class = type(inner_context.map_holder.current_map)
    pd.x, pd.y, pd.facing = pc.rect.x, pc.rect.y, pc.facing_direction
    try:
        if record_trophies:
            import achievements
            achievements.sync(pd)
        player.write_save(pd)
        return True
    except Exception as e:  # saving must never stop the game
        print("save failed:", e)
        return False


class LazyMedal:
    """The medal animation after a won club duel, only if the duel gave a new medal."""

    def __init__(self, inner_context, box):
        self.ic = inner_context
        self.box = box
        self.fx = None

    def render(self, event_list):
        if self.fx is None:
            m = self.box.pop("medal", None)
            if not m:
                self.fx = False
                return
            import reward_fx
            self.fx = reward_fx.MedalFX(self.ic.screen, *m)
        if self.fx:
            self.fx.render(event_list)

    def active(self):
        return self.fx is None or (bool(self.fx) and self.fx.active())


class LazyOpening:
    """The booster opening after a won duel; the pack only exists once the duel is over, and
    then it goes into the player's cards and is shown. Nothing happens if there is no pack."""

    def __init__(self, inner_context, box):
        self.ic = inner_context
        self.box = box
        self.opening = None

    def render(self, event_list):
        if self.opening is None:
            pack = self.box.pop("pack", None)
            if not pack:
                self.opening = False
                return
            import booster_fx
            self.opening = booster_fx.open_packs(self.ic, [pack])
            autosave(self.ic)
        if self.opening:
            self.opening.render(event_list)

    def active(self):
        return bool(self.opening) and self.opening.active()


class LazyReward:
    """The coins (and booster pack) screen after a duel, made once the duel's result is known."""

    def __init__(self, inner_context, box):
        self.ic = inner_context
        self.box = box
        self.fx = None

    def render(self, event_list):
        if self.fx is None:
            coins = self.box.get("coins")
            if not coins:
                self.fx = False
                return
            import reward_fx
            import tcg_decks
            pack = self.box.get("pack")
            name = tcg_decks.pack_label([tcg_decks.pack_set(pack)]) if pack else ""
            self.fx = reward_fx.RewardFX(self.ic.screen, coins, pack, name)
        if self.fx:
            self.fx.render(event_list)

    def active(self):
        return self.fx is None or (bool(self.fx) and self.fx.active())


def dialogue_duel(npc_self,inner_context,text,name_text=None,profile_image=None,duel=True,post_duel_text=None,player_won_text=None,player_lost_text=None,reward=None,*,mandatory=False,speech_profile=None):
    import tcg_decks
    em = inner_context.event_manager
    em.add_event(dialogue_facing,[inner_context.player_character,npc_self])
    kwargs_dict={}
    if name_text:
        kwargs_dict["name_text"]=name_text
    if profile_image:
        kwargs_dict["profile_image"]=profile_image
    for line in ([text] if isinstance(text, str) else text):
        queue_text(inner_context, line, kwargs_dict)

    pd = inner_context.player_data
    deck = tcg_decks.NPC_DECKS.get(name_text) if duel else None
    club = tcg_decks.MASTERS.get(name_text)
    neo_club = tcg_decks.NEO_MASTERS.get(name_text)
    if neo_club:
        club = neo_club
        left = tcg_decks.neo_members_left(club, pd.beaten)
    else:
        left = tcg_decks.members_left(club, pd.beaten) if club else []
    if deck and left and neo_club:
        queue_text(inner_context, "You can't challenge the Club Leader until you defeat all of the other club members. Still to go: %s." % ", ".join(left), kwargs_dict)
    elif deck and left:
        queue_text(inner_context, "You want to face the master of the %s Club? First beat every member here. Still to go: %s." % (club, ", ".join(left)), kwargs_dict)
    elif deck and not pd.deck:
        queue_text(inner_context, "(You don't have a deck yet! Dr. Mason in the lab can lend you one.)")
    elif deck:
        difficulty, opp_deck = deck
        choice = None
        if not mandatory:
            choice = ui.OverworldChoice(inner_context.screen, [("Duel!", True), ("Not now", False)], "Duel %s?" % name_text, cancel_value=False)
            em.add_event(choice.reset)
            em.add_event(choice.render, [inner_context.event_list], persistent_condition=choice.active)

        def accepted():
            return mandatory or bool(choice.result)

        def start_duel():
            if not accepted():
                return
            inner_context.phase_handler.set_duel_data(
                player_deck=dict(pd.deck), opponent_deck=opp_deck, opponent_name=name_text,
                portrait=profile_image, difficulty=difficulty, progress=tcg_decks.progress(pd.beaten),
                vs_sprite=getattr(getattr(npc_self, "sprite", None), "facing_down", None),
                achievement_encounter="optional" if not club else "club",
                **({"speech_profile": speech_profile} if speech_profile else {}))
            inner_context.phase_handler.set_game_phase("duel")

        em.add_event(start_duel)
        result_box = {}

        def after_duel():
            if not accepted():
                result_box["text"] = None
                return
            res = inner_context.phase_handler.last_duel_result
            if res == "win":
                first = name_text not in pd.beaten
                before = dict(pd.beaten)
                pd.beaten[name_text] = pd.beaten.get(name_text, 0) + 1
                opened = tcg_decks.newly_opened(before, pd.beaten)      # a medal can open new sets
                result_box["pack"] = None          # no free booster after a duel any more (economy v2, 2026-12-16)
                if club and not first:
                    result_box["text"] = "Good duel. Come back whenever you want another round."
                else:
                    result_box["text"] = player_won_text or "Wow, you're really good!"
                coins = tcg_decks.win_coins(name_text, rematch=not first, pd=pd)
                pd.coins += coins
                result_box["coins"] = coins
                result_box["reward"] = ("You received %d coins!" % coins) if coins else "No coins for a rematch!"
                import audio
                audio.jingle("medal" if club and first else "booster")
                if club and first:
                    result_box["medal"] = ("Neo " + club if neo_club else club, "%s MEDAL!" % club.upper())
                if neo_club and first:
                    result_box["reward"] = "You received the %s Medal! (%d of %d Neo medals)  " % (
                        club, len(tcg_decks.neo_medals(pd.beaten)), len(tcg_decks.NEO_CLUBS)) + result_box["reward"]
                elif club and first:
                    result_box["reward"] = "You received the %s Medal! (%d of %d)  " % (
                        club, len(tcg_decks.medals(pd.beaten)), len(tcg_decks.CLUBS)) + result_box["reward"]
                if opened:
                    names = [tcg_decks.SET_NAMES[s] for s in opened]
                    result_box["reward"] += "  New booster %s unlocked: %s!" % (
                        "set" if len(names) == 1 else "sets", ", ".join(names))
            else:
                result_box["text"] = ("A draw. We'll settle it next time." if res == "draw" else
                                      (player_lost_text or "Hah! Better luck next time!"))
                coins = tcg_decks.loss_coins(pd)
                pd.coins += coins
                result_box["reward"] = "You received %d coins for taking part." % coins if coins else ""
                result_box["coins"] = coins
            autosave(inner_context)

        em.add_event(after_duel)
        queue_text(inner_context, lambda: result_box.get("text") or "Maybe later, then.", kwargs_dict)

        def reward_text():
            return result_box.get("reward") or ""

        medal = LazyMedal(inner_context, result_box)       # the medal spins in before the reward text
        em.add_event(medal.render, [inner_context.event_list], persistent_condition=medal.active)
        prize = LazyReward(inner_context, result_box)      # coins and the pack, with the jingle (2026-12-16)
        em.add_event(prize.render, [inner_context.event_list], persistent_condition=prize.active)
        em.add_event(lambda: inner_context.current_dialogue.__init__(inner_context.screen, reward_text()))
        em.add_event(inner_context.current_dialogue.render, [inner_context.event_list], persistent_condition=inner_context.current_dialogue.check_remaining_text)
        opening = LazyOpening(inner_context, result_box)
        em.add_event(opening.render, [inner_context.event_list], persistent_condition=opening.active)
        if post_duel_text:
            queue_text(inner_context, lambda: post_duel_text if accepted() else "", kwargs_dict)

    em.add_event(inner_context.map_input_lock.unlock)
    inner_context.map_input_lock.lock()
