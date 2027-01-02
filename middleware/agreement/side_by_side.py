"""Runs the agreement measure's tests side by side, one process for each group of a module's tests, as many at once as the lease of `atomaut budget run` has jobs, and without one as there are cores: `python3 side_by_side.py [folder of tests] [--shard <n>/<of>]`.
With `--shard` the groups are dealt in turn over <of> runs, on as many computers, and this is the <n>th: together they run every test once (A11-1263).

One process took 14 minutes in CI, which every pull request waits for twice (its own checks and the merge queue). A group is at most `GROUP` tests of one module, in their order, and no class that fits in one is cut.
Each group's log is printed whole when it ends. The run fails when a group fails, and when the groups together ran another number of tests than were found: a group that ends early must not pass as a short one.
A module that shares something with the whole computer, such as a fixed port or the list of its processes, says so with `RUNS_ALONE = '<why>'`: it runs after the others, with nothing beside it.
"""
import argparse, os, re, subprocess, sys, time, unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby

GROUP = 6
RAN = re.compile(r'^Ran (\d+) tests? in ', re.M)
SKIPPED_WHOLE = re.compile(r'^setUp(?:Class|Module) \((\S+)\) \.\.\. skipped ', re.M)      # unittest leaves the tests of these out of the number it says it ran


def tests_of(suite):
    for each in suite:
        if isinstance(each, unittest.TestSuite): yield from tests_of(each)
        else: yield each


def found(start):
    """The id of every test under `start`. A module that cannot be loaded ends the run with its error."""
    loader = unittest.TestLoader()
    ids = [test.id() for test in tests_of(loader.discover(start, top_level_dir=start))]
    if loader.errors: sys.exit('\n'.join(loader.errors))
    return ids


def module_of(name): return name.rsplit('.', 2)[0]


def groups(ids, size=GROUP):
    """`ids` in groups of at most `size`, each of one module. A class goes whole into the group before it or into one of its own, unless it alone holds more."""
    made = []
    for _, of_module in groupby(ids, module_of):
        group = []
        for _, of_class in groupby(of_module, lambda name: name.rsplit('.', 1)[0]):
            tests = list(of_class)
            if group and len(group) + len(tests) > size: made.append(group); group = []
            while len(tests) > size: made.append(tests[:size]); tests = tests[size:]
            group += tests
        if group: made.append(group)
    return made


def dealt(made, shard):
    """The groups of `made` that shard `shard`, as `<n>/<of>`, runs: every <of>th, from the <n>th."""
    n, of = map(int, shard.split('/'))
    if not 1 <= n <= of: sys.exit(f'there is no shard {shard}')
    return made[n - 1::of]


def runs_alone(group): return hasattr(sys.modules.get(module_of(group[0])), 'RUNS_ALONE')


def answered(group, log):
    """How many tests of `group` its log answers for: the ones unittest ran, and the ones of a class or module that says it skips itself."""
    ran, whole = RAN.findall(log), tuple(f'{name}.' for name in SKIPPED_WHOLE.findall(log))
    return (int(ran[-1]) if ran else 0) + sum(name.startswith(whole) for name in group)


def run(group, start):
    """(whether the group passed, how many tests it ran or skipped, its log, its seconds)."""
    began = time.monotonic()
    done = subprocess.run([sys.executable, '-m', 'unittest', '-v', *group], cwd=start, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return done.returncode == 0, answered(group, done.stdout), done.stdout, time.monotonic() - began


def width():
    """How many groups run at once: the jobs the run was leased ($ATOMAUT_BUDGET_JOBS); with no lease (CI, a person's shell) the cores it may use."""
    leased = os.environ.get('ATOMAUT_BUDGET_JOBS')
    if leased: return max(1, int(leased))
    return len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count()


def results(made, start):
    """(group, its result) of each group: the ones that may share the computer side by side, then the others one by one."""
    alone = [group for group in made if runs_alone(group)]
    beside = [group for group in made if group not in alone]
    with ThreadPoolExecutor(width()) as pool:
        yield from zip(beside, pool.map(lambda group: run(group, start), beside))
    for group in alone: yield group, run(group, start)


def main(start, shard='1/1'):
    made, failed, ran, slowest = dealt(groups(found(start)), shard), [], 0, []
    ids = [name for group in made for name in group]
    for group, (passed, count, log, seconds) in results(made, start):
        print(log, flush=True)
        ran += count
        slowest.append((round(seconds), group[0], len(group)))
        if not passed: failed.append(group[0])
    for seconds, first, count in sorted(slowest, reverse=True)[:5]: print(f'{seconds} s: {count} tests from {first}')
    print(f'{ran} of {len(ids)} tests ran in {len(made)} groups')
    for first in failed: print(f'FAILED: the group from {first}')
    return 1 if failed or not ids or ran != len(ids) else 0


def asked(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('folder', nargs='?', default=os.path.dirname(__file__))
    parser.add_argument('--shard', default='1/1')
    return parser.parse_args(argv)


if __name__ == '__main__':
    given = asked(sys.argv[1:])
    sys.exit(main(os.path.abspath(given.folder), given.shard))
