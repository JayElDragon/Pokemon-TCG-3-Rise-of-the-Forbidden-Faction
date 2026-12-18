"""Android: SDL opens a RELATIVE path ("assets/...") from inside the APK's own assets, not from the
folder python-for-android unpacked the game into, so fonts, pictures and sounds are not found.
install() makes pygame's loaders turn relative paths into absolute ones (the game's folder).
On a PC it does nothing."""
import os

import pygame


def _abs(f):
    if isinstance(f, (str, bytes, os.PathLike)):
        f = os.fspath(f)
        if isinstance(f, bytes):
            f = f.decode("utf8")
        if not os.path.isabs(f):
            return os.path.join(os.getcwd(), f)
    return f


_card_archive = None


def _packed_card(path):
    if not isinstance(path, (str, bytes, os.PathLike)):
        return None, None
    path = os.fsdecode(path)
    member = os.path.normpath(path).replace(os.sep, "/")
    if os.path.isabs(path):
        prefix = os.getcwd().replace(os.sep, "/") + "/"
        if not member.startswith(prefix):
            return None, None
        member = member[len(prefix):]
    if not member.startswith(("assets/cards/", "assets/cards_hd/")):
        return None, None
    global _card_archive
    if _card_archive is None:
        from zipfile import ZipFile
        archive_path = os.path.join("assets", "card_art.pack")
        _card_archive = ZipFile(archive_path) if os.path.isfile(archive_path) else False
    return _card_archive, member


def image_exists(path):
    if os.path.exists(path):
        return True
    archive, member = _packed_card(path)
    if not archive:
        return False
    try:
        archive.getinfo(member)
    except KeyError:
        return False
    return True


def install():
    load = pygame.image.load

    def image_load(f, *a, **k):
        archive, member = _packed_card(f)
        if archive:
            try:
                data = archive.read(member)
            except KeyError:
                pass
            else:
                from io import BytesIO
                if not a and "namehint" not in k:
                    a = (member,)
                return load(BytesIO(data), *a, **k)
        return load(_abs(f), *a, **k)
    pygame.image.load = image_load

    base_font = pygame.font.Font

    class Font(base_font):
        def __init__(self, f=None, *a, **k):
            super().__init__(_abs(f), *a, **k)
    pygame.font.Font = Font

    if pygame.mixer:
        base_sound = pygame.mixer.Sound

        class Sound(base_sound):
            def __init__(self, *a, **k):
                if a:
                    a = (_abs(a[0]),) + a[1:]
                if "file" in k:
                    k["file"] = _abs(k["file"])
                super().__init__(*a, **k)
        pygame.mixer.Sound = Sound

        music_load = pygame.mixer.music.load
        music_queue = pygame.mixer.music.queue

        def mload(f, *a, **k):
            return music_load(_abs(f), *a, **k)

        def mqueue(f, *a, **k):
            return music_queue(_abs(f), *a, **k)
        pygame.mixer.music.load = mload
        pygame.mixer.music.queue = mqueue
