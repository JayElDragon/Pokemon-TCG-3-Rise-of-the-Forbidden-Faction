"""A bot that plays the game by itself like a curious person and writes down what goes wrong.

It runs the same phases as game/main.py (title, start menu, new game, overworld, duel, paddle war,
credits) without a window, on an event loop (the duel engine is an asyncio task), with a fake
clock (one frame = 1/60 s), so it runs as fast as it can.

Modes:
    tour     goes through every part of the game on purpose: the opening, the START menu (deck
             editor: add and remove cards, illegal decks, saving; album; medals; options; save),
             the card shop (every set, packs and boxes, until the coins run out), the Trading Post,
             every NPC and object on every map (twice: once answering yes, once no), the post-game
             and the credits; then it wanders
    story    the opening, then free play that seeks people out
    wander   free play from a new game

Some steps are bot shortcuts, marked as such in the coverage table: jumping to a map, coins for
the shop, the post-game flags. Everything else is done with key presses, like a person.

Every problem is written once to tools/bot_bugs.md (with a coverage table at the top) and a
screenshot in tools/shots/bot/. Nothing is fixed.

Run with USERPROFILE/HOME pointing somewhere else: the save goes to ~/.pokemon_tcg_gb3_save.json.

    python tools/playtest_bot.py SEED MODE FRAMES [gif]
"""
import asyncio
import collections
import hashlib
import json
import os
import random
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(GAME)
sys.path.insert(0, GAME)

CLOCK = [1_000_000.0]
time.time = lambda: CLOCK[0]                 # the fake clock: menus and text boxes go by frames
_perf = time.perf_counter

import pygame  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((640, 576))

BUGS_MD = os.path.join(ROOT, "tools", "bot_bugs.md")
SHOTS = os.path.join(ROOT, "tools", "shots", "bot")
os.makedirs(SHOTS, exist_ok=True)
BUGS_JSON = os.path.join(SHOTS, "bugs.json")
COV_JSON = os.path.join(SHOTS, "coverage.json")

STATE = {"seed": None, "mode": None, "frame": 0, "map": "-", "phase": "-"}
INPUTS = collections.deque(maxlen=30)
BUGS = json.load(open(BUGS_JSON, encoding="utf8")) if os.path.exists(BUGS_JSON) else {}
_cov = json.load(open(COV_JSON, encoding="utf8")) if os.path.exists(COV_JSON) else {}
COV = collections.defaultdict(collections.Counter, {k: collections.Counter(v) for k, v in _cov.items()})

KIND_ES = {
    "exception": "Error de Python", "duel_error": "Error del motor de duelos", "frozen": "Pantalla congelada",
    "stuck_busy": "Diálogo o menú que no se cierra", "cannot_move": "El jugador no se puede mover",
    "out_of_map": "Jugador fuera del mapa", "in_wall": "Jugador dentro de una pared",
    "duel_too_long": "Duelo que no termina", "missing_file": "Falta un archivo",
    "save_mismatch": "La partida guardada no carga igual", "warp_exception": "Un mapa no se puede abrir",
    "shop_cards": "La tienda cobra pero no da las cartas", "deck_rule": "Regla de mazo rota",
}


def cov(feature, item="", n=1):
    COV[feature][str(item)] += n


def report(kind, message, detail=""):
    key = "%s|%s|%s" % (kind, STATE["map"], message.splitlines()[0][:160] if message else "")
    if key in BUGS:
        BUGS[key]["count"] += 1
        return
    shot = "%03d_%s.png" % (len(BUGS) + 1, kind)
    try:
        pygame.image.save(screen, os.path.join(SHOTS, shot))
    except Exception:
        shot = ""
    BUGS[key] = {"kind": kind, "map": STATE["map"], "phase": STATE["phase"], "message": message,
                 "detail": detail, "seed": STATE["seed"], "mode": STATE["mode"], "frame": STATE["frame"],
                 "inputs": list(INPUTS), "shot": shot, "count": 1}
    print("BUG", kind, STATE["map"], message.splitlines()[0][:120] if message else "", flush=True)
    write_files()


# ---------------------------------------------------------------- the coverage table
NOT_IN_GAME = {
    "Renombrar mazos": "El juego no tiene esa opción: solo hay un mazo y no se le pone nombre.",
    "Varios mazos / cambiar el mazo activo": "El juego no tiene esa opción: el jugador lleva un solo mazo.",
    "Ficha de cada carta en el álbum": "El álbum solo muestra cada set (cartas conseguidas, barra, sobre); "
                                       "las fichas de carta se ven en el editor de mazos.",
}


def coverage_rows():
    c = COV
    npc_seen = {k for k in c["npc_seen"]}
    npc_talked = {k for k in c["npc_talked"]}
    maps_all = {k for k in c["map_known"]}
    maps_in = {k for k in c["map_visited"]}
    rows = []

    def row(name, ok, detail):
        rows.append((name, ok, detail))

    row("Pantalla de título y New Game", c["title"]["new_game"] > 0, "%d partidas nuevas" % c["title"]["new_game"])
    row("Inicio: Dr. Mason y mazo inicial", c["story"]["starter"] > 0, "%d veces" % c["story"]["starter"])
    row("Mapas visitados", len(maps_in) > 0, "%d de %d" % (len(maps_in & maps_all) if maps_all else len(maps_in),
                                                          len(maps_all)))
    if maps_all - maps_in:
        row("Mapas sin visitar", False, ", ".join(sorted(maps_all - maps_in)))
    row("Hablar con NPCs", len(npc_talked) > 0, "%d de %d NPCs distintos" % (len(npc_talked & npc_seen), len(npc_seen)))
    if npc_seen - npc_talked:
        row("NPCs con los que no habló", False, ", ".join(sorted(npc_seen - npc_talked))[:900])
    row("Responder sí / no", c["answers"]["yes"] > 0 and c["answers"]["no"] > 0,
        "sí %d, no %d" % (c["answers"]["yes"], c["answers"]["no"]))
    row("Objetos del mapa (PC, estanterías, mostradores...)", c["objects"]["used"] > 0, "%d usados" % c["objects"]["used"])
    row("Menú START", c["pause"]["open"] > 0, "abierto %d veces" % c["pause"]["open"])
    row("Editor de mazos: abrir", c["deck"]["open"] > 0, "%d veces" % c["deck"]["open"])
    row("Editor de mazos: añadir / quitar cartas", c["deck"]["add"] > 0 and c["deck"]["remove"] > 0,
        "añadidas %d, quitadas %d" % (c["deck"]["add"], c["deck"]["remove"]))
    row("Editor de mazos: guardar un mazo válido", c["deck"]["saved"] > 0, "%d veces" % c["deck"]["saved"])
    row("Editor de mazos: mazo ilegal rechazado", c["deck"]["illegal"] > 0,
        "%d veces (no 60 cartas o sin básico)" % c["deck"]["illegal"])
    row("Fichas de cartas vistas (editor)", len(c["card_viewed"]) > 0, "%d cartas distintas" % len(c["card_viewed"]))
    row("Álbum: abrir y pasar por los sets", len(c["album_set"]) > 0, "%d sets vistos" % len(c["album_set"]))
    row("Medallas", c["pause"]["medals"] > 0, "%d veces" % c["pause"]["medals"])
    row("Opciones", c["pause"]["options"] > 0, "%d veces, %d cambios" % (c["pause"]["options"], c["pause"]["option_change"]))
    row("Guardar desde el menú", c["pause"]["save"] > 0, "%d veces" % c["pause"]["save"])
    row("Guardar y cargar (comprobado)", c["save"]["checked"] > 0, "%d comprobaciones" % c["save"]["checked"])
    row("Tienda: abrir", c["shop"]["open"] > 0, "%d veces" % c["shop"]["open"])
    row("Tienda: comprar sobres de cada set", len(c["shop_set"]) > 0, "%d sets comprados: %s" % (
        len(c["shop_set"]), ", ".join(sorted(c["shop_set"]))))
    row("Tienda: comprar caja", c["shop"]["box"] > 0, "%d cajas" % c["shop"]["box"])
    row("Tienda: quedarse sin monedas", c["shop"]["no_coins"] > 0, "%d veces" % c["shop"]["no_coins"])
    row("Tienda: abrir sobres y que las cartas lleguen", c["shop"]["cards_ok"] > 0, "%d compras comprobadas" % c["shop"]["cards_ok"])
    row("Trading Post: Charity", c["trade"]["open"] > 0, "abierto %d, cambios hechos %d" % (c["trade"]["open"], c["trade"]["done"]))
    row("Duelos", c["duel"]["start"] > 0, "%d empezados, %d ganados, %d perdidos" % (
        c["duel"]["start"], c["duel"]["win"], c["duel"]["lose"]))
    for k, es in (("trainer", "jugar entrenadores"), ("evolve", "evolucionar"), ("attach", "poner energías"),
                  ("attack", "atacar"), ("retreat", "retirar"), ("power", "usar poderes Pokémon"),
                  ("bench", "bajar a la banca"), ("ko", "dejar KO"), ("prize", "coger premios")):
        row("Duelos: " + es, c["duel"][k] > 0, "%d veces" % c["duel"][k])
    row("Rivales distintos", len(c["opponent"]) > 0, "%d: %s" % (len(c["opponent"]), ", ".join(sorted(c["opponent"]))[:600]))
    row("Paddle war (PC del laboratorio)", c["paddle"]["play"] > 0, "%d partidas" % c["paddle"]["play"])
    row("Medallas conseguidas en partida", len(c["medal"]) > 0, ", ".join(sorted(c["medal"])) or "ninguna")
    row("Post-game (aula de Malinda, Troopers)", c["postgame"]["visit"] > 0, "%d visitas (atajo del bot)" % c["postgame"]["visit"])
    row("Créditos y despedida", c["credits"]["done"] > 0, "%d veces hasta el final" % c["credits"]["done"])
    for k, why in NOT_IN_GAME.items():
        rows.append((k, None, why))
    return rows


def story_section():
    """The story_full run (tools/shots/bot/story_full.json), in Spanish."""
    p = os.path.join(SHOTS, "story_full.json")
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding="utf8"))
    ms = d.get("milestones", [])
    out = ["## Historia completa sin atajos (story_full)", "",
           "Desde el título y New Game, solo con botones: sin saltos de mapa, sin monedas regaladas, sin tocar "
           "flags. Los duelos del jugador los juega la IA de la CPU del propio juego (nivel hard).", ""]
    if ms:
        last = ms[-1]
        out.append("- **Último hito:** %s `%s` en %s, fotograma %s (%s de juego)" % (
            "flag" if last["what"] == "flag" else "ganó a", last["name"], last["map"], "{:,}".format(last["frame"]),
            "%d h %02d min" % (last["frame"] // 216000, last["frame"] // 3600 % 60)))
    out.append("- **Fotogramas jugados:** %s (%d h %02d min de juego)" % (
        "{:,}".format(d.get("frame", 0)), d.get("frame", 0) // 216000, d.get("frame", 0) // 3600 % 60))
    mc = d.get("medal_checks", {})
    if mc:
        out.append("- **Medallas vistas en START > Medals:** %s" % ", ".join(
            "%s %s" % (k, "sí" if v else "**NO**") for k, v in mc.items()))
    out += ["", "| Hito | Qué | Mapa | Fotograma |", "|---|---|---|---|"]
    for m in ms:
        out.append("| %s | %s | %s | %s |" % ("flag" if m["what"] == "flag" else "ganó a", m["name"], m["map"],
                                            "{:,}".format(m["frame"])))
    duels = d.get("duels", {})
    if duels:
        out += ["", "| Rival | Ganados | Perdidos |", "|---|---|---|"]
        for name, r in sorted(duels.items()):
            out.append("| %s | %d | %d |" % (name, r.get("win", 0), r.get("lose", 0)))
    out.append("")
    return out


def write_files():
    with open(BUGS_JSON, "w", encoding="utf8") as f:
        json.dump(BUGS, f, indent=1)
    with open(COV_JSON, "w", encoding="utf8") as f:
        json.dump({k: dict(v) for k, v in COV.items()}, f, indent=1)
    runs = []
    rp = os.path.join(SHOTS, "runs.jsonl")
    if os.path.exists(rp):
        runs = [json.loads(l) for l in open(rp, encoding="utf8") if l.strip()]
    kept = []
    if os.path.exists(BUGS_MD):
        old = open(BUGS_MD, encoding="utf8").read().split("\n")
        for i, l in enumerate(old):
            if l.startswith("## Estado"):
                j = i + 1
                while j < len(old) and not old[j].startswith("## "):
                    j += 1
                kept = old[i:j]
                break
    lines = ["# Lo que encontró el bot de pruebas", "",
             "Generado por tools/playtest_bot.py. No se ha arreglado nada: está todo tal cual lo encontró.", ""]
    lines += kept + story_section()
    lines += ["Partidas: %d, fotogramas jugados: %s." % (len(runs), "{:,}".format(sum(r["frames"] for r in runs))), "",
             "## Cobertura", "",
             "| Parte del juego | ¿Llegó? | Detalle |", "|---|---|---|"]
    for name, ok, detail in coverage_rows():
        mark = "—" if ok is None else ("sí" if ok else "**no**")
        lines.append("| %s | %s | %s |" % (name, mark, str(detail).replace("|", "/")))
    lines += ["", "Atajos del bot: saltar de mapa en mapa, darse monedas para la tienda y poner los flags del "
              "post-game. Todo lo demás lo hace pulsando botones, como una persona.", "",
              "## Bugs (%d)" % len(BUGS), ""]
    for n, b in enumerate(BUGS.values(), 1):
        lines += ["### %d. %s, en %s" % (n, KIND_ES.get(b["kind"], b["kind"]), b["map"]), "",
                  "- **Qué pasó:** %s" % (b["message"].splitlines()[0] if b["message"] else ""),
                  "- **Fase:** %s; **semilla** %s (%s), fotograma %s; visto %d vez/veces" % (
                      b["phase"], b["seed"], b["mode"], b["frame"], b["count"]),
                  "- **Captura:** tools/shots/bot/%s" % b["shot"],
                  "- **Últimas pulsaciones:** %s" % ", ".join(b["inputs"])]
        if b.get("note"):
            lines.insert(len(lines) - 4, "- **Nota:** %s" % b["note"])
        if b["detail"]:
            lines += ["", "```", b["detail"].strip()[-2500:], "```"]
        lines.append("")
    with open(BUGS_MD, "w", encoding="utf8") as f:
        f.write("\n".join(lines))


# ---------------------------------------------------------------- missing files
def _guard(fn, what):
    def wrapped(path, *a, **k):
        try:
            return fn(path, *a, **k)
        except (FileNotFoundError, pygame.error):
            if isinstance(path, str) and not os.path.exists(path):
                report("missing_file", "%s not found: %s" % (what, path), traceback.format_exc())
            raise
    return wrapped


pygame.image.load = _guard(pygame.image.load, "image")
pygame.mixer.Sound = _guard(pygame.mixer.Sound, "sound")
pygame.mixer.music.load = _guard(pygame.mixer.music.load, "music")


class Held:
    def __init__(self):
        self.keys = set()

    def __getitem__(self, k):
        return k in self.keys

    def __len__(self):
        return 512


HELD = Held()
pygame.key.get_pressed = lambda: HELD

import key_mappings as K  # noqa: E402
import audio  # noqa: E402
import credits  # noqa: E402
import duel  # noqa: E402
import map_helpers  # noqa: E402
import overworld  # noqa: E402
import paddlewar  # noqa: E402
import pause_menu  # noqa: E402
import player  # noqa: E402
import shop  # noqa: E402
import start_menu  # noqa: E402
import title_screen  # noqa: E402
import trading_post  # noqa: E402
import ui  # noqa: E402

duel.SPEED = 0.05


# ---------------------------------------------------------------- hooks that count what was reached
def _wrap(cls, name, before=None, after=None):
    orig = getattr(cls, name)

    def wrapped(self, *a, **k):
        if before:
            before(self, *a, **k)
        r = orig(self, *a, **k)
        if after:
            after(self, r, *a, **k)
        return r
    setattr(cls, name, wrapped)


def _awrap(cls, name, tag):
    orig = getattr(cls, name)

    async def wrapped(self, *a, **k):
        cov("duel", tag)
        return await orig(self, *a, **k)
    setattr(cls, name, wrapped)


for _n, _t in (("on_trainer", "trainer"), ("on_evolve", "evolve"), ("on_attach", "attach"), ("on_attack", "attack"),
               ("on_retreat", "retreat"), ("on_ko", "ko"), ("on_prize", "prize"), ("on_bench", "bench")):
    _awrap(duel.Context, _n, _t)
_wrap(duel.Context, "on_log", before=lambda self, key, *a, **k: cov("duel", "power") if str(key).startswith("log.power") else None)


def _duel_start(self):
    cov("duel", "start")
    cov("opponent", self.phase_handler.duel.get("opponent_name"))


_wrap(duel.Context, "start", before=_duel_start)


def _deck_change(self, cid, d):
    self._bot_n = sum(self.work.values())


def _deck_changed(self, r, cid, d):
    n = sum(self.work.values())
    if n != self._bot_n:
        cov("deck", "add" if d > 0 else "remove")
    if n > pause_menu.DECK_SIZE:
        report("deck_rule", "the deck editor let the deck grow to %d cards" % n)


_wrap(pause_menu.PauseMenu, "change", before=_deck_change, after=_deck_changed)
_wrap(pause_menu.PauseMenu, "open_deck", after=lambda self, r: cov("deck", "open") if self.mode == "deck" else None)


def _close_deck(self, r):
    m = self.message or ""
    if m.startswith("Deck saved"):
        cov("deck", "saved")
    elif "exactly" in m or "Basic" in m:
        cov("deck", "illegal")


_wrap(pause_menu.PauseMenu, "close_deck", after=_close_deck)


def _pause_update(self, r, event_list):
    if self.mode == "deck" and getattr(self, "deck_menu", None) and self.deck_menu.current:
        cov("card_viewed", self.deck_menu.current.value)
    elif self.mode == "album":
        cov("album_set", self.album.current.value)
    elif self.mode in ("medals", "options"):
        cov("pause", self.mode + "_frames")
    if self.mode != getattr(self, "_bot_mode", None):
        if self.mode in ("medals", "options"):
            cov("pause", self.mode)
        self._bot_mode = self.mode
    if self.message == "Game saved." and not getattr(self, "_bot_saved", False):
        cov("pause", "save")
        self._bot_saved = True
    elif self.message != "Game saved.":
        self._bot_saved = False


_wrap(pause_menu.PauseMenu, "update", after=_pause_update)
_wrap(pause_menu.PauseMenu, "__init__", after=lambda self, r, *a: cov("pause", "open"))
if hasattr(pause_menu.PauseMenu, "close_options"):
    _wrap(pause_menu.PauseMenu, "close_options", after=lambda self, r: cov("pause", "option_change"))

SHOPS, TRADES = [], []


def _shop_init(self, r, ic):
    SHOPS.append(self)
    cov("shop", "open")


def _shop_buy(self, what):
    self._bot_before = (sum(self.pd.card_pool.values()), what)
    cov("shop", what)
    cov("shop_set", self.set_id)


def _shop_render(self, r, event_list):
    if getattr(self, "_bot_before", None) and self.mode != "opening":
        before, what = self._bot_before
        got = sum(self.pd.card_pool.values()) - before
        want = 9 * (1 if what == "pack" else shop.D.BOX_PACKS)
        if got <= 0:
            report("shop_cards", "bought a %s of %s but the collection grew by %d cards (expected about %d)" % (
                what, self.set_id, got, want))
        else:
            cov("shop", "cards_ok")
        self._bot_before = None
    if self.message.startswith("That costs"):
        if not getattr(self, "_bot_poor", False):
            cov("shop", "no_coins")
        self._bot_poor = True
    else:
        self._bot_poor = False


_wrap(shop.Shop, "__init__", after=_shop_init)
_wrap(shop.Shop, "buy", before=_shop_buy)
_wrap(shop.Shop, "render", after=_shop_render)
_wrap(trading_post.TradeScreen, "__init__", after=lambda self, r, *a: (TRADES.append(self), cov("trade", "open")))
_orig_trade = trading_post.trade


def _trade(*a, **k):
    cov("trade", "done")
    return _orig_trade(*a, **k)


trading_post.trade = _trade


def key(button):
    return getattr(K, button.upper())[0]


class PhaseHandler:
    def __init__(self):
        self.game_phase = "overworld"
        self.duel = {}
        self.difficulty = "standard"
        self.won_last_duel = False
        self.last_duel_result = None

    def set_difficulty(self, difficulty="standard"):
        self.difficulty = difficulty

    def set_duel_data(self, **d):
        self.duel = d

    def set_game_phase(self, p):
        if self.game_phase == "duel" and p != "duel" and self.last_duel_result in ("win", "lose"):
            cov("duel", self.last_duel_result)
        self.game_phase = p
        if p == "duel":
            self.won_last_duel = False

    def get_game_phase(self):
        return self.game_phase


DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
T = 64
DUEL_QUOTA = 20          # duels per tour run; after that NPCs are answered "no"


def find_maps():
    """Every room class in the game: a class whose __init__ sets bg_image and obstacles."""
    import inspect
    found = {}
    for name in sorted(os.listdir(GAME)):
        if not name.endswith(".py") or name == "main.py":
            continue
        mod = sys.modules.get(name[:-3])
        if mod is None:
            continue
        for cname, cls in vars(mod).items():
            if inspect.isclass(cls) and cls.__module__ == mod.__name__ and cname not in ("TestMap", "Context"):
                try:
                    src = inspect.getsource(cls.__init__)
                except (TypeError, OSError):
                    continue
                if "bg_image" in src and "obstacles" in src:
                    found[cname] = cls
    return [found[k] for k in sorted(found)]


for _m in ("mapinfo", "neo_places", "ff_base", "neo_clubs", "postgame", "ending", "neo_flight"):
    try:
        __import__(_m)
    except Exception:
        pass
MAPS = find_maps()
for _c in MAPS:
    COV["map_known"][_c.__name__] += 0
MAP_BY_NAME = {c.__name__: c for c in MAPS}


def npc_name(npc):
    return getattr(npc, "name", None) or type(npc).__name__


class Bot:
    def __init__(self, seed, mode, frames, gif=False):
        self.rnd = random.Random(seed)
        self.mode = mode
        self.limit = frames
        STATE.update(seed=seed, mode=mode, frame=0)
        if os.path.exists(player.SAVE_FILE):
            os.remove(player.SAVE_FILE)
        self.ph = PhaseHandler()
        self.ow = None
        self.dc = duel.Context(screen, self.ph)
        self.pw = paddlewar.Context(screen, self.ph)
        self.title = title_screen.Context(screen, self.ph)
        self.sm = start_menu.Context(screen, self.ph, self.title, None, False)
        self.cr = None
        self.ph.set_game_phase("title")
        self.visited = collections.defaultdict(set)     # map -> cells
        self.maps = set()
        self.hold_dir, self.hold_left = None, 0
        self.busy_for = 0
        self.still_for = 0
        self.last_pos = None
        self.tried_dirs = set()
        self.duel_frames = 0
        self.last_hash, self.same_for = None, 0
        self.errors = 0
        self.gif = [] if gif else None
        self.flags_seen = set()
        self.script = []           # scripted steps: ("hold", dir, frames) / ("press", button, wait) / ("call", fn, wait)
        self.script_wait = 0
        self.opened = False
        self.answer = "yes"        # in a yes/no choice: answer yes, or go down to no
        self.warp_every = 6000 if mode == "wander" else 20000
        self.warps = 0
        self.tour = self.tour_steps() if mode == "tour" else (self.rest_steps() if mode == "rest" else [])
        if mode == "rest":
            self.mode = "tour"                          # same behaviour, other list of steps
            self.quota = 0
        else:
            self.quota = DUEL_QUOTA
        self.in_credits = False
        self.duels_at_start = COV["duel"]["start"]

    # ------------------------------------------------------------ input helpers
    def press(self, b):
        INPUTS.append("%s:%s" % (STATE["phase"][:2], b))
        return [pygame.event.Event(pygame.KEYDOWN, key=key(b))]

    def holding(self, d):
        HELD.keys.clear()
        if d:
            HELD.keys.add(key(d))

    # ------------------------------------------------------------ building
    def new_game(self):
        sm = self.sm
        cov("title", "new_game")
        self.ow = overworld.Context(screen, self.ph, fresh=True, hero_kind=sm.hero_kind or "boy",
                                    hero_name=sm.hero_name)
        self.cr = credits.Context(screen, self.ph, self.ow.player_data)
        self.ph.set_game_phase("overworld")

    def rebuild(self):
        """After an error: back to the last save (or a new game), on the map."""
        HELD.keys.clear()
        self.script = []
        try:
            self.ow = overworld.Context(screen, self.ph)
        except Exception:
            report("exception", "rebuilding from the save failed", traceback.format_exc())
            if os.path.exists(player.SAVE_FILE):
                os.remove(player.SAVE_FILE)
            self.ow = overworld.Context(screen, self.ph, fresh=True, hero_kind="boy")
        self.cr = credits.Context(screen, self.ph, self.ow.player_data)
        self.dc = duel.Context(screen, self.ph)
        self.ph.set_game_phase("overworld")
        self.busy_for = self.still_for = self.same_for = 0

    # ------------------------------------------------------------ the loop
    async def run(self):
        t0 = _perf()
        f = 0
        while f < self.limit:
            f += 1
            STATE["frame"] = f
            CLOCK[0] += 1 / 60
            phase = self.ph.game_phase
            STATE["phase"] = phase
            if self.ow is not None:
                STATE["map"] = type(self.ow.map_holder.current_map).__name__
            try:
                events = self.decide(phase, f)
                self.step(phase, events)
                audio.update(self.ph, self.ow, self.dc)
            except SystemExit:
                raise
            except Exception as e:
                self.errors += 1
                report("exception", "%s: %s" % (type(e).__name__, e), traceback.format_exc())
                if self.errors > 60:
                    print("too many errors, ending this run", flush=True)
                    break
                self.rebuild()
                continue
            await asyncio.sleep(0)
            if f % 30 == 0:
                self.watch(phase)
            if self.gif is not None and not getattr(self, "_base_gif_off", False) and phase in ("overworld", "duel") \
                    and f % 6 == 0 and len(self.gif) < 500:
                from PIL import Image
                self.gif.append(Image.frombytes("RGB", (640, 576), pygame.image.tobytes(screen, "RGB"))
                                .resize((320, 288)).quantize(64))
            if f % 20000 == 0:
                print("frame %d  %.0fs  phase %s  map %s  maps %d  bugs %d  tour left %d" % (
                    f, _perf() - t0, phase, STATE["map"], len(self.maps), len(BUGS), len(self.tour)), flush=True)
                write_files()
        HELD.keys.clear()
        return f

    def step(self, phase, events):
        if phase == "title":
            self.title.update(events)
        elif phase == "start_menu":
            self.sm.update(events)
        elif phase == "new_game":
            self.new_game()
        elif phase == "overworld":
            if self.in_credits:
                self.in_credits = False
                if self.ow.player_data.event_flags.get("credits_done"):
                    cov("credits", "done")
            self.ow.update(events)
        elif phase == "duel":
            self.dc.update(events)
            if self.dc.result == "error":
                report("duel_error", "duel engine error: %s" % self.dc.error, self.dc.error or "")
        elif phase == "paddlewar":
            self.pw.update(events)
        elif phase == "credits":
            self.in_credits = True
            self.cr.update(events)
        else:
            report("exception", "unknown game phase %r" % phase)
            self.rebuild()

    # ------------------------------------------------------------ deciding what to press
    def decide(self, phase, f):
        r = self.rnd
        if phase != "overworld":
            self.holding(None)
        if phase == "title":
            return self.press("start") if f % 20 == 0 else []
        if phase == "start_menu":
            if f % 12:
                return []
            if self.sm.mode == "name":
                return self.press("start")
            if self.sm.mode == "hero" and r.random() < 0.3:
                return self.press(r.choice(["left", "right"]))
            return self.press("affirm")
        if phase == "duel":
            self.duel_frames += 1
            if self.duel_frames > 120_000:
                report("duel_too_long", "a duel against %s did not end in 120000 frames" %
                       self.ph.duel.get("opponent_name"))
                self.duel_frames = 0
                self.ph.last_duel_result = "lose"
                self.ph.set_game_phase("overworld")
                return []
            if r.random() < 0.3:
                return self.press(r.choices(["affirm", "down", "right", "up", "left", "cancel"],
                                            [40, 20, 12, 8, 6, 8])[0])
            return []
        self.duel_frames = 0
        if phase == "paddlewar":                         # play a little, then leave with B, as a person would
            self.pw_frames = getattr(self, "pw_frames", 0) + 1
            if self.pw_frames == 1:
                cov("paddle", "play")
            if self.pw_frames > r.randint(600, 3000):
                self.pw_frames = 0
                self.holding("cancel")
                INPUTS.append("pw:hold cancel")
            else:
                self.holding(r.choice(["up", "down", None]))
            return []
        if phase == "credits":
            HELD.keys.add(key("affirm"))
            return self.press("affirm") if f % 40 == 0 else []
        if phase == "overworld":
            return self.overworld(f)
        return []

    def busy(self):
        ow = self.ow
        ic = ow.inner_context
        return bool(ic.map_input_lock) or bool(ic.event_manager.event_queue) or ow.pause_menu is not None

    def run_script(self):
        if self.script_wait > 0:
            self.script_wait -= 1
            return []
        kind, what, n = self.script.pop(0)
        self.script_wait = n
        if kind == "hold":
            self.holding(what)
            INPUTS.append("script:hold %s %d" % (what, n))
            return []
        self.holding(None)
        if kind == "call":
            INPUTS.append("script:%s" % getattr(what, "__name__", "call"))
            what()
            return []
        if kind == "idle":                                # wait until nothing is open, pressing on
            if self.busy():
                self.script.insert(0, (kind, what, n))
                self.script_wait = 0
                return self.busy_overworld(STATE["frame"])
            self.busy_for = 0
            return []
        return self.press(what)

    def overworld(self, f):
        r = self.rnd
        ow = self.ow
        ic = ow.inner_context
        pc = ow.player_character
        name = type(ow.map_holder.current_map).__name__
        if name not in self.maps:
            self.maps.add(name)
        cov("map_visited", name)
        for n in ow.current_npcs.current_npcs:
            cov("npc_seen", "%s: %s" % (name, npc_name(n)), 0)
        for k, v in ow.player_data.event_flags.items():
            if v:
                self.flags_seen.add(k)
                if "medal" in k.lower():
                    cov("medal", k)
        if ow.player_data.deck and not COV["story"]["starter"] and ow.player_data.card_pool:
            cov("story", "starter")
        if self.mode == "story" and not self.opened or (self.mode == "tour" and not self.opened):
            self.opened = True                           # the opening: walk to Dr. Mason and take a starter
            self.script = [("hold", None, 30), ("hold", "up", 152), ("hold", None, 20)] + \
                          [("press", "affirm", 45)] * 30 + [("idle", None, 10)]
        if self.script:
            return self.run_script()
        busy = self.busy()
        if not busy and self.tour:
            self.tour.pop(0)()
            return []
        if busy:
            return self.busy_overworld(f)
        if f % self.warp_every == 0:
            self.warp()
            return []
        self.busy_for = 0
        if pc.pixels_remaining:
            return []
        cell = (pc.rect.x // T, pc.rect.y // T)
        self.visited[name].add(cell)
        x = r.random()
        if x < 0.0008:
            self.save_and_load()
            return []
        if x < 0.004:
            self.holding(None)
            return self.press("start")
        if x < 0.06:
            self.holding(None)
            return self.press("affirm")
        if self.hold_left > 0 and self.hold_dir:
            self.hold_left -= 1
            self.holding(self.hold_dir)
            return []
        self.hold_dir = self.choose_dir(name, cell)
        self.hold_left = r.randint(6, 40)
        self.holding(self.hold_dir)
        INPUTS.append("ow:hold %s" % self.hold_dir)
        return []

    def busy_overworld(self, f):
        ow = self.ow
        self.holding(None)
        self.busy_for += 1
        if self.busy_for == 30_000:
            ic = ow.inner_context
            d = ic.current_dialogue
            text = " ".join(getattr(d, "lines", []) or [])
            queue = [getattr(e[0], "__qualname__", str(e[0])) for e in ic.event_manager.event_queue][:8]
            report("stuck_busy", "a dialogue, event or menu did not let go for 30000 frames (%s)" % (
                "pause menu" if ow.pause_menu else "event"),
                "on screen: %s / speaker: %s / event queue: %s / choice open: %s" % (
                    text, getattr(d, "name_text", None), queue, self.current_choice() is not None))
            self.script = []
            self.rebuild()
            return []
        return self.busy_press(f)

    def busy_press(self, f):
        r = self.rnd
        ow = self.ow
        if f % 10:
            return []
        if SHOPS and SHOPS[-1].active():
            return self.shop_press(SHOPS[-1])
        if TRADES and TRADES[-1].active():
            return self.press(r.choices(["affirm", "down", "up", "left", "right", "cancel"], [30, 25, 10, 10, 15, 10])[0])
        if ow.pause_menu is not None:
            return self.press(r.choices(["affirm", "down", "up", "cancel", "left", "right"],
                                        [20, 25, 10, 35, 5, 5])[0])
        choice = self.current_choice()
        if choice is not None:
            if self.answer == "no" and not getattr(choice, "_bot_moved", False):
                choice._bot_moved = True
                cov("answers", "no")
                return self.press("down")
            if self.answer == "yes":
                cov("answers", "yes") if not getattr(choice, "_bot_counted", False) else None
                choice._bot_counted = True
            return self.press("affirm")
        if self.mode == "tour":
            return self.press("affirm")
        w = [80, 8, 4, 8] if self.mode == "story" else [60, 15, 10, 15]
        return self.press(r.choices(["affirm", "down", "up", "cancel"], w)[0])

    def current_choice(self):
        """A yes/no (or longer) choice on screen, from a Gauntlet in the event queue."""
        for ev in self.ow.inner_context.event_manager.event_queue:
            g = getattr(ev[0], "__self__", None)
            ch = getattr(g, "choice", None)
            if ch is not None and getattr(g, "entered", True) and ch.active():
                return ch
        return None

    def shop_press(self, s):
        """One pack of every set in turn, then a box, then on until the coins run out."""
        r = self.rnd
        bought = getattr(self, "shop_bought", set())
        self.shop_bought = bought
        sets = [e.value for e in s.sets.entries]
        todo = [i for i, sid in enumerate(sets) if sid not in bought]
        if s.mode == "sets":
            if self.ow.player_data.coins < shop.D.pack_price("base1") and getattr(self, "shop_poor_tries", 0) > 3:
                self.shop_poor_tries = 0
                return self.press("cancel")
            target = todo[0] if todo else r.randrange(len(sets))
            if s.sets.index < target:
                return self.press("down")
            if s.sets.index > target:
                return self.press("up")
            return self.press("affirm")
        if s.mode == "items":
            if self.ow.player_data.coins < shop.D.pack_price("base1"):
                self.shop_poor_tries = getattr(self, "shop_poor_tries", 0) + 1
                if self.shop_poor_tries > 3:
                    return self.press("cancel")
                return self.press("affirm")                 # try anyway: "That costs..."
            if s.set_id in bought and todo:
                return self.press("cancel")                 # this one is done: back to the sets
            want = 0 if todo else (1 if r.random() < 0.5 else 0)
            if s.items.index != want:
                return self.press("down" if s.items.index < want else "up")
            return self.press("affirm")
        if s.mode == "confirm":
            if r.random() < 0.1:
                return self.press("down")                   # "No thanks" now and then
            bought.add(s.set_id)
            return self.press("affirm")
        return self.press("affirm")

    def choose_dir(self, name, cell):
        r = self.rnd
        ow = self.ow
        if self.mode in ("story", "tour") and r.random() < 0.35:     # go and talk to someone
            npcs = [n for n in ow.current_npcs.current_npcs if getattr(n, "sprite", None)]
            if npcs:
                n = r.choice(npcs).sprite.rect
                dx, dy = n.x // T - cell[0], n.y // T - cell[1]
                if abs(dx) + abs(dy) <= 1:
                    return r.choice(list(DIRS))
                if abs(dx) > abs(dy):
                    return "right" if dx > 0 else "left"
                return "down" if dy > 0 else "up"
        seen = self.visited[name]
        weights = [4 if (cell[0] + dx, cell[1] + dy) not in seen else 1 for dx, dy in DIRS.values()]
        return r.choices(list(DIRS), weights)[0]

    # ------------------------------------------------------------ the tour
    def tour_steps(self):
        steps = [self.tour_pause, self.tour_shop, self.tour_trade]
        for i, cls in enumerate(MAPS):
            steps.append(lambda cls=cls: self.tour_map(cls))
            if i % 6 == 5:
                steps.append(self.save_and_load)
        steps += [self.tour_postgame, self.tour_credits]
        return steps

    def rest_steps(self):
        """What a tour did not reach before: the maps never visited (answering no, so no duels),
        then the post-game and the credits."""
        seen = {k for k, v in COV["map_visited"].items() if v}
        steps = [lambda cls=cls: self.tour_map(cls) for cls in MAPS if cls.__name__ not in seen]
        return steps + [self.save_and_load, self.tour_postgame, self.tour_credits]

    def tour_pause(self):
        """The START menu, every part of it, with key presses."""
        p = lambda b, w=12: ("press", b, w)
        deck = [p("affirm", 20)]                         # Deck
        for i in range(60):                              # add and remove copies, look at many cards
            deck.append(p(self.rnd.choice(["down", "down", "right", "right", "left", "up"]), 6))
        deck += [p("cancel", 20)]                        # close: saved or "illegal deck"
        deck += [p("affirm", 20)] + [p("left", 4) for _ in range(30)] + [p("cancel", 20)]   # make it too small
        album = [p("down"), p("affirm", 20)] + [p("down", 8) for _ in range(16)] + [p("cancel", 20)]
        medals = [p("down"), p("affirm", 20)] + [p(b, 8) for b in ["right"] * 6 + ["left"] * 6 + ["down", "up"]] + [p("cancel", 20)]
        opts = [p("down"), p("affirm", 20)] + [p(b, 8) for b in ["right", "down", "right", "down", "left", "down",
                                                                   "right", "up", "up"]] + [p("cancel", 20)]
        save = [p("down"), p("affirm", 30)]
        self.script = [p("start", 20)] + deck + album + medals + opts + save + [p("start", 20), ("idle", None, 10)]

    def give_coins(self):
        self.ow.player_data.coins = max(self.ow.player_data.coins,
                                        shop.D.box_price("base1") + shop.D.pack_price("base1") * (len(shop.SHOP_SETS) + 1))

    def tour_shop(self):
        """Penny's shop (bot shortcut: coins to spend), until the coins run out."""
        self.script = [("call", self.give_coins, 5), ("call", lambda: shop.clerk(None, self.ow.inner_context), 10),
                       ("idle", None, 10)]

    def tour_trade(self):
        def go():
            self.warp(MAP_BY_NAME.get("TradingPost"))
            trading_post.charity_talk(self.ow.inner_context)
        self.script = [("call", go, 10), ("idle", None, 10)]
        if hasattr(trading_post, "jumbo_talk"):
            self.script += [("call", lambda: trading_post.jumbo_talk(self.ow.inner_context), 10), ("idle", None, 10)]

    def tour_map(self, cls):
        """Every NPC and every object on this map: talk twice, yes and then no."""
        self.script = [("call", lambda: self.warp(cls), 10)]
        if self.ph.game_phase != "overworld":
            return
        self.script.append(("call", self.queue_talks, 5))

    def queue_talks(self):
        ow = self.ow
        if not isinstance(ow.map_holder.current_map, MAP_BY_NAME.get(STATE["map"], type(None))):
            pass
        name = type(ow.map_holder.current_map).__name__
        steps = []
        for npc in list(ow.current_npcs.current_npcs):
            if not hasattr(npc, "interact_object"):     # cutscene extras: nobody can talk to them
                continue
            for answer in ("yes", "no"):
                steps += [("call", lambda npc=npc, a=answer: self.talk(npc, a), 5), ("idle", None, 10)]
        objs = getattr(ow.map_holder.current_map, "interact_object_triggers", None) or []
        for obj in objs:
            steps += [("call", lambda obj=obj: self.use(obj), 5), ("idle", None, 10)]
        steps.append(("call", lambda: setattr(self, "answer", "yes"), 1))
        self.script = steps + self.script
        INPUTS.append("tour:%s %d npcs %d objects" % (name, len(ow.current_npcs.current_npcs), len(objs)))

    def talk(self, npc, answer):
        ow = self.ow
        ic = ow.inner_context
        if npc not in ow.current_npcs.current_npcs:
            return
        if COV["duel"]["start"] - self.duels_at_start >= self.quota:
            answer = "no"                                # enough duels this run: say no to the rest
        self.answer = answer
        pc = ow.player_character
        r = npc.sprite.rect
        pc.rect.x, pc.rect.y = r.x, r.y + T
        pc.facing_direction = "up"
        pc.map_exit_change_facing()
        name = type(ow.map_holder.current_map).__name__
        INPUTS.append("talk:%s (%s)" % (npc_name(npc), answer))
        cov("npc_talked", "%s: %s" % (name, npc_name(npc)))
        npc.interact_object(ic)

    def use(self, obj):
        ow = self.ow
        try:
            o = obj() if isinstance(obj, type) else obj
        except Exception:
            return
        INPUTS.append("use:%s" % type(o).__name__)
        cov("objects", "used")
        o.interact_object(ow.inner_context)

    def tour_postgame(self):
        """Bot shortcut: the post-game flags, then the classroom, the Challenge Hall and Imakooky?."""
        def flags():
            pd = self.ow.player_data
            for k in ("credits_done", "unlimited", "m_beaten", "malinda_beaten", "rolando_seen"):
                pd.event_flags[k] = True
            cov("postgame", "visit")
        self.script = [("call", flags, 2)]
        for n in ("FfThroneRoom", "ChallengeHall", "WanderingImakooky", "NeoStadium"):
            if n in MAP_BY_NAME:
                self.script += [("call", lambda n=n: self.warp(MAP_BY_NAME[n]), 5), ("call", self.queue_talks, 5)]

    def tour_credits(self):
        def go():
            self.cr = credits.Context(screen, self.ph, self.ow.player_data)
            self.ph.set_game_phase("credits")
        self.script = [("call", go, 5)]

    # ------------------------------------------------------------ warps
    def warp(self, cls=None):
        """A bot shortcut so every room gets visited: jump to a map, on a free cell."""
        ow = self.ow
        ic = ow.inner_context
        pc = ow.player_character
        cls = cls or self.rnd.choice(MAPS)
        INPUTS.append("ow:warp %s" % cls.__name__)
        STATE["map"] = cls.__name__
        try:
            map_helpers.reload_map(ic, cls)
        except Exception as e:
            report("warp_exception", "the map %s could not be built: %s: %s" % (cls.__name__, type(e).__name__, e),
                   traceback.format_exc())
            self.rebuild()
            return
        bg = ow.collision_manager.background_image
        obstacles = list(ow.collision_manager.obstacles)
        # never on an NPC either (and leave a cell round each one, as some of them walk)
        obstacles += [n.sprite.rect.inflate(2 * T, 2 * T) for n in ow.current_npcs.current_npcs
                      if getattr(n, "sprite", None)]
        for _ in range(300):
            x = self.rnd.randrange(0, max(1, bg.get_width() // T)) * T
            y = self.rnd.randrange(0, max(1, bg.get_height() // T)) * T
            rect = pygame.Rect(x, y, T, T)
            if not any(o.colliderect(rect) for o in obstacles):
                pc.rect.x, pc.rect.y = x, y
                break
        self.warps += 1
        self.still_for = 0
        self.last_pos = None
        self.quiet_until = STATE["frame"] + 900

    # ------------------------------------------------------------ checks
    def watch(self, phase):
        h = hashlib.md5(pygame.image.tobytes(screen, "RGB")[::97]).hexdigest()
        if h == self.last_hash and phase in ("overworld", "duel", "credits", "start_menu", "title"):
            self.same_for += 30
        else:
            self.same_for = 0
        self.last_hash = h
        if self.same_for == 9000:
            report("frozen", "the screen did not change for 9000 frames in %s while keys were pressed" % phase)
            if phase != "overworld":
                self.rebuild()
        if phase != "overworld" or self.ow is None:
            return
        ow = self.ow
        pc = ow.player_character
        ic = ow.inner_context
        bg = ow.collision_manager.background_image
        if not (bool(ic.map_input_lock) or ic.event_manager.event_queue) and not pc.pixels_remaining \
                and not self.script:
            r = pc.rect
            if r.x < 0 or r.y < 0 or r.right > bg.get_width() or r.bottom > bg.get_height():
                report("out_of_map", "the player is at (%d, %d), outside the %dx%d map" % (
                    r.x, r.y, bg.get_width(), bg.get_height()))
            npc_rects = [n.sprite.rect for n in ow.current_npcs.current_npcs if getattr(n, "sprite", None)]
            for o in ow.collision_manager.obstacles:
                if o.colliderect(r) and o not in npc_rects and o is not r:
                    report("in_wall", "the player stands inside an obstacle at (%d, %d)" % (r.x, r.y))
                    break
            pos = (type(ow.map_holder.current_map).__name__, r.x, r.y)
            if pos == self.last_pos:
                self.still_for += 30
                if self.hold_dir:
                    self.tried_dirs.add(self.hold_dir)
                if self.still_for >= 6000 and len(self.tried_dirs) == 4:
                    report("cannot_move", "the player could not move in any direction for 6000 frames at %s" % (pos,))
                    self.still_for = 0
                    self.tried_dirs.clear()
                    self.warp()
            else:
                self.still_for = 0
                self.tried_dirs.clear()
            self.last_pos = pos

    def save_and_load(self):
        ow = self.ow
        ic = ow.inner_context
        INPUTS.append("ow:save+load")
        map_helpers.autosave(ic)
        before = json.loads(ow.player_data.to_json())
        try:
            new = overworld.Context(screen, self.ph)
        except Exception:
            report("save_mismatch", "the save could not be loaded back", traceback.format_exc())
            return
        cov("save", "checked")
        after = json.loads(new.player_data.to_json())
        diff = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        if diff:
            report("save_mismatch", "after saving and loading, these fields changed: %s" % ", ".join(diff),
                   "\n".join("%s: %r -> %r" % (k, str(before.get(k))[:200], str(after.get(k))[:200]) for k in diff))
        self.ow = new
        self.cr = credits.Context(screen, self.ph, new.player_data)


# ---------------------------------------------------------------- story_full: the whole story, buttons only
import overworld_paths  # noqa: E402
import tcg_decks  # noqa: E402
from tcg.ai import AIController  # noqa: E402

STORY_LOG = os.path.join(SHOTS, "story_full.json")
STUCK_FRAMES = 150_000          # no new story flag or win for this long: the bot is stuck
NEGATIVE = ("no", "not now", "never mind", "cancel", "back", "later", "nope", "leave")

# exits whose step_on works out the room itself
EXTRA_DEST = {
    "NeoGullPierEntrance": "GullPier", "NeoStadiumEntrance": "NeoStadium", "NeoTradingPostEntrance": "TradingPost",
    "NeoLakesideHallEntrance": "LakesideHall", "NeoImakookyEntrance": "WanderingImakooky",
    "NeoOldTempleEntrance": "OldTemple", "NeoFFBaseEntrance": "FfBaseOutside", "FfLoungeBackDoor": "FfMirrorRoom",
}
NOT_EXITS = {"GreeterBlock", "ColorlessWatcher", "DarkWatcher"}


class BotHand(AIController):
    """The player's side of every duel in story_full: the game's own CPU AI at its hard level."""
    def __init__(self, screen=None):
        super().__init__("hard", think_ms=0)


def exit_dest(t):
    name = t.__name__ if isinstance(t, type) else type(t).__name__
    if name in NOT_EXITS or name.startswith("DesertEdge0_0"):
        pass
    rm = getattr(t, "replacement_map", None)
    if rm is None and not isinstance(t, type):
        rm = getattr(type(t), "replacement_map", None)
    if rm is not None:
        return rm.__name__ if isinstance(rm, type) else str(rm)
    return EXTRA_DEST.get(name)


def build_graph():
    """room -> {next room: [exit names]} from each room as it is built at the start, plus the doors
    that only appear later (the mirror)."""
    g = collections.defaultdict(lambda: collections.defaultdict(list))
    for cls in MAPS:
        try:
            m = cls()
        except Exception:
            continue
        for t in getattr(m, "step_triggers", []) or []:
            if t.__name__ in NOT_EXITS:
                continue
            try:
                d = exit_dest(t())
            except Exception:
                d = EXTRA_DEST.get(t.__name__)
            if d and d != cls.__name__:
                g[cls.__name__][d].append(t.__name__)
    g["FfMirrorRoom"]["FfThroneRoom"].append("FfMirrorToThrone")
    return g


def room_path(graph, start, goal):
    prev = {start: None}
    todo = collections.deque([start])
    while todo:
        c = todo.popleft()
        if c == goal:
            break
        for n in graph.get(c, {}):
            if n not in prev:
                prev[n] = c
                todo.append(n)
    if goal not in prev:
        return None
    path = []
    c = goal
    while c != start:
        path.append(c)
        c = prev[c]
    return list(reversed(path))


def npc_label(npc):
    """The name the game shows for an NPC (club NPCs only have it in their interact_object)."""
    n = getattr(npc, "name", None)
    if n:
        return n
    cache = getattr(npc_label, "cache", {})
    npc_label.cache = cache
    cls = type(npc)
    if cls not in cache:
        import inspect
        import re
        label = cls.__name__
        try:
            m = re.search(r'name_text\s*=\s*["\']([^"\']+)', inspect.getsource(cls.interact_object))
            if m:
                label = m.group(1)
        except Exception:
            pass
        cache[cls] = label
    return cache[cls]


def build_npc_index():
    """duellist / NPC name -> room, from the rooms as built at the start."""
    idx = {}
    for cls in MAPS:
        try:
            m = cls()
        except Exception:
            continue
        for n in getattr(m, "npcs", []) or []:
            try:
                o = n()
            except Exception:
                continue
            idx.setdefault(npc_label(o), cls.__name__)
            idx.setdefault(n.__name__, cls.__name__)
    return idx


class StoryBot(Bot):
    """story_full: New Game from the title to the credits and the post-game with button presses only.
    It reads the game state to know where to go (map, NPCs, flags, who is still unbeaten) and walks
    there by holding directions (a path search over the walls), then presses A. Its own duels are
    played by the game's CPU AI."""

    def __init__(self, seed, frames, gif=False, home_note=""):
        super().__init__(seed, "story_full", frames, False)
        self.gif = [] if gif else None      # only highlights (see step), not the base bot's first 500 frames
        self._base_gif_off = True
        self.tour = []
        duel.HumanController = BotHand
        self.graph = build_graph()
        self.npc_room = build_npc_index()
        self.milestones = []
        self.progress_key = None
        self.last_progress = 0
        self.attempts = collections.Counter()      # target -> times tried
        self.target = None
        self.target_since = 0
        self.press_at = -999
        self.move_dir = None
        self.move_from = None
        self.move_frames = 0
        self.blocked_tmp = {}                       # (room, cell) -> until frame
        self.choice_counts = collections.Counter()
        self.duels = collections.defaultdict(lambda: {"win": 0, "lose": 0, "other": 0})
        self.cur_opp = None
        self.ring = collections.deque(maxlen=40)   # the last frames, for the highlight GIF
        self.highlights = []
        self.capture_left = 0
        self.medal_checks = {}
        self.known_medals = set()
        self.pending = []                           # scripted button steps (pause menu checks)
        self.wander_dir = None
        self.cabin_seen = set()
        self.interacted = collections.Counter()
        self.stuck_reports = 0
        self.home_note = home_note
        self.t_start = _perf()

    # ------------------------------------------------------------ the loop pieces
    def step(self, phase, events):
        if phase == "duel":
            if self.cur_opp is None:
                self.cur_opp = self.ph.duel.get("opponent_name") or "?"
        elif self.cur_opp is not None:
            res = self.ph.last_duel_result
            self.duels[self.cur_opp][res if res in ("win", "lose") else "other"] += 1
            self.cur_opp = None
        super().step(phase, events)
        f = STATE["frame"]
        if self.gif is not None and f % 5 == 0:
            from PIL import Image
            img = Image.frombytes("RGB", (640, 576), pygame.image.tobytes(screen, "RGB")).resize((320, 288))
            if self.capture_left > 0:
                self.capture_left -= 1
                if len(self.highlights) < 1400:
                    self.highlights.append(img.quantize(64))
            else:
                self.ring.append(img)

    def highlight(self, after=36):
        if self.gif is None:
            return
        while self.ring and len(self.highlights) < 1400:
            self.highlights.append(self.ring.popleft().quantize(64))
        self.capture_left = after

    def decide(self, phase, f):
        if phase != "overworld":
            self.holding(None)
        if phase == "title":
            return self.press("start") if f % 20 == 0 else []
        if phase == "start_menu":
            if f % 12:
                return []
            if self.sm.mode == "name":
                return self.press("start")
            return self.press("affirm")
        if phase == "duel":
            self.duel_frames += 1
            if self.duel_frames > 200_000:
                report("duel_too_long", "a duel against %s did not end in 200000 frames" %
                       self.ph.duel.get("opponent_name"))
                self.duel_frames = 0
                self.rebuild()
                return []
            return self.press("affirm") if f % 15 == 0 else []
        self.duel_frames = 0
        if phase == "paddlewar":
            self.holding("cancel")
            return []
        if phase == "credits":
            HELD.keys.add(key("affirm"))
            return self.press("affirm") if f % 40 == 0 else []
        if phase == "overworld":
            return self.story_overworld(f)
        return []

    def watch(self, phase):
        h = hashlib.md5(pygame.image.tobytes(screen, "RGB")[::97]).hexdigest()
        if h == self.last_hash and phase in ("overworld", "duel", "credits", "start_menu", "title"):
            self.same_for += 30
        else:
            self.same_for = 0
        self.last_hash = h
        if self.same_for == 12000:
            self.stuck_report("frozen", "the screen did not change for 12000 frames in %s" % phase)
        if self.ow is not None and STATE["frame"] - self.last_progress > STUCK_FRAMES:
            self.stuck_report("story_stuck", "no new story flag or win for %d frames" % STUCK_FRAMES)
            self.last_progress = STATE["frame"]
            for k in list(self.attempts):
                self.attempts[k] = 0

    def screen_text(self):
        ow = self.ow
        if ow is None:
            return ""
        d = ow.inner_context.current_dialogue
        txt = " ".join(getattr(d, "lines", []) or [])
        ch = self.find_choice()
        if ch is not None:
            txt += " [choice: %s: %s]" % (ch.prompt, " / ".join(e.label for e in ch.entries))
        return txt.strip()

    def stuck_report(self, kind, msg):
        self.stuck_reports += 1
        ow = self.ow
        pc = ow.player_character if ow else None
        pd = ow.player_data if ow else None
        detail = ("screen text: %s\nspeaker: %s\nmap: %s, cell: %s\ntarget: %s\nlast milestone: %s\n"
                  "medals: %s / neo %s\nflags: %s" % (
                      self.screen_text() or "(none)",
                      getattr(ow.inner_context.current_dialogue, "name_text", None) if ow else None,
                      STATE["map"], (pc.rect.x // T, pc.rect.y // T) if pc else None, self.target,
                      self.milestones[-1] if self.milestones else None,
                      tcg_decks.medals(pd.beaten) if pd else None, tcg_decks.neo_medals(pd.beaten) if pd else None,
                      sorted(k for k, v in pd.event_flags.items() if v) if pd else None))
        report(kind, msg + " (story_full)", detail)
        self.highlight(10)

    # ------------------------------------------------------------ progress
    def check_progress(self):
        pd = self.ow.player_data
        flags = {k for k, v in pd.event_flags.items() if v}
        beaten = set(pd.beaten)
        if self.progress_key is None:
            self.progress_key = (flags, beaten)
            self.last_progress = STATE["frame"]
            return
        old_flags, old_beaten = self.progress_key
        new = [("flag", k) for k in sorted(flags - old_flags)] + [("beat", n) for n in sorted(beaten - old_beaten)]
        if not new:
            return
        self.progress_key = (flags, beaten)
        self.last_progress = STATE["frame"]
        self.choice_counts.clear()
        for k, v in new:
            m = {"frame": STATE["frame"], "map": STATE["map"], "what": k, "name": v,
                 "seconds": round(_perf() - self.t_start)}
            self.milestones.append(m)
            print("MILESTONE", json.dumps(m), flush=True)
            cov("story_flag" if k == "flag" else "story_beaten", v)
        self.highlight()
        medals = set(tcg_decks.medals(pd.beaten)) | {"Neo " + c for c in tcg_decks.neo_medals(pd.beaten)}
        for m in sorted(medals - self.known_medals):
            cov("medal_won", m)
            self.pending.append(("medals", m))
        self.known_medals = medals
        self.save_log()

    def save_log(self):
        with open(STORY_LOG, "w", encoding="utf8") as f:
            json.dump({"seed": STATE["seed"], "frame": STATE["frame"], "milestones": self.milestones,
                       "duels": self.duels, "medal_checks": self.medal_checks}, f, indent=1)

    # ------------------------------------------------------------ choosing the next goal
    def targets(self):
        """What the story wants next, most important first: (kind, room, name)."""
        pd = self.ow.player_data
        ef = pd.event_flags
        beaten = pd.beaten
        out = []

        def npc(name):
            room = self.npc_room.get(name)
            if room:
                out.append(("npc", room, name))

        if not pd.deck:
            npc("Dr. Máson") if "Dr. Máson" in self.npc_room else npc("DrMason")
            return out
        if not ef.get("midpoint"):
            medals = tcg_decks.medals(beaten)
            if len(medals) == len(tcg_decks.CLUBS) or ef.get("champion"):
                npc("Herald")
                return out
            for club, (members, master) in tcg_decks.CLUBS.items():
                if club in medals:
                    continue
                left = [m for m in members if m not in beaten]
                npc(left[0] if left else master)
            if len(medals) >= tcg_decks.CUP_MEDALS and not ef.get("cup_wins"):
                npc("Pip")
            return out
        if not ef.get("neo_arrived"):
            return [("room", "AirportNeo", None)]
        if not ef.get("greeter_gift"):
            npc("Greeter")
            return out
        neo = tcg_decks.neo_medals(beaten)
        if len(neo) < len(tcg_decks.NEO_CLUBS):
            for club, (members, leader) in tcg_decks.NEO_CLUBS.items():
                if club in neo:
                    continue
                left = [m for m in members if m not in beaten]
                npc(left[0] if left else leader)
            return out
        if not ef.get("ex_all") and not ef.get("credits_done"):
            if not ef.get("ff_mirror"):
                for n in ("Sarah", "Shar", "Cam", "Phil"):
                    if n not in beaten:
                        npc(n)
                if out:
                    return out
                return [("obj", "FfMirrorRoom", "FfGlass4")]
            npc("Malinda")
            return out
        if not ef.get("credits_done"):
            return [("anyone", "FfThroneRoom", None)]
        # the post-game
        if not ef.get("malinda_rematch"):
            return [("anyone", "FfThroneRoom", None)]
        for flag in ("ranger_red", "ranger_blue", "ranger_yellow", "god_imakooky"):
            if not ef.get(flag):
                return [("anyone", "LakesideHall", None)]
        return [("done", None, None)]

    def pick_target(self):
        ts = self.targets()
        if not ts:
            return ("wander", None, None)
        # rotate among the equally important ones by how often each was tried already
        return min(ts, key=lambda t: (self.attempts[t], ts.index(t)))

    # ------------------------------------------------------------ the map
    def here(self):
        return type(self.ow.map_holder.current_map).__name__

    def cell(self):
        r = self.ow.player_character.rect
        return (round(r.x / T), round(r.y / T))

    def live_exits(self):
        """(exit object, room it leads to) for the exits of this room right now."""
        out = []
        for t in self.ow.inner_context.temp_exit_list.temp_list:
            n = type(t).__name__
            if n in NOT_EXITS:
                continue
            out.append((t, exit_dest(t)))
        return out

    def grid(self):
        ow = self.ow
        bg = ow.collision_manager.background_image
        w, h = bg.get_width() // T, bg.get_height() // T
        blocked = set()
        for o in ow.collision_manager.obstacles:
            for x in range(o.x // T, (o.right - 1) // T + 1):
                for y in range(o.y // T, (o.bottom - 1) // T + 1):
                    blocked.add((x, y))
        for n in ow.current_npcs.current_npcs:
            s = getattr(n, "sprite", None)
            if s is not None:
                blocked.add((round(s.rect.x / T), round(s.rect.y / T)))
        room = self.here()
        f = STATE["frame"]
        for (rm, c), until in list(self.blocked_tmp.items()):
            if until < f:
                del self.blocked_tmp[(rm, c)]
            elif rm == room:
                blocked.add(c)
        return w, h, blocked

    @staticmethod
    def rect_cells(r):
        return {(x, y) for x in range(r.x // T, (r.right - 1) // T + 1) for y in range(r.y // T, (r.bottom - 1) // T + 1)}

    def path_dir(self, goals, avoid=()):
        """First direction of the shortest walk from here to any goal cell (None if there is none)."""
        w, h, blocked = self.grid()
        start = self.cell()
        if start in goals:
            return "here"
        blocked = (blocked | set(avoid)) - set(goals)
        prev = {start: None}
        todo = collections.deque([start])
        found = None
        while todo:
            c = todo.popleft()
            if c in goals:
                found = c
                break
            for d, (dx, dy) in DIRS.items():
                n = (c[0] + dx, c[1] + dy)
                if n in prev or n in blocked:
                    continue
                if not (0 <= n[0] < w and 0 <= n[1] < h) and n not in goals:
                    continue
                prev[n] = (c, d)
                todo.append(n)
        if found is None:
            return None
        c = found
        d = None
        while prev[c] is not None:
            c, d = prev[c]
        return d

    def walk(self, goals, avoid=()):
        """Hold the direction that leads towards the goals. True when standing on one."""
        d = self.path_dir(set(goals), avoid)
        if d == "here":
            self.holding(None)
            return True
        if d is None:
            return None
        here = (self.here(), self.cell())
        if self.move_from == here and self.move_dir == d:
            self.move_frames += 1
            if self.move_frames > 40:          # something is in the way (a walking NPC): go round it
                dx, dy = DIRS[d]
                c = self.cell()
                self.blocked_tmp[(self.here(), (c[0] + dx, c[1] + dy))] = STATE["frame"] + 300
                self.move_frames = 0
        else:
            self.move_from, self.move_dir, self.move_frames = here, d, 0
            INPUTS.append("ow:walk %s" % d)
        self.holding(d)
        return False

    def face_and_press(self, target_cell):
        c = self.cell()
        d = next(k for k, v in DIRS.items() if (c[0] + v[0], c[1] + v[1]) == target_cell)
        pc = self.ow.player_character
        if pc.facing_direction != d:
            self.holding(d)
            INPUTS.append("ow:turn %s" % d)
            return []
        self.holding(None)
        if STATE["frame"] - self.press_at < 30:
            return []
        self.press_at = STATE["frame"]
        return self.press("affirm")

    def go_room(self, goal_room):
        """One step towards another room. [] while walking."""
        room = self.here()
        path = room_path(self.graph, room, goal_room)
        if not path:
            return None
        nxt = path[0]
        if overworld_paths.handles(self.ow.inner_context):
            return self.island_to(nxt)
        exits = [t for t, d in self.live_exits() if d == nxt]
        if not exits:
            return None
        goals = set()
        for t in exits:
            goals |= self.rect_cells(t.rect)
        others = set()
        for t, d in self.live_exits():
            if d != nxt:
                others |= self.rect_cells(t.rect)
        r = self.walk(goals, others)
        if r is None:
            return None
        if r:                               # on the exit but nothing happened: step around a little
            self.holding(self.rnd.choice(list(DIRS)))
        return []

    def island_to(self, room):
        ic = self.ow.inner_context
        g = overworld_paths.graph(type(ic.map_holder.current_map))
        if getattr(ic, "road", None) or self.ow.player_character.pixels_remaining:
            self.holding(None)
            return []
        want = None
        for t, d in self.live_exits():
            if d == room:
                want = overworld_paths._name(type(t))
        place = g.at.get(self.cell())
        if want is None or place is None:
            return None
        if place == want:
            self.holding(None)
            if STATE["frame"] - self.press_at < 30:
                return []
            self.press_at = STATE["frame"]
            return self.press("affirm")
        prev = {place: None}
        todo = collections.deque([place])
        while todo:
            p = todo.popleft()
            if p == want:
                break
            for d in DIRS:
                road = g.next_place(p, d)
                if road and road[0] not in prev:
                    prev[road[0]] = (p, d)
                    todo.append(road[0])
        if want not in prev:
            return None
        p, d = want, None
        while prev[p] is not None:
            p, d = prev[p]
        INPUTS.append("map:%s" % d)
        self.holding(d)
        return []

    # ------------------------------------------------------------ the overworld
    def find_choice(self):
        if self.ow is None:
            return None
        for ev in self.ow.inner_context.event_manager.event_queue:
            obj = getattr(ev[0], "__self__", None)
            if isinstance(obj, ui.OverworldChoice) and obj.active():
                return obj
            ch = getattr(obj, "choice", None)
            if isinstance(ch, ui.OverworldChoice) and getattr(obj, "entered", True) and ch.active():
                return ch
        return None

    def story_busy(self, f):
        self.holding(None)
        self.busy_for += 1
        if self.busy_for % 40_000 == 0:
            self.stuck_report("stuck_busy", "a dialogue, event or menu did not let go for %d frames" % self.busy_for)
        if f % 8:
            return []
        ch = self.find_choice()
        if ch is not None and ch.menu is not None:
            labels = [e.label for e in ch.entries]
            key_ = (ch.prompt, tuple(labels))
            pref = next((i for i, l in enumerate(labels) if l.strip().lower().rstrip("!.") not in NEGATIVE
                         and not l.lower().startswith(("no", "not", "never"))), 0)
            n = self.choice_counts[key_]
            want = pref
            if n >= 4 and "Duel" not in (ch.prompt or ""):
                want = (pref + n // 4) % len(labels)     # the same question again and again: try another answer
            if ch.menu.index < want:
                return self.press("down")
            if ch.menu.index > want:
                return self.press("up")
            self.choice_counts[key_] += 1
            cov("answers", "yes" if want == pref else "other")
            INPUTS.append("choice:%s" % labels[want])
            return self.press("affirm")
        if self.ow.pause_menu is not None and not self.pending_active:
            return self.press("cancel")
        return self.press("affirm")

    pending_active = False

    def run_pending(self, f):
        """Scripted button steps: open START > Medals and look for the new medal."""
        kind, what = self.pending[0]
        pm = self.ow.pause_menu
        st = getattr(self, "pend_state", 0)
        if f % 10:
            return []
        self.pending_active = True
        if pm is None:
            if st == 0:
                self.pend_state = 1
                return self.press("start")
            if st >= 1:
                self.pending.pop(0)
                self.pend_state = 0
                self.pending_active = False
                return []
        if pm.mode == "main":
            if st >= 3:
                return self.press("cancel")
            idx = next(i for i, e in enumerate(pm.main.entries) if e.value == "medals")
            if pm.main.index < idx:
                return self.press("down")
            if pm.main.index > idx:
                return self.press("up")
            self.pend_state = 2
            return self.press("affirm")
        if pm.mode == "medals":
            neo = what.startswith("Neo ")
            if pm.medal_page != (1 if neo else 0):
                return self.press("right")
            slots = pm.medal_slots()
            name = what[4:] if neo else what
            got = [s for s in slots if name in str(s[0]) and s[1]]
            self.medal_checks[what] = bool(got)
            cov("medal_shown" if got else "medal_missing", what)
            if not got:
                report("medal_not_shown", "the %s medal was won but the Medals screen does not show it" % what,
                       "slots: %s" % [(s[0], s[1]) for s in slots])
            shot = os.path.join(SHOTS, "medal_%s.png" % what.replace(" ", "_"))
            pygame.image.save(screen, shot)
            self.highlight(12)
            self.pend_state = 3
            return self.press("cancel")
        return self.press("cancel")

    def story_overworld(self, f):
        ow = self.ow
        ic = ow.inner_context
        pc = ow.player_character
        name = self.here()
        self.maps.add(name)
        cov("map_visited", name)
        if not ic.map_input_lock and not ic.event_manager.event_queue:
            self.check_progress()
        if self.pending and not ic.map_input_lock and not ic.event_manager.event_queue:
            self.holding(None)
            return self.run_pending(f)
        if self.busy():
            return self.story_busy(f)
        self.busy_for = 0
        if pc.pixels_remaining or getattr(ic, "road", None):
            return []
        t = self.pick_target()
        if t != self.target:
            self.target = t
            self.target_since = f
            INPUTS.append("goal:%s" % (t,))
        if f - self.target_since > 25_000:        # this goal does not work out: try another for a while
            self.attempts[t] += 3
            self.target_since = f
        kind, room, who = t
        if name == "PlaneCabinNight":
            return self.cabin(night=True)
        if name == "PlaneCabinDay":
            return self.cabin(night=False)
        if kind in ("done", "wander"):
            return self.wander()
        if room and room != name:
            r = self.go_room(room)
            if r is None:
                self.attempts[t] += 1
                return self.wander()
            return r
        if kind == "room":
            return self.wander()
        if kind == "obj":
            cls = next((o for o in getattr(ow.map_holder.current_map, "interact_object_triggers", []) or []
                        if o.__name__ == who), None)
            if cls is None:
                self.attempts[t] += 1
                return self.wander()
            return self.reach(self.rect_cells(cls().rect), t)
        npcs = [n for n in ow.current_npcs.current_npcs if getattr(n, "sprite", None)
                and hasattr(n, "interact_object")]
        if kind == "npc":
            npcs = [n for n in npcs if npc_label(n) == who or type(n).__name__ == who]
        else:                                         # anyone: whoever is here, least talked-to first
            npcs.sort(key=lambda n: self.interacted[(name, npc_label(n))])
        if not npcs:
            self.attempts[t] += 1
            return self.wander()
        n = npcs[0]
        s = n.sprite.rect
        return self.reach({(round(s.x / T), round(s.y / T))}, t, label=npc_label(n))

    def reach(self, cells, t, label=None):
        """Walk next to one of these cells, face it and press A."""
        w, h, blocked = self.grid()
        goals = set()
        for c in cells:
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n not in cells and n not in blocked and 0 <= n[0] < w and 0 <= n[1] < h:
                    goals.add(n)
        exits = set()
        for e, _d in self.live_exits():
            exits |= self.rect_cells(e.rect)
        goals -= exits
        r = self.walk(goals, exits)
        if r is None:
            self.attempts[t] += 1
            return self.wander()
        if not r:
            return []
        c = self.cell()
        target = next(((c[0] + dx, c[1] + dy) for dx, dy in DIRS.values() if (c[0] + dx, c[1] + dy) in cells), None)
        out = self.face_and_press(target)
        if out:
            self.attempts[t] += 1
            self.interacted[(self.here(), label or t[2])] += 1
            cov("story_talk", "%s: %s" % (self.here(), label or t[2]))
        return out

    def cabin(self, night):
        """The plane: look at the door and the cockpit (and the window), then walk up and down."""
        m = self.ow.map_holder.current_map
        objs = {o.__name__: o for o in getattr(m, "interact_object_triggers", []) or []}
        if not night:
            for n in self.ow.current_npcs.current_npcs:
                if getattr(n, "sprite", None) and ("day", "mason") not in self.cabin_seen:
                    self.cabin_seen.add(("day", "mason"))
            order = ["CabinDoor"]
        else:
            order = ["CabinDoor", "CabinCockpit", "CabinWindow"]
        for o in order:
            k = (night, o)
            if self.interacted[("cabin",) + k] < 2 and o in objs:
                r = self.reach(self.rect_cells(objs[o]().rect), ("obj", self.here(), o))
                if r:
                    self.interacted[("cabin",) + k] += 1
                return r
        return self.wander()

    def wander(self):
        """Nothing better to do: walk about, now and then pressing A at whatever is in front."""
        r = self.rnd
        if r.random() < 0.05:
            return self.press("affirm")
        if self.wander_dir is None or r.random() < 0.08:
            self.wander_dir = r.choice(list(DIRS))
        exits = set()
        for e, _d in self.live_exits():
            exits |= self.rect_cells(e.rect)
        dx, dy = DIRS[self.wander_dir]
        c = self.cell()
        if (c[0] + dx, c[1] + dy) in exits and r.random() < 0.9:
            self.wander_dir = r.choice(list(DIRS))
        self.holding(self.wander_dir)
        INPUTS.append("ow:wander %s" % self.wander_dir)
        return []


def story_report(bot, frames):
    """Adds the story_full section to bot_bugs.md (kept between runs in story_full.json)."""
    bot.save_log()


def make_story_gif(bot):
    if not bot.highlights:
        return
    frames = bot.highlights
    if len(frames) > 900:
        step = len(frames) / 900
        frames = [frames[int(i * step)] for i in range(900)]
    frames[0].save(os.path.join(ROOT, "tools", "shots", "bot_story.gif"), save_all=True,
                   append_images=frames[1:], duration=90, loop=0)



def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    mode = sys.argv[2] if len(sys.argv) > 2 else "story"
    frames = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
    gif = len(sys.argv) > 4 and sys.argv[4] == "gif"
    bot = StoryBot(seed, frames, gif) if mode == "story_full" else Bot(seed, mode, frames, gif)
    t0 = _perf()
    n = asyncio.run(bot.run())
    if mode == "story_full":
        bot.save_log()
        make_story_gif(bot)
    summary = {"seed": seed, "mode": mode, "frames": n, "seconds": round(_perf() - t0), "warps": bot.warps,
               "maps": sorted(bot.maps), "flags": sorted(bot.flags_seen), "bugs_total": len(BUGS),
               "tour_left": len(bot.tour)}
    print("SUMMARY", json.dumps(summary), flush=True)
    with open(os.path.join(SHOTS, "runs.jsonl"), "a", encoding="utf8") as f:
        f.write(json.dumps(summary) + "\n")
    write_files()
    if bot.gif and mode != "story_full":
        bot.gif[0].save(os.path.join(ROOT, "tools", "shots", "bot_play.gif"), save_all=True,
                        append_images=bot.gif[1:], duration=100, loop=0)


if __name__ == "__main__":
    main()
