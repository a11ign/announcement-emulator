#!/bin/sh
# A11-741: the runner-side end of production-exam.yml's `record` mode: turn the recordings of a shard into its digest, and let only the digest leave.
#
#     middleware/agreement/record_digest.sh <the folder of the recordings> <the run folder of the shard>
#
# Fails (and writes no digest.json) when there is no recording, when the digest cannot be made, or when it holds no page. The recordings hold whole pages' trees: they are deleted either way.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
rec="${1:?the folder of the recordings}"; run="${2:?the run folder of the shard}"
trap 'rm -rf "${rec:?}"' EXIT
set -- "$rec"/*.jsonl
[ -e "$1" ] || { echo "record_digest.sh: no recording in $rec" >&2; exit 1; }
python3 "$HERE/macos_gap.py" digest "$@" --out "$run/digest.json"
python3 -c 'import json, sys; sys.exit(0 if json.load(open(sys.argv[1])) else 1)' "$run/digest.json" || { rm -f "${run:?}/digest.json"; echo "record_digest.sh: the digest holds no page" >&2; exit 1; }
