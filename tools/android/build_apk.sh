#!/bin/bash
# Builds the Android APK (arm64) from dist/stage with python-for-android, in WSL.
# Run tools/android/setup_wsl.sh once first, and `python tools/build_release.py stage` on Windows.
#   wsl -d Ubuntu -- bash "/mnt/c/.../tools/android/build_apk.sh"
# The APK goes to dist/ and to the Desktop.
set -e -o pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$(cd "$HERE/../.." && pwd)"
W=~/gb3-android
SDK=$W/sdk
NDK=$W/android-ndk-r25b
VERSION=2.0
cd $W
. venv/bin/activate

# ---- the SDK and NDK (Linux builds), first run only
if [ ! -d "$NDK" ]; then
  curl -sSLo ndk.zip https://dl.google.com/android/repository/android-ndk-r25b-linux.zip
  unzip -q ndk.zip && rm ndk.zip
fi
if [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ]; then
  mkdir -p $SDK/cmdline-tools
  curl -sSLo tools.zip https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
  unzip -q tools.zip -d $SDK/cmdline-tools && mv $SDK/cmdline-tools/cmdline-tools $SDK/cmdline-tools/latest && rm tools.zip
fi
# the licences already accepted for the Windows SDK on this PC
mkdir -p $SDK/licenses
cp -n /mnt/c/Users/*/AppData/Local/Android/Sdk/licenses/* $SDK/licenses/ 2>/dev/null || true
if [ ! -d "$SDK/platforms/android-34" ] || [ ! -d "$SDK/build-tools/34.0.0" ]; then
  $SDK/cmdline-tools/latest/bin/sdkmanager --sdk_root=$SDK "platforms;android-34" "build-tools;34.0.0" "platform-tools" >/dev/null
fi

# ---- the game, copied onto the Linux disk (much faster than building from /mnt/c)
# p4a reuses a finished dist as it is: drop it so the recipes and the game are packed again;
# CLEAN_PYGAME=1 also recompiles pygame (after changing recipes/pygame)
rm -rf $W/p4a/dists/tcggb3
[ "$CLEAN_PYGAME" = 1 ] && rm -rf $W/p4a/build/other_builds/pygame* $W/p4a/build/python-installs/tcggb3/*/pygame*
rm -rf $W/app && cp -r "$PROJECT/dist/stage" $W/app
python "$HERE/pack_card_art.py" "$W/app"
ICON="$PROJECT/dist/android_icon.png"
SPLASH="$PROJECT/dist/android_splash.png"

export ANDROIDSDK=$SDK ANDROIDNDK=$NDK ANDROIDAPI=34 NDKAPI=24
export ANDROID_HOME=$SDK
export CMAKE_POLICY_VERSION_MINIMUM=3.5   # CMake 4 refuses the old libjpeg CMakeLists otherwise
# p4a keeps its loading screen up 5 s after the app starts, which hid the boot animation:
# take it down after 0.2 s (it is plain black, the game draws its own start)
PA=$(python -c "import pythonforandroid, os; print(os.path.dirname(pythonforandroid.__file__))")/bootstraps/sdl2/build/src/main/java/org/kivy/android/PythonActivity.java
sed -i 's/schedule(removalTask, 5000)/schedule(removalTask, 200)/' "$PA"
grep -q "schedule(removalTask, 200)" "$PA" || { echo "could not shorten the loading screen"; exit 1; }
# Gradle compresses ~85 MB of assets: the default 512 MB heap runs out ("Java heap space")
mkdir -p ~/.gradle && grep -q "^org.gradle.jvmargs" ~/.gradle/gradle.properties 2>/dev/null || echo "org.gradle.jvmargs=-Xmx4g" >> ~/.gradle/gradle.properties
p4a apk --private $W/app --dist_name tcggb3 --package org.jayeldragon.tcggb3 --name "Pokemon TCG 3" \
  --version $VERSION --bootstrap sdl2 --requirements python3,pygame,numpy --arch arm64-v8a \
  --orientation landscape --orientation landscape-reverse \
  --icon "$ICON" --presplash "$SPLASH" --presplash-color "#000000" \
  --permission VIBRATE --android-api 34 --ndk-api 24 --sdk-dir $SDK --ndk-dir $NDK \
  --local-recipes "$HERE/recipes" --storage-dir $W/p4a > $W/build.log 2>&1 || { tail -60 $W/build.log; exit 1; }

APK=$(ls -t $W/*.apk | head -1)
cp "$APK" "$PROJECT/dist/Pokemon TCG GB3 v$VERSION.apk"
cp "$APK" "/mnt/c/Users/user/Desktop/Pokemon TCG GB3 v$VERSION.apk"
ls -la "$PROJECT/dist/"*.apk
