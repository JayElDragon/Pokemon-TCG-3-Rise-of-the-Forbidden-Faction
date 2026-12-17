"""Effects of the Neo, Southern Islands and Wizards promo attack texts (Phase 7b), keyed like
effects_extra.ATTACKS (exact text, the card's own name as {self}; "{self}" inside an effect is the
card's name too). The "x" effects are played by game/tcg/extra_fx_neo.py."""

ATTACKS = {
    # neo1-1 Ampharos/Gigaspark 40; neo1-2 Azumarill/Bubble Shower 30; basep-22 Articuno/Diamond Dust 20
    "Flip a coin. If heads, the Defending Pokémon is now Paralyzed and this attack does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "coin", "heads": {"status": "paralyzed", "oppBench": 10}},
    # neo1-3 Bellossom/Sweet Nectar 
    "Flip a coin. If heads, remove all damage counters from 1 of your Pokémon.":
        {"x": "coin", "heads": {"healOne": "all"}},
    # neo1-3 Bellossom/Flower Dance 30×
    "Does 30 damage times the number of cards with {self} in their names that you have in play (including this one).":
        {"x": "timesNameIn", "name": "{self}"},
    # neo1-4 Feraligatr/Chomp 50+
    "Flip a number of coins equal to the number of damage counters on {self}. This attack does 50 damage plus 10 more damage for each heads.":
        {"x": "nflips", "count": "selfCounters", "each": 10},
    # neo1-5 Feraligatr/Riptide 10+
    "Does 10 damage plus 10 damage times the number of Water Energy cards in your discard pile. Then, shuffle all Water Energy cards from your discard pile into your deck.":
        {"x": "discardWater"},
    # neo1-7 Jumpluff/Leech Seed 20
    "If this attack damages the Defending Pokémon (after applying Weakness and Resistance), remove 1 damage counter from {self}, if it has any.":
        {"healIfDamage": 10},
    # neo1-8 Kingdra/Dragon Tornado 50
    "If this attack doesn't Knock Out the Defending Pokémon, and if there are any Pokémon on your opponent's Bench, choose 1 of them and switch it with the Defending Pokémon.":
        {"x": "gustIfAlive"},
    # neo1-9 Lugia/Elemental Blast 90
    "Discard a Fire Energy card, a Water Energy card, and a Lightning Energy card attached to {self} in order to use this attack.":
        {"x": "discardTypes", "types": ["Fire", "Water", "Lightning"]},
    # neo1-12 Pichu/Zzzap 
    "Does 20 damage to each Pokémon in play that has a Pokémon Power. Don't apply Weakness and Resistance.":
        {"x": "hitPowers", "n": 20},
    # neo1-13 Skarmory/Steel Wing 30
    "Flip a coin. If heads, all damage done by attacks to {self} during your opponent's next turn is reduced by 20 (after applying Weakness and Resistance).":
        {"x": "coin", "heads": {"reduce": 20}},
    # neo1-14 Slowking/Mind Blast 20+
    "Flip a coin. If heads, this attack does 20 damage plus 10 more damage and the Defending Pokémon is now Confused. If tails, this attack does 20 damage.":
        {"flipBonus": 10, "headsStatus": "confused"},
    # neo1-16 Togetic/Super Metronome 
    "Flip a coin. If heads, choose an attack on 1 of your opponent's Pokémon. Super Metronome copies that attack except for its Energy cost. (You must still do anything else in order to use that attack.) (No matter what type the Defending Pokémon is, {self}'s type is still Colorless.) {self} performs that attack. ({self} can make that attack even if it does not have the appropriate number or type of Energy attached to it necessary to make the attack.)":
        {"x": "superMetronome", "any": True},
    # neo1-16 Togetic/Fly 30; basep-25 Flying Pikachu/Fly 30
    "Flip a coin. If heads, during your opponent's next turn, prevent all effects of attacks, including damage, done to {self}; if tails, this attack does nothing (not even damage).":
        {"x": "coin", "heads": {"shield": "all"}, "tails": {"nodamage": True}},
    # neo1-17 Typhlosion/Flame Burst 60+
    "Flip a coin. If heads, this attack does 60 damage plus 20 more damage and does 20 damage to {self}. If tails, this attack does 60 damage.":
        {"flipBonus": 20, "headsSelf": 20},
    # neo1-18 Typhlosion/Flame Wheel 80
    "Discard 3 Fire Energy cards attached to {self} in order to use this attack. Do 20 damage to each Benched Pokémon (yours and your opponent's). (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"discard": {"type": "Fire", "n": 3}, "benchAll": 20},
    # neo1-21 Donphan/Rapid Spin 50; neo2-2 Forretress/Rapid Spin 30; neo2-21 Forretress/Rapid Spin 30; basep-37 Hit
    "If your opponent has any Benched Pokémon, he or she chooses 1 of them and switches it with his or her Active Pokémon, then, if you have any Benched Pokémon, you switch 1 of them with your Active Pokémon. (Do the damage before switching the Pokémon.)":
        {"whirlwind": True, "x": "switch"},
    # neo1-23 Magby/Sputter 10
    "All Pokémon Powers stop working until the end of your next turn.":
        {"x": "powersOff", "turns": 2},
    # neo1-24 Murkrow/Mean Look 
    "The Defending Pokémon can't retreat as long as {self} remains your Active Pokémon. (Benching or evolving either Pokémon ends this effect.)":
        {"x": "meanLook"},
    # neo1-24 Murkrow/Feint Attack 
    "Choose 1 of your opponent's Pokémon. This attack does 20 damage to that Pokémon. This attack's damage isn't affected by Weakness, Resistance, Pokémon Powers, or any other effects on the Defending Pokémon.":
        {"snipeAny": {"n": 20}},
    # neo1-25 Sneasel/Beat Up 20×
    "Flip a coin for each of your Pokémon in play (including this one). This attack does 20 damage times the number of heads.":
        {"x": "nflips", "count": "ownPokemon", "mode": "times"},
    # neo1-26 Aipom/Pilfer 
    "Shuffle {self} and all cards attached to it into your deck. Flip a coin. If heads, shuffle a card from your discard pile into your deck.":
        {"shuffleSelf": True, "x": "flipDiscardToDeck"},
    # neo1-27 Ariados/Spider Web 
    "Flip a coin. If heads, the Defending Pokémon can't retreat. (Benching or evolving that Pokémon ends this effect.)":
        {"x": "coin", "heads": {"noRetreatLong": True}},
    # neo1-27 Ariados/Poison Bite 20
    "If this attack damages the Defending Pokémon, the Defending Pokémon is now Poisoned and you remove a number of damage counters from {self} equal to half that damage (rounded up to the nearest 10). If {self} has fewer damage counters than that, remove all of them.":
        {"status": "poisoned", "drainHalf": True},
    # neo1-28 Bayleef/Pollen Shield 30
    "During your opponent's next turn, {self} can't become Asleep, Confused, Paralyzed, or Poisoned. (All other effects of attacks, Pokémon Powers and Trainer cards still happen.)":
        {"x": "statusGuard"},
    # neo1-29 Bayleef/Sweet Scent 
    "Flip a coin. If heads and if any of your Pokémon have any damage counters on them, then remove 2 damage counters from 1 of them (or 1 if it only has 1). If tails and if any of your opponent's Pokémon have any damage counters on them, choose 1 of them and remove 2 damage counters from it (or 1 if it only has 1).":
        {"x": "coin", "heads": {"healOne": 20}, "tails": {"healOpp": 20}},
    # neo1-30 Clefairy/Squaredance 
    "Flip a number of coins equal to the total number of Pokémon in play. For each heads, you may search your deck for a basic Energy card, show it to your opponent, and put it into your hand. Shuffle your deck afterward.":
        {"x": "flipsSearchEnergy"},
    # neo1-31 Croconaw/Screech 
    "Until the end of your next turn, if an attack damages the Defending Pokémon (after applying Weakness and Resistance), that attack does 20 more damage to the Defending Pokémon":
        {"x": "vuln", "n": 20},
    # neo1-31 Croconaw/Jaw Clamp 30
    "Until the end of your opponent's next turn, as long as {self} is your Active Pokémon, the Defending Pokémon can't retreat, and if the effect of an attack, Pokémon Power, or Trainer card would change that player's Active Pokémon, that part of the effect does nothing.":
        {"noRetreat": True},
    # neo1-32 Croconaw/Sweep Away 50
    "Discard the top 3 cards from your deck.":
        {"x": "millSelf", "n": 3},
    # neo1-34 Flaaffy/Discharge 30×
    "Discard all Lightning Energy cards attached to {self} in order to use this attack. Flip a number of coins equal to the number of Lightning Energy cards you discarded. This attack does 30 damage times then number of heads.":
        {"x": "boltFlips"},
    # neo1-34 Flaaffy/Electric Current 20
    "Take 1 Lightning Energy cards attached to {self} and attach it to 1 of your Benched Pokémon. If you have no Benched Pokémon, discard that Energy card.":
        {"x": "moveEnergyToBench", "type": "Lightning"},
    # neo1-36 Gloom/Strange Powder 20
    "Flip a coin. If heads, the Defending Pokémon is now Confused. If tails, the Defending Pokémon is now Asleep.":
        {"flipStatusEither": ["confused", "asleep"]},
    # neo1-36 Gloom/Sticky Nectar 20+
    "Flip a coin. If heads, this attack does 20 damage plus 10 more damage and, until the end of your next turn, as long as {self} is your Active Pokémon, the Defending Pokémon can't retreat, and if the effect of an attack, Pokémon Power, or Trainer card would change that player's Active Pokémon, that part of the effect does nothing. If tails, this attack does 20 damage.":
        {"x": "coin", "heads": {"plus": 10, "lockIn": 2}},
    # neo1-37 Granbull/Raging Charge 10+
    "This attack does 10 damage plus 10 more damage for each damage counter on {self}. Then, {self} does 20 damage to itself.":
        {"plusSelfCounters": 10, "selfDamage": 20},
    # neo1-39 Ledian/Baton Pass 30
    "If you have any Grass Pokémon on your Bench, remove all Grass Energy cards from {self} and attach them to 1 of those Pokémon, then switch {self} with that Pokémon.":
        {"x": "grassSwitch"},
    # neo1-41 Miltank/Milk Drink 
    "Flip 2 coins. Remove 2 damage counters times the number of heads from {self}. If it has fewer damage counters than that, remove all of them.":
        {"x": "flipHealN", "n": 2, "per": 20},
    # neo1-43 Phanpy/Endure 
    "Flip a coin. If heads, then if, during your opponent's next turn, {self} would be Knocked Out by an attack, {self} isn't Knocked Out and its remaining HP become 10 instead.":
        {"x": "coin", "heads": {"endure": True}},
    # neo1-44 Piloswine/Freeze 10
    "Flip a coin. If heads, the Defending Pokémon can't attack. (Benching or evolving the Defending Pokémon ends this effect.)":
        {"x": "coin", "heads": {"cantAttack": 2}},
    # neo1-44 Piloswine/Blizzard 30
    "Flip a coin. If heads, this attack does 10 damage to each of your opponent's Benched Pokémon; if tails, this attack does 10 damage to each of your own Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "coin", "heads": {"oppBench": 10}, "tails": {"ownBench": 10}},
    # neo1-46 Quilava/Fire Wind 20
    "If your opponent has any Benched Pokémon, choose 1 of them. Flip 2 coins. For each heads, this attack does 10 damage to that Pokémon. (Don't apply Weakness and Resistance.)":
        {"x": "benchFlipSnipe", "n": 2, "per": 10},
    # neo1-47 Quilava/Char 30
    "If the Defending Pokémon doesn't have a Char counter on it, flip a coin. If heads, put a Char counter on it. A Char counter requires your opponent to flip a coin after every turn. If tails, put 2 damage counters on the Pokémon with that Char counter. (Char counters stay on the Pokémon as long as it's in play.)":
        {"x": "char"},
    # neo1-52 Xatu/Prophecy 
    "Look at the top 3 cards of either player's deck and rearrange them as you like.":
        {"x": "rearrange"},
    # neo1-54 Chikorita/Growl ; neo3-42 Chinchou/Negative Ion 10
    "If the Defending Pokémon attacks {self} during your opponent's next turn, any damage done to {self} is reduced by 10 (before applying Weakness and Resistance). (Benching or evolving either Pokémon ends this effect.)":
        {"x": "reduceBefore", "n": 10},
    # neo1-56 Cyndaquil/Leer ; neo1-81 Totodile/Leer 
    "Flip a coin. If heads, the Defending Pokémon can't attack {self} during your opponent's next turn. (Benching or evolving either Pokémon ends this effect.)":
        {"flipNoAttack": True},
    # neo1-57 Cyndaquil/Fireworks 20
    "Flip a coin. If tails, discard 1 Energy card attached to {self}.":
        {"x": "coin", "tails": {"discard": "Any"}},
    # neo1-62 Horsea/Fin Slap 20+
    "If an attack damaged {self} during your opponent's last turn, this attack does 20 damage plus 10 more damage. If not, this attack does 20 damage.":
        {"x": "revenge", "n": 10},
    # neo1-65 Mareep/Static Electricity 
    "For each {self} in play, you may search your deck for a Lightning Energy card and attach it to {self}. Shuffle your deck afterward.":
        {"x": "chargeNamed", "type": "Lightning"},
    # neo1-69 Onix/Screech ; neo2-4 Houndoom/Crunch 30; neo2-23 Houndoom/Crunch 30; neo3-29 Golbat/Screech 
    "Until the end of your next turn, if an attack damages the Defending Pokémon (after applying Weakness and Resistance), that attack does 20 more damage to the Defending Pokémon.":
        {"x": "vuln", "n": 20},
    # neo1-74 Snubbull/Roar 
    "Flip a coin. If heads and if your opponent has any Benched Pokémon, he of she chooses 1 of them and switches it with the Defending Pokémon. (Do the damage before switching the Pokémon.)":
        {"x": "coin", "heads": {"whirlwind": True}},
    # neo1-75 Spinarak/Scary Face 
    "Flip a coin. If heads, until the end of your opponent's next turn, the Defending Pokémon can't attack or retreat.":
        {"x": "coin", "heads": {"pin": True}},
    # neo2-4 Houndoom/Flamethrower 50; neo2-23 Houndoom/Flamethrower 50
    "Discard 1 Fire Energy card attached to {self} or this attack does nothing.":
        {"x": "discardOrFail", "type": "Fire", "n": 1},
    # neo2-5 Houndour/Collect Fire 20; neo2-24 Houndour/Collect Fire 20
    "If there are any Fire Energy cards in your discard pile, choose 1 of them and attach it to {self}.":
        {"attachFromDiscard": "Fire"},
    # neo2-6 Kabutops/Hydrocutter 40×; neo2-25 Kabutops/Hydrocutter 40×
    "Flip a number of coins equal to the number of Energy cards attached to {self}. This attack does 40 damage times the number of heads. You can't flip more than 3 coins in this way.":
        {"x": "nflips", "count": "selfEnergy", "cap": 3, "mode": "times"},
    # neo2-7 Magnemite/Lock-on ; neo2-26 Magnemite/Lock-on 
    "During your next turn, treat any tails flipped when using {self}'s Electric Bolt attack as if they were heads. (Benching or evolving either Pokémon ends this effect.)":
        {"x": "lockOn", "atk": "Electric Bolt"},
    # neo2-7 Magnemite/Electric Bolt 50; neo2-26 Magnemite/Electric Bolt 50
    "Flip 2 coins. If both are heads, the Defending Pokémon is now Paralyzed. If either of them is tails, this attack does nothing (not even damage).":
        {"flipAll": 2, "status": "paralyzed"},
    # neo2-10 Scizor/False Swipe ?; neo2-29 Scizor/False Swipe ?
    "Does damage equal to half the Defending Pokémon's remaining HP (rounded down to the nearest 10).":
        {"x": "halfHpDown"},
    # neo2-11 Smeargle/Sketch ; neo2-30 Smeargle/Sketch 
    "If the Defending Pokémon attacked last turn, and {self} was in play during that attack, {self} copies that attack except for its Energy costs and anything else required in order to use that attack.":
        {"x": "copyLast"},
    # neo2-12 Tyranitar/Trample 50; neo2-31 Tyranitar/Trample 50
    "For each Benched Pokémon in play (yours and your opponent's), flip a coin. If heads, this attack does 30 damage to that Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "benchEachFlip", "n": 30},
    # neo2-16 Wobbuffet/Counter ; neo2-35 Wobbuffet/Counter 
    "If an attack damages {self} during your opponent's next turn (even if {self} is Knocked Out), flip a coin. If heads, {self} attacks the Defending Pokémon for an equal amount of damage.":
        {"x": "counter", "equal": True},
    # neo2-17 Yanma/Shockwave ; neo2-36 Yanma/Shockwave 
    "Flip a coin. If heads, this attack does 10 damage to each of your opponent's Pokémon. Don't apply Weakness and Resistance. Then, if your opponent has any Benched Pokémon, he or she chooses 1 of them and switches it with the Defending Pokémon.":
        {"x": "coin", "heads": {"oppAll": 10}, "whirlwind": True},
    # neo2-18 Beedrill/Triple Poison 10
    "Flip a coin. If heads, the Defending Pokémon is now Poisoned. Your opponent now puts 3 damage counters on it instead of 1 after each player's turn (even if it was already Poisoned).":
        {"x": "coin", "heads": {"status": "poisoned", "poison": 3}},
    # neo2-19 Butterfree/Magic Dust 20
    "Flip a coin. If heads, the Defending Pokémon is now either Asleep, Confused, Paralyzed, or Poisoned (your choice).":
        {"flipStatusChoice": True},
    # neo2-19 Butterfree/Hyper Reverse 
    "Does 10 damage times the number of Energy attached to the Defending Pokémon. After doing damage, remove a number of damage counters from {self} equal to the amount of damage done to the Defending Pokémon (after applying Weakness and Resistance).":
        {"x": "timesDefEnergy", "drainAll": True},
    # neo2-32 Umbreon/Pursuit 30
    "During your opponent's next turn, if the Defending Pokémon tries to retreat, do 10 damage to it. (Don't apply Weakness and Resistance.)":
        {"x": "retreatTrap"},
    # neo2-37 Corsola/Recover 
    "Discard 1 Water Energy card attached to {self} or this attack does nothing. Remove all damage counters from {self}.":
        {"x": "discardOrFail", "type": "Water", "n": 1, "healAll": True},
    # neo2-39 Houndour/Plunder 20
    "Before doing damage, discard all Trainer cards attached to the Defending Pokémon (before they affect the damage).":
        {"x": "stripTools"},
    # neo2-41 Kakuna/Secrete Poison 
    "During your opponent's next turn, whenever your opponent's attack damages {self} (even if {self} is Knocked Out), your opponent's Active Pokémon is now Poisoned and {self} does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "spikes"},
    # neo2-42 Metapod/Harden 
    "During your opponent's next turn, whenever 20 or less damage is done to {self} (after applying Weakness and Resistance), prevent that damage. (Any other effects of attacks still happen).":
        {"x": "guard", "hi": 20},
    # neo2-42 Metapod/Hatch 
    "Flip a coin. If heads, remove all damage counters from {self}. Then, search your deck for a card that evolves from {self} and attach that card to {self}. This counts as evolving {self}. Shuffle your deck afterward.":
        {"x": "growFlip"},
    # neo2-43 Omastar/Spike Barrage 20+
    "Flip a number of coins equal to the number of Water Energy attached to {self}. This attack does 20 damage plus 20 more damage for each heads.":
        {"x": "nflips", "count": "type", "type": "Water", "each": 20},
    # neo2-44 Poliwhirl/Belly Drum 
    "Put 3 damage counters on {self}. If this doesn't Knock Out {self}, search your deck for 2 Basic Energy cards and attach them to {self}. Shuffle your deck afterward.":
        {"x": "chargeUp"},
    # neo2-45 Pupitar/Dust Devil 
    "Does 10 damage to each non-Fighting Pokémon in play. Don't apply Weakness and Resistance.":
        {"x": "hitNonType", "type": "Fighting", "n": 10},
    # neo2-46 Scyther/Fury Cutter 10+
    "Flip 4 coins. This attack does 10 damage plus 10 more damage if exactly 1 is heads, or 20 more damage if exactly 2 are heads, or 40 more damage if exactly 3 are heads, or 80 more damage if all 4 are heads.":
        {"x": "flip4Doubling"},
    # neo2-52 Xatu/Energy Cycle 
    "Flip a coin. If heads, choose 1 Energy card attached to the Defending Pokémon and 1 of your opponent's Benched Pokémon. Attach that Energy card to that Pokémon.":
        {"x": "coin", "heads": {"moveDefEnergy": True}},
    # neo2-56 Kabuto/Work Together 10+
    "Flip a coin. If heads, this attack does 10 damage plus 10 more damage for each Omanyte, Omastar, {self}, and {self}ps on your Bench.":
        {"x": "coin", "heads": {"plusNamed": {"names": ["Omanyte", "Omastar", "Kabuto", "Kabutops"], "n": 10, "bench": True}}},
    # neo2-59 Natu/Confuse Ray 10
    "Flip a coin. If heads, the Defending Pokémon is now Confused":
        {"flipStatus": "confused"},
    # neo2-61 Pineco/Burst 40
    "Flip a coin. If heads, {self} does 40 damage to itself and 10 damage to each Pokémon on each player's Bench. (Don't apply Weakness and Resistance for Benched Pokémon.) Flip a coin. If tails, this attack does nothing (not even damage).":
        {"x": "doubleRisk"},
    # neo2-65 Teddiursa/Nap Time 
    "Remove all damage counters from {self}. {self} is now Asleep.":
        {"healAll": True, "selfStatus": "asleep"},
    # neo2-70 Weedle/Spike Stab 20
    "Flip a coin. If heads, the Defending Pokémon is now Poisoned. If tails, this attack does nothing (not even damage).":
        {"flipFail": True, "status": "poisoned"},
    # neo2-71 Wooper/Slime 
    "If an attack would do damage to {self} during your opponent's next turn, your opponent flips a coin. If tails, prevent all damage to {self} from that attack. (Any other effects of that attack happen.)":
        {"x": "evasion", "next": True},
    # neo3-1 Ampharos/Attract Current 20
    "Flip 3 coins. For each heads, you may search your deck for a Lightning Energy card and attach it to 1 of your Lightning Pokémon. Shuffle your deck afterward.":
        {"x": "flipsAttachType", "n": 3, "type": "Lightning"},
    # neo3-1 Ampharos/Gigavolt 40+
    "Flip a coin. If heads, this attack does 40 damage plus 20 more damage. If tails, this attack does 40 damage and the Defending Pokémon is now Paralyzed.":
        {"flipBonus": 20, "tailsStatus": "paralyzed"},
    # neo3-3 Celebi/Psychic Damage 
    "Flip 3 coins. For each heads, put 1 damage counter on the Defending Pokémon.":
        {"x": "flipsCounters", "n": 3},
    # neo3-4 Crobat/Triggered Poison 20
    "If your opponent attaches an Energy card to the Defending Pokémon during his or her next turn, that Pokémon becomes Poisoned.":
        {"x": "energyTrap"},
    # neo3-4 Crobat/Cross Attack 20×
    "Flip 4 coins. This attack does 20 damage times the number of heads. If you get 2 or more heads, the Defending Pokémon is now Confused.":
        {"flipMulti": 4, "x": "multiStatus", "s": "confused"},
    # neo3-5 Delibird/Present 
    "Flip 3 coins. If exactly 1 is heads, this attack does 40 damage. If exactly 2 are heads, remove 3 damage counters from the Defending Pokémon. If the Defending Pokémon has fewer damage counters than that, remove all of them. If all 3 are heads, this attack does 60 damage. If all 3 are tails, remove all damage counters from the Defending Pokémon.":
        {"x": "present"},
    # neo3-6 Entei/Searing Flames 60
    "Discard 2 Fire Energy cards attached to {self} or this attack does nothing.":
        {"x": "discardOrFail", "type": "Fire", "n": 2},
    # neo3-7 Ho-oh/Stoke 
    "You may search your deck for a Fire Energy card and attach it to Ho-Oh. Shuffle your deck afterward.":
        {"searchAttach": "Fire"},
    # neo3-7 Ho-oh/Sacred Fire 
    "Flip a coin. If heads, choose 1 of your opponent's Pokémon. This attack does 40 damage to that Pokémon. Don't apply Weakness and Resistance.":
        {"snipeAny": {"n": 40, "flip": True}},
    # neo3-8 Houndoom/Dark Flame 20
    "Discard 1 Fire Energy card attached to {self} or this attack does nothing. If there are any Darkness Energy cards in your discard pile, attach 1 of them to {self}.":
        {"x": "discardOrFail", "type": "Fire", "n": 1, "attachDiscard": "Darkness"},
    # neo3-8 Houndoom/Black Fang 30+
    "Flip a number of coins equal to the number of Darkness Energy attached to {self}. This attack does 30 damage plus 10 more damage for each heads.":
        {"x": "nflips", "count": "type", "type": "Darkness", "each": 10},
    # neo3-9 Jumpluff/Evolutionary Spore 
    "Choose any number of your Hoppips and Skiplooms. Then, for each Pokémon you chose in this way, you may search your deck for a card that evolves from that Pokémon and attach it to that Pokémon. (This counts as evolving those Pokémon.) Shuffle your deck afterward.":
        {"x": "evolveAll", "names": ["Hoppip", "Skiploom"]},
    # neo3-11 Misdreavus/Perish Song 
    "If the Defending Pokémon is Asleep and was attacked with Night Eyes during your last turn, it is Knocked Out.":
        {"afterAtk": "Night Eyes", "x": "perish"},
    # neo3-12 Porygon2/Delta Beam 20
    "Flip a coin. If heads, choose whether the Defending Pokémon becomes Asleep, Confused, or Paralyzed.":
        {"flipStatusChoice": True, "statusList": ["asleep", "confused", "paralyzed"]},
    # neo3-14 Suicune/Aurora Wave 30
    "Flip 2 coins. If both are heads, the Defending Pokémon is now Paralyzed. If only 1 is heads, the Defending Pokémon is now Asleep.":
        {"x": "flip2Status", "both": "paralyzed", "one": "asleep"},
    # neo3-15 Aerodactyl/Fly 30; si1-9 Butterfree/Fly 30
    "Flip a coin. If heads, during your opponent's next turn, prevent all effects of attacks, including damage, done to {self}. If tails, this attack does nothing (not even damage).":
        {"x": "coin", "heads": {"shield": "all"}, "tails": {"nodamage": True}},
    # neo3-16 Celebi/Psychic Leaf 10+
    "Flip a coin for each Energy attached to the Defending Pokémon. This attack does 10 damage plus 10 more damage for each heads. Remove a number of damage counters from {self} equal to the damage done to the Defending Pokémon (after applying Weakness and Resistance). If {self} has fewer damage counters than that, remove all of them.":
        {"x": "nflips", "count": "defEnergy", "each": 10, "drainAll": True},
    # neo3-17 Entei/Mega Flame 50
    "Flip 2 coins. For each tails, discard 1 Fire Energy card from {self}, if it has any.":
        {"x": "flipsDiscard", "n": 2, "type": "Fire"},
    # neo3-18 Ho-oh/Rainbow Burn 30+
    "This attack does 30 damage plus 10 more damage for each type of Basic Energy card, if any, attached to Ho-Oh.":
        {"x": "rainbowBurn"},
    # neo3-19 Kingdra/Genetic Memory 
    "Use any attack from {self}'s Basic Pokémon card or Evolution card. ({self} doesn't have to pay for that attack's Energy cost.)":
        {"x": "geneticMemory"},
    # neo3-19 Kingdra/Twister 50
    "Flip 2 coins. For each heads, choose 1 Energy card attached to the Defending Pokémon, if any, and discard it. If both are tails, this attack does nothing (not even damage).":
        {"x": "twister"},
    # neo3-20 Lugia/Aerowing 40
    "You may flip a coin. If heads, this attack does 80 damage. If tails, this attack does nothing.":
        {"x": "mayGamble", "n": 80},
    # neo3-21 Raichu/Lightning Strike 40
    "You may discard all Lightning Energy cards attached to {self}. If you do, this attack does 80 damage.":
        {"x": "mayDiscardBoost", "type": "Lightning", "n": 80},
    # neo3-22 Raikou/Lightning Spark 30
    "If your opponent has any Benched Pokémon, flip a coin. If heads, choose 1 of them and this attack does 20 damage to it. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"benchSnipe": {"n": 20, "count": 1, "flip": True}},
    # neo3-24 Sneasel/Swipe 
    "Flip a coin. If heads, discard all Trainer cards attached to your opponent's Pokémon.":
        {"x": "coin", "heads": {"stripAllTools": True}},
    # neo3-24 Sneasel/Quick Attack 10+
    "Flip a coin. If heads, this attack does 10 damage plus 20 more damage.":
        {"flipBonus": 20},
    # neo3-25 Starmie/Core Stream 
    "Choose an Energy type other than Colorless. This attack does 20 damage to each of your opponent's Pokémon with any Energy cards of that type attached to it. Don't apply Weakness and Resistance.":
        {"x": "typeStream", "n": 20},
    # neo3-27 Suicune/Crystal Wave 30+
    "Flip a coin. If heads, this attack does 30 damage plus 10 more damage. If tails, this attack does 30 damage and, if your opponent has any Benched Pokémon, he or she chooses 1 of them and switches it with the Defending Pokémon. (Do the damage before switching the Pokémon.)":
        {"x": "coin", "heads": {"plus": 10}, "tails": {"whirlwind": True}},
    # neo3-28 Flaaffy/Tail Shock 30
    "Flip a coin. If heads, this attack does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "coin", "heads": {"oppBench": 10}},
    # neo3-29 Golbat/Poison Bite 10
    "If this attack damages the Defending Pokémon, the Defending Pokémon is now Poisoned and you remove a number of damage counters from {self} equal to half that damage (rounded up to the nearest 10). If {self} has fewer damage counters than that, remove all of them. Either way, the Defending Pokémon is now Poisoned.":
        {"status": "poisoned", "drainHalf": True},
    # neo3-30 Graveler/Rock Tumble 50
    "Don't apply Resistance.":
        {"noRes": True},
    # neo3-31 Jynx/Strange Dance 20+
    "Flip a coin. If heads, this attack does 20 damage plus 20 more damage and the Defending Pokémon is now Confused. If tails, this attack does 20 damage.":
        {"flipBonus": 20, "headsStatus": "confused"},
    # neo3-33 Magcargo/Lava Flow 40+
    "You may discard any number of Fire Energy cards attached to {self} when you use this attack. If you do, this attack does 40 damage plus 20 more damage for each Fire Energy card you discarded in this way.":
        {"x": "fireDump", "n": 20},
    # neo3-34 Octillery/Octazooka 40
    "Flip a coin. If heads, whenever the Defending Pokémon attacks, your opponent flips a coin. If tails, that attack does nothing. (Benching or evolving that Pokémon ends this effect.)":
        {"x": "coin", "heads": {"sandLong": True}},
    # neo3-36 Piloswine/Nap 
    "Remove 3 damage counters from {self}. If it has fewer damage counters than that, remove all of them.":
        {"heal": 30},
    # neo3-36 Piloswine/High-Speed Charge 80
    "{self} does 30 damage to itself. {self} can't use this attack during your next turn.":
        {"selfDamage": 30, "cooldown": True},
    # neo3-37 Seaking/Rising Lunge 10+; neo3-42 Chinchou/Positive Ion 10+
    "Flip a coin. If heads, this attack does 10 damage plus 10 more damage. If tails, this attack does 10 damage.":
        {"flipBonus": 10},
    # neo3-37 Seaking/Horn Swipe 20+
    "Flip 2 coins. If both are heads, this attack does 20 damage plus 40 more damage. If 1 or both of them are tails, this attack does 20 damage.":
        {"bothHeadsBonus": 40},
    # neo3-38 Stantler/Terrorize 
    "If the Defending Pokémon is a Basic Pokémon, choose 1 of its attacks. That Pokémon can't use that attack during your opponent's next turn.":
        {"x": "amnesiaBasic"},
    # neo3-38 Stantler/Overhead Toss 30
    "If you have any Benched Pokémon, flip a coin. If tails, this attack does 10 damage to 1 of them. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "ownBenchCoin", "n": 10},
    # neo3-41 Aipom/Grab 
    "Choose a Trainer card attached to 1 of your opponent's Pokémon. Your opponent shuffles that card into his or her deck.":
        {"x": "toolToDeck"},
    # neo3-43 Farfetch'd/Leek Jab 40
    "This attack can't be used during your next turn. (Benching {self} ends this effect.)":
        {"cooldown": True},
    # neo3-46 Murkrow/Call for Family 
    "Search your deck for a Basic Pokémon card named {self} and put it onto your Bench. Shuffle your deck afterward. (You can't use this attack if your Bench is full.)":
        {"callFamily": {"names": ["{self}"]}},
    # neo3-46 Murkrow/Flock Attack 10+
    "Flip a number of coins equal to the number of {self}s on your Bench. This attack does 10 damage plus 10 more damage for each heads.":
        {"x": "nflips", "count": "namedBench", "each": 10},
    # neo3-49 Qwilfish/Needle Storm 20×
    "Flip a coin until you get tails. This attack does 20 damage times the number of heads you get.":
        {"flipUntilTails": True},
    # neo3-50 Remoraid/Sharpshooting ; si1-16 Lickitung/Tongue Stretch 
    "Flip a coin. If heads, choose 1 of your opponent's Pokémon. This attack does 20 damage to that Pokémon. Don't apply Weakness and Resistance.":
        {"snipeAny": {"n": 20, "flip": True}},
    # neo3-54 Smoochum/Psykiss 
    "Flip a coin. If heads, choose a Special Energy card attached to 1 of your opponent's Pokémon. Your opponent shuffles that card into his or her deck.":
        {"x": "coin", "heads": {"specialToDeck": True}},
    # neo3-55 Snubbull/Raging Headbutt 10+
    "Flip a coin. If heads, this attack does 10 damage plus 10 damage times the number of damage counters on {self}. If tails, this attack does 10 damage.":
        {"x": "coin", "heads": {"plusSelfCounters": 10}},
    # neo3-65 Shining Gyarados/Outrage 30+
    "Flip a coin. If heads, this attack does 30 damage plus 10 more damage for each damage counter on {self}. If tails, this attack does nothing.":
        {"x": "coin", "heads": {"plusSelfCounters": 10}, "tails": {"nodamage": True}},
    # neo3-65 Shining Gyarados/Devastate 50
    "Discard 2 Fire Energy cards attached to {self} or this attack does nothing. This attack does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.) Then, flip a coin. If heads, choose 1 Energy card attached to each of your opponent's Pokémon that has any Energy cards attached to it and discard those Energy cards.":
        {"x": "discardOrFail", "type": "Fire", "n": 2, "oppBenchAll": 10, "flipThen": {"dropEach": True}},
    # neo3-66 Shining Magikarp/Gold Scale 
    "Your opponent may draw 2 cards. Either way, you may draw 2 cards.":
        {"x": "bothDraw", "n": 2},
    # neo3-66 Shining Magikarp/Dragon Bond 
    "Search your deck for a card named Gyarados, Dark Gyarados, or Shining Gyarados. Show it to your opponent and put it into your hand. Shuffle your deck afterward.":
        {"x": "searchOne", "names": ["Gyarados", "Dark Gyarados", "Shining Gyarados"]},
    # neo4-1 Dark Ampharos/Shock Bolt 50
    "Discard all Lightning Energy cards attached to {self} or this attack does nothing.":
        {"x": "discardOrFail", "type": "Lightning", "all": True},
    # neo4-2 Dark Crobat/Dark Drain 
    "Flip a coin for each of your opponent's Pokémon. For each heads, this attack does 10 damage to that Pokémon. Don't apply Weakness and Resistance. Remove a number of damage counters from {self} equal to the damage dealt. If {self} has fewer damage counters than that, remove all of them.":
        {"x": "drainFlips", "n": 10},
    # neo4-3 Dark Donphan/Tusk Toss 
    "If your opponent has any Benched Pokémon, flip a coin. If heads, return the Defending Pokémon and all cards attached to it to your opponent's hand. If tails, your opponent chooses 1 of his or her Benched Pokémon and switches it with the Defending Pokémon.":
        {"x": "tuskToss"},
    # neo4-4 Dark Espeon/Psysplash 
    "Does 10 damage to each of your opponent's Pokémon for each Energy card attached to that Pokémon. Don't apply Weakness and Resistance.":
        {"x": "perEnergyAll"},
    # neo4-5 Dark Feraligatr/Crushing Blow 50
    "If the Defending Pokémon has any Energy cards attached to it, flip a coin. If heads, choose 1 of those cards and discard it.":
        {"flipRemoveEnergy": True},
    # neo4-6 Dark Gengar/Pull In 30
    "If your opponent has any Benched Pokémon, you may choose 1 of them and switch it with the Defending Pokémon (before doing damage or other effects of this attack). Either way, the Defending Pokémon is now Asleep.":
        {"x": "gustFirst", "status": "asleep"},
    # neo4-7 Dark Houndoom/Eerie Howl 
    "If your opponent's Bench isn't full, look at his or her hand. If your opponent has any Baby Pokémon or Basic Pokémon there, choose 1 of them and put it on his or her Bench. Then, switch it with the Defending Pokémon.":
        {"x": "eerieHowl"},
    # neo4-7 Dark Houndoom/Dark Fire 30+
    "If there are any Darkness Energy cards attached to {self}, discard 1 of them and this attack does 30 damage plus 20 more damage (plus 10 more damage for the Darkness Energy you discarded). If there aren't any, this attack does 30 damage.":
        {"x": "darkFire"},
    # neo4-8 Dark Porygon2/Curve Attack 20
    "Flip a coin. If heads, prevent all damage done by attacks to {self} during your opponent's next turn. (Any other effects of attacks still happen.)":
        {"flipShield": "damage"},
    # neo4-9 Dark Scizor/Threaten 
    "Flip a coin. If heads, look at your opponent's hand. If he or she has any Trainer cards there, choose 1 of them. Your opponent shuffles that card into his or her deck.":
        {"x": "coin", "heads": {"handTrainerToDeck": True}},
    # neo4-10 Dark Typhlosion/Rushing Flames 40×
    "You may discard any number of Fire Energy cards attached to your Pokémon. Flip a coin for each Fire Energy card discarded in this way. This attack does 40 damage times the number of heads.":
        {"x": "fireDump", "all": True, "mode": "flips", "n": 40},
    # neo4-11 Dark Tyranitar/Mountain Smasher 20×
    "Flip a number of coins equal to the number of Fighting Energy cards attached to {self}. This attack does 20 damage times the number of heads. Then, for each heads, discard the top card from your opponent's deck.":
        {"x": "nflips", "count": "type", "type": "Fighting", "mode": "times", "millHeads": True},
    # neo4-11 Dark Tyranitar/Fling Away 50
    "If your opponent has any Benched Pokémon, this attack does 30 damage instead of 50 and choose 1 of those Benched Pokémon. This attack does 30 damage to that Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "flingAway", "n": 30},
    # neo4-12 Light Arcanine/Gentle Flames 50
    "If the Defending Pokémon is a Baby Pokémon, this attack does 10 damage instead of 50. If the Defending Pokémon is a Basic Pokémon, this attack does 30 damage instead of 50.":
        {"x": "gentle", "baby": 10, "basic": 30},
    # neo4-13 Light Azumarill/Bubble Jump 30
    "If you have any Benched Pokémon, flip a coin. If heads, take 2 Energy cards attached to {self} and attach them to 1 of your Benched Pokémon. Then return {self} and all cards attached to it to your hand.":
        {"x": "bubbleJump"},
    # neo4-14 Light Dragonite/Light Wave 40
    "Prevent all effects of attacks, other than damage, done to {self} during your opponent's next turn.":
        {"x": "statusGuard"},
    # neo4-15 Light Togetic/Sweet Kiss 30
    "Your opponent may draw a card.":
        {"x": "oppMayDraw", "n": 1},
    # neo4-17 Dark Ariados/Entangle 
    "If your opponent has any Benched Pokémon, choose 1 of them and switch it with the Defending Pokémon, then flip a coin. If heads, the new Defending Pokémon is now Paralyzed.":
        {"x": "gustThenFlip", "s": "paralyzed"},
    # neo4-17 Dark Ariados/Poison Bind 30
    "The Defending Pokémon is now Poisoned. Flip a coin. If heads, the Defending Pokémon can't retreat until the end of your opponent's next turn and if the effect of an attack, Pokémon Power, or Trainer card would change that player's Active Pokémon, that part of the effect does nothing.":
        {"status": "poisoned", "x": "coin", "heads": {"lockIn": 1}},
    # neo4-18 Dark Magcargo/Ball of Flame 20
    "You may discard a Fire Energy card attached to {self} when you use this attack. If you do and if your opponent has any Benched Pokémon, choose 1 of them and this attack does 20 damage to it. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "fireSnipe", "n": 20},
    # neo4-19 Dark Omastar/Prehistoric Water 
    "If your opponent has any evolved Pokémon in play, choose 1 of them and flip a coin. If heads, your opponent takes the highest Stage Evolution card on that Pokémon and shuffles it into his or her deck.":
        {"x": "devolveFlip"},
    # neo4-19 Dark Omastar/Dark Tentacle 30
    "During your opponent's next turn, the Defending Pokémon can't evolve except from effects of attacks or Pokémon Powers. (Benching that Pokémon ends this effect.)":
        {"x": "noEvolve"},
    # neo4-20 Dark Slowking/Mind Shock 30
    "Don't apply Weakness or Resistance for this attack.":
        {"noWROnly": True},
    # neo4-21 Dark Ursaring/Provoke 
    "Look at your opponent's hand. If he or she has any Baby Pokémon and/or Basic Pokémon there, you may put any number of them onto your opponent's Bench (as long as there's room). Then, your opponent looks at your hand. If you have any Baby Pokémon and/or Basic Pokémon there, your opponent may put any number of them onto your Bench (as long as there's room).":
        {"x": "provoke"},
    # neo4-21 Dark Ursaring/Battle Frenzy 
    "For each Pokémon in play (yours and your opponent's), flip a coin. For each heads, this attack does 20 damage to that Pokémon. Don't apply Weakness and Resistance for this attack.":
        {"x": "frenzyAll", "n": 20},
    # neo4-22 Light Dragonair/Healing Light 
    "Remove 1 damage counter from each of your Pokémon that has any damage counters on it.":
        {"x": "healOwnAll", "n": 10},
    # neo4-23 Light Lanturn/Searchlight 
    "Flip a coin. If heads, each player may choose a card from his or her discard pile and put it into his or her hand.":
        {"x": "coin", "heads": {"bothRecover": True}},
    # neo4-24 Light Ledian/Flash Touch 
    "If you have any Benched Pokémon, switch 1 of them with {self}. As long as that Pokémon is your Active Pokémon, it can't become Asleep, Confused, Paralyzed, or Poisoned. (All other effects of attacks, Pokémon Powers, and Trainer cards still happen.)":
        {"x": "switchGuard", "req": "ownBench"},
    # neo4-25 Light Machamp/Beatdown 50
    "If the Defending Pokémon has Dark in its name or is a Darkness Pokémon, flip a coin. If heads, this attack does 100 damage instead of 50.":
        {"x": "darkBane", "n": 100},
    # neo4-26 Light Piloswine/Knock Over 30
    "If there is a Stadium card in play, you may discard it.":
        {"x": "discardStadium", "may": True},
    # neo4-31 Chansey/Egg Toss 80
    "Flip 2 coins. If either of them is tails, this attack does nothing.":
        {"flipAll": 2},
    # neo4-32 Dark Croconaw/Clamping Jaw 20
    "The Defending Pokémon can't retreat during your opponent's next turn. If the Defending Pokémon tries to attack during your opponent's next turn, your opponent flips a coin. If tails, that attack does nothing. (Benching either Pokémon ends this effect.)":
        {"noRetreat": True, "sandAttack": True},
    # neo4-33 Dark Exeggutor/MAX Burst 20×
    "Flip a number of coins equal to the number of Energy cards attached to your opponent's Pokémon. This attack does 20 damage times the number of heads.":
        {"x": "nflips", "count": "oppEnergyAll", "mode": "times"},
    # neo4-34 Dark Flaaffy/Stun Wave 30
    "If the Defending Pokémon has a Pokémon Power, that power stops working until the end of your next turn.":
        {"x": "stunWave"},
    # neo4-35 Dark Forretress/Armor Up 
    "Until the end of your next turn, if {self} would be Knocked Out by damage from an attack, flip a coin. If heads, {self} is not Knocked Out and its remaining HP become 10 instead.":
        {"x": "endure", "turns": 2},
    # neo4-36 Dark Haunter/Call Back 
    "Put a Baby Pokémon or Basic Pokémon card from your opponent's discard pile onto his or her Bench. Put 1 damage counter on that Pokémon. (You can't use this attack if your Bench is full.)":
        {"x": "callBack"},
    # neo4-36 Dark Haunter/Surround 20
    "Flip a coin. If heads, the Defending Pokémon is now Asleep. If tails, the Defending Pokémon can't retreat during your opponent's next turn.":
        {"x": "coin", "heads": {"status": "asleep"}, "tails": {"lockIn": 1}},
    # neo4-37 Dark Omanyte/Water Cannon 
    "Choose 1 of your opponent's Pokémon. This attack does 10 damage for each Water Energy card attached to {self}. Don't apply Weakness and Resistance. You can't do more than 30 damage in this way.":
        {"x": "waterCannon", "cap": 30},
    # neo4-38 Dark Pupitar/Rock Tackle 40
    "{self} does 10 damage to itself. {self} can't use this attack during your next turn.":
        {"selfDamage": 10, "cooldown": True},
    # neo4-38 Dark Pupitar/Explosive Evolution 
    "Flip a coin. If heads, this attack does 10 damage to each of your opponent's Pokémon. Don't apply Weakness and Resistance. Then, search your deck for an Evolution card named Dark Tyranitar and put it on {self}. (This counts as evolving {self}.) Shuffle your deck afterward.":
        {"x": "explosiveEvo", "names": ["Dark Tyranitar"]},
    # neo4-39 Dark Quilava/Incinerate 
    "Show the top card of your opponent's deck to all players. If it's a Trainer card, discard it.":
        {"x": "incinerate"},
    # neo4-40 Dark Wigglytuff/Dark Song 
    "Flip a coin. If heads, the Defending Pokémon is now Asleep. If tails, the Defending Pokémon is now Confused.":
        {"flipStatusEither": ["asleep", "confused"]},
    # neo4-40 Dark Wigglytuff/Slap Awake 20+
    "If the Defending Pokémon is Asleep or Confused, this attack does 20 damage plus 20 more damage. Then, the Defending Pokémon is no longer Asleep or Confused.":
        {"x": "slapAwake", "n": 20},
    # neo4-41 Heracross/Charging Horn 30+
    "Flip a coin. If heads, this attack does 30 damage plus 30 more damage. If tails, this attack does 30 damage.":
        {"flipBonus": 30},
    # neo4-45 Light Dewgong/Ice Pillar 40
    "Until the end of your opponent's next turn, as long as {self} is your Active Pokémon, prevent all damage done by attacks to your Benched Pokémon. (Any other effects of attacks still happen.)":
        {"x": "benchShield"},
    # neo4-46 Light Flareon/Warm Up 
    "If you have any benched Pokémon, search your deck for a Fire Energy card and attach it to 1 of them. Then shuffle your deck.":
        {"x": "attachDeckBench", "type": "Fire"},
    # neo4-46 Light Flareon/Burning Flame 30+
    "Flip 2 coins. For each heads, discard a Fire Energy card attached to {self} or this attack does nothing. This attack does 30 damage plus 20 damage for each heads.":
        {"x": "burnFlips"},
    # neo4-47 Light Golduck/Flipper Stroke 
    "Your opponent looks at the top 3 cards of his or her deck. If any of them are basic Energy cards, he or she may show any number of them to you and put them into his or her hand. You do the same. Either way, each player shuffles his or her deck.":
        {"x": "flipperStroke"},
    # neo4-47 Light Golduck/Core Blast 30+
    "This attack does 30 damage plus 20 more damage for each Special Energy card attached to the Defending Pokémon.":
        {"x": "plusDefSpecial", "n": 20},
    # neo4-48 Light Jolteon/Pulse Guard 
    "During your opponent's next turn, whenever 30 or more damage is done to {self} (after applying Weakness and Resistance), prevent that damage. (Any other effects of attacks still happen.)":
        {"x": "guard", "lo": 30},
    # neo4-48 Light Jolteon/Thunder Needle 20×
    "Flip 3 coins. This attack does 20 damage times the number of heads. If you get 2 or more heads, the Defending Pokémon is now Paralyzed.":
        {"flipMulti": 3, "x": "multiStatus", "s": "paralyzed"},
    # neo4-49 Light Machoke/Return Home 
    "If you have any Benched Pokémon, shuffle 1 of them and all cards attached to it into your deck.":
        {"x": "benchHome", "req": "ownBench"},
    # neo4-49 Light Machoke/Gentle Kick 40
    "If the Defending Pokémon has no damage counters on it, this attack does 40 damage. If it has any, this attack does 20 damage.":
        {"x": "untouched", "n": 40, "n2": 20},
    # neo4-50 Light Ninetales/Guiding Flame 
    "Put a Baby Pokémon or a Basic Pokémon card from your discard pile onto your Bench. (You can't use this attack if your Bench is full.)":
        {"x": "reviveOwn", "req": "benchRoom"},
    # neo4-50 Light Ninetales/Fire Blast 50
    "Discard a Fire Energy card attached to {self} in order to use this attack.":
        {"discard": {"type": "Fire", "n": 1}},
    # neo4-51 Light Slowbro/Fish Out 
    "Your opponent may choose up to 3 Baby Pokémon, Basic Pokémon, and/or Evolution cards from his or her discard pile and shuffle them into his or her deck. Either way, you may do the same.":
        {"x": "fishOut"},
    # neo4-51 Light Slowbro/Splash About 20+
    "If there are more Energy attached to the Defending Pokémon than to {self}, this attack does 20 damage plus 20 more damage. If not, this attack does 20 damage.":
        {"x": "moreEnergyBonus", "n": 20},
    # neo4-52 Light Vaporeon/Wash Away 
    "If you have any Benched Pokémon, flip a coin. If heads, remove all damage counters from 1 of your Benched Pokémon and discard all Energy cards attached to it.":
        {"x": "washAway"},
    # neo4-52 Light Vaporeon/Hypnoshower 30
    "The Defending Pokémon is now Asleep. Remove 1 damage counter from each Benched Pokémon (yours and your opponent's) with any damage counters on it.":
        {"status": "asleep", "x": "healBenches"},
    # neo4-53 Light Venomoth/Mysterious Wing 
    "Your opponent may choose a Baby Pokémon, Basic Pokémon, or Evolution card from his or her discard pile and put it into his or her hand. Either way, you may do the same.":
        {"x": "bothPokeBack"},
    # neo4-53 Light Venomoth/Synchronize 40
    "If {self} and the Defending Pokémon have a different number of Energy cards attached to them, this attack does nothing.":
        {"x": "sync"},
    # neo4-54 Light Wigglytuff/Evolution Song 
    "Your opponent may choose 1 of his or her Pokémon and search his or her deck for a card that evolves from that Pokémon. Your opponent attaches that card to that Pokémon. This counts as evolving that Pokémon. Either way, you may do the same, and then each player who searched shuffles his or her deck.":
        {"x": "evoSong"},
    # neo4-56 Togepi/Charm 
    "If the Defending Pokémon attacks during your opponent's next turn, any damage it does is reduced by 10 (before applying Weakness and Resistance).":
        {"x": "weaken", "n": 10},
    # neo4-62 Dark Octillery/Ink Blast 20+
    "This attack does 20 damage plus 10 more damage for each Energy attached to {self} but not used to pay for this attack's Energy cost. You can't add more than 20 damage in this way.":
        {"x": "extraAny", "cap": 20, "per": 10},
    # neo4-62 Dark Octillery/Tentacle Wrap 20
    "Flip a coin. If heads, the Defending Pokémon is now Paralyzed. If tails, during your opponent's next turn, your opponent pays Colorless more to retreat the Defending Pokémon.":
        {"x": "coin", "heads": {"status": "paralyzed"}, "tails": {"retreatUp": 1}},
    # neo4-63 Dratini/Shed ; basep-7 Jigglypuff/First Aid 
    "Remove 1 damage counter from {self}.":
        {"heal": 10},
    # neo4-69 Hitmonchan/Dodge 
    "If {self} would be damaged by an attack during your opponent's next turn, flip a coin. If heads, prevent that attack's damage done to {self}. (Any other effects of attacks still happen.)":
        {"x": "dodge"},
    # neo4-70 Larvitar/Leer 
    "Flip a coin. If heads, the Defending Pokémon can't attack during your opponent's next turn. (Benching or evolving either Pokémon ends this effect.)":
        {"x": "coin", "heads": {"cantAttack": 1}},
    # neo4-72 Light Sunflora/Reflected Sunlight 
    "Attach up to 2 Grass Energy cards from your hand to 1 of your Grass Pokémon.":
        {"x": "attachHandType", "type": "Grass", "n": 2},
    # neo4-74 Mantine/Giant Wave 40
    "{self} can't attack during your next turn.":
        {"x": "restNext"},
    # neo4-79 Psyduck/Migraine 20
    "Flip a coin. If heads, the Defending Pokémon is now Confused. If tails, {self} is now Confused.":
        {"x": "coin", "heads": {"status": "confused"}, "tails": {"selfStatus": "confused"}},
    # neo4-83 Sunkern/Sunbathe 
    "Flip a coin. If heads, remove all damage counters from {self}. Search your deck for a card that evolves from {self} and attach that card to {self}. This counts as evolving {self}. Shuffle your deck afterward.":
        {"x": "growFlip"},
    # neo4-106 Shining Celebi/Healing Water 
    "Remove a number of damage counters from 1 of your Benched Pokémon equal to the number of Water Energy cards attached to {self}. If the Pokémon has fewer damage counters than that, remove all of them.":
        {"x": "healBenchByType", "type": "Water"},
    # neo4-106 Shining Celebi/Miracle Leaf 10
    "Flip a number of coins equal to the number of Energy attached to the Defending Pokémon. If you get 1 or more heads, the Defending Pokémon is now Asleep, Confused, or Poisoned (your choice).":
        {"x": "miracleLeaf"},
    # neo4-107 Shining Charizard/White-hot Flame 100
    "Discard 1 Fire Energy card and 1 Lightning Energy card attached to {self} or this attack does nothing. Flip a coin. If tails, {self} does 30 damage to itself.":
        {"x": "discardOrFail", "types": ["Fire", "Lightning"], "flipSelfDamage": 30},
    # neo4-108 Shining Kabutops/Lightning Cut 30+
    "Flip a coin. If heads, this attack does 30 damage plus 10 more damage and does 10 damage to each of your opponent's Benched Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.) If tails, this attack does 30 damage and {self} does 10 damage to itself.":
        {"x": "coin", "heads": {"plus": 10, "oppBench": 10}, "tails": {"self": 10}},
    # neo4-108 Shining Kabutops/Water Slash 50+
    "Does 50 damage plus 10 more damage for each Water Energy attached to {self} but not used to pay for this attack's Energy cost. Don't apply Resistance.":
        {"extraWater": 1000, "noRes": True},
    # neo4-109 Shining Mewtwo/Reflect Shield 
    "If an attack does damage to {self} during your opponent's next turn (even if {self} is Knocked Out), flip a coin. If heads, prevent all damage done to {self} from that attack (any other effects of attacks still happen) and do 20 damage to the attacking Pokémon.":
        {"x": "reflectShield", "n": 20},
    # neo4-109 Shining Mewtwo/Psyburst 40+
    "Discard a Fire Energy card attached to {self} or this attack does nothing. This attack does 40 damage plus 10 damage for each Energy attached to the Defending Pokémon.":
        {"x": "discardOrFail", "type": "Fire", "n": 1, "plusDefEnergy": 10},
    # neo4-110 Shining Noctowl/Flashing Eyes 30
    "Flip 3 coins. If exactly 1 is heads, the Defending Pokémon is now Asleep. If exactly 2 are heads, the Defending Pokémon is now Confused. If all 3 are heads, the Defending Pokémon is now Paralyzed.":
        {"x": "flip3Status"},
    # neo4-111 Shining Raichu/Thundersquall 40
    "If your opponent has any Benched Pokémon, choose 1 of them and this attack does 10 damage to that Pokémon for each Water Energy attached to {self}. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "benchPerType", "type": "Water", "n": 10},
    # neo4-112 Shining Steelix/Crushing Earth 80
    "Flip a coin. If heads, this attack does 10 damage to each Benched Pokémon (yours and your opponent's). (Don't apply Weakness and Resistance for Benched Pokémon.) If tails, this attack does nothing. Either way, {self} can't attack during your next turn.":
        {"x": "coin", "heads": {"benchAll": 10}, "tails": {"nodamage": True}, "rest": True},
    # neo4-113 Shining Tyranitar/Mountain Crush 30
    "Flip a coin until you get tails. For each heads, your opponent discards the top card from his or her deck.":
        {"x": "millUntilTails"},
    # neo4-113 Shining Tyranitar/Destructive Fire 50
    "Flip a coin for each Fire Energy card attached to {self}. For each heads, discard a Fire Energy card attached to {self} or this attack does nothing. Then, for each heads, choose an Energy card attached to the Defending Pokémon and discard it. If it has fewer Energy cards than that, remove all of them.":
        {"x": "destructiveFire"},
    # si1-1 Mew/Rainbow Wave 
    "Choose a type of Energy other than Colorless attached to {self}. This attack does 20 damage to each of your opponent's Pokémon of that type (including Benched Pokémon). Don't apply Weakness and Resistance.":
        {"x": "rainbowWave", "n": 20},
    # si1-5 Ivysaur/Strange Scent 
    "Each player flips a coin. Each player who gets heads chooses a total of 3 damage counters from among his or her Pokémon and removes them. (If the player's Pokémon have fewer total damage counters than that, he or she removes all of them.)":
        {"x": "strangeScent"},
    # si1-8 Jigglypuff/Tempting Eyes 
    "Choose 1 of your opponent's Benched Pokémon and switch it with the Defending Pokémon.":
        {"gustAfter": {}},
    # si1-9 Butterfree/Rainbow Powder 20
    "Flip a coin. If heads, the Defending Pokémon is now Paralyzed. If tails, the Defending Pokémon is now Poisoned.":
        {"flipStatusEither": ["paralyzed", "poisoned"]},
    # si1-10 Tentacruel/Tentacle Grip 
    "Flip a number of coins equal to the number of Water Energy attached to {self}. For each heads, draw 2 cards.":
        {"x": "flipsDraw", "type": "Water", "n": 2},
    # si1-11 Marill/Squirt 
    "Choose 1 of your opponent's Pokémon. This attack does 10 damage to that Pokémon. Don't apply Weakness and Resistance.":
        {"snipeAny": {"n": 10}},
    # si1-12 Lapras/Gentle Song 
    "If {self} has any damage counters on it, remove 2 of them from it (1 if it only has 1). If the Defending Pokémon has any damage counters on it, remove 2 of them from it (1 if it only has 1). The Defending Pokémon is now Asleep.":
        {"heal": 20, "status": "asleep", "x": "healDef", "n": 20},
    # si1-13 Exeggutor/Sharpshooter 
    "Choose 1 of your opponent's Pokémon. Flip a number of coins equal to the number of Grass Energy attached to {self}. This attack does 10 damage times the number of heads to that Pokémon. Don't apply Weakness and Resistance.":
        {"x": "snipePerFlips", "type": "Grass", "n": 10},
    # si1-14 Slowking/Revelation 
    "Flip a coin. If heads, search your deck for a Trainer card, show it to your opponent, and put it into your hand. Shuffle your deck afterward.":
        {"x": "coin", "heads": {"searchTrainer": True}},
    # si1-16 Lickitung/Lick Wounds 
    "Flip a coin. If heads, choose 1 Pokémon (yours or your opponent's) with damage counters on it and remove 2 damage counters from it (1 if it only has 1).":
        {"x": "coin", "heads": {"healAny": 20}},
    # si1-17 Vileplume/Paradise Pollen 
    "Flip a coin. If heads, remove 2 damage counters from {self} (1 if it only has 1). Then, if you have any Benched Pokémon with damage counters on them, choose 1 of them and remove 2 damage counters from it (1 if it only has 1).":
        {"x": "coin", "heads": {"heal": 20, "healBench": 20}},
    # si1-17 Vileplume/Horrid Pollen 30
    "Flip a coin. If heads, the Defending Pokémon is now Paralyzed. If tails, the Defending Pokémon is now Confused.":
        {"flipStatusEither": ["paralyzed", "confused"]},
    # basep-2 Electabuzz/Light Screen 
    "Whenever an attack does damage to {self} (after applying Weakness and Resistance) during your opponent's next turn, that attack only does half the damage to {self} (rounded down to the nearest 10). (Any other effects of attacks still happen.)":
        {"x": "halve"},
    # basep-3 Mewtwo/Energy Absorption ; basep-14 Mewtwo/Energy Absorption 
    "Choose up to 2 Energy cards from your discard pile and attach them to {self}.":
        {"x": "attachDiscardN", "n": 2},
    # basep-4 Pikachu/Recharge 
    "Search your deck for a Lightning Energy card and attach it to {self}. Shuffle your deck afterward.":
        {"searchAttach": "Lightning"},
    # basep-6 Arcanine/Flames of Rage 40+
    "Discard 2 Fire Energy cards attached to {self} in order to use this attack. This attack does 40 damage plus 10 more damage for each damage counter on {self}.":
        {"discard": {"type": "Fire", "n": 2}, "plusSelfCounters": 10},
    # basep-8 Mew/Psywave 10×; basep-9 Mew/Psywave 10×
    "Does 10 damage times the number of Energy cards attached to the Defending Pokémon.":
        {"x": "timesDefEnergy"},
    # basep-8 Mew/Devolution Beam ; basep-9 Mew/Devolution Beam 
    "Choose an evolved Pokémon (your own or your opponent's). Return the highest Stage Evolution card on that Pokémon to its player's hand. That Pokémon is no longer Asleep, Confused, Paralyzed, or Poisoned, or anything else that might be the result of an attack (just as if you had evolved it).":
        {"x": "devolveBeam"},
    # basep-10 Meowth/Cat Punch 
    "Flip a coin. If heads, this attack does 20 damage. If tails and if your opponent has any Benched Pokémon, he or she chooses 1 of them and this attack does 20 damage to it. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"x": "catPunch"},
    # basep-12 Mewtwo/Energy Control 
    "Flip a coin. If heads, choose a basic Energy card attached to 1 of your opponent's Pokémon and attach it to another of your opponent's Pokémon of your choice.":
        {"x": "coin", "heads": {"moveOppEnergy": True}},
    # basep-15 Cool Porygon/Texture Magic 
    "You may change {self}'s Resistance to a type of your choice other than Colorless. If the Defending Pokémon has a Weakness, you may change it to a type of your choice other than Colorless. (Benching either Pokémon ends the effect on that Pokémon.)":
        {"x": "textureMagic"},
    # basep-17 Dark Persian/Tempt 
    "If your opponent has any Benched Pokémon, flip a coin. If heads, choose 1 of your opponent's Benched Pokémon and switch it with the Defending Pokémon.":
        {"gustAfter": {"flip": True}},
    # basep-17 Dark Persian/Poison Claws 10
    "Flip a coin. if heads, the Defending Pokémon is now Poisoned.":
        {"flipStatus": "poisoned"},
    # basep-18 Team Rocket's Meowth/Miraculous Comeback 
    "Flip a number of coins equal to the number of Pokémon in play. This attack does 10 damage times the number of heads. Then {self} does 10 damage times the number of tails to itself.":
        {"x": "nflips", "count": "inPlay", "mode": "times", "selfTails": 10},
    # basep-21 Moltres/Hyper Flame 60
    "Flip a coin. If heads, discard 1 Fire Energy card attached to {self}. If tails, discard all Energy cards attached to {self}. If you can't discard Energy cards, this attack does nothing.":
        {"x": "hyperFlame"},
    # basep-23 Zapdos/Lightning Burn 30
    "Flip a coin. If heads, and if your opponent has any Benched Pokémon, choose 1 of them. This attack does 30 damage to that Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.) If tails, {self} does 30 damage to itself.":
        {"x": "coin", "heads": {"benchOne": 30}, "tails": {"self": 30}},
    # basep-24 _____'s Pikachu/Birthday Surprise 30+
    "If it's not your birthday, this attack does 30 damage. If it is your birthday, flip a coin. If heads, this attack does 30 damage plus 50 more damage; if tails, this attack does 30 damage.":
        {},
    # basep-26 Pikachu/Thunderbolt 40
    "Discard all Energy cards attached to {self}.":
        {"x": "discardAll"},
    # basep-29 Marill/Water Gun 20+
    "Does 20 damage plus 10 more damage for each Energy attached to {self} but not used to pay for this attack's Energy cost. You can't add more than 20 damage in this way.":
        {"x": "extraAny", "cap": 20, "per": 10},
    # basep-30 Togepi/Snivel 
    "If the Defending Pokémon attacks {self} during your opponent's next turn, any damage done to {self} is reduced by 20 (before applying Weakness and Resistance). (Benching either Pokémon ends this effect.)":
        {"x": "reduceBefore", "n": 20},
    # basep-30 Togepi/Mini-Metronome 
    "Flip a coin. If heads, choose 1 of the Defending Pokémon's attacks. Mini-Metronome copies that attack except for its Energy cost. (You must still do anything else in order to use that attack.) (No matter what type the Defending Pokémon is, {self}'s type is still Colorless.) {self} performs that attack.":
        {"x": "superMetronome"},
    # basep-31 Cleffa/Eek 
    "Draw 2 cards.":
        {"draw": 2},
    # basep-32 Smeargle/Paint 
    "Flip a coin. If heads, choose a type (other than Colorless) and put a Coloring counter on the Defending Pokémon. That Pokémon is now the type you chose. If it already had a Coloring counter, remove the old one. If tails, this attack does nothing.":
        {"x": "coin", "heads": {"paint": True}},
    # basep-33 Scizor/Metal Pincer 30+
    "Flip a coin until you get tails. This attack does 30 damage plus 10 more damage for each heads.":
        {"x": "untilTailsPlus", "n": 10},
    # basep-34 Entei/Protective Flame 50
    "During your opponent's next turn, prevent all effects of attacks, including damage, done to your Benched Pokémon.":
        {"x": "benchShield"},
    # basep-35 Pichu/Let's Play! 
    "Search your deck for a Baby Pokémon card and put it onto your Bench. Shuffle your deck afterward. (You can't use this attack if your Bench is full.)":
        {"x": "callBaby", "req": "benchRoom"},
    # basep-39 Misdreavus/Pain Split 
    "Put 1 damage counter on the Defending Pokémon for each damage counter on {self}.":
        {"x": "painSplit"},
    # basep-43 Machamp/Seething Anger 20+
    "Flip a number of coins equal to the number of damage counters on {self}. This attack does 20 damage plus 10 more damage for each heads.":
        {"x": "nflips", "count": "selfCounters", "each": 10},
    # basep-44 Magmar/Burning Fire 10+
    "When you use this attack, you may discard any number of Fire Energy cards attached to your Pokémon in play. This attack does 10 damage plus 10 more damage for each Fire Energy card you discarded in this way.":
        {"x": "fireDump", "all": True, "n": 10},
    # basep-45 Scyther/Slashing Strike 40
    "{self} can't use this attack during your next turn. (Benching or evolving {self} ends this effect.)":
        {"cooldown": True},
    # basep-46 Electabuzz/Lightning Rod 
    "Choose 1 of your opponent's Pokémon and put a Lightning Rod marker on it. (A Pokémon can have only 1 Lightning Rod marker on it at a time.)":
        {"x": "rod"},
    # basep-46 Electabuzz/Lightning Bolt 10
    "This attack does 20 damage to any Pokémon with a Lightning Rod marker on it. Apply Weakness and Resistance.":
        {"x": "rodBolt", "n": 20},
    # basep-49 Snorlax/Roll Over 30
    "{self} is now Asleep. Flip a coin. If heads, the Defending Pokémon is now Asleep.":
        {"selfStatus": "asleep", "flipStatus": "asleep"},
    # basep-51 Rapidash/Jump Over 
    "If your opponent has any Benched Pokémon, choose 1 of them. Flip a coin. If heads, this attack does 20 damage to that Pokémon. (Don't apply Weakness and Resistance for Benched Pokémon.)":
        {"benchSnipe": {"n": 20, "count": 1, "flip": True}},
    # basep-51 Rapidash/Super Singe 30
    "Flip a coin. If heads, the Defending Pokémon is now Burned.":
        {"flipStatus": "burned"},
    # basep-52 Ho-oh/Sacred Wing 60
    "Flip a coin. If tails, this attack's base damage is 20 instead of 60.":
        {"x": "coin", "tails": {"base": 20}},
    # basep-53 Suicune/Hypno Wave 30+
    "Flip a coin. If heads, this attack does 30 damage plus 20 more damage. If tails, this attack does 30 damage and the Defending Pokémon is now Asleep.":
        {"flipBonus": 20, "tailsStatus": "asleep"},
}


# Pokemon Powers (Phase 7c), keyed like effects_extra.POWERS; played by game/tcg/extra_powers_neo.py.
POWERS = {
    # neo1-4 Feraligatr/Berserk
    "When you play {self} from your hand, flip a coin. If heads, discard the top 5 cards from your opponent's deck. If tails, discard the top 5 cards from your deck.":
        {"kind": "berserk"},
    # neo1-5 Feraligatr/Downpour
    "As often as you like during your turn (before your attack), you may discard a Water Energy card from your hand. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "downpour"},
    # neo1-6 Heracross/Final Blow
    "If {self}'s remaining HP are 20 or less, you may make its Megahorn attack's base damage 120 instead of 60. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "finalBlow"},
    # neo1-10 Meganium/Herbal Scent
    "When you play {self} from your hand, you may flip a coin. If heads, remove all damage counters from all Grass Pokémon in play.":
        {"kind": "herbalScent"},
    # neo1-11 Meganium/Wild Growth
    "As long as {self} is in play each Grass Energy card attached to your Grass Pokémon instead provides GrassGrass. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "wildGrowth"},
    # neo1-14 Slowking/Mind Games
    "Whenever your opponent plays a Trainer card, you may flip a coin. If heads, that card does nothing. Put it on top of your opponent's deck. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "mindGames"},
    # neo1-17 Typhlosion/Fire Recharge
    "Once during your turn (before your attack), you may flip a coin. If heads, attach a Fire Energy card from your discard pile to 1 of your Fire Pokémon. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "fireRecharge"},
    # neo1-18 Typhlosion/Fire Boost
    "When you play {self} from your hand, you may flip a coin. If heads, search your deck for up to 4 Fire Energy cards and attach them to {self}. Shuffle your deck afterward.":
        {"kind": "fireBoost"},
    # neo1-22 Elekid/Playful Punch
    "Once during your turn (before your attack), you may flip a coin. If heads, do 20 damage to your opponent's Active Pokémon. (Apply Weakness and Resistance.) Either way, this ends your turn. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "playfulPunch"},
    # neo1-38 Lanturn/Hydroelectric Power
    "You may make Floodlight do 10 more damage for each Water Energy attached to {self}, but not used to pay for Floodlight's Energy cost. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "hydroPower"},
    # neo1-42 Noctowl/Glaring Gaze
    "Once during your turn (before your attack), you may flip a coin. If heads, look at your opponent's hand. If your opponent has any Trainer cards there, choose 1 of them. Your opponent shuffles that card into his or her deck. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "glaringGaze"},
    # neo2-2 Forretress/Spikes; neo2-21 Forretress/Spikes
    "During your opponent's turn, whenever 1 of your opponent's Benched Pokémon becomes his or her Active Pokémon, {self} does 10 damage to it. (Don't apply Weakness and Resistance.) This power stops working if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "spikes"},
    # neo2-8 Politoed/Frog Song; neo2-27 Politoed/Frog Song
    "Whenever {self}'s attack damages the Defending Pokémon (after applying Weakness and Resistance), if there are more than 3 Poliwags, Poliwhirls, Poliwraths, and/or {self}s in play (including your opponent's), that attack does 40 more damage (no matter how many heads you get). This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "frogSong"},
    # neo2-14 Unown [A]/[Anger]; neo2-33 Unown [A]/[Anger]
    "Whenever 1 of your Pokémon with Unown in its name uses its Hidden Power attack, that attack does 10 more damage for each damage counter on {self}. If you have more than 1 {self} in play, use only 1 [Anger] for each attack.":
        {"kind": "anger"},
    # neo2-38 Eevee/Energy Evolution
    "Whenever you attach an Energy card to {self}, flip a coin. If heads, search your deck for a card that evolves from {self} that is the same type as the Energy card you attached to {self}. Attach that card to {self}. This counts as evolving {self}. Shuffle your deck afterward. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "energyEvolution"},
    # neo2-40 Igglybuff/Gaze
    "Once during your turn (before your attack), choose 1 of your opponent's Benched Pokémon that has a Pokémon Power. That power stops working until the end of this turn. This effect ends if that Pokémon leaves the Bench.":
        {"kind": "gaze"},
    # neo2-47 Unown [D]/[Darkness]
    "Whenever a Darkness Pokémon damages 1 of your Pokémon, reduce that damage by 30 (after applying Weakness and Resistance). This power stops working if you have more than 1 {self} in play. (This power works even if {self} is Asleep, Confused, or Paralyzed.)":
        {"kind": "unownGuard"},
    # neo2-48 Unown [F]/[Find]
    "Once during your turn (before your attack), if you have {self}, Unown [I], Unown [N], and Unown [D] on your Bench, you may search your deck for a Trainer card. Show that card to your opponent, then put it into your hand. Shuffle your deck afterward.":
        {"kind": "unownCombo"},
    # neo2-49 Unown [M]/[Metal]
    "Whenever a Metal Pokémon damages 1 of your Pokémon, reduce that damage by 30 (after applying Weakness and Resistance). This power stops working if you have more than 1 {self} in play. (This power works even if {self} is Asleep, Confused, or Paralyzed.)":
        {"kind": "unownGuard"},
    # neo2-50 Unown [N]/[Normal]
    "Whenever a Colorless Pokémon damages 1 of your Pokémon, reduce that damage by 30 (after applying Weakness and Resistance). This power stops working if you have more than 1 {self} in play. (This power works even if {self} is Asleep, Confused, or Paralyzed.)":
        {"kind": "unownGuard"},
    # neo2-51 Unown [U]/[Undo]
    "Once during your turn (before your attack), if you have {self}, Unown [N], Unown [D], and Unown [O] on your Bench, you may return your Active Pokémon and all cards attached to it to your hand.":
        {"kind": "unownCombo"},
    # neo2-56 Kabuto/Revive Friends
    "Once during your turn (before your attack), you may flip a coin. If heads, search your deck for a card named {self} and put it on your Bench. Shuffle your deck afterward. Treat the new {self} as a Basic Pokémon. This power can't be used if {self} is Asleep, Confused, or Paralyzed (or if your Bench is full).":
        {"kind": "reviveFriends"},
    # neo2-60 Omanyte/Revive Fossil
    "Once during your turn (before your attack), you may flip a coin. If heads, search your deck for a card that evolves from Mysterious Fossil and put it onto your Bench. Shuffle your deck afterward. Treat that card as a Basic Pokémon. This power can't be used if {self} is Asleep, Confused, or Paralyzed (or if your Bench is full).":
        {"kind": "reviveFossil"},
    # neo2-67 Unown [E]/[Engage]
    "When you play {self} from your hand, your opponent may shuffle his or her hand into his or her deck and then draw 4 cards. Either way, you may shuffle your hand into your deck and draw 4 cards.":
        {"kind": "engage"},
    # neo2-68 Unown [I]/[Increase]
    "When you play {self} from your hand, you may search your deck for a card with Unown in its name and put it onto your Bench. Shuffle your deck afterward. You can't use this power if your Bench is full.":
        {"kind": "increase"},
    # neo2-69 Unown [O]/[Observe]
    "Once during your turn (before your attack), you may look at 5 cards from the top of your opponent's deck and put them back in the same order.":
        {"kind": "observe"},
    # neo3-2 Blissey/Softboiled
    "When you play {self} from your hand, you may flip a coin. If heads, remove 8 damage counters from {self}. If tails, remove 4 damage counters from {self}. Either way, if {self} has fewer damage counters than that, remove all of them.":
        {"kind": "softboiled"},
    # neo3-3 Celebi/Time Travel
    "If an opponent's attack would Knock Out {self}, flip a coin. If heads, {self} isn't Knocked Out and you shuffle it and all cards attached to it into your deck. This power doesn't work if {self} is already Asleep, Confused, or Paralyzed.":
        {"kind": "timeTravel"},
    # neo3-6 Entei/Howl
    "When you play {self} from your hand, you may discard the top 5 cards of your deck. (If you have fewer cards in your deck than that, discard all of them.) If any of those are Fire Energy cards, attach them to any of your Fire Pokémon of your choice. Using this power ends your turn.":
        {"kind": "howl"},
    # neo3-10 Magneton/Electromagnetic Power
    "As often as you like during your turn (before your attack), you may take 1 Energy card attached to 1 of your Magnemites, {self}s, or Dark {self}s and attach it to a different 1 of your Magnemites, {self}s, and Dark {self}s. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "electromagnetic"},
    # neo3-12 Porygon2/Energy Converter
    "Once during your turn (before your attack), you may choose 1 basic Energy card attached to 1 of your Pokémon and choose an Energy type. Treat that Energy card as that type until the end of your turn. This power can't be used if {self} is Asleep, Confused, or Paralyzed. If {self} becomes Asleep, Confused, or Paralyzed, the Energy card goes back to its original type.":
        {"kind": "energyConverter"},
    # neo3-13 Raikou/Lightning Burst
    "Whenever you attach a Lightning Energy card from your hand to {self}, if your opponent has any Benched Pokémon, he or she chooses 1 of them and switches it with the Defending Pokémon. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "lightningBurst"},
    # neo3-14 Suicune/Crystal Body
    "Prevent all effects of your opponent's attacks, other than damage, done to {self}. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "crystalBody"},
    # neo3-15 Aerodactyl/Prehistoric Memory
    "Whenever an Evolved Pokémon attacks (even if it's your opponent's), it can use any attack from its Basic Pokémon card or any Evolution card attached to it. It still has to pay for that attack's Energy cost. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "prehistoricMemory"},
    # neo3-17 Entei/Legendary Body; neo3-22 Raikou/Legendary Body; neo3-27 Suicune/Legendary Body
    "As long as {self} is your Active Pokémon, {self} and Energy cards attached to it aren't affected by effects from Trainer cards other than Stadium cards. As long as this Power is active, discard any Trainer cards attached to {self}. (This power works even if {self} is Asleep, Confused, or Paralyzed.)":
        {"kind": "legendaryBody"},
    # neo3-26 Sudowoodo/Mimic
    "As long as {self} is your Active Pokémon, it copies all of the Defending Pokémon's attacks, including their costs. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "mimicAll"},
    # neo3-32 Lanturn/Submerge
    "Once during your turn (before your attack), you may change {self}'s type to Water until the end of your turn. This power can't be used if {self} is Asleep, Confused, or Paralyzed. If {self} becomes Asleep, Confused, or Paralyzed after you have used this power, its type changes back to Lightning.":
        {"kind": "submerge"},
    # neo3-33 Magcargo/Magma Pool
    "If {self} is your Active Pokémon and moves to the Bench, remove 1 Fire Energy card attached to {self}, if any, and attach it to the new Active Pokémon. (You can't choose an Energy card that you used to pay the Retreat Cost.)":
        {"kind": "magmaPool"},
    # neo3-35 Parasect/Allergic Pollen
    "As long as {self} is in play, cards in any player's discard piles are not affected by attacks or Pokémon Powers. This power stops working if {self} becomes Asleep, Confused, or Paralyzed.":
        {"kind": "allergicPollen"},
    # neo3-39 Unown [B]/[Bear]
    "Once during your turn (before your attack), you may move 1 damage counter from 1 of your Pokémon with Unown in its name to {self}. This power can't be used if {self} has 10 HP left. This power can be used even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "bear"},
    # neo3-40 Unown [Y]/[Yield]
    "Once during your turn (before your attack), you may flip a coin. If heads, search your deck for a Psychic Energy card and attach it to 1 of your Pokémon with Unown in its name. Shuffle your deck afterward. This power can be used even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "yield"},
    # neo3-51 Shuckle/Hard Shell
    "Whenever an attack (including your own) does 40 or less damage to {self} (after applying Weakness and Resistance), reduce that damage to 10. (Any other effects of attacks still happen.) This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "hardShell"},
    # neo3-58 Unown [K]/[Keep]
    "Your opponent's attacks, Pokémon Powers, and Trainer cards can't discard Energy cards from your Pokémon with Unown in their names. (Any other effects still happen.)":
        {"kind": "keep"},
    # neo4-1 Dark Ampharos/Conductivity
    "Whenever your opponent attaches an Energy card from his or her hand to a Pokémon, this power does 10 damage to that Pokémon. (Don't apply Weakness and Resistance.) This power stops working if you have more than 1 {self} in play or while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "conductivity"},
    # neo4-2 Dark Crobat/Surprise Bite
    "When you play {self} from your hand, you may choose 1 of your opponent's Pokémon. This power does 20 damage to that Pokémon. (Don't apply Weakness and Resistance.)":
        {"kind": "surpriseBite"},
    # neo4-5 Dark Feraligatr/Scare
    "As long as {self} is your Active Pokémon, all of your opponent's Baby Pokémon Powers stop working and your opponent's Baby Pokémon can't attack. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "scare"},
    # neo4-6 Dark Gengar/Deep Sleep
    "As long as any {self} are in play, a player flips 2 coins for each of his or her Pokémon that is Asleep at the end of each turn. If either of them is tails, that Pokémon is still Asleep. This power stops working if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "deepSleep"},
    # neo4-8 Dark Porygon2/Spatial Distortion
    "Once during your turn (before your attack), you may flip a coin. If heads, choose a Stadium card from your discard pile and put it into play. (If there's already a Stadium card in play, discard it.) This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "spatialDistortion"},
    # neo4-12 Light Arcanine/Drive Off
    "As long as {self} is your Active Pokémon, once during your turn (before your attack), if your opponent has any Benched Pokémon, he or she chooses 1 of them and switches it with the Defending Pokémon. This power can't be used while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "driveOff"},
    # neo4-14 Light Dragonite/Miraculous Wind
    "As long as {self} is your Active Pokémon, each Special Energy card provides Colorless Energy instead of its usual type and its other effects stop working. This power stops working while {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "miraculousWind"},
    # neo4-15 Light Togetic/Gift
    "When you play {self} from your hand, your opponent may search his or her deck for a Pokémon Tool card, show that card to you, and put it into his or her hand. Either way, you may do the same, and then each player who searched shuffles his or her deck.":
        {"kind": "gift"},
    # neo4-18 Dark Magcargo/Hot Plate
    "As long as {self} is your Active Pokémon, whenever a player puts a Baby Pokémon or Basic Pokémon onto his or her Bench from his or her hand, this power does 10 damage to that Pokémon. (Don't apply Weakness and Resistance.) This power stops working if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "hotPlate"},
    # neo4-20 Dark Slowking/Cunning
    "Once during your turn (before your attack), you may flip a coin. If heads, look at the top card of your opponent's deck. Then, you may have your opponent shuffle his or her deck. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "cunning"},
    # neo4-25 Light Machamp/Tag Team
    "When you play {self} from your hand, if it is on your Bench, remove 3 damage counters from your Active Pokémon. If it has fewer damage counters than that, remove all of them. Then, switch {self} with your Active Pokémon.":
        {"kind": "tagTeam"},
    # neo4-26 Light Piloswine/Fluffy Wool
    "During your opponent's turn, if {self} is your Active Pokémon and is damaged by your opponent's attack (even if it's Knocked Out), flip a coin. If heads, the attacking Pokémon is now Asleep. This power stops working if {self} is already Asleep, Confused, or Paralyzed when your opponent attacks.":
        {"kind": "fluffyWool"},
    # neo4-27 Unown [G]/[Give]
    "Once during your turn (before your attack), if you have {self}, Unown [I], Unown [V], and Unown [E] on your Bench, you may flip a coin. If heads, search your deck for a basic Energy card and attach it to 1 of your Pokémon. Shuffle your deck afterward.":
        {"kind": "unownCombo"},
    # neo4-28 Unown [H]/[Help]
    "Once during your turn (before your attack), if you have {self}, Unown [E], Unown [L], and Unown [P] on your Bench, you may shuffle your hand into your deck, then draw a new hand of the same number of cards.":
        {"kind": "unownCombo"},
    # neo4-29 Unown [W]/[Want]
    "Once during your turn (before your attack), if you have {self}, Unown [A], Unown [N], and Unown [T] on your Bench, you may flip a coin. If heads, put a Trainer card from your discard pile into your hand.":
        {"kind": "unownCombo"},
    # neo4-30 Unown [X]/[XXXXX]
    "Whenever 1 of your Pokémon with Unown in its name uses its Hidden Power attack, flip a coin until you get tails. That attack does 10 more damage for each heads. If you have more than 1 {self} in play, use only 1 [XXXXX] each turn.":
        {"kind": "xxxxx"},
    # neo4-57 Unown [C]/[Chase]
    "As long as {self} is your Active Pokémon, whenever your opponent's Active Pokémon tries to retreat, flip a coin. If heads, put 1 damage counter on that Pokémon. Apply Weakness and Resistance.":
        {"kind": "chase"},
    # neo4-58 Unown [P]/[Perform]
    "If an attack damaged {self} during your opponent's last turn and {self} was your Active Pokémon, {self}'s Hidden Power attack does that much more damage to the Defending Pokémon. This power can be used even if {self} is Confused.":
        {"kind": "perform"},
    # neo4-59 Unown [Q]/[Quicken]
    "Once during your turn (before your attack), you may flip a coin. If heads, prevent all effects of attacks, including damage, done to any of your Pokémon with Unown in its name during your opponent's next turn. If you have more than 1 {self} in play, use only 1 [Quicken] each turn. This power can be used even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "quicken"},
    # neo4-60 Unown [Z]/[Zoom]
    "As long as {self} is Benched, you pay no Energy cost to retreat a Pokémon with Unown in its name.":
        {"kind": "zoom"},
    # neo4-86 Unown [L]/[Laugh]
    "Once during your turn (before your attack), you may flip a coin. If heads, each player shuffles his or her deck. This power can be used even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "laugh"},
    # neo4-87 Unown [S]/[Search]
    "Once during your turn (before your attack), you may look at 1 of your Prize cards. Return that Prize card face down. This power can be used even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "prizeSearch"},
    # neo4-88 Unown [T]/[Tell]
    "Once during your turn (before your attack), you may flip a coin. If heads, look at your opponent's hand and show your hand to your opponent. This power can be used even if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "tell"},
    # neo4-89 Unown [V]/[Vanish]
    "When you play {self} from your hand, you may flip a coin. If heads, return 1 of your Pokémon with Unown in its name (other than {self}) to your hand. (Discard all cards attached to that card.)":
        {"kind": "vanish"},
    # basep-5 Dragonite/Special Delivery
    "Once during your turn (before your attack), you may draw a card. If you do, choose a card from your hand and put it on top of your deck. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "specialDelivery"},
    # basep-11 Eevee/Chain Reaction
    "This power can only be used when a Pokémon evolves. Search your deck for a card that evolves from {self} and attach it to {self}. This counts as evolving {self}. Shuffle your deck afterward. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "chainReaction"},
    # basep-13 Venusaur/Solar Power
    "Once during your turn (before your attack), you may use this power. Your Active Pokémon and the Defending Pokémon are no longer Asleep, Confused, Paralyzed, or Poisoned. This power can't be used if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "solarPower"},
    # basep-34 Entei/Bolt
    "Whenever your opponent's attack damages {self}, unless that attack Knocks Out {self}, flip a coin. If heads, shuffle {self} and all cards attached to it into your deck. This power can't be used if {self} is already Asleep, Confused, or Paralyzed when it is damaged.":
        {"kind": "bolt"},
    # basep-38 Unown [J]/[Join]
    "Once during your turn (before your attack), if you have {self}, Unown [O], Unown [I], and Unown Dragon on your Bench, you may search your deck for a Basic Pokémon or Evolution card. Show that card to your opponent, then put it into your hand. Shuffle your deck afterward.":
        {"kind": "unownCombo"},
    # basep-47 Mew/Neutral Shield
    "Prevent all effects of attacks, including damage, done to {self} by Evolved Pokémon. You can't use this power if {self} is Asleep, Confused, or Paralyzed.":
        {"kind": "neutralShield"},
    # basep-48 Articuno/Aurora Veil
    "As long as {self} is your Active Pokémon, your Benched Pokémon do not take damage from and are not affected by attacks. This power cannot be used if {self} is affected by a Special Condition.":
        {"kind": "auroraVeil"},
    # basep-49 Snorlax/Guard
    "As long as {self} is your Active Pokémon, the Defending Pokémon can't Retreat. This power stops working when {self} is affected by a Special Condition.":
        {"kind": "snorlaxGuard"},
    # basep-53 Suicune/Pure Body
    "To attach a Water Energy card from your hand to {self}, you must discard an Energy card attached to {self}. (Attach the Water Energy, and then discard an Energy card from {self}.)":
        {"kind": "pureBody"},
}

# The Neo Trainer cards, by name: "trainer" is their kind in game/tcg/extra_trainers_neo.py;
# Pokemon Tools say "tool", Stadiums say which "stadium" they are.
TRAINERS = {
    "Focus Band": {"trainer": "focusBand", "tool": True},
    "Gold Berry": {"trainer": "goldBerry", "tool": True},
    "Miracle Berry": {"trainer": "miracleBerry", "tool": True},
    "Berry": {"trainer": "berry", "tool": True},
    "Balloon Berry": {"trainer": "balloonBerry", "tool": True},
    "EXP.ALL": {"trainer": "expAll", "tool": True},
    "Counterattack Claws": {"trainer": "counterClaws", "tool": True},
    "Magnifier": {"trainer": "magnifier"},
    "Ecogym": {"trainer": "stadium", "stadium": "ecogym"},
    "Sprout Tower": {"trainer": "stadium", "stadium": "sproutTower"},
    "Healing Field": {"trainer": "stadium", "stadium": "healingField"},
    "Rocket's Hideout": {"trainer": "stadium", "stadium": "rocketsHideout"},
    "Broken Ground Gym": {"trainer": "stadium", "stadium": "brokenGround"},
    "Radio Tower": {"trainer": "stadium", "stadium": "radioTower"},
    "Energy Stadium": {"trainer": "stadium", "stadium": "energyStadium"},
    "Lucky Stadium": {"trainer": "stadium", "stadium": "luckyStadium"},
    "Pokémon Tower": {"trainer": "stadium", "stadium": "pokemonTower"},
    "Arcade Game": {"trainer": "arcadeGame"},
    "Energy Charge": {"trainer": "energyCharge"},
    "Mary": {"trainer": "mary"},
    "PokéGear": {"trainer": "pokeGear"},
    "Super Energy Retrieval": {"trainer": "superEnergyRetrieval"},
    "Time Capsule": {"trainer": "timeCapsule"},
    "Bill's Teleporter": {"trainer": "billsTeleporter"},
    "Card-Flip Game": {"trainer": "cardFlipGame"},
    "New Pokédex": {"trainer": "newPokedex"},
    "Professor Elm": {"trainer": "professorElm"},
    "Super Scoop Up": {"trainer": "superScoopUp"},
    "Double Gust": {"trainer": "doubleGust"},
    "Moo-Moo Milk": {"trainer": "mooMooMilk"},
    "Pokémon March": {"trainer": "pokemonMarch"},
    "Super Rod": {"trainer": "superRod"},
    "Fossil Egg": {"trainer": "fossilEgg"},
    "Hyper Devolution Spray": {"trainer": "hyperDevolution"},
    "Ruin Wall": {"trainer": "ruinWall"},
    "Energy Ark": {"trainer": "energyArk"},
    "Pokémon Breeder Fields": {"trainer": "breederFields"},
    "Old Rod": {"trainer": "oldRod"},
    "Impostor Professor Oak's Invention": {"trainer": "impostorInvention"},
    "Thought Wave Machine": {"trainer": "thoughtWave"},
    "Energy Amplifier": {"trainer": "energyAmplifier"},
    "Pokémon Personality Test": {"trainer": "personalityTest"},
    "Team Rocket's Evil Deeds": {"trainer": "evilDeeds"},
    "Heal Powder": {"trainer": "healPowder"},
    "Mail from Bill": {"trainer": "mailFromBill"},
    "Computer Error": {"trainer": "computerError"},
}
