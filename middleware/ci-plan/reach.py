#!/usr/bin/env python3
"""git diff --no-renames --name-only <base> <head> | python3 middleware/ci-plan/reach.py <the event's name>

Prints, as GitHub outputs, which of ci.yml's jobs and heavy groups a change needs (A11-1263): `documents-only`, `<group>=true|false` for each group, `browser` for `runtime-browser`, and `sample-suite-parts`, the matrix of
that job's parts. `DRAFT=true` says the pull request is a draft, which starts no browser job.

A change of documents alone (DOCUMENTS) needs nothing, on a pull request and in the merge queue. Any other change is narrowed on a pull request only: for any other event, the merge queue's among them,
everything is reached, so the queue runs everything on the code that will land.

What cannot be told runs: a changed file that no list names reaches every group, and so does an empty diff. The lists are whole folders, drawn from what the groups import and open (`strace -f -e trace=openat`
over the runtime and agreement suites). A list that misses a file costs one thrown-out queue entry and never a broken main, as the queue runs every group.
"""
import fnmatch, json, os, sys

# the documents that no test, build, package or program reads, so that a change of these alone runs no job but the one that asks. Found by taking them all out of a clone and running the suites (A11-1263).
# A document that one does read is left off: docs/announcement-emulator-spike.md (middleware/bundle/test_bundle.py), docs/release-decisions.md (src/package-files.test.ts), everything under middleware/,
# CLAUDE.md, the READMEs and .changeset/ (src/release-notes-wording.test.ts). test_reach.py holds that no code names one of these as a file
DOCUMENTS = ('.acceptance/*', 'SECURITY.md', 'docs/box-tree-*.md', 'docs/two-readers-*.md', 'docs/foresay-standalone/*.md', 'docs/rename-to-foresay/*.md')

# no heavy group reads these; the `middleware` job, which runs for every change but documents alone, may. The package's own tests are rstest's, and `*` matches `/` too
NOTHING = ('.acceptance/*', '.changeset/*', 'docs/*', 'middleware/src/*.test.ts', 'foresay-playwright/src/*.test.ts', 'middleware/src/ci-shape.types.ts', 'middleware/test-setup/private-tmp*')

# a change here can change what any job does: the workflow, this plan, the pins and what is installed
EVERYTHING = ('.github/workflows/ci.yml', 'middleware/ci-plan/*', 'pins.env', 'package.json', 'pnpm-lock.yaml', 'pnpm-workspace.yaml', 'middleware/package.json', 'foresay-playwright/package.json')

# what the runtime is built from (middleware/bundle/build.sh) and what its tests and the agreement measure share
EMULATOR = ('emu/*', 'q2/*', 'q3/*', 'LICENSE', 'middleware/runtime/*', 'middleware/bundle/*')
PACKAGE = ('middleware/src/*', 'middleware/rslib.config.ts', 'middleware/tsconfig*.json', 'middleware/pins.json', 'middleware/supported-versions.json',
           'foresay-playwright/src/*', 'foresay-playwright/facade/*', 'foresay-playwright/rslib.config.ts', 'foresay-playwright/tsconfig*.json', 'middleware/test-setup/core-from-source.mjs')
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


def documents_only(paths):
    """Whether every changed file is a document that nothing reads. No paths is a change that cannot be told."""
    changed = [path for path in paths if path]
    return bool(changed) and all(matches(path, DOCUMENTS) for path in changed)


def asked(event, paths, draft):
    """The lines of $GITHUB_OUTPUT: whether the change is of documents alone, the groups that are a step or a job's, whether `runtime-browser` runs, then the matrix of `sample-suite`."""
    documents = documents_only(paths)
    groups = dict.fromkeys(GROUPS, False) if documents else reached(paths if event == 'pull_request' else [])
    parts = [part for part in PARTS if groups[part] and not draft]
    flags = {'documents-only': documents, **{group: runs for group, runs in groups.items() if group not in PARTS}, 'browser': groups['runtime'] and not draft}
    return [f'{name}={str(value).lower()}' for name, value in flags.items()] + [f'sample-suite-parts={json.dumps(parts)}']


if __name__ == '__main__':
    print('\n'.join(asked(sys.argv[1], [line.rstrip('\n') for line in sys.stdin], os.environ.get('DRAFT') == 'true')))
