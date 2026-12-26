"""A11-645: what the reading records of where a focus move's element was, and of the page it was on, for the table of units (agreement/units). Both are diagnostics of agreement mode: nothing that is said reads them.

The predictor runs on the stand-ins of `test_node_loss.py`, over made-up trees; the recorded session, which needs NVDA, is skipped without it. The page script runs in node, over a made-up DOM."""
import gzip, json, os, shutil, subprocess, unittest

import axtree
import page_script
from predictor import off_screen, trees
from test_cdp import reader
from test_lost_events import Predicting, focused, page_tree
from test_node_loss import node
from test_replay import HAVE, replay

VIEWPORT = {'pageX': 0, 'pageY': 0, 'clientWidth': 1000, 'clientHeight': 700}


class Geometry(Predicting):
    """A link below the window: `see` reads a tree that has it at `top`, with the page scrolled to `scrolled`."""
    report_focus = True

    def setUp(self):
        super().setUp()
        self.predictor.report_focus = self.report_focus
        self.told = []      # what `speak` was given beside what is said, one for each focus move
        self.predictor.speak = self.say

    def say(self, cause, t, page, node, action, report=False, tree_at=None, **further):
        if cause != 'focus': return None
        self.told.append(further)
        return {'kind': 'speech', 'cause': cause, 't': t}

    def see(self, t, top, scrolled, offscreen, other=None, **extra):
        snap = page_tree(t)
        link = node(7, 'link', 'Fees', htmlTag='a', backendId=7, **{'location': {'left': 10, 'top': top, 'width': 80, 'height': 20}, **extra})
        link['state'] = {'offscreen': True} if offscreen else {}
        snap['nodes'].append(link); snap['nodes'][0]['childrenIx'].append(7)
        if other is not None:      # a second node that comes into the window as the page scrolls
            second = node(8, 'link', 'More', htmlTag='a', backendId=8); second['state'] = {'offscreen': True} if other else {}
            snap['nodes'].append(second); snap['nodes'][0]['childrenIx'].append(8)
        self.predictor.on_snapshot(dict(snap, viewport=dict(VIEWPORT, pageY=scrolled)))

    def moved(self, **extra):
        self.hear(focused(50, 'Fees', 7, **extra))


class AMoveThatTheBrowserScrolledTo(Geometry):
    def setUp(self):
        super().setUp()
        self.see(1, top=900, scrolled=0, offscreen=True)
        self.moved()
        self.see(60, top=900, scrolled=0, offscreen=True)
        self.see(200, top=900, scrolled=700, offscreen=False)
        self.see(300, top=900, scrolled=700, offscreen=False)      # the page had come to rest at 200
        self.geometry = self.told[0]['diagnostics']['focusGeometry']

    def test_the_element_was_off_the_screen_at_the_press_and_on_it_after(self):
        self.assertEqual((self.geometry['before']['offscreen'], self.geometry['after']['offscreen']), (True, False))

    def test_the_scroll_between_the_two_trees_is_700(self):
        self.assertEqual(self.geometry['after']['viewport']['pageY'] - self.geometry['before']['viewport']['pageY'], 700)

    def test_each_side_holds_the_box_the_viewport_and_the_time_of_its_tree(self):
        self.assertEqual(self.geometry['before'], {'location': {'left': 10, 'top': 900, 'width': 80, 'height': 20}, 'offscreen': True, 'clippedBy': None, 'clippedShut': None, 'viewport': VIEWPORT, 'treeAt': 1})
        self.assertEqual(self.geometry['after']['treeAt'], 200)      # the first tree 100 ms after the move, not the one 10 ms after it

    def test_it_says_what_the_runtime_decided(self):
        self.assertIs(self.geometry['staysOffScreen'], False)


class AMoveOfOtherKinds(Geometry):
    def test_a_clipped_node_says_what_clips_it_on_both_sides(self):
        self.see(1, top=300, scrolled=0, offscreen=False, clippedBy=3, clippedShut=True)
        self.moved()
        self.see(200, top=300, scrolled=0, offscreen=False, clippedBy=3, clippedShut=True)
        geometry = self.told[0]['diagnostics']['focusGeometry']
        self.assertEqual([(side['clippedBy'], side['clippedShut']) for side in (geometry['before'], geometry['after'])], [(3, True), (3, True)])
        self.assertIs(geometry['staysOffScreen'], True)

    def test_a_point_that_is_off_screen_in_both_trees_stays_so_whatever_the_page_scrolled(self):
        for width, height, stays in ((0, 0, True), (0, 19, False), (20, 0, False)):
            with self.subTest(width=width, height=height):
                self.told.clear(); self.setUp()
                self.see(1, top=300, scrolled=0, offscreen=True, other=True, location={'left': 10, 'top': 300, 'width': width, 'height': height})
                self.moved()
                self.see(200, top=300, scrolled=435, offscreen=True, other=False, location={'left': 10, 'top': 300, 'width': width, 'height': height})
                self.see(300, top=300, scrolled=435, offscreen=True, other=False, location={'left': 10, 'top': 300, 'width': width, 'height': height})
                self.assertIs(self.told[0]['diagnostics']['focusGeometry']['staysOffScreen'], stays)

    def test_a_page_still_scrolling_is_waited_for_and_what_it_comes_to_decides(self):
        """18111 scrolls smoothly toward the element: a tree read half way shows it off the screen and one read at rest shows it on. Which of them the move was told from was the host's load (A11-740)."""
        self.see(1, top=2155, scrolled=0, offscreen=True)
        self.moved()
        self.see(150, top=2155, scrolled=336, offscreen=True)      # half way
        self.see(450, top=2155, scrolled=1600, offscreen=False)      # the scroll has come far enough, and the page is not known to be at rest
        self.assertEqual(self.told, [], 'the move waits: the page is not at rest in any tree yet')
        self.see(700, top=2155, scrolled=1600, offscreen=False)      # the same place as the tree before: at rest
        self.assertEqual(self.told[0]['diagnostics']['focusGeometry']['after']['treeAt'], 450)
        self.assertIs(self.told[0]['diagnostics']['focusGeometry']['staysOffScreen'], False)

    def test_a_page_that_never_comes_to_rest_is_taken_from_its_last_tree_after_the_limit(self):
        self.see(1, top=2155, scrolled=0, offscreen=True)
        self.moved()
        self.see(150, top=2155, scrolled=300, offscreen=True)
        self.see(900, top=2155, scrolled=900, offscreen=True)
        self.assertEqual(self.told, [])
        self.see(1700, top=2155, scrolled=1500, offscreen=False)      # more than SCROLL_LIMIT_MS after the move
        self.assertEqual(self.told[0]['diagnostics']['focusGeometry']['after']['treeAt'], 1700)

    def test_an_element_on_the_screen_is_told_at_once_and_has_no_tree_after(self):
        self.see(1, top=300, scrolled=0, offscreen=False)
        self.moved()
        self.see(60, top=300, scrolled=0, offscreen=False)
        self.assertIsNone(self.told[0]['diagnostics']['focusGeometry']['after'])

    def test_a_tree_recorded_without_a_viewport_has_none(self):
        self.assertIsNone(self.predictor_geometry(page_tree(1))['viewport'])

    def predictor_geometry(self, snap):
        snap['nodes'].append(node(7, 'link', 'Fees'))
        return off_screen.geometry_in(snap, 7)


class AUsersRun(Geometry):
    report_focus = False

    def test_no_geometry_is_taken(self):
        self.see(1, top=900, scrolled=0, offscreen=True)
        self.moved()
        self.see(200, top=900, scrolled=700, offscreen=False)
        self.see(300, top=900, scrolled=700, offscreen=False)
        self.assertEqual(self.told, [{}])


class AskingThePage(unittest.TestCase):
    """cdp.py asks once for each document, only of a loaded tree, and only after the tree is handed on."""
    def setUp(self):
        self.cdp = reader(); self.cdp.facts_asked = {}; self.done = []; self.answers = []
        self.cdp.on_facts = lambda body: self.done.append(body)
        def post(method, params, session, then=None):
            self.done.append(f'asked {session}'); self.answers.append(then)
        self.cdp._post = post

    def ask(self, uid, loaded=True): self.cdp._ask_page_facts('s', {'nodes': [{'uid': uid, 'docLoaded': loaded}]}, {'t': 5, 'page': 1, 'url': 'http://x/'})

    def answer(self, value): self.answers[-1]({'result': {'result': {'value': value}}} if value else {'error': {'message': 'closing'}})

    def test_the_tree_is_handed_on_before_the_page_is_asked_and_no_answer_is_waited_for(self):
        self.cdp.target_of = {'s': 'target'}; self.cdp.on_tree = lambda snap: self.done.append(f"tree {'pageFacts' in snap}")
        self.cdp._read = lambda *a: {'nodes': [{'uid': 1, 'docLoaded': True}, {}], 'url': 'http://x/'}
        self.cdp._serve('s', set())
        self.assertEqual(self.done, ['tree False', 'asked s'])

    def test_the_answer_is_told_with_the_trees_page_and_time(self):
        self.ask(1); self.answer({'consentVendor': 'Didomi'})
        self.assertEqual(self.done, ['asked s', {'consentVendor': 'Didomi', 't': 5, 'page': 1, 'url': 'http://x/'}])

    def test_each_document_is_asked_once(self):
        self.ask(1); self.ask(1); self.ask(2)
        self.assertEqual(self.done, ['asked s', 'asked s'])

    def test_a_document_that_has_not_loaded_is_not_asked(self):
        self.ask(1, loaded=False)
        self.assertEqual(self.done, [])

    def test_a_page_that_does_not_answer_is_asked_again(self):
        self.ask(1); self.answer(None); self.ask(1); self.answer({'consentVendor': None})
        self.assertEqual(self.done, ['asked s', 'asked s', {'consentVendor': None, 't': 5, 'page': 1, 'url': 'http://x/'}])


class SweepingTheSameTreeOnce(unittest.TestCase):
    """The viewport a tree now holds is no part of what a walk reads: a page that scrolled, with nothing told of it in its nodes, is the tree it was (in a user's run too)."""
    def test_two_trees_that_differ_in_the_viewport_alone_have_one_digest(self):
        here, scrolled = dict(page_tree(1), viewport=VIEWPORT), dict(page_tree(2), viewport=dict(VIEWPORT, pageY=40))
        self.assertEqual(trees.tree_digest(here), trees.tree_digest(scrolled))


class TheViewportOfATree(unittest.TestCase):
    def test_a_converted_tree_keeps_the_viewport_it_was_converted_with(self):
        with gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
        self.assertEqual(axtree.Converter().convert(raw)['viewport'], raw['viewport'])


# A made-up page: `scroll-behavior` by element, whether the browser has no preference for reduced motion, and the selectors that find something.
A_PAGE = r"""
const made = JSON.parse(process.argv[2]);
const html = {tag: 'html'}, body = {tag: 'body'};
globalThis.document = {documentElement: html, scrollingElement: html, body, querySelector: selector => selector.split(', ').some(one => made.has.includes(one)) ? {} : null};
globalThis.matchMedia = query => ({matches: made.noPreference && query === '(prefers-reduced-motion: no-preference)'});
globalThis.getComputedStyle = el => ({scrollBehavior: el.tag === 'html' && made.smoothWithoutPreference ? (made.noPreference ? 'smooth' : 'auto') : made[el.tag] || 'auto'});
globalThis.innerWidth = 1000; globalThis.innerHeight = 700;
console.log(JSON.stringify(eval(process.argv[1])));
"""


def facts_of(**made):
    page = {'has': [], 'noPreference': True, **made}
    out = subprocess.run(['node', '-e', A_PAGE, page_script.PAGE_FACTS_JS, json.dumps(page)], capture_output=True, text=True, timeout=60)
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class ThePageScript(unittest.TestCase):
    def test_smooth_on_html_is_the_documents(self):
        found = facts_of(html='smooth')
        self.assertEqual((found['scrollBehavior'], found['scrollBehaviorHtml'], found['scrollBehaviorBody']), ('smooth', 'smooth', 'auto'))

    def test_smooth_only_under_no_preference_is_smooth_where_there_is_none(self):
        self.assertEqual([facts_of(smoothWithoutPreference=True, noPreference=each)['scrollBehavior'] for each in (True, False)], ['smooth', 'auto'])
        self.assertEqual(facts_of(noPreference=False)['reducedMotionNoPreference'], False)

    def test_a_onetrust_container_names_it(self):
        self.assertEqual(facts_of(has=['#onetrust-banner-sdk'])['consentVendor'], 'OneTrust')

    def test_a_page_with_none_has_none(self):
        self.assertIsNone(facts_of()['consentVendor'])

    def test_the_viewport_is_the_windows(self):
        found = facts_of()
        self.assertEqual((found['viewportWidth'], found['viewportHeight']), (1000, 700))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ARecordedSession(unittest.TestCase):
    """The same session, as a user's run has it and as an agreement run does: what is said does not change."""
    def speech(self, *flags):
        return [r for r in replay('devtools-tab-order', '--no-sweeps', *flags)['records'] if r['kind'] == 'speech']

    def test_the_same_words_are_said_with_and_without(self):
        words = lambda records: [(r['cause'], r['t'], r['text'], r['utterances']) for r in records]
        self.assertEqual(words(self.speech()), words(self.speech('--report-focus')))

    def test_only_an_agreement_run_has_the_geometry_on_its_focus_moves(self):
        self.assertFalse(any('focusGeometry' in r for r in self.speech()))
        moves = [r for r in self.speech('--report-focus') if r['cause'] == 'focus']
        self.assertTrue(moves)
        self.assertEqual({'focusGeometry' in r for r in moves}, {True})
        self.assertTrue(any((r['focusGeometry']['before'] or {}).get('location') for r in moves))      # a move with no tree in force when it moved has no 'before'


if __name__ == '__main__': unittest.main()
