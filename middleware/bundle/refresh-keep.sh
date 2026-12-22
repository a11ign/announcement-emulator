#!/bin/sh
# Refresh the three keep lists from one run of middleware-spike (A11-836): the run's artifacts keep-<platform> hold what its `trace` jobs made.
#
#     middleware/bundle/refresh-keep.sh [run id]        (with no id: the newest middleware-spike run of the current commit)
#
# It writes keep/linux-x64.txt, keep/linux-arm64.txt and keep/darwin-arm64.txt, or none of them when one is missing. Commit the result. Needs `gh`, signed in. keep/nvda-system-tests.txt is not one of
# the three: it is made on Linux by trace.sh --system-tests.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
PLATFORMS="linux-x64 linux-arm64 darwin-arm64"
cd "$HERE"

RUN="${1:-}"
if [ -z "$RUN" ]; then
  HEAD="$(git rev-parse HEAD)"
  RUN="$(gh run list --workflow middleware-spike.yml --commit "$HEAD" --json databaseId,conclusion --jq 'map(select(.conclusion != "skipped")) | .[0].databaseId // empty')"
  [ -n "$RUN" ] || { echo "no middleware-spike run of $HEAD: push it, or name a run id" >&2; exit 1; }
fi

W="$(mktemp -d)"; trap 'rm -rf "${W:?}"' EXIT
for platform in $PLATFORMS; do
  gh run download "$RUN" --name "keep-$platform" --dir "$W/$platform" && [ -s "$W/$platform/keep-$platform.txt" ] ||
    { echo "run $RUN has no list in the artifact keep-$platform: no list is written" >&2; exit 1; }
done
for platform in $PLATFORMS; do cp "$W/$platform/keep-$platform.txt" "$HERE/keep/$platform.txt"; done
echo "keep lists written from run $RUN"
