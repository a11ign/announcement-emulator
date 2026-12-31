"""Runs the runtime's tests where what they need is, and fails where a test was skipped there (A11-1184).

    python3 suite.py browser <shard>/<of> [folder of tests]    where a browser and NVDA's source are: this shard's share of the modules that need a browser
    python3 suite.py nvda [folder of tests]                    where NVDA's source is and no browser: every module

A module needs a browser when its source names `@playwright/test` or `AE_CHROME`, or when it imports a test module that does, over any number of imports. There is no list of names to keep.

No test can skip everywhere: `browser` fails on any skip, and `nvda` fails on a skip in a module that does not need a browser. So a test that skips in every job fails one of the two, and a module this finder misses fails
`nvda`. Skips are read from unittest's own result, never from the words a log holds.

One process for each module, its log printed whole when it ends. A module that must have the runner to itself says why with `RUNS_ALONE = '<why>'`: it runs after the others, with nothing beside it.
"""
import ast, json, os, subprocess, sys, tempfile, time, unittest
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, '..', 'runtime')
SECONDS = os.path.join(HERE, 'seconds.json')      # what each module took on a runner: it only balances the shards, and a module that is not in it is still dealt
UNTIMED = 60
BROWSER_NAMES = ('@playwright/test', 'AE_CHROME')
IN_A_SHARD = 2      # modules side by side


def sources(folder):
    """{module: its source} of every test module in `folder`."""
    found = {}
    for name in sorted(os.listdir(folder)):
        if not (name.startswith('test') and name.endswith('.py')): continue
        with open(os.path.join(folder, name), encoding='utf-8') as file: found[name[:-3]] = file.read()
    return found


def imported(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom): yield node.module


def needing_browser(found):
    needing = {module for module, source in found.items() if any(name in source for name in BROWSER_NAMES)}
    imports = {module: set(imported(ast.parse(source))) for module, source in found.items()}
    while True:
        more = {module for module in found if module not in needing and imports[module] & needing}
        if not more: return needing
        needing |= more


def runs_alone(source):
    return any(isinstance(node, ast.Assign) and any(getattr(target, 'id', None) == 'RUNS_ALONE' for target in node.targets) for node in ast.parse(source).body)


def dealt(modules, seconds, of):
    """`modules` in `of` shares: the longest first, each to the share with the least so far."""
    shares, totals = [[] for _ in range(of)], [0] * of
    for module in sorted(modules, key=lambda module: (-seconds.get(module, UNTIMED), module)):
        least = totals.index(min(totals))
        shares[least].append(module)
        totals[least] += seconds.get(module, UNTIMED)
    return shares


def one(module, report):
    """In the module's own process: runs it as `python3 -m unittest -v <module>` does, and writes what unittest's result holds to `report`."""
    sys.path[0] = os.getcwd()
    program = unittest.main(module=None, argv=['python3 -m unittest', '-v', module], exit=False)
    result = program.result
    with open(report, 'w', encoding='utf-8') as file:
        json.dump({'found': program.test.countTestCases(), 'ran': result.testsRun, 'passed': result.wasSuccessful(), 'skipped': [[str(test), why] for test, why in result.skipped]}, file)


def run_module(folder, module):
    """(what unittest's result held, the log, the seconds) of `module`. The result is None where its process ended without one, or with an error after it."""
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as directory:
        report = os.path.join(directory, 'report.json')
        ran = subprocess.run([sys.executable, os.path.abspath(__file__), 'one', module, report], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        result = None
        if ran.returncode == 0 and os.path.exists(report):
            with open(report, encoding='utf-8') as file: result = json.load(file)
    return result, ran.stdout.decode('utf-8', 'replace'), time.monotonic() - started


def complaints(module, result, may_skip):
    """Why `module` fails the run, if it does. Where it may not skip, every test found must have run."""
    if result is None: return [f'{module}: its process ended without a result']
    reasons = [] if result['passed'] else [f'{module}: failed']
    if not result['ran'] and not result['skipped']: reasons.append(f'{module}: no test ran')      # `python3 -m unittest` ends with an error there too
    if may_skip: return reasons
    reasons += [f'{module}: {test} was skipped: {why}' for test, why in result['skipped']]
    if result['ran'] < result['found']: reasons.append(f"{module}: {result['ran']} of its {result['found']} tests ran")
    return reasons


def run(folder, modules, source_of, at_once, may_skip):
    """Runs `modules`, `at_once` at a time and then those that run alone; 0 when none gives a complaint."""
    if not modules:
        print('::error::no test module to run')
        return 1
    together = [module for module in modules if not runs_alone(source_of[module])]
    failures, took = [], []
    for group, workers in ((together, at_once), ([module for module in modules if module not in together], 1)):
        with ThreadPoolExecutor(workers) as pool:
            running = {pool.submit(run_module, folder, module): module for module in group}
            for ended in as_completed(running):      # as each ends, so that one that hangs holds back no other's log
                module, (result, log, seconds) = running[ended], ended.result()
                print(log, flush=True)
                took.append((round(seconds), module))
                failures += complaints(module, result, module in may_skip)
    for seconds, module in sorted(took, reverse=True): print(f'{seconds} s: {module}')
    for failure in failures: print(f'::error::{failure}')
    return 1 if failures else 0


def browser(share, folder=TESTS):
    shard, of = map(int, share.split('/'))
    found = sources(folder)
    with open(SECONDS, encoding='utf-8') as file: seconds = json.load(file)
    return run(folder, dealt(needing_browser(found), seconds, of)[shard - 1], found, IN_A_SHARD, may_skip=set())


def nvda(folder=TESTS):
    found = sources(folder)
    return run(folder, list(found), found, os.cpu_count(), may_skip=needing_browser(found))


if __name__ == '__main__':
    command, *arguments = sys.argv[1:]
    sys.exit({'one': one, 'browser': browser, 'nvda': nvda}[command](*arguments))
