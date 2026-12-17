for p in build-essential git zip unzip openjdk-17-jdk autoconf automake libtool pkg-config zlib1g-dev libncurses-dev cmake libffi-dev libssl-dev python3-venv python3-pip ccache lld; do dpkg -s $p >/dev/null 2>&1 && echo "have $p" || echo "MISSING $p"; done
java -version 2>&1 | head -1
