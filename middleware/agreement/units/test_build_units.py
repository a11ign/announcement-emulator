"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

build_units.py and units_view.py on two passes made up for the purpose: a dev-loop out folder with three pages (one frozen), and a production exam's home with one live page and a reading that recorded no geometry."""
import base64, contextlib, io, json, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import build_units              # noqa: E402
import round2_records as r2     # noqa: E402
import units_view               # noqa: E402

FROZEN, ORDERED, DIALOGUE, LIVE = 'http://capture-host:18101/', 'https://ordered.example/', 'https://dialogue.example/', 'https://live.example/'
RING, ONCE, WALKED = 'https://ring.example/', 'https://once.example/', 'https://walked.example/'
BUILD, READING, BIND = '160.0.8195.19', 'devtools-linux', '192.0.2.9'
HOME, FEES, FEES_OFF, NEWS, EXTRA = 'Home, link, focused', 'Fees, link, focused', 'Fees, link, focused, off screen', 'News, link, focused, off screen', 'Extra, link, focused'


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def viewport(scrolled): return {'pageX': 0, 'pageY': scrolled, 'clientWidth': 1000, 'clientHeight': 700}


def side(top, scrolled, offscreen):
    return {'location': {'left': 10, 'top': top, 'width': 80, 'height': 20}, 'offscreen': offscreen, 'clippedBy': None, 'clippedShut': None, 'viewport': viewport(scrolled), 'treeAtMs': 1}


def focus(text, **extra): return {'cause': 'focus', 'text': text, 'utterances': [text], **extra}


SCROLLED_IN = {'focusGeometry': {'before': side(900, 0, True), 'after': side(900, 700, False), 'staysOffScreen': False}}
ON_SCREEN = {'focusGeometry': {'before': side(100, 0, False), 'after': None, 'staysOffScreen': False}}


def prediction(stops, title='Courses', field=None, typed='', headings=(), facts=None):
    speech = [{'cause': 'load', 'text': f'{title}, document', 'utterances': [f'{title}, document']}, *stops]
    if field: speech += [focus(field, **ON_SCREEN), {'cause': 'typed', 'text': typed, 'utterances': [typed]}]
    return {'predictedSpeech': speech, 'sweeps': [{'trigger': 'load', 'census': {'heading': 1}, 'lists': {'headings': list(headings)}}], **({'pageFacts': facts} if facts else {})}


def report(predictions):
    specs = [{'title': f'keyboard walk of {address}', 'tests': [{'results': [{'status': 'passed', 'attachments': [{'name': 'predicted-nvda-speech.json', 'body': base64.b64encode(json.dumps(made).encode()).decode()}]}]}]}
             for address, made in predictions.items()]
    return {'suites': [{'specs': specs}]}


def row(address, channel, i, expected, predicted, kind='fleet-vs-passive', ok=None, **extra):
    ok = expected == predicted if ok is None else ok
    return {'address': address, 'channel': channel, 'i': i, 'expected': expected, 'predicted': predicted, 'kind': kind, 'ok': ok, 'stable': True, 'class': 'agree' if ok else 'unexplained', **extra}


def make_round(scored, work, walks, rows):
    """One round's scores and measures: `walks` is {address: the fleet's Tab walk}, `rows` the measured rows of its one reading."""
    records = {r2.names_of(address)[0]: json.dumps({'status': 200, 'capture': {'structure': {}, 'transcript': [], 'interaction': {'focusOrder': walk}}}).encode() for address, walk in walks.items()}
    archive = r2.archive_of(records)
    os.makedirs(scored, exist_ok=True)
    with open(os.path.join(scored, r2.ARCHIVE), 'wb') as f: f.write(archive)
    with open(os.path.join(scored, r2.MANIFEST), 'w') as f: f.writelines([*(f'{r2.sha256(data)}  {name}\n' for name, data in records.items()), f'{r2.sha256(archive)}  {r2.ARCHIVE}\n'])
    write(os.path.join(scored, r2.PAGES), {'sample': [{'url': address} for address in walks]})
    write(os.path.join(scored, r2.RUNS), {'first': {'reading': READING, 'chromium': BUILD, 'run': 1, 'sweeps': {'noSweep': [], 'emptyLoad': []}, 'stops': {}, 'unfinished': []}})
    status = {address: {'bannerState': {'fleet': [{'state': 'none'}], 'passive': [{'state': 'open' if address == LIVE else 'none'}]}} for address in walks}
    misses = [{**{key: each[key] for key in ('address', 'channel', 'i', 'expected', 'predicted')}, 'cause': 'unexplained'} for each in rows if each['kind'] == 'fleet-vs-passive' and not each['ok']]
    write(os.path.join(scored, 'held-out', BUILD, READING, 'misses.json'), {'status': status, 'misses': misses})
    write(os.path.join(work, 'held-out', BUILD, READING, 'agreement.json'), {'status': status, 'rows': rows})


def dev_pass(root):
    """(out, readings) of a dev-loop pass."""
    out, readings = os.path.join(root, 'out'), os.path.join(root, 'readings')
    frozen_rows = [row(FROZEN, 'title', 0, 'courses', 'courses'),
                   row(FROZEN, 'stops', 0, HOME, HOME), row(FROZEN, 'stops', 1, FEES, FEES_OFF), row(FROZEN, 'stops', 2, NEWS, NEWS),
                   row(FROZEN, 'stops', 0, HOME, HOME, kind='fleet-vs-fleet'), row(FROZEN, 'stops', 1, FEES, FEES_OFF, kind='fleet-vs-fleet'), row(FROZEN, 'stops', 2, NEWS, NEWS, kind='fleet-vs-fleet'),
                   row(FROZEN, 'field', 0, 'Search, edit, blank', 'Search, edit, blank'), row(FROZEN, 'typed', 0, 'h', 'h'),
                   row(FROZEN, 'headings', 0, 'Courses, heading, level 1', 'Courses, heading, level 1'),
                   row(FROZEN, 'links', 0, 'Home', None, kind='page-state'), row(FROZEN, 'links', 1, 'Login', None, kind='outside-page'),
                   row(FROZEN, 'formFields', 0, 'Search, edit, blank', None, kind='unfinished-sweep')]
    ordered_rows = [row(ORDERED, 'stops', 0, 'Skip, link, focused', None), row(ORDERED, 'stops', 1, 'Menu, button, focused', 'Menu, button, focused'), row(ORDERED, 'stops', 2, 'Buy, button, focused', 'Buy, button, focused')]
    dialogue_rows = [row(DIALOGUE, 'stops', 0, 'Play, button, focused', 'Cookies, dialog, focused')]
    make_round(os.path.join(out, 'scored', 'frozen-pages'), os.path.join(out, 'work', 'frozen-pages'),
               {FROZEN: [HOME, FEES, NEWS], ORDERED: ['Skip, link, focused', 'Menu, button, focused', 'Buy, button, focused'], DIALOGUE: ['Play, button, focused']},
               frozen_rows + ordered_rows + dialogue_rows)
    facts = [{'url': FROZEN, 'scrollBehavior': 'smooth', 'scrollBehaviorHtml': 'smooth', 'scrollBehaviorBody': 'auto', 'reducedMotionNoPreference': True, 'viewportWidth': 1000, 'viewportHeight': 700, 'consentVendor': 'OneTrust'}]
    predictions = {FROZEN: prediction([focus(HOME, **ON_SCREEN), focus(FEES_OFF, **ON_SCREEN), focus(EXTRA), focus(NEWS, **SCROLLED_IN)], field='Search, edit, blank', typed='h', headings=['Courses, heading, level 1'], facts=facts),
                   ORDERED: prediction([focus('Menu, button, focused'), focus('Buy, button, focused'), focus('Skip, link, focused')]),
                   DIALOGUE: prediction([focus('Cookies, dialog, focused')])}
    write(os.path.join(readings, BUILD, 'report.json'), report(predictions))
    write(os.path.join(readings, BUILD, 'times.json'), {'reading': READING})
    return out, readings


def ring_pass(root):
    """(out, readings) of a pass of three made-up pages. RING's lap is A B C Skip A B C Skip A and Foresay's walk A B C A B C A. ONCE's lap is A B Skip C A and Foresay's A B C A: one skipped stop, not repeated. WALKED's lap is
    A B C Skip A B Skip C A and Foresay's A B C A B Skip C A: the control of its first Skip is one Foresay does say."""
    out, readings = os.path.join(root, 'out'), os.path.join(root, 'readings')
    link = lambda name: f'{name}, link, focused'
    def lap(address, names, kept):
        """The fleet's stops: the ones whose place in `kept` is a number agree, the others have no counterpart."""
        return [row(address, 'stops', i, link(name), None if i not in kept else link(name)) for i, name in enumerate(names)]
    ring, once, walked = ['A', 'B', 'C', 'Skip', 'A', 'B', 'C', 'Skip', 'A'], ['A', 'B', 'Skip', 'C', 'A'], ['A', 'B', 'C', 'Skip', 'A', 'B', 'Skip', 'C', 'A']
    rows = lap(RING, ring, {0, 1, 2, 4, 5, 6, 8}) + lap(ONCE, once, {0, 1, 3, 4}) + lap(WALKED, walked, {0, 1, 2, 4, 5, 6, 7, 8})
    make_round(os.path.join(out, 'scored', 'rings'), os.path.join(out, 'work', 'rings'), {RING: [link(n) for n in ring], ONCE: [link(n) for n in once], WALKED: [link(n) for n in walked]}, rows)
    heard = lambda names: prediction([focus(link(n)) for n in names])
    write(os.path.join(readings, BUILD, 'report.json'), report({RING: heard('ABCABCA'), ONCE: heard('ABCA'), WALKED: heard(['A', 'B', 'C', 'A', 'B', 'Skip', 'C', 'A'])}))
    write(os.path.join(readings, BUILD, 'times.json'), {'reading': READING})
    return out, readings


def exam_pass(root):
    """(home, readings) of a production exam: a side's `round` and `work` beside each other."""
    home = os.path.join(root, 'exam')
    make_round(os.path.join(home, 'score', 'live', 'round'), os.path.join(home, 'score', 'live', 'work'), {LIVE: [HOME]}, [row(LIVE, 'stops', 0, HOME, HOME)])
    write(os.path.join(home, 'readings', 'live', BUILD, 'report.json'), report({LIVE: prediction([focus(HOME)])}))
    return home, os.path.join(home, 'readings')


class Standing(unittest.TestCase):
    def test_a_unit_stands_where_the_scoring_aligned_it(self):
        import measure
        oracle, predicted = list('caca'), list('abbc')
        self.assertEqual(build_units.standing(oracle, predicted), {1: 0, 2: 3})
        self.assertEqual(measure.alignment(oracle, predicted)[0], [(1, 0), (2, 3)])


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.root = d.name
        write(os.path.join(self.root, 'frozen', 'serve.json'), {'bind': BIND})
        env = mock.patch.dict(os.environ, {'FROZEN_HOME': os.path.join(self.root, 'frozen')}); env.start(); self.addCleanup(env.stop)

    def units(self, out, readings):
        """{(address, channel, i): row} of what `build_units.py <out> <readings>` writes."""
        with contextlib.redirect_stdout(io.StringIO()): build_units.main([out, readings])
        with open(os.path.join(out, 'units', 'units.jsonl'), encoding='utf-8') as f: return {(u['address'], u['channel'], u['i']): u for u in map(json.loads, f)}


class ADevPass(Base):
    def setUp(self):
        super().setUp()
        self.out, self.readings = dev_pass(self.root)
        self.found = self.units(self.out, self.readings)

    def of(self, channel, i, *names, address=FROZEN): return [self.found[(address, channel, i)][name] for name in names]

    def test_every_unit_is_a_row_with_every_column_and_the_fleets_second_reading_is_no_unit(self):
        self.assertEqual(len(self.found), 14)
        self.assertEqual({tuple(u) for u in self.found.values()}, {build_units.COLUMNS})

    def test_a_stop_holds_what_each_side_said_and_where_it_stands(self):
        self.assertEqual(self.of('stops', 1, 'round', 'build', 'reading', 'port', 'stop_index', 'foresay_index', 'key'), ['frozen-pages', BUILD, READING, 18101, 1, 1, 'Tab'])
        self.assertEqual(self.of('stops', 1, 'fleet_text_1', 'fleet_text_2', 'fleet_agrees', 'foresay_text', 'same_control'), [FEES, FEES_OFF, False, FEES_OFF, True])
        self.assertEqual(self.of('stops', 1, 'verdict', 'in_figure', 'cause', 'class', 'whose'), ['miss', True, 'unexplained', 'unexplained, stops', 'foresay'])
        self.assertEqual(self.of('stops', 1, 'foresay_says_off_screen', 'fleet_says_off_screen'), [True, False])
        self.assertEqual(self.of('stops', 0, 'verdict', 'class', 'whose', 'fleet_agrees'), ['agree', 'agree', None, True])

    def test_a_stop_holds_the_element_at_the_press_and_after_it(self):
        self.assertEqual(self.of('stops', 2, 'before_top', 'before_offscreen', 'before_scroll_y', 'after_top', 'after_offscreen', 'after_scroll_y', 'scroll_dy'), [900, True, 0, 900, False, 700, 700])
        self.assertEqual(self.of('stops', 2, 'viewport_width', 'viewport_height', 'before_left', 'before_width', 'before_height', 'stays_off_screen'), [1000, 700, 10, 80, 20, False])
        self.assertEqual(self.of('stops', 1, 'before_top', 'after_top', 'scroll_dy'), [100, None, None])
        self.assertEqual(self.of('field', 0, 'before_top', 'key', 'stop_index', 'foresay_index'), [100, 'click', None, 0])

    def test_a_list_unit_a_typed_one_and_the_title_have_their_keys_and_no_element(self):
        self.assertEqual([self.of(channel, 0, 'key', 'foresay_index', 'before_top', 'fleet_agrees') for channel in ('headings', 'typed', 'title')],
                         [['h', 0, None, None], ['h', 0, None, None], ['load', 0, None, None]])

    def test_the_page_columns_are_on_every_unit_of_the_page(self):
        self.assertEqual(self.of('headings', 0, 'scroll_behavior', 'scroll_behavior_body', 'reduced_motion_no_preference', 'page_viewport_height', 'consent_vendor', 'banner_state'), ['smooth', 'auto', True, 700, 'OneTrust', 'none'])
        self.assertEqual(self.of('stops', 0, 'frozen_url'), [f'http://{BIND}:18101/'])
        self.assertEqual(self.of('stops', 1, 'port', 'frozen_url', 'scroll_behavior', address=ORDERED), [None, None, None])

    def test_the_page_columns_are_those_of_the_last_document_at_the_address(self):
        facts = [{'url': FROZEN, 'consentVendor': 'a check on the way'}, {'url': FROZEN, 'consentVendor': 'Didomi'}]
        self.assertEqual(build_units.page_columns(FROZEN, {'pageFacts': facts}, {}, BIND)['consent_vendor'], 'Didomi')

    def test_whose_each_unit_is(self):
        self.assertEqual(self.of('links', 0, 'verdict', 'in_figure', 'whose'), ['page-state', False, 'page state'])
        self.assertEqual(self.of('links', 1, 'verdict', 'whose'), ['outside-page', None])
        self.assertEqual(self.of('formFields', 0, 'verdict', 'in_figure'), ['unfinished-sweep', False])      # A11-712: the fleet's sweep of the list gave up; the unit is kept and is in no figure
        self.assertEqual(self.of('stops', 0, 'verdict', 'whose', address=DIALOGUE), ['miss', 'unknown'])
        self.assertEqual(self.of('stops', 2, 'verdict', 'foresay_index', 'whose'), ['agree', 3, 'walk start'])      # past the three Tabs the fleet pressed
        self.assertEqual(self.of('stops', 0, 'verdict', 'foresay_index', 'whose', address=ORDERED), ['miss', None, 'walk start'])      # the fleet's first stop, which Foresay meets later

    def test_a_report_that_is_not_the_one_scored_is_refused(self):
        write(os.path.join(self.readings, BUILD, 'report.json'), report({FROZEN: prediction([focus('Other, link, focused')])}))
        with self.assertRaisesRegex(SystemExit, 'not the one that was scored'): self.units(self.out, self.readings)

    def test_a_build_that_cannot_read_an_input_names_it_and_leaves_no_table(self):
        folder = os.path.join(self.out, 'units')
        for name in ('units.parquet', 'view-old.html'):
            with open(os.path.join(folder, name), 'w') as f: f.write('old')
        os.remove(os.path.join(self.readings, BUILD, 'report.json'))
        with self.assertRaisesRegex(SystemExit, 'cannot read .*report.json'): self.units(self.out, self.readings)
        self.assertEqual(os.listdir(folder), [])


class ARingTheTestsBrowserNeverFocuses(Base):
    def setUp(self):
        super().setUp()
        self.found = self.units(*ring_pass(self.root))

    def whose(self, address): return [self.found[(address, 'stops', i)]['whose'] for i in sorted(i for (a, c, i) in self.found if a == address and c == 'stops')]

    def test_every_time_the_ring_stop_comes_it_is_the_browsers(self):
        self.assertEqual(self.whose(RING), [None, None, None, 'browser', None, None, None, 'browser', None])

    def test_a_skipped_stop_that_is_not_repeated_is_foresays(self):
        self.assertEqual(self.whose(ONCE), [None, None, 'foresay', None, None])

    def test_a_ring_stop_whose_control_foresay_says_elsewhere_is_foresays(self):
        self.assertEqual(self.whose(WALKED), [None, None, None, 'foresay', None, None, None, None, None])

    def test_the_measure_is_as_it_was(self):
        self.assertEqual({(u['verdict'], u['in_figure'], u['class']) for (a, c, i), u in self.found.items() if a == RING and i == 3}, {('miss', True, 'unexplained, stops')})


class WhichControl(unittest.TestCase):
    def same(self, one, other): return build_units.control_of(one) == build_units.control_of(other)

    def test_a_state_more_or_less_is_the_same_control(self):
        self.assertTrue(self.same(FEES, FEES_OFF))
        self.assertTrue(self.same('visited, link, Fees', 'link, Fees'))

    def test_two_controls_with_no_name_to_read_off_are_told_apart(self):
        for one, other in (('link, focused', 'button, focused'), ('banner landmark', 'main landmark'), ('visited, link, Fees', 'visited, link, News')):
            self.assertFalse(self.same(one, other), (one, other))


class AnExamHome(Base):
    def test_a_side_is_a_round_and_a_reading_without_geometry_has_empty_columns(self):
        found = self.units(*exam_pass(self.root))[(LIVE, 'stops', 0)]
        self.assertEqual((found['round'], found['verdict'], found['foresay_index'], found['banner_state']), ('live', 'agree', 0, 'fleet none / foresay open'))
        self.assertEqual({found[name] for name in build_units.COLUMNS if name.startswith(('before_', 'after_', 'scroll_', 'viewport_', 'page_viewport_'))}, {None})


class TheView(Base):
    def page(self, out, readings):
        self.units(out, readings)
        with contextlib.redirect_stdout(io.StringIO()): units_view.main([out])
        with open(os.path.join(out, 'units', f'view-{BUILD}-{READING}.html'), encoding='utf-8') as f: return f.read()

    def setUp(self):
        super().setUp()
        self.html = self.page(*dev_pass(self.root))

    def test_a_miss_is_a_row_with_the_two_sides_and_their_differing_words_marked(self):
        self.assertIn(f'<td>{FEES}<div class="second">the fleet\'s second capture: Fees, link, focused, <mark>off screen</mark></div></td><td>Fees, link, focused, <mark>off screen</mark></td>', self.html)
        self.assertIn('<td>unexplained, stops<br>foresay</td><td>top at press 100<br>after not read</td>', self.html)

    def test_a_frozen_pages_link_opens_at_the_stops_name_and_a_live_page_is_said_to_be_live(self):
        self.assertIn(f'<a href="http://{BIND}:18101/#:~:text=Fees">frozen copy at this stop</a>', self.html)
        self.assertIn(f'<a href="{ORDERED}">page (live, may have changed)</a>', self.html)

    def test_the_figure_and_the_page_facts_head_the_lists(self):
        self.assertIn('frozen-pages: 8 of 11 units agreed', self.html)
        self.assertIn('scroll-behavior smooth · consent banner OneTrust', self.html)

    def test_what_a_third_partys_page_said_is_text_and_not_markup(self):
        self.assertEqual(units_view.marked('<script>x</script>', None), '<mark>&lt;script&gt;x&lt;/script&gt;</mark>')

    def test_a_frozen_page_is_not_called_live_where_no_server_of_them_is_set_up(self):
        os.remove(os.path.join(self.root, 'frozen', 'serve.json'))
        html = self.page(os.path.join(self.root, 'out'), os.path.join(self.root, 'readings'))
        self.assertIn('a frozen copy, and no server of them is set up on this host', html)
        self.assertNotIn(f'href="{FROZEN}"', html)

    def test_a_reading_with_no_miss_says_so(self):
        self.assertIn('No misses in this reading.', self.page(*exam_pass(self.root)))


if __name__ == '__main__': unittest.main()
