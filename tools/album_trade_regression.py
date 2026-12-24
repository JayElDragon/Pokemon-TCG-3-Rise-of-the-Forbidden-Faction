import os, sys, tempfile
from unittest.mock import patch
from pathlib import Path
import argparse
parser=argparse.ArgumentParser()
parser.add_argument("project",help="Project checkout root")
parser.add_argument("--legacy",action="store_true",help="Expect pre-fix 98 percent")
parser.add_argument("--evidence",type=Path,help="Optional directory for the genuine album renders")
args=parser.parse_args()
game=str((Path(args.project).resolve() / "game"))
if args.evidence: args.evidence.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,game)
os.chdir(game)
with tempfile.TemporaryDirectory(prefix="tcg3-album-muk-qa-") as profile:
    os.environ.update(ANDROID_PRIVATE=profile,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
    import pygame
    pygame.init()
    window=pygame.display.set_mode((1024,576))
    import shop,trading_post as TP,player,album,display,tcg_ui as U,tcg_decks as D,key_mappings as K,achievements
    from tcg.cards import CARDS
    display._state.update(window=window,surface=pygame.Surface((640,576)).convert())
    display.relayout()
    def assert_labels(pd, expected, phase):
        for mode in (0,3):
            with patch.object(display,'eff_mode',lambda:mode):
                a=album.Album(pd)
                a.open_set(a.sets.index("base3"))
                with patch.object(U,"text",wraps=U.text) as render:
                    a.draw()
                texts=[str(c.args[1]) for c in render.call_args_list if len(c.args)>1]
                assert expected in texts,(expected,texts)
                print("RENDER",mode,expected)
                if args.evidence: pygame.image.save(a.canvas, args.evidence / f"{phase}-{mode}.png")
    pd=player.PlayerData()
    pd.beaten={master:1 for _,master in D.CLUBS.values()}
    pd.event_flags["difficulty"]="normal"
    fossils={k for k,c in CARDS.items() if c.set=="base3"}
    muks=[(k,c.rarity,c.name) for k,c in CARDS.items() if c.set=="base3" and c.name=="Muk"]
    print("MUKS",muks,"FOSSIL_TOTAL",len(fossils))
    want="base3-28"
    assert want in fossils and CARDS[want].name=="Muk"
    pd.card_pool={k:1 for k in fossils if k!=want}
    donor=next(k for k,c in CARDS.items() if c.set=="base1" and c.rarity==TP.lower(CARDS[want].rarity) and c.kind=="pokemon")
    pd.card_pool[donor]=TP.TRADE_GIVE+1
    before=shop.owned(pd,"base3")
    assert before==(len(fossils)-1,len(fossils)),before
    scr=TP.TradeScreen(pygame.Surface((640,576)).convert(),pd)
    def key(name):
        scr.render([pygame.event.Event(pygame.KEYDOWN,key=K.BUTTONS[name][0])])
    scr.render([])
    while scr.sets.current.value!="base3": key("down")
    key("affirm")
    assert scr.stage=="card"
    for _ in range(len(scr.cards.entries)):
        if scr.cards.current.value==want: break
        key("down")
    assert scr.cards.current.value==want
    key("affirm")
    assert scr.stage=="give"
    while scr.give.current.value!=donor: key("down")
    for _ in range(TP.TRADE_GIVE): key("affirm")
    assert scr.result==("trade",want,{donor:TP.TRADE_GIVE}),scr.result
    assert TP.trade(pd,*scr.result[1:])
    assert pd.card_pool[want]==1 and pd.card_pool[donor]==1 and pd.event_flags["traded"][want]==1
    expected=before if args.legacy else (len(fossils),len(fossils))
    assert shop.owned(pd,"base3")==expected
    assert album.Album(pd).owned(want)==1
    assert TP.wins_needed(pd)==TP.TRADE_WINS
    assert all(str(n) in achievements.earned() for n in (20,23,85)), achievements.earned()
    assert "base3" in achievements.run(pd)["charity_sets"]
    print("TROPHIES completed set/first trade/last piece and charity Fossil recorded")
    print("Actual selected/traded",want,"donated",donor,"Fossil percent",100*shop.owned(pd,"base3")[0]//before[1])
    label=f"{100*expected[0]//expected[1]}% complete"
    assert_labels(pd,label,"after-trade")
    player.write_save(pd)
    loaded=player.PlayerData(); loaded.load_json(player.read_save())
    assert loaded.card_pool[want]==1 and loaded.event_flags["traded"][want]==1
    assert shop.owned(loaded,"base3")==expected
    if args.legacy:
        assert_labels(loaded,label,"after-reload")
        print("Legacy report confirmed: true inventory 62/62 but album 61/62 (98%)")
    else:
        assert shop.owned(pd,"base3")==shop.owned(loaded,"base3")== (len(fossils),len(fossils))
        assert_labels(loaded,"100% complete","after-reload")
        assert TP.wins_needed(loaded)==TP.TRADE_WINS
        loaded.card_pool[want]+=1
        assert shop.owned(loaded,"base3")[0]==len(fossils)
        loaded.card_pool.pop(want)
        assert shop.owned(loaded,"base3")==before
        for sid in D.SET_NAMES:
            members={k for k,c in CARDS.items() if c.set==sid}
            data=player.PlayerData(); data.card_pool={cid:2 for cid in members}; data.event_flags["traded"]={cid:2 for cid in members}
            assert shop.owned(data,sid)==(len(members),len(members)),sid
        print("All 13 set counters include trade-only duplicate-owned printing once")
        print("Candidate PASS: same old save now 100%, no new save schema, duplicates count once, removed last copy drops bar, trade cooldown unchanged")
    pygame.quit()
