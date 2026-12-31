#!/bin/sh
# Put MathCAT where NVDA looks for it (A11-1169): the rules NVDA pins and the library of the crate version NVDA pins, in <assets>, which is include/nvda-mathcat/assets beside NVDA's appDir
# (source/NVDAState.py, mathCATDir). NVDA's Windows-only libmathcat_py.pyd is left out. setup.sh and middleware/bundle/build.sh run this; the revisions are pins.env's.
#
#     middleware/bundle/mathcat/install.sh <linux-x64|linux-arm64|darwin-arm64> <assets> <python>
#
# linux-x64 takes the upstream release's library, and refuses it unless its sha256 is the pinned one. The other two have no upstream build: the tagged source is built here with cargo, against the
# Cargo.lock beside this file, for <python>. Needs git, curl, python3, and cargo for the two that build.
set -eu
PLATFORM="${1:?platform: linux-x64, linux-arm64 or darwin-arm64}"
ASSETS="${2:?the assets directory to make}"
PYTHON_BIN="${3:?the python the library is built for}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
. "$REPO/pins.env"
case "$PLATFORM" in
  linux-x64|linux-arm64|darwin-arm64) ;;
  *) echo "no MathCAT for $PLATFORM" >&2; exit 2 ;;
esac
# the physical path: what is mapped out of the binary below is compared as text, and macOS's temporary directory is a link
W="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "${W:?}"' EXIT
STALL_SECONDS="${STALL_SECONDS:-20}"      # as build.sh: a connection that hangs is given up and tried again
export GIT_HTTP_LOW_SPEED_LIMIT=1024 GIT_HTTP_LOW_SPEED_TIME="$STALL_SECONDS"

if [ "$PLATFORM" = linux-x64 ]; then
  curl -fsSL --connect-timeout "$STALL_SECONDS" --speed-limit 1024 --speed-time "$STALL_SECONDS" --retry 8 --retry-all-errors -o "$W/library.zip" \
    "https://github.com/daisy/MathCATForPython/releases/download/$MATHCAT_PY_TAG/libmathcat_py-64-3.11-linux.zip"
  SUM="$(sha256sum "$W/library.zip" | cut -d' ' -f1)"
  [ "$SUM" = "$MATHCAT_PY_SHA256_LINUX_X64" ] || { echo "MathCATForPython $MATHCAT_PY_TAG for linux-x64 is not the pinned build" >&2; exit 1; }
  python3 -I -m zipfile -e "$W/library.zip" "$W/unpacked"
  LIBRARY="$W/unpacked/libmathcat_py.so"
else
  sh "$REPO/emu/pinned_checkout.sh" "$W/binding" https://github.com/daisy/MathCATForPython "$MATHCAT_PY_REV"
  cp "$HERE/Cargo.lock" "$W/binding/Cargo.lock"
  # nothing of where it was built stays in the library, so that two builds are the same bytes (release-bundles.yml)
  RUSTFLAGS="--remap-path-prefix=$W=/build --remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=/cargo"
  # macOS links a Python extension with its symbols left for the interpreter to give (nothing in this source asks for that), and records the output's own path in the library unless it is told a name
  case "$PLATFORM" in
    linux-*) RUSTFLAGS="$RUSTFLAGS -C link-arg=-Wl,--build-id=none" ;;
    darwin-*) RUSTFLAGS="$RUSTFLAGS -C link-arg=-undefined -C link-arg=dynamic_lookup -C link-arg=-Wl,-install_name,@rpath/libmathcat_py.so" ;;
  esac
  ( cd "$W/binding" && RUSTFLAGS="$RUSTFLAGS" CARGO_PROFILE_RELEASE_STRIP=symbols CARGO_TARGET_DIR="$W/target" PYO3_PYTHON="$PYTHON_BIN" cargo build --release --locked )
  case "$PLATFORM" in
    darwin-*) LIBRARY="$W/target/release/liblibmathcat_py.dylib" ;;
    *) LIBRARY="$W/target/release/liblibmathcat_py.so" ;;
  esac
fi

sh "$REPO/emu/pinned_checkout.sh" "$W/rules" https://github.com/nvaccess/nvda-mathcat "$NVDA_MATHCAT_REV"
mkdir -p "$ASSETS"
rm -rf "${ASSETS:?}/Rules"
cp -R "$W/rules/assets/Rules" "$ASSETS/Rules"
cp "$LIBRARY" "$ASSETS/libmathcat_py.so"      # the name Python imports on Linux and macOS alike
