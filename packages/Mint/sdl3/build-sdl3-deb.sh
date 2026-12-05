#!/bin/sh
# Build and install SDL3 Debian packages (libsdl3-0, libsdl3-dev) for Linux
# Mint 22 / Ubuntu 24.04, which have none.  packages/Mint/build-deb.sh runs
# this when SDL3 is neither installed nor available from apt.
#
#   packages/Mint/sdl3/build-sdl3-deb.sh
#
# The SDL version is the one in debian/changelog.  The release tarball is
# downloaded from GitHub into this directory (once; put it here yourself to
# build offline) and checked against the SHA-256 below.  OUTPUT (default
# /tmp) receives the .debs; SDL3_TMP (default /tmp/deb-sdl3) is the build
# directory.  The packages are then installed with apt (sudo).
set -e
cd "$(dirname "$0")"; CWD=$(pwd)
VERSION=$(dpkg-parsechangelog -l "$CWD/debian/changelog" -S Version)
UPSTREAM=${VERSION%-*}
ARCH=$(dpkg --print-architecture)
TMP=${SDL3_TMP:-/tmp/deb-sdl3}
OUTPUT=${OUTPUT:-/tmp}

# Checksums of the release tarballs (update with debian/changelog).
case "$UPSTREAM" in
  3.4.22) SHA256=60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427 ;;
  3.4.18) SHA256=9c75cf16330322c217dedd2e0609f1124f1b54b8633e763467b4684d0f4334a3 ;;
  *) echo "No SHA-256 known for SDL $UPSTREAM: add it to $0" >&2; exit 1 ;;
esac
TARBALL=SDL3-$UPSTREAM.tar.gz
URL=https://github.com/libsdl-org/SDL/releases/download/release-$UPSTREAM/$TARBALL

if [ ! -f "$CWD/$TARBALL" ]; then
  echo "Downloading $URL"
  if command -v curl >/dev/null 2>&1; then
    curl -fL --retry 3 -o "$CWD/$TARBALL.part" "$URL"
  else
    wget -O "$CWD/$TARBALL.part" "$URL"
  fi
  mv "$CWD/$TARBALL.part" "$CWD/$TARBALL"
fi
if ! echo "$SHA256  $CWD/$TARBALL" | sha256sum -c - >/dev/null; then
  echo "$CWD/$TARBALL: SHA-256 mismatch (corrupt download?): delete it and retry" >&2
  exit 1
fi

rm -rf "$TMP"
mkdir -p "$TMP" "$OUTPUT"
tar xzf "$CWD/$TARBALL" -C "$TMP"
cd "$TMP/SDL3-$UPSTREAM"
rm -rf debian
cp -a "$CWD/debian" .

# Build dependencies (a temporary libsdl3-build-deps package).
if ! dpkg-checkbuilddeps >/dev/null 2>&1; then
  sudo mk-build-deps --install --remove \
    --tool "apt-get -y --no-install-recommends" debian/control
  rm -f ./*build-deps*
fi

dpkg-buildpackage -us -uc -b
mv ../libsdl3-0_${VERSION}_$ARCH.deb ../libsdl3-dev_${VERSION}_$ARCH.deb "$OUTPUT"/
rm -f ../libsdl3_${VERSION}_*.buildinfo ../libsdl3_${VERSION}_*.changes

sudo apt-get install -y --no-install-recommends \
  "$OUTPUT/libsdl3-0_${VERSION}_$ARCH.deb" "$OUTPUT/libsdl3-dev_${VERSION}_$ARCH.deb"
ls -l "$OUTPUT"/libsdl3-*_${VERSION}_$ARCH.deb
