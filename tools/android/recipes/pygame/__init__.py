"""python-for-android's pygame recipe is pinned to 2.1.0, whose generated C code does not build on
Python 3.11 (longintrepr.h); 2.6.1 builds the same way, once its Android module list also has the
SIMD blitters surface.c calls (on ARM the SSE2 one runs through NEON)."""
from os.path import join

from pythonforandroid.recipes.pygame import Pygame2Recipe
from pythonforandroid.toolchain import current_directory


class Pygame261Recipe(Pygame2Recipe):
    version = "2.6.1"

    def prebuild_arch(self, arch):
        with current_directory(self.get_build_dir(arch.arch)):
            path = join("buildconfig", "Setup.Android.SDL2.in")
            text = open(path).read()
            old = "surface src_c/surface.c"
            if old in text:
                text = text.replace(old, "surface -DPG_ENABLE_ARM_NEON src_c/simd_blitters_sse2.c src_c/simd_blitters_avx2.c "
                                          "src_c/surface.c")
                open(path, "w").write(text)
        super().prebuild_arch(arch)


recipe = Pygame261Recipe()
