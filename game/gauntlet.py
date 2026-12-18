"""A run of dialogue, choices and duels driven by one event, for the Challenge Cup and the
Pokemon Dome: duels back to back where a loss ends the run.

A Gauntlet is a list of steps that it works through in order, one per frame:

    ("say", text, kwargs)          a dialogue box (text may be a function; "" skips it)
    ("choice", prompt, options, fn) a menu over the map; fn(gauntlet, value) runs on the answer
    ("call", fn)                   fn(gauntlet) runs once; it may insert() more steps or stop()
    ("duel", info)                 a duel; info: name, deck, difficulty, portrait, after(gauntlet, result),
                                   extra (more duel data for duel.py: prize_lines, glitch, title)
    ("overlay", make)              make() gives something with render(event_list) and active(),
                                   drawn over the map until it is done (the booster opening)

start() puts it in the overworld event queue and locks the player until it ends.
"""
import map_helpers
import ui


class Gauntlet:
    def __init__(self, inner_context, steps=()):
        self.ic = inner_context
        self.steps = list(steps)
        self.i = 0
        self.entered = False
        self.finished = False
        self.data = {}
        self.choice = None
        self.waiting_duel = False

    # ---------------------------------------------------------------- building
    def say(self, text, name=None, portrait=None):
        kw = {}
        if name:
            kw["name_text"] = name
        if portrait is not None:
            kw["profile_image"] = portrait
        return ("say", text, kw)

    def insert(self, steps):
        """Put steps right after the current one."""
        self.steps[self.i + 1:self.i + 1] = list(steps)

    def stop(self):
        """Drop everything after the current step."""
        del self.steps[self.i + 1:]

    def start(self, npc=None):
        em = self.ic.event_manager
        if npc is not None:
            em.add_event(map_helpers.dialogue_facing, [self.ic.player_character, npc])
        else:
            # skip a frame so the key press that started it doesn't also close the first page
            em.add_event(lambda: None)
        em.add_event(self.update, persistent_condition=self.active)
        em.add_event(self.ic.map_input_lock.unlock)
        self.ic.map_input_lock.lock()

    # ---------------------------------------------------------------- running
    def active(self):
        return not self.finished

    def update(self):
        chained = False
        while True:
            if self.i >= len(self.steps):
                self.finished = True
                return
            step = self.steps[self.i]
            if not self.entered:
                self.entered = True
                if self.enter(step):
                    self.next()
                    chained = True
                    continue
                if step[0] == "duel":
                    return   # the duel screen takes over; we carry on when it hands back
                if chained and step[0] == "say":
                    # reached through a "call" this frame: the key press that got here must not
                    # also close it (with Instant text it would never be seen)
                    self.ic.current_dialogue.display_text()
                    return
                if chained and step[0] == "choice":
                    self.choice.render([])
                    return
            if self.run(step):
                return
            # the key press that closed this step must not also close the next one
            self.next()
            return

    def next(self):
        self.i += 1
        self.entered = False

    def enter(self, step):
        """Start a step; True if it is already over."""
        kind = step[0]
        ic = self.ic
        if kind == "say":
            text = step[1]() if callable(step[1]) else step[1]
            if not text:
                return True
            ic.current_dialogue.__init__(ic.screen, text, **step[2])
            return False
        if kind == "choice":
            self.choice = ui.OverworldChoice(ic.screen, step[2], step[1], cancel_value=step[2][-1][1])
            self.choice.reset()
            return False
        if kind == "call":
            step[1](self)
            return True
        if kind == "overlay":
            self.overlay = step[1]()
            return False
        if kind == "duel":
            info = step[1]
            pd = ic.player_data
            ic.phase_handler.set_duel_data(player_deck=dict(pd.deck), opponent_deck=info["deck"],
                                           opponent_name=info["name"], portrait=info.get("portrait"),
                                           difficulty=info.get("difficulty", "hard"),
                                           progress=__import__("tcg_decks").progress(pd.beaten), **info.get("extra", {}))
            ic.phase_handler.duel["achievement_encounter"] = info.get("achievement_encounter",self.data.get("achievement_tournament",""))
            ic.phase_handler.achievement_round = None
            ic.phase_handler.last_duel_result = None
            ic.phase_handler.set_game_phase("duel")
            return False
        return True

    def run(self, step):
        """Keep a step going; True while it still needs frames."""
        kind = step[0]
        ic = self.ic
        if kind == "say":
            ic.current_dialogue.render(ic.event_list)
            return bool(ic.current_dialogue.check_remaining_text())
        if kind == "choice":
            self.choice.render(ic.event_list)
            if self.choice.active():
                return True
            step[3](self, self.choice.result)
            return False
        if kind == "overlay":
            self.overlay.render(ic.event_list)
            return self.overlay.active()
        if kind == "duel":
            info = step[1]
            result = ic.phase_handler.last_duel_result
            if result == "win" and info.get("record_win", True):
                pd = ic.player_data
                pd.beaten[info["name"]] = pd.beaten.get(info["name"], 0) + 1
            tag=self.data.get("achievement_tournament")
            evidence=getattr(ic.phase_handler,"achievement_round",None)
            if tag and evidence:
                import achievements
                if result == "win":
                    self.data.setdefault("achievement_rounds",[]).append(evidence)
                    if tag == "cup":
                        achievements.earn(31)
                else:
                    achievements.tournament(ic.player_data,tag,[],False)
            info["after"](self, result)
            map_helpers.autosave(ic)
            return False
        return False
