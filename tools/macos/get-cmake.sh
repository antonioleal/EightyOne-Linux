#!/bin/bash
#
# get-cmake.sh - print the path of the cmake program to build with.
#
# Usage: tools/macos/get-cmake.sh [--bundled]
#
# The installed cmake when there is one (3.16 or later); otherwise
# Kitware's universal CMake for macOS, downloaded once into deps/cmake
# (checked against the SHA-256 below).  --bundled always uses the
# downloaded one.  Messages go to stderr: use it as
#
#   CMAKE=$(tools/macos/get-cmake.sh)
#
# build.sh, tools/macos/build-deps.sh and packages/macOS/make-dmg.sh do.

set -euo pipefail

CMAKE_VERSION=4.4.5
CMAKE_ARCHIVE=cmake-$CMAKE_VERSION-macos-universal.tar.gz
CMAKE_URL=https://github.com/Kitware/CMake/releases/download/v$CMAKE_VERSION/$CMAKE_ARCHIVE
CMAKE_SHA256=679e77a96b9ef9484cc6c1445255fc4f84206b48a65420efbedf16bdab55fbff
MINIMUM=3.16    # cmake_minimum_required in CMakeLists.txt

TOP=$(cd "$(dirname "$0")/../.." && pwd)
DEPS=$TOP/deps
BUNDLED=$DEPS/cmake/cmake-$CMAKE_VERSION-macos-universal/CMake.app/Contents/bin/cmake

# version_ok <cmake>: true if it runs and is at least $MINIMUM
version_ok() {
        local v
        v=$("$1" --version 2>/dev/null | sed -n 's/^cmake version \([0-9][0-9]*\.[0-9][0-9]*\).*/\1/p')
        [ -n "$v" ] || return 1
        [ "$(printf '%s\n%s\n' "$MINIMUM" "$v" | sort -t. -k1,1n -k2,2n | head -1)" = "$MINIMUM" ]
}

if [ "${1:-}" != --bundled ]; then
        installed=$(command -v cmake || true)
        if [ -n "$installed" ] && version_ok "$installed"; then
                echo "$installed"
                exit 0
        fi
fi

if [ ! -x "$BUNDLED" ]; then
        archive=$DEPS/downloads/$CMAKE_ARCHIVE
        mkdir -p "$DEPS/downloads"
        if [ ! -f "$archive" ]; then
                echo "==> Downloading CMake $CMAKE_VERSION" >&2
                curl -fL --retry 3 -o "$archive.part" "$CMAKE_URL" >&2
                mv "$archive.part" "$archive"
        fi
        if ! echo "$CMAKE_SHA256  $archive" | shasum -a 256 -c - >/dev/null; then
                echo "Checksum mismatch for $archive (delete it to download again)" >&2
                exit 1
        fi
        rm -rf "$DEPS/cmake"
        mkdir -p "$DEPS/cmake"
        tar -xzf "$archive" -C "$DEPS/cmake"
        # Downloaded with curl, so not quarantined; Kitware signs CMake.app.
fi
version_ok "$BUNDLED" || { echo "The downloaded CMake does not run: $BUNDLED" >&2; exit 1; }
echo "$BUNDLED"
