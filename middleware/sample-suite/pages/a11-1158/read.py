"""The trees of these pages as the runtime reads them, for the fixtures of test_a11_1158_rendered_alone.py. `python3 read.py <chrome> <out dir>`, with Chromium 160.0.8195.19.
For each page `<name>.json.gz` holds the reads of one visit: the loaded page, then one after each of the page's steps. `<name>-first.json.gz` holds, for `soon` and `late`, the first read of a visit whose steps were all taken before it, as
where a page restyles between its load and the runtime's first tree. The browser is A11-1083's (`../a11-1083/read.py`); the page script is the runtime's own (page_script.py `LISTENER`)."""
import gzip, importlib.util, json, pathlib, sys, threading, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'runtime'))
import page_raw
from page_script import LISTENER


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


browser = load('a11_1083_read', HERE.parent / 'a11-1083' / 'read.py')
serve = load('a11_1158_serve', HERE / 'serve.py')
PAGES = ('still', 'soon', 'late', 'again', 'told')
FIRST = ('soon', 'late')      # where the page's note says what a first read after the steps cannot
# two frames after the step, by when the style has been computed and the tree brought up to date
STEP = 'new Promise(done => {{ STEPS[{}][1](); requestAnimationFrame(() => requestAnimationFrame(() => done(true))); }})'


def visit(port, url):
    """(`call_many`, a function that takes the page's step `n`) for a page opened with the runtime's script in it, loaded."""
    request = urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank', method='PUT')
    ws = browser.WebSocket(json.load(urllib.request.urlopen(request, timeout=10))['webSocketDebuggerUrl'])
    ws.sock.settimeout(120)
    call_many = browser.commands(ws)
    call_many([('Accessibility.enable', {}), ('DOM.enable', {}), ('Page.enable', {}), ('Page.addScriptToEvaluateOnNewDocument', {'source': LISTENER}), ('Page.navigate', {'url': url})])
    ask = lambda expression, **more: call_many([('Runtime.evaluate', {'expression': expression, 'returnByValue': True, **more})])[0]['result'].get('value')
    browser.wait_until(lambda: ask(browser.LOADED), f'{url} to load')
    return call_many, lambda n: ask(STEP.format(n), awaitPromise=True)


def write(path, what):
    with gzip.GzipFile(path, 'wb', mtime=0) as f: f.write(json.dumps(what, separators=(',', ':')).encode())


if __name__ == '__main__':
    chrome, out = sys.argv[1], pathlib.Path(sys.argv[2])
    server = serve.server('127.0.0.1', 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with browser.browser(chrome) as port:
        for name in PAGES:
            url = f'http://127.0.0.1:{server.server_address[1]}/{name}.html#hold'
            call_many, step = visit(port, url)
            steps = call_many([('Runtime.evaluate', {'expression': 'typeof STEPS === "object" ? STEPS.length : 0', 'returnByValue': True})])[0]['result']['value']
            reads = [page_raw.fetch(call_many)]
            for n in range(steps): step(n); reads.append(page_raw.fetch(call_many))
            write(out / f'{name}.json.gz', reads)
            if name in FIRST:
                call_many, step = visit(port, url)
                for n in range(steps): step(n)
                write(out / f'{name}-first.json.gz', page_raw.fetch(call_many))
    server.shutdown()
