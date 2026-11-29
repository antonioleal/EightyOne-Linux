#!/bin/sh
# Build the EightyOne-Linux Debian package (Debian 13 "trixie" or later:
# SDL3 and wxWidgets 3.2 are needed).
#
#   sudo apt install build-essential devscripts equivs
#   packages/Debian/build-deb.sh          # installs the build dependencies
#                                         # (sudo), then builds the .deb
#   sudo apt install /tmp/eightyone-linux_1.41-1_amd64.deb
#
# The source is the git tree (HEAD) this script lives in, or
# eightyone-linux-1.41.tar.gz next to it.  OUTPUT (default /tmp) receives
# the .deb; TMP (default /tmp/deb-eightyone) is the build directory.
set -e
cd "$(dirname "$0")"; CWD=$(pwd)
NAME=eightyone-linux
VERSION=1.41
TMP=${TMP:-/tmp/deb-eightyone}
OUTPUT=${OUTPUT:-/tmp}

rm -rf "$TMP"
mkdir -p "$TMP" "$OUTPUT"
if [ -f "$CWD/$NAME-$VERSION.tar.gz" ]; then
  tar xf "$CWD/$NAME-$VERSION.tar.gz" -C "$TMP"
  [ -d "$TMP/$NAME-$VERSION" ] || mv "$TMP"/*/ "$TMP/$NAME-$VERSION"
elif git -C "$CWD/../.." rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$CWD/../.." archive --format=tar --prefix=$NAME-$VERSION/ HEAD | tar xf - -C "$TMP"
else
  echo "Source not found: put $NAME-$VERSION.tar.gz in $CWD" >&2
  exit 1
fi
cd "$TMP/$NAME-$VERSION"
rm -rf debian
cp -a "$CWD/debian" .

# Build dependencies (a temporary eightyone-linux-build-deps package).
if ! dpkg-checkbuilddeps >/dev/null 2>&1; then
  sudo mk-build-deps --install --remove \
    --tool "apt-get -y --no-install-recommends" debian/control
  rm -f ./*build-deps*
fi

dpkg-buildpackage -us -uc -b
mv ../${NAME}_${VERSION}-*.deb "$OUTPUT"/
ls -l "$OUTPUT"/${NAME}_${VERSION}-*.deb
