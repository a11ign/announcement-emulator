"""A11-982: the Tab stops of the agreement measure that were still missed.

Step 1: a Tab that no `focusin` answered and no tree was read after is answered by the next key, which says where `document.activeElement` is; and a control that arrives in a shut box is off the screen.

Step 2: a stop whose focus the page dropped before the next key is repeated (NVDA+Tab) as the document.

No NVDA: the stand-ins of `test_a11_909_silent_tab.py`. What a key says of the document is read in a real Chromium, and that test skips where node, playwright or a Chromium is missing."""
import unittest

import page_script
from predictor import off_screen as predictor_off_screen
from predictor import page as predictor_page
from test_a11_1110_typed import NODE, driven
from test_a11_909_silent_tab import Telling, field, tree
from test_lost_events import focus, key
from test_node_loss import node


def of(doc, t, focused=0): return dict(tree(t, focused), doc=doc)
def tab(t, doc='one'): return key(t, name='Tab', doc=doc)
def next_key(t, tag='BODY', doc='one', **at): return key(t, name='Tab', doc=doc, at={'tag': tag, **at})


class TheNextKeyAnswers(Telling):
    def told(self, *steps):
        stats = self.run_page(*steps)
        return [stop for stop in self.stops() if stop[0] == 10], stats.get('untoldTabs', 0)

    def test_with_no_tree_in_between_a_key_on_the_body_tells_the_stop_on_the_document(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30), of('one', 40)), ([(10, 0, [], 'what NVDA+Tab says')], 0))

    def test_a_tree_that_still_has_the_focus_on_an_element_says_the_documents_words(self):
        self.predictor.repeat_focus = lambda *_: f"focus on {self.predictor.doc.s.snap['focusIx']}"
        stops, _ = self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), next_key(30), of('one', 40))
        self.assertEqual(stops, [(10, 0, [], 'focus on 0')])

    def test_the_pages_own_tree_is_not_changed(self):
        seen = of('one', 6, focused=3)
        self.told(of('one', 1), seen, tab(10), next_key(30), of('one', 40))
        self.assertEqual((seen['focusIx'], seen['nodes'][0]['state']), (3, {}))

    def test_a_tree_in_between_that_has_the_focus_nowhere_does_not_answer(self):
        stops, untold = self.told(of('one', 1), tab(10), of('one', 20, focused=-1), next_key(30), of('one', 40))
        self.assertEqual((stops, untold), ([(10, 0, [], 'what NVDA+Tab says')], 0))

    def test_a_tree_whose_read_had_not_ended_by_the_next_key_does_not_answer_over_it(self):
        next_stop = dict(of('one', 29, focused=1), ms=100)      # its read began before the next key and ended after it: it has the next Tab's focus
        stops, untold = self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), next_stop, next_key(30), of('one', 140))
        self.assertEqual((stops, untold), ([(10, 0, [], 'what NVDA+Tab says')], 0))

    def test_a_tree_in_between_that_has_the_focus_on_another_element_still_decides(self):
        self.assertEqual(self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), of('one', 20, focused=1), next_key(30), of('one', 40)), ([], 1))

    def test_a_tree_whose_read_had_not_ended_by_the_next_key_decides_nothing_where_that_key_is_not_on_the_body(self):
        next_document = dict(of('one', 29), ms=100)      # it has the document, where the next Tab moved the focus
        self.assertEqual(self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), next_document, next_key(30, tag='INPUT'), of('one', 140)), ([], 1))

    def named_document(self, name, title, now):
        """What names the document as NVDA+Tab is answered, where the tree has `name` for it and `title` for the page's title, and the page's is `now` at the next key."""
        seen = of('one', 6, focused=3); seen['nodes'][0].update(name=name, docTitle=title)
        self.predictor.repeat_focus = lambda *_: self.predictor.doc.s.snap['nodes'][0]['name']
        stops, _ = self.told(of('one', 1), dict(field(5), doc='one'), seen, tab(10), next_key(30, **now), of('one', 40))
        self.assertEqual(seen['nodes'][0]['name'], name)      # the page's own tree is not changed
        return stops[0][3]

    def test_the_document_has_the_title_the_page_has_at_the_key(self):
        self.assertEqual(self.named_document('Books | Shop', 'Books | Shop', {'title': 'Shop'}), 'Shop')

    def test_a_document_keeps_its_name_where_the_key_brings_no_title(self):
        self.assertEqual(self.named_document('Books | Shop', 'Books | Shop', {}), 'Books | Shop')

    def test_a_document_keeps_its_name_where_the_page_has_no_title_now(self):
        self.assertEqual(self.named_document('Books | Shop', 'Books | Shop', {'title': ''}), 'Books | Shop')

    def test_a_document_its_title_does_not_name_keeps_its_name(self):
        self.assertEqual(self.named_document('Named by the author', 'Books | Shop', {'title': 'Shop'}), 'Named by the author')

    def test_another_tag_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30, tag='INPUT'), of('one', 40)), ([], 1))

    def test_a_key_that_says_nothing_of_the_focus_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), tab(30), of('one', 40)), ([], 1))

    def test_a_key_of_another_document_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30, doc='two'), of('one', 40)), ([], 1))

    def test_a_key_heard_in_a_frame_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30, doc=None), of('one', 40)), ([], 1))

    def test_a_late_focusin_is_still_the_only_stop(self):
        self.assertEqual(self.told(of('one', 1), tab(10), dict(field(12), doc='one'), next_key(30), of('one', 40, focused=3))[1], 0)
        self.assertNotIn((10, 0, [], 'what NVDA+Tab says'), self.stops())


KEYS = r"""
const {chromium} = require('@playwright/test');
(async () => {
  let browser;
  try { browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined}); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); return; }
  const page = await browser.newPage();
  const keys = [];
  await page.exposeFunction('__ae', (sent) => { const event = JSON.parse(sent); if (event.e === 'keydown') keys.push(event.at); });
  await page.addInitScript(require('node:fs').readFileSync(0, 'utf8'));
  await page.route('https://pages.test/', (route) => route.fulfill({contentType: 'text/html', body: '<title>Books | Shop</title><button>Buy</button>'}));
  await page.goto('https://pages.test/');
  await page.keyboard.press('Shift');
  await page.evaluate(() => { document.title = 'Shop'; });
  await page.keyboard.press('Shift');
  await page.focus('button');
  await page.keyboard.press('Shift');
  // A key's report reaches this process some time after `press` returns, and closing first loses it (CI read 2 of 3). Bounded, so that a key never told fails the assertion.
  for (let i = 0; i < 500 && keys.length < 3; i++) await new Promise((done) => setTimeout(done, 10));
  await browser.close();
  console.log(JSON.stringify(keys));
})();
"""


@unittest.skipUnless(NODE, 'needs node')
class WhatTheKeySays(unittest.TestCase):
    """page_script.py `LISTENER` in a real Chromium, with what it sends of each key collected."""
    def test_a_key_on_the_document_brings_the_title_the_page_has_then_and_one_on_an_element_none(self):
        before, after, on_the_button = driven(KEYS, stdin=page_script.LISTENER)
        self.assertEqual((before['tag'], before['title']), ('BODY', 'Books | Shop'))
        self.assertEqual((after['tag'], after['title']), ('BODY', 'Shop'))
        self.assertEqual((on_the_button['tag'], 'title' in on_the_button), ('BUTTON', False))


class AStopThePageDropped(Telling):
    """The stand-ins say nothing as a focus moves, and an element's stop is made only where NVDA says something: `said` has it say the element's name. NVDA+Tab answers with the node that has the focus."""
    def setUp(self):
        super().setUp()
        self.predictor.repeat_focus = lambda *_: f"focus on {self.predictor.doc.s.snap['focusIx']}"
        speak = self.predictor.speak
        def said(cause, t, page, node, action, **rest):
            if cause != 'focus' or node['uid'] != 3: return speak(cause, t, page, node, action, **rest)
            return speak(cause, t, page, node, lambda: self.predictor.driver.SPY.sequences.append(['Search']), **rest)
        self.predictor.speak = said
        self.predictor.spoken_since = lambda start, *_: [' '.join(s) for s in self.predictor.driver.SPY.sequences[start:]]

    def walk(self, *after, move=None, first=None):
        self.run_page(of('one', 1), first or tab(10), move or dict(field(12), doc='one'), of('one', 20, focused=3), *after)
        return [r for r in self.records if r['kind'] == 'focus-left']

    def said_stops(self): return [(r['t'], r['utterances'], r['repeatFocus']) for r in self.records if r['kind'] == 'speech' and r['cause'] == 'focus']

    def test_a_key_on_the_body_says_the_document_of_the_stop_and_leaves_what_was_said(self):
        left = self.walk(next_key(30), of('one', 40))
        self.assertEqual([(r['stopAt'], r['t'], r['repeatFocus']) for r in left], [(12, 30, 'focus on 0')])
        self.assertEqual(self.said_stops()[0], (12, ['Search'], 'focus on 3'))

    def test_a_tab_back_to_the_element_is_a_new_stop(self):
        self.walk(next_key(30), dict(field(32), doc='one'), of('one', 40, focused=3))
        self.assertEqual([t for t, *_ in self.said_stops()], [12, 32])

    def test_outside_agreement_mode_nothing_is_sent(self):
        self.predictor.report_focus = False
        self.assertEqual(self.walk(next_key(30), of('one', 40)), [])

    def test_a_key_that_is_not_on_the_body_of_the_stops_document_sends_nothing(self):
        for key_ in (next_key(30, tag='INPUT'), tab(30), next_key(30, doc='two'), next_key(30, doc=None)):
            with self.subTest(key_):
                self.setUp()
                self.assertEqual(self.walk(key_, of('one', 40)), [])

    def test_only_the_first_key_after_the_stop_answers(self):
        self.assertEqual(self.walk(next_key(25, tag='INPUT'), next_key(30), of('one', 40)), [])

    def test_a_stop_no_tab_moved_to_is_not_changed(self):
        self.assertEqual(self.walk(next_key(30), of('one', 40), first=key(10, name='Enter', doc='one')), [])

    def test_a_move_long_after_the_tab_is_not_changed(self):
        late = 10 + predictor_page.LATE_FOCUS_MS + 1
        self.assertEqual(self.walk(next_key(late + 100), of('one', late + 200), move=dict(field(late), doc='one')), [])

    def test_a_later_move_that_nvda_says_nothing_on_ends_the_tabs_stop(self):
        late = 10 + predictor_page.LATE_FOCUS_MS + 1
        silent = dict(focus(late, tag='button', names=['Save'], backendNodeId=1), doc='one')
        self.assertEqual(self.walk(silent, of('one', late + 50, focused=1), next_key(late + 100), of('one', late + 200)), [])

    def test_a_frames_document_is_not_changed(self):
        self.assertEqual(self.walk(next_key(30), of('one', 40), move=dict(field(12), doc='one', frame=True)), [])

    def test_the_body_element_itself_keeps_its_words(self):
        self.assertEqual(self.walk(next_key(30), of('one', 40), move=dict(field(12), doc='one', tag='body')), [])


class AShutBox(unittest.TestCase):
    def off_screen(self, shown, **clip):
        before = {'t': 1, 'ms': 1, 'nodes': [node(0, 'rootWebArea')], 'focusIx': 0}
        after = {'t': 500, 'ms': 1, 'nodes': [node(0, 'rootWebArea', childrenIx=[1]), node(1, 'button', 'Play', **clip)], 'focusIx': 1}
        return predictor_off_screen.off_screen_at_stop([before, after], after['nodes'][1], {'t': 10, 'shown': shown})

    def test_one_the_page_says_was_shown_is_not(self):
        self.assertFalse(self.off_screen(True, clippedBy=7, clippedShut=True))

    def test_one_the_page_could_not_answer_for_is_not(self):
        self.assertFalse(self.off_screen(None, clippedBy=7, clippedShut=True))

    def test_one_with_no_shut_box_is_not(self):
        self.assertFalse(self.off_screen(False))
        self.assertFalse(self.off_screen(False, clippedBy=7, clippedShut=False))


if __name__ == '__main__': unittest.main()
