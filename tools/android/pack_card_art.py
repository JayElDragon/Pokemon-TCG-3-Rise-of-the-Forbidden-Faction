"""Bundle card scans in the disposable Android staging tree, never in game/."""
from pathlib import Path
import sys
import zipfile


def pack(stage):
    stage = Path(stage).resolve(strict=True)
    assets = stage / "assets"
    archive = assets / "card_art.pack"
    files = sorted(p for d in ("cards", "cards_hd") for p in (assets / d).rglob("*") if p.is_file())
    if not (stage / "main.py").is_file() or not files or archive.exists():
        raise ValueError("Expected an unpacked Android staging directory")
    if not all(p.resolve().is_relative_to(stage) and not p.is_symlink() for p in files):
        raise ValueError("Unexpected path outside Android staging")
    # JPEG and PNG are already compressed; use direct random access into the archive.
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_STORED) as out:
        for path in files:
            out.write(path, path.relative_to(stage).as_posix())
    with zipfile.ZipFile(archive) as check:
        if len(check.namelist()) != len(files) or check.testzip() is not None:
            raise ValueError("Android card archive did not pass integrity verification")
    for path in files:
        path.unlink()
    # Remove now-empty folders in the stage only, so Android does not create them on startup.
    for name in ("cards", "cards_hd"):
        tree = assets / name
        if tree.is_dir():
            for d in sorted((p for p in tree.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
                d.rmdir()
            tree.rmdir()
    print(f"Android card art: {len(files)} files in one archive ({archive.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    pack(sys.argv[1])
