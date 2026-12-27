#!/bin/sh
# Leave <dir> checked out at <revision>, the full hash of a commit of <url> (A11-1017): setup.sh runs it for NVDA and CLDR, so that a folder made before a pin moved follows it.
# A plain checkout: local changes in the way of it stop it with git's own message, and nothing is discarded.
# What was checked out before stays under refs/before-pin/, so that a commit made on the detached HEAD is not lost with the move.
#
#     emu/pinned_checkout.sh <dir> <url> <revision>
set -eu
DIR="${1:?directory}"
URL="${2:?url}"
REVISION="${3:?revision}"
[ -d "$DIR/.git" ] || git clone --filter=blob:none "$URL" "$DIR"
[ "$(git -C "$DIR" rev-parse HEAD)" != "$REVISION" ] || exit 0
git -C "$DIR" cat-file -e "$REVISION^{commit}" 2>/dev/null || git -C "$DIR" fetch origin "$REVISION"
git -C "$DIR" update-ref "refs/before-pin/$(git -C "$DIR" rev-parse HEAD)" HEAD
git -C "$DIR" checkout "$REVISION"
