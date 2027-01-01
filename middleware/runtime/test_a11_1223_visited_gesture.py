"""A11-1223: a history call to the address the page is at counts only after a key or a press the page was sent, and its entry marks the open documents too.

Chromium's own rule, both builds: such a call is entered only with a user gesture (`navigation_request.cc:9758/10033`); a key other than Escape and the modifiers gives one (`keyboard_event_manager.cc:249-262/277-290`),
as a mouse press and a lifted finger do (`event_handler.cc:928/929`, `pointer_event_manager.cc:847/852`), for five seconds (`user_activation_state.h:23`); and the links of the open documents are restyled as the entry is
made (`visitedlink_reader.cc:140/139`, `page.cc:803/820`, `visited_link_state.cc:170`). A driver's script gives Chromium a gesture as well, which no person did and no box has."""
import json, pathlib, tempfile, unittest
from unittest import mock

import visited_links
from cdp import gives_gesture
from test_a11_1164_live import DRIVE, MEASURE, listed
from test_a11_1164_visited_links import OTHER, PAGE, SITE, loaded, started, told, visited
from test_a11_1110_typed import NODE, driven
from test_cdp import reader
from test_replay import HAVE, PYTHON

RUNTIME = pathlib.Path(__file__).resolve().parent
PAGES = RUNTIME / 'fixtures' / 'a11-1223'
HOME = SITE + '/'

# the page's call, then the document that is open and the one loaded after it
def case(page, *steps): return [['goto', page], *steps, MEASURE, ['goto', page], MEASURE]


CASES = {
    'no-key': case('no-key', ['script', '1'], ['wait', 3000]),      # a driver's script runs, and the page calls by itself after it
    'after-a-key': case('after-a-key', ['press', 'r']),
    'after-a-click': case('after-a-click', ['click-only', 'h1']),
    'after-a-cancelled-press': case('after-a-cancelled-press', ['click-only', 'h1']),
    'as-it-is-pressed': case('as-it-is-pressed', ['click-only', 'h1']),
    'script-alone': case('script-alone', ['script', "history.replaceState(null, '', location.href)"]),
    'no-gesture-keys': case('no-gesture-keys', ['script', '1'], ['press', 'Shift'], ['press', 'Escape']),
}
EXPECTED = {'no-key': False, 'after-a-key': True, 'after-a-click': True, 'after-a-cancelled-press': True, 'as-it-is-pressed': True, 'script-alone': False, 'no-gesture-keys': False}
# three steps more than A11-1164's test has: the driver's script, a wait, and a click that loads nothing
STEPS = DRIVE.replace("else if (what === 'press')", "else if (what === 'script') await page.evaluate(value);\n      else if (what === 'click-only') await page.click(value);\n      else if (what === 'wait') await page.waitForTimeout(value);\n      else if (what === 'press')")


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class MadePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.folder.cleanup)
        cls.got = driven(STEPS, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES), cls.folder.name, json.dumps(CASES))

    def test_the_open_document_and_the_next_say_it_only_after_a_key_or_a_click(self):
        for name, expected in EXPECTED.items():
            with self.subTest(name):
                measured = self.got[name]['documents']
                self.assertEqual(len(measured), 2)
                for number, document in enumerate(measured):
                    where = f'{name}, document {number}: {document["focus"]} {listed(document["sweeps"])}'
                    self.assertEqual(document['errors'], [], where)
                    self.assertTrue(document['focus'], where)
                    self.assertEqual('visited' in json.dumps(document['focus']), expected, where)


class WhatGivesAGesture(unittest.TestCase):
    def test_a_key_or_a_press_and_not_escape_or_a_modifier(self):
        self.assertEqual([gives_gesture({'e': 'keydown', 'key': key}) for key in ('Tab', 'r', 'Enter', 'Escape', 'Shift', 'Control', 'Alt', 'Meta')], [True, True, True, False, False, False, False, False])
        self.assertTrue(gives_gesture({'e': 'activated'}))
        self.assertFalse(gives_gesture({'e': 'focusin'}))

    def test_it_lasts_five_seconds(self):
        links = started()
        with mock.patch.object(visited_links.time, 'monotonic', side_effect=[100.0, 105.0, 105.1]):
            links.acted(PAGE)
            self.assertTrue(links.had_gesture(PAGE))
            self.assertFalse(links.had_gesture(PAGE))

    def test_a_page_that_had_none_or_that_closed_has_none(self):
        links = started()
        self.assertFalse(links.had_gesture(PAGE))
        links.acted(PAGE); links.closed(PAGE)
        self.assertFalse(links.had_gesture(PAGE))


class TheNextDocument(unittest.TestCase):
    def test_it_has_no_gesture_of_the_one_before(self):
        links = started(); links.acted(PAGE); loaded(links, SITE + '/next')
        self.assertFalse(links.had_gesture(PAGE))

    def test_a_frame_that_loads_takes_none_from_its_page(self):
        links = started(); links.acted(PAGE); loaded(links, OTHER + '/', frame='f', origin=OTHER)
        self.assertTrue(links.had_gesture(PAGE))


class TheOpenDocument(unittest.TestCase):
    def test_it_knows_the_entry_of_a_call_with_a_gesture_and_the_answer_says_whether_that_is_new(self):
        links = started()
        self.assertTrue(links.gesture(links.moved_within(PAGE, PAGE, HOME), True))
        self.assertEqual(visited(links, HOME), [HOME])
        self.assertFalse(links.gesture(links.moved_within(PAGE, PAGE, HOME), True))

    def test_it_knows_one_that_was_entered_before_without_being_known_to_it(self):
        links = started(); links.moved_within(PAGE, PAGE, HOME + 'x'); links.moved_within(PAGE, PAGE, HOME)
        self.assertEqual(visited(links, HOME), [])
        self.assertTrue(links.gesture(links.moved_within(PAGE, PAGE, HOME), True))
        self.assertEqual(visited(links, HOME), [HOME])

    def test_a_frame_of_another_origin_knows_its_own_address_as_a_link_of_its_own_site(self):
        links = started(); loaded(links, OTHER + '/', frame='f', origin=OTHER)
        links.gesture(links.moved_within(PAGE, 'f', OTHER + '/'), True)
        self.assertTrue(links.accounts['c1'].knows(OTHER + '/', OTHER, OTHER, 0))

    def test_without_one_nothing_changes(self):
        links = started()
        self.assertFalse(links.gesture(links.moved_within(PAGE, PAGE, HOME), False))
        self.assertEqual(visited(links, HOME), [])


class TheRuntimesConnection(unittest.TestCase):
    def setUp(self):
        self.c = reader(); self.c.installed = {PAGE}; self.c.target_of = {'s': PAGE}; self.c.page_numbers = {}
        self.c.visited_links.attached(PAGE, 'c1')
        self.c._handle(told('Page.frameNavigated', frame={'id': PAGE, 'url': HOME, 'securityOrigin': SITE}))
        self.wanted = []; self.c._want = lambda session, why: self.wanted.append(why)
        self.handed = []; self.c.on_event = self.handed.append

    def heard(self, payload, session='s'): self.c._handle(told('Runtime.bindingCalled', session, name='__ae', payload=json.dumps(payload)))

    def call(self, before_the_answer=()):
        self.c._handle(told('Page.navigatedWithinDocument', frameId=PAGE, url=HOME))
        asked = self.c.ws.sent[-1]
        for payload in before_the_answer: self.heard(payload)
        self.c._handle({'id': asked['id'], 'result': {'result': {'value': True}}})
        return visited(self.c.visited_links, HOME)

    def test_the_browser_s_yes_does_not_count_with_nothing_heard(self):
        self.assertEqual(self.call(), [])
        self.assertNotIn('visited', self.wanted)

    def test_nor_for_a_key_heard_after_the_call(self):
        self.assertEqual(self.call([{'e': 'keydown', 'key': 'Tab'}]), [])

    def test_a_key_before_the_call_makes_it_count_and_the_page_is_read_again(self):
        self.heard({'e': 'keydown', 'key': 'Tab'})
        self.assertEqual(self.call(), [HOME])
        self.assertEqual(self.wanted.count('visited'), 1)

    def test_a_press_counts_and_is_no_event_of_the_page_s(self):
        self.heard({'e': 'activated'})
        self.assertEqual((self.handed, self.wanted), ([], []))
        self.assertEqual(self.call(), [HOME])

    def test_a_key_of_a_frame_of_another_site_is_the_page_s(self):
        self.c.frames = {'f': {'page': 's', 'id': 'oopif', 'number': 1}}
        self.heard({'e': 'keydown', 'key': 'Tab'}, 'f')
        self.assertEqual(self.call(), [HOME])


if __name__ == '__main__': unittest.main()
