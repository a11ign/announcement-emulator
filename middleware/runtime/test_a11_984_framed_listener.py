"""A11-984: a frame of the page's own site is sometimes never heard, and nothing says so (18104's embedded video). The runtime asks each such frame, once it has loaded, whether it can be heard, cures what it finds, and says so where
it cannot. Each test puts a frame with nothing to focus into one of the states a silent frame can be in, tabs into it and out again through the runtime's own connection, and reads what the runtime was told.

In a real browser; skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import contextlib, http.server, io, json, pathlib, shutil, socket, subprocess, threading, time, unittest
from unittest import mock

import cdp, devtools
import frame_listening
import page_script

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent
KEEP = "if (!window.__added) { window.__added = []; const add = window.addEventListener; window.addEventListener = (...listener) => { window.__added.push(listener); add.apply(window, listener); }; }"      # notes each listener of the window, so that a frame can take them off
TAKE_OFF = 'for (const listener of window.__added.splice(0)) window.removeEventListener(...listener);'
TEXT = '<title>frame</title><p>a video</p>'
FRAMES = {      # the frame's document in each state
    'healthy': TEXT,
    'unbound': TEXT + '<script>delete window.__ae;</script>',
    'deaf': TEXT + f'<script>{TAKE_OFF}</script>',
    'outer': '<title>another site</title><iframe src="/frame/healthy"></iframe>',      # a frame of another site, with a frame of its own site in it
    'own-dispatch': TEXT + '<script>window.dispatchEvent = () => true;</script>',      # a page's own, which sends nothing
    'own-event-target': TEXT + '<script>window.EventTarget = {};</script>',      # a page's own name, which is no class
    'no-scripts': TEXT,
    'uncurable': TEXT + "<script>delete window.__ae; Object.defineProperty(window, '__ae', {value: () => {}});</script>",
}
# A frame made by a script, in a shadow tree, whose first document is read at once: `srcdoc` then takes the window over, where the listeners were lost, and no `load` reaches the page's document (A11-902)
REPLACED = """<div id="holder"></div><script>{
  const frame = document.createElement('iframe'); frame.srcdoc = %s;
  document.getElementById('holder').attachShadow({mode: 'open'}).appendChild(frame);
  const inner = frame.contentWindow; frame.contentDocument; for (const listener of inner.__added.splice(0)) inner.removeEventListener(...listener);
}</script>""" % json.dumps(TEXT).replace('</', '<\\/')

DRIVE = r"""
const {chromium} = require('@playwright/test');
const [port, url, early, executablePath] = process.argv.slice(1);
const told = () => new Promise(done => process.stdin.once('data', done));
(async () => {
  let browser;
  const {KEEPS_WHITESPACE_ALT_IMAGES} = await import(process.cwd() + '/src/launch.ts');
  try { browser = await chromium.launch({executablePath: executablePath || undefined, args: ['--remote-debugging-port=' + port, '--site-per-process', KEEPS_WHITESPACE_ALT_IMAGES]}); }
  catch (error) {
    if (!/executable doesn't exist/i.test(error.message)) throw error;      // a browser that is there and does not start is a failure: a skip reads as a pass
    console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return;
  }
  const page = await browser.newPage();
  page.setDefaultTimeout(60000);
  if (early) await page.goto(url);      // the page and its frame are loaded before the runtime is there
  console.log('{}'); await told();
  if (!early) await page.goto(url);
  console.log('{}'); await told();
  // Waits for the focus to have moved: a shadow host that holds the frame has an id of its own, so 'frame' is whatever is not the page's body or a link.
  const focused = id => page.waitForFunction(id => {
    const active = document.activeElement;
    return id === 'frame' ? active !== document.body && !['before', 'after'].includes(active.id) : active.id === id;
  }, id);
  await page.focus('#before'); console.log('{}'); await told();
  await page.keyboard.press('Tab'); await focused('frame'); console.log('{}'); await told();
  await page.keyboard.press('Tab'); await focused('after'); console.log('{}'); await told();
  await browser.close();
  process.exit(0);
})();
"""


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


LIMIT = 60      # seconds: only what never comes reaches it


def until(condition, what):
    end = time.monotonic() + LIMIT
    while not condition():
        if time.monotonic() > end: raise AssertionError(f'not within {LIMIT} s: {what}')
        time.sleep(0.02)


class Settled:
    """What the runtime asked the browser and has had answered, noted at `Cdp._post`."""
    def __init__(self): self.listening = False; self.pending = {}; self.ended = set()

    def wrapping(self, post):
        def noted(connection, method, params, session, then=None):
            expression, key = params.get('expression', ''), (session, params.get('contextId'))
            asks = '__aeHear(' in expression
            listens = 'contextId' not in params and expression == frame_listening.LISTENER
            if asks: self.pending[key] = self.pending.get(key, 0) + 1
            def answered(message):
                if then: then(message)      # first: it may ask again
                if listens: self.listening = True
                if asks:
                    self.pending[key] -= 1
                    if not self.pending[key]: self.ended.add(key)
            return post(connection, method, params, session, then=answered if asks or listens else then)
        return noted

    def every_frame_answered(self, connection):
        """Whether each frame's document that is there now has been asked and has answered for the last time."""
        mains = set(list(connection.target_of.values())) | {frame['id'] for frame in list(connection.frames.values())}
        now = [(session, context) for session, held in list(connection.contexts.items()) for frame, context in list(held.items()) if frame not in mains]
        return bool(now) and all(key in self.ended and not self.pending[key] for key in now)


def drained(connection):
    with connection.out: return not connection.outbox      # under its lock: an event is handed on before it is free again


def round_trip(connection):
    """Has each session answer once: what the browser said before that answer has been heard by then."""
    for session in [*connection.target_of, *connection.frames]:
        back = threading.Event()
        connection._post('Runtime.evaluate', {'expression': '1'}, session, then=lambda message, back=back: back.set())
        if not back.wait(LIMIT): raise AssertionError(f'not within {LIMIT} s: an answer from a session')


class Pages(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        case = self.path.strip('/').split('/')[-1]
        if self.path.startswith('/frame/'): body = FRAMES[case]
        else:
            sandbox = ' sandbox="allow-same-origin"' if case == 'no-scripts' else ''      # an advertisement's: no listener of it ever runs
            source = f'http://localhost:{self.server.server_port}/frame/outer' if case == 'other-site' else f'/frame/{case}'      # `localhost` is another site than 127.0.0.1, and a target of its own
            frame = REPLACED if case == 'replaced' else f'<iframe{sandbox} src="{source}"></iframe>'
            body = f'<title>page</title><a href="#a" id="before">before</a>{frame}<a href="#b" id="after">after</a>'
        self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(body.encode())

    def log_message(self, *args): pass


@unittest.skipUnless(NODE, 'node is not installed')
class AFramedDocumentThatIsNotHeard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Pages)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.server.shutdown(); cls.server.server_close()

    def heard(self, case, bare=False, early=False, frame_heard=True, browser=''):
        """The events of the walk, and what was written on stderr. `bare`: the script is not set to run in a new frame, so that a frame's document has none. `early`: the page is loaded before the runtime connects. `frame_heard`: the
        focus moving into the frame is told, else only the key that moves it is. `browser`: the file started as the browser, else Playwright's own."""
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        port, events, err = free_port(), [], io.StringIO()
        url = f'http://127.0.0.1:{self.server.server_port}/{case}'
        node = subprocess.Popen([NODE, '-e', DRIVE, str(port), url, 'early' if early else '', browser], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=MIDDLEWARE)
        self.addCleanup(node.wait); self.addCleanup(node.kill); self.addCleanup(node.stdout.close); self.addCleanup(node.stdin.close)

        def step():
            got = json.loads(node.stdout.readline() or '{"ended": true}')
            if 'ended' in got: self.fail('the driver ended')
            if 'skip' in got: self.skipTest(got['skip'])

        def go(): node.stdin.write('go\n'); node.stdin.flush()
        settled, post = Settled(), cdp.Cdp._post
        send, noting = cdp.Cdp._send, []      # `noting`: the scripts sent that note their listeners, which `deaf` and `replaced` need to take them off
        def without_it(self, method, params=None, session=None):
            if bare and method == 'Page.addScriptToEvaluateOnNewDocument': params = {'source': 'if (window === window.top) {' + params['source'] + '}'}
            if KEEP in (params or {}).get('source', ''): noting.append(method)
            return send(self, method, params, session)
        with mock.patch.object(frame_listening, 'LISTENER', KEEP + ';\n' + page_script.LISTENER), mock.patch.object(cdp.Cdp, '_send', without_it), mock.patch.object(cdp.Cdp, '_post', settled.wrapping(post)), contextlib.redirect_stderr(err):
            step()
            connection = cdp.Cdp(devtools.AtPort(port), events.append, lambda tree: None)
            def told(what): until(lambda: what in self.said(events[at:]), f'{what} is told')
            try:
                until(lambda: settled.listening, 'the script is in the page')
                go(); step(); round_trip(connection); until(lambda: settled.every_frame_answered(connection), 'each frame has been asked and has answered')
                at = len(events)
                go(); step(); told('focus:before')
                go(); step(); told('focus:the frame' if frame_heard else 'key:Tab')
                go(); step(); told('focus:after')
                round_trip(connection); until(lambda: drained(connection), 'every event is told')      # an event told twice is in by now
                walk = events[at:]
                go(); node.wait(timeout=LIMIT)
            finally: connection.stop()
        self.assertTrue(noting, 'the runtime did not put in the script that notes its listeners: the patch of `LISTENER` is not where it is read')
        self.all_events = events
        return walk, err.getvalue()

    ONCE_EACH = ['focus:before', 'key:Tab', 'focus:the frame', 'key:Tab in the frame', 'focus:after']

    @staticmethod
    def said(events):
        out = []
        for event in events:
            if event['e'] == 'keydown': out.append(f'key:{event["key"]}' + (' in the frame' if '/frame/' in event['url'] or event['url'] == 'about:srcdoc' else ''))
            elif event['e'] == 'focusin': out.append('focus:the frame' if event.get('frame') else f'focus:{event["id"]}')
        return out

    def assert_heard(self, case, **how):
        walk, err = self.heard(case, **how)
        self.assertEqual(self.said(walk), self.ONCE_EACH)
        self.assertEqual(self.unheard(err), [])

    @staticmethod
    def unheard(err): return [line for line in err.splitlines() if 'could not be listened on' in line]

    def test_a_healthy_frame_has_each_event_told_once(self): self.assert_heard('healthy')

    def test_a_frame_whose_document_has_no_listener_is_heard(self): self.assert_heard('healthy', bare=True)

    def test_a_frame_that_was_loaded_before_the_runtime_was_there_is_heard(self): self.assert_heard('healthy', early=True)      # 18104's: its document was made before the script was set to run in new ones

    def test_a_frame_inside_a_frame_of_another_site_that_was_there_first_is_heard(self): self.assert_heard('other-site', early=True)

    def test_a_frame_that_has_lost_the_binding_is_heard(self): self.assert_heard('unbound')

    def test_a_frame_whose_window_a_new_document_took_over_is_heard(self): self.assert_heard('replaced')

    def test_a_frame_whose_windows_listeners_were_dropped_is_heard(self): self.assert_heard('deaf')

    def test_a_frame_that_replaced_dispatch_event_is_not_taken_for_deaf(self):
        self.assert_heard('own-dispatch')
        self.assertEqual(self.observed_in_the_frame(), 1)

    def test_a_frame_that_replaced_dispatch_event_before_the_runtime_was_there_is_not_taken_for_deaf(self):
        self.assert_heard('own-dispatch', early=True)
        self.assertEqual(self.observed_in_the_frame(), 1)

    def test_a_frame_that_took_the_name_event_target_before_the_runtime_was_there_is_heard(self): self.assert_heard('own-event-target', early=True)

    def assert_said_mute_and_not_cured(self, **how):
        walk, err = self.heard('no-scripts', frame_heard=False, **how)
        self.assertEqual(self.unheard(err), ['a page or frame could not be listened on, and what it does is not heard: mute'])
        self.assertEqual(self.observed_in_the_frame(), 0)

    def test_a_frame_that_runs_no_listener_is_said_once_and_not_cured(self): self.assert_said_mute_and_not_cured()

    def test_a_frame_that_runs_no_listener_and_was_there_first_is_said_once_and_not_cured(self): self.assert_said_mute_and_not_cured(early=True)

    def test_a_browser_that_is_there_and_does_not_start_is_a_failure(self):
        with self.assertRaisesRegex(AssertionError, 'the driver ended'):
            try: self.heard('healthy', browser=shutil.which('false'))
            except unittest.SkipTest as skipped:      # a skip would pass this test by: it is what is not to happen
                if 'playwright is not installed' in str(skipped): raise
                raise AssertionError(f'skipped: {skipped}')

    def test_a_browser_that_is_not_there_is_a_skip(self):
        with self.assertRaisesRegex(unittest.SkipTest, 'no Chromium|playwright is not installed'): self.heard('healthy', browser=str(MIDDLEWARE / 'no-browser-here'))

    def observed_in_the_frame(self): return sum(e['e'] == 'observe' and '/frame/' in e['url'] for e in self.all_events)

    def test_a_frame_that_cannot_be_cured_is_said_once_on_stderr(self):
        walk, err = self.heard('uncurable', frame_heard=False)
        self.assertEqual(err.count('a page or frame could not be listened on, and what it does is not heard: unbound'), 1, err)
        self.assertEqual(self.said(walk), ['focus:before', 'key:Tab', 'focus:after'])


def bare_connection(answer):
    """A `Cdp` with one page and one frame and no browser: each evaluate sent is answered by `answer(message_count, then)`."""
    connection = cdp.Cdp.__new__(cdp.Cdp); connection.begun = {}
    connection.contexts = {'page': {'child': 7}}; connection.wake = threading.Condition(); connection.heard_answers = set(); connection.asked = 0; connection.checking = set()
    connection.posted = []
    def post(method, params, session, then=None): connection.posted.append(params['expression']); answer(len(connection.posted), then)
    connection._post = post
    return connection


class OneCheckOfAFrame(unittest.TestCase):
    def test_nothing_is_said_of_a_page_that_has_gone(self):      # a closed page is not a frame that cannot be heard: the browser's answers are errors
        for error in (devtools.PAGE_CLOSED, devtools.BROWSER_GONE, 'Cannot find context with specified id'):
            connection = bare_connection(lambda count, then: then({'error': {'message': error}}))
            with contextlib.redirect_stderr(io.StringIO()) as err: connection._check_heard('page', 'child')
            self.assertEqual((len(connection.posted), err.getvalue()), (1, ''), error)

    def test_a_frame_that_is_being_asked_is_not_asked_beside(self):      # one the browser says has loaded as the page's frames are asked
        connection = bare_connection(lambda count, then: None)
        connection._check_heard('page', 'child'); connection._check_heard('page', 'child')
        self.assertEqual(len(connection.posted), 1)


if __name__ == '__main__': unittest.main()
