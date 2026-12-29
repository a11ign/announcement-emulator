"""A11-797: NVDA's first Tab in browse mode starts from its caret, and not from the browser's focus (`_tabOverride`, browseMode.py:1844-1893).

NVDA does not send that Tab on to the browser where the caret is not in the focused node: it focuses the next focusable node after the caret itself. On a page whose caret stands at the top, the browser's first stop is the skip
link and NVDA's is the node after it. The predictor asks the buffer's own `_tabOverride` at the key, and tells the target where the browser's focus move for that Tab arrives (`Predictor.tab_override`).

Real NVDA runs here, in the emulator's virtualenv (as test_a11_791_document_end.py does), on small pages of our own that are shaped like the pages of A11-791's pattern table (ADR 0021: never a third party's page). Each scenario
is a list of trees and of the events of the page; what comes back is what the predictor told, in order."""
import json, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

RUN = """import json, sys
sys.path.insert(0, '.')
from predictor.predictor import Predictor
scenario = json.load(open(sys.argv[1]))
records = []
if scenario.get('noOverride'): Predictor.tab_from_the_caret = lambda self, page, event: None      # the predictor as it was before A11-797, for what must not change
predictor = Predictor(records.append, sweeps=False, report_focus=scenario.get('reportFocus', False))
if scenario.get('released'): predictor.release_tab = lambda hold, backend, followed=None: records.append({'kind': 'released', 'hold': hold})      # A11-1084: when a held Tab is let go
for kind, body in scenario['feed']:
    if kind == 'snap': predictor.on_snapshot(body)
    elif kind == 'settle': predictor.settle_events(body)
    elif kind == 'focus mode by hand':      # NVDA+Space, as globalCommands.py `script_toggleVirtualBufferPassThrough` sets the two
        def toggle(): predictor.doc.b.passThrough = True; predictor.doc.b.disableAutoPassThrough = True
        predictor.muted(toggle)
        from predictor.tabs import KeyOfTheTest
        KeyOfTheTest.send = lambda self: records.append({'kind': 'sent on'})      # NVDA's script sent the key on to the page
    else: predictor.on_page_event(body)
records.append({'kind': 'finishing'})
predictor.finish()
print(json.dumps(records))"""

URL = 'http://pages.test/p'


def node(ix, role, name='', kids=(), focusable=False, **extra):
    state = {'focusable': True} if focusable else {}
    state.update(extra.pop('state', {}))
    if role == 'link': state['linked'] = True
    return {'ix': ix, 'uid': 100 + ix, 'role': role, 'name': name, 'childrenIx': list(kids), 'state': state, 'backendId': 10 + ix, 'depth': 1,
            'htmlTag': {'link': 'a', 'paragraph': 'p', 'banner': 'header', 'textField': 'input'}.get(role, 'div'), 'value': '', 'indexInParent': ix - 1, 'standardActions': ['doDefault'], 'hasPopup': '',
            'defaultActionVerb': 'jump' if role == 'link' else 'clickAncestor', 'location': {'left': 0, 'top': 20 * ix, 'width': 100, 'height': 18}, **({'url': 'http://other.test/' + name} if role == 'link' else {}), **extra}


def text(ix, words): return node(ix, 'staticText', words)


def page(*body, t=100, focus=0, ms=5):
    """A loaded document of the nodes `body` (each a node and the text that goes with it, flat under the document), the browser's focus on the node with ix `focus`."""
    nodes = [node(0, 'rootWebArea', 'Test page', kids=[n['ix'] for n in body], htmlTag='#document', depth=0, url=URL, docUrl=URL, docTitle='Test page', docLoaded=True, backendId=1)]
    nodes += [dict(n, state=dict(n['state'], **({'focused': True} if n['ix'] == focus and focus else {}))) for n in body]
    return {'nodes': nodes, 'focusIx': focus, 'sel': None, 'url': URL, 'title': 'Test page', 't': t, 'ms': ms, 'page': 1, 'viewport': {'pageX': 0, 'pageY': 0, 'clientWidth': 900, 'clientHeight': 600}}


def focusin(ix, t): return {'e': 'focusin', 't': t, 'page': 1, 'url': URL, 'pageUrl': URL, 'backendNodeId': 10 + ix, 'tag': 'a', 'names': []}
def tab(t, shift=False, key='Tab'): return {'e': 'keydown', 't': t, 'page': 1, 'url': URL, 'pageUrl': URL, 'key': key, 'shift': shift, 'at': {'editable': False}}


def run(*feed, **options):
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f: json.dump({'feed': [list(x) for x in feed], **options}, f); path = f.name
    try:
        out = subprocess.run([str(PYTHON), '-I', '-c', RUN, path], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    finally: os.unlink(path)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout.splitlines()[-1])


def stops(records): return [r['text'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']
def told(records): return [(r['node']['uid'] - 100, r['text']) for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']
def lost(records): return [(r['event'], r['cause']) for r in records if r['kind'] == 'lost']


def skip_then_links():
    return (node(1, 'link', 'Skip to content', focusable=True), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Wind', focusable=True))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheFirstTab(unittest.TestCase):
    def test_a_skip_link_is_stepped_over_and_the_node_after_it_is_the_first_stop_told_once(self):
        """18117, 18122, 18144, 18145: the browser's Tab lands on the skip link; NVDA's, from the caret at the top, on the next link. The browser's own Tab after it reaches that link, which is not a second stop; the third follows."""
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=300)),
                      ('page', tab(400)), ('page', focusin(2, 401)), ('snap', page(*body, focus=2, t=500)),
                      ('page', tab(600)), ('page', focusin(3, 601)), ('snap', page(*body, focus=3, t=700)))
        self.assertEqual(stops(records), ['Tides, link', 'Wind, link'])
        self.assertEqual(lost(records), [])

    def test_a_target_that_the_tree_has_off_screen_is_told_off_screen(self):
        """18117, 18146: the browser's focus never reaches the target, so no `focusin` of it says whether it could scroll there; the fleet says `off screen`, as the trees around the move do where the page did not scroll (`stays_off_screen`)."""
        body = (node(1, 'link', 'Skip to content', focusable=True), node(2, 'link', 'Tides', focusable=True, state={'offscreen': True}))
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=300)), ('snap', page(*body, focus=1, t=3000)), reportFocus=True)
        self.assertEqual([r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus'], ['Tides, link, focused, linked, off screen'])

    def test_a_banner_that_takes_a_tabindex_of_minus_one_is_the_first_stop_and_the_link_the_browser_reaches_next_follows(self):
        """18111: `focusable` is the focusable state, and a node with `tabindex="-1"` has it (gecko_ia2.py:485). The browser's Tab skips the banner."""
        body = (node(1, 'link', 'Skip to content', focusable=True), node(2, 'banner', 'Site', focusable=True), node(3, 'link', 'Tides', focusable=True))
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=300)),
                      ('page', tab(400)), ('page', focusin(3, 401)), ('snap', page(*body, focus=3, t=500)))
        self.assertEqual(stops(records), ['Site, banner landmark', 'Tides, link'])

    def test_a_focusable_paragraph_that_holds_the_first_link_is_told_and_then_the_link_the_browser_reaches(self):
        """18142: the first node after the caret is the paragraph, and the browser's Tab goes to the link inside it, which is after the target in the tree."""
        body = (text(1, 'Harbour weather'), node(2, 'paragraph', '', kids=[3, 4], focusable=True), text(3, 'We use cookies, see our '), node(4, 'link', 'privacy notice', focusable=True))
        def nested(**at):
            tree = page(*body, **at); tree['nodes'][0]['childrenIx'] = [1, 2]      # 3 and 4 are the paragraph's
            for n in tree['nodes'][3:]: n['depth'] = 2
            return tree
        records = run(('snap', nested()), ('page', tab(200)), ('page', focusin(4, 201)), ('snap', nested(focus=4, t=300)), reportFocus=True)
        self.assertEqual([ix for ix, words in told(records)], [2, 4])
        self.assertEqual(stops(records)[1], 'privacy notice, link')
        self.assertEqual(next(r for r in records if r['kind'] == 'speech' and r['cause'] == 'focus')['repeatFocus'], 'We use cookies, see our privacy notice, paragraph, focused')      # NVDA+Tab says the name, which Blink makes of what it holds once it has the focus

    def test_a_landmark_told_in_the_browsers_place_is_not_named_from_what_it_holds(self):
        """Blink makes no name from contents for a `main`, focused or not."""
        body = (node(1, 'link', 'Skip to content', focusable=True), node(2, 'main', '', focusable=True), text(3, 'Harbour weather'), node(4, 'link', 'Tides', focusable=True))
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=300)), reportFocus=True)
        self.assertNotIn('Harbour weather', next(r for r in records if r['kind'] == 'speech' and r['cause'] == 'focus')['repeatFocus'])

    def test_text_before_the_first_link_leaves_the_browsers_stop_as_it_is(self):
        """18158: the first focusable after the caret is the browser's own first stop."""
        body = (text(1, 'Welcome'), node(2, 'link', 'Tides', focusable=True))
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(2, 201)), ('snap', page(*body, focus=2, t=300)))
        self.assertEqual(stops(records), ['Tides, link'])
        self.assertEqual(lost(records), [])


def settled(*feed, **options): return run(*feed, ('settle', 10), **options)
def without_times(records): return [{k: v for k, v in r.items() if k != 'ms'} for r in records]


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WhereNothingChanges(unittest.TestCase):
    def test_a_field_that_has_the_focus_on_load_is_not_overridden(self):
        """18150, caret == focus: NVDA's caret was moved by the focus (`_lastCaretMoveWasFocus`), so its Tab goes on to the browser. The records are those of the predictor without the override."""
        body = (node(1, 'textField', 'User name', focusable=True), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Wind', focusable=True))
        feed = (('snap', page(*body, focus=1)), ('page', focusin(1, 50)), ('snap', page(*body, focus=1, t=60)), ('page', tab(200)), ('page', focusin(2, 201)), ('snap', page(*body, focus=2, t=300)), ('page', tab(400)), ('page', focusin(3, 401)), ('snap', page(*body, focus=3, t=500)))
        now, before = run(*feed), run(*feed, noOverride=True)
        self.assertEqual([words for ix, words in told(now)], ['User name, edit, blank', 'Tides, link', 'Wind, link'])
        self.assertEqual(without_times(now), without_times(before))

    def test_text_before_the_first_link_gives_the_records_of_the_predictor_without_the_override(self):
        body = (text(1, 'Welcome'), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Wind', focusable=True))
        feed = (('snap', page(*body)), ('page', tab(200)), ('page', focusin(2, 201)), ('snap', page(*body, focus=2, t=300)), ('page', tab(400)), ('page', focusin(3, 401)), ('snap', page(*body, focus=3, t=500)))
        self.assertEqual(without_times(run(*feed)), without_times(run(*feed, noOverride=True)))

    def test_shift_tab_first_with_nothing_focusable_before_the_caret_is_the_browsers_stop(self):
        body = (text(1, 'Welcome'), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Wind', focusable=True))
        records = run(('snap', page(*body)), ('page', tab(200, shift=True)), ('page', focusin(3, 201)), ('snap', page(*body, focus=3, t=300)))
        self.assertEqual(stops(records), ['Wind, link'])

    def test_a_second_tab_after_an_override_goes_where_the_browser_does(self):
        body = skip_then_links() + (node(4, 'link', 'Waves', focusable=True),)
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=250)),
                      ('page', tab(300)), ('page', focusin(2, 301)), ('snap', page(*body, focus=2, t=350)),
                      ('page', tab(400)), ('page', focusin(3, 401)), ('snap', page(*body, focus=3, t=450)),
                      ('page', tab(500)), ('page', focusin(4, 501)), ('snap', page(*body, focus=4, t=550)))
        self.assertEqual(stops(records), ['Tides, link', 'Wind, link', 'Waves, link'])
        self.assertEqual(lost(records), [])

    def test_a_tab_that_moved_no_focus_does_not_rewrite_a_focus_move_long_after_it(self):
        body = skip_then_links()
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 5000)), ('snap', page(*body, focus=1, t=5100)))
        self.assertEqual(stops(records), ['Skip to content, link'])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WhenTheTreeComesBeforeTheEvents(unittest.TestCase):
    def test_a_tree_read_for_a_mutation_before_the_focusin_and_the_key_does_not_tell_the_skip_link_first(self):
        """18106, 18111, 18122: the tree that has the skip link focused is read before the page's `focusin` and keydown reach the predictor (it was read for a `mutation`), and the key is of the time before it."""
        body = skip_then_links()
        records = settled(('snap', page(*body)), ('snap', page(*body, focus=1, t=150)), ('page', tab(120)), ('page', focusin(1, 121)))
        self.assertEqual(stops(records), ['Tides, link'])
        self.assertEqual(lost(records), [])

    def test_a_focus_that_no_event_ever_answers_is_told_at_the_end(self):
        """An older recording, the extension: the tree's own focus is told, and not lost."""
        body = skip_then_links()
        records = run(('snap', page(*body)), ('snap', page(*body, focus=1, t=150)))
        self.assertEqual(stops(records), ['Skip to content, link'])
        self.assertEqual(lost(records), [])

    def test_a_focus_that_no_event_answers_is_told_at_the_next_tree_after_the_hold(self):
        body = skip_then_links()
        records = run(('snap', page(*body)), ('snap', page(*body, focus=1, t=150)), ('snap', page(*body, focus=1, t=150 + 500)))
        self.assertEqual(stops(records), ['Skip to content, link'])

    def test_a_focus_that_no_event_answers_is_told_when_the_runtime_settles(self):
        body = skip_then_links()
        records = run(('snap', page(*body)), ('snap', page(*body, focus=1, t=150)), ('settle', 10))
        self.assertEqual(stops(records), ['Skip to content, link'])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WhenTheTestActsOnTheBrowsersFocus(unittest.TestCase):
    def feed(self, key):
        body = skip_then_links()
        return run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('snap', page(*body, focus=1, t=300)), ('page', tab(400, key=key)), ('snap', page(*body, focus=1, t=500)))

    def test_enter_tells_the_stop_the_browser_is_on_and_then_handles_the_key(self):
        records = self.feed('Enter')
        self.assertEqual(stops(records), ['Tides, link', 'Skip to content, link'])
        self.assertEqual(lost(records), [])

    def test_a_printable_key_does_the_same(self):
        self.assertEqual(stops(self.feed('a')), ['Tides, link', 'Skip to content, link'])

    def test_escape_and_a_modifier_do_not(self):
        for key in ('Escape', 'Shift', 'ArrowDown'):
            with self.subTest(key=key): self.assertEqual(stops(self.feed(key)), ['Tides, link'])


if __name__ == '__main__': unittest.main()
