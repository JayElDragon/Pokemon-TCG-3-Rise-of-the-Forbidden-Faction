"""Which attack animation plays for an attack: one per Pokemon type, and four styles for
Colorless (Normal) Pokemon chosen by the attack's name."""

COLORLESS_STYLE = {
    # claws, bites, quick cuts
    "slash": {"Scratch", "Double Scratch", "Fury Attack", "Pounce", "Super Fang", "Gnaw", "Sharp Point",
              "Cat Fleas", "Scrunch"},
    # the attacker throws its own body (or a part of it) at the target
    "tackle": {"Tackle", "Slam", "Double-edge", "Rage", "Quick Attack", "Ambush", "Pound", "Comet Punch",
               "Tail Strike", "Retaliate", "Wild Kick", "Cat Kick", "Pot Smash", "Tongue Slap", "Leek Slap",
               "Barrier Attack", "Coin Hurl", "Pay Day", "False Charity", "Do the Wave"},
    # flying Pokemon: wind, beaks, sand
    "wind": {"Whirlwind", "Razor Wind", "Sand-attack", "Agility", "Peck", "Drill Peck", "Mega Peck"},
    # songs that put the target to sleep
    "song": {"Sing", "Lullaby"},
}
_STYLE_OF = {name: style for style, names in COLORLESS_STYLE.items() for name in names}

# plain physical attacks look physical whatever the Pokemon's type (a Fire Pokemon's Scratch
# is a scratch, not a flame). Attacks with an element in them (Fire Punch, Thunderpunch...)
# keep their type's animation.
PHYSICAL = {
    "bite": {"Bite", "Gnaw", "Poison Fang", "Super Fang", "Clamp", "Irongrip", "Leech Life", "Hyper Fang",
             "Crunch", "Life Drain"},
    "sting": {"Sting", "Poison Sting", "Sharp Stinger", "Twineedle", "Hyper Needle", "Knockout Needle",
              "Horn Hazard", "Needle Ball", "Poison Sting Tackle", "Horn Thrust", "Pin Missile"},
    "slash": {"Scratch", "Slash", "Fury Swipes", "Rend", "Fury Attack", "Double Scratch"},
    "tackle": {"Tackle", "Body Slam", "Double-edge", "Careless Tackle", "Take Down", "Quick Attack", "Headbutt",
               "Horn Attack", "Stomp", "Stamp", "Pound", "Slap", "Doubleslap", "Tail Rap", "Tail Snap", "Flail",
               "Hind Kick", "Smash Kick", "Double Kick", "Spiral Dive", "Dive", "Hug", "Lick", "Spin Ball",
               "Double Spin", "Rolling Attack", "Ram"},
    "wind": {"Whirlwind", "Agility", "Wing Attack", "Sand-attack"},
}
_PHYSICAL_OF = {name: style for style, names in PHYSICAL.items() for name in names}

TYPE_FX = {"Fire": "fire", "Water": "water", "Lightning": "lightning", "Grass": "grass",
           "Psychic": "psychic", "Fighting": "fighting"}


def fx_for(pokemon_type, attack_name):
    """The animation key for an attack: 'fire', 'water'... or 'colorless_<style>'."""
    if pokemon_type != "Fighting" and attack_name in _PHYSICAL_OF:
        return "colorless_" + _PHYSICAL_OF[attack_name]
    if pokemon_type in TYPE_FX:
        return TYPE_FX[pokemon_type]
    return "colorless_" + _STYLE_OF.get(attack_name, "tackle")
