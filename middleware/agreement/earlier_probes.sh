#!/bin/sh
# A11-1173: measures where each page's walk really starts (earlier_probes.mjs), before the pages file is read. Nothing is done for a pages file in which no page has `earlierTabs`.
#
#     middleware/agreement/earlier_probes.sh <project> <pages.json> <cache dir> <workers> [<serve.json>...]
#
# It runs in the project, so that it has that project's Chromium, and under copy_limit.sh, as every script that opens saved pages does (A11-1057).
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
project="${1:?the project}"; pages="$(realpath "${2:?the pages file}")"; cache="${3:?the cache dir}"; workers="${4:?the workers}"; shift 4
grep -q '"earlierTabs"' "$pages" || exit 0
# the serve.json files become --serve options
n=$#
while [ "$n" -gt 0 ]; do set -- "$@" --serve "$1"; shift; n=$((n - 1)); done
cd "$project"
# this is no copy of the reading: it writes no line among the copies' peaks, and reports none
unset COPY_LIMIT_LOG FORESAY_EVENTS
exec sh "$HERE/copy_limit.sh" "$workers" node "$HERE/earlier_probes.mjs" "$pages" "$cache" --concurrency "$workers" "$@"
