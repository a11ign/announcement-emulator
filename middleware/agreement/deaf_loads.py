"""How often the browser says nothing of a page, not even its load, and what it said of the commands sent to hear it (A11-853).

    python3 agreement/deaf_loads.py --host <address> --page 18506 --page 18140/gb/en --loads 5000 --parallel 4 --log <file>

For each load Playwright's headless shell opens a new context and page, goes to the address, presses Tab and closes the page. The runtime's own `cdp.Cdp` is attached to the browser, by a subclass (`Watched`). A load is not a
reading: there is no walk and no prediction. Each load is named (`name_of`), and the log of one that was not whole, or did not load, has every `Target.*` message, the messages of the sessions of its page and of what is attached
under it, and the install commands with their answers, in order, up to the page's close. A log holds no page text (ADR 0047): a message is kept as its name and
the few fields of `logged`. A page that does not answer one request is left out, and nothing is asked of the server but its pages. The counts are printed at the end, by build and page.
"""
import argparse, collections, itertools, json, os, re, socket, subprocess, sys, threading, time, traceback, urllib.parse, urllib.request

MIDDLEWARE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(MIDDLEWARE, 'runtime'))
import cdp
import page_script
import devtools

OPEN_LIMIT = 45.0      # seconds the browser has to open, load or close a page: a page the runtime holds and never lets go is not waited for without end
DRAIN_LIMIT = 2.0      # seconds the reads still in flight as a page closes are waited for
HEAR_LIMIT = 10.0      # seconds after the Tab that a key and a tree are waited for before the page is closed
STARTED_LIMIT = 30.0   # seconds the browser and the runtime have to find each other
INSTALL_METHODS = {'Target.attachToTarget', 'Target.setAutoAttach', 'Runtime.enable', 'Runtime.addBinding', 'Accessibility.enable', 'Page.enable', 'Page.addScriptToEvaluateOnNewDocument', 'Runtime.runIfWaitingForDebugger'}
PROGRESS_EVERY = 250
TARGET_FIELDS = ('targetId', 'type', 'attached')

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'launch.ts'), encoding='utf-8') as _launch:      # the switch the middleware gives every browser it reads (A11-1053)
    KEEPS_IMAGES = re.search(r'KEEPS_WHITESPACE_ALT_IMAGES = "([^"]+)"', _launch.read()).group(1)

# The browser's side: one command on stdin at a time, one answer on stdout. `argv[1]`: a folder whose node_modules has the Playwright of the build to read in; `argv[2]`: the DevTools port; `argv[3]`: OPEN_LIMIT in ms.
DRIVER = r"""
const {createRequire} = require('module');
const {chromium} = createRequire(process.argv[1] + '/package.json')('@playwright/test');
const say = o => process.stdout.write(JSON.stringify(o) + '\n');
(async () => {
  const browser = await chromium.launch({args: ['--force-renderer-accessibility', `--remote-debugging-port=${process.argv[2]}`, '@KEEPS_IMAGES@']});
  say({ready: browser.version()});
  let context;
  const within = work => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Object.assign(new Error(), {name: 'HeldTooLong'})), Number(process.argv[3]));
    work.then(resolve, reject).finally(() => clearTimeout(timer));
  });
  for await (const line of require('readline').createInterface({input: process.stdin})) {
    const {url} = JSON.parse(line);
    try {
      if (!url) { if (context) await within(context.close()); context = undefined; say({closed: true}); continue; }
      await within((async () => {
        context = await browser.newContext();
        const page = await context.newPage();
        await page.goto(url, {timeout: 30000});
        await page.keyboard.press('Tab');
      })());
      say({pressed: true});
    } catch (error) { say({error: error.name}); }
  }
  await within(browser.close()).catch(() => {});
  process.exit(0);
})();
""".replace('@KEEPS_IMAGES@', KEEPS_IMAGES)


def name_of(keys, trees):
    """A load by what was heard of it: `whole`; `deaf`, no key and no tree; `unheard`, trees and no key (A11-807's shape); `treeless`, keys and no tree."""
    if keys: return 'whole' if trees else 'treeless'
    return 'unheard' if trees else 'deaf'


def address_of(url):
    """An address as a log keeps it: its port, or `blank`."""
    if url.startswith('about:') or not url: return 'blank'
    return f'port {urllib.parse.urlsplit(url).port}'


def logged(message):
    """What a log keeps of a message of the browser's: its name and session, and of the rest only what cannot hold what a page says: a target's id, type and port, the sessions of `Target.*`, the kind of a binding call, and of an
    answer whether it was an error (the browser's own words) or raised in the page."""
    params = message.get('params') or {}
    kept = {key: message[key] for key in ('id', 'method', 'sessionId') if key in message}
    if 'id' in message:
        if 'error' in message: kept['error'] = message['error'].get('message')
        if 'exceptionDetails' in (message.get('result') or {}): kept['raised'] = True
        return kept
    if kept.get('method', '').startswith('Target.'):
        info = params.get('targetInfo')
        if info: kept.update({key: info[key] for key in TARGET_FIELDS if key in info}, address=address_of(info.get('url', '')))
        kept.update({key: params[key] for key in ('targetId', 'waitingForDebugger') if key in params})
        if 'sessionId' in params: kept['attachedSession'] = params['sessionId']
    elif kept.get('method') == 'Runtime.bindingCalled':
        try: event = json.loads(params.get('payload', ''))
        except ValueError: event = {}
        kept.update(e=event.get('e') if event.get('e') in ('tick', 'keydown', 'focusin', 'live', 'observe') else 'other', topDocument='doc' in event)
    return kept


class Load:
    """What is heard between the opening of one page and its closing. The page of a load is the first page target attached in it (not a popup it opens); what the page before it says late is not counted."""

    def __init__(self):
        self.began = time.monotonic(); self.messages = []; self.targets = set(); self.page_sessions = set(); self.sessions = set(); self.keys = []; self.trees = []; self.failed_reads = []; self.empty_reads = []; self.loads_complete = []; self.sent = {}

    def _note(self, entry): self.messages.append({'ms': round((time.monotonic() - self.began) * 1000, 1), **entry})

    def received(self, message):
        params = message.get('params') or {}; method = message.get('method'); info = params.get('targetInfo') or {}
        if method == 'Target.attachedToTarget':
            if info.get('type') == 'page' and self.targets <= {info['targetId']}:
                self.targets.add(info['targetId']); self.page_sessions.add(params['sessionId']); self.sessions.add(params['sessionId'])
            elif message.get('sessionId') in self.sessions: self.sessions.add(params['sessionId'])      # a frame or a worker of the page
        if method == 'Accessibility.loadComplete': self.loads_complete.append(message.get('sessionId'))
        if 'id' in message:
            command = self.sent.pop(message['id'], None)
            if command: self._note({**logged(message), 'answers': command})
        elif (method or '').startswith('Target.') or message.get('sessionId') in self.sessions:      # every `Target.*`: one that comes before the attach, or where none comes, is kept
            self._note(logged(message))

    def sends(self, ident, method, params, session):
        """An install command, kept with its number so that its answer is kept too."""
        listener = method == 'Runtime.evaluate' and params.get('expression') == page_script.LISTENER
        if method not in INSTALL_METHODS and not listener: return
        self.sent[ident] = 'the listener' if listener else method
        self._note({'sent': self.sent[ident], 'id': ident, **({'sessionId': session} if session else {})})

    def heard(self, pages):
        """The counts of this load, where `pages` are the numbers the runtime gave its targets."""
        keys = sum(page in pages for page in self.keys); trees = sum(page in pages for page in self.trees)
        return {'name': name_of(keys, trees), 'keys': keys, 'trees': trees, 'failedReads': [error for page, error in self.failed_reads if page in pages],
                'emptyReads': sum(target in self.targets for target in self.empty_reads), 'loadComplete': any(session in self.page_sessions for session in self.loads_complete)}


class Watched(cdp.Cdp):
    """The runtime's connection, with what it hears put on `self.load`."""

    def __init__(self, port):
        self.load = Load(); self.connected = threading.Event()
        super().__init__(devtools.AtPort(port), self._event, self._tree, on_connect=self.connected.set, on_read_failed=self._failed)

    def _event(self, event):
        if event.get('e') == 'keydown': self.load.keys.append(event.get('page'))

    def _tree(self, snapshot): self.load.trees.append(snapshot['page'])

    def _failed(self, body): self.load.failed_reads.append((body['page'], body['error'].split(':')[0]))      # the type alone: a converter's message may quote the page

    def _read(self, session, target, generation, cost=None):
        converted = super()._read(session, target, generation, cost)
        if len(converted['nodes']) <= 1: self.load.empty_reads.append(target)
        return converted

    def _handle(self, m):
        self.load.received(m)
        super()._handle(m)

    def _send(self, method, params=None, session=None):
        ident = super()._send(method, params, session)
        self.load.sends(ident, method, params or {}, session)
        return ident

    def _post(self, method, params, session, then=None):
        ident, slot = super()._post(method, params, session, then)
        self.load.sends(ident, method, params, session)
        return ident, slot

    def pages_of(self, load):
        with self.wake: return {number for (_, target), number in self.page_numbers.items() if target in load.targets}


class Browser:
    """One headless shell with the runtime's connection on it."""

    def __init__(self, playwright):
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0)); port = free.getsockname()[1]
        self.child = subprocess.Popen(['node', '-e', DRIVER, playwright, str(port), str(round(OPEN_LIMIT * 1000))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.cdp = None
        try:
            self.build = self._answer()['ready']
            self.cdp = Watched(port)
            if not self.cdp.connected.wait(STARTED_LIMIT): raise RuntimeError('the runtime did not reach the browser')
        except BaseException:
            self.close(); raise

    def _answer(self):
        line = self.child.stdout.readline()
        if not line: raise RuntimeError('the browser driver ended')
        return json.loads(line)

    def _ask(self, command):
        self.child.stdin.write(json.dumps(command) + '\n'); self.child.stdin.flush()
        return self._answer()

    def load(self, url):
        """One load of `url`: (what was heard, the messages). A page that could not be opened is `not loaded`. A runtime that lost the browser raises: what it did not hear then says nothing of the page."""
        load = self.cdp.load = Load(); generation = self.cdp.generation
        answer = self._ask({'url': url})
        deadline = time.monotonic() + HEAR_LIMIT
        while 'pressed' in answer and time.monotonic() < deadline:
            if load.heard(self.cdp.pages_of(load))['name'] == 'whole': break
            time.sleep(0.02)
        self._ask({})
        deadline = time.monotonic() + DRAIN_LIMIT
        while self.cdp.busy() and time.monotonic() < deadline: time.sleep(0.02)      # a read that the close ends is one of this load's
        if not self.cdp.thread.is_alive() or self.cdp.generation != generation: raise RuntimeError('the runtime lost the browser')
        heard = load.heard(self.cdp.pages_of(load))
        if 'pressed' not in answer: heard.update(name='not loaded', error=answer.get('error'))
        return heard, load.messages

    def close(self):
        if self.cdp: self.cdp.stop()
        self.child.stdin.close()
        try: self.child.wait(OPEN_LIMIT)
        except subprocess.TimeoutExpired: self.child.kill()
        if self.cdp: self.cdp.join()


class Run:
    """The loads of every browser, counted together, until as many as asked for, as many deaf ones, or the time is up."""

    def __init__(self, urls, loads, stop_deaf, minutes, log):
        self.pages = itertools.islice(itertools.cycle(urls), loads); self.stop_deaf = stop_deaf; self.deadline = time.monotonic() + minutes * 60; self.log = log
        self.counts = collections.Counter(); self.lock = threading.Lock(); self.deaf = 0; self.read_loads = 0; self.broken = False

    def next_page(self):
        with self.lock:
            if self.deaf >= self.stop_deaf or time.monotonic() > self.deadline: return None
            return next(self.pages, None)

    def record(self, build, page, heard, messages):
        with self.lock:
            port = address_of(page)
            self.counts[build, port, heard['name']] += 1; self.read_loads += 1
            if not self.read_loads % PROGRESS_EVERY: print(f'{self.read_loads} loads, {self.deaf} deaf', file=sys.stderr)
            self.counts[build, port, 'failed reads'] += len(heard['failedReads']); self.counts[build, port, 'empty reads'] += heard['emptyReads']
            if heard['name'] == 'whole': return
            self.deaf += heard['name'] == 'deaf'
            self.log.write(json.dumps({'build': build, 'page': port, **heard, 'messages': messages}, separators=(',', ':')) + '\n'); self.log.flush()
            print(f'{heard["name"]}: {port} (load {self.read_loads})', file=sys.stderr)

    def read(self, playwright):
        """One browser's loads. A browser that fails ends its own, and the run as a whole is `broken`: its counts are not those that were asked for."""
        try:
            browser = Browser(playwright)
            try:
                while (page := self.next_page()) is not None:
                    self.record(browser.build, page, *browser.load(page))
            finally: browser.close()
        except Exception:
            self.broken = True; traceback.print_exc()

    def table(self):
        rows = {}
        for (build, page, what), count in sorted(self.counts.items()): rows.setdefault(f'{build} {page}', {})[what] = count
        return rows


def answers(url):
    try:
        with urllib.request.urlopen(url, timeout=10): return True
    except OSError: return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--host', required=True, help='the address the pages are served on')
    parser.add_argument('--page', action='append', required=True, help='a port, with a path where the page is not at /')
    parser.add_argument('--loads', type=int, default=5000)
    parser.add_argument('--stop-deaf', type=int, default=3)
    parser.add_argument('--minutes', type=float, default=45)
    parser.add_argument('--parallel', type=int, default=1)
    parser.add_argument('--playwright', default=MIDDLEWARE, help='a folder whose node_modules has the Playwright to read with')
    parser.add_argument('--log', required=True)
    args = parser.parse_args()
    urls = [f'http://{args.host}:{page if "/" in page else page + "/"}' for page in args.page]
    served = [url for url in urls if answers(url)]
    for url in sorted(set(urls) - set(served)): print(f'left out, it does not answer: {address_of(url)}', file=sys.stderr)
    if not served: sys.exit('no page answers')
    with open(args.log, 'w') as log:
        run = Run(served, args.loads, args.stop_deaf, args.minutes, log)
        threads = [threading.Thread(target=run.read, args=(args.playwright,)) for _ in range(args.parallel)]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
    print(json.dumps(run.table(), indent=1))
    if run.broken: sys.exit('a browser failed: the counts are not whole')


if __name__ == '__main__': main()
