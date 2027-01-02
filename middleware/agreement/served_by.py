"""A11-941: what served a saved page. frozen_pages.py decides at serve time what a page gets, so equal snapshots do not mean equal pages: the server works out a hash of what it answers for each page and writes it down with its
commit, captures and readings take that identity, and measure.py sets a page with two identities aside by name.

    python3 served_by.py identity <out served.json> <serve.json> ...     what the servers behind these serve.json files serve now, by page address
    python3 served_by.py fill <round dir> <served-log.jsonl> ...         write into the round's fleet-job.json what served each capture it says nothing of (A11-1236): the fleet does not know the page server, and a job
                                                                        packed without `frozen_pages.py collect --served-log` records none

A `served` hash covers the answer to every request the snapshot recorded and every one its repairs add: status, content type, content security policy and body. No address of this host goes into it."""
import datetime, hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SERVER_NAME = 'capture-host'      # as q3/fleet_capture.py names this host (ADR 0047)
SAVED_PAGE = f'http://{SERVER_NAME}:'
LOG = 'served-log.jsonl'
UNKNOWN = 'unknown'
CLOCK_MARGIN = datetime.timedelta(minutes=5)      # a box's clock is not the host's
EQUAL_PAIRS = os.path.join(HERE, 'served_equal.json')


def now(): return datetime.datetime.now(datetime.timezone.utc)


def instant(text): return datetime.datetime.fromisoformat(text.replace('Z', '+00:00'))


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def load_if_there(path, otherwise):
    return load(path) if path and os.path.exists(path) else otherwise


# ---- the server's identity

def page_hash(requests, answer, policy):
    """One hash over the answers to `requests` ([(method, path)]). `answer(method, path)` gives (status, content type, body), the body as bytes, as the sha256 name of an unedited snapshot file (which is not read), or None."""
    total = hashlib.sha256()
    for method, path in sorted(requests):
        status, content_type, body = answer(method, path)
        digest = hashlib.sha256(body).hexdigest() if isinstance(body, bytes) else '-' if body is None else str(body)
        total.update(json.dumps([method, path, status, content_type, policy, digest]).encode() + b'\n')
    return total.hexdigest()


def blob_hash(data):
    """The name git gives a file of these bytes."""
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def loaded_files(root=ROOT):
    """{path in the repository: git blob hash} of each module of this repository that the process has loaded."""
    found = {}
    for module in list(sys.modules.values()):
        path = os.path.realpath(getattr(module, '__file__', None) or '')
        inside = os.path.relpath(path, os.path.realpath(root))
        if inside.startswith('..') or 'node_modules' in inside or not path.endswith('.py') or not os.path.isfile(path): continue
        with open(path, 'rb') as f: found[inside] = blob_hash(f.read())
    return found


def git(root, *args):
    """The output of a git command, or None where it fails."""
    done = subprocess.run(['git', '-C', root, *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def server_facts(root=ROOT, also=()):
    """`also` names files the server read that are no module of it (A11-1059: rounds.txt), so that the follower restarts it for a change of them. One outside the repository is left out."""
    files = loaded_files(root)
    for path in also:
        inside = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
        if inside.startswith('..') or not os.path.isfile(path): continue
        with open(path, 'rb') as f: files[inside] = blob_hash(f.read())
    changed = git(root, 'status', '--porcelain', '--', *files)
    return {'commit': git(root, 'rev-parse', 'HEAD'), 'dirty': changed != '', 'startedAt': now().isoformat(), 'pid': os.getpid(), 'files': files}


def log_event(home, event):
    with open(os.path.join(home, LOG), 'a', encoding='utf-8') as f: f.write(json.dumps(event) + '\n')


def log_start(home, server, pages):
    log_event(home, {'event': 'start', **server, 'pages': {str(p['port']): {'path': p['path'], 'served': p['served']} for p in pages}})


def log_stop(home, server): log_event(home, {'event': 'stop', 'startedAt': server['startedAt'], 'pid': server['pid'], 'at': now().isoformat()})


# ---- which server was up when a box captured a page

def read_log(path):
    if not os.path.exists(path): return []
    with open(path, encoding='utf-8') as f: return [json.loads(line) for line in f if line.strip()]


def uptimes(events, port):
    """[(start, end or None, start event)] of the servers that served `port`, oldest first: a server ends at its own stop, else when the next one on the port started."""
    stops = {(e['startedAt'], e['pid']): instant(e['at']) for e in events if e['event'] == 'stop'}
    starts = sorted((e for e in events if e['event'] == 'start' and str(port) in e['pages']), key=lambda e: instant(e['startedAt']))
    following = [instant(e['startedAt']) for e in starts[1:]] + [None]
    return [(instant(e['startedAt']), stops.get((e['startedAt'], e['pid']), after), e) for e, after in zip(starts, following)]


def served_at(events, port, path, at):
    """{commit, served} of what served the page on `port` at `path` when a box captured it (`at`, ISO), `served` being `unknown` where the server changed within CLOCK_MARGIN of it and the page's hash changed with it. None where the log says nothing."""
    moment = instant(at); up = uptimes(events, port)
    if not up or moment < up[0][0]: return None
    near = [(start, event) for start, end, event in up if start <= moment + CLOCK_MARGIN and (end is None or end >= moment - CLOCK_MARGIN) and event['pages'][str(port)]['path'] == path]
    hashes = {event['pages'][str(port)]['served'] for _, event in near}
    if not hashes: return None
    before = [event for start, event in near if start <= moment]
    return {'commit': (before or [near[0][1]])[-1]['commit'], 'served': hashes.pop() if len(hashes) == 1 else UNKNOWN}


# ---- what a reading was served

def is_alive(pid): return os.path.exists(f'/proc/{pid}')


def identity(serve_files):
    """{page address: {commit, served}} of the pages the running servers behind these serve.json files serve. A server that says nothing of itself (older code), or has ended, adds nothing."""
    found = {}
    for path in serve_files:
        data = load_if_there(path, {})
        server = data.get('server')
        if not server or not is_alive(server['pid']): continue
        for page in data['pages']: found[f'{SAVED_PAGE}{page["port"]}{page["path"]}'] = {'commit': server['commit'], 'served': page['served']}
    return found


# ---- the two sides of a comparison

def captured_identities(jobs_file):
    """{page address: {pass: {commit, served}}} from a round's fleet-job.json. A later job's capture of a pass replaces an earlier one's, and so does its having no identity."""
    found = {}
    for job in load_if_there(jobs_file, {'jobs': []})['jobs']:
        for page, passes in job['names'].items():
            for k in passes: found.setdefault(page, {})[str(k)] = job.get('servedBy', {}).get(page, {}).get(str(k))
    return found


def equal_pairs(path=EQUAL_PAIRS):
    """The pairs of hashes judged to give the same page as read."""
    return {frozenset(entry['served']) for entry in load_if_there(path, [])}


def compare_sides(captures, reading, equal):
    """(state, commits of the captures) of one page: `captures` the identity, or None, of each of its fleet captures, `reading` that of the reading. `different` where a capture's hash is not the reading's and the pair is not judged equal;
    else `unrecorded` where a side says nothing; else `judged equal` where a pair was needed; else `same`."""
    known = [c for c in captures if c and c['served'] != UNKNOWN]
    pairs = [(c, frozenset((c['served'], reading['served']))) for c in known if reading and c['served'] != reading['served']]
    differing = [c['commit'] for c, pair in pairs if pair not in equal]
    if differing: return 'different', differing
    if not reading or len(known) != len(captures): return 'unrecorded', []
    return ('judged equal' if pairs else 'same'), []


# ---- filling a round's captures from the servers' logs

def answer_of(logs, page, captured_at):
    """What served `page` at that moment by these logs, each read alone, as each is one server home's: None where none covers it, and `served` is `unknown` where two do and differ."""
    from frozen_pages import served_to      # here: frozen_pages imports this module
    answers = [answer for events in logs if (answer := served_to(events, page, captured_at))]
    if not answers: return None
    return answers[0] if len({answer['served'] for answer in answers}) == 1 else {**answers[0], 'served': UNKNOWN}


def fill(round_dir, log_paths):
    """(captures filled, captures no log covers, captures that had an identity). An identity that is there is never replaced. Of the jobs that name a capture, the last is the one whose record the round holds (`captured_identities`)."""
    import round2_records      # here: round2_records imports measure, which imports this module
    missing = [path for path in log_paths if not os.path.isfile(path)]
    if missing: sys.exit(f'served_by.py: there is no {missing[0]}')
    logs = [read_log(path) for path in log_paths]
    jobs_file = os.path.join(round_dir, round2_records.JOBS)
    held, records = load(jobs_file), round2_records.records_in(round_dir)
    latest = {(page, str(k)): (job, name) for job in held['jobs'] for page, passes in job['names'].items() for k, name in passes.items()}
    filled = uncovered = there = 0
    for (page, k), (job, name) in latest.items():
        if job.get('servedBy', {}).get(page, {}).get(k): there += 1; continue
        answer = answer_of(logs, page, json.loads(records[name]).get('capturedAt')) if name in records else None
        if not answer: uncovered += 1; continue
        job.setdefault('servedBy', {}).setdefault(page, {})[k] = answer
        filled += 1
    if filled: round2_records.write_json(jobs_file, held)
    return filled, uncovered, there


def main(argv):
    command, *rest = argv
    if command == 'fill':
        round_dir, *log_paths = rest
        filled, uncovered, there = fill(round_dir, log_paths)
        print(f'served_by.py: {filled} captures filled, {uncovered} that no log covers, {there} that had an identity')
        return 0
    out, *serve_files = rest
    if command != 'identity': sys.exit(f'served_by.py: unknown command {command}')
    with open(out, 'w', encoding='utf-8') as f: json.dump(identity(serve_files), f, indent=1, sort_keys=True); f.write('\n')
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
