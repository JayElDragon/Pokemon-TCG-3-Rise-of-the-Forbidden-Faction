"""Achievement evidence is per run; earned badges are shared by the local profile."""
from collections import Counter
from functools import lru_cache
import json
import os
import re
import time
import uuid

from tcg.cards import CARDS, BASIC_ENERGY, EX_CARD, TYPE_COLORS, deck_list

with open(os.path.join(os.path.dirname(__file__), "assets", "achievements.json"), encoding="utf-8") as f:
    CATALOG = {a["id"]: a for a in json.load(f)}
BASIC = set(BASIC_ENERGY.values())
MILESTONES = {10:"Rookie Duelist", 40:"Elite Duelist", 80:"Legendary Duelist",
              95:"Mythical Duelist", 100:"The Ultimate Card Master"}
# No card/coin payout. Titles are shown in the achievement ledger.
UNAVAILABLE = {}  # reserved for goals whose gameplay is not yet present
DIFFICULTIES = ("easy", "normal", "hard", "veryhard", "imakooky")
NEO_SETS = ("neo1", "neo2", "neo3", "neo4")
TROPHY_FILE = ".pokemon_tcg_gb3_achievements.json"
COMPLETIONIST = 102
CRY_BABY, FORFEITS_NEEDED = 103, 11
FORFEIT_FLAG = "confirmed_forfeits"
STATE = None
PATH = None
PENDING = []
ACTIVE = None
DIRTY = False


def profile():
    global STATE, PATH, ACTIVE
    import player
    path = os.path.join(player.SAVE_DIR, TROPHY_FILE)
    if STATE is None or path != PATH:
        PATH = path
        ACTIVE = None
        PENDING.clear()
        try:
            st = player._storage()
            if st is not None:
                raw = json.loads(st.getItem("gb3_achievements") or "{}")
            else:
                with open(path, encoding="utf-8") as f:
                    raw = json.load(f)
            STATE = raw if isinstance(raw, dict) else {}
        except (OSError, ValueError):
            STATE = {}
    STATE.setdefault("earned", {})
    STATE.setdefault("runs", {})
    return STATE


def flush():
    global DIRTY
    if not DIRTY:
        return
    import player
    data = profile()
    try:
        st = player._storage()
        if st is not None:
            st.setItem("gb3_achievements", json.dumps(data, separators=(",", ":")))
        else:
            temp = PATH + ".tmp"
            with open(temp, "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"))
            os.replace(temp, PATH)
    except OSError:
        return
    DIRTY = False


def earned():
    return profile()["earned"]


def count():
    return sum(str(n) in earned() for n in CATALOG)


@lru_cache(maxsize=1)
def completionist_requirements():
    import tcg_decks as D
    # Malinda is one duelist with several different decks.
    duelists = {name for name in D.NPC_DECKS if not name.startswith("Malinda (")}
    duelists.update(("Rolando", "Reflection", "Mason"))
    return frozenset(duelists), frozenset(CARDS), frozenset(
        str(n) for n in CATALOG if n != COMPLETIONIST and n not in UNAVAILABLE)


def remember_completionist(wins, pool, flags):
    """Archive actual victories and card printings at the profile level."""
    global DIRTY
    duelists, cards, _ = completionist_requirements()
    found = {name for name, count in wins.items() if count > 0}
    if flags.get("ff_mirror"):
        found.add("Reflection")
    if flags.get("m_beaten"):
        found.add("Mason")
    if flags.get("malinda_beaten") or flags.get("malinda_rematch"):
        found.add("Malinda")
    seen = profile().setdefault("completionist", {})
    for key, values in (("duelists", found & duelists),
                        ("cards", {cid for cid, copies in pool.items() if copies > 0 and cid in cards})):
        old = set(seen.get(key, ()))
        if values - old:
            seen[key] = sorted(old | values)
            DIRTY = True


def completionist_progress():
    duelists, cards, trophies = completionist_requirements()
    seen = profile().get("completionist", {})
    progress = (len(duelists.intersection(seen.get("duelists", ()))),
                len(cards.intersection(seen.get("cards", ()))),
                len(trophies.intersection(earned())))
    return tuple(zip(progress, (len(duelists), len(cards), len(trophies))))


def check_completionist(notify=True):
    if str(COMPLETIONIST) not in earned():
        earn(COMPLETIONIST, notify)


def completionist_title_mark():
    """Pick up prior save slots on the first visit to the title, without loading a campaign."""
    global DIRTY
    data = profile()
    if not data.get("completionist_backfilled"):
        import player
        for i in range(player.SLOTS):
            try:
                save = json.loads(player.read_save(i) or "{}")
            except (OSError, ValueError, TypeError):
                continue
            if isinstance(save, dict):
                remember_completionist(save.get("beaten") or {}, save.get("pool") or {}, save.get("flags") or {})
        data["completionist_backfilled"] = True
        DIRTY = True
    check_completionist(notify=False)
    flush()
    return str(COMPLETIONIST) in earned()


def clear_notifications():
    global ACTIVE
    ACTIVE = None
    PENDING.clear()


def earn(n, notify=True):
    global DIRTY
    if n not in CATALOG or n in UNAVAILABLE or str(n) in earned():
        return False
    if n == COMPLETIONIST and any(have < total for have, total in completionist_progress()):
        return False
    earned()[str(n)] = int(time.time())
    DIRTY = True
    if notify:
        import options
        if options.trophy_alerts_enabled():
            PENDING.append(n)
    if n not in (100, COMPLETIONIST) and all(str(i) in earned() for i in range(1, 100)):
        earn(100, notify)
    if n != COMPLETIONIST and str(COMPLETIONIST) not in earned():
        _, _, trophies = completionist_requirements()
        if trophies <= earned().keys():
            check_completionist(notify)
    return True


def level(pd):
    key = pd.event_flags.get("difficulty", "normal")
    return DIFFICULTIES.index(key) if key in DIFFICULTIES else 1


def start_campaign(pd):
    pd.achievement_run = uuid.uuid4().hex
    run(pd, fresh=True)


def run(pd, fresh=False):
    global DIRTY
    st = profile()["runs"]
    key = getattr(pd, "achievement_run", None)
    if not key:
        key = pd.achievement_run = uuid.uuid4().hex
    if key not in st:
        st[key] = {"fresh":fresh, "floor":level(pd), "seen":[], "optional":[], "flags":{},
                   "progress":{}, "duel_serial":0}
        DIRTY = True
    return st[key]


def bump(pd, key, delta=1):
    global DIRTY
    r = run(pd)
    r[key] = r.get(key, 0) + delta
    DIRTY = True
    return r[key]


def flag(pd, key):
    global DIRTY
    flags = run(pd)["flags"]
    if not flags.get(key):
        flags[key] = True
        DIRTY = True


def deck_key(spec):
    return dict(sorted(deck_list(spec).items())) if spec else {}


def starter(pd):
    global DIRTY
    r = run(pd)
    if "starter" not in r:
        r["starter"] = deck_key(pd.deck)
        DIRTY = True


def lower_difficulty(pd):
    global DIRTY
    r = run(pd)
    r["floor"] = min(r["floor"], level(pd))
    DIRTY = True
    flush()


def set_progress(pd, n, value, goal, notify=True):
    global DIRTY
    if value >= goal:
        earn(n, notify)
    else:
        r = run(pd)["progress"]
        k = str(n)
        if r.get(k) != [value, goal]:
            r[k] = [value, goal]
            DIRTY = True


def confirmed_forfeit(pd):
    """Count one accepted surrender, never opening or cancelling the menu."""
    if pd is None:
        return
    flags = pd.event_flags
    count = int(flags.get(FORFEIT_FLAG, 0) or 0) + 1
    flags[FORFEIT_FLAG] = count
    set_progress(pd, CRY_BABY, count, FORFEITS_NEEDED)
    flush()


@lru_cache(maxsize=1)
def collection_sets():
    import tcg_decks as D
    from tcg.cards import JAY_GIFTS
    sets = {}
    for k, c in CARDS.items():
        # A missable Jay gift must not lock the core set-completion trophies.
        if k in JAY_GIFTS:
            continue
        # Charity can supply every catalog card in an unlocked set even if
        # its set booster skips it (e.g. that printing of basic Energy).
        if c.set in D.SET_NAMES:
            sets.setdefault(c.set, set()).add(k)
    return sets


def collection(pd, notify=True):
    sets = collection_sets()
    owned = {k for k, n in pd.card_pool.items() if n > 0}
    set_progress(pd, 19, len(owned), 100, notify)
    promos = sets.get("basep", set())
    set_progress(pd, 24, len(owned & promos), 10, notify)
    set_progress(pd, 81, len(owned & promos), len(promos), notify)
    all_cards = set().union(*sets.values())
    set_progress(pd, 79, len(owned & all_cards), len(all_cards), notify)
    normal = {k:v for k,v in sets.items() if k != "basep"}
    if any(v <= owned for v in normal.values()):
        earn(20, notify)
    for members in normal.values():
        rares = [k for k in members if CARDS[k].rarity == "rare"]
        if rares and all(pd.card_pool.get(k, 0) >= 4 for k in rares):
            earn(80, notify)
            break
    set_progress(pd, 86, sum(bool(sets.get(k)) and sets[k] <= owned for k in NEO_SETS),
                 len(NEO_SETS), notify)


def check_story(pd, notify=True):
    import tcg_decks as D
    r, f, wins = run(pd), pd.event_flags, pd.beaten
    island, neo = D.medal_counts(wins)
    for n, v, target in ((1,sum(wins.values()),1),(2,island+neo,1),(3,island,8),
                         (5,neo,8),(6,sum(bool(wins.get(x)) for x in D.NEO_GRANDMASTERS),4),
                         (25,len(r.get("island_clubs",[])),8),(26,len(r.get("neo_clubs",[])),8),
                         (30,len(r.get("optional",[])),3)):
        set_progress(pd,n,v,target,notify)
    for n, yes in ((4,neo>0 or any(wins.get(x) for x in D.NEO_GRANDMASTERS)),
                   (27,wins.get("Scholar Ingrid")), (28,wins.get("Fisher Ned") or wins.get("Sailor Bea")),
                   (7,f.get("malinda_beaten")), (8,f.get("malinda_rematch")),
                   (23,f.get("trade_at") is not None), (32,f.get("cup_wins")), (33,f.get("champion")),
                   (34,f.get("cup_wins") and f.get("champion")),
                   (76,f.get("cup_wins") and f.get("champion")),
                   (92,r["flags"].get("temple_carving") and r["flags"].get("temple_stone")
                        and f.get("m_beaten") and wins.get("Scholar Ingrid"))):
        if yes:
            earn(n,notify)
    if r["fresh"] and island >= 8 and not r.get("spent"):
        earn(84, notify)


def enter_map(pd, name):
    global DIRTY
    import tcg_decks as D
    r = run(pd)
    if name.startswith("Cutscene") or name in r["seen"]:
        return
    r["seen"].append(name); DIRTY = True
    for n, names in {4:("NeoContinent","AirportNeo"),27:("OldTemple",),28:("GullPier",)}.items():
        if name in names:
            earn(n)
    # Interior class names are based on the eight actual club types, not the door.
    norm = name.lower()
    for group, clubs, is_neo in (("island_clubs", D.CLUBS, False),("neo_clubs", D.NEO_CLUBS, True)):
        found = r.setdefault(group, [])
        if norm.startswith("neo") != is_neo:
            continue
        for club in clubs:
            prefix = (("neo" if is_neo else "")+club+"club").lower()
            if norm.startswith(prefix) and not norm.endswith(("entrance","exit")) and club not in found:
                found.append(club)
    check_story(pd)
    flush()


def oasis(pd, x, y, water):
    if any(abs(x-u)+abs(y-v)<=1 for u,v in water):
        if earn(29): flush()


def packs_opened(pd, packs, rarity, box=False):
    if not packs:
        return
    bump(pd, "packs_opened", len(packs))
    earn(18)
    if any(rarity(cid) >= 3 for p in packs for cid in p):
        earn(21)
    if box:
        earn(22)
    collection(pd)
    flush()


def bought(pd, cost, kind):
    bump(pd, "spent", cost)
    bump(pd, "buy_" + kind)
    flush()


def charity_progress(pd, card=None, notify=True):
    """Use the received card's set, never the sets of cards given as payment."""
    global DIRTY
    import tcg_decks as D
    saved = run(pd)
    required = set(D.TCG_ISLAND_SETS)
    seen = set(saved.get("charity_sets", ()))
    # Older saves retain proof for received cards that haven't been spent.
    received = [cid for cid,n in pd.event_flags.get("traded", {}).items() if n > 0]
    if card is not None:
        received.append(card)
    seen.update(CARDS[cid].set for cid in received if cid in CARDS and CARDS[cid].set in required)
    if saved.get("charity_sets", []) != sorted(seen):
        saved["charity_sets"] = sorted(seen)
        DIRTY = True
    set_progress(pd, 82, len(seen & required), len(required), notify)


def traded(pd, card, last_piece):
    bump(pd, "trades")
    earn(23)
    charity_progress(pd, card)
    if last_piece:
        earn(85)
    collection(pd)
    flush()


def by_gobi(pd):
    if pd.beaten.get("Imakooky?"):
        earn(42)
        flush()


def cleared(pd):
    r = run(pd)
    if not r["fresh"]:
        return
    at = r["floor"]
    if at >= 3: earn(40)
    if at == 4: earn(41)
    if not (r.get("buy_pack") or r.get("buy_box")):
        earn(83)
        if at == 4 and not r.get("buy_card"): earn(97)
    if at >= 2 and not r.get("losses"): earn(95)
    if at >= 3 and r.get("starter") and not r["flags"].get("off_starter") and r.get("duel_serial"):
        earn(98)
    flush()


def sync(pd, notify=True):
    if pd is None:
        return
    from tcg.cards import JAY_GIFTS
    if str(COMPLETIONIST) not in earned():
        remember_completionist(pd.beaten, pd.card_pool, pd.event_flags)
    check_story(pd,notify)
    collection(pd,notify)
    set_progress(pd, 101, sum(bool(pd.event_flags.get(flag)) for flag in JAY_GIFTS.values()),
                 len(JAY_GIFTS), notify)
    charity_progress(pd, notify=notify)
    forfeits = pd.event_flags.get(FORFEIT_FLAG, 0)
    if forfeits:
        set_progress(pd, CRY_BABY, forfeits, FORFEITS_NEEDED, notify)
    check_completionist(notify)
    flush()


def tournament(pd, tag, rounds, won):
    global DIRTY
    r = run(pd)
    if tag == "cup":
        if not won:
            r["cup_streak"] = 0; DIRTY = True
        else:
            set_progress(pd, 72, bump(pd, "cup_streak"), 3)
    if not won or not rounds:
        flush()
        return
    ds = [x["deck"] for x in rounds]
    one = all(d == ds[0] for d in ds)
    if all(x["given"] == 0 for x in rounds): earn(71)
    if sum(x["deficit"] >= 2 for x in rounds) >= 3: earn(78)
    if tag == "cup" and all(cheap(x) for x in ds): earn(63)
    if tag == "dome":
        import tcg_decks as D
        if one: earn(35)
        if rounds[-1]["given"] <= 1 and rounds[-1]["difficulty"] >= 2: earn(36)
        if one and all(x["difficulty"] == 4 for x in rounds) and all(CARDS[k].name not in D.FORBIDDEN for k in ds[0]):
            earn(48)
        if one and len({CARDS[k].type for k in ds[0] if CARDS[k].kind == "pokemon"}) == 1: earn(75)
        names = Counter()
        for k, n in ds[0].items():
            if k not in BASIC: names[CARDS[k].name] += n
        if one and max(names.values(), default=0) <= 1: earn(67)
        mons = sorted({CARDS[k].name for d in ds for k in d if CARDS[k].kind == "pokemon"})
        if mons and not r.get("first_dome"):
            # Older champions may lack a recorded first deck. Start tracking
            # with their next real win instead of locking their trophy forever.
            r["first_dome"] = mons
            DIRTY = True
        elif mons and not set(mons) & set(r["first_dome"]):
            earn(74)
    flush()


def cheap(deck):
    return bool(deck) and all(k in BASIC or CARDS[k].rarity in ("common","uncommon") for k in deck)


@lru_cache(maxsize=1)
def can_evolve():
    return {c.evolvesFrom for c in CARDS.values() if c.kind == "pokemon" and c.evolvesFrom}


class Battle:
    """Only observe game-owned actions and state; never change rules, AI, or decks."""
    def __init__(self, pd, game, name, spec, opp_spec, place, encounter, *, selected_spec=None, copied_deck=False):
        self.pd, self.game, self.name, self.place, self.encounter = pd, game, name, place, encounter
        self.deck = deck_key(spec)
        # Track the player's choice independently of automatic legality swaps.
        self.selected_deck = deck_key(spec if selected_spec is None else selected_spec)
        self.mirror = copied_deck or self.deck == deck_key(opp_spec)
        self.difficulty = level(pd)
        self.used = set()
        self.attacks = Counter()
        self.attackers = Counter()
        self.types = {}
        self.status = set()
        self.damage = False
        self.trainer = False
        self.evolved = False
        self.energy = set()
        self.hits = {}
        self.kos = Counter()
        self.turn_kos = Counter()
        self.swapped = None
        self.stadium_replaced = False
        self.stadium_used = False
        self.had_comeback = False
        self.deficit = 0
        self.early_five = False
        self.poison_end = False
        self.take_hp = None
        self.last_two = False
        self.self_ko = False
        self.finished = False
        self.raw = None
        if self.encounter == "mason_memory":
            return   # optional replay: skip the campaign evidence and win/loss streaks
        r = run(pd)
        self.first = not r.setdefault("attempts",{}).get(name) and (r["fresh"] or not pd.beaten.get(name))
        r["attempts"][name] = r["attempts"].get(name,0) + 1
        bump(pd,"duel_serial")
        if r.get("starter") and self.selected_deck != r["starter"]: flag(pd,"off_starter")
        # Reloading after abandoning a duel must not count as an uninterrupted run.
        if r["flags"].get("in_duel"):
            bump(pd,"losses")
            r["streak"] = []
        flag(pd,"in_duel")
        flush()

    @property
    def me(self): return self.game.players[0]
    @property
    def opp(self): return self.game.players[1]

    def event(self, key, *args):
        if self.encounter == "mason_memory":
            return
        g = self.game
        if key=="winning_phase":
            self.winning_phase=args[0]
        elif key=="checkup":
            self.poison_end=False
            self.self_ko=False
        elif key=="update":
            mons=g.all_mons(self.me)
            if any(m.damage for m in mons): self.damage=True
            if sum(m.card.stage==2 and len(m.stack)>1 for m in mons)>=3: earn(65)
        elif key=="played_trainer":
            if args[0].idx==0: self.trainer=True
        elif key == "attack":
            self.self_ko=False
            self.raw=None
            p,a,_,_atk = args
            if p.idx == 0:
                self.attacks[a.card.type] += 1
                self.attackers[a.id] += 1
                self.types[a.id] = (a.card.type,a.card.weakness)
        elif key == "hit":
            src,target,n,notes = args
            owner = g.owner_of(target)
            if owner is self.me and n > 0: self.damage = True
            if owner is self.opp and n > 0 and n >= target.hp_left:
                attack = src is not None and g.attacking is src and g.owner_of(src) is self.me
                self.hits[target.id] = (g.turn,src,attack,n,tuple(notes),target.hp_left)
        elif key == "raw":
            self.raw = args
        elif key == "ko":
            p,m = args
            if p.idx == 0:
                self.damage = True
                if getattr(g,"_ach_attack",None) is m: self.self_ko = True
                return
            info = self.hits.get(m.id)
            if not info or info[0]!=g.turn: return
            _,src,atk,n,notes,hp=info
            if "poison" in notes: self.poison_end = True
            if not atk: return
            if src.card.stage == 2 and len(src.stack) > 1: earn(9)
            if any("weak" in txt.lower() for txt in notes): earn(10)
            if self.raw and self.raw[:2] == (src,m) and self.raw[2] < hp <= n: earn(11)
            if self.swapped == (g.turn,src.id): earn(12)
            if m in p.bench: earn(13)
            if not src.card.stage and m.card.stage==2 and src.card.name in can_evolve(): earn(50)
            if n >= hp+100: earn(51)
            self.turn_kos[g.turn] += 1
            if self.turn_kos[g.turn]>=3: earn(52)
            self.kos[src.id] += 1
            if self.kos[src.id]>=6: earn(58)
        elif key == "prize":
            p, = args
            a,b=len(self.me.prizes),len(self.opp.prizes)
            self.deficit=max(self.deficit,a-b)
            self.had_comeback |= b==1 and a>=3
            self.early_five |= g.prize_count-b>=5 and a==g.prize_count
            if p.idx==0 and a==0:
                self.take_hp=self.me.active.hp_left if self.me.active else None
                self.last_two=(self.turn_kos[g.turn]>=2 and getattr(self,"prize_turn",None)==g.turn
                               and getattr(self,"prize_before",None)==2)
            if p.idx == 0 and getattr(self,"prize_turn",None)!=g.turn:
                self.prize_turn,self.prize_before=g.turn,a+1
        elif key == "status":
            m,s = args
            if g.owner_of(m) is self.me: self.status.add(s)
        elif key == "swap":
            p,m = args
            if p.idx==0: self.swapped=(g.turn,m.id)
        elif key == "trainer":
            p,c,stadium = args
            if p.idx==0:
                self.trainer=True
                if c.tkind=="stadium" and stadium is not None and stadium.owner==1:
                    self.stadium_replaced=True
        elif key == "stadium":
            p,owner = args
            if p.idx==0 and owner==0 and self.stadium_replaced: self.stadium_used=True
        elif key == "evolve":
            p,card = args
            if p.idx==0 and card.stage: self.evolved=True
        elif key == "energy":
            p,c = args
            if p.idx==0: self.energy.add(c.uid)

    def finish(self):
        global DIRTY
        import tcg_decks as D
        if self.finished: return self.result
        self.finished=True
        pd,g,name=self.pd,self.game,self.name
        if self.encounter == "mason_memory":
            win = g.winner is self.me
            given = g.prize_count - getattr(g, "prize_cut", {}).get(1, 0) - len(self.opp.prizes)
            if win and given == 0 and self.place == "FfThroneRoom":
                earn(91)
            self.result = dict(given=given, deficit=0, deck=self.deck, difficulty=self.difficulty, win=win)
            flush()
            return self.result
        r=run(pd)
        r["flags"].pop("in_duel",None); DIRTY=True
        win=g.winner is self.me
        if not win:
            if g.winner is self.opp: bump(pd,"losses")
            r["streak"]=[]
        given=g.prize_count-len(self.opp.prizes)
        self.result=dict(given=given,deficit=self.deficit,deck=self.deck,difficulty=self.difficulty,win=win)
        if not win:
            flush()
            return self.result
        cards=[CARDS[k] for k in self.deck]
        mons=[c for c in cards if c.kind=="pokemon"]
        main=max(self.attackers,key=self.attackers.get,default=None)
        main_type,weak=self.types.get(main,(None,None))
        six=g.prize_count==6
        reason=g.win_reason[0] if g.win_reason else None
        club=name in D.MASTERS or name in D.NEO_MASTERS
        grand=name in D.GRAND_MASTERS or name in D.NEO_GRANDMASTERS
        story_malinda=self.encounter=="malinda_final"
        reflection=self.encounter=="reflection"
        original_starter=bool(r.get("starter")) and self.selected_deck==r["starter"]
        for n,yes in {
            1:True,14:six and given==0,15:self.had_comeback,16:self.stadium_used,17:reason=="reason.deckout",
            37:club and self.difficulty>=2,
            38:club and self.deck in r.get("edited_decks",[]) and all(deck_key(d)!=self.deck for d in D.starter_specs()),
            39:club and len(self.attacks)>=2,45:reflection and self.mirror,
            46:reason=="reason.prizes" and self.take_hp==10,47:reason=="reason.prizes" and self.last_two,
            49:len(g.all_mons(self.me))==1 and len(self.me.deck)==1,
            53:self.poison_end and getattr(self,"winning_phase",None)=="checkup",54:club and main_type and weak and D.CLUB_TYPE.get(D.MASTERS.get(name))==weak,
            55:grand and all(not c.stage for c in mons),56:six and not self.damage,57:six and len(self.energy)<=3,
            59:self.self_ko and reason in ("reason.prizes","reason.noPokemon"),60:len(self.status)>=3,
            61:club and not self.trainer and not self.evolved,62:len(self.attacks)>=5,
            64:grand and not any(c.kind=="trainer" for c in cards),
            68:name in D.NEO_GRANDMASTERS and all(c.set=="base1" for c in cards),
            69:club and bool(mons) and all(c.hp<=60 for c in mons),
            87:self.encounter=="malinda_teacher" and self.deck.get(EX_CARD, 0)>0,
            88:reflection and not self.evolved,89:story_malinda and given==0,
            91:self.encounter=="mason_story" and self.place=="FfThroneRoom" and given==0,
            90:name=="Imakooky?" and self.difficulty==4,93:name==D.CHAMPION and original_starter,
            94:self.early_five,99:name=="Pink Trooper" and self.difficulty==4 and cheap(self.deck),
        }.items():
            if yes: earn(n)
        if name in D.MASTERS and original_starter:
            unique(pd,"starter_masters",name,66,8)
        if club and main_type in TYPE_COLORS:
            unique(pd,"club_types",main_type,70,len(TYPE_COLORS))
        if name in D.NEO_GRANDMASTERS and self.first and r["fresh"]:
            unique(pd,"first_neo",name,77,len(D.NEO_GRANDMASTERS))
        if grand and self.difficulty==4 and given==0:
            unique(pd,"grand_clean",name,96,len(D.GRAND_MASTERS)+len(D.NEO_GRANDMASTERS))
        if name not in D.CLUB_OF and name not in D.NEO_MASTERS and self.encounter=="optional":
            unique(pd,"optional",self.place,30,3)
        if self.difficulty>=2:
            seq=r.setdefault("streak",[])
            if name in seq: seq[:]=seq[seq.index(name)+1:]
            seq.append(name)
            set_progress(pd,73,len(seq),15)
        else:
            r["streak"]=[]
        flush()
        return self.result


def unique(pd,key,value,n,total):
    global DIRTY
    if not value: return
    values=run(pd).setdefault(key,[])
    if value not in values:
        values.append(value)
        DIRTY=True
    set_progress(pd,n,len(values),total)


def edited(pd, decks):
    global DIRTY
    seen=run(pd).setdefault("edited_decks",[])
    for d in decks:
        if d and d not in seen:
            seen.append(dict(d)); DIRTY=True
    flush()
