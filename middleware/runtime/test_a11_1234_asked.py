"""A11-1234: a stop's reading (page_script.py `sample`) ends where NVDA+Tab is asked of it when a paced run says when (`__aeAskReading`), and a page whose thread was held is not taken for a still one.

The page script alone in a real Chromium, and the words of the runtime with real NVDA over sample-suite/pages/a11-1234/count.html and the two timed cases of pages/a11-1142. The browser tests skip where node, playwright
(`pnpm --dir middleware install`), a Chromium or NVDA is missing."""
import json, pathlib, re, sys, tempfile, types, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
import page_script
from test_a11_1110_typed import HAVE, MIDDLEWARE, NODE, PYTHON, driven
from test_a11_1142_after_the_turn import DRIVE, PAGE as COMBOS, tree
from predictor.as_at_focus import as_first_still, told_from
from predictor.page_events import PageEvents

COUNT = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1234' / 'count.html'
LINKS = '<a href="#a" id="a">a</a><a href="#b" id="b">b</a>'
# a thread held from 20 ms after the focus, over a timer the page set for 50 ms at that focus
HELD = ('<button id="a" role="combobox" aria-expanded="false">a</button><script>const a = document.getElementById("a"); a.addEventListener("focus", () => {'
        'setTimeout(() => { const end = performance.now() + 250; while (performance.now() < end); }, 20); setTimeout(() => a.setAttribute("aria-expanded", "true"), 50); });</script>')
UNEVEN_FRAMES = 'const later = window.setTimeout.bind(window); let odd = 0; window.requestAnimationFrame = then => later(then, (odd += 1) % 2 ? 110 : 20);\n'
FAR_FRAMES = 'const later = window.setTimeout.bind(window); window.requestAnimationFrame = then => later(then, 200);\n'
SLOW_FRAMES = 'const later = window.setTimeout.bind(window); window.requestAnimationFrame = then => later(then, 150);\n'      # ahead of the listener
NO_FRAMES = 'window.requestAnimationFrame = () => 0;\n'

# The arguments: the script, the page, the ms after which the first stop is asked about ('' for none), and what follows at once: 'key', 'move' or nothing. It answers with the readings of the first stop.
ASK = r'''
const {chromium} = require('@playwright/test');
const [LISTENER, PAGE, ASK, THEN] = process.argv.slice(1);
(async () => {
  let browser;
  try { browser = await chromium.launch(); } catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage(), session = await page.context().newCDPSession(page), told = [];
  await session.send('Runtime.enable'); await session.send('Runtime.addBinding', {name: '__ae'}); await session.send('Page.enable');
  session.on('Runtime.bindingCalled', event => { if (event.name === '__ae') told.push(JSON.parse(event.payload)); });
  await session.send('Page.addScriptToEvaluateOnNewDocument', {source: LISTENER});
  await page.route('http://site.test/', route => route.fulfill({contentType: 'text/html', body: PAGE}));
  await page.goto('http://site.test/');
  await page.keyboard.press('Tab');
  if (ASK) await page.evaluate(ms => window.__aeAskReading(ms), Number(ASK));
  if (THEN === 'key') await page.keyboard.press('Shift+F2');
  if (THEN === 'move') await page.evaluate(() => new Promise(done => setTimeout(() => { document.getElementById('b').focus(); done(); }, 400)));
  await page.waitForTimeout(2500);
  await browser.close();
  const stop = told.find(n => n.e === 'focusin').stop;
  console.log(JSON.stringify({readings: told.filter(n => n.e === 'reading' && n.stop === stop)}));
})();
'''


@unittest.skipUnless(NODE, 'needs node')
class TheReading(unittest.TestCase):
    def reading(self, html=LINKS, ask='', then='', before=''):
        readings = driven(ASK, before + page_script.LISTENER, html, str(ask), then)['readings']
        self.assertEqual(len(readings), 1, readings)
        return readings[0]

    def test_it_ends_when_it_is_asked_about_and_not_once_still(self):
        reading = self.reading(ask=600)
        self.assertEqual(reading['ended'], 'asked')
        self.assertGreaterEqual(reading['waitedMs'], 550)

    def test_the_limit_does_not_end_one_that_is_asked_about_later(self):
        reading = self.reading(ask=1500)
        self.assertEqual(reading['ended'], 'asked')
        self.assertGreaterEqual(reading['waitedMs'], 1450)

    def test_a_window_that_paints_no_frames_has_it_when_asked(self):
        self.assertEqual(self.reading(ask=600, before=NO_FRAMES)['ended'], 'asked')

    def test_the_next_key_still_ends_it_first(self):
        self.assertEqual(self.reading(ask=1500, then='key')['ended'], 'next-key')

    def test_one_that_was_still_before_the_question_says_since_when(self):
        reading = self.reading(ask=600)
        self.assertGreater(reading['stillFor'], 0)
        self.assertNotIn('stillFor', self.reading())

    def test_a_focus_that_leaves_a_still_page_first_has_what_it_showed(self):
        self.assertEqual(self.reading(ask=1500, then='move')['ended'], 'still')

    def test_a_held_thread_is_not_a_still_page(self):
        self.assertIs(self.reading(HELD)['control']['expanded'], True)

    def test_frames_always_far_apart_start_the_wait_again_once(self):
        self.assertLess(self.reading(before=FAR_FRAMES)['waitedMs'], 700)      # 400 ms, and 800 where each such frame started it again

    def test_frames_far_apart_do_not_hold_every_reading_to_the_limit(self):
        for frames in (SLOW_FRAMES, UNEVEN_FRAMES): self.assertEqual(self.reading(before=frames)['ended'], 'still', frames)


class TheTreeOfTheAnnouncement(unittest.TestCase):
    """as_at_focus.py `as_first_still`, over trees: which one the focus announcement is told from."""
    TREES = [tree(900), tree(1010), tree(1500)]      # each read in 50 ms: one from before the focus at 1000, one of it, one of a later moment

    def told_from(self, still_at=None):
        node = self.TREES[-1]['nodes'][1]
        reading = {} if still_at is None else {'t': 2000, 'stillFor': 2000 - still_at}
        snap, was = as_first_still(self.TREES, self.TREES[-1], node, {'t': 1000, 'reading': reading})
        self.assertEqual(was['uid'], node['uid'])
        return snap['t']

    def test_the_tree_in_force_when_the_page_was_first_still(self): self.assertEqual(self.told_from(1100), 1010)
    def test_the_first_tree_of_the_focus_where_none_had_been_read_by_then(self): self.assertEqual(self.told_from(1020), 1010)
    def test_the_newest_tree_where_the_page_was_not_still_before_the_question(self): self.assertEqual(self.told_from(), 1500)

    def test_nvda_tab_is_told_from_the_newest_tree_where_the_announcement_is_not(self):
        newest = self.TREES[-1]
        told, asked = told_from(self.TREES, newest, newest['nodes'][1], {'t': 1000, 'reading': {'t': 2000, 'stillFor': 900}}, None)
        self.assertEqual((told[0]['t'], asked[0]['t']), (1010, 1500))

    def test_so_is_it_where_the_set_did_not_grow_by_the_question(self):
        newest = self.TREES[-1]
        told, asked = told_from(self.TREES, newest, newest['nodes'][1], {'t': 1000, 'ofKind': 1, 'reading': {'t': 2000, 'stillFor': 900, 'ofKind': 0}}, None)
        self.assertEqual((told[0]['t'], asked[0]['t']), (1010, 1500))

    def test_both_are_one_where_the_page_was_not_still_first(self):
        newest = self.TREES[-1]
        self.assertIsNone(told_from(self.TREES, newest, newest['nodes'][1], {'t': 1000}, None)[1])


class TheTreesOfAHeldMove(unittest.TestCase):
    """page_events.py `drop_trees`: a page that keeps changing while its move waits for a reading that is due later."""
    def kept(self, **move):
        page = types.SimpleNamespace(trees=[tree(1000 + 50 * n) for n in range(40)])
        events = types.SimpleNamespace(events=[{'e': 'focusin', 't': 1200, **move}], page_of=lambda event: page)
        PageEvents.drop_trees(events, page, 3000)
        return [snap['t'] for snap in page.trees]

    def test_the_trees_of_its_focus_are_kept(self): self.assertEqual(self.kept(readingDue=3500)[:6], [1150, 1200, 1250, 1300, 1350, 1400])
    def test_a_move_with_no_reading_due_keeps_the_newest_alone(self): self.assertEqual(self.kept()[0], 1000 + 50 * 24)


# The runtime over count.html: Tab to the count, asked about in `ask` ms where one is given, and the next Tab once the count has changed and the reading has ended.
SPOKEN = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, file, asks] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });
(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = [];
  for (const ask of JSON.parse(asks)) {
    const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
    const records = [];
    let heard = () => {};
    createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
    const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
    const drain = async (id) => { const drained = until((m) => m.type === 'drained' && m.id === id); runtime.stdin.write(JSON.stringify({cmd: 'drain', id}) + '\n'); await drained; };
    await until((m) => m.type === 'ready');
    const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
    const context = await browser.newContext();
    const page = await context.newPage();
    await attached;
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
    const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
    await page.goto('https://pages.test/');
    await loaded;
    await drain(0);
    await page.keyboard.press('Tab');
    await page.waitForFunction(() => !window.__aeReading());
    await page.keyboard.press('Tab');
    if (ask) await page.evaluate((ms) => window.__aeAskReading(ms), ask);
    await page.waitForFunction(() => document.getElementById('count').textContent === '1' && !window.__aeReading());
    const onward = until((m) => m.type === 'record' && m.rec.kind === 'speech' && m.rec.cause === 'focus' && m.rec.text.includes('Onward'));
    await page.keyboard.press('Tab');
    await onward;
    await drain(1);
    runtime.stdin.end('{"cmd": "quit"}\n');
    await context.close();
    got.push(records.filter((r) => r.kind === 'speech' && r.cause === 'focus' && r.text.includes('Inbox')).map((r) => [r.text, r.repeatFocus]));
  }
  await browser.close();
  console.log(JSON.stringify({got}));
})();
"""


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    def test_nvda_tab_says_the_count_of_when_it_was_asked(self):
        still, asked = driven(SPOKEN, str(PYTHON), str(RUNTIME / 'main.py'), str(COUNT), json.dumps([0, 900]))['got']
        self.assertIn('Inbox 0 new', still[-1][1], still)
        self.assertIn('Inbox 1 new', asked[-1][1], asked)
        self.assertIn('Inbox, 0, new', asked[-1][0], 'the announcement of the focus is the count it had then')

    def test_one_asked_past_the_time_the_runtime_holds_a_move_for_keeps_its_reading(self):
        late = driven(SPOKEN, str(PYTHON), str(RUNTIME / 'main.py'), str(COUNT), json.dumps([2500]))['got'][0]
        self.assertIn('Inbox 1 new', late[-1][1], late)
        self.assertIn('Inbox, 0, new', late[-1][0], late)

    def test_text_that_is_the_elements_own_children_is_said_as_of_the_question(self):
        """The focused node is the same in both trees: only what is under it changed."""
        with tempfile.TemporaryDirectory() as folder:
            page = pathlib.Path(folder) / 'block.html'
            page.write_text(re.sub(r'<a href="#inbox" id="inbox">(.*)</a>', r'<div tabindex="0" id="inbox">\1</div>', COUNT.read_text(encoding='utf-8')), encoding='utf-8')
            asked = driven(SPOKEN, str(PYTHON), str(RUNTIME / 'main.py'), str(page), json.dumps([900]))['got'][0]
        self.assertIn('1', asked[-1][1], asked)
        self.assertNotIn('1', asked[-1][0], asked)


# DRIVE of test_a11_1142 as a team's own page is: with nothing that tells the reading of the page's timers
NOTED = "window[Symbol.for('a11yFocusTimers')] = "
USERS_DRIVE = '\n'.join(line for line in DRIVE.split('\n') if NOTED not in line)


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class AHeldThreadWithNoTimerNotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert USERS_DRIVE != DRIVE
        cls.got = driven(USERS_DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(COMBOS), '3', json.dumps(['timer', 'shuts-itself']), '50', '250')

    def check(self, name, state):
        for load in self.got[name]:
            self.assertEqual(load['errors'], [], name)
            self.assertIn(f', {state},', load['focus'][0][1], (name, load['focus']))

    def test_what_a_timer_opened_is_told(self): self.check('timer', 'expanded')
    def test_what_shut_itself_is_told_shut(self): self.check('shuts-itself', 'collapsed')


if __name__ == '__main__': unittest.main()
