"""A11-1142: a tree stands against the page's note only where it was begun after it and shows the control while it still had its turn (predictor/control_note.py `shows_the_turn`), the turn ending at the first key or
focus move the page tells after the stop's `focusin` (predictor/keys.py `turn_ended`).

Pure tests on small trees; `move_focus` with both notes; and the words of the runtime with real NVDA over the generated page sample-suite/pages/a11-1142, where the next Tab is pressed as soon as the combo box
has gone through its case's states, before a tree can have been read (no fixed wait decides what is read), against what the fleet's NVDA said of the same page (fixtures/a11-1142/nvda.json). The browser tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME`
names another Chromium to run and `AE_TURN_LOADS` how often each case is loaded (3 by default).
NVDA+Tab taking the focus note is caught by `ThroughThePredictor` every time; the browser's `shuts-itself` catches it on a quiet host only, as under load the focus note can come after the page has shut its list."""
import json, os, pathlib, sys, types, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_a11_1110_typed import HAVE, MIDDLEWARE, NODE, PYTHON, driven
from predictor import control_note
from predictor import page as predictor_page
from predictor.keys import turn_ended
from predictor.predictor import Predictor
from predictor.trees import index_children, node_of

PAGE = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1142' / 'expanded.html'
NVDA = RUNTIME / 'fixtures' / 'a11-1142' / 'nvda.json'
FIELD, OTHER, NOTED_AT, KEY_AT = 7, 8, 1000, 1100
CASES = ('leaves', 'timer', 'tab-key', 'stays', 'never', 'shuts-itself')


def tree(began, focus=1, ms=50, **control):
    """A document with the control (ix 1), an option it holds (ix 2) and a link beside it (ix 3). `focus`: the ix that has the focus, -1 for none."""
    nodes = [{'ix': 0, 'uid': 1, 'role': 'rootWebArea', 'state': {}, 'childrenIx': [1, 3]},
             {'ix': 1, 'uid': 2, 'backendId': FIELD, 'role': 'comboBoxGrouping', 'name': 'Search', 'state': {'collapsed': True}, 'childrenIx': [2], **control},
             {'ix': 2, 'uid': 3, 'role': 'listBoxOption', 'state': {}},
             {'ix': 3, 'uid': 4, 'backendId': OTHER, 'role': 'link', 'state': {}}]
    return index_children({'t': began, 'ms': ms, 'nodes': nodes, 'focusIx': focus})


def note(t=NOTED_AT, **control): return {'t': t, 'control': control}


def stands(snap, turn_end=None, typed_at=None, **noted):
    """Whether the tree is told as it was read, with a note that says `noted`."""
    return control_note.as_noted(snap, snap['nodes'][1], note(**noted), FIELD, typed_at, turn_end=turn_end)[0] is snap


class TheRule(unittest.TestCase):
    def says(self, snap, turn_end=None, typed_at=None):
        """The state each way: the tree's is the opposite of the note's, so that what is said shows which told it."""
        for held, noted, state in (('collapsed', True, 'expanded'), ('expanded', False, 'collapsed')):
            snap['nodes'][1]['state'] = {held: True}
            told = control_note.as_noted(snap, snap['nodes'][1], note(expanded=noted), FIELD, typed_at, turn_end=turn_end)[1]
            yield list(told['state']) == [state]

    def noted(self, snap, **how): self.assertEqual(list(self.says(snap, **how)), [True, True])
    def read(self, snap, **how): self.assertEqual(list(self.says(snap, **how)), [False, False])

    def test_a_tree_begun_once_the_turn_had_ended_takes_the_note(self):
        for began in (KEY_AT, KEY_AT + 200): self.noted(tree(began), turn_end=KEY_AT)

    def test_one_begun_in_the_turn_with_the_focus_on_the_control_stands(self):
        self.read(tree(KEY_AT - 1), turn_end=KEY_AT)
        self.read(tree(KEY_AT + 200))      # no key and no move yet

    def test_one_whose_read_ran_over_the_move_takes_the_note(self):
        for focus in (3, 0): self.noted(tree(KEY_AT - 1, focus=focus), turn_end=KEY_AT)
        self.noted(tree(KEY_AT - 1, focus=3))      # the move is not yet heard

    def test_what_the_control_holds_is_the_control(self):
        self.read(tree(KEY_AT - 1, focus=2), turn_end=KEY_AT)

    def test_one_with_no_focused_node_is_judged_by_its_time(self):
        self.read(tree(KEY_AT - 1, focus=-1), turn_end=KEY_AT)
        self.noted(tree(KEY_AT, focus=-1), turn_end=KEY_AT)

    def test_one_read_over_the_typing_takes_the_note(self):
        self.noted(tree(NOTED_AT + 1), typed_at=NOTED_AT + 20)
        self.read(tree(NOTED_AT + 1), typed_at=NOTED_AT + 80)

    def test_one_begun_before_the_note_takes_it_as_before(self):
        self.noted(tree(NOTED_AT), turn_end=KEY_AT)

    def test_every_property_of_the_note_and_not_a_state_alone(self):
        for held, noted, key, value in (({'checked': 'false', 'role': 'checkBox'}, {'checked': True}, 'checked', 'true'),
                                        ({'value': '80', 'role': 'slider'}, {'range': '20'}, 'value', '20'),
                                        ({'name': 'Play'}, {'names': {'text': 'Pause'}}, 'name', 'Pause')):
            snap = tree(KEY_AT, **held)
            told = control_note.as_noted(snap, snap['nodes'][1], note(**noted), FIELD, None, other={'control': {'names': {'text': 'Play'}}}, turn_end=KEY_AT)[1]
            self.assertEqual(told[key], value)
            self.assertTrue(stands(tree(KEY_AT - 1, **held), turn_end=KEY_AT, **noted), key)


def event(t=NOTED_AT, page=3, **more): return {'e': 'focusin', 'page': page, 't': t, **more}
def key(t, name='Tab', page=3): return {'e': 'keydown', 'page': page, 't': t, 'key': name}


class TheEndOfTheTurn(unittest.TestCase):
    def ended(self, *heard): return turn_ended(heard, event())

    def test_the_first_key_or_focus_move_after_the_focus(self):
        self.assertEqual(self.ended(key(1200), key(KEY_AT)), KEY_AT)
        self.assertEqual(self.ended(event(KEY_AT), key(1200)), KEY_AT)

    def test_a_key_that_leaves_the_focus_ends_it_too(self):
        for name in ('Enter', ' ', 'ArrowDown', 'Escape', 'a'): self.assertEqual(self.ended(key(KEY_AT, name)), KEY_AT, name)

    def test_a_modifier_alone_is_no_key(self):
        for name in ('Shift', 'Control', 'Alt', 'Meta'): self.assertIsNone(self.ended(key(KEY_AT, name)), name)

    def test_nothing_up_to_the_focus_ends_it(self):
        self.assertIsNone(self.ended(key(NOTED_AT - 20), event(NOTED_AT - 500), event(), key(NOTED_AT)))

    def test_what_is_neither_a_key_nor_a_focus_move_does_not(self):
        self.assertIsNone(self.ended({'e': 'live', 'page': 3, 't': KEY_AT}))

    def test_another_page_s_keys_and_moves_do_not(self):
        self.assertIsNone(self.ended(key(KEY_AT, page=4), event(KEY_AT, page=4)))


class ThroughThePredictor(unittest.TestCase):
    """`move_focus` itself: what the focus announcement and NVDA+Tab read of a tree begun after the next Tab."""
    def moved(self, heard, report_focus=True, held='collapsed'):
        late = tree(KEY_AT + 100, state={held: True})      # the focus still on the control: only the time of the key tells the tree from the turn
        page = predictor_page.Page(3); page.trees = [late]; page.last = late; page.focus_uid = None
        move = event(backendNodeId=FIELD, control={'expanded': False})
        move['reading'] = note(t=NOTED_AT + 50, expanded=True)
        p = Predictor.__new__(Predictor)
        p.typed = {}; p.moves_heard = heard; p.report_focus = report_focus; p.stats = {'drawnUnread': 0}
        read, said = [], []
        state = lambda: next(s for s in ('expanded', 'collapsed') if node_of(read[-1], 2)['state'].get(s))
        def speak(cause, t, page, node, action, report=False, before_repeat=None, **more):
            said.append(state())
            if report and report_focus:
                if before_repeat: before_repeat()
                said.append(state())
        p.document_for = lambda page, snap: None
        p.read_from = read.append
        p.speak = speak
        p.muted = lambda action: action()
        p.doc = types.SimpleNamespace(refresh_in_place=lambda: None)
        p.move_focus(page, late, late['nodes'][1], NOTED_AT, event=move)
        return said

    def test_the_announcement_takes_the_note_of_the_focus_and_nvda_s_tab_the_reading_s(self):
        for held in ('collapsed', 'expanded'):      # whichever the tree says, so that each of the two shows it was not the tree that told it
            self.assertEqual(self.moved([key(KEY_AT)], held=held), ['collapsed', 'expanded'], held)

    def test_a_user_s_run_reads_the_note_of_the_focus(self):
        late = [event(), key(KEY_AT)]
        self.assertEqual(self.moved(late, report_focus=False), ['collapsed'])


DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, file, loads, cases, delay, hold] = process.argv.slice(1);
// the page as it stands, or with what it does 50 ms after the focus put off to `delay`
const served = () => {
  const parts = readFileSync(file, 'utf8').split('), 50)');
  if (parts.length !== 3) throw new Error(`the page has ${parts.length - 1} timers of 50 ms, and two are expected`);
  return parts.join(`), ${delay})`);
};
const LIMIT = 60000;      // the last guard on a signal, past the runtime's own for a drain (DRAIN_LIMIT, 25 s): reaching it fails the run
const within = (signal, what) => { let timer; const late = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error(`no ${what} within ${LIMIT} ms`)), LIMIT); }); return Promise.race([signal, late]).finally(() => clearTimeout(timer)); };
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });

const STATES = {leaves: [true], timer: [true], 'tab-key': [true], stays: [true], never: [], 'shuts-itself': [true, false]};      // what each case's page does to `aria-expanded` at the focus

(async () => {
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const name of JSON.parse(cases)) {
    got[name] = [];
    for (let load = 0; load < Number(loads); load += 1) {
      // a runtime and a page of its own for each load, so that none depends on the one before
      const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
      const records = [];
      let heard = () => {};
      createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
      const until = (what, wanted) => within(new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; }), `${what} (${name}, load ${load})`);
      const drain = async (id) => { const drained = until(`drained ${id}`, (m) => m.type === 'drained' && m.id === id); runtime.stdin.write(JSON.stringify({cmd: 'drain', id}) + '\n'); await drained; };
      await until('ready', (m) => m.type === 'ready');
      const attached = until('devtools start record', (m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
      const context = await browser.newContext();
      const page = await context.newPage();
      await attached;
      await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: served()}));
      const loaded = until('speech of the load', (m) => m.type === 'record' && m.rec.kind === 'speech');
      await page.goto(`https://pages.test/?case=${name}`);
      await loaded;
      await drain(0);      // the runtime has nothing of the load left to read
      // `window.caseDone` is kept once the combo box has had the focus and gone through its case's states. Until then the runtime's reading is told that a timer is pending (page_script.py `timerNotes`), or a held
      // thread has it taken before the page has acted. It is then taken at the latest by its limit timer (LIMIT_MS, 1000 ms), which is due after the page's and so runs after it. The note at the focus is not held:
      // it is taken as in a user's run, and shuts-itself is told from it. The two are told apart by how far from the focus they ask: BOUND_MS (50 ms) and LIMIT_MS.
      // Nothing is written into the document, which the runtime would read again for.
      await page.evaluate(({states, hold}) => {
        const box = document.querySelector('[role="combobox"]'), seen = [];
        let focused = false, done = false, focusedAt = 0;
        window[Symbol.for('a11yFocusTimers')] = {unnoted: setTimeout.bind(window), ask: (deadline) => ({pending: !done && deadline - focusedAt > 500, ranAt: -Infinity})};
        window.caseDone = new Promise((resolve) => {
          const check = () => { if (focused && String(seen) === String(states)) { done = true; resolve(); } };
          new MutationObserver(() => { seen.push(box.getAttribute('aria-expanded') === 'true'); check(); }).observe(box, {attributeFilter: ['aria-expanded']});
          box.addEventListener('focus', () => { focused = true; focusedAt = performance.now(); check(); });
          if (hold) box.addEventListener('focus', () => setTimeout(() => { const end = performance.now() + hold; while (performance.now() < end); }, 20));      // the page's thread held, as a busy computer does
        });
      }, {states: STATES[name], hold: Number(hold)});
      await page.keyboard.press('Tab');
      await within(page.evaluate(() => window.caseDone), `states ${JSON.stringify(STATES[name])} of the combo box (${name}, load ${load})`);
      // at once: the key has to come before a tree can have been read
      const onward = until('focus speech of the link Onward', (m) => m.type === 'record' && m.rec.kind === 'speech' && m.rec.cause === 'focus' && m.rec.text.includes('Onward'));
      await page.keyboard.press('Tab');
      await onward;
      await drain(1);
      runtime.stdin.end('{"cmd": "quit"}\n');
      await context.close();
      got[name].push({focus: records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => [r.text, r.repeatFocus]), errors: records.filter((r) => r.kind === 'error').map((r) => r.message)});
    }
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


LOAD = r"""
const {chromium} = require('@playwright/test');
const {readFileSync} = require('node:fs');
const [file, names] = process.argv.slice(1);
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = [];      // a list: `__proto__` as a key of an object would not be a key
  for (const name of JSON.parse(names)) {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
    await page.goto(`https://pages.test/?case=${name}`);
    got.push({name, errors, lines: await page.locator('aside p').count()});
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class ThePageItself(unittest.TestCase):
    def test_a_name_that_is_no_case_arms_nothing_and_the_page_is_whole(self):
        names = ['__proto__', 'toString', 'none']
        self.assertEqual(driven(LOAD, str(PAGE), json.dumps(names)), [{'name': name, 'errors': [], 'lines': 1500} for name in names])


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class OpenWhileFocused(unittest.TestCase):
    """The words of the Tab stop on the combo box of each case are the fleet's."""
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), os.environ.get('AE_TURN_LOADS', '3'), json.dumps(CASES), '50', '0')
        cls.fleet = json.loads(NVDA.read_text(encoding='utf-8'))['said']

    def check(self, name):
        for load in self.got[name]:
            self.assertEqual(load['errors'], [], name)
            self.assertEqual(load['focus'][0][1], self.fleet[name], (name, load['focus']))

    def test_leaves(self): self.check('leaves')
    def test_timer(self): self.check('timer')
    def test_tab_key(self): self.check('tab-key')
    def test_stays(self): self.check('stays')
    def test_never(self): self.check('never')
    def test_shuts_itself(self): self.check('shuts-itself')


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class APageThatActsLater(unittest.TestCase):
    """The next Tab and the reading wait for what the page does, however late it does it: the two cases with a timer, their 50 ms put off to 400. The words are of the page's own states: the fleet was not asked about this delay."""
    HOLD = '0'

    @classmethod
    def setUpClass(cls): cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), '1', json.dumps(['timer', 'shuts-itself']), '400', cls.HOLD)

    def said(self, name):
        load = self.got[name][0]
        self.assertEqual(load['errors'], [], name)
        return load['focus'][0][1]

    def test_timer(self): self.assertIn(', expanded,', self.said('timer'))
    def test_shuts_itself(self): self.assertIn(', collapsed,', self.said('shuts-itself'))


class APageHeldPastTheReadingsLimit(APageThatActsLater):
    """The page's thread is held from 20 ms after the focus until after the reading's limit of 1000 ms: the reading still comes after what the page does."""
    HOLD = '1000'


if __name__ == '__main__': unittest.main()
