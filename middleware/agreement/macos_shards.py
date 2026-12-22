"""Ask again for the macOS shards of a `production-exam.yml` run that GitHub gave no runner (A11-828).

    python3 macos_shards.py status <run>                          each shard: `read`, `no runner`, `failed` or `waiting`, and the attempt
    python3 macos_shards.py fetch  <run> <dir>                    download each read shard that <dir> does not hold, as <dir>/<build>/shard-<n>/held-out/...
    python3 macos_shards.py refill <run> [--shard <build>/<n>]    re-run the shards with no runner, or that one of them

GitHub drops a queued macOS job that it cannot serve for about 15 minutes, so a lost shard has to be asked for again. Each command makes one pass over `gh` and exits: nothing waits or loops.

`<dir>/<build>` is the shards root `merge_shards.py` takes. A folder holds the shards of one run only, and a shard that is there is never written again."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

REPOSITORY = 'a11ign/announcement-emulator'
SHARD_JOB = re.compile(r'^reading \((?P<build>[^,]+), [^,]+, (?P<shard>\d+)\)$')
READ, NO_RUNNER, FAILED, WAITING = 'read', 'no runner', 'failed', 'waiting'


def gh(*args):
    done = subprocess.run(['gh', *args], capture_output=True, text=True)
    if done.returncode: raise ValueError(f'gh {" ".join(args)} failed: {done.stderr.strip()}')
    return done.stdout


def api(path): return json.loads(gh('api', f'repos/{REPOSITORY}/{path}'))


def state_of(job):
    """A job GitHub never gave a runner ends with no runner name and no steps."""
    if job['status'] != 'completed': return WAITING
    if job['conclusion'] == 'success': return READ
    return FAILED if job.get('runner_name') or job.get('steps') else NO_RUNNER


def shards_of(run):
    """{(build, shard number): its job of the run's latest attempt, with `state`}."""
    found = {}
    for job in api(f'actions/runs/{run}/jobs?filter=latest&per_page=100')['jobs']:
        name = SHARD_JOB.match(job['name'])
        if name: found[(name['build'], int(name['shard']))] = {**job, 'state': state_of(job)}
    if not found: raise ValueError(f'run {run} has no reading shard: it is not a run of production-exam.yml, its reading was skipped, or it was just re-run and GitHub does not list the jobs yet')
    return found


def label(key): return f'{key[0]}/{key[1]}'


def status(run):
    shards = shards_of(run)
    for key in sorted(shards):
        job = shards[key]
        started = f'  started {job["started_at"]}' if job.get('runner_name') else ''      # a kept shard keeps its first start time over a re-run; its attempt number does not say
        print(f'{label(key):<24}{job["state"]:<12}attempt {job["run_attempt"]}{started}')
    print(f'{sum(job["state"] == READ for job in shards.values())} of {len(shards)} read')


def claim(directory, run):
    """Runs are never mixed: the first fetch names the folder's run, and another run is refused."""
    os.makedirs(directory, exist_ok=True)
    marker = os.path.join(directory, 'run.txt')
    if not os.path.exists(marker):
        with open(marker, 'w', encoding='utf-8') as f: f.write(f'{run}\n')
    with open(marker, encoding='utf-8') as f: held = f.read().strip()
    if held != str(run): raise ValueError(f'{directory} holds the shards of run {held}, not of {run}')


def artifact_of(names, key):
    """The one artifact holding the shard, or None."""
    suffix = f'-{key[0]}-shard-{key[1]}'
    found = [name for name in names if name.endswith(suffix)]
    return found[0] if len(found) == 1 else None


def download(run, name, destination, scratch):
    """The artifact in `destination`, whole or not at all. It is put together in `scratch`, outside every shards root, so what a killed download leaves behind is never merged."""
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    partial = tempfile.mkdtemp(prefix='.partial-', dir=scratch)
    try:
        gh('run', 'download', str(run), '--repo', REPOSITORY, '--name', name, '--dir', partial)
        os.rename(partial, destination)
    finally:
        shutil.rmtree(partial, ignore_errors=True)


def fetch(run, directory):
    shards = shards_of(run)
    claim(directory, run)
    names = [a['name'] for a in api(f'actions/runs/{run}/artifacts?per_page=100')['artifacts'] if not a['expired']]
    gone = []
    for key in sorted(shards):
        destination = os.path.join(directory, key[0], f'shard-{key[1]}')
        if shards[key]['state'] != READ or os.path.exists(destination): continue
        name = artifact_of(names, key)
        if not name:
            gone.append(label(key))
            continue
        download(run, name, destination, scratch=directory)
        print(f'fetched {label(key)}')
    if gone: raise ValueError(f'read, but no artifact of the run holds it (they are kept one day): {", ".join(gone)}')


def named(shards, shard):
    by_label = {label(key): key for key in shards}
    if shard not in by_label: raise ValueError(f'no shard {shard}: the run has {", ".join(sorted(by_label))}')
    return by_label[shard]


def refuse_faults(shards, keys):
    faults = [label(k) for k in keys if shards[k]['state'] == FAILED]
    if faults: raise ValueError(f'failed on a runner, a fault to read and not a queue loss: {", ".join(faults)}')


def ended_shards(run):
    """The shards of a run that has ended: GitHub re-runs nothing of one that is going."""
    if api(f'actions/runs/{run}')['status'] != 'completed': raise ValueError(f'run {run} is still going: ask again when it has ended')
    return shards_of(run)


def refill_one(run, shard):
    shards = ended_shards(run)
    key = named(shards, shard)
    refuse_faults(shards, [key])
    if shards[key]['state'] != NO_RUNNER: raise ValueError(f'shard {shard} is not lost: it is {shards[key]["state"]}')
    gh('run', 'rerun', '--repo', REPOSITORY, '--job', str(shards[key]['id']))
    print(f're-running {shard}')


def refill_lost(run):
    shards = ended_shards(run)
    refuse_faults(shards, sorted(shards))
    lost = sorted(label(k) for k in shards if shards[k]['state'] == NO_RUNNER)
    if not lost: raise ValueError(f'run {run} has no lost shard')
    gh('run', 'rerun', str(run), '--repo', REPOSITORY, '--failed')      # the lost ones are all that did not succeed
    print(f're-running {", ".join(lost)}')


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status').add_argument('run', type=int)
    fetching = commands.add_parser('fetch'); fetching.add_argument('run', type=int); fetching.add_argument('directory')
    refilling = commands.add_parser('refill'); refilling.add_argument('run', type=int); refilling.add_argument('--shard', help='<build>/<n>')
    args = parser.parse_args(argv)
    try:
        if args.command == 'status': status(args.run)
        elif args.command == 'fetch': fetch(args.run, args.directory)
        elif args.shard: refill_one(args.run, args.shard)
        else: refill_lost(args.run)
    except ValueError as refusal:
        raise SystemExit(f'macos_shards.py: {refusal}')


if __name__ == '__main__': main(sys.argv[1:])
