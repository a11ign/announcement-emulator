#!/usr/bin/env python3
"""git diff --no-renames --name-only <base> <head> | python3 middleware/ci-plan/reach.py <the event's name>

Prints, as GitHub outputs, which of ci.yml's heavy groups a change can affect (A11-1263): `<group>=true|false` for each, and `sample-suite-parts`, the matrix of that job's parts. Only a pull request is narrowed:
for any other event, the merge queue's among them, everything is reached, so the queue runs everything on the code that will land.

What cannot be told runs: a changed file that no list names reaches every group, and so does an empty diff. The lists are whole folders, drawn from what the groups import and open (`strace -f -e trace=openat`
over the runtime and agreement suites). A list that misses a file costs one thrown-out queue entry and never a broken main, as the queue runs every group.
"""
import fnmatch, json, sys

# no heavy group reads these; the `middleware` job, which always runs, may. The package's own tests are rstest's, and `*` matches `/` too
NOTHING = ('.acceptance/*', '.changeset/*', 'docs/*', 'middleware/src/*.test.ts', 'middleware/src/ci-shape.types.ts', 'middleware/test-setup/*')

# a change here can change what any job does: the workflow, this plan, the pins and what is installed
EVERYTHING = ('.github/workflows/ci.yml', 'middleware/ci-plan/*', 'pins.env', 'package.json', 'pnpm-lock.yaml', 'pnpm-workspace.yaml', 'middleware/package.json')

# what the runtime is built from (middleware/bundle/build.sh) and what its tests and the agreement measure share
EMULATOR = ('emu/*', 'q2/*', 'q3/*', 'LICENSE', 'middleware/runtime/*', 'middleware/bundle/*')
PACKAGE = ('middleware/src/*', 'middleware/rslib.config.ts', 'middleware/tsconfig*.json', 'middleware/pins.json', 'middleware/supported-versions.json')
MEASURE = ('middleware/agreement/*', 'middleware/sample-suite/*')
# what the memory limits' and the readings' tests import beyond the measure itself (measure.py reads q3/shapes.py, and on from there)
IMPORTED_BY_MEASURE = ('emu/*', 'q3/*', 'middleware/runtime/replay.py')

GROUPS = {
    # the runtime suite with NVDA's source and in a browser, and the agreement measure's tests that need NVDA's source
    'runtime': EMULATOR + PACKAGE + MEASURE + ('middleware/test-site/*', 'middleware/runtime-suite/*', 'middleware/results/*', 'middleware/docs/rules.md', 'setup.sh'),
    'agreement': EMULATOR + PACKAGE + MEASURE + ('middleware/results/*', 'middleware/docs/*', 'CLAUDE.md', '.github/workflows/*', 'setup.sh'),
    'benchmark': EMULATOR + PACKAGE + ('middleware/benchmark/*', 'middleware/agreement/*'),
    # the packed package, installed and read by keys
    'core': EMULATOR + PACKAGE + ('middleware/core-check/*', 'middleware/test-site/*', 'middleware/README.md', 'middleware/LICENSE', 'middleware/NOTICE'),
    # the parts of `sample-suite`. They run with no Foresay: the suite's own pages and helpers, which read page_script.py, and for the other two the memory limits and readings of the agreement measure
    'suite': ('middleware/sample-suite/*', 'middleware/runtime/page_script.py'),
    'memory-limit': MEASURE + IMPORTED_BY_MEASURE,
    'readings-and-keys': MEASURE + IMPORTED_BY_MEASURE,
}
PARTS = ('suite', 'memory-limit', 'readings-and-keys')

def matches(path, patterns): return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)


def reached(paths):
    """{group: whether the change in `paths` can affect it}. No paths is a change that cannot be told."""
    changed = [path for path in paths if path and not matches(path, NOTHING)]
    every_file_is_told = all(not matches(path, EVERYTHING) and any(matches(path, patterns) for patterns in GROUPS.values()) for path in changed)
    everything = not any(paths) or not every_file_is_told
    return {group: everything or any(matches(path, patterns) for path in changed) for group, patterns in GROUPS.items()}


def outputs(groups):
    """The lines of $GITHUB_OUTPUT: the groups that are a job or a step, then the matrix of `sample-suite`."""
    lines = [f'{group}={str(runs).lower()}' for group, runs in groups.items() if group not in PARTS]
    return lines + [f'sample-suite-parts={json.dumps([part for part in PARTS if groups[part]])}']


if __name__ == '__main__':
    event = sys.argv[1]
    paths = [line.rstrip('\n') for line in sys.stdin] if event == 'pull_request' else []
    print('\n'.join(outputs(reached(paths))))
