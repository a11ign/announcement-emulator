"""A11-941: keeps the shared frozen-pages server on `main`. It runs from the service's own checkout, as the oneshot unit frozen-pages-follow.service.in describes, after each firing of control's 15-minute timer for the `fleet`
command (frozen-pages-follow.conf.in), so it has no timer of its own.

    python3 follow_service.py run <options>            move the service to the ref where what the server runs has changed and nothing uses it; else say what it waits for
    python3 follow_service.py write-units <options>    render the service's unit, this follower's and the drop-in (`frozen_pages.sh service-install`)

The server is restarted only for a change of a file it loaded (serve.json's `server.files`, which names rounds.txt too) or of the unit template; it must then serve again every home it served before (A11-1059). Any other commit moves the checkout alone. It never restarts while a fleet job is queued or running, a box is leased,
a reading holds a slot of the reading lock, or the service answered a request in the quiet window; an answer it cannot read counts as in use."""
import argparse, datetime, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reading_turn      # noqa: E402
import served_by      # noqa: E402
import snapshot_homes      # noqa: E402

CHECKOUT = os.path.abspath(os.path.join(HERE, '..', '..'))
STUCK_AFTER = datetime.timedelta(hours=24)
COMMAND_SECONDS = 90
START_SECONDS = 60
REQUEST_LINE = re.compile(r'"[A-Z]+ \S.* HTTP/1\.[01]" \d{3} ')      # a line http.server logs for a request
FLEET_STATES = ('queued', 'running')


class Failed(Exception):
    """The move cannot be made, or did not come up."""


def say(text): print(f'frozen-pages: {text}', flush=True)


def run(*command, **options):
    """The output of a command; Failed where it fails or does not answer."""
    try: done = subprocess.run(command, capture_output=True, text=True, timeout=COMMAND_SECONDS, **options)
    except (OSError, subprocess.TimeoutExpired) as e: raise Failed(f'{command[0]}: {e}') from None
    if done.returncode: raise Failed(f'{" ".join(command[:4])} exited {done.returncode}: {done.stderr.strip()[-500:]}')
    return done.stdout


def git(o, *args): return run('git', '-C', o.checkout, *args).strip()


def systemctl(*args): return run('systemctl', '--user', *args)


# ---- the units

def templates(o):
    """{unit path: (template name, values)} of the three files service-install renders."""
    values = {'CHECKOUT': o.checkout, 'ENV_FILE': o.env_file, 'FOLLOW_SERVICE': os.path.basename(o.follow_unit),
              'OPTIONS': ' '.join(f'--{name.replace("_", "-")} {getattr(o, name)}' for name in OPTIONS), 'PATH': o.path}
    return {o.unit: ('frozen-pages.service.in', values), o.follow_unit: ('frozen-pages-follow.service.in', values), o.drop_in: ('frozen-pages-follow.conf.in', values)}


def filled(text, values):
    for key, value in values.items(): text = text.replace(f'@{key}@', value)
    return text


def rendered(template_dir, name, values):
    with open(os.path.join(template_dir, name), encoding='utf-8') as f: return filled(f.read(), values)


def read_or_none(path):
    if not os.path.exists(path): return None
    with open(path, encoding='utf-8') as f: return f.read()


def write_units(o, template_dir=HERE, units=None):
    """Renders `units` (all three by default) where the file differs. True where one was written."""
    written = False
    for path, (name, values) in templates(o).items():
        text = rendered(template_dir, name, values)
        if (units and path not in units) or read_or_none(path) == text: continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f: f.write(text)
        written = True
    return written


# ---- what changes

def service_env(o):
    with open(o.env_file, encoding='utf-8') as f: return dict(line.rstrip('\n').split('=', 1) for line in f if '=' in line)


def rounds_file(checkout): return os.path.join(checkout, 'middleware', 'results', 'dev-loop', 'rounds.txt')


def homes(o):
    """The service's own home, then those the checkout's rounds.txt names beside it (A11-1059). A rounds file that is missing or cannot be read names none, and does not stop a move to one that can."""
    first = service_env(o)['FROZEN_HOME']
    try: extra = snapshot_homes.extra_homes(rounds_file(o.checkout), first)
    except (FileNotFoundError, ValueError): extra = []
    return [first, *extra]


# run on another commit's code, which may read rounds.txt by another rule (A11-1271). Followers of other commits call `extra_homes(rounds_file, first)`, so its name and its two arguments are an interface
ASK_HOMES = """import json, sys
sys.path.insert(0, sys.argv[1])      # before the working directory, which is the running code's
try:
    import snapshot_homes
    answer = [snapshot_homes.extra_homes(sys.argv[2], sys.argv[3]), None]
except Exception as e: answer = [[], f'{type(e).__name__}: {e}']
print(json.dumps(answer))"""


def homes_named_by(copy, first):
    """(the homes the code in `copy` names beside `first`, None), or ([], why that code cannot read its rounds.txt). A commit from before A11-1059 names none."""
    folder, rounds = os.path.join(copy, 'middleware', 'agreement'), rounds_file(copy)
    if not (os.path.exists(os.path.join(folder, 'snapshot_homes.py')) and os.path.exists(rounds)): return [], None
    try: said = run(sys.executable, '-c', ASK_HOMES, folder, rounds, first, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}).splitlines()
    except Failed as e: return [], str(e)
    if not said: return [], 'its code ended without an answer'
    try: homes, unread = json.loads(said[-1])      # the last line: its module may print as it is loaded
    except (ValueError, TypeError): return [], f'its code did not answer as asked: {said[-1][:200]}'
    return homes, unread


def homes_of_the_unit(o, named):
    """Those of `named` the unit as it is written asks the server for: a unit from before A11-1059 passes no rounds file, and serves the service's own home alone."""
    return named if '--rounds ' in (read_or_none(o.unit) or '') else named[:1]


def served_in(home): return served_by.load_if_there(os.path.join(home, 'serve.json'), {})


def is_running(data): return bool(data.get('server')) and served_by.is_alive(data['server']['pid'])


def served_now(o):
    """What the running server says, in the first home it serves; where none runs, what the service's own home last said."""
    said = [served_in(home) for home in homes(o)]
    return next((data for data in said if is_running(data) and data['server'].get('standing')), said[0])      # not a server a reading started


def homes_up(o):
    """The homes the running server serves now."""
    pid = (served_now(o).get('server') or {}).get('pid')
    return [home for home in homes(o) if is_running(served_in(home)) and served_in(home)['server']['pid'] == pid]


def blob_at(o, commit, path):
    """The blob hash of a file at a commit, or None where it is not there."""
    return served_by.git(o.checkout, 'rev-parse', f'{commit}:{path}')


def server_changes(o, target):
    """What the server runs that differs at `target`: the files it loaded, and the unit. A server that does not say what it loaded is taken to have changed."""
    server = served_now(o).get('server')
    if not server: return ['the running server, which does not say what it loaded']
    changed = [path for path, blob in server['files'].items() if blob_at(o, target, path) != blob]
    name, values = templates(o)[o.unit]
    template = os.path.relpath(os.path.join(HERE, name), CHECKOUT)
    at_target = filled(git(o, 'show', f'{target}:{template}'), values)
    if at_target.strip() != (read_or_none(o.unit) or '').strip(): changed.append('the unit')
    return changed


# ---- what uses it

def fleet_jobs(o):
    ids = []
    for state in FLEET_STATES:
        ids += [job['id'] for job in json.loads(run(o.fleet, 'job', 'list', '--state', state, '--json'))]
    return f'fleet job {", ".join(ids)}' if ids else None


def fleet_leases(o):
    leases = json.loads(run(o.fleet, 'lease', 'list', '--json'))['leases']
    return f'a lease on {", ".join(box for lease in leases for box in lease["boxes"])} ({", ".join(lease["label"] for lease in leases)})' if leases else None


def recent_requests(o):
    log = run('journalctl', '--user', '-u', os.path.basename(o.unit), f'--since=-{o.quiet_seconds}s', '-o', 'cat', '--no-pager')
    count = sum(1 for line in log.splitlines() if REQUEST_LINE.search(line))
    return f'the service answered {count} requests in the last {o.quiet_seconds} s' if count else None


def uses(o, checks):
    """What is using the server, by the checks given. A check that cannot be read says so, and counts."""
    found = []
    for check in checks:
        try: use = check(o)
        except (Failed, OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as e: use = f'{check.__name__} could not be read ({e})'
        if use: found.append(use)
    return found


def stopped(o):
    """Whether somebody stopped the service (to record its snapshots again, say): a restart would start it under them. A `failed` one is no such thing, and new code may be its repair."""
    done = subprocess.run(['systemctl', '--user', 'is-active', os.path.basename(o.unit)], capture_output=True, text=True, timeout=COMMAND_SECONDS)
    state = done.stdout.strip()
    return None if state in ('active', 'activating', 'reloading', 'failed') else f'the service is {state or "in a state that could not be read"}'


OUTSIDE = (stopped, fleet_jobs, fleet_leases, recent_requests)


# ---- the state

def read_state(o): return served_by.load_if_there(o.state, {})


def write_state(o, state):
    os.makedirs(os.path.dirname(o.state), exist_ok=True)
    with open(f'{o.state}.tmp', 'w', encoding='utf-8') as f: json.dump(state, f, indent=1); f.write('\n')
    os.replace(f'{o.state}.tmp', o.state)


def wait_for(o, current, target, found):
    """Says that it waits, and records it. 1 once it has waited STUCK_AFTER; it never moves by force."""
    since = read_state(o).get('since') or served_by.now().isoformat()
    write_state(o, {'since': since, 'from': current, 'to': target, 'waitingOn': found})
    say(f'waiting since {since} to move {current[:8]} to {target[:8]}: {"; ".join(found)}')
    return 1 if served_by.now() - served_by.instant(since) >= STUCK_AFTER else 0


# ---- the move

def check_target(o, target):
    """Builds every page's answers with the code of `target`, from a copy of it, so that a repair that no longer fits its snapshot fails before anything stops. (why that code cannot serve them, None), or (None, the homes it names).
    Failed where no copy can be made, which says nothing of the code."""
    first = service_env(o)['FROZEN_HOME']
    checked = homes_up(o) or homes(o)[:1]      # a home that is already down does not hold the service back
    with tempfile.TemporaryDirectory() as copy:
        run('git', 'clone', '--quiet', '--shared', '--no-checkout', o.checkout, copy)
        run('git', '-C', copy, 'checkout', '--quiet', '--detach', target)
        extra, unread = homes_named_by(copy, first)
        if unread: return f'its rounds.txt cannot be read: {unread}', None
        try:
            for home in checked: run(sys.executable, os.path.join(copy, 'middleware', 'agreement', 'frozen_pages.py'), 'check-served', os.path.join(home, 'snapshots'), env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        except Failed as e: return str(e), None
    return None, [first, *extra]


def answers(url):
    try:
        with urllib.request.urlopen(url, timeout=2): return True
    except urllib.error.HTTPError: return True
    except OSError: return False


def serves(home, commit, started_before):
    data = served_in(home); server = data.get('server') or {}
    return server.get('commit') == commit and server.get('startedAt') != started_before and is_running(data) and answers(data['pages'][0]['url'])


def wait_until_serving(o, commit, started_before, expected):
    deadline = time.monotonic() + START_SECONDS
    while True:
        down = [home for home in expected if not serves(home, commit, started_before)]
        if not down: return
        if time.monotonic() >= deadline: raise Failed(f'the server did not serve {commit[:8]} from {", ".join(map(os.path.basename, down))} within {START_SECONDS} s')
        time.sleep(0.5)


def restart_on(o, commit, up_before, commit_homes):
    """The checkout at `commit`, its unit, and the server restarted and answering from every home of `up_before` that is in `commit_homes` and that its unit still asks for. The commit's rounds.txt is not read here:
    the code in memory may not be the commit's."""
    started_before = (served_now(o).get('server') or {}).get('startedAt')
    git(o, 'checkout', '--quiet', '--detach', commit)
    write_units(o, os.path.join(o.checkout, os.path.relpath(HERE, CHECKOUT)))
    systemctl('daemon-reload')
    systemctl('restart', os.path.basename(o.unit))
    named = homes_of_the_unit(o, commit_homes)
    wait_until_serving(o, commit, started_before, [home for home in up_before if home in named] or named[:1])


def record_failure(o, target, why):
    write_state(o, {'failed': target, 'why': why})
    say(f'failed to move to {target[:8]}: {why}')
    return 1


def move(o, current, target):
    refused, target_homes = check_target(o, target)
    if refused: return record_failure(o, target, f'its code does not serve the snapshots, and nothing was stopped: {refused}')
    with reading_turn.every_slot(o.lock) as taken:
        if not taken: return wait_for(o, current, target, ['a reading holds the reading lock'])
        found = uses(o, OUTSIDE)      # again: the checks of the new code take a while
        if found: return wait_for(o, current, target, found)
        up_before, current_homes = homes_up(o), homes(o)      # read while the checkout is the running code's
        try: restart_on(o, target, up_before, target_homes)
        except Failed as e:
            try: restart_on(o, current, up_before, current_homes)
            except Failed as back: return record_failure(o, target, f'{e}; going back to {current[:8]} failed too: {back}')
            return record_failure(o, target, f'{e}; went back to {current[:8]}')
    write_state(o, {})
    say(f'moved {current[:8]} to {target[:8]}: the server is restarted and answers')
    return 0


def follow(o):
    if git(o, 'status', '--porcelain'): raise Failed(f'the checkout {o.checkout} is not clean')
    git(o, 'fetch', '--quiet', 'origin')
    current, target = git(o, 'rev-parse', 'HEAD'), git(o, 'rev-parse', o.ref)
    changed = server_changes(o, target)
    if not changed:
        if current != target:
            git(o, 'checkout', '--quiet', '--detach', target)
            if write_units(o, units=(o.follow_unit, o.drop_in)): systemctl('daemon-reload')
            say(f'the checkout moved {current[:8]} to {target[:8]}: nothing the server runs changed, so it was not restarted')
        write_state(o, {})
        return 0
    state = read_state(o)
    if state.get('failed') == target:
        say(f'{target[:8]} failed before and is not tried again until {o.ref} moves: {state["why"]}')
        return 1
    with reading_turn.every_slot(o.lock) as free:
        found = [] if free else ['a reading holds the reading lock']
    found += uses(o, OUTSIDE)
    if found: return wait_for(o, current, target, found)
    say(f'moving {current[:8]} to {target[:8]} for {", ".join(changed)}')
    return move(o, current, target)


# ---- the command line

# what the follower's unit passes on to the follower. After a move, the unit is written by the process that ran BEFORE it: an option added here needs a default, and a new @NAME@ in a template a run of service-install
OPTIONS = ('checkout', 'ref', 'env_file', 'unit', 'follow_unit', 'drop_in', 'lock', 'state', 'fleet', 'quiet_seconds', 'path')


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=('run', 'write-units'))
    for name in OPTIONS: ap.add_argument(f'--{name.replace("_", "-")}', required=True)
    ap.add_argument('--no-follower', action='store_true', help="write-units renders the service's unit alone, where nothing would start the follower")
    return ap


def main(argv):
    o = parser().parse_args(argv)
    if o.command == 'write-units':
        write_units(o, units=(o.unit,) if o.no_follower else None)
        return 0
    try: return follow(o)
    except (Failed, OSError, KeyError, ValueError) as e:
        say(f'cannot follow {o.ref}: {e}')
        return 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
