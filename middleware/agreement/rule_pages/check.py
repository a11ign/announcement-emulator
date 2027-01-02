"""Whether the browser lays each case out as meant (A11-1298): a case that is not is listed with what was measured, and is not counted. Writes `layout.json` beside the pages.

The family measures its own element (`MEASURE`, JavaScript) and judges it (`laid_out`). A family whose case has an event that a key sets off gives `laid_out_after(case, measured)` too: the element is focused, the case's own
keys are pressed, and it is measured again."""
import glob, importlib.util, json, os, pathlib, shutil, sys, urllib.request

from rule_pages import make

HERE = pathlib.Path(__file__).resolve().parent
RUNTIME = HERE.parents[1] / 'runtime'
KEYS = {'tab': {'key': 'Tab', 'code': 'Tab', 'windowsVirtualKeyCode': 9}, 'enter': {'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'text': '\r'},
        'space': {'key': ' ', 'code': 'Space', 'windowsVirtualKeyCode': 32, 'text': ' '}}


def devtools():
    """The browser launch and the socket of a11-1083's read (`sample-suite/pages/a11-1083/read.py`), which the other reads of made-up pages use too."""
    sys.path.append(str(RUNTIME))
    spec = importlib.util.spec_from_file_location('a11_1083_read', HERE.parents[1] / 'sample-suite' / 'pages' / 'a11-1083' / 'read.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader


def installed_chrome():
    """$RULE_PAGES_CHROME, else a Chrome on the PATH, else the newest Chromium Playwright installed here; None where there is none."""
    cached = glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome'))
    newest = max(cached, key=lambda path: int(path.split('chromium-')[1].split('/')[0]), default=None)
    return os.environ.get('RULE_PAGES_CHROME') or shutil.which('google-chrome') or shutil.which('chromium') or newest


class Tab:
    """One tab of the browser, at the boxes' window size."""
    def __init__(self, reader, port):
        request = urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank', method='PUT')
        ws = reader.WebSocket(json.load(urllib.request.urlopen(request, timeout=10))['webSocketDebuggerUrl'])
        ws.sock.settimeout(30)
        self.close = ws.close
        self.commands, self.wait_until = reader.commands(ws), reader.wait_until
        self.call('Emulation.setDeviceMetricsOverride', {**make.VIEWPORT, 'deviceScaleFactor': 1, 'mobile': False})

    def call(self, method, params): return self.commands([(method, params)])[0]

    def evaluate(self, expression):
        answer = self.call('Runtime.evaluate', {'expression': expression, 'returnByValue': True})
        if 'exceptionDetails' in answer: raise RuntimeError(answer['exceptionDetails']['exception'].get('description'))
        return answer['result'].get('value')

    def open(self, path):
        """Opens the file `path`, or the address it is where it is one."""
        url = path if isinstance(path, str) else path.resolve().as_uri()
        self.call('Page.navigate', {'url': url})
        self.wait_until(lambda: self.evaluate(f"location.href === {json.dumps(url)} && document.readyState === 'complete' && [...document.images].every(image => image.complete)"), f'{url} to load')

    def press(self, key):
        for kind in ('keyDown', 'keyUp'): self.call('Input.dispatchKeyEvent', {'type': kind, **KEYS[key]})


def subject(name): return f'document.querySelector({json.dumps(f"[data-case={json.dumps(name)}] [data-subject]")})'


def why_not(tab, family, name, case):
    """(why the case is not as meant or None, what was measured)."""
    if not tab.evaluate(f'Boolean({subject(name)})'): return 'the page has no element marked data-subject for it', None
    measure = f'({family.MEASURE})({subject(name)})'
    measured = tab.evaluate(measure)
    wrong = family.laid_out(case, measured)
    after = getattr(family, 'laid_out_after', None)
    if wrong or not after: return wrong, measured
    tab.evaluate(f'{subject(name)}.focus()')
    for key in family.keys(case):
        if not key.startswith(make.WHOLE_PAGE): tab.press(key)
    measured = tab.evaluate(measure)
    return after(case, measured), measured


def check(out, chrome, families=make.FAMILIES):
    """The answer for the pages in `out`, written to its `layout.json` too."""
    out, reader = pathlib.Path(out), devtools()
    manifest = json.loads((out / make.MANIFEST).read_text())
    family = make.load(manifest['family'], families)
    wrong, total = [], 0
    (out / make.LAYOUT).unlink(missing_ok=True)      # a check that ends early leaves no older answer behind
    with reader.browser(chrome) as port:
        tab = Tab(reader, port)
        browser = tab.call('Browser.getVersion', {})['product']
        for page in manifest['pages']:
            tab.open(out / f"{page['page']}.html")
            for entry in page['cases']:
                total += 1
                why, measured = why_not(tab, family, entry['name'], entry['values'])
                if why: wrong.append({'case': entry['name'], 'page': page['page'], 'why': why, 'measured': measured})
        tab.close()
    answer = {'browser': browser, 'cases': total, 'laidOut': total - len(wrong), 'notLaidOut': wrong}
    (out / make.LAYOUT).write_bytes(make.as_json(answer).encode())
    return answer
