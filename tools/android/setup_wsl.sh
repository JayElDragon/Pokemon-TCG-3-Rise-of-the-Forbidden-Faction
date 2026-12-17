#!/bin/bash
# One-time setup of the Android build tools in WSL (Ubuntu): system packages, a Python 3.11 venv
# with python-for-android + Cython at ~/gb3-android/venv. The SDK and NDK are downloaded by
# build_apk.sh on its first run.
set -e
sudo -n apt-get update -qq
sudo -n DEBIAN_FRONTEND=noninteractive apt-get install -y -qq openjdk-17-jdk libssl-dev python3-venv ccache lld \
    libltdl-dev autopoint gettext >/dev/null
python3 -m pip install --quiet --user --break-system-packages uv
export PATH="$HOME/.local/bin:$PATH"
mkdir -p ~/gb3-android
cd ~/gb3-android
[ -d venv ] || uv venv --python 3.11 venv
. venv/bin/activate
uv pip install --quiet "python-for-android==2024.1.21" "Cython<3.1" "cmake<4" setuptools wheel appdirs colorama jinja2 sh build toml packaging
python --version
p4a --version
java -version 2>&1 | head -1
