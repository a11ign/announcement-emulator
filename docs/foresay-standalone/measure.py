"""The figures of the engine before the session is built (A11-1206): its boot, the first prediction, its memory at rest and a drain's time, with no Playwright package.

    python3 docs/foresay-standalone/measure.py <an unpacked bundle> <a Chromium executable> [runs]

Linux only: memory is read from /proc. The browser runs headless and without its sandbox, as Playwright starts it.
"""
import json, os, statistics, subprocess, sys, tempfile, threading, time

MARK = 'measure'
PAGE = 'data:text/html,<title>T</title><main><h1>Hello</h1><a href=%22%23b%22>Link B</a><label>Name <input></label></main>'
REST = 3      # seconds after the first prediction before memory is read


def rss_mib(root):
    """The resident memory of `root` and of every process under it, in MiB."""
    parents, resident = {}, {}
    for pid in filter(str.isdigit, os.listdir('/proc')):
        try:
            with open(f'/proc/{pid}/status') as f: status = dict(line.split(':', 1) for line in f)
        except OSError: continue
        parents[int(pid)] = int(status['PPid']); resident[int(pid)] = int(status.get('VmRSS', '0 kB').split()[0])
    family = {root}
    while more := {pid for pid, parent in parents.items() if parent in family} - family: family |= more
    return sum(resident.get(pid, 0) for pid in family) / 1024


def start_engine(bundle, profiles):
    return subprocess.Popen([os.path.join(bundle, 'python/bin/python3'), '-I', os.path.join(bundle, 'middleware/runtime/main.py'), '--browser-mark', MARK, '--profiles', profiles],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={**os.environ, 'EMU_DOWNLOADS': bundle, 'PYTHONDONTWRITEBYTECODE': '1'})


def start_browser(chromium, profiles):
    profile = os.path.join(profiles, 'playwright_chromiumdev_profile-measure')      # the engine looks only in folders named as Playwright names them
    return subprocess.Popen([chromium, '--headless', '--no-sandbox', '--no-first-run', f'--user-data-dir={profile}', '--remote-debugging-port=0', '--force-renderer-accessibility', f'--foresay-browser={MARK}', PAGE],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def send(engine, **command):
    engine.stdin.write(json.dumps(command) + '\n'); engine.stdin.flush()


def read(engine):
    return json.loads(engine.stdout.readline())


def first_speech(engine, began):
    """The boot the engine reports, and how long after `began` its first speech came."""
    found = {}
    while 'first' not in found:
        message = read(engine)
        if message['type'] == 'ready': found['boot'] = message['bootMs']
        elif message['type'] == 'record' and message['rec']['kind'] == 'speech': found['first'] = round((time.monotonic() - began) * 1000)
    return found


def drain_ms(engine):
    asked = time.monotonic()
    send(engine, cmd='drain', id=1)
    while read(engine)['type'] != 'drained': pass
    return round((time.monotonic() - asked) * 1000)


def once(bundle, chromium):
    with tempfile.TemporaryDirectory() as profiles:
        began = time.monotonic()
        engine, browser = start_engine(bundle, profiles), start_browser(chromium, profiles)
        guard = threading.Timer(60, engine.kill); guard.start()      # an engine that says nothing ends the read
        try:
            found = first_speech(engine, began)
            time.sleep(REST)
            found['rss'] = round(rss_mib(engine.pid))
            found['drain'] = drain_ms(engine)
            send(engine, cmd='quit')
            engine.wait(10)
            return found
        finally:
            guard.cancel(); engine.kill(); browser.terminate(); browser.wait(10)


def main():
    bundle, chromium = os.path.abspath(sys.argv[1]), sys.argv[2]
    runs = [once(bundle, chromium) for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 5)]
    for name, unit in (('boot', 'ms'), ('first', 'ms'), ('rss', 'MiB'), ('drain', 'ms')):
        values = [run[name] for run in runs]
        print(f'{name}: median {statistics.median(values)} {unit}, from {min(values)} to {max(values)} ({len(values)} runs)')


if __name__ == '__main__': main()
