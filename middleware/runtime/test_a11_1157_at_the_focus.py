"""A11-1157: the focus announcement takes the control's note at NVDA's moment (`at-focus`, page_script.py `LISTENER`), taken once the work the focus began has run, and not the `focusin`'s own, which comes before the
page's handlers have all run (rules.md `stop-states`).

Pure tests of what the runtime does with the message; the page script's own message in a real Chromium; and the words of the runtime with real NVDA over the generated page sample-suite/pages/a11-1157, against what the
fleet's NVDA said of it (fixtures/a11-1184/opened-nvda.json). The browser tests skip where node, playwright (`pnpm --dir middleware install`), a Chromium or NVDA is missing; `AE_CHROME` names another Chromium to run and
`AE_FOCUS_LOADS` how often each case is loaded (once by default)."""
import json, os, pathlib, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_a11_1110_typed import HAVE, MIDDLEWARE, NODE, PYTHON, driven
from test_a11_1142_after_the_turn import FIELD, NOTED_AT, event, key, tree, note
from page_script import LISTENER
from predictor import matching
from predictor import page as predictor_page
from predictor.predictor import Predictor
from predictor.trees import node_of
import types

PAGE = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1157' / 'opened.html'
NVDA = RUNTIME / 'fixtures' / 'a11-1184' / 'opened-nvda.json'
CASES = ('focus', 'focusin', 'frame', 't0', 't10', 't20', 't50', 't100', 't300', 'never')
# opened after the next Tab of this run, which ends the page's reading, so NVDA+Tab's moment is not compared
LATER_THAN_THE_READING = ('t100', 't300')


def at_focus(stop='d:1', page=3, t=NOTED_AT + 30, **control): return {'e': 'at-focus', 'page': page, 'stop': stop, 't': t, 'ended': 'settled', 'control': control}


class TheMessage(unittest.TestCase):
    def predictor(self, report_focus):
        p = Predictor.__new__(Predictor)
        p.report_focus, p.heard = report_focus, {}
        p.events = [event(stop='d:1'), key(NOTED_AT + 40)]
        return p

    def test_it_is_put_on_its_focus_move_in_a_user_s_run_too_and_is_no_event_of_its_own(self):
        for report_focus in (True, False):
            p, told = self.predictor(report_focus), at_focus(expanded=True)
            p.on_page_event(told)
            self.assertEqual([e['e'] for e in p.events], ['focusin', 'keydown'])
            self.assertIs(p.events[0]['atFocus'], told)
            self.assertEqual(p.heard, {})      # not counted as a key or a focus move of the page

    def test_one_of_another_stop_or_page_is_left(self):
        p = self.predictor(True)
        for told in (at_focus(stop='d:2'), at_focus(page=4)): p.on_page_event(told)
        self.assertNotIn('atFocus', p.events[0])
        self.assertEqual(len(p.events), 2)

    def moved(self, move, report_focus=True, tree_held=None, told=None):
        """(the state the focus announcement read, then NVDA+Tab's where it is read, and the record's diagnostics)"""
        early = tree_held or tree(NOTED_AT - 100, state={'collapsed': True})
        page = predictor_page.Page(3); page.trees = [early]; page.last = early; page.focus_uid = None
        p = Predictor.__new__(Predictor)
        p.typed = {}; p.moves_heard = []; p.report_focus = report_focus; p.stats = {'drawnUnread': 0}
        read, said, diagnostics = [], [], []
        state = lambda: told(node_of(read[-1], 2)) if told else next(s for s in ('expanded', 'collapsed') if node_of(read[-1], 2)['state'].get(s))
        def speak(cause, t, page, node, action, report=False, before_repeat=None, **more):
            said.append(state()); diagnostics.append(more.get('diagnostics', {}))
            if report and report_focus:
                if before_repeat: before_repeat()
                said.append(state())
        p.document_for = lambda page, snap: None
        p.read_from = read.append
        p.speak = speak
        p.muted = lambda action: action()
        p.doc = types.SimpleNamespace(refresh_in_place=lambda: None)
        p.move_focus(page, early, early['nodes'][1], NOTED_AT, event=move)
        return said, diagnostics[0]

    def test_the_announcement_takes_it_and_nvda_s_tab_the_reading(self):
        for noted, read in ((True, False), (False, True)):
            move = event(backendNodeId=FIELD, control={'expanded': read}, atFocus=at_focus(expanded=noted), reading=note(t=NOTED_AT + 200, expanded=read))
            said, diagnostics = self.moved(move)
            self.assertEqual(said, ['expanded' if noted else 'collapsed', 'expanded' if read else 'collapsed'])
            self.assertEqual(diagnostics['atFocus'], 'settled')

    def test_with_no_reading_nvda_s_tab_takes_it_too(self):
        said, _ = self.moved(event(backendNodeId=FIELD, control={'expanded': False}, atFocus=at_focus(expanded=True)))
        self.assertEqual(said, ['expanded', 'expanded'])

    def test_a_name_the_tree_read_at_the_focusin_is_still_taken_for_the_element_s(self):
        """A count that runs as the focus scrolls to it (18634): the tree holds the `focusin`'s words, which neither later note has."""
        names = lambda words: {'names': {'text': words}}
        early = tree(NOTED_AT - 100, name='0 in Asia')
        move = event(backendNodeId=FIELD, control=names('0 in Asia'), atFocus=at_focus(**names('1 in Asia')), reading=note(t=NOTED_AT + 200, **names('10 in Asia')))
        self.assertEqual(self.moved(move, tree_held=early, told=lambda node: node['name'])[0], ['1 in Asia', '10 in Asia'])      # the announcement's, then NVDA+Tab's

    def test_a_move_with_none_is_told_from_the_focusin_as_before(self):
        said, diagnostics = self.moved(event(backendNodeId=FIELD, control={'expanded': True}))
        self.assertEqual(said, ['expanded', 'expanded'])
        self.assertNotIn('atFocus', diagnostics)

    def test_an_element_inside_a_closed_shadow_root_is_not_told_with_the_host_s_note(self):
        inside = {'ix': 2, 'backendId': 9, 'state': {'focused': True, 'focusable': True}, 'role': 'button', 'childrenIx': []}
        host = {'ix': 1, 'backendId': FIELD, 'state': {}, 'role': 'section', 'childrenIx': [2]}
        told = matching.focused_within(event(backendNodeId=FIELD, atFocus=at_focus(expanded=True), focusTree={'nodes': [host, inside]}))
        self.assertEqual((told['backendNodeId'], 'atFocus' in told), (9, False))


# The page script alone, its messages taken by the page itself. `stub` is run before it: `ResizeObserver` that never tells makes a frame that never ends, and a noting of timers is an agreement run's.
LISTEN = r"""
const {chromium} = require('@playwright/test');
const {readFileSync} = require('node:fs');
const [file, listener, runs] = process.argv.slice(1);
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = [];
  for (const run of JSON.parse(runs)) {
    const page = await browser.newPage();
    await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8')}));
    await page.addInitScript('window.got = []; window.__ae = (s) => window.got.push(JSON.parse(s));' + run.stub);
    await page.goto('https://pages.test/?case=' + run.name);
    await page.evaluate(listener);
    await page.keyboard.press('Tab');
    await page.waitForTimeout(300);
    for (const step of run.steps) {
      if (step.key) await page.keyboard.press(step.key);
      if (step.click) await page.click(step.click);
      if (step.fill) await page.fill('input', step.fill);
      if (step.evaluate) await page.evaluate(step.evaluate);
      await page.waitForTimeout(step.wait);
    }
    got.push((await page.evaluate(() => window.got)).filter((o) => ['at-focus', 'focusin', 'keydown'].includes(o.e)).map((o) => ({e: o.e, stop: o.stop && o.stop.split(':')[1], ended: o.ended, expanded: o.control && o.control.expanded, checked: o.control && o.control.checked, value: o.control && o.control.value, t: o.t})).concat(await page.evaluate(() => (window.errors || []).map((message) => ({e: 'error', message})))));
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""

NO_FRAME_ENDS = 'window.ResizeObserver = class { observe() {} disconnect() {} };'
FRAMES_LEFT = 'const Real = ResizeObserver; window.framesLeft = 0; window.ResizeObserver = class { constructor(f) { if (window.framesLeft-- > 0) return new Real(f); } observe() {} disconnect() {} };'      # only as many frames end as the run allows
# The page's timers run ten times later than they say, so that a frame ends long before the 10 ms one however busy the host: what is noted is the delay the page asked for, as sample-suite
# tests/corpus/focus-timers.ts has it, and only the noting can hold the note back that long.
SLOW_TIMERS = """const set = window.setTimeout.bind(window), due = new Map();
window.setTimeout = (f, ms) => { let id = 0; id = set(() => { due.delete(id); f(); }, (ms || 0) * 10); due.set(id, performance.now() + (ms || 0)); return id; };
"""
TIMERS_NOTED = SLOW_TIMERS + """window[Symbol.for('a11yFocusTimers')] = {unnoted: set, ask: (deadline) => ({pending: [...due.values()].some((at) => at <= deadline), ranAt: -Infinity})};"""


def run(name, *steps, stub=''): return {'name': name, 'steps': list(steps), 'stub': stub}


TO_THE_FIELD = {'key': 'Tab', 'wait': 300}
RUNS = {
    'focus': run('focus', TO_THE_FIELD), 'focusin': run('focusin', TO_THE_FIELD), 'frame': run('frame', TO_THE_FIELD), 't0': run('t0', TO_THE_FIELD), 'never': run('never', TO_THE_FIELD),
    't300': run('t300', TO_THE_FIELD),
    'noted t10': run('t10', TO_THE_FIELD, stub=TIMERS_NOTED),
    'noted t50': run('t50', {'key': 'Tab', 'wait': 900}, stub=TIMERS_NOTED),
    'noted t100': run('t100', TO_THE_FIELD, stub=TIMERS_NOTED),
    'unnoted t10': run('t10', TO_THE_FIELD, stub=SLOW_TIMERS),
    'key first': run('focusin', {'key': 'Tab', 'wait': 50}, {'key': 'Tab', 'wait': 50}, stub=NO_FRAME_ENDS),
    'moved, no frame': run('focusin', {'key': 'Tab', 'wait': 50}, {'evaluate': "document.querySelector('a').focus()", 'wait': 50}, stub=NO_FRAME_ENDS),
    'moved after a frame': run('focusin', {'evaluate': 'window.framesLeft = 1', 'wait': 0}, {'key': 'Tab', 'wait': 100}, {'evaluate': "document.querySelector('a').focus()", 'wait': 50}, stub=FRAMES_LEFT),
    'click': run('focusin', {'evaluate': "document.querySelector('button').remove(); const box = document.querySelector('input'); box.type = 'checkbox'; window.framesLeft = 0", 'wait': 0}, {'click': 'input', 'wait': 50}, stub=NO_FRAME_ENDS),
    'fill': run('focusin', {'fill': 'zq', 'wait': 50}, stub=NO_FRAME_ENDS),
    'focused by a resize': run('never', {'evaluate': "window.errors = []; addEventListener('error', (e) => errors.push(e.message)); const d = document.createElement('div'); document.body.append(d); new ResizeObserver(() => document.querySelector('input').focus()).observe(d)", 'wait': 100}),
    'limit': run('focusin', {'key': 'Tab', 'wait': 1400}, stub=NO_FRAME_ENDS),
}


@unittest.skipUnless(NODE, 'needs node')
class ThePageScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = dict(zip(RUNS, driven(LISTEN, str(PAGE), LISTENER, json.dumps(list(RUNS.values())))))

    def of_the_field(self, name):
        """(the messages heard from the combo box's `focusin` on, its own `at-focus` messages)"""
        got = self.got[name]
        start = [i for i, o in enumerate(got) if o['e'] == 'focusin'][1]      # the button's is the first
        return got[start:], [o for o in got if o['e'] == 'at-focus' and o['stop'] == got[start]['stop']]

    def noted(self, name):
        heard, told = self.of_the_field(name)
        self.assertEqual(len(told), 1, (name, heard))
        return told[0]['ended'], told[0]['expanded']

    def test_a_list_opened_by_the_focus_handlers_or_in_the_frame_is_noted_open(self):
        for name in ('focus', 'focusin', 'frame', 't0'): self.assertEqual(self.noted(name), ('settled', True), name)
        for name in ('focusin', 'frame', 't0'): self.assertFalse(self.of_the_field(name)[0][0]['expanded'], name)      # the `focusin`'s own note is from before

    def test_one_never_opened_or_opened_long_after_is_noted_shut(self):
        for name in ('never', 't300'): self.assertEqual(self.noted(name), ('settled', False), name)

    def test_an_agreement_run_waits_for_a_noted_timer_due_within_the_bound(self):
        self.assertEqual(self.noted('noted t10'), ('settled', True))
        self.assertEqual(self.noted('noted t50'), ('settled', True))      # the fleet's NVDA says \`expanded\` of this one, and \`collapsed\` of the next
        self.assertEqual(self.noted('noted t100'), ('settled', False))
        self.assertEqual(self.noted('unnoted t10'), ('settled', False))      # a user's run notes no timer

    def test_a_key_ends_the_wait_ahead_of_itself(self):
        heard, _ = self.of_the_field('key first')
        self.assertEqual([(o['e'], o.get('ended')) for o in heard[:3]], [('focusin', None), ('at-focus', 'next-key'), ('keydown', None)])
        self.assertTrue(heard[1]['expanded'])

    def test_a_click_and_a_fill_end_the_wait_before_they_change_the_control(self):
        for name, held, value in (('click', 'checked', False), ('fill', 'value', '')):
            told = [o for o in self.got[name] if o['e'] == 'at-focus'][-1]
            self.assertEqual((told['ended'], told.get(held)), ('acted', value), (name, self.got[name]))

    def test_a_focus_the_page_moves_from_a_resize_observer_raises_no_error(self):
        self.assertEqual([o for o in self.got['focused by a resize'] if o['e'] == 'error'], [])
        self.assertEqual([o['ended'] for o in self.got['focused by a resize'] if o['e'] == 'at-focus'][-1], 'settled')

    def test_a_focus_that_moved_on_before_a_frame_ended_has_none(self):
        self.assertEqual(self.of_the_field('moved, no frame')[1], [])

    def test_one_that_moved_on_after_a_frame_has_that_frame_s(self):
        self.assertEqual(self.noted('moved after a frame'), ('moved', True))

    def test_a_window_that_paints_no_frame_has_the_note_at_the_limit(self):
        self.assertEqual(self.noted('limit'), ('limit', True))


DRIVE = r"""
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const net = require('node:net');
const [python, main, file, loads, cases] = process.argv.slice(1);
const freePort = () => new Promise((resolve) => { const server = net.createServer().listen(0, '127.0.0.1', () => { const {port} = server.address(); server.close(() => resolve(port)); }); });
// as much after the controls as a real page holds, so that a tree takes as long to read as there
const long = '<aside>' + '<p><span>Line of</span> <b>text</b></p>'.repeat(1500) + '</aside>';

(async () => {
  const {noteFocusTimers} = require('./sample-suite/tests/corpus/focus-timers.ts');
  const port = await freePort();
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const got = {};
  for (const name of JSON.parse(cases)) for (const by of ['tab', 'button']) {
    got[name + ' ' + by] = [];
    for (let load = 0; load < Number(loads); load += 1) {
      // a runtime and a page of its own for each load, so that none depends on the one before
      const runtime = spawn(python, ['-I', main, '--cdp', String(port), '--no-sweeps', '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
      const records = [];
      let heard = () => {};
      createInterface({input: runtime.stdout}).on('line', (line) => { const message = JSON.parse(line); if (message.type === 'record') records.push(message.rec); heard(message); });
      const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
      await until((m) => m.type === 'ready');
      const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
      const context = await browser.newContext();
      await noteFocusTimers(context);      // as an agreement run does
      // t300's timer is held until the note at the focus is sent: a busy host's second frame can end after 300 ms, and the page would then be open at the focus
      await context.addInitScript(() => {
        const set = window.setTimeout.bind(window);
        window.setTimeout = (f, ms, ...rest) => { if (ms !== 300) return set(f, ms, ...rest); window.held = () => set(f, ms, ...rest); return 0; };
      });
      const page = await context.newPage();
      await attached;
      await page.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: readFileSync(file, 'utf8').replace('</main>', '</main>' + long)}));
      const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
      await page.goto(`https://pages.test/?case=${name}`);
      await loaded;
      await page.waitForTimeout(1000);      // the load has gone quiet
      await page.keyboard.press('Tab');
      await page.waitForTimeout(1000);
      await page.evaluate(() => {      // the field's note at the focus, as the page script sends it
        const send = window.__ae;
        window.__ae = (said) => { send(said); if (JSON.parse(said).e !== 'at-focus') return; window.noted = true; window.held?.(); };
      });
      await page.keyboard.press(by === 'tab' ? 'Tab' : 'Enter');
      await page.waitForFunction(() => window.noted);      // and short of the read of a tree
      await page.keyboard.press('Tab');
      await page.waitForTimeout(1500);
      const drained = until((m) => m.type === 'drained');
      runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
      await drained;
      runtime.stdin.end('{"cmd": "quit"}\n');
      await context.close();
      got[name + ' ' + by].push({focus: records.filter((r) => r.kind === 'speech' && r.cause === 'focus').map((r) => [r.text, r.repeatFocus]), errors: records.filter((r) => r.kind === 'error').map((r) => r.message)});
    }
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


def state_of(said):
    words = [w for w in (said or '').split(', ') if w in ('expanded', 'collapsed')]
    return words[0] if words else None


@unittest.skipUnless(NODE, 'needs node')
class ThePageItself(unittest.TestCase):
    def test_a_focus_that_leaves_shuts_the_list_so_that_the_next_finds_it_as_the_first_did(self):
        """A box capture focuses the control many times: a list left open by one answers for every focus after it (the first NVDA job of A11-1157 read `expanded` on every case)."""
        got = driven(LISTEN, str(PAGE), LISTENER, json.dumps([run(name, TO_THE_FIELD, {'evaluate': "document.querySelector('input').blur()", 'wait': 50}, {'evaluate': "document.querySelector('input').focus()", 'wait': 300}) for name in ('focusin', 't300')]))
        for heard in got:
            self.assertEqual([o['expanded'] for o in heard if o['e'] == 'focusin'][-2:], [False, False], heard)


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class OpenedAtTheFocus(unittest.TestCase):
    """The state on the combo box of each case is the fleet's: at the focus, reached by Tab and by the button that moves the focus there, and on NVDA+Tab."""
    @classmethod
    def setUpClass(cls):
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGE), os.environ.get('AE_FOCUS_LOADS', '1'), json.dumps(CASES))
        cls.fleet = json.loads(NVDA.read_text(encoding='utf-8'))['said']

    def check(self, name):
        for by in ('tab', 'button'):
            for load in self.got[f'{name} {by}']:
                self.assertEqual(load['errors'], [], (name, by))
                box = [said for said in load['focus'] if 'combo box' in said[0]]
                self.assertEqual(len(box), 1, (name, by, load['focus']))
                self.assertEqual(state_of(box[0][0]), self.fleet[name]['atFocus'], (name, by, box[0]))
                if name not in LATER_THAN_THE_READING: self.assertEqual(state_of(box[0][1]), self.fleet[name]['nvdaTab'], (name, by, box[0]))

    def test_focus(self): self.check('focus')
    def test_focusin(self): self.check('focusin')
    def test_frame(self): self.check('frame')
    def test_t0(self): self.check('t0')
    def test_t10(self): self.check('t10')
    def test_t20(self): self.check('t20')
    def test_t50(self): self.check('t50')
    # No `t100` here: a busy host's second frame can end after the page's 100 ms timer, and what is said then is what the page holds. The bound is held by `ThePageScript`, whose timers run slow.
    def test_t300(self): self.check('t300')
    def test_never(self): self.check('never')


if __name__ == '__main__': unittest.main()
