"""A11-1169, step 2: what the browser tells the runtime of each made page, kept so that the tests convert and read them without a browser.

    python3 snapshot_pages.py <chrome> <out.json.gz> [<page.html> ...]      (no page: all of pages/)

Each page is opened in its own headless browser process's tab, over the DevTools protocol, and read as the runtime reads a page (middleware/runtime/page_raw.py `fetch`). The pages are our own.
It also checks that the inner HTML made from each snapshot (page_dom.py `inner_html`) is what the page's own `innerHTML` says of every formula.
"""
import functools, gzip, http.server, json, pathlib, subprocess, sys, tempfile, threading, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'runtime'))
import page_dom, page_raw, wsclient      # noqa: E402

FORMULAS = 'JSON.stringify([...document.querySelectorAll("math, [role=math]")].map(element => element.innerHTML))'


class Tab:
    def __init__(self, url): self.socket = wsclient.WebSocket(url, timeout=30); self.sent = 0

    def call_many(self, commands):
        waiting = []
        for method, params in commands:
            self.sent += 1; waiting.append(self.sent)
            self.socket.send(json.dumps({'id': self.sent, 'method': method, 'params': params}))
        answers = {}
        while len(answers) < len(waiting):
            message = json.loads(self.socket.recv())
            if message.get('id') in waiting: answers[message['id']] = message.get('result', {})
        return [answers[number] for number in waiting]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(folder):
    """The pages of one folder over HTTP, so that no address of this machine's files is in what is kept."""
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def snapshot(tab, path, url):
    tab.call_many([('Page.enable', {}), ('Page.navigate', {'url': url})])
    for _ in range(100):
        state, = tab.call_many([('Runtime.evaluate', {'expression': 'document.readyState + " " + location.href', 'returnByValue': True})])
        if state['result']['value'] == f'complete {url}': break
        time.sleep(0.1)
    else: raise RuntimeError(f'{path.name} did not load')
    raw = page_raw.fetch(tab.call_many)
    said, = tab.call_many([('Runtime.evaluate', {'expression': FORMULAS, 'returnByValue': True})])
    check(path, raw, json.loads(said['result']['value']))
    return raw


def check(path, raw, expected):
    dom = page_dom.Dom.of(raw)
    formulas = [backend for backend in dom.elements if dom.get(backend)['tag'] == 'math' or dom.get(backend)['attrs'].get('role') == 'math']
    made = [dom.inner_html(backend) for backend in formulas]
    if made != expected: raise SystemExit(f'{path.name}: the inner HTML differs\n  made {made}\n  page {expected}')


def main(chrome, out, pages):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:      # the browser's helpers go on writing for a moment after it has ended
        browser = subprocess.Popen([chrome, '--headless', '--remote-debugging-port=0', f'--user-data-dir={profile}', '--no-sandbox', '--window-size=1280,720', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            port_file = pathlib.Path(profile, 'DevToolsActivePort')
            for _ in range(200):
                if port_file.exists() and port_file.read_text().count('\n'): break
                time.sleep(0.1)
            port = int(port_file.read_text().split()[0])
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list') as answer: target = next(t for t in json.load(answer) if t['type'] == 'page')
            tab = Tab(target['webSocketDebuggerUrl'])
            read = {}
            for path in pages:
                server = serve(path.parent)
                try: read[path.stem] = snapshot(tab, path, f'http://127.0.0.1:{server.server_port}/{path.name}')
                finally: server.shutdown(); server.server_close()
        finally:
            browser.terminate(); browser.wait()
    pathlib.Path(out).write_bytes(gzip.compress(json.dumps(read, sort_keys=True, separators=(',', ':')).encode(), mtime=0))
    print(f'{len(read)} pages in {out}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], [pathlib.Path(p).resolve() for p in sys.argv[3:]] or sorted((HERE / 'pages').glob('*.html')))
