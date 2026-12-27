#!/bin/sh
# Leave <dir> checked out at <revision>, the full hash of a commit of <url> (A11-1017): setup.sh runs it for NVDA and CLDR, so that a folder made before a pin moved follows it.
# It fetches that commit alone, never its history: NVDA's is hundreds of thousands of objects, and writing them holds the disk for minutes. In a clone that has history, that history stays;
# git records the repository as shallow at the new commit.
# A plain checkout: local changes in the way of it stop it with git's own message, and nothing is discarded.
# What was checked out before stays under refs/before-pin/, so that a commit made on the detached HEAD is not lost with the move.
#
#     emu/pinned_checkout.sh <dir> <url> <revision>
set -eu
DIR="${1:?directory}"
URL="${2:?url}"
REVISION="${3:?revision}"
if [ ! -d "$DIR/.git" ]; then
  [ ! -d "$DIR" ] || [ -z "$(ls -A "$DIR")" ] || { echo "$DIR is not empty and is no git checkout: left as it is" >&2; exit 1; }
  git init -q "$DIR"
fi
git -C "$DIR" remote get-url origin >/dev/null 2>&1 || git -C "$DIR" remote add origin "$URL"
BEFORE="$(git -C "$DIR" rev-parse -q --verify HEAD || true)"      # empty where nothing was ever checked out
[ "$BEFORE" != "$REVISION" ] || exit 0
# GIT_ALLOW_PROTOCOL=none: in a partial clone, asking for a commit that is not there fetches it, with all of its history. So the question is allowed no transport (GIT_NO_LAZY_FETCH says that too, but older git ignores it)
GIT_ALLOW_PROTOCOL=none git -C "$DIR" cat-file -e "$REVISION^{commit}" 2>/dev/null || git -C "$DIR" fetch --depth 1 origin "$REVISION"
[ -z "$BEFORE" ] || git -C "$DIR" update-ref "refs/before-pin/$BEFORE" "$BEFORE"
git -C "$DIR" checkout "$REVISION"
