"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

The measure of question 5, on records made up for the purpose. Needs NVDA's source (shapes.py reads its vocabularies from it); skipped without it."""
import io, contextlib, base64, json, os, random, sys, tempfile, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'emu')); sys.path.insert(0, os.path.join(HERE, 'units'))
from paths import DOWNLOADS
HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()
def lcs_length(a, b):
    row = [0] * (len(b) + 1)
    for x in a:
        prev, row = row, [0]
        for j, y in enumerate(b): row.append(prev[j] + 1 if x == y else max(prev[j + 1], row[j]))
    return row[-1]


import measure      # reads NVDA's source only when it names a shape
import build_units
if HAVE:
    import round as rnd


LINKS = ('Home, link', 'About, link')
# one unit for each list that `fleet_record` and `prediction` take no argument for, the same on both sides, so that every channel has a row
LISTED = {'landmarks': ('main landmark',), 'formFields': ('Search, edit, blank',), 'graphics': ('graphic, Logo',), 'lists': ('list, with 2 items',), 'frames': ('Map, frame',)}


def fleet_record(stops=('Home, link', 'Search, edit, blank'), echoed='1 2 3', field='Search, edit, blank', headings=('Tabs, heading, level 1',), title='Tabs GOV dot UK', census=(1, 2), status=200, links=LINKS):
    lists = {c: list(LISTED.get(c, ())) for c in measure.LISTS}
    return {'status': status, 'capture': {'structure': {**lists, 'headings': list(headings), 'links': list(links)}, 'interaction': {'focusOrder': list(stops), 'typedFeedback': {'typed': True, 'focusBefore': field, 'echoed': echoed}},
            'diagnostics': [{'event': 'documentReady', 'title': title}, {'event': 'structureCensus', 'heading': census[0], 'link': census[1]}]}}


def prediction(stops=('Home, link', 'Search, edit, blank'), typed='123', field='Search, edit, blank', headings=('Tabs, heading, level 1',), title='Tabs GOV.UK', census=(1, 2)):
    speech = [{'cause': 'load', 'text': f'{title}, document | x', 'utterances': [f'{title}, document', 'x']}]
    speech += [{'cause': 'focus', 'text': s, 'repeatFocus': s} for s in stops]
    if field is not None: speech += [{'cause': 'focus', 'text': field, 'repeatFocus': field}]      # a walk that never got to the text field has no click on it
    speech += [{'cause': 'typed', 'text': c} for c in typed]
    lists = {**{c: list(units) for c, units in LISTED.items()}, 'headings': list(headings), 'links': list(LINKS)}
    return {'predictedSpeech': speech, 'sweeps': [{'trigger': 'load', 'lists': lists, 'census': {'heading': census[0], 'link': census[1]}}]}


def extra(words, phrases, unasked=(0, 0)):
    """What `status['extra']` says of one list (A11-1299)."""
    return {'words': words, 'phrases': phrases, 'wordsUnasked': unasked[0], 'phrasesUnasked': unasked[1]}


def walked(record, **focus_order):
    """`record` as a capture of protocol 25 writes it: what the worker was asked about its Tab walk, and `leftOpen` where a sweep ran before it."""
    record['capture']['observed'] = {'focusOrder': {'asked': True, **focus_order}}
    return record


def left_open_record(*phrases, **fields): return walked(fleet_record(**fields), leftOpen=list(phrases))


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class Measure(unittest.TestCase):
    def late_sweep(self, links, url='http://x/', at=1000, **extra):
        return {'trigger': 'load', 'url': url, 'atMs': at, 'late': {'quietNodes': 29}, 'lists': {**{c: list(u) for c, u in LISTED.items()}, 'headings': ['Tabs, heading, level 1'], 'links': list(links)}, 'census': {'heading': 1, 'link': len(links)}, **extra}

    def test_a_load_that_was_swept_again_after_the_page_changed_is_read_from_the_later_sweep(self):
        """A11-609: the page drew something after its `load` went quiet; the sweep that has it is the page's."""
        report = prediction(); first = report['sweeps'][0]; first.update(url='http://x/', atMs=1000)
        report['sweeps'].append(self.late_sweep(LINKS + ('Feedback, link',)))
        passive, census = measure.passive_channels(report)
        self.assertEqual(passive['links'], ['Home, link', 'About, link', 'Feedback, link'])
        self.assertEqual(census['link'], 3)

    def test_a_late_sweep_that_counted_nothing_does_not_replace_the_first(self):
        report = prediction(); report['sweeps'][0].update(url='http://x/', atMs=1000)
        report['sweeps'].append({**self.late_sweep(()), 'census': {'heading': 0, 'link': 0}})
        passive, _ = measure.passive_channels(report)
        self.assertEqual(passive['links'], list(LINKS))

    def test_a_late_sweep_of_another_load_of_the_test_is_not_the_first_one_s(self):
        report = prediction(); report['sweeps'][0].update(url='http://x/', atMs=1000)
        report['sweeps'].append(self.late_sweep(('Other, link',), url='http://x/b', at=5000))
        passive, _ = measure.passive_channels(report)
        self.assertEqual(passive['links'], list(LINKS))

    def test_a_report_with_no_late_sweep_is_read_by_its_first_load_sweep_as_before(self):
        report = prediction(); report['sweeps'].append({**report['sweeps'][0], 'lists': {**report['sweeps'][0]['lists'], 'links': ['Later, link']}})
        passive, _ = measure.passive_channels(report)
        self.assertEqual(passive['links'], list(LINKS))

    def test_one_missing_element_costs_one_miss_and_not_every_one_after_it(self):
        rows = measure.compare('links', ['a, link', 'b, link', 'c, link'], ['a, link', 'c, link'])
        self.assertEqual([r['ok'] for r in rows], [True, False, True])

    def test_a_replaced_element_shows_what_stood_in_its_place(self):
        rows = measure.compare('links', ['a, link', 'b, visited, link'], ['a, link', 'b, link'])
        self.assertEqual((rows[1]['ok'], rows[1]['predicted']), (False, 'b, link'))
        self.assertEqual(measure.classify(rows[1]), 'history')

    def test_the_matching_is_the_longest_where_difflibs_blocks_are_not(self):
        self.assertEqual(len(measure.matching(list('caca'), list('abbc'))[0]), 2)

    def test_the_matching_is_a_longest_order_preserving_one_and_the_same_each_time(self):
        rnd = random.Random(745)
        for _ in range(300):
            oracle = [rnd.choice('abcd') for _ in range(rnd.randint(0, 60))]
            predicted = [rnd.choice('abcd') for _ in range(rnd.randint(0, 60))]
            pairs, _ = measure.alignment(oracle, predicted)
            self.assertEqual(len(pairs), lcs_length(oracle, predicted))
            self.assertTrue(all(oracle[i] == predicted[j] for i, j in pairs))
            self.assertTrue(all(a[0] < b[0] and a[1] < b[1] for a, b in zip(pairs, pairs[1:])))
            self.assertEqual(measure.alignment(oracle, predicted), (pairs, measure.alignment(oracle, predicted)[1]))

    def test_one_changed_stop_costs_one_unit_in_the_count_and_a_few_in_the_places(self):
        rnd, widest = random.Random(745), 0
        for _ in range(1500):
            oracle = [rnd.choice('abcde') for _ in range(rnd.randint(20, 60))]
            predicted = [x if rnd.random() > .1 else rnd.choice('abcde') for x in oracle]
            changed = list(predicted); changed[rnd.randrange(len(changed))] = rnd.choice('abcdef')
            before, after = measure.matching(oracle, predicted)[0], measure.matching(oracle, changed)[0]
            self.assertLessEqual(abs(len(before) - len(after)), 1)
            widest = max(widest, len(before ^ after))
        self.assertLessEqual(widest, 5)     # what this seed finds for the fixed tie-break (difflib's blocks reach 16)

    def test_the_gaps_pair_the_unmatched_units_in_order(self):
        _, stands = measure.matching(['a', 'x', 'y', 'b'], ['a', 'p', 'b'])
        self.assertEqual(stands, {1: 'p', 2: None})

    def test_a_unit_with_nothing_beside_it_has_no_stand_in_entry(self):
        self.assertEqual(measure.matching(list('abxc'), list('abc')), ({0, 1, 3}, {}))

    def test_two_long_lists_that_differ_in_a_tenth_of_their_places_align_quickly(self):
        rnd = random.Random(7)
        oracle = [str(rnd.randrange(400)) for _ in range(3000)]
        predicted = [x if rnd.random() > .1 else str(rnd.randrange(400)) for x in oracle]
        started = time.monotonic()
        measure.matching(oracle, predicted)
        self.assertLess(time.monotonic() - started, 5)

    def test_the_shape_is_the_fleets_shape_of_the_oracles_unit(self):
        self.assertEqual(measure.compare('stops', ['Save, button'], ['Save, button'])[0]['shape'], ['NAME', 'ROLE'])

    def test_the_spoken_title_and_the_pages_are_one_title(self):
        self.assertEqual(measure.norm('GOV dot UK Design System'), measure.norm('GOV.UK Design System'))

    def test_the_causes_of_a_miss(self):
        row = lambda e, p: {'expected': e, 'predicted': p}      # noqa: E731
        self.assertEqual(measure.classify(row('x, link', None)), 'no counterpart')
        self.assertEqual(measure.classify(row('To get missing image descriptions, graphic', 'y')), 'prompt')
        self.assertEqual(measure.classify(row('English, x, link', 'x, link')), 'language')
        self.assertEqual(measure.classify(row('x, link', 'z, link')), 'unexplained')

    def test_a_capture_that_failed_gives_no_oracle(self):
        self.assertIsNone(measure.fleet_channels(fleet_record(status=500)))
        self.assertIsNone(measure.fleet_channels({'status': 200, 'capture': {'error': 'x'}}))

    def test_the_fleets_lists_and_the_predictions_are_read_into_the_same_channels(self):
        f = measure.fleet_channels(fleet_record())
        p, census = measure.passive_channels(prediction())
        self.assertEqual(f['typed'], ['1', '2', '3']); self.assertEqual(p['typed'], ['1', '2', '3'])
        self.assertEqual(p['stops'], ['Home, link', 'Search, edit, blank']); self.assertEqual(p['field'], ['Search, edit, blank'])
        self.assertEqual(p['title'], ['Tabs GOV.UK']); self.assertEqual(census, {'heading': 1, 'link': 2})

    def test_a_walk_with_no_typing_has_no_field_and_all_its_focus_moves_are_stops(self):
        p, _ = measure.passive_channels({'predictedSpeech': [{'cause': 'focus', 'text': 'a', 'repeatFocus': 'a'}, {'cause': 'focus', 'text': 'b', 'repeatFocus': 'b'}], 'sweeps': []})
        self.assertEqual((p['stops'], p['field']), (['a', 'b'], []))

    def test_a_page_both_sides_read_alike_agrees_in_every_unit(self):
        a = 'https://x.test/p'
        rows, status = measure.measure([a], {measure.slug(a): [fleet_record(), fleet_record()]}, [{a: prediction()}, {a: prediction()}])
        self.assertEqual(status[a]['status'], 'comparable')
        main = [r for r in rows if r['kind'] == 'fleet-vs-passive']
        self.assertTrue(main and all(r['ok'] for r in main), [r for r in main if not r['ok']])

    def test_a_stop_the_prediction_has_not_got_is_a_miss_and_is_attributed(self):
        a = 'https://x.test/p'
        rows, _ = measure.measure([a], {measure.slug(a): [fleet_record(), fleet_record()]}, [{a: prediction(stops=('Home, link',))}, {a: prediction(stops=('Home, link',))}])
        misses = [r for r in rows if r['kind'] == 'fleet-vs-passive' and not r['ok']]
        self.assertEqual([(r['channel'], r['expected']) for r in misses], [('stops', 'Search, edit, blank')])
        self.assertEqual(misses[0]['class'], 'no counterpart')

    def test_a_page_whose_fleet_readings_differ_is_not_compared_in_that_channel(self):
        a = 'https://x.test/p'
        rows, status = measure.measure([a], {measure.slug(a): [fleet_record(), fleet_record(stops=('Other, link',))]}, [{a: prediction()}, {a: prediction()}])
        self.assertEqual([u['channel'] for u in status[a]['unstable']], ['stops'])
        self.assertFalse([r for r in rows if r['channel'] == 'stops'])

    def test_with_the_flag_a_channel_that_was_not_stable_is_compared_and_marked(self):
        a = 'https://x.test/p'
        args = ([a], {measure.slug(a): [fleet_record(), fleet_record(stops=('Other, link',))]}, [{a: prediction()}, {a: prediction()}])
        rows, _ = measure.measure(*args, include_unstable=True)
        stops = [r for r in rows if r['channel'] == 'stops' and r['kind'] in ('fleet-vs-passive', 'fleet-differs')]      # the second capture shares no stop with the first: all are `fleet-differs` (A11-621)
        self.assertTrue(stops and not any(r['stable'] for r in stops))
        self.assertNotIn('stops', ' '.join(l for l in measure.report(rows, {a: {'status': 'comparable', 'unstable': []}}).splitlines() if 'stops' in l and ' / ' in l))

    def test_a_page_that_was_not_the_same_page_is_not_compared_at_all(self):
        a = 'https://x.test/p'
        rows, status = measure.measure([a], {measure.slug(a): [fleet_record(census=(9, 2)), fleet_record(census=(9, 2))]}, [{a: prediction()}, {a: prediction()}])
        self.assertEqual(status[a]['status'], 'not comparable'); self.assertEqual(rows, [])
        _, status = measure.measure([a], {measure.slug(a): [fleet_record(title='Something else entirely'), None]}, [{a: prediction()}])
        self.assertEqual(status[a]['status'], 'not comparable')

    def test_a_page_the_middleware_predicted_nothing_for_is_listed_and_not_counted_as_a_miss(self):
        a = 'https://x.test/p'
        rows, status = measure.measure([a], {measure.slug(a): [fleet_record(), fleet_record()]}, [{a: {'predictedSpeech': [], 'sweeps': []}}])
        self.assertEqual(status[a]['status'], 'no passive reading'); self.assertEqual(rows, [])

    def test_phrases_foresay_says_that_stand_against_none_of_nvdas_units_are_in_the_status_and_in_no_row(self):
        """A11-1299: rows, and so the figure and the coverage, are what they are without the two extra links."""
        a = 'https://x.test/p'
        fleet = {measure.slug(a): [fleet_record(), fleet_record()]}
        said = prediction(); said['sweeps'][0]['lists']['links'] = [*LINKS, 'Skip to content, link', 'Help, link']
        plain_rows, plain = measure.measure([a], fleet, [{a: prediction()}, {a: prediction()}])
        rows, status = measure.measure([a], fleet, [{a: said}, {a: said}])
        self.assertEqual((plain[a]['extra'], status[a]['extra']), ({}, {'links': {'words': 6, 'phrases': 2, 'wordsUnasked': 0, 'phrasesUnasked': 0}}))
        self.assertEqual([r for r in rows if r['kind'] == 'fleet-vs-passive'], [r for r in plain_rows if r['kind'] == 'fleet-vs-passive'])

    def extra_of(self, record, said):
        a = 'https://x.test/p'
        _, status = measure.measure([a], {measure.slug(a): [record, record]}, [{a: said}, {a: said}], include_unstable=True)
        return status[a]['extra']

    def test_a_page_with_no_rows_counts_as_many_units_and_walks_as_its_rows_would_have(self):
        record = fleet_record(stops=('Home, link', 'Search, edit, blank', 'Home, link', 'Back, button, focused, unavailable, Click to go back, hold to see history (Alt+Left Arrow)'))
        first = measure.fleet_channels(record)
        rows = measure.rows_not_read('https://x.test/p', first, None, '')
        self.assertEqual(measure.not_read_counts(first), {'unitsNotRead': len(rows), 'walksNotRead': len({r['channel'] for r in rows} & {'stops', *measure.LISTS})})

    def test_a_list_that_is_in_no_figure_has_no_words_foresay_said_against_it(self):
        said = prediction(); said['sweeps'][0]['lists']['links'] = [*LINKS, 'Help, link']
        self.assertEqual(self.extra_of(fleet_record(), said)['links'], extra(2, 1))
        self.assertNotIn('links', self.extra_of(swept(fleet_record(), links=('cap', 'cap')), said))

    def test_stops_foresay_walks_after_the_fleets_walk_ended_are_counted_and_said_to_be_unasked(self):
        """The capture pressed no key for a stop after the last one it reached: it stands against no unit, and is counted apart too."""
        said = prediction(stops=('Skip, link', 'Home, link', 'Search, edit, blank', 'Later, link', 'Last, link'))
        self.assertEqual(self.extra_of(fleet_record(), said)['stops'], extra(6, 3, unasked=(4, 2)))

    def test_where_the_fleets_walk_reached_the_browsers_own_controls_every_stop_of_foresays_was_asked_for(self):
        said = prediction(stops=('Home, link', 'Search, edit, blank', 'Later, link'))
        record = fleet_record(stops=('Home, link', 'Search, edit, blank', 'Back, button, focused, Press to go back (Alt plus Left arrow)'))
        self.assertTrue(measure.outside_page(record['capture']['interaction']['focusOrder'][-1]))
        self.assertEqual(self.extra_of(record, said)['stops'], extra(2, 1))

    def test_a_field_the_capture_typed_nothing_into_has_its_words_said_to_be_unasked(self):
        record = fleet_record()
        record['capture']['interaction']['typedFeedback'] = {'typed': False, 'focusBefore': 'Search, edit, blank', 'echoed': ''}
        found = self.extra_of(record, prediction())
        self.assertEqual((found['field'], found['typed']), (extra(3, 1, unasked=(3, 1)), extra(3, 3, unasked=(3, 3))))
        self.assertEqual(self.extra_of(fleet_record(echoed='1 2'), prediction())['typed'], extra(1, 1))

    def test_a_title_is_set_against_foresays_in_the_normal_form_before_it_is_counted_as_said_against_none(self):
        self.assertIsNone(measure.said_against_none('title', measure.compare('title', ['Tabs GOV dot UK'], ['Tabs GOV.UK']), ['Tabs GOV.UK']))

    def test_a_page_with_no_rows_says_how_many_units_it_has(self):
        """A11-1299: a page that was never scored, by the count its rows would have had."""
        a = 'https://x.test/p'
        records = [fleet_record(), fleet_record()]
        read, _ = measure.measure([a], {measure.slug(a): records}, [{a: prediction()}, {a: prediction()}])
        units = sum(r['kind'] in measure.sweep_plans.UNIT_KINDS for r in read)
        for run, census in ({}, (1, 2)), ({a: {'predictedSpeech': [], 'sweeps': []}}, (1, 2)), ({a: prediction()}, (9, 2)):
            unread = [fleet_record(census=census), fleet_record(census=census)]
            rows, status = measure.measure([a], {measure.slug(a): unread}, [run, run])
            self.assertEqual((rows, status[a]['unitsNotRead'], status[a]['walksNotRead']), ([], units, 1 + len(measure.LISTS)))

    def test_with_the_flag_a_page_whose_counts_differ_but_whose_title_is_the_same_is_compared(self):
        a = 'https://x.test/p'
        args = ([a], {measure.slug(a): [fleet_record(census=(9, 2)), fleet_record(census=(9, 2))]}, [{a: prediction()}, {a: prediction()}])
        self.assertEqual(measure.measure(*args)[1][a]['status'], 'not comparable')
        rows, status = measure.measure(*args, tolerate_census=True)
        self.assertEqual(status[a]['status'], 'comparable'); self.assertTrue(rows)

    def test_a_page_over_its_memory_limit_is_not_read_whatever_speech_it_left_and_every_unit_of_it_counts_against_coverage(self):
        a = 'https://x.test/p'
        fleet = {measure.slug(a): [fleet_record(), fleet_record()]}
        read, _ = measure.measure([a], fleet, [{a: prediction()}, {a: prediction()}])
        units = [(r['channel'], r['i']) for r in read if r['kind'] in measure.sweep_plans.UNIT_KINDS]
        for runs in ([{a: prediction()}, {a: prediction()}], [{}, {}]):      # all of its speech, and none
            rows, status = measure.measure([a], fleet, runs, over_limit={a: {'mb': 2304}})
            self.assertEqual((status[a]['status'], status[a]['limitMb']), ('not read, over its memory limit', 2304))
            self.assertEqual(sorted((r['channel'], r['i']) for r in rows), sorted(units))
            self.assertEqual({(r['kind'], r['ok'], r['predicted']) for r in rows}, {('over-memory', False, None)})
        self.assertEqual(measure.sweep_plans.figure({'rows': rows}, every_unit=True), (0, len(units)))

    def test_a_page_whose_lists_contradict_its_own_page_is_not_read_and_every_unit_of_it_counts_against_coverage(self):
        """A11-1064: neither agreed nor missed, whichever of the runs it is that contradicts itself and however well its lists would have scored."""
        a = 'https://x.test/p'
        fleet = {measure.slug(a): [fleet_record(), fleet_record()]}
        read, _ = measure.measure([a], fleet, [{a: prediction()}, {a: prediction()}])
        units = [(r['channel'], r['i']) for r in read if r['kind'] in measure.sweep_plans.UNIT_KINDS]
        bad = prediction(); bad['sweeps'][0]['nearlyEmpty'] = {'treeNodes': 416}      # its lists are the fleet's: the score plays no part
        for runs in ([{a: bad}], [{a: prediction()}, {a: bad}]):
            rows, status = measure.measure([a], fleet, runs)
            self.assertEqual((status[a]['status'], status[a]['reasons']), ('not read, its lists contradict its own page', ['almost nothing found on a page whose tree had 416 nodes']))
            self.assertEqual(sorted((r['channel'], r['i']) for r in rows), sorted(units))
            self.assertEqual({(r['kind'], r['ok'], r['predicted']) for r in rows}, {('contradicts-itself', False, None)})
        self.assertEqual(measure.sweep_plans.figure({'rows': rows}, every_unit=True), (0, len(units)))
        self.assertIn(f'not read, its lists contradict its own page: {a} almost nothing found on a page whose tree had 416 nodes', measure.report(rows, status))

    def test_a_page_whose_reading_lost_part_of_it_is_not_scored_and_every_unit_of_it_counts_against_coverage(self):
        """A11-1153: a status of its own, and where the lists contradict the page as well, the lists' status with both reasons."""
        a = 'https://x.test/p'
        fleet = {measure.slug(a): [fleet_record(), fleet_record()]}
        read, _ = measure.measure([a], fleet, [{a: prediction()}, {a: prediction()}])
        units = [(r['channel'], r['i']) for r in read if r['kind'] in measure.sweep_plans.UNIT_KINDS]
        lost = {**prediction(), 'left': [{'kind': 'closed', 'atMs': 1}]}
        for runs in ([{a: lost}], [{a: prediction()}, {a: lost}]):
            rows, status = measure.measure([a], fleet, runs)
            self.assertEqual((status[a]['status'], status[a]['reasons']), ('not read, it lost part of its page', ["the page went away before the walk's last Tab (closed)"]))
            self.assertIn(status[a]['status'], measure.lost_pages.LOST)
            self.assertEqual(sorted((r['channel'], r['i']) for r in rows), sorted(units))
            self.assertEqual({(r['kind'], r['ok'], r['predicted']) for r in rows}, {('contradicts-itself', False, None)})
        both = prediction(); both['sweeps'][0]['nearlyEmpty'] = {'treeNodes': 416}; both['left'] = lost['left']
        _, status = measure.measure([a], fleet, [{a: both}])
        self.assertEqual((status[a]['status'], len(status[a]['reasons'])), ('not read, its lists contradict its own page', 2))

    def test_the_command_reads_the_marks_from_the_reports_it_is_given(self):
        a = 'https://x.test/p'
        def attachment(name, value): return {'name': name, 'body': base64.b64encode(json.dumps(value).encode()).decode()}
        report = {'suites': [{'specs': [{'title': f'keyboard walk of {a}', 'tests': [{'results': [{'status': 'failed', 'attachments': [
            attachment('predicted-nvda-speech.json', prediction()), attachment('test-memory.json', {'overLimit': {'mb': 2304}})]}]}]}]}]}
        with tempfile.TemporaryDirectory() as d:
            def write(name, value):
                with open(os.path.join(d, name), 'w') as f: json.dump(value, f)
                return os.path.join(d, name)
            for k in (1, 2): write(f'{measure.slug(a)}.f{k}.json', fleet_record())
            args = ['--fleet', d, '--passive', write('report.json', report), '--pages', write('pages.json', {'sample': [{'url': a}]}), '--out', os.path.join(d, 'out')]
            with contextlib.redirect_stdout(io.StringIO()): measure.main(args)
            with open(os.path.join(d, 'out', 'agreement.json')) as f: self.assertEqual(json.load(f)['status'][a]['status'], 'not read, over its memory limit')

    def test_the_pages_over_their_limit_are_read_from_the_memory_reports_of_a_playwright_report(self):
        def spec(address, memory):
            body = base64.b64encode(json.dumps(memory).encode()).decode()
            return {'title': f'keyboard walk of {address}', 'tests': [{'results': [{'attachments': [{'name': 'test-memory.json', 'body': body}]}]}]}
        report = {'suites': [{'suites': [{'specs': [spec('https://over/', {'overLimit': {'mb': 2304}}), spec('https://within/', {'peak': {}}),
                                                    {'title': 'keyboard walk of https://never-ran/', 'tests': [{'results': []}]}]}]}]}
        self.assertEqual(measure.over_limit_pages(report), {'https://over/': {'mb': 2304}})

    def test_a_page_with_no_fleet_reading_is_listed(self):
        a = 'https://x.test/p'
        self.assertEqual(measure.measure([a], {}, [{a: prediction()}])[1][a]['status'], 'no fleet reading')

    def test_the_predictions_are_read_from_the_attachments_of_a_playwright_report(self):
        a = 'https://x.test/p'
        report = {'suites': [{'suites': [{'specs': [{'title': f'keyboard walk of {a}', 'tests': [{'results': [{'attachments': [
            {'name': 'predicted-nvda-speech.json', 'contentType': 'application/json', 'body': base64.b64encode(json.dumps(prediction()).encode()).decode()}]}]}]}]}]}]}
        self.assertEqual(list(measure.passive_predictions(report)), [a])

    def test_the_report_has_the_tables_and_nothing_named_for_evidence(self):
        a = 'https://x.test/p'
        rows, status = measure.measure([a], {measure.slug(a): [fleet_record(), fleet_record()]}, [{a: prediction()}, {a: prediction()}])
        text = measure.report(rows, status)
        for needle in ('agreement by channel', 'agreement by shape', 'all channels: ', 'misses by cause'): self.assertIn(needle, text)

    def test_runs_that_mix_tree_sources_are_refused_and_one_source_is_named(self):
        ext, dev = {'a': {**prediction(), 'treeSource': 'extension'}}, {'a': {**prediction(), 'treeSource': 'devtools'}}
        self.assertEqual(measure.tree_source_of([ext, ext]), 'extension')
        self.assertIsNone(measure.tree_source_of([{}, {}]))
        with self.assertRaisesRegex(ValueError, 'mix tree sources'): measure.tree_source_of([ext, dev])
        with self.assertRaisesRegex(ValueError, 'mix tree sources'): measure.tree_source_of([{'a': {**prediction(), 'treeSource': 'extension'}, 'b': {**prediction(), 'treeSource': 'devtools'}}])

    def test_the_second_reading_puts_the_second_capture_against_the_second_run(self):
        a = 'https://x.test/p'
        good, other = fleet_record(), fleet_record(stops=('Home, link', 'Search, edit, blank', 'Extra, link'))
        fleet, runs = measure.second_reading({measure.slug(a): [good, other]}, [{a: prediction()}, {a: prediction(stops=('Home, link', 'Search, edit, blank', 'Extra, link'))}])
        self.assertEqual(fleet[measure.slug(a)], [other, good])
        rows, _ = measure.measure([a], fleet, runs)
        self.assertTrue(all(r['ok'] for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'stops'))


HIDE, FILTERS = 'Hide filters, button, expanded', 'Apply filters, button, collapsed'
STARTED = "the fleet's form-field sweep left"
PRESSED = "the fleet's form-field sweep pressed"
PAGE = 'https://x.test/p'
ASIDE = ['stops', 'field', 'typed', 'formFields', 'graphics', 'links', 'lists', 'frames']      # read after the sweep pressed a disclosure
AS_LOADED = ('title', 'headings', 'landmarks')      # read before it


def focus_move(text, role='link'):
    return {'cause': 'focus', 'text': text, 'repeatFocus': text, 'node': {'role': role, 'name': text}}


def walk_that_echoed_nothing(last_role, reached):
    """A walk's prediction with two focus moves and no `typed` record, the last of them to a `last_role`, as the report holds it: `reached` is its `test-field.json`, or None where it attached none."""
    made = {'predictedSpeech': [focus_move('Home, link'), focus_move('Search, edit, read only, blank', last_role)], 'sweeps': []}
    attachments = {'predicted-nvda-speech.json': made, **({} if reached is None else {'test-field.json': {'reached': reached}})}
    return measure.prediction_of({name: {'body': base64.b64encode(json.dumps(body).encode()).decode()} for name, body in attachments.items()})


class FieldThatEchoedNothing(unittest.TestCase):
    """A11-956: a read-only box echoes nothing, so no `typed` record says which focus move was the walk's click on its field."""

    def lists(self, last_role, reached):
        channels, _ = measure.passive_channels(walk_that_echoed_nothing(last_role, reached))
        return channels['stops'], channels['field']

    def test_the_click_on_a_field_that_echoed_nothing_is_the_field_and_not_a_stop(self):
        for role in ('textField', 'searchBox'):
            for reached in ('clicked', 'focused'):
                with self.subTest(role=role, reached=reached):
                    self.assertEqual(self.lists(role, reached), (['Home, link'], ['Search, edit, read only, blank']))

    def test_a_last_move_that_is_not_to_a_text_field_is_a_stop(self):
        self.assertEqual(self.lists('link', 'clicked'), (['Home, link', 'Search, edit, read only, blank'], []))

    def test_a_walk_that_does_not_say_it_reached_a_field_has_none(self):
        for reached in ('none', 'unfocused', None):
            with self.subTest(reached=reached):
                self.assertEqual(self.lists('textField', reached), (['Home, link', 'Search, edit, read only, blank'], []))

    def test_the_unit_builder_finds_the_record_of_the_field_though_it_replaces_the_words(self):
        prediction = walk_that_echoed_nothing('textField', 'clicked')
        _, records = build_units.predicted_lists({**prediction, 'predictedSpeech': [{'cause': 'load', 'utterances': ['A, document']}, *prediction['predictedSpeech']]})
        self.assertEqual([record['text'] for record in records['field']], ['Search, edit, read only, blank'])
        self.assertEqual([record['text'] for record in records['stops']], ['Home, link'])


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class StopOrder(unittest.TestCase):
    """A11-755: a Tab stop that is on both sides but out of place is one `order` unit for each stop that moved, and not a run of misses."""

    def walk(self, n=20): return [f'Stop {k}, link' for k in range(n)]

    def classes(self, oracle, predicted):
        return [('agree' if r['ok'] else measure.classify(r)) for r in measure.compare('stops', oracle, predicted)]

    def counts(self, oracle, predicted):
        c = {}
        for k in self.classes(oracle, predicted): c[k] = c.get(k, 0) + 1
        c.pop('agree', None)
        return c

    def swapped(self, walk, a, b):
        out = list(walk); out[a], out[b] = out[b], out[a]
        return out

    def test_a_swap_of_two_adjacent_stops_is_two_order_units_and_no_misses(self):
        walk = self.walk()
        rows = measure.compare('stops', walk, self.swapped(walk, 7, 8))
        self.assertEqual([(r['i'], r['order']) for r in rows if 'order' in r], [(7, 8), (8, 7)])
        self.assertEqual(sorted(r['i'] for r in rows if not r['ok']), [7, 8])
        self.assertEqual(self.counts(walk, self.swapped(walk, 7, 8)), {'order': 2})
        self.assertTrue(all((r['predicted'], r['ok']) == (r['expected'], False) for r in rows if 'order' in r))

    def test_a_swap_of_two_stops_far_apart_is_two_units(self):
        walk = self.walk()
        self.assertEqual(self.counts(walk, self.swapped(walk, 3, 15)), {'order': 2})

    def test_one_stop_moved_far_is_one_unit(self):
        walk = self.walk()
        moved = list(walk); moved.insert(15, moved.pop(2))
        self.assertEqual(self.counts(walk, moved), {'order': 1})
        moved = list(walk); moved.insert(2, moved.pop(15))
        self.assertEqual(self.counts(walk, moved), {'order': 1})

    def test_a_rotation_is_one_stop_moved_past_the_others_and_not_a_unit_for_each_that_shifted(self):
        oracle = ['S0, link', 'S1, link', 'S2, link']
        rows = measure.compare('stops', oracle, ['S1, link', 'S2, link', 'S0, link'])
        self.assertEqual([r['i'] for r in rows if 'order' in r], [0])      # S0 moved to the end; S1 and S2 kept their order and only shifted by it (the plan: one stop moved anywhere is 1)

    def test_a_rotation_by_one_of_six_stops_is_one_unit_and_the_stop_outside_the_matching(self):
        oracle = [f'S{k}, link' for k in range(6)]
        rows = measure.compare('stops', oracle, oracle[1:] + oracle[:1])
        self.assertEqual([r['i'] for r in rows if 'order' in r], [0])      # S0: the one stop outside the longest matching S1..S5, not 6 units
        self.assertEqual([r['i'] for r in rows if not r['ok']], [0])

    def test_a_block_of_three_moved_past_more_stops_is_three_units(self):
        walk = self.walk()
        moved = walk[:2] + walk[5:12] + walk[2:5] + walk[12:]
        self.assertEqual(self.counts(walk, moved), {'order': 3})

    def test_twelve_places_permuted_in_a_156_stop_walk_are_at_most_twelve_order_units(self):
        walk = self.walk(156)
        for seed in range(200):
            rnd, window = random.Random(seed), list(range(58, 70))
            shuffled = list(window); rnd.shuffle(shuffled)
            predicted = list(walk)
            for place, source in zip(window, shuffled): predicted[place] = walk[source]
            counts = self.counts(walk, predicted)
            self.assertEqual(set(counts) - {'order'}, set(), (seed, counts))
            self.assertLessEqual(counts.get('order', 0), 12, seed)

    def test_a_stop_that_did_not_move_is_never_an_order_unit(self):
        # A11-755's decision: units only for the stops that moved (S0 and the S2/S3 swap), though S1 and S4 have lost their neighbours
        oracle = [f'S{k}, link' for k in range(6)]
        predicted = ['X1, link', 'S1, link', 'S3, link', 'S2, link', 'S4, link', 'S0, link', 'S5, link']
        moved = sorted(r['i'] for r in measure.compare('stops', oracle, predicted) if 'order' in r)
        self.assertEqual(moved, [0, 2, 3])
        self.assertEqual([r['i'] for r in measure.compare('stops', oracle, predicted) if not r['ok']], [0, 2, 3])

    def test_a_stop_that_stands_where_it_stood_is_agreed_between_two_that_swapped_around_it(self):
        oracle = [f'S{k}, link' for k in range(7)]
        predicted = [oracle[k] for k in (0, 1, 2, 3, 6, 5, 4)]
        rows = measure.compare('stops', oracle, predicted)
        self.assertEqual([r['i'] for r in rows if 'order' in r], [4, 6])      # S5 is at index 5 on both sides
        self.assertTrue(rows[5]['ok'] and rows[5]['predicted'] == oracle[5])

    def test_one_missing_stop_is_one_miss_and_no_order_unit(self):
        walk = self.walk()
        self.assertEqual(self.counts(walk, walk[:5] + walk[6:]), {'no counterpart': 1})

    def test_one_extra_stop_costs_nothing_in_order(self):
        walk = self.walk()
        self.assertEqual(self.counts(walk, walk[:5] + ['Extra, link'] + walk[5:]), {})

    def test_a_changed_phrase_is_a_miss_with_its_cause_and_not_order(self):
        walk = self.walk()
        rows = measure.compare('stops', walk, walk[:4] + ['Stop 4, visited, link'] + walk[5:])
        self.assertEqual([(r['i'], measure.classify(r)) for r in rows if not r['ok']], [(4, 'history')])
        self.assertFalse(any('order' in r for r in rows))

    def test_a_swap_next_to_a_missing_stop_is_still_two_order_units_and_one_miss(self):
        walk = self.walk()
        predicted = self.swapped(walk, 7, 8); del predicted[15]
        self.assertEqual(self.counts(walk, predicted), {'order': 2, 'no counterpart': 1})

    def test_repeated_phrases_pair_with_the_nearest_free_stop(self):
        oracle = ['Menu, link', 'a, link', 'b, link', 'Menu, link', 'c, link']
        predicted = ['Menu, link', 'b, link', 'a, link', 'Menu, link', 'c, link']
        rows = measure.compare('stops', oracle, predicted)
        self.assertEqual({r['i']: r['order'] for r in rows if 'order' in r}, {1: 2, 2: 1})

    def test_a_swap_in_links_is_scored_as_before(self):
        rows = measure.compare('links', ['a, link', 'b, link', 'c, link'], ['a, link', 'c, link', 'b, link'])
        self.assertEqual([r['ok'] for r in rows], [True, False, True])      # one of the swapped pair is a plain miss, as on main
        self.assertFalse(any('order' in r for r in rows))

    def test_the_same_lists_give_the_same_rows_each_time(self):
        walk = self.walk(); predicted = self.swapped(walk, 7, 8)
        self.assertEqual(measure.compare('stops', walk, predicted), measure.compare('stops', walk, predicted))

    def test_a_walk_in_the_same_order_has_no_order_unit(self):
        walk = self.walk()
        self.assertFalse(any('order' in r or not r['ok'] for r in measure.compare('stops', walk, walk)))

    def test_a_fleet_whose_two_captures_swap_two_stops_keeps_both_under_fleet_differs(self):
        a = 'https://x.test/p'
        stops = ('Home, link', 'About, link', 'Search, edit, blank')
        swapped = ('Home, link', 'Search, edit, blank', 'About, link')
        rows, _ = measure.measure([a], {measure.slug(a): [fleet_record(stops=stops), fleet_record(stops=swapped)]}, [{a: prediction(stops=stops)}, {a: prediction(stops=stops)}], include_unstable=True)
        differs = sorted(r['expected'] for r in rows if r['kind'] == 'fleet-differs' and r['channel'] == 'stops')
        self.assertEqual(differs, ['About, link', 'Search, edit, blank'])
        self.assertEqual([r['class'] for r in rows if r['kind'] == 'fleet-vs-fleet' and r['channel'] == 'stops' and not r['ok']], ['order', 'order'])

    def test_the_passive_runs_swapping_two_stops_give_two_order_rows(self):
        a = 'https://x.test/p'
        stops = ('Home, link', 'About, link', 'Search, edit, blank')
        swapped = ('Home, link', 'Search, edit, blank', 'About, link')
        rows, _ = measure.measure([a], {measure.slug(a): [fleet_record(stops=stops), fleet_record(stops=stops)]}, [{a: prediction(stops=stops)}, {a: prediction(stops=swapped)}], include_unstable=True)
        passive = [r for r in rows if r['kind'] == 'passive-vs-passive' and r['channel'] == 'stops' and not r['ok']]
        self.assertEqual([r['class'] for r in passive], ['order', 'order'])


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class LeftOpen(unittest.TestCase):
    """A11-595, A11-602: what the fleet read after its sweep left a disclosure not shown closed was not read of the page as loaded."""

    def measure_page(self, f1, f2, predicted=None, **flags):
        run = {PAGE: predicted or prediction(stops=('Home, link',))}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2]}, [run, run], **flags)
        return rows, status[PAGE]

    def kinds(self, rows, channel='stops'): return {r['kind'] for r in rows if r['channel'] == channel}

    def test_what_was_read_after_the_press_is_page_state_and_in_no_figure(self):
        rows, status = self.measure_page(left_open_record(HIDE), left_open_record(HIDE))
        for channel in ASIDE: self.assertEqual(self.kinds(rows, channel), {'page-state'}, channel)
        self.assertEqual([(r['expected'], r['ok']) for r in rows if r['channel'] == 'stops'], [('Home, link', True), ('Search, edit, blank', False)])
        self.assertEqual((status['status'], status['setAside'], status['leftOpen']), ('comparable', ASIDE, {'fleet': [[HIDE], [HIDE]]}))
        self.assertEqual(status['reason'], f'{STARTED} 1 disclosure(s) not shown closed: {HIDE}')

    def test_what_was_read_before_the_press_is_compared_as_on_the_page_as_loaded(self):
        before = lambda rows: [r for r in rows if r['channel'] in AS_LOADED]      # noqa: E731
        rows, _ = self.measure_page(left_open_record(HIDE), left_open_record(HIDE))
        as_loaded, _ = self.measure_page(fleet_record(), fleet_record())
        self.assertEqual(before(rows), before(as_loaded))
        for channel in AS_LOADED: self.assertEqual(self.kinds(rows, channel), {'fleet-vs-passive', 'fleet-vs-fleet', 'passive-vs-passive'}, channel)

    def test_a_walk_with_nothing_left_open_or_no_list_is_compared_and_says_which(self):
        as_loaded, _ = self.measure_page(fleet_record(), fleet_record())
        for record, recorded in ((left_open_record, []), (lambda: walked(fleet_record()), None), (fleet_record, None)):
            rows, status = self.measure_page(record(), record())
            self.assertEqual(rows, as_loaded)
            self.assertEqual(status['leftOpen'], {'fleet': [recorded, recorded]})
            self.assertNotIn('setAside', status); self.assertNotIn('reason', status)

    def test_the_oracle_capture_decides_and_not_the_second(self):
        opened = left_open_record(HIDE, stops=(HIDE,))
        rows, status = self.measure_page(left_open_record(), opened, include_unstable=True)
        self.assertNotIn('setAside', status); self.assertEqual(self.kinds(rows), {'fleet-differs', 'fleet-vs-fleet', 'passive-vs-passive'})      # compared, and the fleet's own two captures disagree on every stop (A11-621)
        self.assertIn('fleet-vs-passive', self.kinds(rows, 'links'))
        self.assertEqual([u['channel'] for u in status['unstable']], ['stops'])
        fleet, runs = measure.second_reading({measure.slug(PAGE): [left_open_record(), opened]}, [{PAGE: prediction()}, {PAGE: prediction()}])
        rows, status = measure.measure([PAGE], fleet, runs, include_unstable=True)
        self.assertEqual(status[PAGE]['setAside'], ASIDE)
        for channel in ASIDE: self.assertEqual(self.kinds(rows, channel), {'page-state'}, channel)

    def test_a_page_in_another_banner_state_gives_both_reasons(self):
        rows, status = self.measure_page(left_open_record(HIDE), left_open_record(HIDE), prediction(stops=('Accept cookies, button',)))
        self.assertEqual(status['status'], 'other page state')
        self.assertEqual(status['reason'], f'the banner was dismissed for the fleet and open for the passive browser; {STARTED} 1 disclosure(s) not shown closed: {HIDE}')
        text = measure.report(rows, {PAGE: status})
        self.assertIn(f"other page state: {PAGE}: {status['reason']}", text)
        self.assertNotIn('stops set aside', text)

    def test_the_reason_names_three_phrases_and_counts_the_rest(self):
        phrases = [f'{n}, button, expanded' for n in 'abcde']
        _, status = self.measure_page(left_open_record(*phrases[:3]), None)
        self.assertEqual(status['reason'], f"{STARTED} 3 disclosure(s) not shown closed: {'; '.join(phrases[:3])}")
        _, status = self.measure_page(left_open_record(*phrases), None)
        self.assertEqual(status['reason'], f"{STARTED} 5 disclosure(s) not shown closed: {'; '.join(phrases[:3])} and 2 more")

    def test_the_report_names_the_set_aside_walk_and_its_unstable_channels(self):
        rows, status = self.measure_page(left_open_record(HIDE, FILTERS), left_open_record(HIDE, FILTERS, headings=()))
        text = measure.report(rows, {PAGE: status})
        units = sum(r['kind'] == 'page-state' for r in rows)
        self.assertEqual({r['channel'] for r in rows if r['kind'] == 'page-state'}, set(ASIDE))
        self.assertIn(f"  stops, field, typed, formFields, graphics, links, lists, frames set aside on {PAGE}: {status['reason']}: {units} units not compared", text)
        self.assertIn(f'  unstable channels on {PAGE}: headings', text)
        self.assertIn('pages 1: comparable 1', text)

    def test_round_reads_each_set_aside_unit_that_differs_as_a_page_state_miss(self):
        opened = left_open_record(HIDE, links=(*LINKS, 'Clear filters, link'))      # a link only the opened disclosure shows
        rows, status = self.measure_page(opened, opened)
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f'{root}/156/ext-linux')
            with open(f'{root}/156/ext-linux/agreement.json', 'w') as f: json.dump({'status': {PAGE: status}, 'rows': rows}, f)
            misses, aside = rnd.page_state_misses(root, '156', 'ext-linux')
        reason = f'{STARTED} 1 disclosure(s) not shown closed: {HIDE}'
        self.assertEqual([(m['cause'], m['channel'], m['expected'], m['reason']) for m in misses], [('page state', 'stops', 'Search, edit, blank', reason), ('page state', 'links', 'Clear filters, link', reason)])
        self.assertEqual(aside, {'units': sum(r['kind'] == 'page-state' for r in rows), 'pages': 1})
        self.assertFalse([r for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] in ASIDE])


# Edge 156's own controls, as round two's committed records have them
UI_STOPS = (
    'Search tabs, button, focused, collapsed',
    'Search Project Gutenberg - Memory usage - 97.9 MB, tab, focused, selected, gutenberg dot org, 1 of 1',
    'New Tab, button, focused, New tab (Ctrl plus T), Ctrl plus, T',
    'Back, button, focused, Press to go back (Alt plus Left arrow), or open context menu to see history',
    'Refresh, button, focused, Refresh this page, hold to see more options',
    'View site information, button, focused, collapsed, Secure',
    'Address and search bar, search landmark, focused, collapsed, Search or enter web address, Ctrl plus, L, selected https: slash slash www dot gutenberg dot org slash ebooks',
    'Enter Reading mode (F 9), button, focused',
    'Add this page to favourites (Ctrl plus D), button, focused, collapsed',
    'Favourites, button, focused, Favourites (Ctrl plus Shift plus O)',
    'Profile 1 Profile, button, focused, collapsed, Profile 1',
    'Settings and more (Alt plus F), button, focused',
    'Chat, button, focused, Copilot (Ctrl plus Shift plus .)',
    'Copilot menu, button, focused')
# the same controls as other captures of round two read them
OTHER_UI_WORDINGS = (
    'Refresh, button, focused, Refresh (Ctrl plus R)',
    'Refresh, button, focused, collapsed, Refresh this page, hold to see more options',
    'App available. Install regex 101, button, focused, collapsed',
    'Control your music, videos and more, button, focused')
SEARCH, SUBMIT, DONATE, END = ('Search books, edit, focused, Quick search, blank', 'Go!, button, focused', 'Donate via Pay Pal, button, focused', 'Project Gutenberg, link, focused, linked')
CRATES_FIELD, CRATES_FIELD_AGAIN = 'Search, edit, focused, required, parser', 'Search, edit, focused, required, selected parser'


def lap_of(stops): return [phrase for _, phrase in measure.first_lap(stops)[0]]


def pressed_record(*changes, **fields):
    """`record` as capture protocol 24 writes it, which has no `leftOpen`: what the probe pressed and the control that had the focus afterwards (`interaction.stateChanges`, screenreader-worker's `probeDisclosure`)."""
    record = walked(fleet_record(**fields))
    record['capture']['interaction']['stateChanges'] = [{'control': control, 'after': after, 'afterSource': 'focus'} for control, after in changes]
    return record


MENU_PRESS = ('banner landmark, navigation landmark, About EPA, button, collapsed', 'About EPA, button, focused, expanded')
SEARCH_PRESS = ('Search, combo box, collapsed, has auto complete, editable, opens list', 'Search, combo box, focused, collapsed, has auto complete, editable, blank')      # Enter only focused it (A11-601)
TOOL_TIP, MENU_ITEM = (('Online Price Info, button, collapsed', 'Online Price Online item price shown., tool tip, focused, read'),
                       ('Video Player, region, Captions, menu button, collapsed, sub Menu', 'captions settings , opens captions settings dialog, menu item, focused, 1 of 3'))      # costco's two entries


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class PressedOpen(unittest.TestCase):
    """A11-620: a capture of protocol 24 records no `leftOpen`, but its `stateChanges` say which controls the probe pressed and what had the focus afterwards. A press that read `expanded` opened something while the sweep
    read its lists (the lists are page state, as A11-602 has it). It says nothing of the Tab walk: the probe closes most of what it opens first, and the walk reads them `collapsed`."""
    LISTS = ['formFields', 'graphics', 'links', 'lists', 'frames']
    WALK = ['stops', 'field', 'typed']

    def measure_page(self, f1, f2):
        run = {PAGE: prediction(stops=('Home, link',))}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2]}, [run, run])
        return rows, status[PAGE]

    def kinds(self, rows, channel): return {r['kind'] for r in rows if r['channel'] == channel}

    def test_a_press_that_read_expanded_sets_the_lists_read_after_it_aside_and_says_which_control(self):
        rows, status = self.measure_page(pressed_record(MENU_PRESS), pressed_record(MENU_PRESS))
        for channel in self.LISTS: self.assertEqual(self.kinds(rows, channel), {'page-state'}, channel)
        self.assertEqual((status['status'], status['setAside']), ('comparable', self.LISTS))
        self.assertEqual(status['reason'], f"{PRESSED} 1 disclosure(s) open before it read its lists: About EPA, button, expanded")
        self.assertEqual(status['pressedOpen'], {'fleet': [['About EPA, button, expanded'], ['About EPA, button, expanded']]})

    def test_what_the_walk_and_the_headings_read_stays_compared_for_the_probe_closed_what_it_opened_first(self):
        as_loaded, _ = self.measure_page(fleet_record(), fleet_record())
        rows, _ = self.measure_page(pressed_record(MENU_PRESS), pressed_record(MENU_PRESS))
        for channel in (*self.WALK, *AS_LOADED):
            self.assertEqual([r for r in rows if r['channel'] == channel], [r for r in as_loaded if r['channel'] == channel], channel)
            self.assertIn('fleet-vs-passive', self.kinds(rows, channel), channel)

    def test_the_reason_names_a_control_by_its_name_and_role_and_once_where_it_was_pressed_twice(self):
        combo = ('Primary, navigation landmark, What can we help you find?, combo box, collapsed, editable, opens dialog',
                 'What can we help you find?, combo box, focused, expanded, editable, opens dialog, What can we help you find?, blank')
        _, status = self.measure_page(pressed_record(combo, MENU_PRESS, combo, MENU_PRESS), None)
        self.assertEqual(status['reason'], f'{PRESSED} 2 disclosure(s) open before it read its lists: What can we help you find?, combo box, expanded; About EPA, button, expanded')
        self.assertEqual(status['pressedOpen'], {'fleet': [['What can we help you find?, combo box, expanded', 'About EPA, button, expanded'], None]})

    def test_a_combo_box_that_enter_only_focused_and_reads_collapsed_is_not_a_press_that_opened_anything(self):
        as_loaded, _ = self.measure_page(fleet_record(), fleet_record())
        rows, status = self.measure_page(pressed_record(SEARCH_PRESS), pressed_record(SEARCH_PRESS))
        self.assertEqual(rows, as_loaded)
        for key in ('setAside', 'reason', 'pressedOpen'): self.assertNotIn(key, status)

    def test_a_tool_tip_and_a_menu_item_that_took_the_focus_are_not_disclosures(self):
        as_loaded, _ = self.measure_page(fleet_record(), fleet_record())
        rows, status = self.measure_page(pressed_record(TOOL_TIP, MENU_ITEM), pressed_record(TOOL_TIP, MENU_ITEM))
        self.assertEqual(rows, as_loaded)
        for key in ('setAside', 'pressedOpen'): self.assertNotIn(key, status)

    def test_one_press_that_opened_something_among_presses_that_did_not_sets_the_lists_aside_and_names_only_it(self):
        _, status = self.measure_page(pressed_record(SEARCH_PRESS, TOOL_TIP, MENU_PRESS), None)
        self.assertEqual(status['setAside'], self.LISTS)
        self.assertEqual(status['reason'], f'{PRESSED} 1 disclosure(s) open before it read its lists: About EPA, button, expanded')

    def test_the_first_capture_decides_and_not_the_second(self):
        _, status = self.measure_page(pressed_record(SEARCH_PRESS), pressed_record(MENU_PRESS))
        self.assertNotIn('setAside', status)
        self.assertNotIn('pressedOpen', status)      # a press the second capture made is not read: it is the first that is the figure's

    def test_a_capture_that_says_nothing_was_left_open_is_not_overruled_by_a_press(self):
        """Protocol 25 asks the worker, and `[]` is its answer that every disclosure was shown closed when the walk began."""
        record = pressed_record(MENU_PRESS); record['capture']['observed']['focusOrder']['leftOpen'] = []
        as_loaded, _ = self.measure_page(fleet_record(), fleet_record())
        rows, status = self.measure_page(record, record)
        self.assertEqual(rows, as_loaded)
        self.assertNotIn('setAside', status); self.assertNotIn('pressedOpen', status); self.assertEqual(status['leftOpen'], {'fleet': [[], []]})

    def test_a_capture_that_names_what_was_left_open_sets_all_it_read_after_aside_whatever_it_pressed(self):
        record = pressed_record(MENU_PRESS); record['capture']['observed']['focusOrder']['leftOpen'] = [HIDE]
        rows, status = self.measure_page(record, record)
        self.assertEqual(status['setAside'], ASIDE); self.assertNotIn('pressedOpen', status)
        self.assertEqual(status['reason'], f'{STARTED} 1 disclosure(s) not shown closed: {HIDE}')
        for channel in ASIDE: self.assertEqual(self.kinds(rows, channel), {'page-state'}, channel)

    def test_a_state_change_the_probe_wrote_in_another_shape_is_read_as_nothing_and_does_not_stop_the_measure(self):
        for junk in (None, 'About EPA', ['x'], {'control': 'c', 'after': ['expanded']}, {'control': 'c', 'after': 7}, {'control': 'c'}):
            record = fleet_record(); record['capture']['interaction']['stateChanges'] = [junk]
            self.assertEqual(measure.pressed_open(record), [], junk)
        for junk in ('About EPA', 7, {'a': 1}):
            record = fleet_record(); record['capture']['interaction']['stateChanges'] = junk
            self.assertEqual(measure.pressed_open(record), [], junk)

    def test_a_page_whose_banner_was_open_on_one_side_only_is_set_aside_for_that_and_not_for_a_press_too(self):
        shown = measure.measure([PAGE], {measure.slug(PAGE): [pressed_record(MENU_PRESS), pressed_record(MENU_PRESS)]}, [{PAGE: prediction(stops=('Accept cookies, button',))}] * 2)[1][PAGE]
        self.assertEqual(shown['status'], 'other page state')
        self.assertNotIn('setAside', shown)
        self.assertNotIn('pressedOpen', shown)
        self.assertNotIn('pressed', shown['reason'])

    def test_a_record_of_capture_protocol_25_that_says_nothing_of_leftOpen_is_not_read_from_its_presses(self):
        record = pressed_record(MENU_PRESS); record['capture']['environment'] = {'captureProtocol': 25}
        self.assertEqual(measure.pressed_open(record), [])
        record['capture']['environment'] = {'captureProtocol': 24}
        self.assertEqual(measure.pressed_open(record), ['About EPA, button, expanded'])
        record['capture']['environment'] = {}      # two of round three's records say no protocol, and are read as protocol 24 was
        self.assertEqual(measure.pressed_open(record), ['About EPA, button, expanded'])

    def test_the_report_counts_the_units_set_aside_for_a_press_and_gives_the_figure_with_them_counted(self):
        """The owner's condition (A11-620): the units are counted, and the figure is given with and without them."""
        rows, status = self.measure_page(pressed_record(MENU_PRESS), pressed_record(MENU_PRESS))
        lists = [r for r in rows if r['kind'] == 'page-state']
        main = [r for r in rows if r['kind'] == 'fleet-vs-passive']
        text = measure.report(rows, {PAGE: status})
        ok, n = sum(r['ok'] for r in main), len(main)
        agreed = ok + sum(r['ok'] for r in lists)
        self.assertGreater(len(lists), 0)
        self.assertIn(f'all channels: {ok} of {n} units agreed', text)
        self.assertIn(f"figure with the {len(lists)} units set aside for controls the fleet's probe pressed open (page-state, in no figure) counted too: {agreed} of {n + len(lists)} units agreed", text)
        self.assertIn(f'  pressed open on {PAGE}: ' + ', '.join(f'{ch} {sum(r["channel"] == ch for r in lists)}' for ch in measure.CHANNELS if any(r['channel'] == ch for r in lists)), text)

    def test_a_page_that_set_nothing_aside_has_no_such_line_and_a_left_open_walk_is_not_counted_as_a_press(self):
        rows, status = self.measure_page(fleet_record(), fleet_record())
        self.assertNotIn('pressed open', measure.report(rows, {PAGE: status}))
        record = pressed_record(MENU_PRESS); record['capture']['observed']['focusOrder']['leftOpen'] = [HIDE]
        rows, status = self.measure_page(record, record)
        self.assertEqual(measure.pressed_open_units(rows, {PAGE: status}), [])

    def test_a_page_that_a_press_set_aside_lists_for_is_still_a_compared_page(self):
        rows, status = self.measure_page(pressed_record(MENU_PRESS), pressed_record(MENU_PRESS))
        self.assertEqual(status['status'], 'comparable')
        self.assertIn('comparable 1', measure.report(rows, {PAGE: status}).splitlines()[0])
        self.assertEqual({r['address'] for r in measure.pressed_open_units(rows, {PAGE: status})}, {PAGE})

    def test_a_record_with_no_state_changes_says_nothing_as_before(self):
        for record in (fleet_record(), walked(fleet_record()), pressed_record()):
            _, status = self.measure_page(record, record)
            self.assertEqual(status['leftOpen'], {'fleet': [None, None]})
            for key in ('setAside', 'pressedOpen'): self.assertNotIn(key, status)


def marked(*marks):
    record = fleet_record()
    record['capture']['diagnostics'] += marks
    return record


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class LoadDidNotEnd(unittest.TestCase):
    """A11-967: a page read before its load ended is in another page state than the one the passive browser read."""
    TIMED_OUT = {'event': 'pageLoadTimedOut'}

    def measure_page(self, f1, f2):
        run = {PAGE: prediction()}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2]}, [run, run])
        return rows, status[PAGE]

    def test_the_page_is_set_aside_and_counted_when_either_capture_s_load_did_not_end(self):
        loaded = marked({'event': 'pageLoaded'})
        for f1, f2 in ((marked(self.TIMED_OUT), loaded), (loaded, marked(self.TIMED_OUT))):
            rows, status = self.measure_page(f1, f2)
            self.assertEqual((status['status'], status['reason']), ('other page state', "the page's load did not end"))
            self.assertTrue(rows); self.assertEqual({r['kind'] for r in rows}, {'page-state'})
            self.assertRegex(measure.report(rows, {PAGE: status}), r"the page's load did not end: [1-9]\d* units not compared")

    def test_a_capture_that_does_not_say_is_scored_as_one_that_loaded(self):
        unknown, _ = self.measure_page(fleet_record(), fleet_record())
        loaded, status = self.measure_page(marked({'event': 'pageLoaded'}), marked({'event': 'pageLoaded'}))
        self.assertEqual((unknown, status['status']), (loaded, 'comparable'))
        self.assertIn('fleet-vs-passive', {r['kind'] for r in unknown})

    def test_a_second_capture_that_failed_is_not_read_and_sets_nothing_aside(self):
        failed = marked(self.TIMED_OUT)
        failed['status'] = 500
        self.assertEqual(self.measure_page(fleet_record(), failed)[1]['status'], 'comparable')


class FirstLap(unittest.TestCase):
    """A11-610: the fleet's walk is scored to the end of its first lap of the page. These need no NVDA source."""

    def test_a_second_lap_is_cut_where_the_walk_repeats_from_its_start(self):
        stops = list('abcdabcdab')
        lap, second, outside = measure.first_lap(stops)
        self.assertEqual(([p for _, p in lap], [(i, p) for i, p in second], outside), (list('abcd'), [(4, 'a'), (5, 'b'), (6, 'c'), (7, 'd'), (8, 'a'), (9, 'b')], []))

    def test_the_three_stops_a_walk_ends_on_when_it_comes_round_are_the_second_lap(self):
        # screenreader-worker stops when the last three stops equal the first three: the returning stop and two more
        self.assertEqual(lap_of(list('abcdeabc')), list('abcde'))
        self.assertEqual(measure.first_lap(list('abcdeabc'))[1], [(5, 'a'), (6, 'b'), (7, 'c')])

    def test_fewer_than_three_stops_of_return_do_not_end_the_lap(self):
        self.assertEqual(lap_of(list('abcdeab')), list('abcdeab'))

    def test_the_return_to_the_first_stop_may_read_differently(self):
        # crates.io: the search field is selected on the return, so the walk's own check never fires
        stops = [CRATES_FIELD, 'Search, button, focused', 'Change color scheme, button, focused', 'crates dot io, link, focused, linked', CRATES_FIELD_AGAIN, 'Search, button, focused', 'Change color scheme, button, focused']
        self.assertEqual(lap_of(stops), stops[:4])

    def test_a_walk_stuck_on_its_second_stop_has_come_back_to_nothing(self):
        stops = ['Skip, link, focused', 'Editor, edit, focused', 'Editor, edit, focused', 'Editor, edit, focused']
        self.assertEqual(lap_of(stops), stops)

    def test_a_repeated_name_inside_the_lap_does_not_end_it(self):
        copy, repo = 'Copy Cargo dot toml snippet, button, focused', 'Repository, link, focused, linked'
        stops = [CRATES_FIELD, copy, repo, 'Docs, link', copy, repo, 'Owners, link', 'End, link', CRATES_FIELD_AGAIN, copy, repo, 'Docs, link', copy, repo, 'Owners, link']
        self.assertEqual(lap_of(stops), stops[:8])

    def test_a_walk_with_no_return_is_one_lap(self):
        stops = list('abcdefgh')
        self.assertEqual(measure.first_lap(stops), ([(i, p) for i, p in enumerate(stops)], [], []))
        self.assertEqual(measure.first_lap([]), ([], [], []))

    def test_browser_ui_stops_are_outside_the_page_and_the_walk_rejoins_after_them(self):
        # gutenberg's first capture: the walk left the page at its end, went through the toolbar and came back
        page = [SEARCH, SUBMIT, DONATE, 'ibiblio, link, focused, linked']
        stops = [*page, *UI_STOPS, END, SEARCH, SUBMIT, DONATE]
        lap, second, outside = measure.first_lap(stops)
        self.assertEqual([p for _, p in lap], [*page, END])
        self.assertEqual(([i for i, _ in lap], [i for i, _ in second], [i for i, _ in outside]), ([0, 1, 2, 3, 4 + len(UI_STOPS)], [5 + len(UI_STOPS), 6 + len(UI_STOPS), 7 + len(UI_STOPS)], list(range(4, 4 + len(UI_STOPS)))))

    def test_every_control_of_edge_in_round_twos_records_is_outside_the_page(self):
        for phrase in (*UI_STOPS, *OTHER_UI_WORDINGS): self.assertTrue(measure.outside_page(phrase), phrase)

    def test_a_pages_own_controls_are_not_browser_ui_even_when_they_are_named_like_it(self):
        for phrase in ('Back, button, focused', 'Refresh, button, focused, linked', 'New Tab, button, focused', 'Search tabs, button, focused, expanded', 'Favourites, button, focused, collapsed',
                       'Settings, button, focused', 'Profile, link, focused, linked', 'Rates, tab, focused, selected, 1 of 2', 'Input 1, tab, focused, selected, 1 of 2', 'Chat, button, focused', 'Install app, button, focused', 'Copilot menu, button, focused, collapsed'):
            self.assertFalse(measure.outside_page(phrase), phrase)

    def test_a_walk_that_is_all_browser_ui_has_no_lap(self):
        self.assertEqual(measure.first_lap(list(UI_STOPS))[0], [])


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class PredictedFirstLap(unittest.TestCase):
    """A11-965: Foresay's walk goes on into a second lap, and the scorer reads it to the end of its first. A stop that read differently in the first lap and like the fleet's in the second was paired with the later one, as a moved stop."""

    def walk(self, n=10): return [f'Stop {k}, link, focused' for k in range(n)]

    def stops(self, fleet, predicted, second_run=None):
        record = fleet_record(stops=tuple(fleet))
        runs = [{'http://x/': prediction(stops=tuple(p))} for p in (predicted, second_run or predicted)]
        rows, status = measure.measure(['http://x/'], {measure.slug('http://x/'): [record, record]}, runs)
        return [r for r in rows if r['channel'] == 'stops' and r['kind'] == 'fleet-vs-passive'], status['http://x/']

    def missed(self, rows): return [(r['i'], r['predicted'], r['class']) for r in rows if not r['ok']]

    def test_a_stop_that_reads_right_only_in_the_second_lap_is_a_miss_at_its_own_place(self):
        fleet = self.walk()
        first = [*fleet[:1], 'Stop 1, link, focused, off screen', *fleet[2:]]
        rows, _ = self.stops(fleet, first + fleet)
        self.assertEqual(self.missed(rows), [(1, 'Stop 1, link, focused, off screen', 'unexplained')])
        self.assertFalse(any('order' in r for r in rows))

    def test_a_state_that_only_the_second_lap_says_is_not_agreed(self):
        fleet = [*self.walk()[:4], 'Status, tab, focused, selected, 2 of 6', *self.walk()[4:]]
        first = [p.replace(', selected', '') for p in fleet]
        rows, _ = self.stops(fleet, first + fleet)
        self.assertEqual(self.missed(rows), [(4, 'Status, tab, focused, 2 of 6', 'unexplained')])

    def test_a_stop_that_only_the_second_lap_has_has_no_counterpart(self):
        fleet = [*self.walk()[:5], 'University, document, focused, read only', *self.walk()[5:]]
        rows, _ = self.stops(fleet, self.walk() + fleet)
        self.assertEqual(self.missed(rows), [(5, None, 'no counterpart')])

    def test_the_second_run_is_cut_too(self):
        fleet = self.walk()
        rows, status = self.stops(fleet, fleet, second_run=fleet + fleet[:6])
        self.assertEqual(status['unstable'], [])
        self.assertEqual(self.missed(rows), [])

    def test_two_stops_swapped_inside_the_first_lap_are_still_two_order_units(self):
        fleet = self.walk()
        swapped = [*fleet[:6], fleet[7], fleet[6], *fleet[8:]]
        rows, _ = self.stops(fleet, swapped + fleet)
        self.assertEqual([(r['i'], r['class']) for r in rows if not r['ok']], [(6, 'order'), (7, 'order')])

    def test_the_first_three_names_coming_back_mid_page_before_other_stops_do_not_cut(self):
        fleet = self.walk(6) + self.walk(3) + [f'Other {k}, link' for k in range(8)]
        self.assertEqual(measure.predicted_lap(fleet, self.walk(6)), list(enumerate(fleet)))
        rows, _ = self.stops(fleet[:6] + fleet[9:], fleet)      # nor where the fleet's walk holds no return
        self.assertEqual(self.missed(rows), [])

    def test_a_passage_said_again_early_in_a_long_walk_does_not_cut_it(self):
        menu = ['Home, link', 'Shop, link', 'Help, link']
        page = [*menu, *[f'Card {k}, link' for k in range(3)], *menu, *[f'Body {k}, link' for k in range(31)]]
        predicted = (page * 4)[:160]
        self.assertEqual([p for _, p in measure.predicted_lap(predicted, page)], page)

    def test_a_frames_document_stops_do_not_hide_a_second_lap(self):
        document = 'University, document, focused, read only'
        page = self.walk(30)
        first = [*page[:5], document, *page[5:10], document, *page[10:]]
        again = [*page[:3], document, *page[3:8], document, *page[8:27]]
        self.assertEqual([p for _, p in measure.predicted_lap(first + again, first)], first)

    def test_a_walk_that_starts_on_a_document_stop_keeps_none_of_the_second_lap(self):
        page = ['University, document, focused, read only', *self.walk()]
        self.assertEqual([p for _, p in measure.predicted_lap(page + page, page)], page)

    def test_a_document_stop_inside_the_first_lap_is_still_scored(self):
        fleet = [*self.walk()[:5], 'University, document, focused, read only', *self.walk()[5:]]
        predicted = [p.replace(', read only', '') for p in fleet]
        rows, _ = self.stops(fleet, predicted + predicted)
        self.assertEqual(self.missed(rows), [(5, 'University, document, focused', 'unexplained')])

    def test_a_level_said_first_is_not_the_controls_name(self):
        page = [f'level 1, Item {k}, list item' for k in range(10)]
        self.assertEqual([p for _, p in measure.predicted_lap(page + page, page)], page)

    def test_a_return_inside_the_fleets_compared_stops_leaves_foresays_walk_whole(self):
        page = self.walk(4)
        fleet = page + ['Stop 0, link, focused, visited'] + page[1:]      # not `first_lap`'s word-for-word return, so all of it is compared
        rows, _ = self.stops(fleet, fleet)
        self.assertEqual(self.missed(rows), [])

    def test_the_stops_outside_the_page_are_not_part_of_the_lap(self):
        page = self.walk()
        lap = measure.predicted_lap([*page[:5], UI_STOPS[0], *page[5:], *page], page)
        self.assertEqual(lap, [(i, p) for i, p in enumerate([*page[:5], UI_STOPS[0], *page[5:]]) if p != UI_STOPS[0]])

    def test_the_unit_builder_places_a_stop_in_the_lap_it_was_scored_against(self):
        fleet = self.walk()
        predicted = ['Stop 0, link, focused', 'Stop 1, link, focused, off screen', *fleet[2:], *fleet]
        rows, _ = self.stops(fleet, predicted)
        places = build_units.places_of([{**r, 'address': 'http://x/'} for r in rows], {'stops': predicted})
        self.assertEqual(places[('stops', 1)], 1)


class LevelMoved(unittest.TestCase):
    """A11-965: NVDA says `level N` before a list item or a tree view item where the level differs from the last one it spoke for one, else after it: what its session said before, not the page."""

    def cause(self, expected, predicted): return measure.classify({'expected': expected, 'predicted': predicted})

    def test_level_first_against_last_on_a_list_item_or_a_tree_view_item_is_history(self):
        for role in ('list item', 'tree view item'):
            self.assertEqual(self.cause(f'Search, {role}, focused, 5 of 5, level 1', f'level 1, Search, {role}, focused, 5 of 5'), 'history')

    def test_it_is_not_history_with_another_word_changed_or_another_level_or_on_a_heading(self):
        self.assertEqual(self.cause('Search, list item, focused, level 1', 'level 1, Search, list item'), 'unexplained')
        self.assertEqual(self.cause('Search, list item, focused, level 1', 'level 2, Search, list item, focused'), 'unexplained')
        self.assertEqual(self.cause('Search, heading, level 1', 'level 1, Search, heading'), 'unexplained')
        self.assertEqual(self.cause('Search, heading, level 2, list item', 'level 2, Search, heading, list item'), 'unexplained')


def stops_of(rows, kind): return [(r['i'], r['expected']) for r in rows if r['channel'] == 'stops' and r['kind'] == kind]


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class OutOfTheFigure(unittest.TestCase):
    """A11-610: what is past the fleet's first lap, and what is the browser's own, is in no figure and is listed."""
    LAP = ['Home, link', 'About, link', 'Contact, link', 'Search, edit, blank']

    def measure_page(self, f1, f2=None, predicted=None, **flags):
        run = {PAGE: predicted or prediction(stops=self.LAP)}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2 or f1]}, [run, run], **flags)
        return rows, status[PAGE]

    def test_a_second_lap_is_listed_and_not_compared(self):
        walk = [*self.LAP, *self.LAP[:3]]
        rows, status = self.measure_page(fleet_record(stops=walk))
        self.assertEqual(stops_of(rows, 'fleet-vs-passive'), [(i, p) for i, p in enumerate(self.LAP)])
        self.assertEqual(stops_of(rows, 'second-lap'), [(4, 'Home, link'), (5, 'About, link'), (6, 'Contact, link')])
        self.assertEqual(status['outOfFigure'], {'outside-page': 0, 'second-lap': 3})
        self.assertEqual({(r['ok'], r['predicted'], r['channel']) for r in rows if r['kind'] == 'second-lap'}, {(False, None, 'stops')})

    def test_the_fleets_own_stops_are_not_compared_past_the_lap_either(self):
        rows, _ = self.measure_page(fleet_record(stops=[*self.LAP, *self.LAP[:3]]))
        self.assertEqual(stops_of(rows, 'fleet-vs-fleet'), [(i, p) for i, p in enumerate(self.LAP)])

    def test_browser_ui_stops_are_outside_the_page_and_the_rows_after_them_keep_the_records_index(self):
        walk = [*self.LAP[:2], *UI_STOPS[:3], *self.LAP[2:]]
        rows, status = self.measure_page(fleet_record(stops=walk))
        self.assertEqual(stops_of(rows, 'outside-page'), [(2, UI_STOPS[0]), (3, UI_STOPS[1]), (4, UI_STOPS[2])])
        self.assertEqual(stops_of(rows, 'fleet-vs-passive'), [(0, 'Home, link'), (1, 'About, link'), (5, 'Contact, link'), (6, 'Search, edit, blank')])
        self.assertEqual(stops_of(rows, 'fleet-vs-fleet'), stops_of(rows, 'fleet-vs-passive'))
        self.assertEqual(status['outOfFigure'], {'outside-page': 3, 'second-lap': 0})

    def test_the_report_lists_each_page_with_stops_out_of_the_figure(self):
        rows, status = self.measure_page(fleet_record(stops=[*self.LAP[:2], *UI_STOPS[:3], *self.LAP[2:], *self.LAP[:3]]))
        self.assertIn(f"  stops out of the figure on {PAGE}: 3 outside the page (the browser's own UI), 3 after the walk's first lap", measure.report(rows, {PAGE: status}))
        rows, status = self.measure_page(fleet_record(stops=self.LAP))
        self.assertNotIn('out of the figure', measure.report(rows, {PAGE: status}))

    def test_a_page_with_nothing_out_of_the_figure_has_no_such_status_and_no_such_rows(self):
        rows, status = self.measure_page(fleet_record(stops=self.LAP))
        self.assertNotIn('outOfFigure', status)
        self.assertEqual({r['kind'] for r in rows}, {'fleet-vs-passive', 'fleet-vs-fleet', 'passive-vs-passive'})
        self.assertEqual(stops_of(rows, 'fleet-vs-passive'), [(i, p) for i, p in enumerate(self.LAP)])

    def test_two_captures_that_differ_only_by_the_browsers_toolbar_are_one_reading(self):
        walked_out = fleet_record(stops=[*self.LAP, *UI_STOPS, *self.LAP[:3]])
        rows, status = self.measure_page(walked_out, fleet_record(stops=self.LAP))
        self.assertEqual(status['unstable'], [])
        self.assertTrue(all(r['stable'] for r in rows if r['channel'] == 'stops'))
        self.assertEqual(status['outOfFigure'], {'outside-page': len(UI_STOPS), 'second-lap': 3})

    def test_a_cut_stop_is_listed_though_its_channel_is_not_compared(self):
        rows, status = self.measure_page(fleet_record(stops=[*self.LAP, *self.LAP[:3]]), fleet_record(stops=['Other, link']))
        self.assertEqual([u['channel'] for u in status['unstable']], ['stops'])
        self.assertFalse(stops_of(rows, 'fleet-vs-passive'))
        self.assertEqual(len(stops_of(rows, 'second-lap')), 3)

    def test_the_first_lap_decides_the_figure_and_nothing_after_it_does(self):
        # the prediction has the lap and the three stops it confirmed the return with; the fleet's walk went round again to its limit
        predicted = prediction(stops=[*self.LAP, *self.LAP[:3]])
        rows, _ = self.measure_page(fleet_record(stops=[*self.LAP, *self.LAP, *self.LAP]), predicted=predicted)
        self.assertEqual(sum(r['ok'] for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'stops'), len(self.LAP))
        self.assertEqual([r for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'stops' and not r['ok']], [])

    def test_a_miss_in_the_lap_is_still_a_miss(self):
        rows, _ = self.measure_page(fleet_record(stops=[*self.LAP, *self.LAP[:3]]), predicted=prediction(stops=self.LAP[:2]))
        self.assertEqual([(r['i'], r['expected'], r['class']) for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'stops' and not r['ok']],
                         [(2, 'Contact, link', 'no counterpart'), (3, 'Search, edit, blank', 'no counterpart')])

    def test_what_page_state_sets_aside_is_the_lap_and_the_cut_stops_keep_their_kinds(self):
        rows, status = self.measure_page(left_open_record(HIDE, stops=[*self.LAP, *UI_STOPS[:2], *self.LAP[:3]]))
        self.assertEqual(stops_of(rows, 'page-state'), [(i, p) for i, p in enumerate(self.LAP)])
        self.assertEqual((len(stops_of(rows, 'outside-page')), len(stops_of(rows, 'second-lap'))), (2, 3))
        self.assertEqual(status['outOfFigure'], {'outside-page': 2, 'second-lap': 3})

    def test_a_page_in_another_banner_state_lists_its_cut_stops_too(self):
        rows, status = self.measure_page(fleet_record(stops=[*self.LAP, *self.LAP[:3]]), predicted=prediction(stops=('Accept cookies, button',)))
        self.assertEqual(status['status'], 'other page state')
        self.assertEqual(status['outOfFigure'], {'outside-page': 0, 'second-lap': 3})
        self.assertIn('stops out of the figure', measure.report(rows, {PAGE: status}))

    def test_the_second_reading_cuts_the_second_capture_as_the_oracle(self):
        walked = fleet_record(stops=[*self.LAP, *self.LAP[:3]])
        fleet, runs = measure.second_reading({measure.slug(PAGE): [fleet_record(stops=self.LAP), walked]}, [{PAGE: prediction(stops=self.LAP)}, {PAGE: prediction(stops=self.LAP)}])
        rows, status = measure.measure([PAGE], fleet, runs)
        self.assertEqual(status[PAGE]['outOfFigure'], {'outside-page': 0, 'second-lap': 3})
        self.assertEqual(stops_of(rows, 'fleet-vs-passive'), [(i, p) for i, p in enumerate(self.LAP)])

    def test_round_reads_the_new_kinds_as_neither_a_miss_nor_page_state(self):
        rows, status = self.measure_page(fleet_record(stops=[*self.LAP, *UI_STOPS[:2], *self.LAP[:3]]))
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f'{root}/156/ext-linux')
            with open(f'{root}/156/ext-linux/agreement.json', 'w') as f: json.dump({'status': {PAGE: status}, 'rows': rows}, f)
            misses, aside = rnd.page_state_misses(root, '156', 'ext-linux')
        self.assertEqual((misses, aside), ([], {'units': 0, 'pages': 0}))


def link(*names): return [f'{n}, link' for n in names]


def unfinished(prediction): return {**prediction, 'finished': False}


def reported(**statuses):
    """A Playwright JSON report of corpus tests whose last results have these statuses (`passed`, `timedOut`, `failed`), each with a prediction."""
    body = base64.b64encode(json.dumps(prediction()).encode()).decode()
    return {'suites': [{'specs': [{'title': f'keyboard walk of https://{name}.test/', 'tests': [{'results': [{'status': 'timedOut', 'attachments': []}, {'status': status, 'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}
                                  for name, status in statuses.items()]}]}


class UnfinishedReports(unittest.TestCase):
    """A11-608: whether a test finished is read from its last result. These need no NVDA source."""

    def test_passive_predictions_reads_whether_each_test_finished(self):
        found = measure.passive_predictions(reported(a='passed', b='timedOut', c='failed'))
        self.assertEqual({address.split('/')[2]: p['finished'] for address, p in found.items()}, {'a.test': True, 'b.test': False, 'c.test': False})

    def test_the_last_result_of_a_test_decides_and_not_the_first(self):
        # the first result of each test above timed out and its retry decides
        self.assertTrue(measure.passive_predictions(reported(a='passed'))['https://a.test/']['finished'])

    def test_a_report_that_does_not_say_leaves_the_prediction_with_no_finished_key(self):
        report = reported(a='passed')
        for spec in report['suites'][0]['specs']: del spec['tests'][0]['results'][-1]['status']
        self.assertNotIn('finished', measure.passive_predictions(report)['https://a.test/'])

    def test_the_lap_is_cut_at_the_last_stop_the_prediction_reached(self):
        walk = measure.FleetWalk(link(*'abcdef'))
        self.assertEqual(walk.reached_by(link(*'abc')), 3)
        self.assertEqual(walk.reached_by(link(*'ax')), 2)      # the predicted length, where no stop is matched further on
        self.assertEqual(walk.reached_by(link(*'ad')), 4)      # the matched d is a stop the test reached, past the predicted length
        self.assertEqual(walk.reached_by([]), 0)
        walk.stop_at(3)
        self.assertEqual(([i for i, _ in walk.lap], [i for i, _ in walk.not_reached]), ([0, 1, 2], [3, 4, 5]))
        self.assertEqual(walk.left_out()['not-reached'], walk.not_reached)

    def test_the_passive_runs_are_read_as_far_as_the_shorter_went_when_either_did_not_finish(self):
        a, b = link(*'abcd'), link(*'ab')
        self.assertEqual(measure.as_far_as_both_went('stops', a, b, both_finished=False), (a[:2], b))
        self.assertEqual(measure.as_far_as_both_went('stops', a, b, both_finished=True), (a, b))
        self.assertEqual(measure.as_far_as_both_went('links', a, b, both_finished=False), (a, b))

    def test_only_the_units_typed_after_the_walk_are_never_reached_and_only_where_the_prediction_has_none(self):
        channels = {'field': ['Search, edit, blank'], 'typed': ['1', '2'], 'stops': ['a, link']}
        none, some = {'field': [], 'typed': []}, {'field': ['Search, edit, blank'], 'typed': []}
        self.assertEqual(measure.never_reached(channels, none, finished=False), ['field', 'typed'])
        self.assertEqual(measure.never_reached(channels, none, finished=True), [])
        self.assertEqual(measure.never_reached(channels, some, finished=False), [])
        self.assertEqual(measure.never_reached({**channels, 'field': []}, none, finished=False), ['typed'])


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class UnfinishedWalk(unittest.TestCase):
    """A11-608: a page whose test did not finish is scored only as far as it went, and the stops it never got to are listed as `not reached`."""
    FLEET = link(*'abcdef')

    def measure_page(self, stops, predicted, f2=None, second_run=None, **flags):
        run = {PAGE: predicted}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [fleet_record(stops=stops), f2 or fleet_record(stops=stops)]}, [run, {PAGE: second_run or predicted}], **flags)
        return rows, status[PAGE]

    def stops(self, rows, kind='fleet-vs-passive'): return [(r['i'], r['expected'], r['ok']) for r in rows if r['channel'] == 'stops' and r['kind'] == kind]

    def test_an_unfinished_walk_scores_only_the_stops_it_reached(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'))))
        self.assertEqual(self.stops(rows), [(i, f'{c}, link', True) for i, c in enumerate('abc')])
        self.assertEqual(stops_of(rows, 'not-reached'), [(i, f'{c}, link') for i, c in enumerate('def', 3)])
        self.assertEqual({(r['ok'], r['predicted'], r['channel']) for r in rows if r['kind'] == 'not-reached'}, {(False, None, 'stops')})
        self.assertEqual((status['outOfFigure'], status['finished'], status['notReachedFrom']), ({'outside-page': 0, 'second-lap': 0, 'not-reached': 3}, False, 3))
        self.assertIn('  stops out of the figure on https://x.test/p: 0 outside the page (the browser\'s own UI), 0 after the walk\'s first lap, 3 not reached (the test ended before its walk did)', measure.report(rows, {PAGE: status}))

    def test_a_missed_stop_inside_the_reached_part_is_still_a_miss(self):
        rows, _ = self.measure_page(link(*'abcde'), unfinished(prediction(stops=link(*'acd'))))
        self.assertEqual(self.stops(rows), [(0, 'a, link', True), (1, 'b, link', False), (2, 'c, link', True), (3, 'd, link', True)])
        self.assertEqual(stops_of(rows, 'not-reached'), [(4, 'e, link')])

    def test_the_cut_keeps_every_stop_the_prediction_matched(self):
        rows, _ = self.measure_page(self.FLEET, unfinished(prediction(stops=link('a', 'x', 'y', 'd'))))
        self.assertEqual(self.stops(rows), [(0, 'a, link', True), (1, 'b, link', False), (2, 'c, link', False), (3, 'd, link', True)])
        self.assertEqual(stops_of(rows, 'not-reached'), [(4, 'e, link'), (5, 'f, link')])
        # the last match (stop 3) is further on than the predicted length (2): d was reached
        rows, _ = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'ad'))))
        self.assertEqual([ok for _, _, ok in self.stops(rows)], [True, False, False, True])
        self.assertEqual([i for i, _ in stops_of(rows, 'not-reached')], [4, 5])

    def test_a_finished_walk_is_scored_as_before(self):
        for finished in ({'finished': True}, {}):
            rows, status = self.measure_page(link(*'abcd'), {**prediction(stops=link(*'ab')), **finished})
            self.assertEqual(self.stops(rows), [(0, 'a, link', True), (1, 'b, link', True), (2, 'c, link', False), (3, 'd, link', False)])
            self.assertEqual(stops_of(rows, 'not-reached'), [])
            self.assertNotIn('outOfFigure', status)
            self.assertNotIn('finished', status)

    def test_an_unfinished_walk_with_no_typing_has_field_and_typed_not_reached(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'), field=None, typed='')))
        self.assertEqual({(r['channel'], r['expected']) for r in rows if r['kind'] == 'not-reached' and r['channel'] != 'stops'}, {('field', 'Search, edit, blank'), ('typed', '1'), ('typed', '2'), ('typed', '3')})
        self.assertEqual([r for r in rows if r['channel'] in ('field', 'typed') and r['kind'] != 'not-reached'], [])
        self.assertEqual(status['outOfFigure']['not-reached'], 3 + 1 + 3)

    def test_an_unfinished_walk_that_typed_compares_field_and_typed(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'))))
        self.assertEqual({(r['channel'], r['kind'], r['ok']) for r in rows if r['channel'] in ('field', 'typed') and r['kind'] == 'fleet-vs-passive'}, {('field', 'fleet-vs-passive', True), ('typed', 'fleet-vs-passive', True)})
        self.assertEqual([r for r in rows if r['channel'] in ('field', 'typed') and r['kind'] == 'not-reached'], [])
        self.assertEqual(status['outOfFigure']['not-reached'], 3)

    def test_a_finished_walk_with_no_typing_is_not_given_not_reached_units(self):
        rows, status = self.measure_page(link(*'abc'), prediction(stops=link(*'abc'), field=None, typed=''))
        self.assertEqual([r for r in rows if r['kind'] == 'not-reached'], [])
        self.assertNotIn('outOfFigure', status)

    def test_the_ceiling_counts_the_same_stops_as_the_figure(self):
        rows, _ = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'))))
        self.assertEqual([i for i, _, _ in self.stops(rows, 'fleet-vs-fleet')], [0, 1, 2])
        rows, _ = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'), field=None, typed='')))
        self.assertEqual([r for r in rows if r['kind'] == 'fleet-vs-fleet' and r['channel'] in ('field', 'typed')], [])

    def test_the_second_capture_is_cut_where_the_first_is(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'))), f2=fleet_record(stops=[*link(*'abc'), 'g, link']))
        self.assertEqual(status['unstable'], [])      # the second capture went on past the cut and its stops are not compared
        self.assertEqual([i for i, _, _ in self.stops(rows, 'fleet-vs-fleet')], [0, 1, 2])

    def test_two_unfinished_runs_cut_at_different_stops_are_stable(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abcd'))), second_run=unfinished(prediction(stops=link(*'abc'))))
        self.assertEqual(status['unstable'], [])
        self.assertEqual(self.stops(rows, 'passive-vs-passive'), [(i, f'{c}, link', True) for i, c in enumerate('abc')])
        self.assertEqual(len(self.stops(rows)), 4)      # the figure itself is judged on the first run's walk

    def test_two_finished_runs_that_differ_are_not_stable(self):
        _, status = self.measure_page(self.FLEET, prediction(stops=link(*'abcd')), second_run=prediction(stops=link(*'abc')))
        self.assertEqual([u['channel'] for u in status['unstable']], ['stops'])

    def test_a_second_lap_and_not_reached_are_listed_together(self):
        lap = ['Home, link', 'About, link', 'Contact, link', 'Search, edit, blank']
        walk = [*lap[:2], *UI_STOPS[:2], *lap[2:], *lap[:3]]
        rows, status = self.measure_page(walk, unfinished(prediction(stops=lap[:2])))
        self.assertEqual(status['outOfFigure'], {'outside-page': 2, 'second-lap': 3, 'not-reached': 2})
        self.assertEqual(stops_of(rows, 'not-reached'), [(4, 'Contact, link'), (5, 'Search, edit, blank')])
        self.assertEqual((stops_of(rows, 'outside-page'), stops_of(rows, 'second-lap')), ([(2, UI_STOPS[0]), (3, UI_STOPS[1])], [(6, 'Home, link'), (7, 'About, link'), (8, 'Contact, link')]))
        self.assertEqual((status['notReachedFrom'], self.stops(rows)), (4, [(0, 'Home, link', True), (1, 'About, link', True)]))
        line = f"  stops out of the figure on {PAGE}: 2 outside the page (the browser's own UI), 3 after the walk's first lap, 2 not reached (the test ended before its walk did)"
        self.assertEqual([l for l in measure.report(rows, {PAGE: status}).split('\n') if 'out of the figure' in l], [line])

    def test_an_unfinished_walk_the_prediction_all_reached_loses_nothing(self):
        rows, status = self.measure_page(link(*'abc'), unfinished(prediction(stops=link(*'abc'))))
        self.assertEqual(self.stops(rows), [(i, f'{c}, link', True) for i, c in enumerate('abc')])
        self.assertNotIn('outOfFigure', status)
        self.assertEqual((status['finished'], status['notReachedFrom']), (False, None))
        self.assertNotIn('out of the figure', measure.report(rows, {PAGE: status}))

    def test_the_second_run_decides_when_measured_second(self):
        runs = [{PAGE: prediction(stops=link(*'abcd'))}, {PAGE: unfinished(prediction(stops=link(*'ab')))}]
        fleet = {measure.slug(PAGE): [fleet_record(stops=link(*'abcd')), fleet_record(stops=link(*'abcd'))]}
        _, first = measure.measure([PAGE], fleet, runs)
        self.assertNotIn('outOfFigure', first[PAGE])
        rows, second = measure.measure([PAGE], *measure.second_reading(fleet, runs))
        self.assertEqual(second[PAGE]['outOfFigure']['not-reached'], 2)
        self.assertEqual(stops_of(rows, 'not-reached'), [(2, 'c, link'), (3, 'd, link')])

    def test_not_reached_is_in_no_tally(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'), field=None, typed='')))
        counted = [r for r in rows if r['kind'] == 'fleet-vs-passive']
        self.assertEqual({r['channel'] for r in counted} & {'field', 'typed'}, set())
        self.assertIn(f"all channels: {sum(r['ok'] for r in counted)} of {len(counted)} units agreed", measure.report(rows, {PAGE: status}))
        self.assertTrue(len({r['channel'] for r in rows if r['kind'] == 'not-reached'}) == 3)

    def test_round_reads_not_reached_as_neither_a_miss_nor_page_state(self):
        rows, status = self.measure_page(self.FLEET, unfinished(prediction(stops=link(*'abc'), field=None, typed='')))
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f'{root}/156/ext-linux')
            with open(f'{root}/156/ext-linux/agreement.json', 'w') as f: json.dump({'status': {PAGE: status}, 'rows': rows}, f)
            misses, aside = rnd.page_state_misses(root, '156', 'ext-linux')
        self.assertEqual((misses, aside), ([], {'units': 0, 'pages': 0}))

@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class FleetDiffers(unittest.TestCase):
    """A11-621: a unit the fleet's two captures disagree on is the page's own state, not the prediction's to get right: it is kept under `fleet-differs`, in no figure, and the figure is given both ways."""
    LAP = ['Home, link', 'About, link', 'Contact, link', 'Search, edit, blank']
    STOPS_OF_THE_SECOND = ['Home, link', 'About, link', 'Banner, link', 'Search, edit, blank']      # one stop of the page rotated
    LINKS_OF_THE_FIRST = (*LINKS, 'Rotating, link')      # and one link of it was drawn after the second capture

    def measure_page(self, f1, f2, **flags):
        run = {PAGE: prediction(stops=self.LAP)}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2]}, [run, run], **flags)
        return rows, status

    def moved(self):
        """The page of two captures that disagree on one stop and on one link, and the rows of it."""
        return self.measure_page(fleet_record(stops=self.LAP, links=self.LINKS_OF_THE_FIRST), fleet_record(stops=self.STOPS_OF_THE_SECOND, links=LINKS), include_unstable=True)

    def units(self, rows, kind): return sorted((r['channel'], r['expected']) for r in rows if r['kind'] == kind)

    def test_a_unit_the_fleets_second_capture_does_not_have_is_fleet_differs_and_out_of_the_figure(self):
        rows, _ = self.moved()
        self.assertEqual(self.units(rows, 'fleet-differs'), [('links', 'Rotating, link'), ('stops', 'Contact, link')])
        self.assertNotIn(('links', 'Rotating, link'), self.units(rows, 'fleet-vs-passive'))
        self.assertNotIn(('stops', 'Contact, link'), self.units(rows, 'fleet-vs-passive'))
        self.assertEqual(self.units(rows, 'fleet-vs-passive').count(('stops', 'Home, link')), 1)

    def test_a_fleet_differs_unit_keeps_what_the_prediction_did_with_it(self):
        rows, _ = self.moved()
        by_unit = {(r['channel'], r['expected']): r for r in rows if r['kind'] == 'fleet-differs'}
        self.assertEqual((by_unit['stops', 'Contact, link']['ok'], by_unit['stops', 'Contact, link']['predicted'], by_unit['stops', 'Contact, link']['class']), (True, 'Contact, link', 'agree'))
        self.assertEqual((by_unit['links', 'Rotating, link']['ok'], by_unit['links', 'Rotating, link']['predicted'], by_unit['links', 'Rotating, link']['class']), (False, None, 'no counterpart'))

    def test_the_figure_with_them_is_the_figure_before_the_rule(self):
        rows, _ = self.moved()
        c1, p1 = measure.fleet_channels(fleet_record(stops=self.LAP, links=self.LINKS_OF_THE_FIRST)), measure.passive_channels(prediction(stops=self.LAP))[0]
        before = [r for ch in measure.CHANNELS for r in measure.compare(ch, c1[ch], p1[ch])]      # every unit of the first capture against the run: what the figure was
        main, differs = [r for r in rows if r['kind'] == 'fleet-vs-passive'], [r for r in rows if r['kind'] == 'fleet-differs']
        self.assertEqual((len(main) + len(differs), sum(r['ok'] for r in main + differs)), (len(before), sum(r['ok'] for r in before)))
        self.assertEqual((len(differs), len(main)), (2, len(before) - 2))
        self.assertEqual(sum(r['ok'] for r in main), sum(r['ok'] for r in before) - 1)      # the stop was agreed, the link was missed

    def test_the_report_gives_the_figure_without_them_then_with_them_and_counts_them_by_page_and_channel(self):
        rows, status = self.moved()
        main, differs = [r for r in rows if r['kind'] == 'fleet-vs-passive'], [r for r in rows if r['kind'] == 'fleet-differs']
        ok, n = sum(r['ok'] for r in main), len(main)
        lines = measure.report(rows, status, stable_only=False).split('\n')
        at = lines.index(f'all channels: {ok} of {n} units agreed = {measure.rate(ok, n)}')
        self.assertEqual(lines[at + 1], f"with the 2 units the fleet's two captures disagree on counted too (fleet-differs, in no figure): {ok + 1} of {n + 2} units agreed = {measure.rate(ok + 1, n + 2)}")
        self.assertEqual(lines[at + 2], f'  fleet-differs on {PAGE}: stops 1, links 1')

    def test_the_report_of_a_page_the_fleet_agrees_with_itself_on_gives_one_figure_twice(self):
        rows, status = self.measure_page(fleet_record(stops=self.LAP), fleet_record(stops=self.LAP))
        self.assertEqual(self.units(rows, 'fleet-differs'), [])
        main = [r for r in rows if r['kind'] == 'fleet-vs-passive']
        text = measure.report(rows, status)
        self.assertIn(f"all channels: {sum(r['ok'] for r in main)} of {len(main)} units agreed", text)
        self.assertIn(f"with the 0 units the fleet's two captures disagree on counted too (fleet-differs, in no figure): {sum(r['ok'] for r in main)} of {len(main)} units agreed", text)
        self.assertNotIn('fleet-differs on', text)

    def test_the_by_channel_table_counts_the_figure_and_the_ceiling_counts_every_unit(self):
        rows, status = self.moved()
        stops = [l for l in measure.report(rows, status, stable_only=False).split('\n') if l.endswith(' stops') and ' / ' in l]
        self.assertEqual(len(stops), 1)
        figure, ceiling, _ = [cell.split('/') for cell in stops[0].split(' | ')]
        self.assertEqual(int(figure[1].split()[0]), len(self.LAP) - 1)      # the stop the fleet disagrees on is not a unit of the figure
        self.assertEqual((int(ceiling[0]), int(ceiling[1].split()[0])), (len(self.LAP) - 1, len(self.LAP)))      # and it is a unit of the ceiling, which it misses

    def test_a_page_with_one_fleet_capture_has_nothing_to_disagree_with_and_is_as_before(self):
        rows, _ = self.measure_page(fleet_record(stops=self.LAP, links=self.LINKS_OF_THE_FIRST), None)
        self.assertEqual(self.units(rows, 'fleet-differs'), [])
        self.assertIn(('links', 'Rotating, link'), self.units(rows, 'fleet-vs-passive'))
        self.assertFalse([r for r in rows if r['kind'] == 'fleet-vs-fleet'])

    def test_a_stop_that_is_already_out_of_the_figure_is_not_also_fleet_differs(self):
        walk = [*self.LAP, *UI_STOPS[:2], *self.LAP[:3]]      # the toolbar and a second lap, which the second capture does not have
        rows, status = self.measure_page(fleet_record(stops=walk), fleet_record(stops=self.LAP))
        self.assertEqual(self.units(rows, 'fleet-differs'), [])
        self.assertEqual(status[PAGE]['outOfFigure'], {'outside-page': 2, 'second-lap': 3})
        indexes = [r['i'] for r in rows if r['channel'] == 'stops' and r['kind'] in ('fleet-vs-passive', 'fleet-differs', 'outside-page', 'second-lap', 'not-reached')]
        self.assertEqual(sorted(indexes), list(range(len(walk))))      # each stop of the record is in exactly one kind

    def test_a_stop_not_reached_is_not_also_fleet_differs(self):
        run = {PAGE: unfinished(prediction(stops=self.LAP[:2]))}
        rows, _ = measure.measure([PAGE], {measure.slug(PAGE): [fleet_record(stops=self.LAP), fleet_record(stops=self.LAP)]}, [run, run])
        self.assertEqual(self.units(rows, 'fleet-differs'), [])
        self.assertEqual(self.units(rows, 'not-reached').count(('stops', 'Contact, link')), 1)

    def test_a_page_in_another_state_stays_page_state_where_the_fleet_disagrees_too(self):
        rows, status = self.measure_page(left_open_record(HIDE, stops=self.LAP), left_open_record(HIDE, stops=self.STOPS_OF_THE_SECOND), include_unstable=True)
        self.assertEqual(status[PAGE]['setAside'], ASIDE)
        self.assertEqual(self.units(rows, 'fleet-differs'), [])
        self.assertEqual(self.units(rows, 'page-state').count(('stops', 'Contact, link')), 1)

    def test_the_rows_of_a_channel_that_was_not_compared_are_not_fleet_differs(self):
        rows, _ = self.measure_page(fleet_record(stops=self.LAP), fleet_record(stops=self.STOPS_OF_THE_SECOND))      # without include_unstable, a channel the captures disagree on is not compared at all
        self.assertEqual([r for r in rows if r['kind'] == 'fleet-differs'], [])
        self.assertEqual([r for r in rows if r['channel'] == 'stops'], [])

    def test_the_second_reading_reads_the_disagreement_from_the_second_capture(self):
        fleet, runs = measure.second_reading({measure.slug(PAGE): [fleet_record(stops=self.LAP), fleet_record(stops=self.STOPS_OF_THE_SECOND)]}, [{PAGE: prediction(stops=self.LAP)}, {PAGE: prediction(stops=self.LAP)}])
        rows, _ = measure.measure([PAGE], fleet, runs, include_unstable=True)
        self.assertEqual(self.units(rows, 'fleet-differs'), [('stops', 'Banner, link')])

    def test_round_reads_fleet_differs_as_neither_a_miss_nor_page_state(self):
        rows, status = self.moved()
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f'{root}/156/ext-linux')
            with open(f'{root}/156/ext-linux/agreement.json', 'w') as f: json.dump({'status': status, 'rows': rows}, f)
            misses, aside = rnd.page_state_misses(root, '156', 'ext-linux')
            differs = rnd.fleet_differs_of(root, '156', 'ext-linux')
        self.assertEqual((misses, aside), ([], {'units': 0, 'pages': 0}))
        self.assertEqual(differs, {'units': 2, 'agreed': 1, 'pages': 1})


class ReadOnlyFields(unittest.TestCase):
    """A11-1236: a read-only number or combobox field echoes nothing, and the click on it is the `field`, not a Tab stop."""
    def channels(self, role, reached='clicked'):
        speech = [{'cause': 'load', 'text': 'T, document', 'utterances': ['T, document']}, {'cause': 'focus', 'text': 'Home, link', 'node': {'role': 'link'}}, {'cause': 'focus', 'text': 'Quantity', 'node': {'role': role}}]
        return measure.passive_channels({'predictedSpeech': speech, 'fieldReached': reached, 'sweeps': []})[0]

    def test_the_click_on_one_the_walk_says_it_reached_is_the_field(self):
        for role in ('textField', 'searchBox', 'textFieldWithComboBox', 'spinButton'):
            self.assertEqual((self.channels(role)['stops'], self.channels(role)['field']), (['Home, link'], ['Quantity']), role)

    def test_it_stays_a_stop_where_the_walk_did_not_say_it_reached_its_field(self):
        for role in ('textFieldWithComboBox', 'spinButton'):
            self.assertEqual((self.channels(role, None)['stops'], self.channels(role, None)['field']), (['Home, link', 'Quantity'], []), role)

    def test_the_roles_are_the_ones_the_runtime_calls_text_fields(self):
        sys.path.insert(0, os.path.join(HERE, '..', 'runtime'))
        from node_facts import TEXT_FIELDS
        self.assertEqual(measure.TEXT_FIELD_ROLES, TEXT_FIELDS)


if __name__ == '__main__': unittest.main()


def failed_on(record, *entries, step='the sweep'):
    """`record` as a worker since A11-1122 writes it where an error of ours stopped the probe of each of these `observed` entries."""
    observed = record['capture'].setdefault('observed', {})
    for name in entries: observed[name] = {**observed.get(name, {}), 'asked': True, 'complete': False, 'failed': {'step': step, 'message': 'timed out'}}
    return record


def swept(record, **stops):
    """`record` with the stop each named list's sweep ended on, as screenreader-worker's `sweepObservation` writes it: `observed.<list>.stop = {prev, next}`."""
    record['capture'].setdefault('observed', {}).update({ch: {'complete': False, 'stop': {'prev': prev, 'next': nxt}} for ch, (prev, nxt) in stops.items()})
    return record


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class UnfinishedSweeps(unittest.TestCase):
    """A11-712: a list whose fleet sweep gave up on `cap` or `deadline` is the oracle's partial walk: its units are kept under `unfinished-sweep`, in no figure and no miss, and the figure is given both ways."""

    def measure_page(self, f1, f2=None, **flags):
        run = {PAGE: prediction()}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2 if f2 is not None else fleet_record()]}, [run, run], **flags)
        return rows, status[PAGE]

    def kinds(self, rows, channel): return {r['kind'] for r in rows if r['channel'] == channel}

    def test_a_list_that_ended_on_cap_both_ways_is_kept_under_unfinished_sweep_and_the_page_stays_compared(self):
        rows, status = self.measure_page(swept(fleet_record(), formFields=('cap', 'cap')))
        self.assertEqual(self.kinds(rows, 'formFields'), {'unfinished-sweep'})
        self.assertEqual(status['status'], 'comparable')
        self.assertEqual(status['unfinishedSweeps'], {'formFields': {'prev': 'cap', 'next': 'cap'}})

    def test_a_list_that_ended_on_a_deadline_one_way_and_exhausted_the_other_is_kept_too(self):
        rows, status = self.measure_page(swept(fleet_record(), graphics=('exhausted', 'deadline')))
        self.assertEqual(self.kinds(rows, 'graphics'), {'unfinished-sweep'})
        self.assertEqual(status['unfinishedSweeps'], {'graphics': {'prev': 'exhausted', 'next': 'deadline'}})

    def test_a_list_with_no_units_is_named_in_the_status_and_adds_no_rows(self):
        rows, status = self.measure_page(swept(fleet_record(links=()), links=('deadline', 'deadline')))
        self.assertEqual(status['unfinishedSweeps'], {'links': {'prev': 'deadline', 'next': 'deadline'}})
        self.assertEqual([r for r in rows if r['channel'] == 'links' and r['kind'] == 'unfinished-sweep'], [])

    def test_only_the_list_that_gave_up_is_set_aside_and_what_finished_is_compared_as_before(self):
        base, _ = self.measure_page(fleet_record())
        rows, status = self.measure_page(swept(fleet_record(), formFields=('cap', 'cap')))
        for channel in (*measure.CHANNELS,):
            if channel != 'formFields': self.assertEqual(self.kinds(rows, channel), self.kinds(base, channel), channel)
        self.assertNotIn('setAside', status); self.assertNotIn('reason', status)

    def test_a_row_keeps_what_the_prediction_did_with_it_and_is_no_figure_row(self):
        run = {PAGE: prediction()}
        record = swept(fleet_record(), formFields=('cap', 'cap')); record['capture']['structure']['formFields'] = ['Search, edit, blank', 'Extra, edit, blank']
        rows, _ = measure.measure([PAGE], {measure.slug(PAGE): [record, fleet_record()]}, [run, run], include_unstable=True)      # the second capture does not have the extra unit: the list is unstable
        aside = {r['expected']: r for r in rows if r['kind'] == 'unfinished-sweep'}
        self.assertEqual((aside['Search, edit, blank']['ok'], aside['Search, edit, blank']['class']), (True, 'agree'))
        self.assertEqual((aside['Extra, edit, blank']['ok'], aside['Extra, edit, blank']['predicted'], aside['Extra, edit, blank']['class']), (False, None, 'no counterpart'))
        self.assertEqual([r for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'formFields'], [])

    def test_the_stops_that_are_no_limit_change_nothing(self):
        base, base_status = self.measure_page(fleet_record())
        for stop in (('exhausted', 'exhausted'), ('silent', 'silent'), ('repeat', 'repeat'), ('cycled', 'stalled'), ('maxSteps', 'maxSteps'), ('left-page', 'unknown'), (None, None)):
            rows, status = self.measure_page(swept(fleet_record(), formFields=stop, graphics=stop, links=stop))
            self.assertEqual(rows, base, stop); self.assertNotIn('unfinishedSweeps', status, stop)

    def test_a_record_with_no_observed_stop_says_nothing(self):
        base, _ = self.measure_page(fleet_record())
        for observed in ({'formFields': {'complete': False}, 'graphics': None, 'links': 'cap', 'lists': {'stop': 'cap'}, 'frames': {'stop': {}}}, {}, None):
            record = fleet_record(); record['capture']['observed'] = observed
            rows, status = self.measure_page(record)
            self.assertEqual(rows, base, observed); self.assertNotIn('unfinishedSweeps', status)

    def test_only_the_oracle_capture_decides_and_second_swaps_it(self):
        gave_up = swept(fleet_record(), formFields=('cap', 'cap'))
        rows, status = self.measure_page(fleet_record(), gave_up)
        self.assertNotIn('unfinishedSweeps', status)
        self.assertNotIn('unfinished-sweep', {r['kind'] for r in rows})
        fleet, runs = measure.second_reading({measure.slug(PAGE): [fleet_record(), gave_up]}, [{PAGE: prediction()}, {PAGE: prediction()}])
        rows, status = measure.measure([PAGE], fleet, runs)
        self.assertEqual(self.kinds(rows, 'formFields'), {'unfinished-sweep'}); self.assertIn('unfinishedSweeps', status[PAGE])

    def test_a_list_already_set_aside_keeps_its_kind_and_is_not_named_twice(self):
        record = swept(left_open_record('Menu, button, expanded'), formFields=('cap', 'cap'), links=('cap', 'cap'))
        rows, status = self.measure_page(record, left_open_record('Menu, button, expanded'))
        self.assertEqual(self.kinds(rows, 'formFields'), {'page-state'})
        self.assertNotIn('unfinishedSweeps', status)

    def test_a_page_in_another_state_is_unchanged(self):
        run = {PAGE: prediction(stops=('Accept cookies, button',))}
        def read(record): return measure.measure([PAGE], {measure.slug(PAGE): [record, left_open_record(HIDE)]}, [run, run])
        plain_rows, plain = read(left_open_record(HIDE))
        rows, status = read(swept(left_open_record(HIDE), formFields=('cap', 'cap'), links=('deadline', 'deadline')))
        self.assertEqual(plain[PAGE]['status'], 'other page state')
        self.assertEqual((rows, status), (plain_rows, plain))
        self.assertNotIn('unfinished-sweep', {r['kind'] for r in rows})

    def test_a_unit_the_fleet_also_differs_on_is_unfinished_sweep_only(self):
        first = swept(fleet_record(links=(*LINKS, 'Rotating, link')), links=('cap', 'cap'))
        rows, _ = self.measure_page(first, fleet_record(links=LINKS), include_unstable=True)
        self.assertEqual({r['kind'] for r in rows if r['channel'] == 'links'}, {'unfinished-sweep'})
        self.assertEqual(len([r for r in rows if r['channel'] == 'links']), 3)

    def test_a_channel_with_a_press_set_aside_keeps_page_state_over_a_fleet_differs_row(self):
        self.assertEqual(measure.kind_of(True, True, True), 'page-state')
        self.assertEqual(measure.kind_of(False, True, True), 'unfinished-sweep')
        self.assertEqual(measure.kind_of(False, True), 'fleet-differs')
        self.assertEqual(measure.kind_of(False, False), 'fleet-vs-passive')

    def test_the_report_gives_the_figure_with_them_and_the_pages_and_stops(self):
        rows, status = self.measure_page(swept(fleet_record(), formFields=('cap', 'cap'), graphics=('exhausted', 'deadline')))
        rows, status = rows, {PAGE: status}
        main, aside = [r for r in rows if r['kind'] == 'fleet-vs-passive'], [r for r in rows if r['kind'] == 'unfinished-sweep']
        ok, n = sum(r['ok'] for r in main), len(main)
        lines = measure.report(rows, status).split('\n')
        at = lines.index(f'all channels: {ok} of {n} units agreed = {measure.rate(ok, n)}')
        after = lines[at + 1:]
        self.assertIn(f"figure with the 2 units of lists the fleet's sweep did not finish (unfinished-sweep, in no figure) counted too: {ok + 2} of {n + 2} units agreed = {measure.rate(ok + 2, n + 2)}", after)
        self.assertIn(f'  unfinished sweep on {PAGE}: formFields 1, graphics 1', after)
        self.assertIn(f'  sweeps the fleet did not finish on {PAGE}: formFields (cap/cap), graphics (exhausted/deadline)', lines)
        self.assertEqual(len(aside), 2)

    def test_the_report_of_a_reading_with_none_prints_nothing_of_them(self):
        rows, status = self.measure_page(fleet_record())
        text = measure.report(rows, {PAGE: status})
        self.assertNotIn('unfinished', text); self.assertNotIn('did not finish', text)


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class FailedProbes(unittest.TestCase):
    """A11-1122: a channel whose probe an error of ours stopped is not the page's answer: its units are kept under `probe-failed`, in no figure, and the probe is named."""

    def measure_page(self, f1, f2=None, **flags):
        run = {PAGE: prediction()}
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2 if f2 is not None else fleet_record()]}, [run, run], **flags)
        return rows, status[PAGE]

    def kinds(self, rows, channel): return {r['kind'] for r in rows if r['channel'] == channel}

    def test_a_failed_typing_probe_and_a_failed_sweep_put_no_unit_in_the_figure(self):
        rows, status = self.measure_page(failed_on(fleet_record(), 'typedFeedback', 'links'))
        for channel in ('field', 'typed', 'links'): self.assertEqual(self.kinds(rows, channel), {'probe-failed'}, channel)
        self.assertEqual(self.kinds(rows, 'headings'), {'fleet-vs-passive', 'fleet-vs-fleet', 'passive-vs-passive'})
        self.assertEqual(sorted(status['failedProbes']), ['links', 'typedFeedback'])

    def test_a_failed_tab_walk_sets_the_stops_aside(self):
        rows, _ = self.measure_page(failed_on(fleet_record(), 'focusOrder'))
        self.assertEqual(self.kinds(rows, 'stops'), {'probe-failed'})

    def test_a_probe_that_fills_no_channel_is_named_and_sets_nothing_aside(self):
        base, _ = self.measure_page(fleet_record())
        rows, status = self.measure_page(failed_on(fleet_record(), 'stateChanges', step='the press walk'))
        self.assertEqual(rows, base)
        self.assertEqual(status['failedProbes'], {'stateChanges': {'step': 'the press walk', 'message': 'timed out'}})
        self.assertIn(f'  probes of ours that failed on {PAGE}: stateChanges (the press walk: timed out)', measure.report(rows, {PAGE: status}))

    def test_a_channel_with_nothing_heard_is_still_named(self):
        rows, status = self.measure_page(failed_on(fleet_record(links=()), 'links'))
        self.assertIn('links', status['failedProbes'])
        self.assertEqual([r for r in rows if r['channel'] == 'links' and r['kind'] == 'probe-failed'], [])

    def test_a_channel_that_failed_and_gave_up_on_a_limit_is_probe_failed(self):
        rows, status = self.measure_page(failed_on(swept(fleet_record(), links=('cap', 'error')), 'links'))
        self.assertEqual(self.kinds(rows, 'links'), {'probe-failed'})
        self.assertNotIn('unfinishedSweeps', status)
        self.assertEqual(measure.kind_of(False, False, True, True), 'probe-failed')

    def test_a_partial_reading_is_kept_as_probe_failed_and_not_dropped_as_unstable(self):
        rows, status = self.measure_page(failed_on(fleet_record(links=LINKS[:1]), 'links'))
        self.assertEqual(self.kinds(rows, 'links'), {'probe-failed'})
        self.assertNotIn('links', [u['channel'] for u in status['unstable']])

    def test_a_failure_in_the_second_capture_only_is_not_the_page_differing(self):
        base, _ = self.measure_page(fleet_record())
        rows, status = self.measure_page(fleet_record(), failed_on(fleet_record(links=LINKS[:1]), 'links'))
        self.assertEqual(self.kinds(rows, 'links'), {'fleet-vs-passive', 'passive-vs-passive'})
        self.assertEqual([r for r in rows if r['channel'] != 'links'], [r for r in base if r['channel'] != 'links'])
        self.assertNotIn('failedProbes', status); self.assertEqual(list(status['failedProbesSecond']), ['links'])
        self.assertIn('second fleet capture', measure.report(rows, {PAGE: status}))

    def test_a_page_with_none_of_the_thing_and_no_failure_is_read_as_before(self):
        record = fleet_record(links=()); record['capture']['observed'] = {'links': {'asked': True}}
        rows, status = self.measure_page(record, fleet_record(links=()))
        plain, plain_status = self.measure_page(fleet_record(links=()), fleet_record(links=()))
        self.assertEqual((rows, status), (plain, plain_status))
        self.assertNotIn('failedProbes', status)

    def test_the_report_gives_the_figure_with_them(self):
        rows, status = self.measure_page(failed_on(fleet_record(), 'typedFeedback'))
        main = [r for r in rows if r['kind'] == 'fleet-vs-passive']
        ok, n = sum(r['ok'] for r in main), len(main)
        text = measure.report(rows, {PAGE: status})
        self.assertIn(f'figure with the 4 units of channels a probe of ours failed on (probe-failed, in no figure) counted too: {ok + 4} of {n + 4} units agreed', text)
        self.assertIn(f'  probe failed on {PAGE}: field 1, typed 3', text)


def planned_by(record, caps, **forward):
    """`record` with the step plan the worker's capture marks (`sweepStepPlan`, made from the census) and, for each type named in `forward`, the `sweep` mark of a walk back that ended `budget` and went on as it says."""
    diagnostics = record['capture']['diagnostics']
    diagnostics.append({'event': 'sweepStepPlan', 'fromCensus': True, 'caps': dict(caps)})
    diagnostics.extend({'event': 'sweep', 'type': label, 'prevStop': 'budget', 'nextStop': 'exhausted', 'forward': went} for label, went in forward.items())
    return record


def walked_under(prediction_, plan, **lists):
    """`prediction_` with the sweep Foresay made under `plan` beside the whole-page one: `lists` are its lists of those it was made for."""
    prediction_['sweeps'][0]['planned'] = {'plan': plan, 'lists': {**{c: list(u) for c, u in LISTED.items()}, 'headings': ['Tabs, heading, level 1'], 'links': list(LINKS), **{c: list(u) for c, u in lists.items()}}, 'walks': {}}
    return prediction_


# A page of six links, a to f. The fleet's sweep went back from f for three steps and stopped on `budget`; it went on from there (`fromHere`) and met nothing new: f, e, d. Foresay's whole-page list is a to f.
WHOLE = tuple(f'{c}, link' for c in 'abcdef')
HALF = tuple(f'{c}, link' for c in 'fed')
PLAN = {'caps': {'link': 3}, 'forward': {'link': 'fromHere'}}


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
class PlannedSweeps(unittest.TestCase):
    """A11-805: a list whose fleet sweep ended on `budget` is compared with the walk Foresay made under the same step plan, and stays in the figure; where there is no such walk it is the fleet's partial walk, kept out and counted."""

    def fleet(self, links=HALF, stops=('budget', 'exhausted'), plan=True, forward='fromHere'):
        record = swept(fleet_record(links=links), links=stops)
        return planned_by(record, {'link': 3}, link=forward) if plan else record

    def walked(self, whole=WHOLE, plan=PLAN, **walk):
        made = prediction(); made['sweeps'][0]['lists']['links'] = list(whole)
        return walked_under(made, plan, **walk) if plan else made

    def measure_page(self, f1, runs=None, f2=None):
        runs = runs or [self.walked(links=HALF)] * 2
        rows, status = measure.measure([PAGE], {measure.slug(PAGE): [f1, f2 if f2 is not None else json.loads(json.dumps(f1))]}, [{PAGE: r} for r in runs])
        return rows, status[PAGE]

    def links(self, rows): return [r for r in rows if r['channel'] == 'links']

    def containers_after(self, run_has_plan=True, heading_went_on='fromHere', **stops):
        """A11-909: what a capture's landmarks, lists and frames are compared with, and the status, where its walks ended as `stops` say: Foresay's plain sweep lists each as `plain`, its sweep under the plan as `planned`."""
        ended = {**{c: ('exhausted', 'exhausted') for c in ('headings', 'landmarks', 'links', 'lists', 'frames')}, **stops}
        forward = {'heading': heading_went_on, 'link': 'fromHere'}
        caps = {'heading': 3, 'link': 3}
        fleet = planned_by(swept(fleet_record(), **ended), caps, **forward)
        plan = {'caps': caps, 'forward': forward}
        made = self.walked(plan=plan if run_has_plan else None)
        for ch in ('landmarks', 'lists', 'frames'):
            fleet['capture']['structure'][ch] = [f'fleet {ch}']
            made['sweeps'][0]['lists'][ch] = [f'plain {ch}']
            if run_has_plan: made['sweeps'][0]['planned']['lists'][ch] = [f'planned {ch}']
        rows, status = self.measure_page(fleet, [made, made])
        return {r['predicted'] for r in rows if r['channel'] in ('landmarks', 'lists', 'frames') and r['kind'] == 'fleet-vs-passive'}, status, rows

    def test_containers_walked_after_a_budget_heading_walk_are_compared_with_the_planned_walk(self):
        predicted, status, rows = self.containers_after(headings=('budget', 'exhausted'))
        self.assertEqual(predicted, {'planned landmarks', 'planned lists', 'planned frames'})
        self.assertEqual(status['movedSweeps'], ['landmarks', 'lists', 'frames'])
        self.assertEqual({r['channel'] for r in rows if r.get('moved')}, {'landmarks', 'lists', 'frames'})
        self.assertIn(f'walked after an earlier sweep stopped on its step budget, and so compared with the walk made under the same plan, on {PAGE}: landmarks, lists, frames', measure.report(rows, {PAGE: status}))

    def test_only_the_walks_made_after_the_budget_stop_are_compared_with_the_planned_walk(self):
        predicted, status, _ = self.containers_after(links=('budget', 'exhausted'))
        self.assertEqual(predicted, {'plain landmarks', 'planned lists', 'planned frames'})      # the landmarks are walked before the links
        self.assertEqual(status['movedSweeps'], ['lists', 'frames'])

    def test_with_no_budget_walk_the_containers_are_compared_with_the_plain_walk(self):
        predicted, status, _ = self.containers_after()
        self.assertEqual(predicted, {'plain landmarks', 'plain lists', 'plain frames'})
        self.assertNotIn('movedSweeps', status)

    def test_containers_with_no_planned_walk_are_compared_with_the_plain_walk(self):
        predicted, status, _ = self.containers_after(run_has_plan=False, headings=('budget', 'exhausted'))
        self.assertEqual(predicted, {'plain landmarks', 'plain lists', 'plain frames'})
        self.assertNotIn('movedSweeps', status)

    def test_after_a_budget_walk_that_went_on_in_a_way_the_model_does_not_make_nothing_is_moved(self):
        predicted, status, _ = self.containers_after(headings=('budget', 'exhausted'), heading_went_on='sideways')
        self.assertEqual(predicted, {'plain landmarks', 'plain lists', 'plain frames'})
        self.assertNotIn('movedSweeps', status)

    def test_a_container_walk_that_stopped_on_budget_itself_is_not_also_moved(self):
        _, status, _ = self.containers_after(headings=('budget', 'exhausted'), frames=('budget', 'exhausted'))
        self.assertEqual(status['movedSweeps'], ['landmarks', 'lists'])

    def moved_from(self, runs, counted=lambda ch: True):
        record = planned_by(swept(fleet_record(), headings=('budget', 'exhausted')), {'heading': 3}, heading='fromHere')
        return measure.moved_walks(record, {'caps': {'heading': 3}, 'forward': {'heading': 'fromHere'}}, runs, counted)

    def test_a_container_list_that_is_set_aside_is_not_moved(self):
        made = self.walked(plan={'caps': {'heading': 3}, 'forward': {'heading': 'fromHere'}})
        self.assertEqual(list(self.moved_from([made], lambda ch: ch != 'lists')), ['landmarks', 'frames'])

    def test_every_run_must_have_the_walk_or_no_container_list_is_moved(self):
        made = self.walked(plan={'caps': {'heading': 3}, 'forward': {'heading': 'fromHere'}})
        self.assertEqual(self.moved_from([made, self.walked(plan=None)]), {})

    def test_a_container_walk_that_gave_up_on_a_limit_of_its_own_is_not_moved(self):
        _, status, rows = self.containers_after(headings=('budget', 'exhausted'), lists=('exhausted', 'deadline'))
        self.assertEqual(status['movedSweeps'], ['landmarks', 'frames'])
        self.assertEqual({r['kind'] for r in rows if r['channel'] == 'lists'}, {'unfinished-sweep'})

    def test_a_budget_list_is_compared_with_the_walk_made_under_its_plan_and_stays_in_the_figure(self):
        rows, status = self.measure_page(self.fleet())
        links = self.links(rows)
        self.assertEqual({(r['kind'], r['ok'], r.get('planned')) for r in links if r['kind'] == 'fleet-vs-passive'}, {('fleet-vs-passive', True, True)})
        self.assertEqual(len([r for r in links if r['kind'] == 'fleet-vs-passive']), 3)
        self.assertEqual(status['plannedSweeps'], {'links': {'prev': 'budget', 'next': 'exhausted'}})
        self.assertNotIn('unfinishedSweeps', status)
        self.assertNotIn('unfinished-sweep', {r['kind'] for r in rows})

    def test_without_the_plan_the_same_list_is_compared_with_the_whole_page_and_misses(self):
        rows, _ = self.measure_page(self.fleet(plan=False), [self.walked(plan=None)] * 2)
        self.assertEqual(sum(r['ok'] for r in self.links(rows) if r['kind'] == 'fleet-vs-passive'), 1)      # one of the three is in the longest matching of f, e, d with a to f

    def test_a_wrong_link_before_the_stop_is_still_a_miss(self):
        wrong = ('f, link', 'x, link', 'd, link')
        rows, _ = self.measure_page(self.fleet(), [self.walked(links=wrong)] * 2)
        figure = [r for r in self.links(rows) if r['kind'] == 'fleet-vs-passive']
        self.assertEqual([(r['expected'], r['ok']) for r in figure], [('f, link', True), ('e, link', False), ('d, link', True)])
        self.assertNotEqual(figure[1]['predicted'], 'e, link')

    def test_a_wrong_link_after_the_stop_is_a_miss_too(self):
        tail = ('f, link', 'e, link', 'd, link', 'a, link', 'b, link')
        rows, _ = self.measure_page(self.fleet(links=tail, forward='fromTop'), [self.walked(plan={'caps': {'link': 3}, 'forward': {'link': 'fromTop'}}, links=('f, link', 'e, link', 'd, link', 'a, link', 'z, link'))] * 2)
        self.assertEqual([(r['expected'], r['ok']) for r in self.links(rows) if r['kind'] == 'fleet-vs-passive'], [(c, ok) for c, ok in zip(tail, (True, True, True, True, False))])

    def test_a_budget_list_with_no_walk_of_the_plan_is_kept_out_and_named(self):
        rows, status = self.measure_page(self.fleet(), [self.walked(plan=None)] * 2)
        self.assertEqual({r['kind'] for r in self.links(rows)}, {'unfinished-sweep'})
        self.assertEqual(status['unfinishedSweeps'], {'links': {'prev': 'budget', 'next': 'exhausted'}})
        self.assertNotIn('plannedSweeps', status)

    def test_a_walk_made_under_another_plan_is_not_the_fleets(self):
        for other in ({'caps': {'link': 4}, 'forward': {'link': 'fromHere'}}, {'caps': {'link': 3}, 'forward': {'link': 'fromTop'}}, {'caps': {'link': 3}, 'forward': {}}):
            rows, status = self.measure_page(self.fleet(), [self.walked(plan=other, links=HALF)] * 2)
            self.assertEqual({r['kind'] for r in self.links(rows)}, {'unfinished-sweep'}, other); self.assertIn('links', status['unfinishedSweeps'])

    def test_a_walk_that_failed_is_no_walk(self):
        made = self.walked(links=HALF); made['sweeps'][0]['planned']['error'] = 'RuntimeError: x'
        rows, _ = self.measure_page(self.fleet(), [made, made])
        self.assertEqual({r['kind'] for r in self.links(rows)}, {'unfinished-sweep'})

    def test_every_run_must_have_the_walk_or_the_list_is_kept_out(self):
        rows, status = self.measure_page(self.fleet(), [self.walked(links=HALF), self.walked(plan=None)])
        self.assertEqual({r['kind'] for r in self.links(rows)}, {'unfinished-sweep'}); self.assertIn('links', status['unfinishedSweeps'])

    def test_budget_one_way_and_deadline_the_other_is_still_unfinished(self):
        rows, status = self.measure_page(self.fleet(stops=('budget', 'deadline')))
        self.assertEqual({r['kind'] for r in self.links(rows)}, {'unfinished-sweep'})
        self.assertEqual(status['unfinishedSweeps'], {'links': {'prev': 'budget', 'next': 'deadline'}}); self.assertNotIn('plannedSweeps', status)

    def test_budget_in_the_other_direction_is_planned_too(self):
        rows, status = self.measure_page(self.fleet(stops=('exhausted', 'budget')))
        self.assertEqual(status['plannedSweeps'], {'links': {'prev': 'exhausted', 'next': 'budget'}})
        self.assertTrue(all(r.get('planned') for r in self.links(rows) if r['kind'] == 'fleet-vs-passive'))

    def test_a_record_with_no_step_plan_is_compared_as_before(self):
        rows, status = self.measure_page(self.fleet(plan=False))
        self.assertNotIn('unfinished-sweep', {r['kind'] for r in rows})
        self.assertNotIn('plannedSweeps', status); self.assertNotIn('unfinishedSweeps', status)
        self.assertFalse(any(r.get('planned') for r in rows))

    def test_the_record_says_where_the_walk_went_on_and_a_walk_the_model_does_not_make_is_kept_out(self):
        top = {'caps': {'link': 3}, 'forward': {'link': 'fromTop'}}
        rows, status = self.measure_page(self.fleet(forward='fromTop'), [self.walked(plan=top, links=HALF)] * 2)
        self.assertIn('links', status['plannedSweeps'])      # `fromTop` is followed with no edit: the record says it, and the walk made under the same plan holds it
        unknown = {'caps': {'link': 3}, 'forward': {'link': 'fromBottom'}}
        rows, status = self.measure_page(self.fleet(forward='fromBottom'), [self.walked(plan=unknown, links=HALF)] * 2)
        self.assertEqual({r['kind'] for r in self.links(rows)}, {'unfinished-sweep'}); self.assertIn('links', status['unfinishedSweeps'])

    def test_a_list_that_did_not_stop_on_budget_is_the_whole_pages_even_where_there_is_a_walk(self):
        rows, status = self.measure_page(self.fleet(links=WHOLE, stops=('exhausted', 'exhausted')), [self.walked(links=HALF)] * 2)
        self.assertFalse(any(r.get('planned') for r in rows)); self.assertNotIn('plannedSweeps', status)
        self.assertEqual([r['ok'] for r in self.links(rows) if r['kind'] == 'fleet-vs-passive'], [True] * 6)

    def test_a_list_set_aside_for_another_reason_keeps_its_kind(self):
        record = self.fleet(); record['capture']['observed']['focusOrder'] = {'asked': True, 'leftOpen': ['Menu, button, expanded']}
        rows, status = self.measure_page(record)
        self.assertEqual({r['kind'] for r in self.links(rows)}, {'page-state'}); self.assertNotIn('plannedSweeps', status)

    def test_the_report_says_how_many_units_are_of_planned_lists_and_names_them(self):
        rows, status = self.measure_page(self.fleet(), [self.walked(links=('f, link', 'x, link', 'd, link'))] * 2)
        text = measure.report(rows, {PAGE: status})
        self.assertIn("of those, 3 units are of lists the fleet's sweep stopped on its step budget, compared with Foresay's walk made under the same plan (planned): 2 agreed = 66.7%", text)
        self.assertIn(f"on {PAGE}: links (budget/exhausted)", text)

    def test_a_reading_with_no_planned_list_prints_nothing_of_them(self):
        rows, status = self.measure_page(fleet_record())
        self.assertNotIn('planned', measure.report(rows, {PAGE: status}))

