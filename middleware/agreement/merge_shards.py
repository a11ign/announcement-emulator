"""Put the runs of a reading's shards together again, one folder for each (build, run), so the figure is read from one run of the whole sample (A11-624, results/agreement-round-4/rule.md, "What changes" 4).

    python3 merge_shards.py <shards root> <out root> [--pages <held-out-pages.json>] [--shards <n>]

`<shards root>/<shard>/held-out/<build>/devtools-<n>/{report.json,run.json,times.json}` is what `run_round2_readings.sh` writes for the pages of one shard (`shard_pages.py`), one folder for each shard. This writes
`<out root>/held-out/<build>/devtools-<n>/{report.json,run.json,times.json}` for each (build, run), the layout `measure_round.sh`, `round.py` and `round2_records.py` read, and writes into a root of its own, so a run
is never counted twice.

  report.json  the suites of every shard through `merge_reports.merge`, so a page walked by two shards is refused, and the first shard's `config` (every shard must name the same Playwright version).
  run.json     the shards' `workers` in the order of the shards' names, less the idle ones (`ran_in_build.py`); the numeric totals (`tests`, `flags`, `lostEvents`, `unheardKeys`, `nearlySilentTests`, `browserNotReachedTests`, `startedLateTests`, `recordsOutsideAnyTest`) summed; `wallMs` and `drainMs` the largest, since the shards
               ran side by side; `failures` the failures a shard or a worker of it reported, each naming its shard.
  times.json   the earliest `startedAt` and the latest `finishedAt`, and `shards`, how many were put together.

It refuses a (build, run) that some shard lacks, shards that disagree on the Chromium build, on the reading or on the Playwright version, `--shards <n>` shard folders when there are not so many, and, with `--pages`, a
page of the file that no shard walked. A refusal writes nothing.

A shards root holds the shards of ONE reading and ONE build when the shards were made one build each (the CI matrix: `agreement-round-4-<reading>-<build>-shard-<i>` is a folder to put under
`<root>/<reading>/<build>/shard-<i>`); a Linux shard ran both builds in turn, so one root holds all of them. Always pass `--shards` and `--pages` for a real merge: without them a missing shard is not noticed
unless a (build, run) is missing from one of the shards that are there."""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import merge_reports       # noqa: E402
import ran_in_build       # noqa: E402

SUMMED = ('tests', 'flags', 'lostEvents', 'unheardKeys', 'nearlySilentTests', 'browserNotReachedTests', 'startedLateTests', 'recordsOutsideAnyTest')
LARGEST = ('wallMs', 'drainMs')


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def shard_folders(root):
    """{shard name: its output directory}: the folders of `root` that hold a `held-out` folder."""
    found = {name: os.path.join(root, name) for name in sorted(os.listdir(root)) if os.path.isdir(os.path.join(root, name, 'held-out'))}
    if not found: raise ValueError(f'no shard (a folder with held-out/) under {root}')
    return found


def runs_of(shard_dir):
    """{(build, run folder name): its path}."""
    base = os.path.join(shard_dir, 'held-out')
    return {(build, run): os.path.join(base, build, run) for build in sorted(os.listdir(base)) for run in sorted(os.listdir(os.path.join(base, build))) if os.path.isfile(os.path.join(base, build, run, 'times.json'))}


def same(what, values):
    """The one value the shards agree on, or a refusal."""
    distinct = {json.dumps(v, sort_keys=True) for v in values.values()}
    if len(distinct) > 1: raise ValueError(f'the shards disagree on {what}: ' + '; '.join(f'{shard}: {json.dumps(v)}' for shard, v in values.items()))
    return next(iter(values.values()))


def agree(reports, runs, times):
    """Refuse shards that are not readings of one thing: the same Playwright, reading, set, run and Chromium build."""
    same('the Playwright version', {s: r.get('config', {}).get('version') for s, r in reports.items()})
    for key in ('reading', 'set', 'chromium', 'run'): same(f'the {key} of the run', {s: t.get(key) for s, t in times.items()})
    same('the Chromium build the workers ran', {s: sorted({str(ran_in_build.build_of(w)) for w in ran_in_build.busy_workers(reports[s], r)}) for s, r in runs.items()})


def merged_report(paths, reports):
    """The shards' suites in one report, with the first shard's `config` (round2_records reads the Playwright version from it)."""
    return {'config': next(iter(reports.values()))['config'], **merge_reports.merge(paths)}


def failures_of(runs):
    """Each failure a shard's run or one of its workers reported, naming the shard."""
    return ([{'shard': s, 'failure': r['failure']} for s, r in runs.items() if r.get('failure')]
            + [{'shard': s, 'worker': i, 'failure': w['failure']} for s, r in runs.items() for i, w in enumerate(r['workers']) if w.get('failure')])


def merged_run(reports, runs):
    """The shards' run summaries as one. An idle worker (ran_in_build.py) is left out here, the last place where a worker's place still says which tests were its own."""
    first = next(iter(runs.values()))
    return {**{k: v for k, v in first.items() if k not in (*SUMMED, *LARGEST, 'workers', 'failure')},
            **{k: sum(r.get(k) or 0 for r in runs.values()) for k in SUMMED if any(k in r for r in runs.values())},      # a total no shard wrote (a bundle that counts none) stays unwritten, not 0
            **{k: max(r.get(k) or 0 for r in runs.values()) for k in LARGEST if any(k in r for r in runs.values())},
            'workers': [w for s, r in runs.items() for w in ran_in_build.busy_workers(reports[s], r)], 'failures': failures_of(runs)}


def merged_times(times):
    return {**next(iter(times.values())), 'startedAt': min(t['startedAt'] for t in times.values()), 'finishedAt': max(t['finishedAt'] for t in times.values()), 'shards': len(times)}


def merge_run(folders):
    """(report, run, times) of one (build, run), from {shard: the run's folder in it}."""
    read = lambda name: {s: load(os.path.join(p, name)) for s, p in folders.items()}
    reports, runs, times = read('report.json'), read('run.json'), read('times.json')
    agree(reports, runs, times)
    return merged_report([os.path.join(p, 'report.json') for p in folders.values()], reports), merged_run(reports, runs), merged_times(times)


def merge(root, pages=None, shards=None):
    """{(build, run folder name): (report, run, times)} for every run of the shards under `root`; nothing is written."""
    folders = shard_folders(root)
    if shards is not None and len(folders) != shards: raise ValueError(f'{len(folders)} shard folders under {root}, and {shards} were asked for')
    runs = {shard: runs_of(path) for shard, path in folders.items()}
    every = sorted(set().union(*runs.values()))
    merged = {}
    for key in every:
        missing = [s for s in folders if key not in runs[s]]
        if missing: raise ValueError(f'{key[0]}/{key[1]} has no run in shard {", ".join(missing)}')
        merged[key] = merge_run({s: runs[s][key] for s in folders})
    if pages is not None:
        wanted = [p['address'] for p in load(pages)['sample']]      # the key the corpus test walks (CORPUS_PAGES)
        for key, (report, _, _) in merged.items():
            walked = {a for s in report['suites'] for a in merge_reports.specs(s)}
            absent = [a for a in wanted if a not in walked]
            if absent: raise ValueError(f'{key[0]}/{key[1]}: no shard walked {", ".join(absent)}')
    return merged


def write(merged, out):
    for (build, run), (report, run_json, times) in merged.items():
        folder = os.path.join(out, 'held-out', build, run)
        os.makedirs(folder, exist_ok=True)
        for name, value in (('report.json', report), ('run.json', run_json), ('times.json', times)):
            with open(os.path.join(folder, name), 'w', encoding='utf-8') as f: json.dump(value, f)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('root'); ap.add_argument('out'); ap.add_argument('--pages'); ap.add_argument('--shards', type=int)
    a = ap.parse_args(argv)
    try: merged = merge(a.root, a.pages, a.shards)
    except (OSError, ValueError) as e: sys.exit(f'merge_shards.py: {e}')
    write(merged, a.out)
    print(f'{len(merged)} runs merged from {merged[next(iter(merged))][2]["shards"]} shards' if merged else 'merge_shards.py: nothing to merge')
    return 0 if merged else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
