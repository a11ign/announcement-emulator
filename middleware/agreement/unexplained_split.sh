#!/bin/sh
# A11-627: the unexplained stops of one development pass, split into the fleet's page state and ours (unexplained_split.py).
#
#     sh unexplained_split.sh <the pass's out folder> <its readings folder>
#
# The saved pages are served while the browser presses, under the lock a reading takes: one of either at a time on this host.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
[ $# -eq 2 ] || { echo "usage: sh unexplained_split.sh <pass out folder> <pass readings folder>" >&2; exit 2; }
OUT="$(cd "$1" && pwd)"; READINGS="$(cd "$2" && pwd)"
HOME_DIR="${DEV_LOOP_HOME:-$HOME/.local/share/a11ign/dev-loop}"
export FROZEN_HOME="${FROZEN_HOME:-$HOME/.local/share/a11ign/frozen-pages}"

mkdir -p "$HOME/.local/share/a11ign"; exec 9> "$HOME/.local/share/a11ign/dev-loop-reading.lock"
flock -n 9 || { echo "unexplained_split.sh: a reading is running: one at a time: $(python3 "$HERE/reading_turn.py" holder "$HOME/.local/share/a11ign/dev-loop-reading.lock")" >&2; exit 2; }
python3 "$HERE/unexplained_split.py" job "$OUT/split-job.json" "$OUT/scored/frozen-pages"
FROZEN_BIND="${FROZEN_BIND:-$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$FROZEN_HOME/serve.json")}"
export FROZEN_BIND
PROJECT="$(ls -d "$HOME_DIR"/projects/*/package.json | tail -1)"
# the shared server (A11-722) is a service no run owns: read as it is, never started or stopped here. Where none runs, this run serves its own and stops it.
if ! sh "$HERE/frozen_pages.sh" serving; then
  sh "$HERE/frozen_pages.sh" serve-start "$FROZEN_BIND" 18100 > /dev/null 9>&- || { echo "unexplained_split.sh: the snapshot server did not start" >&2; exit 1; }
  trap 'sh "$HERE/frozen_pages.sh" serve-stop > /dev/null || true' EXIT
fi
trap 'exit 130' INT TERM
timeout 600 node "$HERE/unexplained_split.mjs" "$PROJECT" "$FROZEN_HOME/serve.json" "$OUT/split-job.json" "$OUT/split-proof.json" 9>&-
python3 "$HERE/unexplained_split.py" table "$OUT" "$READINGS" "$OUT/split-proof.json" > "$OUT/unexplained-split.txt"
cat "$OUT/unexplained-split.txt"
