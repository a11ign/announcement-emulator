"""why.py (A11-1137). Every text here is made up: no captured page is committed.

`OnARecordedPage` makes a pass of the generated pages of runtime/fixtures/a11-1137, replays one with the history on and reads the answer. It skips without the NVDA source `pins.env` pins (test_pinned_nvda.py) and the emulator's virtualenv."""
import base64, contextlib, datetime, gzip, io, json, os, pathlib, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'emu'))
from paths import DOWNLOADS
import quiet_monitoring  # noqa: F401
import why
from test_pinned_nvda import have_pinned_nvda

FIXTURES = pathlib.Path(HERE, '..', 'runtime', 'fixtures', 'a11-1137')
PYTHON = next((p for p in (DOWNLOADS / 'q2' / 'venv' / 'bin' / 'python', DOWNLOADS / 'python' / 'bin' / 'python3') if p.exists()), None)
HAVE = PYTHON is not None and have_pinned_nvda(DOWNLOADS)
BUILD, OLDER = '160.0.8195.19', '159.0.8154.6'
PORT = 18001


# ---- made-up rows, predictions and histories

def unit(i, foresay_index, foresay_text='made up', channel='stops', verdict='miss', build=BUILD, port=PORT, round_='made-up', reading='devtools-linux'):
    return {'round': round_, 'build': build, 'reading': reading, 'port': port, 'channel': channel, 'i': i, 'foresay_index': foresay_index, 'foresay_text': foresay_text, 'fleet_text_1': 'what the boxes said', 'verdict': verdict}


def table(folder, rows):
    os.makedirs(os.path.join(folder, 'units'))
    with open(os.path.join(folder, 'units', 'units.jsonl'), 'w', encoding='utf-8') as f: f.writelines(json.dumps(row) + '\n' for row in rows)
    return folder


def speech(cause, text, place, t, **more): return {'cause': cause, 'text': text, 'utterances': [text], 'runtimeMs': place, 'atMs': t, **more}


def record(cause, t, *utterances, **more): return {'kind': 'speech', 'cause': cause, 't': t, 'page': 1, 'utterances': list(utterances), **more}


def row(n, event, words, record_=0, sequence=1, outcome='spoken', element=1, tree=100, t=None):
    return {'n': n, 'record': record_, 'sequence': sequence, 'page': 1, 'tree': tree, 'answers': {'event': event, 't': t, 'key': None}, 'element': None if element is None else {'uid': element, 'role': 'link', 'path': f'link[{element}]', 'backendId': element},
            'parts': [{'made': word, 'spoken': word} for word in words], 'read': [], 'outcome': {'outcome': outcome}}


def page(records, prediction, runtime=(), sweeper=(), units=()):
    return why.Page(records, {'sweeps': [], **prediction}, {'runtime': list(runtime), 'sweeper': list(sweeper)}, list(units))


def tabbed(**more):
    """A page of a load and two Tab stops, records 0 to 2."""
    records = [record('load', 100, 'A title, document'), record('focus', 200, 'One, link'), record('focus', 300, 'Two, link')]
    prediction = {'predictedSpeech': [speech('load', 'A title, document', 0, 1), speech('focus', 'One, link', 1, 2), speech('focus', 'Two, link', 2, 3)]}
    return page(records, prediction, **more)


class TheUnit(unittest.TestCase):
    def test_the_newest_build_that_missed_it_is_taken(self):
        with tempfile.TemporaryDirectory() as d:
            out = table(d, [unit(0, 0, verdict='agree', build=BUILD), unit(0, 0, build=OLDER)])
            self.assertEqual(why.unit_of(out, PORT, 'stops', 0)[0]['build'], OLDER)
            self.assertEqual(why.unit_of(out, PORT, 'stops', 0, BUILD)[0]['build'], BUILD)

    def test_of_two_builds_that_missed_it_the_newer(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(why.unit_of(table(d, [unit(0, 0, build=OLDER), unit(0, 0, build=BUILD)]), PORT, 'stops', 0)[0]['build'], BUILD)

    def test_its_neighbours_are_of_its_page_channel_build_and_round(self):
        with tempfile.TemporaryDirectory() as d:
            rows = [unit(0, 0), unit(1, 1), unit(2, 2, channel='links'), unit(3, 3, port=PORT + 1), unit(4, 4, build=OLDER, verdict='agree'), unit(5, 5, round_='another'), unit(6, 6, reading='devtools-macos')]
            self.assertEqual([r['i'] for r in why.unit_of(table(d, rows), PORT, 'stops', 0)[1]], [0, 1])

    def test_a_unit_that_is_not_there_is_refused_by_name(self):
        with tempfile.TemporaryDirectory() as d:
            out = table(d, [unit(0, 0)])
            with self.assertRaisesRegex(why.Refused, f'no unit {PORT} stops 7$'): why.unit_of(out, PORT, 'stops', 7)
            with self.assertRaisesRegex(why.Refused, f'no unit {PORT} stops 0 on build {OLDER}'): why.unit_of(out, PORT, 'stops', 0, OLDER)

    def test_a_pass_that_was_not_recorded_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'pass.json'), 'w') as f: json.dump({'readings': d}, f)
            with self.assertRaisesRegex(why.Refused, 'were not recorded'): why.readings_of(d)

    def test_a_replay_passs_recordings_are_taken_over_its_readings(self):
        with tempfile.TemporaryDirectory() as d:
            recorded = os.path.join(d, 'recorded'); os.makedirs(recorded)
            open(os.path.join(recorded, 'recordings.json'), 'w').close()
            with open(os.path.join(d, 'pass.json'), 'w') as f: json.dump({'recordings': recorded, 'readings': os.path.join(d, 'replayed')}, f)
            self.assertEqual(why.readings_of(d), recorded)

    def test_a_replay_walks_under_the_plans_it_made(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(why.plans_source(d, '/recorded'), '/recorded/sweep-plans.json')
            made = os.path.join(d, 'replay-work', 'sweep-plans.json'); os.makedirs(os.path.dirname(made)); open(made, 'w').close()
            self.assertEqual(why.plans_source(d, '/recorded'), made)


class WhichRows(unittest.TestCase):
    def test_a_stop_is_the_rows_of_its_move_whatever_number_they_have(self):
        runtime = [row(1, 'load', ['A title', 'document'], 0, t=100), row(2, 'focus', ['One', 'link'], 7, t=200), row(3, 'focus', ['Two', '', 'link'], 8, t=300)]
        found = why.answer(unit(1, 1, 'Two, link'), [], tabbed(runtime=runtime))
        self.assertEqual(([r['n'] for r in found['rows']], found['notes']), ([3], []))

    def test_of_two_moves_that_say_the_same_at_one_time_the_second_record_is_the_second_move(self):
        records = [record('focus', 200, 'One, link'), record('focus', 200, 'One, link')]
        prediction = {'predictedSpeech': [speech('focus', 'One, link', 0, 2), speech('focus', 'One, link', 1, 2)]}
        runtime = [row(1, 'focus', ['One', 'link'], 3, t=200), row(2, 'focus', ['One', 'link'], 4, t=200)]
        self.assertEqual([r['n'] for r in why.answer(unit(1, 1, 'One, link'), [], page(records, prediction, runtime=runtime))['rows']], [2])

    def test_an_action_at_the_same_time_that_said_other_words_is_not_the_move(self):
        runtime = [row(1, 'focus', ['Unheard'], 1, t=300), row(2, 'focus', ['Two', 'link'], 2, t=300)]
        self.assertEqual([r['n'] for r in why.answer(unit(1, 1, 'Two, link'), [], tabbed(runtime=runtime))['rows']], [2])

    def test_the_field_is_compared_by_nvda_tab_as_a_stop_is(self):
        records = [record('focus', 200, 'Name, edit')]
        prediction = {'predictedSpeech': [speech('focus', 'Name, edit', 0, 2, repeatFocus='edit, Name', node={'role': 'textField'})], 'fieldReached': 'clicked'}
        runtime = [row(1, 'repeatFocus', ['edit', 'Name'], 1, t=200), row(2, 'focus', ['Name', 'edit'], 1, t=200)]
        found = why.answer(unit(0, 0, 'edit, Name', channel='field'), [], page(records, prediction, runtime=runtime))
        self.assertEqual([r['n'] for r in found['rows']], [2, 1])

    def test_a_typed_character_and_the_field_s_click_are_their_own_moves(self):
        records = [record('focus', 200, 'Name, edit'), record('typed', 300, 'a')]
        prediction = {'predictedSpeech': [speech('focus', 'Name, edit', 0, 2), speech('typed', 'a', 1, 3)], 'fieldReached': 'clicked'}
        runtime = [row(1, 'focus', ['Name', 'edit'], 1, t=200), row(2, 'typed', ['a'], 2, t=300)]
        for channel, said, wanted in (('field', 'Name, edit', 1), ('typed', 'a', 2)):
            found = why.answer(unit(0, 0, said, channel=channel), [], page(records, prediction, runtime=runtime))
            self.assertEqual([r['n'] for r in found['rows']], [wanted], channel)

    def test_a_stop_compared_by_nvda_tab_has_that_too_after_the_move(self):
        records = [record('focus', 200, 'One, link')]
        prediction = {'predictedSpeech': [speech('focus', 'One, link', 0, 2, repeatFocus='link, One')]}
        runtime = [row(1, 'repeatFocus', ['link', 'One'], 5, t=200), row(2, 'focus', ['One', 'link'], 5, t=200), row(3, 'repeatFocus', ['link', 'Two'], 6, t=300)]
        found = why.answer(unit(0, 0, 'link, One'), [], page(records, prediction, runtime=runtime))
        self.assertEqual([r['n'] for r in found['rows']], [2, 1])
        self.assertIn('NVDA+Tab', found['notes'][0])

    def test_where_the_page_took_the_focus_away_nvda_tab_is_that_of_then(self):
        records = [record('focus', 200, 'One, link'), {'kind': 'focus-left', 'page': 1, 'stopAt': 200, 't': 250, 'repeatFocus': 'A title, document'}]
        prediction = {'predictedSpeech': [speech('focus', 'One, link', 0, 2, repeatFocus='A title, document')]}
        runtime = [row(1, 'repeatFocus', ['link', 'One'], 5, t=200), row(2, 'focus', ['One', 'link'], 5, t=200), row(3, 'repeatFocus', ['A title', 'document'], 6)]
        self.assertEqual([r['n'] for r in why.answer(unit(0, 0, 'A title, document'), [], page(records, prediction, runtime=runtime))['rows']], [2, 3])

    def test_the_title_is_the_first_load_that_said_something(self):
        records = [record('load', 100, 'document, blank'), record('load', 150, 'A title, document')]
        blank = {**speech('load', 'document, blank', 0, 1), 'utterances': ['document', 'blank']}
        prediction = {'predictedSpeech': [blank, speech('load', 'A title, document', 1, 2)]}
        runtime = [row(1, 'load', ['document', 'blank'], 0, t=100), row(2, 'load', ['A title', 'document'], 1, t=150)]
        found = why.answer(unit(0, 0, 'a title', channel='title'), [], page(records, prediction, runtime=runtime))      # as the measure has a title
        self.assertEqual([r['n'] for r in found['rows']], [2])

    def test_other_words_than_the_table_s_are_said_and_no_row_is_given(self):
        found = why.answer(unit(1, 1, 'What it said then'), [], tabbed(runtime=[row(1, 'focus', ['Two', 'link'], 2, t=300)]))
        self.assertEqual((found['rows'], found['notes']), ([], [why.OTHER_ANSWER]))

    def test_a_place_past_the_end_of_the_list_is_another_answer_too(self):
        self.assertEqual(why.answer(unit(1, 5, 'Two, link'), [], tabbed())['notes'], [why.OTHER_ANSWER])

    def swept(self, sweeper, lists, **more):
        records = [{'kind': 'sweep', 'trigger': 'load', 'page': 1, 't': 100, **more}]
        sweep = {'trigger': 'load', 'runtimeMs': 0, 'lists': lists, 'census': {'headings': 1}}
        return page(records, {'predictedSpeech': [], 'sweeps': [sweep]}, sweeper=sweeper)

    def test_a_list_s_entry_is_the_press_of_its_walk_that_said_it(self):
        sweeper = [row(1, 'sweep:read', ['One', 'link']), row(2, 'sweep:link', ['One', 'link'], {'walk': 'link', 'action': 1}),
                   row(3, 'sweep:link', ['more'], {'walk': 'link', 'action': 1}, sequence=2), row(4, 'sweep:link', ['Two', 'link'], {'walk': 'link', 'action': 2})]
        found = why.answer(unit(0, 0, 'One, link', channel='links'), [], self.swept(sweeper, {'links': ['One, link']}))
        self.assertEqual(([r['n'] for r in found['rows']], found['notes']), ([2, 3], []))

    def test_the_same_words_of_two_elements_are_both_given_and_it_is_said(self):
        sweeper = [row(n, 'sweep:link', ['One', 'link'], {'walk': 'link', 'action': n}, element=element) for n, element in ((1, 7), (2, 8), (3, 7))]
        found = why.answer(unit(0, 0, 'One, link', channel='links'), [], self.swept(sweeper, {'links': ['One, link']}))
        self.assertEqual([r['n'] for r in found['rows']], [1, 2])
        self.assertRegex(found['notes'][0], '^2 elements')

    def test_the_walk_of_the_sweeps_own_tree_is_taken(self):
        sweeper = [row(1, 'sweep:link', ['One', 'link'], {'walk': 'link', 'action': 1}, element=7, tree=90), row(2, 'sweep:link', ['One', 'link'], {'walk': 'link', 'action': 1}, element=8, tree=95)]
        found = why.answer(unit(0, 0, 'One, link', channel='links'), [], self.swept(sweeper, {'links': ['One, link']}, treeAt=95))
        self.assertEqual([r['n'] for r in found['rows']], [2])

    def test_a_list_the_pass_compared_with_the_plan_s_walk_is_read_from_that(self):
        records = [{'kind': 'sweep', 'trigger': 'load', 'page': 1, 't': 100}]
        sweep = {'trigger': 'load', 'runtimeMs': 0, 'lists': {'links': ['One, link']}, 'planned': {'lists': {'links': ['Two, link']}}, 'census': {'links': 1}}
        units = [unit(0, 0, 'Two, link', channel='links')]
        found = page(records, {'predictedSpeech': [], 'sweeps': [sweep]}, sweeper=[row(1, 'sweep:link', ['Two', 'link'], {'walk': 'link', 'action': 1})], units=units)
        self.assertEqual([r['n'] for r in why.answer(units[0], units, found)['rows']], [1])


class TheEmptyPieces(unittest.TestCase):
    """A11-1195: an utterance keeps the comma of an empty piece, and the history leaves a row's empty string out (predictor/history/makers.py `parts`)."""
    def test_wherever_it_stands_it_is_not_among_the_pieces(self):
        for utterance in (', Name, button', 'Name, , button', 'Name, button,'):
            self.assertEqual(why.said_pieces(utterance), ['Name', 'button'], utterance)


class AUnitThatWasNotSaid(unittest.TestCase):
    ONE, TWO = row(2, 'focus', ['One', 'link'], 1, t=200), row(5, 'focus', ['Two', 'link'], 3, t=300)

    def dropped(self, *units, at=(1, 3, 6)):
        runtime = [*(row(n, 'focus', [], outcome='dropped') for n in at), row(4, 'focus', ['x'], outcome='cancelled'), self.ONE, self.TWO]
        found = why.answer(next(u for u in units if u['foresay_index'] is None), list(units), tabbed(runtime=sorted(runtime, key=lambda r: r['n'])))
        return [r['n'] for r in found['rows']], found['notes']

    def test_what_was_dropped_between_its_neighbours_is_given_and_nothing_else(self):
        units = [unit(0, 0, 'One, link', verdict='agree'), unit(1, None, None), unit(2, 1, 'Two, link', verdict='agree')]
        self.assertEqual(self.dropped(*units), ([3], [why.NOT_SAID]))

    def test_what_a_neighbour_s_own_action_dropped_is_not_between_them(self):
        runtime = [row(1, 'focus', ['One'], 1, t=200), row(2, 'focus', [], 1, sequence=2, outcome='dropped', t=200), row(3, 'focus', ['link'], 1, sequence=3, t=200),
                   row(4, 'focus', [], outcome='dropped'), row(5, 'focus', ['Two', 'link'], 3, t=300)]
        records = [record('focus', 200, 'One', 'link'), record('focus', 300, 'Two, link')]
        prediction = {'predictedSpeech': [speech('focus', 'One | link', 0, 2), speech('focus', 'Two, link', 1, 3)]}
        units = [unit(0, 0, 'One | link'), unit(1, None, None), unit(2, 1, 'Two, link')]
        found = why.answer(units[1], units, page(records, prediction, runtime=runtime))
        self.assertEqual([r['n'] for r in found['rows']], [4])

    def test_with_one_neighbour_what_is_beyond_it(self):
        self.assertEqual(self.dropped(unit(0, 0, 'One, link'), unit(1, None, None))[0], [3, 6])
        self.assertEqual(self.dropped(unit(1, None, None), unit(2, 1, 'Two, link'))[0], [1, 3])

    def test_neighbours_made_the_other_way_round_still_have_what_is_between(self):
        self.assertEqual(self.dropped(unit(0, 1, 'Two, link'), unit(1, None, None), unit(2, 0, 'One, link'))[0], [3])

    def test_with_no_neighbour_said_it_says_that_the_place_is_not_known(self):
        self.assertEqual(self.dropped(unit(1, None, None)), ([1, 3, 6], [why.NOT_SAID, why.UNBOUNDED]))

    def test_where_nothing_was_it_says_so_and_guesses_no_cause(self):
        units = [unit(0, 0, 'One, link'), unit(1, None, None)]
        self.assertEqual(self.dropped(*units, at=()), ([], [why.NOT_SAID, why.NOTHING_FOUND]))

    def test_a_neighbour_of_other_words_bounds_nothing_and_is_said(self):
        units = [unit(0, 0, 'What it said then'), unit(1, None, None)]
        self.assertEqual(self.dropped(*units, at=(1,)), ([1], [why.NOT_SAID, why.OTHER_ANSWER, why.UNBOUNDED]))

    def test_of_a_list_only_its_own_walk_s_drops_count(self):
        sweeper = [row(1, 'sweep:link', [], outcome='dropped'), row(2, 'sweep:heading', [], outcome='dropped'), row(3, 'sweep:read', [], outcome='dropped')]
        units = [unit(0, None, None, channel='links')]
        found = why.answer(units[0], units, page([], {'predictedSpeech': []}, sweeper=sweeper))
        self.assertEqual([r['n'] for r in found['rows']], [1, 3])


class TheText(unittest.TestCase):
    def test_a_row_names_the_element_the_function_the_values_and_the_outcome(self):
        said = row(1, 'focus', ['One'], outcome='cancelled')
        said['outcome']['by'] = {'file': 'browseMode.py', 'function': 'f', 'line': 2299}; said['outcome']['msAfter'] = 4
        said['parts'][0].update(function='getPropertiesSpeech', file='speech/speech.py', line=2008, element=said['element'], askedBy=None)
        said['read'] = [{'element': said['element'], 'values': [{'property': 'name', 'value': 'One', 'from': 'ours', 'by': 'g', 'rule': None, 'arrived': 'Uno', 'age': 12}], 'nvda': [{'name': 'One'}]}]
        text = why.text_of({'unit': unit(0, 0, 'One'), 'rows': [said], 'notes': []})
        for held in ('link link[1] (uid 1, backendId 1)', 'getPropertiesSpeech speech/speech.py:2008', 'cancelled by f browseMode.py:2299, 4 ms after', 'name = "One"  from ours (g, rule none; arrived "Uno"), age 12 ms', '{"name": "One"}'):
            self.assertIn(held, text)


    def test_a_value_our_code_works_out_arrived_as_nothing(self):
        value = {'property': 'msaaState', 'value': [], 'from': 'ours', 'by': 'emu/standin.py PN.msaa_state', 'rule': 'R1'}
        self.assertEqual(why.value_text(value).strip(), 'msaaState = []  from ours (emu/standin.py PN.msaa_state, rule R1)')


class TheCommand(unittest.TestCase):
    def test_a_refusal_is_its_words_and_status_1(self):
        with tempfile.TemporaryDirectory() as d:
            err = io.StringIO()
            with contextlib.redirect_stderr(err): self.assertEqual(why.main([d, str(PORT), 'stops', '0']), 1)
        self.assertIn('the table of units cannot be read', err.getvalue())

    def test_json_is_the_answer_as_data(self):
        found = {'unit': unit(0, 0), 'rows': [], 'notes': ['a note']}
        out = io.StringIO()
        with mock.patch.object(why, 'why', return_value=found), contextlib.redirect_stdout(out): self.assertEqual(why.main(['out', str(PORT), 'stops', '0', '--json']), 0)
        self.assertEqual(json.loads(out.getvalue()), found)


# ---- a recorded page

def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(value if isinstance(value, str) else json.dumps(value))
    return path


def pass_of(folder, name, facts=False):
    """A pass of one page, the generated page `name` served as if on `PORT`: (out folder, bundle)."""
    address = f'http://capture-host:{PORT}/{name}'
    with gzip.open(FIXTURES / f'{name}.jsonl.gz', 'rt', encoding='utf-8') as f: lines = f.read().replace(f'https://pages.test/{name}', address).splitlines()
    rows = [json.loads(line) for line in lines]
    if facts:      # a reading made for the table of units (`--report-focus`): the runtime sends each document's facts past the predictor
        n, first = next((n, r) for n, r in enumerate(rows) if r['k'] == 'snap')
        rows.insert(n + 1, {'k': 'facts', 'arrived': first['arrived'], 'body': {'t': first['body']['t'], 'page': first['body']['page'], 'url': address}})
        lines.insert(n + 1, json.dumps(rows[n + 1], separators=(',', ':')))
    ready = next(r['body']['t'] for r in rows if r['k'] == 'ready'); tree = next(r['body'] for r in rows if r['k'] == 'snap')
    readings = os.path.join(folder, 'home', 'readings', 'pass-1')
    batch = os.path.join(readings, BUILD, 'batches', 'pages-000')
    os.makedirs(batch)
    with gzip.open(os.path.join(batch, 'recording-1.jsonl.gz'), 'wt', encoding='utf-8') as f: f.writelines(line + '\n' for line in lines)
    write(os.path.join(batch, 'records-0.json'), [{'kind': 'start', 'what': 'tree-source', 't': ready}, {'kind': 'observe', 'what': 'navigation', 't': tree['t'], 'url': address}])
    empty = {'name': 'predicted-nvda-speech.json', 'body': base64.b64encode(json.dumps({'test': f'keyboard walk of {address}', 'predictedSpeech': [], 'sweeps': []}).encode()).decode()}
    started = datetime.datetime.fromtimestamp(ready / 1000 - 1, datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
    result = {'parallelIndex': 0, 'startTime': started, 'duration': 600000, 'status': 'passed', 'attachments': [empty]}
    write(os.path.join(batch, 'report.json'), {'suites': [{'specs': [{'title': f'keyboard walk of {address}', 'tests': [{'results': [result]}]}]}]})
    write(os.path.join(batch, 'run.json'), {'workers': [{}]})
    write(os.path.join(readings, 'recordings.json'), {'bind': '127.0.0.1', 'builds': {BUILD: {'playwright': '1', 'batches': ['pages-000']}}})
    out = os.path.join(folder, 'out')
    write(os.path.join(out, 'pass.json'), {'readings': readings})
    bundle = os.path.join(folder, 'bundle')
    os.makedirs(os.path.join(bundle, 'python', 'bin'))
    for entry in os.listdir(DOWNLOADS):
        if entry != 'python': os.symlink(DOWNLOADS / entry, os.path.join(bundle, entry))
    python = write(os.path.join(bundle, 'python', 'bin', 'python3'), f'#!/bin/sh\nexec "{PYTHON}" "$@"\n'); os.chmod(python, 0o700)
    return out, bundle


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class OnARecordedPage(unittest.TestCase):
    def ask(self, name, channel, said, place=0, **made):
        with tempfile.TemporaryDirectory() as d:
            out, bundle = pass_of(os.path.realpath(d), name, **made)
            table(out, [unit(0, place, said, channel=channel)])
            store = mock.MagicMock(); store.take.return_value = (bundle, 'hash')
            held = mock.MagicMock(); held.return_value.__enter__.return_value = store
            with mock.patch.object(why.bundle_store, 'held', held), mock.patch.object(why.reading_turn, 'wait_while_alone'):
                return why.why(out, PORT, channel, 0)

    def test_a_stop_is_told_with_its_element_and_nvda_s_functions(self):
        found = self.ask('heading-link', 'stops', 'Read the news, heading, level 2, same page, link')
        self.assertEqual(found['notes'], [])
        said, = found['rows']
        self.assertIn('msaaState = ', why.text_of(found))      # the text of a row as the runtime writes one, calculated values and all
        self.assertEqual((said['element']['role'], said['element']['path']), ('link', 'link[1]'))
        self.assertEqual([p['function'] for p in said['parts']], ['getTextInfoSpeech', 'getPropertiesSpeech', 'getPropertiesSpeech', 'processAndLabelStates', 'getPropertiesSpeech'])

    def test_the_runtime_s_own_records_move_no_stop_to_another_s_rows(self):
        for place, said, words in ((0, 'Help with names, same page, link', 'Help with names'), (1, 'Name, edit, blank', 'Name')):
            found = self.ask('cancelled', 'stops', said, place, facts=True)
            self.assertEqual(([p['spoken'] for p in found['rows'][0]['parts']][0], found['notes']), (words, []), said)

    def test_a_list_s_entry_is_told_from_its_walk(self):
        found = self.ask('heading-link', 'headings', 'Daily paper, heading, level 1')
        self.assertEqual(found['notes'], [])
        self.assertEqual({r['answers']['event'] for r in found['rows']}, {'sweep:heading'})
        self.assertEqual({r['element']['path'] for r in found['rows']}, {'heading[1]'})


if __name__ == '__main__': unittest.main()
