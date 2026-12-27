#!/bin/sh
# A11-1057: one copy (a run of the corpus: its Playwright runner, browser and runtimes) under a memory limit of its own, held by the kernel. A page over it ends alone and is reported as not read (copy_limit.py).
#
#     middleware/agreement/copy_limit.sh <workers> <command>...      the limit is COPY_MIB (budget.sh) for each worker; COPY_LIMIT_MIB names another, for a test of the limit
#
# Run a script that opens saved pages in a browser through it: a browser otherwise asks systemd for a group of its own and leaves the one that holds it.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/budget.sh"
workers="${1:?the workers of the run}"; shift
exec python3 "$HERE/copy_limit.py" run --workers "$workers" --each-mib "${COPY_LIMIT_MIB:-$COPY_MIB}" -- "$@"
