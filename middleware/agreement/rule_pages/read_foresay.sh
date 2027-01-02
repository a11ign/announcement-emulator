#!/bin/sh
# A11-1298: Foresay reads a set of rule pages with the corpus project that dev_loop.sh reads with, in each build, and what it said is kept beside NVDA's. No second reader.
#
#     middleware/agreement/rule_pages/read_foresay.sh <pages dir> <loop home> <results dir>
#
# <loop home> is a DEV_LOOP_HOME whose projects a pass built at this tree (`projects/<build>`, `cache/<build>`); this script builds nothing. Run it under `atomaut budget run --jobs=4`.
set -eu
pages="$(realpath "${1:?the pages of a set}")"; home="$(realpath "${2:?the loop home}")"; mkdir -p "${3:?the results}"; results="$(realpath "$3")"
HERE="$(cd "$(dirname "$0")" && pwd)"; AGREEMENT="$(dirname "$HERE")"
work="$(mktemp -d)"; server=""
trap 'if [ -n "$server" ]; then kill "$server" 2>/dev/null || true; fi; rm -rf "${work:?}"' EXIT
(cd "$AGREEMENT" && exec python3 -m rule_pages.serve "$pages" 127.0.0.1 0 > "$work/port") &
server=$!
tries=0; while [ ! -s "$work/port" ]; do tries=$((tries + 1)); [ "$tries" -le 100 ] || { echo "read_foresay.sh: the pages were not served" >&2; exit 1; }; sleep 0.1; done
python3 -c 'import json, sys; print(json.dumps([{"address": "http://127.0.0.1:%s/%s.html" % (sys.argv[2], page["page"])} for page in json.load(open(sys.argv[1]))["pages"]]))' "$pages/cases.json" "$(cat "$work/port")" > "$work/pages.json"
export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1      # as dev_loop.sh reads
for project in "$home"/projects/*; do
  build="$(basename "$project")"
  (cd "$project" && rm -rf test-results playwright-report && ANNOUNCEMENT_EMULATOR_PATH="$home/cache/$build" CORPUS_PAGES="$work/pages.json" sh "$AGREEMENT/copy_limit.sh" 3 npx playwright test --project=corpus)
  (cd "$AGREEMENT" && python3 -m rule_pages foresay "$project/test-results/report.json" --build "$build" --out "$results/foresay-$build.json")
done
