#!/usr/bin/env python3
"""A11-1001: a replay of recorded pages gives the same bytes from a checkout of the base commit and from this tree, on both Chromium builds. No browser, no live reading.

    atomaut budget run --name=ae-replay-equal -- python3 replay_equal.py <checkout of the base commit> [--control]

The recordings are those of the agents host's dev loop (`READINGS`), which hold third parties' pages and are never committed: only counts and ports are printed. Each is replayed with its build's own bundle. The
measured durations (`ms`, `speechMs`, `sweepMs`) are zeroed first: unchanged code does not give them twice. `--control` also replays the base a second time against itself. Exits 1 at the first difference.
"""
import concurrent.futures, glob, hashlib, os, re, subprocess, sys, tempfile

LOOP = os.path.expanduser('~/.local/share/a11ign/dev-loop')
BUILDS = ('159.0.8154.6', '160.0.8195.19')
READINGS = ('pass-42/{build}/batches/*', 'pass-a809-1e/{build}/batches/pages-005')
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
MEASURED = re.compile(rb'("(?:ms|speechMs)": )[0-9.]+|("sweepMs": )\[[^\]]*\]')


def recordings(build):
    return sorted(path for pattern in READINGS for path in glob.glob(os.path.join(LOOP, 'readings', pattern.format(build=build), 'recording-*.jsonl.gz')))


def replayed(tree, build, recording, out):
    bundle = os.path.join(LOOP, 'cache', build, '0.0.0-linux-x64')
    env = {**os.environ, 'EMU_DOWNLOADS': bundle}
    subprocess.run([os.path.join(bundle, 'python', 'bin', 'python3'), '-I', os.path.join(tree, 'middleware', 'runtime', 'replay.py'), recording, '--report-focus', '--out', out],
                   env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(out, 'rb') as f: return MEASURED.sub(lambda m: (m.group(1) or m.group(2)) + b'0', f.read())


def compared(base, other, build, recording):
    with tempfile.TemporaryDirectory() as folder:
        was = replayed(base, build, recording, os.path.join(folder, 'base.json'))
        now = replayed(other, build, recording, os.path.join(folder, 'new.json'))
    ports = sorted({int(p) for p in re.findall(rb'"url": "http://[\w.]+:(18\d{3})/', was)})
    return was == now, was.count(b'"kind": '), ports, hashlib.sha256(was).hexdigest()[:12]


def main(base, control):
    jobs = [(base, ROOT, build, recording) for build in BUILDS for recording in recordings(build)]
    if control: jobs += [(base, base, build, recordings(build)[0]) for build in BUILDS]
    seen, differs = {build: set() for build in BUILDS}, 0
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get('ATOMAUT_BUDGET_JOBS', 4))) as pool:
        running = {pool.submit(compared, *job): job for job in jobs}
        for done in concurrent.futures.as_completed(running):
            _, other, build, recording = running[done]
            same, records, ports, digest = done.result()
            seen[build].update(ports)
            name = os.path.relpath(recording, os.path.join(LOOP, 'readings')).replace(f'/{build}/batches/', ' ')
            print(f'{build} {name}{" (control: base against base)" if other == base else ""}: {"same" if same else "DIFFERS"}, {records} records, sha256 {digest}', flush=True)
            if not same:
                differs = 1
                for each in running: each.cancel()
                break
    for build in BUILDS: print(f'{build}: {len(seen[build])} pages: {" ".join(map(str, sorted(seen[build])))}')
    return differs


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(main(os.path.abspath(sys.argv[1]), '--control' in sys.argv))
