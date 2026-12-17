"""Builds the playable releases.

    python tools/build_release.py stage   -> dist/stage: only what the game needs (no .kra, zips,
                                             design notes, tests, __pycache__)
    python tools/build_release.py pc      -> stage + PyInstaller -> dist/Pokemon TCG GB3 (PC)/ and a
                                             zip of it on the Desktop
The Android APK is built from dist/stage by tools/android/build_apk.sh (python-for-android, in WSL).
"""
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
DIST = os.path.join(ROOT, "dist")
STAGE = os.path.join(DIST, "stage")
NAME = "Pokemon TCG GB3"
VERSION = "2.0"
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")

SKIP_DIRS = {"__pycache__", "design notes"}
SKIP_EXT = {".kra", ".zip", ".pyc", ".jar", ".md~"}
SKIP_FILES = {"obstacle generator.py", "temp duel_main_screen.py", "event recipes.txt", "test_gui.py",
              "List of references.md"}


# assets the game never loads (checked 2026-12-16 against every loader, by name and by pattern)
UNUSED_ASSETS = {"bg3.jpg", "bg3.png", "krita sprite instructions.txt", "jp tcg island.jpg", "jp tcg island map 2.jpg",
                 "map load error.png", "qfg2 rocks.png", "palettes.png", "rainbow energy symbol.png"} | {
    "%s_icon_%s.png" % (t, v) for t in ("Bug", "Dark", "Electric", "Fighting", "Fire", "Flying", "Ghost", "Grass",
                                         "Ground", "Ice", "Normal", "Poison", "Rock", "Steel", "Water")
    for v in ("SwSh", "HOME3")}


def keep(name):
    if name in SKIP_FILES or name in UNUSED_ASSETS or name.startswith("test_"):
        return False
    return os.path.splitext(name)[1].lower() not in SKIP_EXT


def stage():
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    n = size = 0
    for d, dirs, files in os.walk(GAME):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        rel = os.path.relpath(d, GAME)
        for f in files:
            if not keep(f):
                continue
            src = os.path.join(d, f)
            dst = os.path.join(STAGE, rel, f)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            n += 1
            size += os.path.getsize(src)
    print("stage: %d files, %.1f MB -> %s" % (n, size / 1e6, STAGE))


def modules():
    """Every module of the game, for PyInstaller (some are imported by name at run time)."""
    out = []
    for d, _dirs, files in os.walk(STAGE):
        rel = os.path.relpath(d, STAGE)
        for f in files:
            if f.endswith(".py") and f != "main.py":
                m = os.path.splitext(f)[0]
                out.append(m if rel == "." else rel.replace(os.sep, ".") + "." + m)
    return out


def icon():
    """A Windows icon from the title's Poke Ball (the user's own art)."""
    from PIL import Image
    src = os.path.join(STAGE, "assets", "title", "pokeball.png")
    if not os.path.exists(src):
        return None
    im = Image.open(src).convert("RGBA")
    side = max(im.size)
    sq = Image.new("RGBA", (side, side))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    out = os.path.join(DIST, "icon.ico")
    big = sq.resize((256, 256), Image.NEAREST)
    big.save(out, sizes=[(256, 256), (64, 64), (48, 48), (32, 32), (16, 16)])
    return out


def pc():
    stage()
    work = os.path.join(DIST, "pyinstaller")
    data = []
    for d, _dirs, files in os.walk(STAGE):
        rel = os.path.relpath(d, STAGE)
        for f in files:
            if not f.endswith(".py"):
                data.append((os.path.join(d, f), rel))
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", NAME,
            "--distpath", os.path.join(DIST, "pc"), "--workpath", work, "--specpath", work,
            "--paths", STAGE]
    ico = icon()
    if ico:
        args += ["--icon", ico]
    for m in modules():
        args += ["--hidden-import", m]
    # one --add-data per top folder keeps the command short; loose files one by one
    for s_, rel in data:
        if rel == ".":
            args += ["--add-data", "%s%s." % (s_, os.pathsep)]
    for top in sorted({rel.split(os.sep)[0] for _s, rel in data if rel != "."}):
        args += ["--add-data", "%s%s%s" % (os.path.join(STAGE, top), os.pathsep, top)]
    args.append(os.path.join(STAGE, "main.py"))
    subprocess.check_call(args)
    out = os.path.join(DIST, "pc", NAME)
    # the licences next to the exe as well
    for f in ("LICENSE.md", "THIRD_PARTY_LICENSES.md", "README.md"):
        if os.path.exists(os.path.join(STAGE, f)):
            shutil.copy2(os.path.join(STAGE, f), out)
    z = os.path.join(DESKTOP, "%s PC v%s.zip" % (NAME, VERSION))
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for d, _dirs, files in os.walk(out):
            for f in files:
                p = os.path.join(d, f)
                zf.write(p, os.path.join(NAME, os.path.relpath(p, out)))
    print("PC build ->", out)
    print("zip ->", z, "%.1f MB" % (os.path.getsize(z) / 1e6))


def android():
    """dist/stage plus the APK's icon and splash; then run tools/android/build_apk.sh in WSL."""
    from PIL import Image
    stage()
    ball = Image.open(os.path.join(STAGE, "assets", "title", "pokeball.png")).convert("RGBA")
    side = max(ball.size)
    sq = Image.new("RGBA", (side, side))
    sq.paste(ball, ((side - ball.width) // 2, (side - ball.height) // 2))
    sq.resize((512, 512), Image.NEAREST).save(os.path.join(DIST, "android_icon.png"))
    # the loading screen: plain black (it only shows for a moment; the boot animation is the
    # game's real start, game/boot_logo.py)
    splash = Image.new("RGB", (640, 576), (0, 0, 0))
    splash.save(os.path.join(DIST, "android_splash.png"))
    print("icon + splash ->", DIST)


if __name__ == "__main__":
    {"stage": stage, "pc": pc, "android": android}[sys.argv[1] if len(sys.argv) > 1 else "pc"]()
