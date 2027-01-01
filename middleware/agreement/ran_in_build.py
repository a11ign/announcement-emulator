"""Whether a run of the corpus was a reading in one Chromium build (A11-1212). Asked by production_exam.sh, by the reading step of production-exam.yml and by merge_shards.py.

    python3 ran_in_build.py <test-results folder> <chromium build>      exit 0 where it was

Foresay's reporter starts one runtime for each configured worker, and Playwright gives a worker a browser only when it has a test for it: a run of fewer pages than workers leaves workers that name no build. Such a worker is
idle: no build, no failure, and no test in the run's report. A worker's place in run.json is the `parallelIndex` of its tests' results (middleware/src/reporter.ts), so this holds within one run and not in a joined one. A worker
whose browser crashed before its runtime reached it (browser_crash.py) looks the same in run.json and has a test, so it is not idle."""
import json, os, sys


def build_of(worker):
    return (worker.get('startup') or {}).get('chromium')


def results_in(suite):
    for nested in suite.get('suites', []): yield from results_in(nested)
    for spec in suite.get('specs', []):
        for test in spec.get('tests', []): yield from test.get('results', [])


def indexes_with_a_test(report):
    """The `parallelIndex` of every worker that has a result in the report, or None where a result does not say which worker ran it."""
    found = {result.get('parallelIndex') for result in results_in(report)}
    return None if None in found else found


def busy_workers(report, run):
    """The workers of a run summary that are not idle: all of them where the report cannot tell which had a test."""
    tested = None if report is None else indexes_with_a_test(report)
    return [worker for index, worker in enumerate(run['workers']) if tested is None or index in tested or build_of(worker) or worker.get('failure')]


def ran_in(report, run, build):
    """At least one worker names the build, and every worker that is not idle names it."""
    return any(build_of(worker) == build for worker in run['workers']) and all(build_of(worker) == build for worker in busy_workers(report, run))


def load(*path):
    with open(os.path.join(*path), encoding='utf-8') as f: return json.load(f)


def main(argv):
    results, build = argv
    report = os.path.join(results, 'report.json')
    # a run that left no report excuses no worker; what needs the report says that it is missing
    return 0 if ran_in(load(report) if os.path.exists(report) else None, load(results, 'announcement-emulator', 'run.json'), build) else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
