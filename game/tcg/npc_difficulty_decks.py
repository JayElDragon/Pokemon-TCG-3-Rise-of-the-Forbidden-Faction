"""Curated campaign decks by NPC and difficulty; custom story decks are not overridden."""
import json
from pathlib import Path
from functools import lru_cache
@lru_cache(maxsize=1)
def catalog():
    with Path(__file__).with_name("data").joinpath("npc_difficulty_decks.json").open(encoding="utf8") as f:
        return json.load(f)
def select(name, level, raw, authored):
    if authored and raw == authored[1]:
        override = catalog().get(name, {}).get(level)
        if override is not None:
            return dict(override), True
    return raw, False
