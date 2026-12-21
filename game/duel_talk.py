"""Mid-duel talking: club leaders, Grand Masters, Neo leaders, Rolando, the champions and Malinda say a line at the turning
points of the duel (start, when they lose a Pokemon, when they knock one of yours out, when they are about to win
or lose). Ordinary duellists stay quiet. Lines are short, all-ages, and in English (the game's language).

who(name) -> a key into LINES, or None for a duellist who doesn't talk.
line(key, moment, rnd) -> a line, or None.
"""
import random

import tcg_decks

LINES = {
    "projerry_hall": {
        "start": ["If you hear a beep, that's the camera. Probably."],
        "lost_mon": ["Good shot. Bad turn for me."],
        "took_mon": ["Tell me I had the camera pointed the right way."],
    },
    "projerry_mirror": {
        "start": ["I've got two angles and one chance not to embarrass myself."],
        "lost_mon": ["Hold that frame. I need to see what I missed."],
        "took_mon": ["The camera got that. The mirror did, too."],
    },
    "projerry_classroom": {
        "start": ["Check both Benches, class. The camera's on yours, too."],
        "lost_mon": ["That's the turn we should talk about after this."],
        "took_mon": ["Timmy, don't zoom in yet. Watch the next turn."],
    },
    "rolando_first": {
        "start": ["Medals tell me you can win. I want to see how you play."],
        "lost_mon": ["All right. I gave you that opening.", "I should've checked your Bench."],
        "took_mon": ["Okay. What's your plan now?", "Let's see what you kept in reserve."],
        "near_win": ["One left. I won't give you a free turn."],
        "near_loss": ["So that's how you play from behind. Noted."],
    },
    "rolando_second": {
        "start": ["I rebuilt this deck for a rematch. Let's see if it holds up."],
        "lost_mon": ["You saw it sooner this time.", "Good catch. I didn't account for that."],
        "took_mon": ["That was the play I missed last time.", "I kept that one in reserve for you."],
        "near_win": ["One left, and you're still making me think."],
        "near_loss": ["I'm running out of room. What did I miss?"],
    },
    "rolando_classroom": {
        "start": ["I used to build a deck just to beat you. This one I wanted to get right."],
        "lost_mon": ["That's the turn I should've planned for.", "Good catch. What did I leave open?"],
        "took_mon": ["I'm keeping one attacker ready this time.", "I waited a turn for that."],
        "near_win": ["One Prize. This is where I used to get careless."],
        "near_loss": ["One Prize left for you. There has to be a line I haven't seen."],
    },
    "malinda": {
        "start": ["Let's see what Mason taught you."],
        "lost_mon": ["This isn't over yet!", "Hmph. A lucky draw.", "You'll pay for that one!"],
        "took_mon": ["Ha! Is that all you've got?", "One more for the Faction!"],
        "near_win": ["Just one more card and it's mine!"],
        "near_loss": ["No... the Faction can't lose to a kid!", "I'm not finished!"],
    },
    "malinda_dome": {
        "start": ["Show me how you earned that title."],
        "lost_mon": ["All right. You saw that one coming."],
        "took_mon": ["Did the Grand Masters give you that much room?"],
        "near_win": ["One Prize left. Then we talk about those cards."],
        "near_loss": ["So that's how you got past Celeste."],
    },
    "malinda_final": {
        "start": ["I need those four cards. Stay out of my way."],
        "lost_mon": ["You didn't make that play at the Dome."],
        "took_mon": ["You should've left the cards at the Dome."],
        "near_win": ["One Prize left. I can finish this."],
        "near_loss": ["I came too far to leave without those cards."],
    },
    "malinda_teacher": {
        "start": ["Class, watch how we set up.", "Save your questions for after the duel."],
        "lost_mon": ["Good. You saw the opening.", "I'd mark that as a mistake on my part."],
        "took_mon": ["Class, what did they leave exposed?", "Watch what happens to their Bench now."],
        "near_win": ["One Prize left. Don't rush the last turn."],
        "near_loss": ["You've left me one way out. Let's see if I can find it."],
    },
    "grand": {
        "start": ["Show me the duelist who beat every club.", "A Grand Master doesn't hold back."],
        "lost_mon": ["Impressive. But this isn't over yet!", "So you can hit back. Good."],
        "took_mon": ["Read the board better than that.", "That's the gap between us."],
        "near_win": ["The last Prize is calling my name."],
        "near_loss": ["You've earned my respect... but I won't give up!"],
    },
    "leader": {
        "start": ["Welcome to my club! Show me your best deck!", "A medal duel! Let's make it a good one."],
        "lost_mon": ["This isn't over yet!", "Not bad! But I've got more!", "Ouch! You're good."],
        "took_mon": ["That's how we duel in my club!", "Got you!"],
        "near_win": ["One more Prize. I'm not easing up."],
        "near_loss": ["Hang on, I can still turn this around!", "Whoa, you're really pushing me!"],
    },
    "boss": {
        "start": ["So you made it this far. Let's duel!"],
        "lost_mon": ["This isn't over yet!", "Hmm, not bad."],
        "took_mon": ["Too slow!", "Down it goes!"],
        "near_win": ["The end is near for you!"],
        "near_loss": ["I won't go down that easily!"],
    },
}


# Personal openers and first knockout callouts; other moments use the role's lines.
LEADERS = {
    "Duke": ("Keep your guard up. The first hit won't decide this.",
             "You left that opening. I only had to take it."),
    "Marlow": ("Take your time. Water wears down stone, too.",
               "You saw the wave. You missed the current."),
    "Blaise": ("I'd get that Bench ready. My deck doesn't warm up slowly.",
               "And that was before things got hot."),
    "Rosalind": ("Go ahead and rush. I planted what I need.",
                 "You watched my Active. You should've watched what was growing."),
    "Thane": ("Try to keep up. My first few turns go fast.",
              "One opening was enough."),
    "Cassius": ("Show me the move you think I won't see coming.",
                "You hid your plan well. Not quite well enough."),
    "Old Shale": ("Settle in. I've seen faster decks run out of road.",
                  "Still standing. That's the part that matters."),
    "Dr. Helix": ("My hypothesis: your deck has one weak link.",
                 "One result doesn't prove it. But it's a start."),
    "Mayor": ("I saved the best seat in the club for you. The other one.",
              "That looked different from up here, didn't it?"),
    "Stella": ("Most people see a little bug and stop paying attention.",
               "Small doesn't mean harmless."),
    "Garry": ("No fancy tricks. Just a deck that does its job.",
              "The plain-looking card got you, didn't it?"),
    "Manny Penton": ("Don't mind the draft. Something always leaves the room.",
                     "Strange. It was sitting right there a moment ago."),
    "Seemore": ("Come on, then. Let's find out what bends first.",
                "Got you. I can still keep this up for a while."),
    "Gizelle": ("Steady hands, now. The room takes some getting used to.",
                "That's what happens when you get stuck in place."),
    "Midnight": ("It's quiet enough now. We can start.",
                 "You knew something was coming. Just not from where."),
    "J.A.": ("Plant your feet. There's going to be a shake.",
             "You felt that one before it landed."),
}
GRANDMASTERS = {
    "Scarlet": ("Good. I was getting tired of waiting for a real match.",
                "Now show me how you fight from behind."),
    "Ivy": ("Don't judge what's on my Bench by what it can do now.",
            "That turn started a long time ago."),
    "Gorman": ("Hit as hard as you can. I want to know where this deck cracks.",
               "I'll take that Prize. What have you got left?"),
    "Silas": ("The obvious move is usually the one I planned around.",
              "You gave me exactly one turn. That's all I needed."),
    "Krona": ("Listen. The air changes just before the strike.",
              "By the time you hear it, it's already hit."),
    "Merle": ("I'd rather have the right opening than the first one.",
              "There it is. I thought I'd have to wait longer."),
    "Lucky": ("Luck gets the credit. Let's see who does the work.",
              "You can call that luck if it makes you feel better."),
    "Maggus": ("Make your first move count. I remember how people open.",
               "I was wondering when you'd give me that turn."),
}

# Opponent loses a Pokemon, opponent has one Prize left, player has one Prize left.
REACTIONS = {
    "Duke": ("Good hit. I dropped my guard.", "One more clean hit. Keep your guard up.",
             "I'm still on my feet. Come and finish it."),
    "Marlow": ("Well played. I'll have to change course.", "One more. Don't fight the current now.",
               "I was steering this match a turn ago. What changed?"),
    "Blaise": ("You put that fire out. I've still got one burning.", "One left. Now's not the time to cool off.",
               "You nearly put me out. Nearly."),
    "Rosalind": ("You cut down the one I was counting on.", "I waited for this. One more card.",
                 "You've cut through my whole setup. Let's see what's left."),
    "Thane": ("You got there first. That's not a feeling I like.", "Last Prize. I've already picked my move.",
              "I went fast and gave you the whole board. Big mistake."),
    "Cassius": ("Huh. That's not where I thought you were going.", "One left. I think I know your next move.",
                "I have one play left that you might not see coming."),
    "Old Shale": ("Even good stone cracks if you know where to hit.", "One more. No need to hurry on my account.",
                  "You wore me down. I didn't give you enough credit."),
    "Dr. Helix": ("Interesting. That wasn't in the first model.", "One more Prize. Let's see if the result holds.",
                  "Well, that rules out my first theory."),
    "Mayor": ("Well, that knocked the wind out of me.", "One more and I can call this meeting to a close.",
              "I'd call a recess, but I doubt you'd let me."),
    "Stella": ("You got that one. The rest aren't so easy to catch.", "One left. Still think they're just bugs?",
               "You found the part of my setup I couldn't protect."),
    "Garry": ("I didn't have a spare for that one.", "One more Prize. Same plan as before.",
              "I'm down to the cards I almost took out of the deck."),
    "Manny Penton": ("Funny. Usually I'm the one making things disappear.", "One left. The room suddenly feels colder.",
                     "I can't very well vanish in the middle of a duel."),
    "Seemore": ("You bent it right where the seam was.", "One more. No shortcuts this close to the end.",
                "There's one piece left that I know I can trust."),
    "Gizelle": ("You found a way through. Very neatly, too.", "One Prize. Keep your hands steady.",
                "I thought I had slowed you down. I was wrong."),
    "Midnight": ("I heard that one coming a beat too late.", "One more, then we turn out the lights.",
                 "Don't reach for the switch just yet."),
    "J.A.": ("I felt that one right through my feet.", "One more and we'll see what stays standing.",
             "The board shifted on me. I'll have to find my footing."),
    "Scarlet": ("Good! I was wondering what it took to get that out of you.", "One left. I won't give you a turn to breathe.",
                "You got this far. I want to see you earn the last one."),
    "Ivy": ("You pruned the branch I meant to keep.", "One more. This is what I was setting up.",
            "You got to me before my last plan could take root."),
    "Gorman": ("That's the first crack. Can you find another?", "One Prize. The board's finally where I want it.",
               "Turns out I built this thing to take one hit too few."),
    "Silas": ("That's the move I should've planned for.", "One left. I've been saving a card for this.",
              "You turned my own plan into an opening. Nicely done."),
    "Krona": ("You struck between beats. I missed it.", "One Prize. The next strike ends it.",
              "I lost the rhythm. No sense pretending otherwise."),
    "Merle": ("I waited too long on that one.", "One left. I'll wait for the right turn.",
              "You've made it hard to wait any longer."),
    "Lucky": ("That wasn't luck. I know the difference.", "One more Prize. I'm not leaving it to luck.",
              "I could use a lucky draw. For once I mean it."),
    "Maggus": ("You broke a line I thought was safe.", "One Prize. I won't pretend this was easy.",
               "I remember how you opened. I didn't see this ending."),
}

for name, (opening, knockout) in {**LEADERS, **GRANDMASTERS}.items():
    lost, near_win, near_loss = REACTIONS[name]
    LINES[name] = dict(start=[opening], took_mon=[knockout], lost_mon=[lost],
                       near_win=[near_win], near_loss=[near_loss])


def rival_profile(encounter):
    return "rolando_first" if encounter == 0 else "rolando_second"


def who(name):
    name = name or ""
    if name == "Rolando":
        return rival_profile(0)
    if name == "Malinda (Teacher)":
        return "malinda_teacher"
    if name in LEADERS or name in GRANDMASTERS:
        return name
    if name.startswith("Malinda"):
        return "malinda"
    if name in tcg_decks.GRAND_MASTERS or name in getattr(tcg_decks, "NEO_GRANDMASTERS", ()):
        return "grand"
    if name in tcg_decks.MASTERS or name in getattr(tcg_decks, "NEO_MASTERS", {}):
        return "leader"
    if name in tcg_decks.BOSSES:
        return "boss"
    return None


def line(key, moment, rnd=random, *, occurrence=0):
    opts = LINES.get(key, {}).get(moment)
    if not opts:
        return None
    if key in REACTIONS:
        # Once per moment so sweeping a Bench never repeats the same line.
        return opts[0] if occurrence == 0 else None
    return rnd.choice(opts)
