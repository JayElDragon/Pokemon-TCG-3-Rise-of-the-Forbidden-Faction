"""Effects for attack texts the TCG Academy decks never had, keyed by the exact text with the
card's own name written as {self}. Used by tools/import_full_sets.py; the "x" effects are played
by game/tcg/extra_fx.py, the rest by the engine's own effect keys."""

S = "{self}"

ATTACKS = {
    "Flip a coin. If heads, this attack does 30 damage plus 10 more damage; if tails, this attack does 30 damage and {self} does 10 damage to itself.":
        {"flipBonus": 10, "tailsSelf": 10},
    "The Defending Pokémon is now Poisoned. It now takes 20 Poison damage instead of 10 after each player's turn (even if it was already Poisoned).":
        {"status": "poisoned", "x": "toxic"},
    "Discard all Energy cards attached to {self} in order to use this attack.":
        {"x": "discardAll"},
    "Does 10 damage to each of your own Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "ownBench", "n": 10},
    "If the Defending Pokémon has a Weakness, you may change it to a type of your choice other than Colorless.":
        {"x": "convertWeak"},
    "Change {self}'s Resistance to a type of your choice other than Colorless.":
        {"x": "convertRes"},
    "If the Defending Pokémon isn't Colorless, this attack does 10 damage to each Benched Pokémon of the same type as the Defending Pokémon (including your own).":
        {"x": "benchSameType", "n": 10},
    "Does 20 damage plus 20 more damage for each Nidoking you have in play.":
        {"x": "perNamed", "names": ["Nidoking"], "n": 20},
    "Unless this attack Knocks Out the Defending Pokémon, return the Defending Pokémon and all cards attached to it to your opponent's hand.":
        {"x": "bounceDef"},
    "During your next turn, {self}'s Slash attack's base damage is 60 instead of 30.":
        {"focus": "Slash"},
    "Flip a coin. If heads, the Defending Pokémon is now Confused and Poisoned.":
        {"flipStatus": ["confused", "poisoned"]},
    "Flip a coin. If heads, the Defending Pokémon can't retreat during your next turn.":
        {"flipNoRetreat": True},
    "Flip 3 coins. This attack does 40 damage times the number of heads. {self} is now Confused (after doing damage).":
        {"flipMulti": 3, "selfStatus": "confused"},
    "Switch {self} with 1 of your Benched Pokémon.":
        {"x": "switch"},
    "Search your deck for a Fighting Basic Pokémon card and put it onto your Bench. Shuffle your deck afterward. (You can't use this attack if your Bench is full.)":
        {"x": "callType", "type": "Fighting", "req": "benchRoom"},
    "Flip a coin. If tails, {self} is now Confused (after doing damage).":
        {"x": "coin", "tails": {"selfStatus": "confused"}},
    "Does 20 damage plus 10 more damage for each damage counter on {self}. Flip a coin. If tails, {self} is now Confused (after doing damage).":
        {"plusSelfCounters": 10, "x": "coin", "tails": {"selfStatus": "confused"}},
    "If the Defending Pokémon attacks {self} during your opponent's next turn, any damage done by the attack is reduced by 20 (after applying Weakness and Resistance). (Benching either Pokémon ends this effect.)":
        {"reduce": 20},
    "Remove a number of damage counters from {self} equal to the damage done to the Defending Pokémon (after applying Weakness and Resistance).":
        {"drainAll": True},
    "Flip a coin. If heads, this attack does 10 damage to each of your opponent's Benched Pokémon. If tails, this attack does 10 damage to each of your own Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "coin", "heads": {"oppBench": 10}, "tails": {"ownBench": 10}},
    "Look at up to 3 cards from the top of either player's deck and rearrange them as you like.":
        {"x": "rearrange"},
    "Remove a number of damage counters from {self} equal to half the damage done to the Defending Pokémon (after applying Weakness and Resistance) (rounded up to the nearest 10). If {self} has fewer damage counters than that, remove all of them.":
        {"drainHalf": True},
    "You may discard any number of Fire Energy cards attached to {self} when you use this attack. If you do, discard that many cards from the top of your opponent's deck.":
        {"x": "fireMill"},
    "Choose 3 of your opponent's Benched Pokémon and this attack does 10 damage to each of them. (Don't apply Weakness and Resistance for Benched Pokémon.) If your opponent has fewer than 3 Benched Pokémon, do the damage to each of them.":
        {"benchSnipe": {"n": 10, "count": 3}},
    "Flip a coin. If heads and if your opponent has any Benched Pokémon, he or she chooses 1 of them and switches it with the Defending Pokémon. (Do the damage before switching the Pokémon.)":
        {"x": "coin", "heads": {"whirlwind": True}},
    "Put up to 2 Energy cards from your discard pile into your hand. {self} does 10 damage to itself.":
        {"x": "recoverEnergy", "n": 2, "selfDamage": 10},
    "Flip a coin. If heads, remove a damage counter from {self}. This attack can't be used if {self} has no damage counters on it.":
        {"flipHeal": 10, "needsCounters": 1},
    "Discard 1 Psychic Energy card attached to {self} in order to use this attack. Put a Trainer card from your discard pile into your hand.":
        {"discard": {"type": "Psychic", "n": 1}, "x": "trainerFromDiscard"},
    "Does 20 damage to each player's Bench. (Don't apply Weakness and Resistance for Benched Pokémon.) {self} does 80 damage to itself.":
        {"benchAll": 20, "selfDamage": 80},
    "Discard 1 Psychic Energy card attached to {self} in order to use this attack. During your opponent's next turn, prevent all effects of attacks, including damage, done to {self}.":
        {"discard": {"type": "Psychic", "n": 1}, "shield": "all"},
    "You may switch {self} with 1 of your Benched Pokémon. (Do the damage before switching the Pokémon.)":
        {"x": "switch", "may": True},
    "Does 30 damage plus 20 more damage for each Water Energy attached to {self} but not used to pay for this attack. You can't add more than 40 damage in this way.":
        {"extraWater": 40, "extraPer": 20},
    "{self} does 10 damage to itself. Flip a coin. If heads, prevent all damage done to {self} during your opponent's next turn. (Any other effects of attacks still happen.)":
        {"selfDamage": 10, "flipShield": "damage"},
    "Flip a number of coins equal to the number of Fire Energy cards attached to {self}. This attack does 50 damage times the number of heads. Discard a number of Fire Energy cards attached to {self} equal to the number of heads.":
        {"x": "fireFlips"},
    "Your opponent flips a coin. If tails, this attack does 20 damage plus 20 more damage; if heads, this attack does 20 damage.":
        {"flipBonus": 20},
    "Choose 1 of your opponent's Pokémon. This attack does 20 damage to that Pokémon. Don't apply Weakness and Resistance for this attack. (Any other effects that would happen after applying Weakness and Resistance still happen.)":
        {"snipeAny": {"n": 20}},
    "Your opponent flips a number of coins equal to the number of Pokémon on his or her Bench. This attack does 20 damage times the number of tails. Don't apply Weakness and Resistance for this attack. (Any other effects that would happen after applying Weakness and Resistance still happen.)":
        {"x": "benchFlips", "noWR": True},
    "Your opponent shuffles his or her Active Pokémon and all cards attached to it into his or her deck. This attack can't be used if your opponent has no Benched Pokémon.":
        {"x": "shuffleDef", "req": "oppBench"},
    "If the Defending Pokémon has any basic Energy cards attached to it, choose 1 of them. If your opponent has any Benched Pokémon, choose 1 of them and attach that Energy card to it.":
        {"x": "moveDefEnergy"},
    "Flip a coins. This attack does 30 damage times the number of heads. If you get 2 or more heads, {self} is now Confused (after doing damage).":
        {"flipMulti": 3, "x": "multiConfuse"},
    "Use this attack only if there are any Fire Energy cards attached to {self}. Flip a coin. If heads, discard 1 of those Energy cards. If tails, this attack does nothing (not even damage).":
        {"needsType": "Fire", "flipFail": True, "x": "discardType", "type": "Fire", "n": 1},
    "Take all Energy cards attached to {self} and attach them to your Benched Pokémon (in any way you choose). If you have no Benched Pokémon, discard all Energy cards attached to {self}.":
        {"x": "energyToBench"},
    "Use this attack only if there are any Fire Energy cards attached to {self}. Flip a coin. If heads, discard 1 of those Energy cards and this attack does 30 damage plus 20 more damage; if tails, this attack does 30 damage.":
        {"needsType": "Fire", "x": "coin", "heads": {"plus": 20, "discard": "Fire"}},
    "Discard 1 Energy card attached to {self} in order to draw up to 3 cards.":
        {"discard": {"type": "Any", "n": 1}, "draw": 3},
    "Flip a coin. If heads, the Defending Pokémon is now Paralyzed. If tails, {self} does 10 damage to itself.":
        {"x": "coin", "heads": {"status": "paralyzed"}, "tails": {"self": 10}},
    "Before doing damage, choose 1 of your opponent's Benched Pokémon and switch it with the Defending Pokémon. Do the damage to the new Defending Pokémon. This attack can't be used if your opponent has no Benched Pokémon.":
        {"x": "gustFirst", "req": "oppBench"},
    "Flip a coin. If heads, choose 1 of your opponent's Benched Pokémon and switch it with the Defending Pokémon. This attack can't be used if your opponent has no Benched Pokémon.":
        {"gustAfter": {"flip": True}, "req": "oppBench"},
    "{self} is now Confused (after doing damage).":
        {"selfStatus": "confused"},
    "You may discard 1 Fire Energy card attached to {self} when you use this attack. If you do and if your opponent has any Benched Pokémon, choose 1 of them and this attack does 10 damage to it. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "fireSnipe"},
    "Search your deck for an Evolution card named Gyarados or Dark Gyarados and put it on {self}. (This counts as evolving {self}.) Shuffle your deck afterward.":
        {"x": "evolveSelf", "names": ["Gyarados", "Dark Gyarados"]},
    "Choose 1 of your opponent's Pokémon. This attack does 10 damage to that Pokémon. Don't apply Weakness and Resistance for this attack. (Any other effects that would happen after applying Weakness and Resistance still happen.)":
        {"snipeAny": {"n": 10}},
    "Flip a coin. If heads, this attack does 10 damage plus 20 more damage and the Defending Pokémon is now Paralyzed; if tails, this attack does 10 damage.":
        {"flipBonus": 20, "headsStatus": "paralyzed"},
    "Does 10 damage plus 10 more damage for each {self}, Magneton, and Dark Magneton on your Bench.":
        {"x": "perNamed", "names": ["Magnemite", "Magneton", "Dark Magneton"], "n": 10, "bench": True},
    "Shuffle your opponent's deck.":
        {"x": "shuffleOppDeck"},
    "Search your deck for a Psychic Energy card and attach it to {self}. Shuffle your deck afterward.":
        {"searchAttach": "Psychic"},
    "Flip a coin. If heads, flip another coin. If the second coin is heads, this attack does 20 damage to each of your opponent's Benched Pokémon. If the second coin is tails, this attack does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "benchCoin2"},
    "Flip a coin. If tails, shuffle {self} and all cards attached to it into your deck (after doing damage).":
        {"flipShuffleSelf": True},
    "Flip a coin. If heads, you may return any number of your Pokémon in play and all cards attached to them to your hand.":
        {"x": "flipRecall"},
    "Shuffle {self} and all cards attached to it into your deck. Then, your opponent shuffles his or her Active Pokémon and all cards attached to it into his or her deck.":
        {"x": "shuffleBoth", "req": "bothBench"},
    "Take up to 2 Lightning Energy cards from your discard pile and attach them to {self}.":
        {"x": "attachDiscardN", "type": "Lightning", "n": 2},
    "Discard all Lightning Energy cards attached to {self} in order to use this attack. Flip a number of coins equal to the number of Lightning Energy cards you discarded. This attack does 30 damage times the number of heads.":
        {"x": "boltFlips"},
    "If an attack does damage to {self} during your opponent's next turn (even if {self} is Knocked Out), flip a coin. If heads, {self} attacks your opponent's Active Pokémon for double that amount of damage. (If {self} takes 20 damage, it does 40 damage to that Pokémon.)":
        {"x": "counter", "double": True},
    "If an attack does damage to {self} during your opponent's next turn (even if {self} is Knocked Out), {self} attacks your opponent's Active Pokémon for 10 damage. (Apply Weakness and Resistance.)":
        {"x": "counter", "n": 10},
    "Whenever {self} is attacked, your opponent flips a coin. If tails, that attack does no damage to {self}. (Any other effects of the attack still happen.) This effect lasts until {self} takes damage (or is Benched or is evolved).":
        {"x": "evasion"},
    "Put a damage counter on each of your opponent's Pokémon has already has any damage counters on it.":
        {"x": "counterDamaged"},
    "Unless this attack Knocks Out the Defending Pokémon, flip 2 coins. If both of them are heads, your opponent shuffles his or her Active Pokémon and all cards attached to it into his or her deck.":
        {"x": "flip2Shuffle"},
    "If your opponent has any Benched Pokémon, choose up to 2 of them. This attack does 20 damage to each of them. (Don't apply Weakness and Resistance for Benched Pokémon.) {self} can't attack during your next turn.":
        {"benchSnipe": {"n": 20, "count": 2}, "x": "restNext"},
    "Draw a card. Then, switch {self} with 1 of your Benched Pokémon. You can't use this attack if your Bench is empty.":
        {"x": "drawSwitch", "req": "ownBench"},
    "Search your deck for a basic Energy card. Show that card to your opponent, then put it into your hand. Shuffle your deck afterward.":
        {"x": "searchBasicEnergy"},
    "Take 1 Lightning Energy card attached to {self} and attach it to 1 of your Benched Pokémon. If you have no Benched Pokémon, discard that Energy card.":
        {"x": "moveEnergyToBench", "type": "Lightning"},
    "Search your deck for any number of Pokémon named Tentacool, Tentacruel, {self}, and/or Misty's Tentacruel. Show those cards to your opponent, then put them into your hand. Shuffle your deck afterward.":
        {"x": "searchNamed", "names": ["Tentacool", "Tentacruel", "Misty's Tentacool", "Misty's Tentacruel"]},
    "{self} is now Asleep (after doing damage).":
        {"selfStatus": "asleep"},
    "Flip 3 coins. For each heads, remove 1 damage counter from each of your Pokémon. If a Pokémon has fewer damage counters than the number of heads, remove all of them.":
        {"x": "healAllFlips"},
    "Flip 2 coins. If 1 or both of them are heads, the Defending Pokémon is now Confused.":
        {"x": "anyHeadsStatus", "s": "confused"},
    "Discard the top 5 cards of your deck. (If there are fewer than 5 cards in your deck, discard all of them.) This attack does 20 damage for each Fire Energy card you discarded in this way.":
        {"x": "topFire"},
    "Choose 1 of your opponent's Benched Pokémon and flip a coin. If heads, this attack does 30 damage to that Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.) This attack can't be used if your opponent has no Benched Pokémon.":
        {"benchSnipe": {"n": 30, "flip": True}, "req": "oppBench"},
    "During your opponent's next turn, whenever {self} takes damage, divide that damage in half (rounded down to the nearest 10). (Any other effects still happen.)":
        {"x": "halve"},
    "Flip a coin. If tails, this attack does nothing to the Defending Pokémon and {self} does 20 damage to itself.":
        {"x": "coin", "tails": {"nodamage": True, "self": 20}},
    "Before doing damage, choose 1 of your opponent's Benched Pokémon and switch it with his or her Active Pokémon. This attack can't be used if your opponent has no Benched Pokémon.":
        {"x": "gustFirst", "req": "oppBench"},
    "Flip a number of coins equal to the total number of Sabrina's Gastlys, {self}s, and Sabrina's Gengars you have in play. This attack does 30 damage times the number of heads.":
        {"x": "perNamedFlips", "names": ["Sabrina's Gastly", "Sabrina's Haunter", "Sabrina's Gengar"]},
    "If the Defending Pokémon was Asleep, it is no longer Asleep.":
        {"x": "wake"},
    "Flip a coin. If heads, remove 3 damage counters from {self} and {self} is now Asleep. If {self} has fewer damage counters than that, remove all of them.":
        {"x": "coin", "heads": {"heal": 30, "selfStatus": "asleep"}},
    "Discard 1 Energy card attached to {self} in order to use this attack. If the Defending Pokémon has any Energy cards attached to it, choose 1 of them and discard it.":
        {"discard": {"type": "Any", "n": 1}, "removeEnergy": True},
    "Flip 4 coins. This attack does 20 damage times the number of heads to the Defending Pokémon and 20 damage times the number of tails to {self}.":
        {"x": "selfFlips", "n": 4},
    "Shuffle your deck.":
        {"x": "shuffleOwnDeck"},
    "Return a Psychic Energy card attached to {self} to your hand in order to use this attack.":
        {"x": "energyToHand", "type": "Psychic"},
    "Flip a coin. If heads, the Defending Pokémon can't attack during your opponent's next turn.":
        {"flipNoAttack": True},
    "Choose up to 3 cards from your hand and put them on top of your deck. Then search your deck for that many basic Energy cards. Show those cards to your opponent, then put them into your hand. Shuffle your deck afterward.":
        {"x": "stackEnergy"},
    "Discard all Fire Energy cards attached to {self}. If all Energy cards attached to {self} provide 2 Fire Energy, discard all of them. This attack does 20 damage plus 20 more damage for each Fire Energy discarded in this way.":
        {"x": "fireBoost", "type": "Fire", "n": 20},
    "Flip a coin. If heads, choose 1 of your opponent's Pokémon. This attack does 40 damage to that Pokémon. Don't apply Weakness and Resistance for this attack. (Any other effects that would happen after applying Weakness and Resistance still happen.)":
        {"snipeAny": {"n": 40, "flip": True}},
    "Flip a coin. If heads, you may attach up to 2 Grass Energy cards from your hand to {self}.":
        {"x": "coin", "heads": {"attachHand": "Grass"}},
    "If your opponent has any Benched Pokémon, choose 2 of them (or 1 if he or she only has 1). This attack does 20 damage to each of them. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"benchSnipe": {"n": 20, "count": 2}},
    "Flip 2 coins. If both of them are heads, this attack does 20 damage to each other Pokémon (even your own). Don't apply Weakness and Resistance for this attack.":
        {"x": "spreadAll"},
    "Unless this attack Knocks Out the Defending Pokémon, choose 1 of your opponent's Benched Pokémon and switch it with the Defending Pokémon.":
        {"x": "gustIfAlive"},
    "If the Defending Pokémon's maximum HP is 50 or less, it can't attack {self} during your opponent's next turn. (Benching or evolving either Pokémon ends this effect.)":
        {"x": "smallGuard"},
    "Flip a coin. If heads, {self}'s maximum HP is now 80 and {self}'s Pound attack's base damage is 30 instead of 10. (Benching {self} ends this effect.)":
        {"x": "coin", "heads": {"grow": 80, "atk": "Pound", "n": 30}},
    "Flip a coin. If heads, this attack does 20 damage plus 30 more damage to the Defending Pokémon and discard all Lightning Energy cards attached to {self}. If tails, this attack does 20 damage.":
        {"x": "coin", "heads": {"plus": 30, "discardAll": "Lightning"}},
    "Flip a coin. If heads, the Defending Pokémon is now Paralyzed. If tails, {self} does 20 damage to itself.":
        {"x": "coin", "heads": {"status": "paralyzed"}, "tails": {"self": 20}},
    "Flip a coin. If tails, discard all Energy cards attached to {self}.":
        {"x": "coin", "tails": {"discardAll": "Any"}},
    "Flip a coin. If heads, choose 1 Energy card attached to each of your opponent's Pokémon that has any Energy cards and discard those Energy cards.":
        {"x": "coin", "heads": {"dropEach": True}},
    "Flip a coin. If heads, switch the number of damage counters on {self} with the number of damage counters on the Defending Pokémon (even if it would Knock Out either Pokémon). (It's okay if 1 of the Pokémon has no damage counters on it.)":
        {"x": "coin", "heads": {"swapCounters": True}},
    "If there are any Lightning Energy cards in your discard pile, attach 1 of them to {self}.":
        {"attachFromDiscard": "Lightning"},
    "{self} does damage to itself equal to 10 times the number of Lightning Energy cards attached to it.":
        {"x": "selfPerType", "type": "Lightning"},
    "Flip a coin. If tails, discard all Fire Energy cards attached to {self}.":
        {"x": "coin", "tails": {"discardAll": "Fire"}},
    "All damage done to {self} during your opponent's next turn is reduced by 20 (after applying Weakness and Resistance).":
        {"reduce": 20},
    "This attack can't be used unless {self} used its Lie Low attack last turn.":
        {"afterAtk": "Lie Low"},
    "Flip a coin. If heads, this attack does 50 damage plus 50 more damage if you have at least 1 Giovanni's Nidoking on your Bench. If tails, this attack does nothing.":
        {"flipFail": True, "x": "perNamed", "names": ["Giovanni's Nidoking"], "n": 50, "bench": True, "flat": True},
    "If you have any Benched Pokémon, flip a coin. If tails, choose 1 of your Benched Pokémon. This attack does 20 damage to that Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "ownBenchCoin"},
    "{self} is now Poisoned.":
        {"selfStatus": "poisoned"},
    "If {self} is Poisoned, this attack's base damage is 40 instead of 20 and the Defending Pokémon is now Poisoned.":
        {"x": "poisonPower", "n": 40},
    "Flip a coin. If heads, this attack does 10 damage plus 30 more damage, and, during your opponent's next turn, prevent all effects of attacks, including damage, done to {self}. If tails, this attack does 10 damage.":
        {"x": "coin", "heads": {"plus": 30, "shield": "all"}},
    "Flip a coin. If heads, your opponent can't play Trainer cards during his or her next turn.":
        {"x": "coin", "heads": {"headache": True}},
    "Does 30 damage plus 10 damage times the number of damage counters on {self}, then flip a coin. If tails, {self} does 30 damage to itself.":
        {"plusSelfCounters": 10, "flipSelfDamage": 30},
    "All Pokémon Powers stop working until the end of your opponent's next turn.":
        {"x": "powersOff"},
    "Move 1 damage counter from each of your Pokémon that has any on it to the Defending Pokémon. (Don't apply Weakness and Resistance.)":
        {"x": "moveCounters"},
    "Does 10 damage to each Pokémon on each player's bench. (Don't apply Weakness and Resistance for Benched Pokémon.) {self} does 50 damage to itself. If there is a Stadium card in play, discard it.":
        {"benchAll": 10, "selfDamage": 50, "x": "discardStadium"},
    "{self} does 20 damage to itself. If there is a Stadium card in play, discard it.":
        {"selfDamage": 20, "x": "discardStadium"},
    "Choose 1 of your opponent's Benched Pokémon, and this attack does 10 damage to it. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"benchSnipe": {"n": 10}},
    "Flip a coin. If heads, you may search your deck for a Trainer card. Show it to your opponent and put it into your hand. Shuffle your deck afterward.":
        {"x": "coin", "heads": {"searchTrainer": True}},
    "Flip a coin. If heads, search your deck for a card that evolves from 1 of your Benched Pokémon and put that card on that Pokémon. (This counts as evolving that Pokémon.) Shuffle your deck afterward.":
        {"x": "coin", "heads": {"evolveBench": True}},
    "Put {self} and all cards attached to it on top of your deck. Then search your deck for any Basic Pokémon or Evolution card not named {self}. Show that card to your opponent, then put it into your hand. Shuffle your deck afterward.":
        {"x": "recycleSelf", "req": "ownBench"},
    "Look at a random card from your opponent's hand. Your opponent shuffles that card into his or her deck.":
        {"x": "handShuffle"},
    "Flip 3 coins. This attack does 30 damage plus 10 more damage for each heads.":
        {"x": "flipPlus", "n": 3, "plus": 10},
    "During your next turn, {self}'s Double-edge attack's damage (base damage and damage to itself) is doubled.":
        {"focus": "Double-edge"},
    "Choose 1 Basic Pokémon in any player's discard pile. Put it onto that player's Bench. Put a number of damage counters on that Pokémon equal to half its HP (rounded down to the nearest 10). (You can't put a Pokémon on a Bench that's full.)":
        {"x": "revive"},
    "Flip a number of coins equal to the number of damage counters on the Defending Pokémon. This attack does 20 damage times the number of heads.":
        {"x": "counterFlips"},
    "Choose 1 of your opponent's Pokémon and flip 3 coins. This attack does 10 damage times the number of heads to that Pokémon. Don't apply Weakness and Resistance for this attack.":
        {"x": "snipeFlips"},
    "Flip a coin. If heads, choose a card from your opponent's discard pile and put it on top of his or her deck.":
        {"x": "coin", "heads": {"toTop": True}},
    "Flip a coin. If heads and if your opponent has any Benched Pokémon, choose 1 of them and this attack does 20 damage to it. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"benchSnipe": {"n": 20, "flip": True}},
    "You and your opponent remove 1 damage counter from each of your Pokémon with damage counters on them.":
        {"x": "healBoth"},
    "If the Defending Pokémon has no damage counters on it, this attack does 40 damage. If it has any damage counters on it, this attack does 10 damage.":
        {"x": "untouched", "n": 40, "n2": 10},
    "Flip a coin. If heads, the Defending Pokémon is now Confused; if tails, the Defending Pokémon is now Asleep.":
        {"flipStatusEither": ["confused", "asleep"]},
    "Flip a coin. If heads, the Defending Pokémon is now Poisoned and this attack does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "coin", "heads": {"status": "poisoned", "oppBench": 10}},
    "Flip a coin. If heads, draw 2 cards.":
        {"flipDraw": 2},
    "Does 10 damage times the number of {self}s you have in play. Before doing damage, you may search your deck for any number of Basic Pokémon named {self} and put them onto your Bench. (You can't get more cards with this attack than you have room on your Bench.) If you do, shuffle your deck afterward.":
        {"x": "groupAttack", "names": ["Koga's Zubat"]},
    "During your next turn, {self}'s Quick Attack's base damage is doubled.":
        {"focus": "Quick Attack"},
    "Flip a coin. If heads, whenever the Defending Pokémon tries to attack, your opponent flips a coin. If tails, that attack does nothing. (This effect lasts until the Defending Pokémon evolves or is Benched.)":
        {"x": "coin", "heads": {"flipToAttack": True}},
    "Flip a coin. If tails, you can't use this attack during your next turn.":
        {"x": "coin", "tails": {"cooldown": True}},
    "Flip 3 coins. If exactly 1 is heads, draw a card. If exactly 2 are heads, this attack does 20 damage. If all 3 are heads, choose 1 of the Defending Pokémon's attacks. {self} copies that attack except for its Energy costs. (No matter what type the Defending Pokémon is, {self}'s type is still Water.)":
        {"x": "mimic"},
    "Flip a coin. If heads, return {self} and all cards attached to it to your hand. (Either way, this attack does its damage.)":
        {"x": "coin", "heads": {"fadeOut": True}},
    "Flip a coin. If heads, the Defending Pokémon is now Confused. If tails, this attack does no damage and {self} is now Confused.":
        {"x": "coin", "heads": {"status": "confused"}, "tails": {"nodamage": True, "selfStatus": "confused"}},
}


POWERS = {
    "As often as you like during your turn (before your attack), you may move 1 damage counter from 1 of your Pokémon to another as long as you don't Knock Out that Pokémon. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "damageSwap"},
    "As often as you like during your turn (before your attack), you may attach 1 Water Energy card to 1 of your Water Pokémon. (This doesn't use up your 1 Energy card attachment for the turn.) This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "rainDance"},
    "Whenever your opponent's attack damages {self} (even if {self} is Knocked Out), this power does 10 damage to the attacking Pokémon. (Don't apply Weakness and Resistance.) This power can't be used if {self} is Asleep, Confused, or Paralyzed when your opponent attacks.":
        {"kind": "strikesBack"},
    "As often as you like during your turn (before your attack), you may take 1 Grass Energy card attached to 1 of your Pokémon and attach it to a different one. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "energyTrans"},
    "At any time during your turn (before your attack), you may Knock Out {self} and attach it to 1 of your other Pokémon. If you do, choose a type of Energy. {self} is now an Energy card (instead of a Pokémon) that provides 2 energy of that type. You can't use this power if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "buzzap"},
    "Whenever an attack (including your own) does 30 or more damage to {self} (after applying Weakness and Resistance), prevent that damage. (Any other effects of attacks still happen.) This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "invisibleWall"},
    "{self} can't become Asleep, Confused, Paralyzed, or Poisoned. This power can't be used if {self} is already Asleep, Confused, or Paralyzed.":
        {"kind": "thickSkinned"},
    "Once during your turn (before your attack), you may change the type of {self} to the type of any other Pokémon in play other than Colorless. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "shift"},
    "Once during your turn (before your attack), you may flip a coin. If heads, remove 1 damage counter from 1 of your Pokémon. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "heal"},
    "Once during your turn (before your attack), you may look at one of the following: the top card of either player's deck, a random card from your opponent's hand, or one of either player's Prizes. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "peek"},
    "No more Evolution cards can be played. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "prehistoric"},
    "If {self} is your Active Pokémon, treat it as if it were the same card as the Defending Pokémon, including type, Hit Points, Weakness, and so on, except {self} can't evolve, always has this Pokémon Power, and you may treat any Energy attached to {self} as Energy of any type. {self} isn't a copy of any other Pokémon while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "transform"},
    "Once during your turn (before your attack), if {self} is on your Bench, you may switch it with your Active Pokémon.":
        {"kind": "stepIn"},
    "Once during your turn (before your attack), you may move 1 damage counter from 1 of your opponent's Pokémon to another (even if it would Knock Out the other Pokémon). This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "curse"},
    "Whenever an attack does anything to {self}, flip a coin. If heads, prevent all effects of that attack, including damage, done to {self}. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "transparency"},
    "As often as you like during your turn (before your attack), you may move 1 damage counter from 1 of your Pokémon to {self} as long as you don't Knock Out {self}. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "strangeBehavior"},
    "Whenever an attack (even your own) does damage to {self} (after applying Weakness and Resistance), that attack does half the damage to {self} (rounded down to the nearest 10). (Any other effects of attacks still happen.) This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "kabutoArmor"},
    "Your opponent plays with his or her hand face up. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "clairvoyance"},
    "At any time during your turn (before your attack), you may return {self} to your hand. (Discard all cards attached to {self}.) This power can't be used the turn you put {self} into play or if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "cowardice"},
    "At any time during your turn (before your attack), you may Knock Out {self} and attach it to 1 of your other Pokémon. If you do, choose a type of Energy. {self} is now an Energy card of that type (instead of a Pokémon) that provides 2 energy. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "buzzap"},
    "Whenever an attack (including your own) does 30 or more damage to {self} (after applying Weakness and Resistance), prevent that damage. (Any other effects of attacks still happen.) This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "invisibleWall"},
    "When you play {self} from your hand, search your deck for up to 2 Basic Pokémon and put them onto your Bench. Shuffle your deck afterward.":
        {"kind": "summonMinions"},
    "Whenever your opponent's Active Pokémon retreats, your opponent flips a coin. If tails, this power does 20 damage to that Pokémon. (Don't apply Weakness and Resistance.) This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "sinkhole"},
    "When you play {self} from your hand, you may choose 1 of your opponent's Pokémon. If you do, {self} does 10 damage to that Pokémon. Apply Weakness and Resistance.":
        {"kind": "sneakAttack"},
    "When {self} is Knocked Out by an attack, flip a coin. If heads, this power does 20 damage for each Water Energy attached to {self} to the Pokémon that Knocked Out {self}. Apply Weakness and Resistance. This power doesn't work if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "finalBeam"},
    "When you play {self} from your hand, choose up to 3 Basic Pokémon and/or Evolution cards from your discard pile and put them into your hand.":
        {"kind": "reelIn"},
    "No Trainer cards can be played. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "hayFever"},
    "Once during your turn (before your attack), you may search your deck for an Evolution card. Show it to your opponent and put it into your hand. Shuffle your deck afterward. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "evolutionaryLight"},
    "As long as {self} is your Active Pokémon, your opponent pays ColorlessColorless more to retreat his or her Active Pokémon. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "stickyGoo"},
    "If {self} does any damage while it's Confused (even to itself), it does 30 more damage.":
        {"kind": "frenzy"},
    "Once during your turn (before your attack), you may take 1 Fire Energy card attached to 1 of your other Pokémon and attach it to {self}. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "gatherFire"},
    "Once during your turn (before your attack), you may switch 1 of your Prizes with the top card of your deck. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "trickery"},
    "When {self} is Knocked Out, you may return it to your hand after discarding it. This power can't be used if {self} is Asleep, Confused, or Paralyzed when it is Knocked Out.":
        {"kind": "rebirth"},
    "Once during your turn (before your attack), you may flip a coin. If heads, and if your opponent has any Benched Pokémon, choose 1 of them and switch it with his or her Active Pokémon. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "fragranceTrap"},
    "You may reduce all damage done by attacks to {self} by 10 (after applying Weakness and Resistance). (Any other effects of attacks still happen). This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "shellArmor"},
    "If your opponent's attack does damage to {self} and {self} is already Asleep (even if it's Knocked Out), this power does 20 damage to the attacking Pokémon.":
        {"kind": "restlessSleep"},
    "All Energy cards attached to {self} provide Grass Energy instead of their usual type. This power works even while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "photosynthesis"},
    "Once during your turn (before your attack), you may remove 1 damage counter from {self}. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "naturalHealing"},
    "Once during your turn (before your attack), you may attach an Evolution card from your hand to {self}. (This doesn't count as evolving {self}.) Treat {self} as if it were that Pokémon instead. It can't evolve, devolve, or use the Pokémon Power of that Pokémon. During your turn, you may discard the Evolution card attached to {self}. This power can't be used if {self} is Asleep, Confused, or Paralyzed. If {self} becomes Asleep, Confused, or Paralyzed, discard all Evolution cards attached to it.":
        {"kind": "shapeshift"},
    "If {self} would be Knocked Out by an opponent's attack, flip a coin. If heads, {self} is not Knocked Out and its remaining HP become 10 instead. This power can't be used if {self} is already Asleep, Confused, or Paralyzed.":
        {"kind": "fortitude"},
    "Whenever {self} attacks, flip 2 coins. If both of them are tails, that attack does nothing. Instead, shuffle {self} and all cards attached to it into your deck. (This power works even if {self} is Confused.)":
        {"kind": "rebellion"},
    "Whenever you attach a Fire Energy card from your hand to {self}, remove 1 damage counter from it, if it has any. This power stops working when {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "healingFire"},
    "If an opponent's attack does damage to {self} (even if {self} is Knocked Out), flip a coin. If heads and if it has any, choose 1 Energy card attached to the attacking Pokémon and discard it. This power can't be used if {self} is already Asleep, Confused, or Paralyzed when your opponent attacks.":
        {"kind": "energyDrain"},
    "If {self} ever has exactly 10 HP left, shuffle it and all cards attached to it into your deck. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "scram"},
    "Once during your turn (before your attack), you may take up to 2 Grass Energy cards attached to your other Pokémon and attach them to {self}. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "soakUp"},
    "As long as {self} is your Active Pokémon, whenever an attack (even your own) does damage to any Pokémon (after applying Weakness and Resistance), that attack only does half the damage to that Pokémon (rounded up to the nearest 10). (Any other effects of attacks still happen.) This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "relaxingScent"},
    "If {self} is your Active Pokémon and gets damaged (even if it's Knocked Out), flip a coin. If tails, this power does 20 damage to each Active Pokémon. This power works even if {self} is already Asleep, Confused, or Paralyzed when it takes damage.":
        {"kind": "shockBlast"},
    "{self} gets +10 HP for each Psychic Energy card attached to it. This power works even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "gaseousForm"},
}

from effects_neo import ATTACKS as _NEO_ATTACKS  # noqa: E402

ATTACKS.update(_NEO_ATTACKS)

from effects_neo import POWERS as _NEO_POWERS  # noqa: E402

POWERS.update(_NEO_POWERS)

DOLL = {"hp": 10, "stage": 0, "type": "Colorless", "attacks": [], "retreat": 0, "weakness": None, "resistance": None,
        "evolvesFrom": None}

# Trainer cards by name: the fields the card gets ("trainer" is a kind of game/tcg/extra_trainers.py,
# or an engine kind; Stadiums also say which "stadium" they are).
TRAINERS = {
    "Clefairy Doll": dict(DOLL, trainer="doll"),
    "Mysterious Fossil": dict(DOLL, trainer="fossil"),
    "Devolution Spray": {"trainer": "devolution"},
    "Impostor Professor Oak": {"trainer": "impostorOak"},
    "Imposter Professor Oak": {"trainer": "impostorOak"},
    "Item Finder": {"trainer": "itemFinder"},
    "Pokémon Breeder": {"trainer": "breeder"},
    "Scoop Up": {"trainer": "scoopUp"},
    "Maintenance": {"trainer": "maintenance"},
    "Pokémon Flute": {"trainer": "flute"},
    "Revive": {"trainer": "revive"},
    "Mr. Fuji": {"trainer": "mrFuji"},
    "Recycle": {"trainer": "recycle"},
    "Here Comes Team Rocket!": {"trainer": "teamRocket"},
    "Rocket's Sneak Attack": {"trainer": "sneakAttack"},
    "Challenge!": {"trainer": "challenge"},
    "Digger": {"trainer": "digger"},
    "Nightly Garbage Run": {"trainer": "garbageRun"},
    "Goop Gas Attack": {"trainer": "goopGas"},
    "Sleep!": {"trainer": "sleep"},
    "The Rocket's Trap": {"trainer": "rocketsTrap"},
    "Blaine's Quiz #1": {"trainer": "quiz1"},
    "Blaine's Quiz #2": {"trainer": "quiz2"},
    "Blaine's Quiz #3": {"trainer": "quiz3"},
    "Charity": {"trainer": "charity"},
    "Blaine's Last Resort": {"trainer": "lastResortBlaine"},
    "Erika's Maids": {"trainer": "erikasMaids"},
    "Good Manners": {"trainer": "goodManners"},
    "Lt. Surge's Treaty": {"trainer": "treaty"},
    "Minion of Team Rocket": {"trainer": "minion"},
    "Recall": {"trainer": "recall"},
    "Sabrina's ESP": {"trainer": "sabrinasEsp"},
    "Tickling Machine": {"trainer": "tickling"},
    "Energy Flow": {"trainer": "energyFlow"},
    "Misty's Duel": {"trainer": "mistysDuel"},
    "Trash Exchange": {"trainer": "trashExchange"},
    "Brock's Protection": {"trainer": "brocksProtection"},
    "Erika's Kindness": {"trainer": "erikasKindness"},
    "Giovanni's Last Resort": {"trainer": "lastResortGiovanni"},
    "Lt. Surge's Secret Plan": {"trainer": "secretPlan"},
    "Misty's Wish": {"trainer": "mistysWish"},
    "Koga's Ninja Trick": {"trainer": "ninjaTrick"},
    "Master Ball": {"trainer": "masterBall"},
    "Misty's Tears": {"trainer": "mistysTears"},
    "Rocket's Secret Experiment": {"trainer": "secretExperiment"},
    "Transparent Walls": {"trainer": "transparentWalls"},
    "No Removal Gym": {"trainer": "stadium", "stadium": "noRemoval"},
    "The Rocket's Training Gym": {"trainer": "stadium", "stadium": "trainingGym"},
    "Narrow Gym": {"trainer": "stadium", "stadium": "narrow"},
    "Chaos Gym": {"trainer": "stadium", "stadium": "chaos"},
    "Resistance Gym": {"trainer": "stadium", "stadium": "resistanceGym"},
    "Rocket's Minefield Gym": {"trainer": "stadium", "stadium": "minefield"},
}

from effects_neo import TRAINERS as _NEO_TRAINERS  # noqa: E402

TRAINERS.update(_NEO_TRAINERS)

ENERGY = {
    "Rainbow Energy": {"energyType": "Grass|Fire|Water|Lightning|Psychic|Fighting|Darkness|Metal", "provides": 1,
                       "special": "rainbow"},
    # Neo (game/tcg/extra_neo.py)
    "Darkness Energy": {"energyType": "Darkness", "provides": 1, "special": "darkness"},
    "Metal Energy": {"energyType": "Metal", "provides": 1, "special": "metal"},
    "Recycle Energy": {"energyType": "Colorless", "provides": 1, "special": "recycle"},
    "Miracle Energy": {"energyType": "Grass|Fire|Water|Lightning|Psychic|Fighting|Darkness|Metal", "provides": 2,
                       "special": "miracle"},
}
