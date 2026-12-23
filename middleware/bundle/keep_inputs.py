#!/usr/bin/env python3
"""git diff --no-renames --name-only <base> <head> | python3 middleware/bundle/keep_inputs.py

Prints `true` when a changed file decides what the keep lists (keep/<platform>.txt) hold, and `false` otherwise (A11-836). This is the one list of those files. middleware-spike.yml asks it whether a
pull request needs the macOS trace, and ci.yml whether its `gate` waits for the traces. Each must be a path middleware-spike.yml runs on, or the gate would wait for a run that never starts
(middleware/src/ci-shape.test.ts).
"""
import sys

INPUTS = (
    'pins.env',                                  # the NVDA and Python pins
    'middleware/bundle/trace.sh',                # the trace tool: what it runs, how the list is made from it, and what records a read
    'middleware/bundle/keep.py',
    'middleware/bundle/compare_bundles.py',
    'middleware/runtime/import_trace.py',
)
LISTS = 'middleware/bundle/keep/'


def decides(path):
    return path in INPUTS or path.startswith(LISTS)


if __name__ == '__main__': print('true' if any(decides(line.rstrip('\n')) for line in sys.stdin) else 'false')
