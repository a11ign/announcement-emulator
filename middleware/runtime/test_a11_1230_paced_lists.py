"""A11-1230: the walk of a live page's lists (`readListsAsNvda`) begins each kind at the page's age at which the page's plan says the box did (`starts`), so that a page that goes on by itself is listed as the box listed it.
A kind whose age has passed is begun at once, and the later ones still wait for theirs.

The runtime with real NVDA over a page that counts in its button and its link, asked for through the package's own `readListsAsNvda`. The tests skip where node, playwright, a Chromium or NVDA is missing."""
import json, pathlib, re, shutil, sys, tempfile, unittest, os
from unittest import mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_aria_hidden import HAVE, PYTHON
from test_a11_1110_typed import driven
from predictor import asked, clock

NODE = shutil.which('node')
# the page's age in ms at which each kind begins, in the order the kinds are walked; the call is made after 2.5 s, so the first two have passed.
# The later ones are halfway through a second: the page redraws its count every 100 ms, so at a whole second it may still show the one before
STARTS = {'heading': 1000, 'landmark': 1500, 'link': 5500, 'formField': 6500, 'list': 7500, 'frame': 8500, 'graphic': 9500}

DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {writeFileSync} = require('node:fs');
const {pathToFileURL} = require('node:url');
const net = require('node:net');
const [python, main, middleware, folder, starts] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });
// the page's age in whole seconds, shown by a link and by a picture from then on
const PAGE = '<h1>Count</h1><p><a href="#a" id="link">Link 0</a></p><p><img id="picture" alt="Picture 0" width="40" height="40" src="data:image/gif;base64,R0lGODlhAQABAAAAACw="></p>'
  + '<script>window.count = () => { const [load] = performance.getEntriesByType("navigation"); setInterval(() => { const n = Math.floor((performance.now() - load.loadEventStart) / 1000); link.textContent = "Link " + n; picture.alt = "Picture " + n; }, 100); }</script>';

(async () => {
  const {readListsAsNvda} = await import(pathToFileURL(middleware + '/../foresay-playwright/src/lists-as-nvda.ts').href);
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const {name, paced, navigate} of [{name: 'paced', paced: true}, {name: 'unpaced'}, {name: 'stopped', paced: true, navigate: 2000}]) {
    const url = `https://pages.test/?case=${name}`;
    const plans = `${folder}/${name}.json`;
    writeFileSync(plans, JSON.stringify({[url]: {caps: {heading: 9, landmark: 9, link: 9, formField: 9, list: 9, frame: 9, graphic: 9}, forward: {}, ...(paced && {starts: JSON.parse(starts)})}}));
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--scroll-as-nvda'], {stdio: ['pipe', 'pipe', 'inherit'], env: {...process.env, AE_SWEEP_PLANS: plans}});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext({viewport: {width: 1008, height: 729}});
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: PAGE}));
    await page.goto(url);
    await page.waitForTimeout(2500);      // the load has gone quiet
    await page.evaluate(() => window.count());
    process.env.ANNOUNCEMENT_EMULATOR_RUN = JSON.stringify({scrollAsNvda: true});
    const began = Date.now();
    const reading = readListsAsNvda(page);
    if (navigate) { await page.waitForTimeout(navigate); await page.goto(url + '&again'); }
    await reading;
    const seconds = (Date.now() - began) / 1000;
    const drained = new Promise((resolve) => { heard = (m) => { if (m.type === 'drained') resolve(); }; });
    runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
    await drained;
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    const asked = records.find((r) => r.kind === 'sweep' && r.trigger === 'asked');
    got[name] = {seconds, lists: asked?.planned?.lists ?? null, kindAges: asked?.planned?.kindAges ?? null,
      skipped: records.filter((r) => r.kind === 'sweep-skipped').map((r) => r.reason), errors: records.filter((r) => r.kind === 'error').map((r) => r.message)};
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class PacedLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(made.cleanup)
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), made.name, json.dumps(STARTS))
        print(json.dumps(cls.got, indent=1), file=sys.stderr)      # the words, for the pull request

    def counted(self, name, kind):
        """The number the page showed in the one line of the list of `kind`."""
        got = self.got[name]
        self.assertEqual((got['errors'], got['skipped']), ([], []), name)
        [line] = got['lists'][kind]
        word = 'Picture' if kind == 'graphics' else 'Link'
        return int(re.search(rf'{word} (\d+)', line)[1])

    def test_each_kind_holds_the_count_of_its_own_age(self):
        self.assertEqual(self.counted('paced', 'links'), 5)
        self.assertEqual(self.counted('paced', 'graphics'), 9)
        for kind, (asked, own) in self.got['paced']['kindAges'].items():
            self.assertEqual(asked, STARTS[kind], kind)
            self.assertGreaterEqual(own, asked - 10, kind)

    def test_a_kind_whose_age_has_passed_is_begun_at_once_and_counted_late(self):
        """Spaced from the first kind instead, which began late, the links would be read 4 s after it, past the page's sixth second."""
        asked, own = self.got['paced']['kindAges']['heading']
        self.assertGreater(own - asked, 1000)
        self.assertEqual(self.counted('paced', 'links'), 5)

    def test_without_starts_they_hold_another(self):
        self.assertLess(self.counted('unpaced', 'links'), 5)
        self.assertLess(self.counted('unpaced', 'graphics'), 9)
        self.assertIsNone(self.got['unpaced']['kindAges'])

    def test_a_walk_that_is_stopped_while_it_waits_ends_at_once(self):
        stopped = self.got['stopped']
        self.assertEqual((stopped['skipped'], stopped['lists']), (['the page navigated'], None))
        self.assertLess(stopped['seconds'], STARTS['graphic'] / 1000)


class Waiting(unittest.TestCase):
    """The page's clock moves while a walk waits for its time, and holds again once the time has come (page_clock.py `may_go_on`)."""
    def test_a_walk_that_waits_for_a_time_is_not_at_work_until_then(self):
        walk = asked.Asked(type('Page', (), {'uid': 1, 'url': 'http://x/', 'root_uid': 1})(), 'id', 0, 0)
        walk.requests = ['asked']
        predictor = asked.AskedLists(); predictor.pages = {1: type('Page', (), {'asked': walk})()}
        here = clock.time
        self.addCleanup(setattr, clock, 'time', here)
        clock.time = type('Held', (), {'time': staticmethod(lambda: 100.0)})
        walk.due = 103.0
        self.assertFalse(predictor.walk_is_at_work())
        walk.due = 100.0
        self.assertTrue(predictor.walk_is_at_work())


if __name__ == '__main__':
    unittest.main()


class NeverQuiet(unittest.TestCase):
    """A page that never rests is not waited for once it has the age at which the box began its first kind (18170)."""
    def queued_at(self, now):
        page = type('Page', (), {'uid': 1, 'url': 'http://x/', 'root_uid': 1, 'last': {}, 'state': {'trigger': 'load'}})()
        page.asked = asked.Asked(page, 'id', 30_000, 30.0, age=29_000)      # loaded at 1 s of its clock, and called at 30 s
        predictor = asked.AskedLists(); predictor.pages = {1: page}; predictor.calls = {}
        queued = []; predictor.queue_walk = queued.append; predictor.say_at_work = lambda walk, now: None
        with tempfile.TemporaryDirectory() as folder:
            plans = os.path.join(folder, 'plans.json')
            with open(plans, 'w', encoding='utf-8') as f: json.dump({'http://x/': {'caps': {}, 'starts': {'link': 35_000, 'heading': 30_400}}}, f)
            with mock.patch.dict(os.environ, {'AE_SWEEP_PLANS': plans}): predictor.start_walks(now, reading=False)
        return bool(queued)

    def test_it_is_waited_for_until_the_box_began(self):
        self.assertFalse(self.queued_at(31.3))
        self.assertTrue(self.queued_at(31.4))
