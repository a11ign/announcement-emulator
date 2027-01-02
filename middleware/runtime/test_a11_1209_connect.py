"""A11-1209: `foresay.connect` in a real browser with the runtime. It watches one page of a browser the test started, through a relay that keeps every DevTools command, beside an unrelated tab and a second browser: a stale
address, a connection that is cut while the browser lives, a browser ended with another on its port, several pages, a closed page, a navigation, and ten connects and closes that leave nothing.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing."""
import json, os, pathlib, subprocess, tempfile, threading, time, unittest, urllib.request

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_a11_1209_scoped import CHROMIUM, STATE, Browser, Relay, Site, listeners, other_site, same_site
from test_replay import DOWNLOADS, HAVE

# The SDK as a program uses it, told what to do by a line of JSON each and answering each with one; every event of a session is written as it comes
DRIVE = r"""
import { createInterface } from "node:readline";
const { foresay } = await import(process.cwd() + "/src/core.ts");
const write = (line) => process.stdout.write(JSON.stringify(line) + "\n");
const failure = ({ code, message, pages }) => ({ code, message, pages });
let session;
async function forward(events) { for await (const event of events) write({ event }); write({ over: true }); }
const DO = {
  async connect({ options }) { session = await foresay.connect({ ...options, bundle: process.env.AE_TRIAL_BUNDLE, sweeps: false }); forward(session.events({ since: 0 })); return { owns: session.owns, pages: session.pages() }; },
  async pages() { return { pages: session.pages() }; },
  async drain() { return await session.drain(); },
  async close() { await session.close(); return {}; },
};
for await (const line of createInterface({ input: process.stdin })) {
  const command = JSON.parse(line);
  try { write({ answer: await DO[command.do](command) }); } catch (error) { write({ error: failure(error) }); }
}
"""


def below(pid):
    """The command lines of every process under `pid` that has not ended."""
    parents = {}
    for entry in pathlib.Path('/proc').iterdir():
        if not entry.name.isdigit(): continue
        try: state, parent = (entry / 'stat').read_text().rsplit(')', 1)[1].split()[:2]
        except OSError: continue
        if state != 'Z': parents.setdefault(int(parent), []).append(int(entry.name))
    found = []
    def walk(of):
        for child in parents.get(of, []):
            try: found.append(pathlib.Path(f'/proc/{child}/cmdline').read_bytes().replace(b'\0', b' ').decode(errors='replace'))
            except OSError: pass
            walk(child)
    walk(pid)
    return found


class Driver:
    def __init__(self, bundle):
        self.process = subprocess.Popen([NODE, '--input-type=module', '--eval', DRIVE], cwd=MIDDLEWARE, env={**os.environ, 'AE_TRIAL_BUNDLE': str(bundle)}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.answers, self.events, self.errors, self.over = [], [], [], 0
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=lambda: self.errors.extend(self.process.stderr), daemon=True).start()

    def _read(self):
        for line in self.process.stdout:
            message = json.loads(line)
            if 'event' in message: self.events.append(message['event'])
            elif 'over' in message: self.over += 1
            else: self.answers.append(message)

    def wait(self, ready, what, seconds=60):
        deadline = time.time() + seconds
        while not ready():
            if time.time() > deadline or self.process.poll() is not None: raise AssertionError(f'timed out waiting for {what}: {self.events[-20:]} {"".join(self.errors[-20:])}')
            time.sleep(0.05)

    def ask(self, do, **more):
        asked = len(self.answers)
        self.process.stdin.write(json.dumps({'do': do, **more}) + '\n'); self.process.stdin.flush()
        self.wait(lambda: len(self.answers) > asked, f'the answer to {do}', 90)
        return self.answers[asked]

    def answer(self, do, **more):
        answered = self.ask(do, **more)
        if 'error' in answered: raise AssertionError(f'{do}: {answered["error"]}')
        return answered['answer']

    def refusal(self, **options):
        answered = self.ask('connect', options=options)
        if 'error' not in answered: raise AssertionError(f'connected: {answered}')
        return answered['error']

    def of(self, kind): return [e for e in list(self.events) if e['kind'] == kind]

    def speech(self): return [e['text'] for e in self.of('speech')]

    def ended(self): return [e.get('reason') for e in self.of('status') if e['status'] == 'closed']

    def close(self):
        if self.process.poll() is None: self.process.kill(); self.process.wait()
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr): stream.close()


@unittest.skipUnless(NODE and HAVE and BUNDLED and CHROMIUM, "needs node, a bundle's full layout with NVDA's source in EMU_DOWNLOADS and a Chromium")
class Connected(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix='a11-1209-bundle-')
        cls.bundle = bundle_over(DOWNLOADS, pathlib.Path(cls.folder.name))

    @classmethod
    def tearDownClass(cls): cls.folder.cleanup()

    def setUp(self):
        self.site = Site(); self.addCleanup(self.site.server_close); self.addCleanup(self.site.shutdown)
        self.browser, self.target, self.session = self.started()
        self.relay = Relay(self.browser.port); self.addCleanup(self.relay.close)
        self.endpoint = f'http://127.0.0.1:{self.relay.port}'
        self.driver = Driver(self.bundle); self.addCleanup(self.driver.close)

    def started(self):
        """(a browser with an unrelated tab and the chosen page, the chosen target, the test's session of it)"""
        browser = Browser(); self.addCleanup(browser.close)
        # the blank tab it started with is the unrelated one
        [(blank, _)] = browser.pages()
        session = browser.send('Target.attachToTarget', {'targetId': blank, 'flatten': True})['sessionId']
        browser.send('Page.navigate', {'url': self.site.url('/unrelated.html')}, session)
        browser.wait(lambda: browser.value(session, 'document.title') == 'Unrelated page', 'the unrelated tab')
        return browser, *browser.open(self.site.url('/chosen.html'))

    def connect(self, **options):
        return self.driver.answer('connect', options={'endpoint': self.endpoint, 'page': self.target, **options})

    def tab(self, expected, browser=None, session=None):
        before = len(self.driver.speech())
        (browser or self.browser).key(session or self.session)
        self.driver.wait(lambda: any(expected in text for text in self.driver.speech()[before:]), f'{expected!r} to be said, of {self.driver.speech()}')

    def contents(self):
        return (self.browser.value(self.session, STATE), listeners(self.browser, self.session), same_site(self.browser, self.session), other_site(self.browser), self.browser.value(self.session, 'typeof window.__ae'), self.browser.pages())

    def attached_targets(self):
        return {c['params']['targetId'] for _, c in self.relay.commands if c['method'] in ('Target.attachToTarget', 'Target.getTargetInfo')}

    def test_of_several_pages_one_is_named_and_nothing_of_another_tab_or_browser_is_read(self):
        second, _, second_session = self.started()
        second_pages = second.pages()
        second_held = (listeners(second, second_session), second.value(second_session, 'typeof window.__ae'))
        refused = self.driver.refusal(endpoint=self.endpoint)
        self.assertEqual(refused['code'], 'page-ambiguous')
        self.assertEqual(sorted(page['url'] for page in refused['pages']), sorted([self.site.url('/chosen.html'), self.site.url('/unrelated.html')]))
        self.assertEqual(self.relay.commands, [])      # nothing is attached to until a page is named
        connected = self.connect(page=self.site.url('/chosen.html'))
        self.assertEqual(connected['owns'], {'browser': False, 'profile': False})
        self.assertEqual([page['url'] for page in connected['pages']], [self.site.url('/chosen.html')])
        self.tab('First link'); self.tab('Your name')
        self.browser.send('Runtime.evaluate', {'expression': 'location.hash = "#moved"'}, self.session)
        self.driver.wait(lambda: self.driver.answer('pages')['pages'][0]['url'].endswith('#moved'), 'the navigation')
        self.driver.answer('drain'); self.driver.answer('close')
        self.assertEqual(self.attached_targets(), {self.target})
        self.assertNotIn('Target.setDiscoverTargets', [c['method'] for _, c in self.relay.commands])
        told = json.dumps(self.driver.events)
        for other in ('Secret heading', 'unrelated.html'): self.assertNotIn(other, told)
        [provenance] = self.driver.of('session')
        self.assertIn('the page was open before Foresay came: its load was not heard', provenance['limitations'])
        self.assertTrue(any('--force-renderer-accessibility' in limit for limit in provenance['limitations']))
        self.assertEqual(second.pages(), second_pages)
        self.assertEqual((listeners(second, second_session), second.value(second_session, 'typeof window.__ae')), second_held)
        [unrelated] = [target for target, url in self.browser.pages() if url.endswith('/unrelated.html')]
        other = self.browser.send('Target.attachToTarget', {'targetId': unrelated, 'flatten': True})['sessionId']
        self.assertEqual(self.browser.value(other, 'typeof window.__ae'), 'undefined')

    def test_a_stale_address_and_an_address_nobody_has_are_refused_and_the_browser_is_not_touched(self):
        before = self.contents()
        stale = self.driver.refusal(endpoint=f'ws://127.0.0.1:{self.relay.port}/devtools/browser/the-one-before', page=self.target)
        self.assertEqual(stale['code'], 'endpoint-failed'); self.assertIn('stale', stale['message'])
        self.relay.close()
        self.assertEqual(self.driver.refusal(endpoint=self.endpoint)['code'], 'endpoint-failed')
        self.assertEqual(self.relay.commands, [])
        self.assertEqual(self.contents(), before)

    def test_a_connection_that_is_cut_is_made_again_to_the_same_page_and_the_detach_still_leaves_it_as_it_was(self):
        before = self.contents()
        self.connect()
        self.browser.click_heading(self.session); self.tab('First link')
        self.relay.cut()
        self.driver.wait(lambda: len([e for e in self.driver.of('status') if e['status'] == 'page-ready']) == 2, 'the page to be listened on again')
        self.assertEqual([gap['reason'] for gap in self.driver.of('gap')], ['reconnected'])
        self.assertEqual(len(self.driver.answer('pages')['pages']), 1)
        self.browser.click_heading(self.session); self.tab('First link')
        self.assertEqual(self.driver.ended(), [])
        self.driver.answer('close')
        self.browser.value(self.session, 'document.activeElement.blur(); scrollTo(0, 0); 1')
        self.assertEqual(self.contents(), before)
        self.assertEqual(self.attached_targets(), {self.target})

    def test_a_page_that_closes_ends_the_session_with_that_reason(self):
        self.connect()
        self.browser.send('Target.closeTarget', {'targetId': self.target})
        self.driver.wait(lambda: self.driver.over == 1, 'the session to end')
        self.assertEqual(self.driver.ended(), ['page-closed'])
        self.assertEqual(self.driver.answer('pages')['pages'], [])
        self.assertIsNone(self.browser.process.poll())

    def test_another_browser_on_the_port_ends_the_session_and_is_not_read(self):
        self.connect()
        other, _, _ = self.started()
        pages = other.pages()
        self.relay.to = other.port
        self.browser.kill()
        after = self.relay.cut()
        self.driver.wait(lambda: self.driver.over == 1, 'the session to end')
        self.assertEqual(self.driver.ended(), ['browser-closed'])
        self.assertEqual([c for connection, c in self.relay.commands if connection > after], [])      # the handshake is refused: nothing is asked of it
        self.assertEqual(other.pages(), pages)

    def test_ten_connects_and_closes_leave_no_process_listener_or_name(self):
        before = self.contents()
        for round_ in range(10):
            self.connect()
            self.driver.answer('close')
            self.assertEqual(below(self.driver.process.pid), [], round_)
        self.assertEqual(self.contents(), before)
        self.assertIsNone(self.browser.process.poll())
        self.assertTrue(os.path.isdir(self.browser.folder))


if __name__ == '__main__':
    unittest.main()
