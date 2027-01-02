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
ON_SCREEN = {'focusGeometry': {'before': side(100, 0, False), 'after': None, 'staysOffScreen': False, 'reading': {'ended': 'still', 'waitedMs': 112, 'costMs': 1.5}, 'answeredBy': 'reading'}}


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


def dev_pass(root, extra=()):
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
               frozen_rows + ordered_rows + dialogue_rows + list(extra))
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


DRIFT = 'https://drift.example/'
ABSENT = object()      # a capture with no `dialogEvents` key, as one made before protocol 34


def opened(step, name='Join', trigger='timer', modal=True, role='dialog'): return {'event': 'dialogOpened', 'step': step, 'atMs': 1000, 'role': role, 'name': name, 'modal': modal, 'focusMovedIn': True, 'trigger': trigger}
def closed(step, name='Join', modal=True, role='dialog'): return {**opened(step, name, modal=modal, role=role), 'event': 'dialogClosed'}
def mark(event): return {'atMs': 1000, 'scope': 'page', 'event': 'opened' if event['event'] == 'dialogOpened' else 'closed', 'step': event['step'], 'name': event['name'], 'modal': event['modal'], 'role': event['role'], 'trigger': event['trigger']}


def dialog_pass(root, fleet, foresay, kinds=None):
    """(out, readings) of one page whose fleet lap is six stops, S0 to S5, of which S3 to S5 are misses (Foresay said other words there). `fleet` is the capture's `dialogEvents` (`ABSENT` for a capture without the key, `None` for a watch that could not be read), `foresay`
    the `DialogEvent`s of the reading's report."""
    out, readings = os.path.join(root, 'out'), os.path.join(root, 'readings')
    stop = lambda n: f'S{n}, button, focused'
    rows = [row(DRIFT, 'stops', n, stop(n), stop(n) if n < 3 else f'Z{n}, button, focused') for n in range(6)] + [row(DRIFT, 'headings', 0, 'H, heading, level 1', 'H, heading, level 1')]
    for n, kind in (kinds or {}).items(): rows[n] = {**rows[n], 'kind': kind}
    make_round(os.path.join(out, 'scored', 'dialogs'), os.path.join(out, 'work', 'dialogs'), {DRIFT: [stop(n) for n in range(6)]}, rows)
    scored = os.path.join(out, 'scored', 'dialogs')
    records = r2.records_in(scored); name = r2.names_of(DRIFT)[0]
    capture = json.loads(records[name])
    if fleet is not ABSENT: capture['capture']['dialogEvents'] = fleet
    records[name] = json.dumps(capture).encode()
    archive = r2.archive_of(records)
    with open(os.path.join(scored, r2.ARCHIVE), 'wb') as f: f.write(archive)
    with open(os.path.join(scored, r2.MANIFEST), 'w') as f: f.writelines([*(f'{r2.sha256(data)}  {n}\n' for n, data in records.items()), f'{r2.sha256(archive)}  {r2.ARCHIVE}\n'])
    made = prediction([focus(stop(n) if n < 3 else f'Z{n}, button, focused') for n in range(6)], headings=['H, heading, level 1'])
    if foresay: made['dialogs'] = [mark(e) for e in foresay]
    write(os.path.join(readings, BUILD, 'report.json'), report({DRIFT: made}))
    write(os.path.join(readings, BUILD, 'times.json'), {'reading': READING})
    return out, readings


class Standing(unittest.TestCase):
    def test_a_unit_stands_where_the_scoring_aligned_it(self):
        import measure
        oracle, predicted = list('caca'), list('abbc')
        self.assertEqual(build_units.standing(oracle, predicted), {1: 0, 2: 3})
        self.assertEqual(measure.alignment(oracle, predicted)[0], [(1, 0), (2, 3)])

    def test_a_moved_stop_stands_against_the_stop_it_moved_to(self):
        oracle, predicted = list('abcd'), list('acbd')
        self.assertEqual(build_units.stop_places(oracle, predicted), {1: 2, 2: 1})

    def test_the_units_of_a_page_are_placed_as_they_were_scored_when_a_stop_moved(self):
        oracle, predicted = list('abcd'), list('acbd')
        scored = ['a', 'b', 'c', 'd']      # what measure.compare puts against each stop: the moved ones against where they went
        rows = [{'kind': 'fleet-vs-passive', 'channel': 'stops', 'i': i, 'expected': text, 'predicted': scored[i], 'address': 'https://a.example/'} for i, text in enumerate(oracle)]
        self.assertEqual(build_units.places_of(rows, {'stops': predicted}), {('stops', 0): 0, ('stops', 1): 2, ('stops', 2): 1, ('stops', 3): 3})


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

    def test_a_stop_says_what_answered_off_screen(self):
        self.assertEqual(self.of('field', 0, 'answered_by', 'reading_ended', 'reading_waited_ms'), ['reading', 'still', 112])
        self.assertEqual(self.of('stops', 2, 'answered_by', 'reading_ended', 'reading_waited_ms'), [None, None, None])      # a report made before it said
        self.assertEqual(self.of('headings', 0, 'answered_by'), [None])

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


class APageOverItsMemoryLimit(Base):
    def test_each_of_its_units_is_a_row_in_no_figure_with_nothing_foresay_said(self):
        """A11-1057: the page left no prediction, and its units are listed all the same."""
        out, readings = os.path.join(self.root, 'out'), os.path.join(self.root, 'readings')
        rows = [row(FROZEN, 'stops', i, text, None, kind='over-memory', ok=False) for i, text in enumerate([HOME, FEES])]
        make_round(os.path.join(out, 'scored', 'r'), os.path.join(out, 'work', 'r'), {FROZEN: [HOME, FEES]}, rows)
        write(os.path.join(readings, BUILD, 'report.json'), report({}))
        write(os.path.join(readings, BUILD, 'times.json'), {'reading': READING})
        found = self.units(out, readings)
        self.assertEqual([(u['verdict'], u['in_figure'], u['foresay_text']) for u in found.values()], [('over-memory', False, None)] * 2)

    def test_those_of_a_page_not_read_for_contradicting_itself_are_in_no_figure_though_foresay_said_something(self):
        """A11-1064: the prediction is there, and no unit of it is paired."""
        out, readings = os.path.join(self.root, 'out'), os.path.join(self.root, 'readings')
        rows = [row(FROZEN, 'stops', i, text, None, kind='contradicts-itself', ok=False) for i, text in enumerate([HOME, FEES])]
        make_round(os.path.join(out, 'scored', 'r'), os.path.join(out, 'work', 'r'), {FROZEN: [HOME, FEES]}, rows)
        write(os.path.join(readings, BUILD, 'report.json'), report({}))
        write(os.path.join(readings, BUILD, 'times.json'), {'reading': READING})
        found = self.units(out, readings)
        self.assertEqual([(u['verdict'], u['in_figure'], u['foresay_text']) for u in found.values()], [('contradicts-itself', False, None)] * 2)


class TheModalDialogsOfTheTwoSides(Base):
    def made(self, fleet, foresay):
        out, readings = dialog_pass(self.root, fleet, foresay)
        found = self.units(out, readings)
        return [(found[(DRIFT, 'stops', n)]['dialog'], found[(DRIFT, 'stops', n)]['whose']) for n in range(6)]

    def test_a_dialog_both_sides_opened_at_different_steps_is_compared_as_usual(self):
        found = self.made([opened(2), closed(5)], [opened(3), closed(5)])
        self.assertEqual(found, [(None, None), (None, None), ('both', None), ('both', 'foresay'), ('both', 'foresay'), (None, 'foresay')])

    def test_the_fleets_stop_is_inside_a_dialog_opened_after_the_press_before_it(self):
        """A dialog seen at step 3 (after the third Tab) stands over the fleet's stops from place 3 (the fourth press), and one closed at step 5 is gone before place 5."""
        self.assertEqual([d for d, _ in self.made([opened(3), closed(5)], [opened(3), closed(5)])], [None, None, None, 'both', 'both', None])

    def test_a_dialog_the_fleet_alone_recorded_makes_the_misses_after_it_page_drift(self):
        found = self.made([opened(3), closed(5)], [])
        self.assertEqual(found, [(None, None), (None, None), (None, None), ('fleet only', 'page drift: dialog'), ('fleet only', 'page drift: dialog'), (None, 'foresay')])

    def test_a_dialog_foresay_alone_recorded_is_page_drift_too_and_an_agreed_unit_is_still_none(self):
        found = self.made([], [opened(1)])
        self.assertEqual(found, [(None, None), ('foresay only', None), ('foresay only', None), ('foresay only', 'page drift: dialog'), ('foresay only', 'page drift: dialog'), ('foresay only', 'page drift: dialog')])

    def test_a_dialog_with_another_name_is_not_the_same_dialog(self):
        self.assertEqual([d for d, _ in self.made([opened(3, 'Join')], [opened(3, 'Cookies')])], [None, None, None, 'fleet only', 'fleet only', 'fleet only'])
        self.assertEqual([d for d, _ in self.made([opened(3, None)], [opened(3, None)])], [None, None, None, 'both', 'both', 'both'])

    def test_the_second_dialog_of_a_name_pairs_with_the_second(self):
        found = [d for d, _ in self.made([opened(1), closed(2), opened(4)], [opened(1), closed(2)])]
        self.assertEqual(found, [None, 'both', None, None, 'fleet only', 'fleet only'])

    def test_a_dialog_that_is_not_modal_is_ignored(self):
        self.assertEqual(self.made([opened(3, modal=False)], []), [(None, None), (None, None), (None, None), (None, 'foresay'), (None, 'foresay'), (None, 'foresay')])

    def test_a_dialog_opened_outside_the_walk_covers_no_stop_unless_it_was_there_at_the_start(self):
        self.assertEqual([d for d, _ in self.made([opened(None)], [])], [None] * 6)
        self.assertEqual([d for d, _ in self.made([opened(None, trigger='load')], [])], ['fleet only'] * 6)

    def test_a_capture_without_dialog_events_says_nothing_of_a_dialog_foresay_recorded(self):
        self.assertEqual(self.made(ABSENT, [opened(1)]), [(None, None)] * 3 + [(None, 'foresay')] * 3)

    def test_a_capture_whose_watch_could_not_be_read_says_nothing_either(self):
        self.assertEqual(self.made(None, [opened(1)]), [(None, None)] * 3 + [(None, 'foresay')] * 3)

    def test_a_close_is_matched_by_its_name_whatever_its_own_modal_says(self):
        self.assertEqual([d for d, _ in self.made([opened(2), closed(4, modal=False)], [])], [None, None, 'fleet only', 'fleet only', None, None])

    def test_a_page_foresay_made_no_reading_of_is_no_page_where_it_saw_no_dialog(self):
        capture = {'dialogEvents': [opened(1)]}
        self.assertIsNone(build_units.dialog_spans(capture, None))
        self.assertEqual(build_units.dialog_spans(capture, {}).fleet_only[0]['start'], 1)

    def test_a_mark_without_a_role_is_skipped(self):
        self.assertEqual(build_units.spans_of([{'event': 'dialogOpened', 'step': 1, 'modal': True, 'name': 'x'}]), [])

    def test_a_stop_the_figure_leaves_out_has_no_dialog(self):
        found = self.units(*dialog_pass(self.root, [opened(0)], [], kinds={0: 'second-lap'}))
        self.assertEqual([found[(DRIFT, 'stops', n)]['dialog'] for n in range(3)], [None, 'fleet only', 'fleet only'])

    def test_the_dialog_is_empty_on_a_unit_that_is_not_a_stop(self):
        out, readings = dialog_pass(self.root, [opened(0)], [])
        found = self.units(out, readings)
        self.assertEqual([k[1] for k in found if k[1] != 'stops'], ['headings'])
        self.assertEqual({u['dialog'] for k, u in found.items() if k[1] != 'stops'}, {None})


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

    def test_clickable_wherever_it_is_said_is_the_same_control(self):
        """A11-1236: said before the role, it was read as part of the name."""
        for said in ('clickable, Fees, link', 'Fees, clickable, link', 'Fees, link, clickable', 'visited, Fees, clickable, link'):
            self.assertTrue(self.same(said, 'Fees, link'), said)

    def test_two_names_said_clickable_stay_two_controls(self):
        self.assertFalse(self.same('Fees, clickable, link', 'Fines, clickable, link'))

    def test_two_controls_with_no_name_to_read_off_are_told_apart(self):
        for one, other in (('link, focused', 'button, focused'), ('banner landmark', 'main landmark'), ('visited, link, Fees', 'visited, link, News')):
            self.assertFalse(self.same(one, other), (one, other))


class AnExamHome(Base):
    def test_a_side_is_a_round_and_a_reading_without_geometry_has_empty_columns(self):
        found = self.units(*exam_pass(self.root))[(LIVE, 'stops', 0)]
        self.assertEqual((found['round'], found['verdict'], found['foresay_index'], found['banner_state']), ('live', 'agree', 0, 'fleet none / foresay open'))
        self.assertEqual({found[name] for name in build_units.COLUMNS if name.startswith(('before_', 'after_', 'scroll_', 'viewport_', 'page_viewport_'))}, {None})

    def unscored(self, home, side):
        os.makedirs(os.path.join(home, 'score', side, 'round'))      # the folder an exam scored before A11-850 has of a side nobody read

    def test_a_side_that_was_not_scored_is_left_out_and_said(self):
        home, readings = exam_pass(self.root)
        self.unscored(home, 'macos')
        with contextlib.redirect_stderr(io.StringIO()) as said: found = self.units(home, readings)
        self.assertEqual({unit['round'] for unit in found.values()}, {'live'})
        self.assertEqual(said.getvalue(), 'left out: macos (not scored)\n')

    def test_a_home_with_no_scored_side_is_refused_and_leaves_no_table(self):
        home = os.path.join(self.root, 'exam')
        for side in ('frozen', 'live'): self.unscored(home, side)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(SystemExit, 'no scored round'): self.units(home, os.path.join(home, 'readings'))
        self.assertEqual(os.listdir(os.path.join(home, 'units')), [])

    def test_a_pass_round_without_a_scoring_still_stops_the_build(self):
        out = os.path.join(self.root, 'pass')
        os.makedirs(os.path.join(out, 'scored', 'round-1'))
        with self.assertRaisesRegex(SystemExit, 'cannot read .*round-1'): self.units(out, os.path.join(self.root, 'readings'))


SCORED = {'startedAt': '2026-01-01T10:00:00Z', 'finishedAt': '2026-01-01T10:05:00Z'}
LATER = {'startedAt': '2026-01-01T12:00:00Z', 'finishedAt': '2026-01-01T12:05:00Z'}


class AReadingReplacedAfterTheScore(Base):
    def made(self, scored, there):
        """The dev pass, scored from a run with the times of `scored`, beside a reading whose `times.json` has those of `there` (None: no `times.json`)."""
        out, readings = dev_pass(self.root)
        runs = os.path.join(out, 'scored', 'frozen-pages', r2.RUNS)
        write(runs, {'first': {**build_units.load(runs)['first'], **scored}})
        times = os.path.join(readings, BUILD, 'times.json')
        if there is None: os.remove(times)
        else: write(times, {'reading': READING, **there})
        return out, readings

    def refused(self, there):
        out, readings = self.made(SCORED, there)
        os.makedirs(os.path.join(out, 'units'))
        with open(os.path.join(out, 'units', 'units.jsonl'), 'w') as f: f.write('old')
        with self.assertRaises(SystemExit) as stopped: self.units(out, readings)
        self.assertEqual(os.listdir(os.path.join(out, 'units')), [])
        return str(stopped.exception)

    def test_it_is_refused_with_the_side_the_build_and_both_starts_and_leaves_no_table(self):
        said = self.refused(LATER)
        for part in ('the readings were replaced after the score', 'frozen-pages', BUILD, SCORED['startedAt'], LATER['startedAt']): self.assertIn(part, said)

    def test_another_finish_alone_is_another_reading(self):
        self.assertIn('replaced after the score', self.refused({**SCORED, 'finishedAt': LATER['finishedAt']}))

    def test_the_scored_reading_builds(self):
        self.assertEqual(len(self.units(*self.made(SCORED, SCORED))), 14)

    def test_a_reading_or_a_score_without_both_times_is_not_refused_for_them(self):
        for scored, there in ((SCORED, None), (SCORED, {}), (SCORED, {'startedAt': LATER['startedAt']}), ({}, LATER), ({'startedAt': SCORED['startedAt']}, LATER)):
            with self.subTest(scored=scored, there=there):
                self.root = tempfile.mkdtemp(dir=self.root)
                self.assertEqual(len(self.units(*self.made(scored, there))), 14)

    def test_the_scored_times_over_other_words_are_refused_and_say_to_score_again(self):
        out, readings = self.made(SCORED, SCORED)
        write(os.path.join(readings, BUILD, 'report.json'), report({FROZEN: prediction([focus('Other, link, focused')])}))
        with self.assertRaisesRegex(SystemExit, f'not the one that was scored: {FROZEN} stops 0 was scored with other words: .*another measure.*score the pass again'): self.units(out, readings)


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


class AFailedProbe(Base):
    """A11-1122: a unit of a channel a probe of ours failed on is shown, is in no figure and is named for what it is."""

    def test_it_is_a_unit_in_no_figure_and_the_view_says_why(self):
        out, readings = dev_pass(self.root, [row(FROZEN, 'lists', 0, 'list, with 2 items', None, kind='probe-failed')])
        unit = self.units(out, readings)[(FROZEN, 'lists', 0)]
        self.assertEqual((unit['verdict'], unit['in_figure']), ('probe-failed', False))
        self.assertEqual(units_view.verdict_cell(unit), 'probe-failed (a probe of ours failed on the channel: no miss, in no figure)')


class PlannedList(unittest.TestCase):
    PREDICTION = {'sweeps': [{'trigger': 'load', 'lists': {'headings': ['One', 'Two']}, 'planned': {'lists': {'headings': ['Two']}}}]}

    def scored(self, **of_row):
        lists = {'headings': ['One', 'Two'], 'links': ['Three']}
        return build_units.scored_lists(lists, self.PREDICTION, [{'channel': 'headings', 'i': 0, **of_row}])

    def test_a_list_scored_against_the_planned_walk_is_read_from_that_walk(self):
        self.assertEqual(self.scored(planned=True), {'headings': ['Two'], 'links': ['Three']})

    def test_a_list_compared_with_the_walk_its_own_stop_did_not_ask_for_is_read_from_it_too(self):
        self.assertEqual(self.scored(moved=True), {'headings': ['Two'], 'links': ['Three']})

    def test_a_list_scored_whole_is_left_whole(self):
        self.assertEqual(self.scored(), {'headings': ['One', 'Two'], 'links': ['Three']})

if __name__ == '__main__': unittest.main()
