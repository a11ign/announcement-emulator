#!/bin/sh
# A11-645: the table of units of a pass and its pages (README.md). dev_loop.sh and production_exam.sh call this after they have scored; it is run again by hand on any pass already scored.
#
#   sh units.sh build <a pass's out folder> <its readings folder> [--proof <split-proof.json>]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
[ "${1:-}" = build ] && [ $# -ge 3 ] || { echo "usage: units.sh build <out> <readings> [--proof <split-proof.json>]" >&2; exit 64; }
shift
python3 -I "$HERE/build_units.py" "$@"      # also removes what an earlier build left, so that a build that fails leaves nothing to read
node "$HERE/units.mjs" build "$1"
python3 -I "$HERE/units_view.py" "$1"
