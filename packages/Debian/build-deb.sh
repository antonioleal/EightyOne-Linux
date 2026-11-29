#!/bin/sh
# Build the EightyOne-Linux Debian package (Debian 13 "trixie" or later:
# SDL3 and wxWidgets 3.2 are needed).
#
#   sudo apt install build-essential devscripts equivs
#   packages/Debian/build-deb.sh          # installs the build dependencies
#                                         # (sudo), then builds the .deb
#   sudo apt install /tmp/eightyone-linux_1.41-1_amd64.deb
#
# The source is the local source tree the script lives in (../..).  OUTPUT
# (default /tmp) receives the .deb; TMP (default /tmp/deb-eightyone) is the
# build directory.
set -e
cd "$(dirname "$0")"; CWD=$(pwd)
NAME=eightyone-linux
VERSION=1.41
TMP=${TMP:-/tmp/deb-eightyone}
OUTPUT=${OUTPUT:-/tmp}

rm -rf "$TMP"
mkdir -p "$TMP" "$OUTPUT"
# The source: the EightyOne-Linux source tree this script lives in
# (packages/Debian, so ../..), as it is on disk, edits included.  Left
# out: git data, build output, the packaging itself, the upstream release
# zips in the top directory and the files .gitignore keeps out.  (No
# wildcard here matches a "/", so ./*.zip is the top directory only.)
SRCTREE=$(cd "$CWD/../.." && pwd)
if [ ! -f "$SRCTREE/CMakeLists.txt" ] || [ ! -d "$SRCTREE/src" ] || [ ! -d "$SRCTREE/port" ]; then
  echo "No EightyOne-Linux source tree in $SRCTREE: run this script from its place in the tree (packages/Debian)" >&2
  exit 1
fi
mkdir -p "$TMP/$NAME-$VERSION"
tar cf - -C "$SRCTREE" --no-wildcards-match-slash \
  --exclude=./.git --exclude=./build --exclude=./test --exclude=./.cache \
  --exclude=./packages --exclude='./*.zip' \
  --exclude='*.o' --exclude='*.ppm' --exclude=__pycache__ \
  --exclude=divIDETest.hdf --exclude=ZXCFTest.hdf --exclude=FatTest.vhd \
  . | tar xf - -C "$TMP/$NAME-$VERSION"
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
