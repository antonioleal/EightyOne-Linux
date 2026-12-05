#!/bin/bash
#
# build-deps.sh - download and build the libraries the macOS front end is
# linked with: wxWidgets and SDL3, as static universal (arm64 + x86_64)
# libraries.  The versions are those of SlackBuilds.org (Slackware 15.0).
#
# Usage: tools/macos/build-deps.sh [-f] [-j N]
#
#   -f      rebuild even if the libraries are already built
#   -j N    parallel jobs (default: number of CPUs)
#
# Everything goes to deps/ at the top of the source tree (not in git):
#   deps/downloads   the release archives (checked against a SHA-256 below;
#                    put them there by hand to build offline)
#   deps/src, deps/build   unpacked sources and build trees (removable)
#   deps/macos       the installed libraries: CMakeLists.txt finds them here
#
# build.sh runs this script when deps/macos is missing or out of date, so
# it does not normally need to be run by hand.

set -euo pipefail

WX_VERSION=3.2.12
WX_ARCHIVE=wxWidgets-$WX_VERSION.tar.bz2
WX_URL=https://github.com/wxWidgets/wxWidgets/releases/download/v$WX_VERSION/$WX_ARCHIVE
WX_SHA256=a62719bb5e1dcc41c1a6fc1eecd499c7ee8521f70402c7b1bb3342a1e16344e0

SDL_VERSION=3.4.22
SDL_ARCHIVE=SDL3-$SDL_VERSION.tar.gz
SDL_URL=https://github.com/libsdl-org/SDL/releases/download/release-$SDL_VERSION/$SDL_ARCHIVE
SDL_SHA256=60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427

# Big Sur is the first macOS release for Apple Silicon.
DEPLOYMENT_TARGET=11.0
ARCHS="arm64;x86_64"

TOP=$(cd "$(dirname "$0")/../.." && pwd)
DEPS=$TOP/deps
PREFIX=$DEPS/macos
STAMP_TEXT="wxWidgets $WX_VERSION, SDL3 $SDL_VERSION, $ARCHS, macOS $DEPLOYMENT_TARGET"
JOBS=$(sysctl -n hw.ncpu 2>/dev/null || echo 2)
FORCE=0

while [ $# -gt 0 ]; do
        case "$1" in
        -f)  FORCE=1 ;;
        -j)  shift; JOBS=${1:?-j needs a number} ;;
        -j*) JOBS=${1#-j} ;;
        -h|--help) sed -n '3,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *)   echo "Unknown option: $1" >&2; exit 2 ;;
        esac
        shift
done

if [ "$FORCE" = 0 ] && [ -f "$PREFIX/.stamp" ] && [ "$(cat "$PREFIX/.stamp")" = "$STAMP_TEXT" ]; then
        echo "==> wxWidgets $WX_VERSION and SDL3 $SDL_VERSION are already built in deps/macos"
        exit 0
fi

for tool in make curl shasum tar; do
        command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 1; }
done
# The cmake to use: $CMAKE (CMakeLists.txt passes its own), else the
# installed one, else one downloaded by get-cmake.sh.
CMAKE=${CMAKE:-$("$TOP/tools/macos/get-cmake.sh")}

xcrun --show-sdk-path >/dev/null 2>&1 || {
        echo "The macOS SDK is missing: install the Xcode command line tools (xcode-select --install)" >&2
        exit 1
}

# fetch <url> <file> <sha256>
fetch() {
        local file=$DEPS/downloads/$2
        mkdir -p "$DEPS/downloads"
        if [ ! -f "$file" ]; then
                echo "==> Downloading $2"
                curl -fL --retry 3 -o "$file.part" "$1"
                mv "$file.part" "$file"
        fi
        if ! echo "$3  $file" | shasum -a 256 -c - >/dev/null; then
                echo "Checksum mismatch for $file (delete it to download again)" >&2
                exit 1
        fi
}

# unpack <archive> <directory name inside it>
unpack() {
        rm -rf "$DEPS/src/$2"
        mkdir -p "$DEPS/src"
        tar -xf "$DEPS/downloads/$1" -C "$DEPS/src"
}

COMMON=(
        -DCMAKE_BUILD_TYPE=Release
        -DCMAKE_OSX_ARCHITECTURES="$ARCHS"
        -DCMAKE_OSX_DEPLOYMENT_TARGET=$DEPLOYMENT_TARGET
        -DCMAKE_INSTALL_PREFIX="$PREFIX"
        -DCMAKE_INSTALL_LIBDIR=lib
)

fetch "$SDL_URL" "$SDL_ARCHIVE" "$SDL_SHA256"
fetch "$WX_URL" "$WX_ARCHIVE" "$WX_SHA256"

rm -rf "$PREFIX" "$DEPS/build"

# ---------------------------------------------------------------- SDL3 ---
echo "==> Building SDL3 $SDL_VERSION"
unpack "$SDL_ARCHIVE" "SDL3-$SDL_VERSION"
"$CMAKE" -S "$DEPS/src/SDL3-$SDL_VERSION" -B "$DEPS/build/sdl3" "${COMMON[@]}" \
        -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TEST_LIBRARY=OFF \
        -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_INSTALL_DOCS=OFF >/dev/null
"$CMAKE" --build "$DEPS/build/sdl3" -j"$JOBS"
"$CMAKE" --install "$DEPS/build/sdl3" >/dev/null

# ----------------------------------------------------------- wxWidgets ---
# Static, Cocoa, with its own copies of the image and regex libraries; zlib
# is the system's (the emulator core uses it too).  The parts EightyOne
# does not use are left out.
echo "==> Building wxWidgets $WX_VERSION"
unpack "$WX_ARCHIVE" "wxWidgets-$WX_VERSION"
"$CMAKE" -S "$DEPS/src/wxWidgets-$WX_VERSION" -B "$DEPS/build/wx" "${COMMON[@]}" \
        -DwxBUILD_SHARED=OFF -DwxBUILD_MONOLITHIC=OFF \
        -DwxBUILD_SAMPLES=OFF -DwxBUILD_TESTS=OFF -DwxBUILD_DEMOS=OFF \
        -DwxBUILD_BENCHMARKS=OFF -DwxBUILD_INSTALL=ON \
        -DwxUSE_ZLIB=sys -DwxUSE_LIBPNG=builtin -DwxUSE_LIBJPEG=builtin \
        -DwxUSE_LIBTIFF=builtin -DwxUSE_EXPAT=builtin -DwxUSE_REGEX=builtin \
        -DwxUSE_NANOSVG=builtin -DwxUSE_LIBLZMA=OFF \
        -DwxUSE_WEBVIEW=OFF -DwxUSE_STC=OFF -DwxUSE_MEDIACTRL=OFF \
        -DwxUSE_OPENGL=OFF -DwxUSE_GLCANVAS=OFF -DwxUSE_RIBBON=OFF \
        -DwxUSE_PROPGRID=OFF -DwxUSE_RICHTEXT=OFF -DwxUSE_AUI=OFF \
        -DwxUSE_XRC=OFF -DwxUSE_QA=OFF >/dev/null
"$CMAKE" --build "$DEPS/build/wx" -j"$JOBS"
"$CMAKE" --install "$DEPS/build/wx" >/dev/null

echo "$STAMP_TEXT" > "$PREFIX/.stamp"
rm -rf "$DEPS/build" "$DEPS/src"
echo "==> Done: $PREFIX"
