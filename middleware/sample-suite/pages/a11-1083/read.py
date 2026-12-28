"""One DevTools read of each of these pages (page_raw.fetch, as the runtime reads a page), for the fixtures of test_a11_1083_graphics.py. `python3 read.py <chrome> <out dir>`, with Chromium 160.0.8195.19."""
import contextlib, gzip, json, pathlib, shutil, subprocess, sys, tempfile, threading, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'runtime')]
import page_raw, serve
from wsclient import WebSocket

FLAGS = ['--headless=new', '--no-sandbox', '--force-renderer-accessibility', '--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty', '--window-size=1896,988', '--remote-debugging-port=0', '--no-first-run']


LOADED = "document.readyState === 'complete' && location.protocol === 'http:' && [...document.images].every(image => image.complete)"


def wait_until(ready, what):
    """Until `ready()` says so; the time limit is the last guard, and reaching it is an error."""
    for _ in range(600):
        if ready(): return
        time.sleep(0.05)
    raise TimeoutError(f'gave up waiting for {what}')


def commands(ws):
    """`call_many` over one page's socket, one command at a time."""
    sent = [0]
    def call(method, params):
        sent[0] += 1
        ws.send(json.dumps({'id': sent[0], 'method': method, 'params': params}))
        while (message := json.loads(ws.recv())).get('id') != sent[0]: pass
        if 'error' in message: raise RuntimeError(f'{method}: {message["error"].get("message")}')
        return message['result']
    return lambda asked: [call(method, params) for method, params in asked]


@contextlib.contextmanager
def browser(chrome):
    profile = tempfile.mkdtemp()
    process = subprocess.Popen([chrome, *FLAGS, f'--user-data-dir={profile}', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port_file = pathlib.Path(profile, 'DevToolsActivePort')
        wait_until(lambda: port_file.exists() and len(port_file.read_text().split()) > 1, f'{chrome} to open its DevTools port')
        yield int(port_file.read_text().split()[0])
    finally:
        process.kill(); process.wait(); shutil.rmtree(profile, ignore_errors=True)


def read(port, url):
    request = urllib.request.Request(f'http://127.0.0.1:{port}/json/new?{url}', method='PUT')
    ws = WebSocket(json.load(urllib.request.urlopen(request, timeout=10))['webSocketDebuggerUrl'])
    ws.sock.settimeout(30)
    call_many = commands(ws)
    call_many([('Accessibility.enable', {}), ('DOM.enable', {})])
    wait_until(lambda: call_many([('Runtime.evaluate', {'expression': LOADED, 'returnByValue': True})])[0]['result'].get('value'), f'{url} to load')
    return page_raw.fetch(call_many)


if __name__ == '__main__':
    chrome, out = sys.argv[1], pathlib.Path(sys.argv[2])
    server = serve.server('127.0.0.1', 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with browser(chrome) as port:
        for name in ('img', 'svg', 'pseudo', 'canvas', 'role', 'focus'):
            with gzip.GzipFile(out / f'{name}.json.gz', 'wb', mtime=0) as f:
                f.write(json.dumps(read(port, f'http://127.0.0.1:{server.server_address[1]}/{name}.html'), separators=(',', ':')).encode())
    server.shutdown()
