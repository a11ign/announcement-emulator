"""A11-646: a development-loop pass scored by replaying recorded sessions, and the check that a replay is the same measure as a reading. The commands the shell script (replay_pass.sh) and dev_loop.sh order; this file reads no browser.

    python3 replay_pass.py fingerprint [--files]                       the capture side's fingerprint of this working tree (and, with --files, of each file)
    python3 replay_pass.py commit                                      the commit of this working tree (with +changes when it is not what was committed)
    python3 replay_pass.py note <pass.json> [--commit c] [--seconds n] [--full <why>]   adds these to a pass's pass.json (A11-876: a reason can hold quotes, so a JSON writer adds it)
    python3 replay_pass.py meta <chromium build>                       the JSON dev_loop.sh gives the runtimes as AE_RECORD_META
    python3 replay_pass.py index <readings dir> <bind> <build=playwright> ...   writes <readings dir>/recordings.json for the recordings under <readings dir>/<build>/batches/
    python3 replay_pass.py check <readings dir>                        refuses (exit 1) when this tree's capture side is not the one the recordings were made with
    python3 replay_pass.py replay <readings dir> <out dir> [--jobs n] [--plans <file>] [--only <ports>]  every recording through this tree's runtime/replay.py, and the readings it would have been: <out dir>/replayed/<build>/{report.json,run.json,times.json}. With --only (A11-876), the recordings that hold those pages alone, each whole
    python3 replay_pass.py mean-width <out dir>                        the recordings under way on the mean, of a replay that asked for its lease (A11-989)
    python3 replay_pass.py held-seconds <out dir>                      the seconds a replay that has a lease.json started nothing for a full pass or an exam (A11-1036)
    python3 replay_pass.py only-recorded <readings dir>                 the pages an `--only --record` reading was of (only.txt beside its recordings), or nothing
    python3 replay_pass.py still-held <replayed dir> <ports>            of <ports>, those the replayed reading holds; refused when none (a cut recording, A11-970)
    python3 replay_pass.py finish <out dir> <readings dir> <seconds> <replay seconds> [--full <why>]   marks <out dir>/pass.json as a replay pass
    python3 replay_pass.py equal <live out dir> <replay out dir>       exit 0 only when the figure and every unit of the two passes are equal
    python3 replay_pass.py diff-records <records.json> <replayed records.json>   where two lists of records (each a list, or a `replay.py --out` file) first differ, ignoring the times measured (`ms`)
    python3 replay_pass.py rebuild-check <readings dir> <work dir>     the reports of the recorded batches made again from their own records, which must be the reports as they were

What is capture and what is predictor, and the rule for a pass, are in results/dev-loop/replay.md. The recordings hold third parties' pages: they stay under $DEV_LOOP_HOME and are never committed (ADR 0047).
"""
import argparse, collections, concurrent.futures, datetime, glob, gzip, hashlib, json, math, os, shutil, subprocess, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
MW = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bundle_store                # noqa: E402
import dev_loop as loop            # noqa: E402
import elastic_pool                # noqa: E402
import reading_turn                # noqa: E402
import frozen_pages                # noqa: E402
import snapshot_homes              # noqa: E402

PREDICTOR_SIDE = ('predictor', 'sweeper.py', 'flags.py', 'replay.py', 'page_rows.py')      # of runtime/: what is decided from what the browser's side told. Everything else a reading runs is the capture side
CAPTURE_IN_PREDICTOR = os.path.join('runtime', 'predictor', 'off_screen.py')      # page_dom.py, of the capture side, asks it of a page's boxes (A11-1048)
SKIPPED_DIRS = {'__pycache__', 'node_modules', 'test-results', 'playwright-report', 'dist', 'fixtures'}
RECORDINGS = 'recordings.json'
LEASE = 'lease.json'      # in replay-work of a replay under an elastic lease (A11-989): what it asked the board and heard
SCORING = 2      # only_pages.py score scores its two sides at once
CUT = 'cut.json'      # in a replayed reading with a recording that was cut: {build: the ports left out}
ONLY = 'only.txt'      # beside the recordings, or a replayed reading, of a few pages (A11-876): their ports, and the full scorer refuses the folder
WALK = 'keyboard walk of '      # the title of a corpus test is this and the address of its page
RECORDED_HOST = 'capture-host'      # what a kept reading names this host's saved pages (frozen_pages.name_report)
SWEEP_PLANS = 'sweep-plans.json'      # the step plans the recorded reading walked its budget lists under (dev_loop.sh plan_sweeps), kept beside recordings.json: replayed under where replay_pass.sh built none
TIMES_IGNORED = ('ms', 'sweepMs')      # of a record: how long it took to make, measured in the sweeper and in the speech


def sha(data): return hashlib.sha256(data).hexdigest()


def is_test(name): return name.startswith('test_') or name.endswith('.test.ts')


def files_under(root, base):
    """The files of the folder `base` of `root` (paths relative to `root`), but the tests and what is built or installed there."""
    found = []
    for folder, dirs, names in os.walk(os.path.join(root, base)):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS)
        found += [os.path.relpath(os.path.join(folder, n), root) for n in sorted(names) if not is_test(n) and not n.endswith('.pyc') and n != 'package-lock.json']
    return found


ADD_ON_SOURCE = os.path.join('..', 'foresay-playwright', 'src')      # the package's Playwright add-on, beside it (A11-1208): it drives the walk's scrolls and its lists


def capture_files(root=MW):
    """The capture side of a working tree, as paths relative to `root`: what a reading runs that decides what the predictor is told. The runtime but its predictor (`PREDICTOR_SIDE`, of which `CAPTURE_IN_PREDICTOR` is run by the capture side too), the package, the sample suite, the
    bundle and its pins, the Playwright add-on, and the rounds the loop reads. Anything in doubt is here: a pass called predictor-only wrongly would judge a fix on recordings that are stale."""
    runtime = [os.path.join('runtime', n) for n in sorted(os.listdir(os.path.join(root, 'runtime'))) if os.path.isfile(os.path.join(root, 'runtime', n)) and n not in PREDICTOR_SIDE and not is_test(n) and not n.endswith('.pyc')]
    if os.path.exists(os.path.join(root, CAPTURE_IN_PREDICTOR)): runtime.append(CAPTURE_IN_PREDICTOR)
    rounds = []
    with open(os.path.join(root, 'results', 'dev-loop', 'rounds.txt'), encoding='utf-8') as f:
        for line in f:
            found = snapshot_homes.round_of(line.split('#')[0])
            if not found: continue
            pages = loop.round_pages_file(os.path.join(root, found.dir))
            if found.kept and not os.path.exists(pages): continue      # A11-1238: its pages are listed on the host alone
            rounds.append(os.path.relpath(pages, root))
    return sorted({*runtime, *files_under(root, 'src'), *files_under(root, ADD_ON_SOURCE), *files_under(root, 'sample-suite'), *files_under(root, 'bundle'), 'pins.json', os.path.join('results', 'dev-loop', 'rounds.txt'), *rounds})


def fingerprint(root=MW):
    """{capture: <one hash>, files: {path: hash}}: the hash of the capture side's files, by path and content."""
    files = {}
    for path in capture_files(root):
        with open(os.path.join(root, path), 'rb') as f: files[path] = sha(f.read())
    return {'capture': sha(json.dumps(sorted(files.items())).encode()), 'files': files}


def commit(root=MW):
    """The commit of the working tree, with `+changes` when it is not what was committed."""
    def git(*args): return subprocess.run(['git', '-C', root, *args], capture_output=True, text=True).stdout.strip()
    head = git('rev-parse', 'HEAD') or 'unknown'
    return head + ('+changes' if git('status', '--porcelain', '--untracked-files=no') else '')


def record_meta(chromium, root=MW):
    return {'commit': commit(root), 'capture': fingerprint(root)['capture'], 'chromium': chromium}


def note_pass(path, commit=None, seconds=None, full=None):
    """Adds to the pass.json at `path` what dev_loop.sh knows of the pass beside what scored it; what is not given is left as it is."""
    told = {'commit': commit, 'wallSeconds': seconds, 'full': full}
    loop.write_json(path, {**loop.load(path), **{name: value for name, value in told.items() if value not in (None, '')}})


# ---- the recordings of a pass

def batches_of(readings, build):
    """The batch folders kept for `build`, in order."""
    return sorted(glob.glob(os.path.join(readings, build, 'batches', '*', '')))


def write_index(readings, bind, specs, root=MW):
    """<readings>/recordings.json: what a replay needs to know of the pass that was recorded, and what it was recorded with."""
    builds = {}
    for spec in specs:
        build, _, playwright = spec.partition('=')
        builds[build] = {'playwright': playwright, 'batches': [os.path.basename(os.path.normpath(b)) for b in batches_of(readings, build)]}
    found = fingerprint(root)
    index = {'commit': commit(root), 'capture': found['capture'], 'captureFiles': found['files'], 'bind': bind, 'builds': builds}
    loop.write_json(os.path.join(readings, RECORDINGS), index)
    return index


def read_index(readings):
    path = os.path.join(readings, RECORDINGS)
    if not os.path.exists(path): raise SystemExit(f'replay_pass: {path} does not exist: {readings} was not read with dev_loop.sh --record')
    return loop.load(path)


def refusal(index, root=MW):
    """Why this tree's capture side is not the one that was recorded, as the lines to print; none when it is."""
    now = fingerprint(root)
    if now['capture'] == index['capture']: return []
    then = index.get('captureFiles', {})
    changed = sorted(p for p in {*then, *now['files']} if then.get(p) != now['files'].get(p))
    return ['the capture side of this working tree is not the one the recordings were made with (they were made at ' + index.get('commit', 'unknown') + '); changed: ' + ', '.join(changed), 'a replay of them would judge the change on a browser side that is gone']


def refuse_command(readings, out_dir, root=MW):
    lines = refusal(read_index(readings), root)
    for line in lines: print(f'replay_pass: {line}', file=sys.stderr)
    if lines: print(f're-record: dev_loop.sh {out_dir} --only <pages> --record (or --full "<why>" --record for the whole set)', file=sys.stderr)
    return 1 if lines else 0


# ---- which recording is which worker's

def recording_key(path):
    """What a recording says of how its worker began: the time (ms) of the first `ready` it was told, which is the `start` record of the tree source in the records of the worker, and the time and address of the first tree
    it was told, which is the worker's first `navigation` (several workers can be reached in the same millisecond, and each begins on a page of its own)."""
    reached = tree = None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in before_the_cut(f):
            head = line[:40]
            if reached is None and '"ready"' in head:
                row = json.loads(line)
                if row['k'] == 'ready': reached = row['body']['t']
            elif tree is None and '"snap"' in head:
                row = json.loads(line)
                if row['k'] == 'snap': tree = (row['body']['t'], row['body']['url'])      # a tree is far larger than the head: no row is parsed to see what it is
            if reached is not None and tree is not None: break
    if reached is None: raise ValueError(f'{path} was never told that the browser was reached: it is not a recording of a worker')
    return reached, tree


def before_the_cut(lines):
    """`lines` up to where a packed file ends early (A11-970: the recording of a runtime that was killed)."""
    try: yield from lines
    except EOFError: return


def worker_key(records):
    started = next((r['t'] for r in records if r.get('kind') == 'start' and r.get('what') == 'tree-source'), None)
    first = next((r for r in records if r.get('kind') == 'observe' and r.get('what') == 'navigation'), None)
    return None if started is None else (started, (first['t'], first['url']) if first else None)


def pair(batch):
    """{worker index: recording path} of a batch folder: a recording belongs to the worker whose `records-<i>.json` began as the recording did (`recording_key`). Anything that is not one recording to one worker stops
    the pass: a replay of a recording against another worker's tests would be a wrong reading."""
    started = {}
    for path in sorted(glob.glob(os.path.join(batch, 'recording-*.jsonl.gz'))): started.setdefault(recording_key(path), []).append(path)
    workers = {}
    for path in sorted(glob.glob(os.path.join(batch, 'records-*.json'))):
        key = worker_key(loop.load(path))
        if key is not None: workers[int(os.path.basename(path)[len('records-'):-len('.json')])] = key
    twice = {key: p for key, p in started.items() if len(p) > 1}
    if twice: raise ValueError('recordings that began alike: ' + '; '.join(', '.join(sorted(map(os.path.basename, p))) for p in twice.values()))
    unpaired_workers = sorted(i for i, key in workers.items() if key not in started)
    if unpaired_workers: raise ValueError(f'workers {unpaired_workers} of {batch} have no recording')
    by_key = {key: i for i, key in workers.items()}
    if len(by_key) != len(workers): raise ValueError(f'two workers of {batch} began alike')
    unpaired = sorted(os.path.basename(p[0]) for key, p in started.items() if key not in by_key)
    if unpaired: raise ValueError(f'recordings {unpaired} of {batch} belong to no worker')
    return {by_key[key]: p[0] for key, p in started.items()}


# ---- the replays

def bundle_of(home, build):
    """The installed bundle of a build: what `foresay install` laid out under the cache of the loop (<cache>/<build>/<version>-linux-x64), with its own Python and NVDA."""
    found = sorted(glob.glob(os.path.join(home, 'cache', build, '*-linux-x64')))
    if len(found) != 1: raise SystemExit(f'replay_pass: the cache of {build} has {len(found)} bundles, and it needs one: {os.path.join(home, "cache", build)} (dev_loop.sh installs it)')
    return found[0]


def keep_recorded_starts(plans, recorded):
    """Gives each page of the file `plans` the `starts` and `anchors` of the file `recorded`, or none (A11-1230, A11-1252): a walk that waited for them asked the page at each, and a replay answers what it asks from the recording, in order.
    They are no part of what this working tree may read differently from the records: they are what the recorded run did."""
    if not (plans and os.path.exists(plans) and os.path.exists(recorded)): return
    with open(plans, encoding='utf-8') as f: made = json.load(f)
    with open(recorded, encoding='utf-8') as f: walked = json.load(f)
    waited = ('starts', 'anchors')
    kept = {url: {**{k: v for k, v in plan.items() if k not in waited}, **{k: v for k, v in walked.get(url, {}).items() if k in waited}} for url, plan in made.items()}
    with open(plans, 'w', encoding='utf-8') as f: json.dump(kept, f, ensure_ascii=False)


def replay_env(bundle, readings, environ=os.environ, plans=None):
    """The environment of one replay: the bundle's, and step plans, since a replay sweeps again: `plans`, the file made from the committed records as this working tree reads them (replay_pass.sh), else the one the recorded reading had (A11-809).
    Where there is neither it replays with none, whatever the caller's shell holds."""
    env = {**environ, 'EMU_DOWNLOADS': bundle, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'}
    env.pop('AE_SWEEP_PLANS', None)
    plans = plans or os.path.join(readings, SWEEP_PLANS)
    if os.path.exists(plans): env['AE_SWEEP_PLANS'] = plans
    return env


def replay_one(bundle, readings, recording, out, plans=None):
    """One recording through this working tree's replay.py, with the bundle's Python and NVDA."""
    env = replay_env(bundle, readings, plans=plans)
    done = subprocess.run([os.path.join(bundle, 'python', 'bin', 'python3'), '-I', os.path.join(MW, 'runtime', 'replay.py'), recording, '--out', out], capture_output=True, text=True, env=env)
    if done.returncode: raise RuntimeError(f'the replay of {recording} exited {done.returncode}: {done.stderr[-2000:]}')
    return out


def run_replays(jobs, work, tasks, bundles, readings, plans=None, ask=None, hold=None):
    """Replays `tasks` ([(build, batch dir, worker, recording)]), started in their order, `jobs` at a time or as many as `ask` hears from the board (elastic_pool.py); {task: output file}. What was asked of the board, and how long `hold` started nothing, is kept in `work`/lease.json."""
    def replay(task):
        build, batch, worker, recording = task
        folder = os.path.join(work, build, os.path.basename(os.path.normpath(batch))); os.makedirs(folder, exist_ok=True)
        return replay_one(bundles[build], readings, recording, os.path.join(folder, f'replay-{worker}.json'), plans)
    outputs, lease = elastic_pool.run(tasks, replay, jobs, ask=ask, afterwards=SCORING, hold=hold)      # a failed replay raises here, and ends the pass
    if ask or lease['heldSeconds']: loop.write_json(os.path.join(work, LEASE), lease)
    return {task[:3]: output for task, output in outputs.items()}


def recorded_work(batch, worker):
    """The ms of speech and sweeps the recording's own run took of this worker (run.json of its batch), or None where it says none: an older run, or a runtime that was killed."""
    path = os.path.join(batch, 'run.json')
    if not os.path.exists(path): return None
    workers = loop.load(path).get('workers', [])
    told = workers[worker] if worker < len(workers) else {}
    return told['speechMs'] + sum(told['sweepMs']) if 'speechMs' in told and 'sweepMs' in told else None


def longest_first(tasks):
    """`tasks` by the work their recording's run did, the most first, so that no long one is left alone at the end. One whose work is not known goes before them all; among those, and between equals, the larger file."""
    def rank(task):
        _, batch, worker, recording = task
        took = recorded_work(batch, worker)
        return (took is not None, -(took or 0), -os.path.getsize(recording))
    return sorted(tasks, key=rank)


def write_replayed_batch(folder, paired):
    """records-<i>.json and stats-<i>.json of a batch, from the replays of its workers, as the reporter writes its own."""
    for worker, path in paired.items():
        replayed = loop.load(path)
        with open(os.path.join(folder, f'records-{worker}.json'), 'w', encoding='utf-8') as f: json.dump(replayed['records'], f, indent=1)
        loop.write_json(os.path.join(folder, f'stats-{worker}.json'), replayed['stats'])


def rebuild_batch(batch, folder, out):
    done = subprocess.run(['node', os.path.join(HERE, 'replay_report.mjs'), batch, folder, out], capture_output=True, text=True)
    if done.returncode: raise RuntimeError(f'the report of {batch} could not be made again: {done.stderr[-2000:]}')


def rebuild_build(build, batches, outputs, work, results, index, readings, partial=False):
    """The reading of one build as it would have been: each batch's report made again from its replays, the batches joined, the address of this host out of the report, and the live reading's times beside them.
    None, or where a recording was cut the ports whose tests were left out."""
    kept, left = [], None
    for batch, workers in batches.items():
        folder = os.path.join(work, build, os.path.basename(os.path.normpath(batch)))
        write_replayed_batch(folder, {w: outputs[(build, batch, w)] for w in workers})
        rebuild_batch(batch, folder, os.path.join(folder, 'made')); kept.append(os.path.join(folder, 'made'))
        made = os.path.join(folder, 'made', 'report.json')
        if partial: narrow_report(made, set(workers))
        cuts = cuts_of(workers, outputs, build, batch)
        if cuts:
            out = leave_out_cut(made, cuts); left = (left or []) + out
            forget_failures(os.path.join(folder, 'made', 'run.json'), lambda worker: worker in cuts or (partial and worker not in workers))      # one not replayed has no test in the report
            say_cut(cuts, workers, out, pages_of_workers(batch, index.get('bind')))
    merged = os.path.join(work, build, 'merged'); loop.merge_folders(kept, merged)
    os.makedirs(results, exist_ok=True)
    with open(os.path.join(merged, 'report.json'), encoding='utf-8') as f: text = f.read()
    with open(os.path.join(results, 'report.json'), 'w', encoding='utf-8') as f: f.write(frozen_pages.name_report(text, index['bind']) if index.get('bind') else text)      # the address of this host is in no file that is kept (dev_loop.sh)
    shutil.copy(os.path.join(merged, 'announcement-emulator', 'run.json'), os.path.join(results, 'run.json'))
    shutil.copy(os.path.join(readings, build, 'times.json'), os.path.join(results, 'times.json'))
    served = os.path.join(readings, build, 'served.json')      # what served the recorded reading (A11-941): a replay reads no page again
    if os.path.exists(served): shutil.copy(served, os.path.join(results, 'served.json'))
    return None if left is None else sorted(left)


# ---- the pages of a recording (A11-876): a recording is one worker's whole session, and this pass replays it whole (compare_replays.py replays a page from its own rows, A11-1047)

def specs_of(suite):
    yield from suite.get('specs', [])
    for child in suite.get('suites', []): yield from specs_of(child)


def pages_of_workers(batch, bind):
    """{worker index: ports of the saved pages it was tested on}, from the batch's report.json. A page of another host that happens to share a port is none of them."""
    found = collections.defaultdict(set)
    for spec in specs_of(loop.load(os.path.join(batch, 'report.json'))):
        address = urllib.parse.urlsplit(spec.get('title', '').removeprefix(WALK))
        port = address.port if address.hostname in (bind, RECORDED_HOST) else None
        for test in spec.get('tests', []):
            for result in test.get('results', []): found[result['parallelIndex']].update({port} - {None})
    return dict(found)


def chosen_recordings(readings, index, ports):
    """{build: {batch: {worker: recording}}} of the workers that were tested on a page of `ports`; a page that no recording holds is refused by name."""
    chosen, held = {}, set()
    for build in index['builds']:
        chosen[build] = {}
        for batch in batches_of(readings, build):
            pages = pages_of_workers(batch, index.get('bind'))
            if not any(found & ports for found in pages.values()): continue
            workers = {worker: path for worker, path in pair(batch).items() if pages.get(worker, set()) & ports}
            if workers:
                chosen[build][batch] = workers
                held.update(*(pages[worker] for worker in workers))
    missing = sorted(ports - held)
    if missing: raise SystemExit(f"replay_pass: the recordings of {readings} hold no page on port {', '.join(map(str, missing))}")
    return chosen


def narrowed_suite(suite, keep):
    """`suite` with the results `keep` says yes to, and what holds none of them left out; None when nothing is left."""
    specs = []
    for spec in suite.get('specs', []):
        tests = [{**test, 'results': [r for r in test.get('results', []) if keep(r, spec)]} for test in spec.get('tests', [])]
        tests = [test for test in tests if test['results']]
        if tests: specs.append({**spec, 'tests': tests})
    suites = [n for n in (narrowed_suite(s, keep) for s in suite.get('suites', [])) if n]
    return {**suite, 'specs': specs, 'suites': suites} if specs or suites else None


def narrow_report(path, workers):
    """Leaves in the report at `path` the tests of `workers` alone: a worker that was not replayed has no records, and must never appear as one that said nothing."""
    narrow(path, lambda result, spec: result['parallelIndex'] in workers)


def narrow(path, keep):
    report = loop.load(path)
    suites = [n for n in (narrowed_suite(s, keep) for s in report.get('suites', [])) if n]
    loop.write_json(path, {**report, 'suites': suites})


# ---- a recording that was cut (A11-970): its runtime was killed, and it is replayed up to its last whole page (runtime/replay.py `cut`)

def started_ms(result): return datetime.datetime.fromisoformat(result['startTime'].replace('Z', '+00:00')).timestamp() * 1000


def port_of_spec(spec): return urllib.parse.urlsplit(spec.get('title', '').removeprefix(WALK)).port


def ports_in_report(path):
    """The ports of the saved pages the report at `path` holds a test of."""
    return {port_of_spec(spec) for spec in specs_of({'suites': loop.load(path).get('suites', [])})} - {None}


def leave_out_cut(path, cuts):
    """Takes out of the report at `path` the tests of each worker in `cuts` ({worker: cut}) whose page was not replayed: a page that was not replayed must never look like one that said nothing. The ports that lost their test.
    A test is kept when it started before the cut and its page's port is one of the whole pages'. The start alone does not tell: `closedAt` is when the runtime saw the page close, and the next test has often begun by
    then (23 of 122 page changes of pass owner-9's first build)."""
    before = ports_in_report(path)
    narrow(path, lambda result, spec: result['parallelIndex'] not in cuts or (started_ms(result) < cuts[result['parallelIndex']]['closedAt'] and port_of_spec(spec) in {None, *cuts[result['parallelIndex']]['ports']}))
    return sorted(before - ports_in_report(path))


def forget_failures(path, of):
    """Takes `failure` out of the workers `of` says yes to (their index) in the run.json at `path`: what a killed runtime was is told by the cut, and the scorer refuses a reading that still says so."""
    run = loop.load(path)
    loop.write_json(path, {**run, 'workers': [{k: v for k, v in worker.items() if k != 'failure'} if of(i) else worker for i, worker in enumerate(run.get('workers', []))]})


def recorded_to_the_cut(recorded, replayed, out):
    """The recorded reading as far as the replay of it goes, to be BEFORE: a folder `out` of it without the tests the replay left out. `recorded` itself where nothing was cut."""
    path = os.path.join(replayed, CUT)
    if not os.path.exists(path): return recorded
    for build, left in loop.load(path).items():
        folder = os.path.join(out, build); os.makedirs(folder, exist_ok=True)
        for name in ('report.json', 'run.json', 'times.json', 'served.json'):
            if os.path.exists(os.path.join(recorded, build, name)): shutil.copy(os.path.join(recorded, build, name), folder)
        narrow(os.path.join(folder, 'report.json'), lambda result, spec: port_of_spec(spec) not in left)
        forget_failures(os.path.join(folder, 'run.json'), lambda worker: True)      # one that failed of a whole recording is in the replayed reading still
    return out


def cuts_of(workers, outputs, build, batch):
    """{worker: cut} of the replays of a batch whose recording was cut."""
    found = {worker: loop.load(outputs[(build, batch, worker)]).get('cut') for worker in workers}
    return {worker: cut for worker, cut in found.items() if cut}


def say_cut(cuts, recordings, left, pages):
    """Names each cut recording of a batch and the pages of it that were left out."""
    for worker, cut in sorted(cuts.items()):
        own = sorted(set(left) & pages.get(worker, set()))
        print(f"replay_pass: {recordings[worker]} was cut: replayed up to its last whole page ({cut['pages']} pages); left out: {', '.join(map(str, own)) or 'no page'}")


def still_held(replayed, ports):
    """Of `ports`, those the replayed reading holds a test of in some build."""
    held = set().union(*(ports_in_report(path) for path in glob.glob(os.path.join(replayed, '*', 'report.json'))))
    return [port for port in ports if port in held]


def still_held_command(replayed, ports):
    held = still_held(replayed, ports)
    if not held: raise SystemExit('replay_pass: no page asked for is in the part of the recordings that could be replayed: record them again')
    print(','.join(map(str, held)))


def only_recorded(readings):
    """The ports of only.txt beside the recordings, as an `--only --record` reading keeps it; none for a full recording."""
    path = os.path.join(readings, ONLY)
    if not os.path.exists(path): return []
    with open(path, encoding='utf-8') as f: return [int(port) for port in f.read().strip().split(',')]


def replay_command(readings, out_dir, jobs, plans=None, only=None, ask=None, hold=None):
    keep_recorded_starts(plans, os.path.join(readings, SWEEP_PLANS))
    index = read_index(readings); home = os.path.dirname(os.path.dirname(os.path.abspath(readings)))
    work = os.path.join(out_dir, 'replay-work'); replayed = os.path.join(out_dir, 'replayed')
    pairs = chosen_recordings(readings, index, set(only)) if only else {build: {batch: pair(batch) for batch in batches_of(readings, build)} for build in index['builds']}
    pairs = {build: batches for build, batches in pairs.items() if batches}      # a build with no recording to replay has no replayed reading
    tasks = [(build, batch, worker, recording) for build, batches in pairs.items() for batch, workers in batches.items() for worker, recording in workers.items()]
    with bundle_store.held() as store:      # a reading in this home re-installs its bundle: the replays run from a copy
        bundles = {build: store.take(home, build, bundle_of)[0] for build in pairs}
        outputs = run_replays(jobs, work, longest_first(tasks), bundles, readings, plans, ask, hold)
    left = {build: rebuild_build(build, batches, outputs, work, os.path.join(replayed, build), index, readings, partial=bool(only)) for build, batches in pairs.items()}
    cut_file = os.path.join(replayed, CUT)
    if os.path.exists(cut_file): os.remove(cut_file)
    if any(ports is not None for ports in left.values()): loop.write_json(cut_file, {build: ports or [] for build, ports in left.items()})
    marked = only or only_recorded(readings)
    if marked:
        with open(os.path.join(replayed, ONLY), 'w', encoding='utf-8') as f: f.write(','.join(map(str, marked)) + '\n')
    return replayed


def mean_width(out_dir):
    """What the time of the replay in `out_dir` is kept against (pass_time.py): the recordings under way on the mean, rounded and at least 1, since a lease that changes has no one width; the width it started with where
    every answer was that."""
    lease = loop.load(os.path.join(out_dir, 'replay-work', LEASE))
    if all(ask['answer'] == lease['width'] for ask in lease['asks']): return lease['width']
    return max(1, round(lease['meanUnderWay']))


def held_seconds(out_dir):
    """The whole seconds, rounded up, that the replay in `out_dir` started nothing for a full pass or an exam (A11-1036): such a time says nothing about how long a replay takes."""
    return math.ceil(loop.load(os.path.join(out_dir, 'replay-work', LEASE)).get('heldSeconds', 0))


def replay_size(readings, only=None):
    """(the pages a replay replays, each once for each build; the recordings it replays): a recording is replayed whole, so a few pages asked for replay the others of their workers too."""
    index = read_index(readings)
    chosen = chosen_recordings(readings, index, set(only)) if only else {build: {batch: pair(batch) for batch in batches_of(readings, build)} for build in index['builds']}
    pages = recordings = 0
    for batches in chosen.values():
        for batch, workers in batches.items():
            suites = [n for n in (narrowed_suite(s, lambda result, spec: result['parallelIndex'] in workers) for s in loop.load(os.path.join(batch, 'report.json')).get('suites', [])) if n]
            pages += sum(1 for suite in suites for _ in specs_of(suite)); recordings += len(workers)
    return pages, recordings


def finish_command(out_dir, readings, seconds, replay_seconds, full=None, final=None):
    """pass.json of a replay pass: the scorer's, marked as a replay, with the recordings' pass, its time, the commit that replayed and, for a whole set, why (A11-876). `final` is the folder the out folder is moved into."""
    path = os.path.join(out_dir, 'pass.json'); scored = loop.load(path)
    index = read_index(readings)
    cut_file = os.path.join(out_dir, 'replayed', CUT)
    loop.write_json(path, {**scored, **({'cut': loop.load(cut_file)} if os.path.exists(cut_file) else {}), 'replay': True, 'recordings': readings, 'recordedAt': index['commit'], 'wallSeconds': int(seconds), 'replaySeconds': int(replay_seconds), 'scoreSeconds': scored.get('wallSeconds'), 'readings': os.path.join(final or out_dir, 'replayed'),
                            'commit': commit(), **({'full': full} if full else {})})


# ---- the equality of two passes

def canonical(path):
    with open(path, 'rb') as f: data = f.read()
    if path.endswith('.json'): return json.loads(data)
    return data


def files_of(root):
    return sorted(os.path.relpath(os.path.join(folder, n), root) for folder, _, names in os.walk(root) for n in names)


def unit_key(miss): return (miss.get('address'), miss.get('channel'), miss.get('i'))


def class_of(miss): return f"{miss.get('measureClass')}/{miss.get('cause')}" if miss else 'agreed'


def differing_units(live, replay):
    """The units of two misses.json that differ: a unit one counts as a miss and the other does not, or counts in another class. A unit is (page, channel, place); `agreed` is no miss."""
    one = {unit_key(m): m for m in live.get('misses', [])}; two = {unit_key(m): m for m in replay.get('misses', [])}
    return [(key, one.get(key), two.get(key)) for key in sorted(set(one) | set(two), key=str) if one.get(key) != two.get(key)]


def describe_unit(round_name, key, live, replay):
    address, channel, i = key
    return f"  round {round_name}: {address} {channel} #{i}: live {class_of(live)}, replay {class_of(replay)}" + (f" (live predicted {live['predicted']!r}, expected {live['expected']!r}; replay predicted {replay['predicted']!r})" if live and replay else '')


def equal_command(live_out, replay_out):
    """The lines that say how two passes differ; none when the figure and every unit are equal. The figure is dev-figure.json, and the units are every file under scored/ (what `round.py report` and `round2_records.py runs/bars` write for each round)."""
    lines = []
    for name in ('dev-figure.json',):
        if canonical(os.path.join(live_out, name)) != canonical(os.path.join(replay_out, name)): lines.append(f'{name} differs')
    live_files, replay_files = files_of(os.path.join(live_out, 'scored')), files_of(os.path.join(replay_out, 'scored'))
    lines += [f'scored/{p} is in the live pass only' for p in sorted(set(live_files) - set(replay_files))] + [f'scored/{p} is in the replay only' for p in sorted(set(replay_files) - set(live_files))]
    for path in sorted(set(live_files) & set(replay_files)):
        a, b = canonical(os.path.join(live_out, 'scored', path)), canonical(os.path.join(replay_out, 'scored', path))
        if a == b: continue
        lines.append(f'scored/{path} differs')
        if os.path.basename(path) == 'misses.json':
            round_name = path.split(os.sep)[0]
            lines += [describe_unit(round_name, *unit) for unit in differing_units(a, b)]
    return lines


# ---- the records, and the reports that are made of them

def without_times(x):
    if isinstance(x, dict): return {k: without_times(v) for k, v in x.items() if k not in TIMES_IGNORED}
    if isinstance(x, list): return [without_times(v) for v in x]
    return x


def diff_records(live, replayed, limit=5):
    """Where two lists of records first differ (their index, and the fields of the two), ignoring the times measured; none when they are equal."""
    a, b = without_times(live), without_times(replayed)
    lines = [] if len(a) == len(b) else [f'{len(a)} records of the run, {len(b)} of the replay']
    for n, (x, y) in enumerate(zip(a, b)):
        if x == y: continue
        fields = sorted(k for k in {*x, *y} if x.get(k) != y.get(k))
        lines.append(f'record {n} ({x.get("kind")}): {", ".join(fields)} differ: run {json.dumps({k: x.get(k) for k in fields})[:300]}; replay {json.dumps({k: y.get(k) for k in fields})[:300]}')
        if len([line for line in lines if line.startswith('record')]) >= limit: break
    return lines


def load_records(path):
    """The list of records in a file: a worker's `records-<i>.json` is the list, and what `replay.py --out` writes holds it as `records` (A11-841)."""
    held = loop.load(path)
    records = held.get('records') if isinstance(held, dict) else held
    if not isinstance(records, list): raise SystemExit(f'{path}: no list of records')
    return records


def rebuild_check_command(readings, work):
    """Each recorded batch's report made again from the records its own run wrote (`records-<i>.json`), which must be the batch's report: the check that `replay_report.mjs` writes a report as the reporter does."""
    lines = []
    for build in read_index(readings)['builds']:
        for batch in batches_of(readings, build):
            out = os.path.join(work, build, os.path.basename(os.path.normpath(batch)))
            rebuild_batch(batch, batch, out)
            for name in ('report.json', 'run.json'):
                a, b = loop.load(os.path.join(batch, name)), loop.load(os.path.join(out, name))
                if name == 'run.json': a, b = {k: v for k, v in a.items() if k != 'workers'}, {k: v for k, v in b.items() if k != 'workers'}
                if a != b: lines.append(f'{build} {os.path.basename(os.path.normpath(batch))} {name}: made again, it is not the reading\'s own')
    return lines


def pool_command(a):
    """`replay`: the width is --jobs, else the lease's. The board is asked only where the width is the lease's own, so that a smaller --jobs given by hand is kept."""
    leased = os.environ.get('ATOMAUT_BUDGET_JOBS')
    jobs = a.jobs if a.jobs is not None else int(leased or os.cpu_count() or 2)
    ask = elastic_pool.board() if a.jobs is None or str(a.jobs) == leased else None
    replay_command(a.readings, a.out, max(1, jobs), a.plans, a.only, ask=ask, hold=reading_turn.alone_words)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    f = sub.add_parser('fingerprint'); f.add_argument('--files', action='store_true')
    sub.add_parser('meta').add_argument('chromium')
    sub.add_parser('commit')
    t = sub.add_parser('note'); t.add_argument('path'); t.add_argument('--commit'); t.add_argument('--seconds', type=int); t.add_argument('--full')
    i = sub.add_parser('index'); i.add_argument('readings'); i.add_argument('bind'); i.add_argument('specs', nargs='+')
    c = sub.add_parser('check'); c.add_argument('readings'); c.add_argument('--out', default='<out>')
    r = sub.add_parser('replay'); r.add_argument('readings'); r.add_argument('out'); r.add_argument('--jobs', type=int); r.add_argument('--plans'); r.add_argument('--only', type=lambda text: [int(p) for p in text.split(',')])
    sub.add_parser('only-recorded').add_argument('readings')
    sub.add_parser('mean-width').add_argument('out')
    sub.add_parser('held-seconds').add_argument('out')
    s = sub.add_parser('still-held'); s.add_argument('replayed'); s.add_argument('ports', type=lambda text: [int(p) for p in text.split(',')])
    z = sub.add_parser('size'); z.add_argument('readings'); z.add_argument('--only', type=lambda text: [int(p) for p in text.split(',')])
    n = sub.add_parser('finish'); n.add_argument('out'); n.add_argument('readings'); n.add_argument('seconds'); n.add_argument('replay_seconds'); n.add_argument('--full'); n.add_argument('--final')
    e = sub.add_parser('equal'); e.add_argument('live'); e.add_argument('replay')
    d = sub.add_parser('diff-records'); d.add_argument('live'); d.add_argument('replayed')
    b = sub.add_parser('rebuild-check'); b.add_argument('readings'); b.add_argument('work')
    a = ap.parse_args(argv)
    if a.command == 'fingerprint': print(json.dumps(fingerprint() if a.files else fingerprint()['capture'], indent=1 if a.files else None))
    elif a.command == 'meta': print(json.dumps(record_meta(a.chromium), separators=(',', ':')))
    elif a.command == 'commit': print(commit())
    elif a.command == 'note': note_pass(a.path, a.commit, a.seconds, a.full)
    elif a.command == 'index': write_index(a.readings, a.bind, a.specs)
    elif a.command == 'check': return refuse_command(a.readings, a.out)
    elif a.command == 'replay': pool_command(a)
    elif a.command == 'still-held': still_held_command(a.replayed, a.ports)
    elif a.command == 'only-recorded': print(','.join(map(str, only_recorded(a.readings))))
    elif a.command == 'mean-width': print(mean_width(a.out))
    elif a.command == 'held-seconds': print(held_seconds(a.out))
    elif a.command == 'size': print(*replay_size(a.readings, a.only))
    elif a.command == 'finish': finish_command(a.out, a.readings, a.seconds, a.replay_seconds, a.full, a.final)
    elif a.command == 'equal':
        lines = equal_command(a.live, a.replay)
        print('\n'.join(lines) if lines else 'equal: the figure and every unit of the two passes are the same')
        return 1 if lines else 0
    elif a.command == 'diff-records':
        lines = diff_records(load_records(a.live), load_records(a.replayed))
        print('\n'.join(lines) if lines else 'the records are equal (but for the times measured)')
        return 1 if lines else 0
    else:
        lines = rebuild_check_command(a.readings, a.work)
        print('\n'.join(lines) if lines else 'every report made again from its own records is the reading\'s')
        return 1 if lines else 0
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
