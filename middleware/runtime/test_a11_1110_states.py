"""A11-1110: a control's states, its value and its name are told as they were when NVDA read it, not as a tree read before the change holds them.

The rule of test_a11_1110_typed.py (predictor/control_note.py `as_noted`) for every property the page notes: pure tests on one node, the note as a real Chromium makes it, and the words of the runtime with real
NVDA over the generated page sample-suite/pages/a11-1110/states.html, against what the fleet's NVDA said of the same page (fixtures/a11-1110/nvda.json)."""
import json, os, pathlib, re, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_a11_1110_typed import DRIVE, HAVE, MIDDLEWARE, NODE, PYTHON, driven
from predictor import control_note

STATES = MIDDLEWARE / 'sample-suite' / 'pages' / 'a11-1110' / 'states.html'
NVDA = RUNTIME / 'fixtures' / 'a11-1110' / 'nvda.json'
FIELD, NOTED_AT = 7, 1000


def told(node, note, other=None, began=900):
    """What the rule makes of `node`, in a tree begun at `began`, with `note` taken at NOTED_AT and `other` at the other moment."""
    node = {'ix': 0, 'uid': 1, 'backendId': FIELD, 'role': 'button', 'state': {}, **node}
    snap = {'t': began, 'ms': 50, 'nodes': [node], 'focusIx': 0}
    return control_note.as_noted(snap, node, {'t': NOTED_AT, 'control': note}, FIELD, None, other=None if other is None else {'control': other})[1]


class TheRuleForStates(unittest.TestCase):
    def test_expanded_and_collapsed_both_ways(self):
        for held, noted, now in (('collapsed', True, 'expanded'), ('expanded', False, 'collapsed')):
            self.assertEqual(told({'state': {held: True}}, {'expanded': noted})['state'], {now: True})

    def test_a_mark_only_where_the_browser_gave_one(self):
        node = {'state': {}}
        answer = told(node, {'expanded': True, 'checked': True, 'pressed': True, 'selected': True})
        self.assertEqual((answer['state'], 'checked' in answer, 'selected' in answer), ({}, False, False))

    def test_checked_with_the_action_a_click_would_do(self):
        for held, noted, now, verb in (('false', True, 'true', 'uncheck'), ('true', False, 'false', 'check'), ('false', 'mixed', 'mixed', 'check')):
            answer = told({'role': 'checkBox', 'checked': held, 'defaultActionVerb': 'check' if held == 'false' else 'uncheck'}, {'checked': noted})
            self.assertEqual((answer['checked'], answer['defaultActionVerb']), (now, verb))

    def test_pressed_is_the_same_mark(self):
        self.assertEqual(told({'role': 'toggleButton', 'checked': 'false'}, {'pressed': True})['checked'], 'true')

    def test_a_control_that_is_never_partly_checked(self):
        for role in ('switch', 'radioButton', 'menuItemRadio'):
            self.assertEqual(told({'role': role, 'checked': 'false'}, {'checked': 'mixed'})['checked'], 'false', role)

    def test_a_button_s_mark_is_its_pressed_and_any_other_s_its_checked(self):
        note = {'checked': False, 'pressed': True}
        self.assertEqual(told({'role': 'toggleButton', 'checked': 'true'}, note)['checked'], 'true')
        self.assertEqual(told({'role': 'checkBox', 'checked': 'true'}, note)['checked'], 'false')

    def test_selected(self):
        for held, noted in ((False, True), (True, False)):
            self.assertIs(told({'role': 'tab', 'selected': held}, {'selected': noted})['selected'], noted)

    def test_disabled_both_ways(self):
        self.assertEqual(told({}, {'disabled': True})['restriction'], 'disabled')
        self.assertNotIn('restriction', told({'restriction': 'disabled'}, {'disabled': False}))
        self.assertEqual(told({'restriction': 'readOnly'}, {'disabled': False})['restriction'], 'readOnly')

    def test_a_control_no_longer_disabled_may_be_read_only(self):
        self.assertEqual(told({'restriction': 'disabled'}, {'disabled': False, 'readOnly': True})['restriction'], 'readOnly')

    def test_a_range_holds_the_noted_value(self):
        for role in ('slider', 'spinButton', 'progressIndicator'):
            self.assertEqual(told({'role': role, 'value': '80'}, {'range': '20'})['value'], '20')
        self.assertEqual(told({'role': 'slider', 'value': 'high'}, {'range': 'low'})['value'], 'low')

    def test_the_same_number_written_otherwise_stays(self):
        for held, noted in (('50.0', '50'), ('33.29999923706055', '33.3'), ('123456792', '123456789')):
            self.assertEqual(told({'role': 'slider', 'value': held}, {'range': noted})['value'], held)

    def test_a_range_value_is_for_a_range_alone(self):
        self.assertEqual(told({'role': 'button', 'value': ''}, {'range': '20'})['value'], '')

    def test_a_select_holds_the_noted_option(self):
        self.assertEqual(told({'role': 'comboBoxSelect', 'value': 'Small'}, {'chosen': 'Large'})['value'], 'Large')
        self.assertEqual(told({'role': 'listBox', 'value': ''}, {'chosen': 'Large'})['value'], '')

    def test_a_tree_begun_after_the_note_keeps_its_states(self):
        self.assertEqual(told({'state': {'collapsed': True}}, {'expanded': True}, began=NOTED_AT + 1)['state'], {'collapsed': True})


class TheRuleForWords(unittest.TestCase):
    def test_a_name_the_page_changed_is_the_note_s(self):
        self.assertEqual(told({'name': 'Play'}, {'names': {'text': 'Pause'}}, other={'names': {'text': 'Play'}})['name'], 'Pause')

    def test_white_space_alone_is_no_difference(self):
        self.assertEqual(told({'name': 'Play  now'}, {'names': {'text': 'Play now'}}, other={'names': {'text': 'Play now'}})['name'], 'Play  now')

    def test_a_name_the_page_did_not_hold_stays(self):
        """The browser computes it from more than the page can say."""
        self.assertEqual(told({'name': 'Play the film'}, {'names': {'text': 'Pause'}}, other={'names': {'text': 'Play'}})['name'], 'Play the film')

    def test_only_the_same_source_stands_for_a_name(self):
        self.assertEqual(told({'name': 'Play'}, {'names': {'label': 'Pause'}}, other={'names': {'text': 'Play'}})['name'], 'Play')

    def test_a_name_that_a_part_which_did_not_change_also_holds_stays(self):
        self.assertEqual(told({'name': 'Save'}, {'names': {'label': 'Save', 'text': 'Saving'}}, other={'names': {'label': 'Save', 'text': 'Save'}})['name'], 'Save')
        self.assertEqual(told({'name': 'Save'}, {'names': {'label': 'Saving', 'text': 'Save'}}, other={'names': {'label': 'Save', 'text': 'Save'}})['name'], 'Save')      # whichever of the two changed

    def test_with_one_moment_alone_the_name_is_the_tree_s(self):
        self.assertEqual(told({'name': 'Play'}, {'names': {'text': 'Pause'}})['name'], 'Play')

    def test_a_description_by_the_elements_that_give_it(self):
        node = {'description': '6 letters', 'descriptionFrom': 'relatedElement'}
        self.assertEqual(told(node, {'description': '0 letters'}, other={'description': '6 letters'})['description'], '0 letters')
        self.assertNotIn('description', told(node, {'description': ''}, other={'description': '6 letters'}))
        self.assertEqual(told(dict(node, descriptionFrom='title'), {'description': '0 letters'}, other={'description': '6 letters'})['description'], '6 letters')


NOTES = r"""
const {chromium} = require('@playwright/test');
const listener = require('node:fs').readFileSync(0, 'utf8');
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage();
  await page.addInitScript('window.__sent = []; window.__ae = (s) => window.__sent.push(s);');
  await page.addInitScript(listener);
  const got = {};
  const cases = {
    checkbox: '<input type="checkbox" checked aria-checked="false" required>', mixed: '<input type="checkbox" id="m"><script>m.indeterminate = true</script>', radio: '<input type="radio">',
    role: '<div role="checkbox" tabindex="0" aria-checked="MIXED">c</div>', pressed: '<button aria-pressed="true">p</button>', tab: '<div role="tab" tabindex="0" aria-selected="false">t</div>',
    summary: '<details open><summary>More</summary>x</details>', closed: '<details><summary>More</summary>x</details>', off: '<div aria-disabled="true"><button>b</button></div>',
    on: '<button aria-disabled="false">b</button>', slider: '<input type="range" value="30" aria-valuenow="99">', spoken: '<input type="range" value="30" aria-valuetext="low">',
    aria: '<div role="slider" tabindex="0" aria-valuenow="4">s</div>', select: '<select aria-label="Size"><option>Small</option><option selected label="Big one">Large</option></select>',
    described: '<button aria-describedby="a b">d</button><span id="a">one</span><span id="b"> two </span>', gone: '<button aria-describedby="nowhere">d</button>',
    named: '<label for="n">Lab</label><span id="s">By</span><input id="n" aria-label="Al" aria-labelledby="s" title="Ti" placeholder="Ph">',
    crowded: `<input type="text" aria-label="${'\u4e00'.repeat(200)}" title="${'\u4e8c'.repeat(200)}" placeholder="${'\u4e09'.repeat(200)}" value="${'\u56db'.repeat(200)}" aria-describedby="x"><p id="x">${'\u4e94'.repeat(200)}</p>`,
    video: '<video controls></video>',
    slotted: '<div id="h"><button>b</button></div><script>const r = h.attachShadow({mode: "open"}); r.innerHTML = "<div aria-disabled=true><slot></slot></div>"</script>',
    nearest: '<div aria-disabled="true"><div aria-disabled="false"><button>b</button></div></div>', mixedSelected: '<div role="tab" tabindex="0" aria-selected="mixed">t</div>',
    over: '<div role="slider" tabindex="0" aria-valuenow="150">s</div>', percent: '<div role="slider" tabindex="0" aria-valuenow="50%">s</div>',
    spin: '<div role="spinbutton" tabindex="0" aria-valuenow="1500">s</div>', meter: '<meter tabindex="0" value="0.2" aria-valuenow="9"></meter>',
    labelled: '<select aria-label="Size"><option aria-label="Extra large">XL</option></select>',
    capitals: '<select lang="fr" style="text-transform: uppercase"><option>Sélectionnez</option></select>', small: '<select style="text-transform: lowercase"><option>Big One</option></select>',
    initials: '<select style="text-transform: capitalize"><option>big and don\'t</option></select>', turkish: '<div lang="tr"><select style="text-transform: uppercase"><option>izmir</option></select></div>',
    mathematical: '<select style="text-transform: math-auto"><option>x</option></select>', labelledCapitals: '<select style="text-transform: uppercase"><option aria-label="Extra large">XL</option></select>',
    ownButton: '<style>select, ::picker(select) { appearance: base-select }</style><select><button>Pick one</button><option>Small</option></select>',
  };
  for (const [name, html] of Object.entries(cases)) {
    await page.goto('data:text/html,<!doctype html><meta charset="utf-8">' + encodeURIComponent(html));
    await page.keyboard.press('Tab');
    await page.waitForFunction(() => window.__sent.some((s) => s.includes('"e":"focusin"')));
    got[name] = await page.evaluate(() => { const sent = window.__sent.map((s) => JSON.parse(s)).find((m) => m.e === 'focusin'); return {control: sent.control, bytes: new TextEncoder().encode(JSON.stringify(sent.control)).length}; });
  }
  await browser.close();
  console.log(JSON.stringify(got));
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class TheNoteOfStates(unittest.TestCase):
    """page_script.py `controlNote` in a real Chromium."""
    @classmethod
    def setUpClass(cls):
        from page_script import LISTENER
        cls.got = driven(NOTES, stdin=LISTENER)

    def of(self, name, key): return self.got[name]['control'].get(key)

    def test_checked_is_a_native_control_s_own(self):
        self.assertEqual([self.of(name, 'checked') for name in ('checkbox', 'mixed', 'radio', 'role')], [True, 'mixed', False, 'mixed'])
        self.assertIs(self.of('checkbox', 'required'), True)

    def test_pressed_selected_and_expanded(self):
        self.assertEqual((self.of('pressed', 'pressed'), self.of('tab', 'selected'), self.of('summary', 'expanded'), self.of('closed', 'expanded')), (True, False, True, False))

    def test_disabled_by_what_holds_it_too(self):
        self.assertEqual((self.of('off', 'disabled'), self.of('on', 'disabled')), (True, False))
        self.assertIsNone(self.of('video', 'disabled'))

    def test_disabled_is_said_by_the_nearest_of_the_flat_tree(self):
        self.assertEqual((self.of('slotted', 'disabled'), self.of('nearest', 'disabled')), (True, False))

    def test_a_tab_partly_selected_is_left_to_the_tree(self):
        self.assertIsNone(self.of('mixedSelected', 'selected'))

    def test_a_value_the_browser_does_not_hold_as_said_is_left_to_the_tree(self):
        self.assertEqual([self.of(name, 'range') for name in ('over', 'percent', 'meter', 'spin')], [None, None, None, '1500'])

    def test_an_option_s_label(self): self.assertEqual(self.of('labelled', 'chosen'), 'Extra large')

    def test_a_select_s_option_as_the_screen_shows_it(self):
        self.assertEqual([self.of(name, 'chosen') for name in ('capitals', 'small', 'initials', 'turkish')], ['SÉLECTIONNEZ', 'big one', "Big And Don't", 'İZMİR'])
        self.assertEqual(self.of('labelledCapitals', 'chosen'), 'Extra large')      # an ARIA label is said as it is written

    def test_an_option_shown_in_a_way_the_note_does_not_know_is_left_to_the_tree(self):
        self.assertEqual([self.of(name, 'chosen') for name in ('mathematical', 'ownButton')], [None, None])

    def test_a_range_as_the_browser_has_it(self):
        self.assertEqual([self.of(name, 'range') for name in ('slider', 'spoken', 'aria')], ['30', 'low', '4'])

    def test_a_select_s_option(self): self.assertEqual(self.of('select', 'chosen'), 'Big one')

    def test_the_description_of_the_elements_that_give_it(self):
        self.assertEqual((self.of('described', 'description'), self.of('gone', 'description'), self.of('pressed', 'description')), ('one two', '', None))

    def test_the_names_are_each_under_their_source(self):
        self.assertEqual(self.of('named', 'names'), {'label': 'Al', 'title': 'Ti', 'placeholder': 'Ph', 'for0': 'Lab', 'by0': 'By'})

    def test_a_note_with_much_to_say_is_at_most_2_kb_as_sent(self):
        self.assertLessEqual(self.got['crowded']['bytes'], 2048)
        self.assertEqual(self.of('crowded', 'value'), '\u56db' * 200)      # what was typed comes before what names it


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class ChangedAtTheFocus(unittest.TestCase):
    """The words of the Tab stop over each case of states.html are the fleet's."""
    @classmethod
    def setUpClass(cls):
        fixture = json.loads(NVDA.read_text(encoding='utf-8'))
        cls.nvda, cls.counting = fixture['said'], fixture['counting']['said']
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(STATES), os.environ.get('AE_TYPED_LOADS', '3'), json.dumps({case: '' for case in (*cls.nvda, *cls.counting)}), json.dumps(['expanded-timer']))      # it opens by a 50 ms timer, which a busy host runs late; the others are a user's run, with no timer noted

    def test_each_case_is_told_as_the_fleet_heard_it(self):
        for case, said in self.nvda.items():
            with self.subTest(case=case):
                for load in self.got[case]:
                    self.assertEqual(load['errors'], [])
                    self.assertEqual([repeated for _, repeated in load['focus']], [said])

    def test_a_control_that_keeps_counting_is_told_with_a_count(self):
        """Which count depends on when NVDA+Tab was answered, which no record holds: the words round it are the fleet's."""
        for case, heard in self.counting.items():
            shape = re.sub(r'\d+', '#', heard[0])
            for load in self.got[case]:
                self.assertEqual([re.sub(r'\d+', '#', repeated) for _, repeated in load['focus']], [shape], case)


if __name__ == '__main__': unittest.main()
