"""A11-1127: the lists of a page read from the live page, scrolled as NVDA's quick-navigation jumps scroll it (rules.md `sweep-scroll`; the option `scrollAsNvda`).

NVDA says a target, then scrolls it into view (browseMode.py `_quickNavScript`: `item.report()`, `item.moveTo()`; `:1973`), and looks for the next in what the page has become. Here: the lists of the runtime with real
NVDA over the generated pages of sample-suite/pages/a11-1127, asked for through the package's own `readListsAsNvda` (src/lists-as-nvda.ts). The expected lists are written from that order, not from a run.
The tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run."""
import json, pathlib, shutil, subprocess, sys, tempfile, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven

NODE = shutil.which('node')
PAGES = ('strip', 'added', 'removed', 'seen', 'still', 'frame')
# what the fleet's NVDA 2026.3.2 listed on the first four, both passes alike (job fj-20261229T180140Z-170361, Edge 156, two boxes)
BOXES = json.loads((RUNTIME / 'fixtures' / 'a11-1127' / 'nvda.json').read_text(encoding='utf-8'))

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, middleware, cases, recording] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

(async () => {
  const {readListsAsNvda} = await import(pathToFileURL(middleware + '/../foresay-playwright/src/lists-as-nvda.ts').href);
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const {name, page: file, on, start, strip, navigate, clock, early, leave} of JSON.parse(cases)) {
    // a runtime and a page of its own for each case, so that none depends on the one before
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), ...(on ? ['--scroll-as-nvda'] : [])], {stdio: ['pipe', 'pipe', 'inherit'], env: {...process.env, ...(name === 'strip-at-its-end' ? {AE_RECORD: recording} : {})}});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext({viewport: {width: 1008, height: 729}, reducedMotion: 'reduce'});
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(`${middleware}/sample-suite/pages/a11-1127/${file}.html`, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    if (clock) await page.clock.install({time: 0});
    await page.goto(`https://pages.test/?case=${name}`);
    if (!early) {
      await loaded;
      await page.waitForTimeout(2500);      // the load has gone quiet and is swept
    }
    await page.evaluate(([y, x]) => { window.scrollTo(0, y); if (x) document.getElementById('strip').scrollLeft = x; window.scrolls = 0; addEventListener('scroll', () => { window.scrolls += 1; }, true); }, [start || 0, strip || 0]);
    await page.waitForTimeout(500);
    if (clock) await page.clock.pauseAt(3600000);      // the page's timers no longer run
    const before = await page.evaluate(() => { window.scrolls = 0; return {y: scrollY, strip: document.getElementById('strip')?.scrollLeft ?? null}; });
    process.env.ANNOUNCEMENT_EMULATOR_RUN = JSON.stringify({scrollAsNvda: true});      // what the reporter publishes to a worker; off is the runtime's refusal
    const began = Date.now();
    const reading = leave ? readListsAsNvda(page, {leaveScrolled: true}) : readListsAsNvda(page);
    if (navigate) { await page.waitForTimeout(navigate); await page.goto(`https://pages.test/?case=${name}&again`); await page.waitForTimeout(1500); }
    await reading;
    const after = await page.evaluate(() => ({y: scrollY, strip: document.getElementById('strip')?.scrollLeft ?? null, scrolls: window.scrolls ?? null, framed: frames[0]?.scrollY ?? null}));
    const drained = new Promise((resolve) => { heard = (m) => { if (m.type === 'drained') resolve(m.stats); }; });
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    const stats = await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    const sweep = (trigger) => records.filter((r) => r.kind === 'sweep' && r.trigger === trigger).map((r) => ({lists: r.lists, scrolls: r.scrolls, treeReads: r.treeReads}))[0] ?? null;
    got[name] = {load: sweep('load'), asked: sweep('asked'), skipped: records.filter((r) => r.kind === 'sweep-skipped').map((r) => [r.trigger, r.reason]),
      errors: records.filter((r) => r.kind === 'error').map((r) => r.message), before, after, seconds: (Date.now() - began) / 1000, askedElsewhere: stats.askedElsewhere ?? 0};
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


def cases():
    return [{'name': name, 'page': name, 'on': True} for name in PAGES] + [
        {'name': 'off', 'page': 'seen', 'on': False, 'start': 300},
        {'name': 'from-the-middle', 'page': 'removed', 'on': True, 'start': 300},
        {'name': 'strip-at-its-end', 'page': 'strip', 'on': True, 'strip': 9999},
        {'name': 'left-scrolled', 'page': 'strip', 'on': True, 'leave': True},
        {'name': 'left-from-the-middle', 'page': 'removed', 'on': True, 'start': 300, 'leave': True},
        {'name': 'left-scrolled-frame', 'page': 'frame', 'on': True, 'leave': True},
        {'name': 'navigation', 'page': 'still', 'on': True, 'navigate': 150},
        {'name': 'held-clock', 'page': 'removed', 'on': True, 'clock': True, 'start': 300},
        {'name': 'at-once', 'page': 'still', 'on': True, 'early': True},
    ]


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class ListsAsScrolled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(made.cleanup)
        cls.recording = str(pathlib.Path(made.name) / 'recording.jsonl')
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), json.dumps(cases()), cls.recording)
        print(json.dumps(cls.got, indent=1), file=sys.stderr)      # the words, for the pull request

    def lists(self, name, which='asked'):
        got = self.got[name]
        self.assertEqual(got['errors'], [], name)
        self.assertIsNotNone(got[which], f'{name}: {got["skipped"]}')
        return got[which]['lists']

    def fields(self, name, which='asked'): return self.lists(name, which)['formFields']

    def test_the_lists_are_the_ones_the_fleets_nvda_gave(self):
        self.assertEqual(sorted(BOXES), ['added', 'removed', 'seen', 'strip'])
        for name, said in BOXES.items():
            lists = self.lists(name)
            self.assertEqual({kind: lists[kind] for kind in said}, said, name)

    def test_a_strip_that_disables_its_end_buttons_lists_both_ends_unavailable(self):
        """The walk back ends at the strip's start, having said the arrow before it `unavailable` there. It skipped the arrow after the strip, under the caret, and hears it last: after Control+End, one step back, onto the
        strip's last button, which scrolls the strip to its end, and one forward (q3/sweep.py `walk_sweep`, `tail`)."""
        loaded, fields = self.fields('strip', 'load'), self.fields('strip')
        self.assertIn('Previous slide, button, unavailable', fields)
        self.assertNotIn('Next slide, button, unavailable', loaded)
        self.assertIn('Next slide, button, unavailable', fields)

    def test_a_control_a_scroll_adds_is_listed_once_the_walk_has_scrolled_that_far(self):
        self.assertNotIn('Back to top, button', self.fields('added', 'load'))
        self.assertIn('Back to top, button', self.fields('added'))

    def test_a_control_a_scroll_removes_is_not_listed_and_the_walk_goes_on_from_where_it_was(self):
        self.assertIn('Close offer, button', self.fields('removed', 'load'))
        self.assertEqual(sorted(self.fields('removed')), ['Search, button', 'Subscribe, button'])

    def test_a_target_is_said_as_it_was_before_the_scroll_to_it(self):
        self.assertIn('Load more, button', self.fields('seen'))
        self.assertNotIn('Loaded, button', self.fields('seen'))

    def test_a_page_whose_targets_are_all_in_view_gives_the_lists_of_its_tree_and_reads_none(self):
        self.assertEqual(self.lists('still'), self.lists('still', 'load'))
        self.assertGreater(self.got['still']['asked']['scrolls'], 0)
        self.assertEqual(self.got['still']['asked']['treeReads'], 0)

    def test_a_target_in_a_frame_is_scrolled_to_in_its_frame(self):
        self.assertEqual(self.lists('frame', 'load')['frames'], ['Form, frame, Send, button'])
        self.assertEqual(self.lists('frame')['frames'], ['Form, frame, Sent, button'])

    def test_with_the_option_off_nothing_is_scrolled_and_nothing_is_added(self):
        got = self.got['off']
        self.assertEqual((got['asked'], got['skipped'], got['after']['y'], got['after']['scrolls']), (None, [], 300, 0))

    def test_the_window_and_a_scrolled_strip_are_put_back_where_they_stood(self):
        for name, key in (('from-the-middle', 'y'), ('strip-at-its-end', 'strip')):
            self.lists(name)
            self.assertGreater(self.got[name]['after']['scrolls'], 0, name)
            self.assertGreater(self.got[name]['before'][key], 0, name)
            self.assertEqual(self.got[name]['after'][key], self.got[name]['before'][key], name)

    def test_a_strip_is_left_where_the_reading_left_it_when_asked_for_and_the_window_is_put_back(self):
        """A11-1149: NVDA puts no strip back, so its user's next Tab finds the arrow that the page shows, or enables, once its strip has moved."""
        self.assertEqual(self.lists('left-scrolled'), self.lists('strip'))
        self.assertEqual(self.got['left-scrolled']['before']['strip'], 0)
        self.assertGreater(self.got['left-scrolled']['after']['strip'], 0)
        window = self.got['left-from-the-middle']
        self.assertGreater(window['after']['scrolls'], 0)
        self.assertEqual((window['before']['y'], window['after']['y']), (300, 300))

    def test_a_frame_is_left_where_the_reading_left_it_when_asked_for(self):
        self.assertEqual(self.got['frame']['after']['framed'], 0)
        self.assertGreater(self.got['left-scrolled-frame']['after']['framed'], 0)

    def test_a_navigation_during_the_walk_is_recorded_and_the_test_goes_on(self):
        [(trigger, reason)] = self.got['navigation']['skipped']
        self.assertEqual(trigger, 'asked')
        self.assertIn(reason, ('the page navigated', 'the page was closed'))      # whichever the runtime is told first: the new document's tree, or the old one's end
        self.assertIsNone(self.got['navigation']['asked'])


    def test_a_test_that_holds_the_pages_clock_is_not_held_by_the_call(self):
        self.assertEqual(sorted(self.fields('held-clock')), ['Search, button', 'Subscribe, button'])
        self.assertEqual(self.got['held-clock']['after']['y'], self.got['held-clock']['before']['y'])

    def test_a_call_made_as_soon_as_the_page_has_loaded_is_read(self):
        self.assertEqual(self.lists('at-once'), self.lists('still'))

    def test_the_lists_without_the_option_are_the_same_with_it_on(self):
        self.assertEqual(self.lists('seen', 'load'), self.got['off']['load']['lists'])

    def test_a_recording_replays_the_walk_from_the_scrolls_it_recorded(self):
        """No browser: replay.py answers the walk from the rows, in order, and asks for no other node."""
        out = self.recording + '.records'
        done = subprocess.run([str(PYTHON), '-I', str(RUNTIME / 'replay.py'), self.recording, '--out', out], capture_output=True, text=True, timeout=600)
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(out, encoding='utf-8') as f: records = json.load(f)['records']
        asked = [r for r in records if r.get('kind') == 'sweep' and r.get('trigger') == 'asked']
        self.assertEqual([(r['lists'], r['scrolls']) for r in asked], [(self.lists('strip-at-its-end'), self.got['strip-at-its-end']['asked']['scrolls'])])
        self.assertNotIn('askedElsewhere', done.stdout + done.stderr)


if __name__ == '__main__':
    unittest.main()
