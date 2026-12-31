"""A11-1178: late words, moving parts and two versions of one reader, on small generated captures."""
import contextlib, io, json, os, unittest
from unittest import mock

from two_readers import __main__, captures, check, compare, explain, moments, pace, reasons, records
from two_readers.design import GUIDEPUP, OWN
from two_readers.test_explain import EPOCH, LOAD, PORT, Case, a_record, job

START = LOAD + 5000
ANSWER = 'Slow words'


def mark(event, ms, **more): return {'event': event, 'atMs': START + ms, **more}


def answering(announced='', steps=(), reload=False, code='w0rk'):
    """A record whose Enter is at 9200 ms. `steps` is [(ms after the start, key, late words or None, ms they came after the key)]."""
    record = a_record(probe={'routeChange': {'announced': announced, 'navigated': False}})
    capture = record['capture']
    capture['environment'] = {'workerCode': code}
    if reload: capture['diagnostics'].append(mark('afterPressReload', 9000))
    capture['diagnostics'] += [mark('routeChange', 9100, activating=True), mark('routeChange', 12000),
                               mark('walkPresses', 12500, walkEndedAtMs=EPOCH + START + 12500, pressTimes=[])]
    if steps:
        capture['diagnostics'].append(mark('ownNvdaRecord', 13000, steps=[{'sentAtEpochMs': EPOCH + START + at, 'key': key, 'utterances': [], 'closedMs': 700,
                                                                          **({'lateAnswer': {'phrase': words, 'ms': late}} if words else {})} for at, key, words, late in steps]))
    return record


def late_record(ms=2000, **more):
    return answering(ANSWER, [(5000, 'h', 'An earlier part', 300), (9200, 'enter', ANSWER, ms)], **more)


class Sets(Case):
    def loaded(self, sides=captures.Sides()):
        counted = {}
        for found in captures.load(captures.job_folders(self.jobs)): counted.setdefault(found.port, {GUIDEPUP: [], OWN: []})[found.reader].append(found)
        return sides.split(counted)

    def compared(self, sides=captures.Sides()):
        return compare.compare(self.loaded(sides), [PORT], draws=10, sides=sides)[0]

    def reasons_of(self, report, channel):
        return [row['reason'] for row in report['differences'] if row['channel'] == channel]


class LateWords(Sets):
    def test_late_words_stand_beside_how_long_the_other_side_listens(self):
        for reload in (False, True):
            with self.subTest(afterPressReload=reload):
                self.jobs = os.path.join(self.records, str(reload), 'jobs')
                self.set_of([answering()] * 3, [late_record(reload=reload)] * 3)
                result, full, summary = self.run_explain('--jobs', self.jobs)
                unit = next(u for u in result['units'] if u['phrase'] == f'announced: "{ANSWER}"')
                self.assertEqual({(late['group'], late['words'], late['ms'], late['closedMs']) for late in unit['late words']}, {(OWN, ANSWER, 2000, 700)})      # not the earlier part's
                self.assertIn('own late answer 1: 2000 to 2000 ms after the key, in 3 of 3 captures; the step closed at 700 to 700 ms; guidepup listens 500 ms', summary)
                self.assertIn(f"own late answer 1 '{ANSWER}'", full)
                self.assertNotIn(ANSWER, summary)

    def test_the_reason_and_the_empty_answer_of_the_same_field(self):
        self.set_of([answering()] * 3, [late_record()] * 3)
        report = self.compared()
        found = self.reasons_of(report, 'routeChange')
        self.assertEqual(len(found), 2)
        for reason in found:
            self.assertEqual(reason['why'], 'late words: own has the words 2000 to 2000 ms after the key, in 3 of 3 captures; guidepup listens 500 ms')
            self.assertEqual(reason['evidence'][0], {'capture': f'fj-1-o {PORT} own b1 pass 1', 'step': 'key 1', 'time': '2000 ms after the key'})
        self.assertIn('late words: 2 units', report['pages'][PORT]['reason']['why'])

    def test_an_answer_inside_the_listening_time_gives_no_late_reason(self):
        self.set_of([answering()] * 3, [late_record(ms=400)] * 3)
        for reason in self.reasons_of(self.compared(), 'routeChange'):
            self.assertEqual((reason['why'], reason['checked'][2]), ('reason not known', 'no late words account for it'))

    def test_one_capture_that_did_not_hear_it_late_gives_no_late_reason(self):
        self.set_of([answering()] * 3, [late_record(), late_record(), answering(ANSWER, [(9200, 'enter', None, 0)])])
        self.assertEqual({r['why'] for r in self.reasons_of(self.compared(), 'routeChange')}, {'reason not known'})

    def test_a_reader_whose_listening_time_nobody_has_read_is_missing_and_gives_no_reason(self):
        self.set_of([answering()] * 3, [late_record()] * 3)
        with mock.patch.dict(moments.LISTENS_MS, clear=True):
            _, _, summary = self.run_explain()
            self.assertEqual({r['why'] for r in self.reasons_of(self.compared(), 'routeChange')}, {'reason not known'})
        self.assertIn('guidepup listens for a time that is missing', summary)

    def test_each_part_of_a_keys_answer_starts_at_its_own_mark(self):
        for channel, start, end in (('escape', 'keyboardReturn', 'dialogEscape'), ('field', 'typingLanding', 'typedFeedback'), ('typed', 'typingLanding', 'typedFeedback'),
                                    ('focusContext', 'contextStartReload', 'focusContext')):
            with self.subTest(channel=channel):
                record = answering(steps=[(14000, 'a', 'before', 900), (16000, 'b', 'inside', 900), (18000, 'c', 'after', 900)])
                record['capture']['diagnostics'] += [mark(start, 15000), mark(end, 17000)]
                self.assertEqual([late['words'] for late in moments.late_answers(record['capture'], channel)], ['inside'])
        self.assertEqual(moments.late_answers(answering()['capture'], 'routeChange'), [])      # no record of our keys

    def test_a_route_changes_part_starts_where_the_activation_is_marked(self):
        capture = answering()['capture']
        capture['diagnostics'].insert(-2, mark('routeChange', 11000))
        self.assertEqual(moments.channel_span(capture, 'routeChange'), (START + 9100, START + 12000))

    def test_a_capture_with_no_walk_is_tied_by_when_it_was_captured(self):
        record = late_record()
        capture = record['capture']
        capture['diagnostics'] = [m for m in capture['diagnostics'] if m['event'] != 'walkPresses'] + [mark('done', 14000)]
        capture['capturedAt'] = '2027-01-15T08:00:20Z'      # EPOCH is 2027-01-15T08:00:00Z, and `done` is at START + 14000 = 20000
        self.assertEqual([late['words'] for late in moments.late_answers(capture, 'routeChange')], [ANSWER])
        self.assertEqual(moments.late_answers(capture, 'headings'), [])


ITEMS = ('Item one, link', 'Item two, link', 'Item three, link')


def reading(start, item, keyed=False):
    """A read-through that starts at page age `start` and meets one item of a rotating list; `keyed` holds the time of the key that said it."""
    record = a_record(start=start, transcript=['A page', ITEMS[item], 'The end'])
    if keyed:
        capture, at = record['capture'], LOAD + start * 1000
        capture['diagnostics'] += [{'event': 'walkPresses', 'atMs': at + 9000, 'walkEndedAtMs': EPOCH + at + 9000, 'pressTimes': []},
                                   {'event': 'ownNvdaRecord', 'atMs': at + 9003, 'steps': [{'sentAtEpochMs': EPOCH + at + 500, 'key': 'down', 'utterances': [{'phrase': ITEMS[item]}]}]}]
    return record


class Moving(Sets):
    def rotating(self):
        self.set_of([reading(7, 0), reading(8, 0), reading(11, 1)], [reading(17, 1, keyed=True), reading(18, 1, keyed=True), reading(21, 2, keyed=True)])

    def test_one_line_an_item_in_order_of_age(self):
        self.rotating()
        result, full, summary = self.run_explain('transcript', '1')
        items = result['units'][0]['items']
        self.assertEqual([item['words'] for item in items], list(ITEMS))
        self.assertIn('item 1: met in 2 captures; guidepup 2: part started at 7.0 to 8.0 s and ended at 8.0 to 9.0 s', summary)
        self.assertIn('item 2: met in 3 captures; guidepup 1: part started at 11.0 to 11.0 s and ended at 12.0 to 12.0 s; own 2: key at 17.5 to 18.5 s', summary)
        self.assertIn('item 3: met in 1 captures; own 1: key at 21.5 to 21.5 s', summary)
        self.assertNotIn('Item', summary)
        self.assertIn("item 2 'Item two, link'", full)

    def test_a_moving_part_is_the_reason_although_a_side_differs_from_itself(self):
        self.rotating()
        reason = self.reasons_of(self.compared(), 'transcript')[0]
        self.assertEqual(reason['why'], "a moving part: 3 items at this place, in turn by the page's age (at the key, or at the part's start where a capture holds no key time): item 1 (unit 3) met by guidepup 2, own 0 captures, at page age 7.0 to 8.0 s; item 2 (unit 1) met by guidepup 1, own 2 captures, at page age 11.0 to 18.5 s; item 3 (unit 4) met by guidepup 0, own 1 captures, at page age 21.5 to 21.5 s")
        self.assertEqual(reason['evidence'][-1], {'capture': f'fj-1-o {PORT} own b1 pass 3', 'step': 'key in transcript', 'time': 'page age 21.5 s'})
        self.assertNotIn('Item', json.dumps(reason))

    def test_the_key_orders_items_that_the_parts_start_cannot(self):
        late = reading(17, 2, keyed=True)
        late['capture']['diagnostics'][-1]['steps'][0]['sentAtEpochMs'] += 400      # the same start as the others, a later key
        self.set_of([reading(7, 0), reading(8, 0), reading(11, 1)], [reading(17, 1, keyed=True), reading(17, 1, keyed=True), late])
        self.assertIn('a moving part: 3 items', self.reasons_of(self.compared(), 'transcript')[0]['why'])

    def test_items_that_the_age_does_not_order_are_not_a_moving_part(self):
        self.set_of([reading(7, 0), reading(19, 0), reading(11, 1)], [reading(17, 1), reading(18, 1), reading(21, 2)])
        self.assertNotIn('a moving part', json.dumps(self.compared()))

    def test_one_odd_capture_at_the_end_is_the_page_and_not_a_moving_part(self):
        self.set_of([reading(7, 0), reading(8, 0), reading(9, 0)], [reading(10, 0), reading(11, 0), reading(12, 1)])
        self.assertTrue(self.reasons_of(self.compared(), 'transcript')[0]['why'].startswith('the page: own differs from itself'))

    def test_a_stop_of_guidepups_is_dated_by_its_tab_press(self):
        def walked(start, item, pressed=100): return a_record(start=start, stops=[ITEMS[item]], presses=(pressed,))
        # guidepup's third walk starts early and reaches its stop late: by the walk's start the two items would not stand apart
        self.set_of([walked(5, 0), walked(6, 0), walked(5, 1, 30000)], [walked(20, 0), walked(50, 1), walked(51, 1)])
        self.assertIn('a moving part: 2 items', self.reasons_of(self.compared(), 'stops')[0]['why'])

    def test_one_age_cannot_hold_two_items(self):
        self.assertFalse(moments.in_blocks([(1, 'a'), (1, 'b'), (2, 'b')]))
        self.assertTrue(moments.in_blocks([(1, 'a'), (1, 'a'), (2, 'b')]))

    def test_a_place_that_held_one_thing_has_no_line(self):
        self.set_of([reading(7, 0)] * 3, [a_record(start=17, transcript=['A page', 'The end'])] * 3)
        result, _, summary = self.run_explain('transcript', '1')
        self.assertEqual(result['units'][0]['items'], [])
        self.assertNotIn('over time', summary)

    def test_the_typed_words_have_the_fields_part(self):
        record = answering()
        record['capture']['diagnostics'] += [mark('typingLanding', 15000), mark('typedFeedback', 17000)]
        self.assertEqual(moments.channel_span(record['capture'], 'typed'), (START + 15000, START + 17000))

    def test_a_check_that_could_not_run_is_not_said_to_have_ruled_anything_out(self):
        unit = {'channel': 'typed', 'phrase': 'word'}
        found = captures.Capture('j', PORT, '/', 'b1', 1, OWN, {}, 'e', None, None, a_record())
        self.assertEqual(reasons.checks_run(unit, {OWN: [found]}), [])

    def test_sides_that_met_no_item_in_common_are_not_a_moving_part(self):
        self.set_of([reading(7, 0), reading(8, 0), reading(11, 1)], [reading(17, 2), reading(18, 2), reading(21, 2)])
        self.assertNotIn('a moving part', json.dumps(self.compared()))


class Versions(Sets):
    SIDES = captures.Sides(('new', 'old'), OWN)

    def versions(self):
        job(self.jobs, 'fj-1-old', OWN, [late_record(code='old')] * 3)
        job(self.jobs, 'fj-2-new', OWN, [answering(code='new')] * 3)
        job(self.jobs, 'fj-3-g', GUIDEPUP, [answering(code='old')] * 3)

    def test_two_versions_of_one_reader_are_compared(self):
        self.versions()
        report = self.compared(self.SIDES)
        self.assertEqual(report['worker codes'], {'new': {'new': 3}, 'old': {'old': 3}})
        self.assertEqual(report['pages'][PORT]['verdict'], 'apart')
        self.assertEqual({r['why'] for r in self.reasons_of(report, 'routeChange')}, {'reason not known'})      # our reader listens until the next key

    def test_explain_sets_the_versions_side_by_side_with_late_words_and_the_moving_part(self):
        self.versions()
        result, _, summary = self.run_explain('--sides', 'code', '--code', 'old', 'new', '--reader', OWN)
        self.assertEqual(result['captures'], {'new': 3, 'old': 3})
        self.assertIn('old late answer 1: 2000 to 2000 ms after the key, in 3 of 3 captures; the step closed at 700 to 700 ms; new listens until the next key', summary)

    def test_a_moving_part_between_two_versions(self):
        job(self.jobs, 'fj-1-old', OWN, [self.coded(reading(a, i), 'old') for a, i in ((7, 0), (8, 0), (11, 1))])
        job(self.jobs, 'fj-2-new', OWN, [self.coded(reading(a, i), 'new') for a, i in ((17, 1), (18, 1), (21, 2))])
        self.assertIn('a moving part: 3 items', self.reasons_of(self.compared(self.SIDES), 'transcript')[0]['why'])
        _, _, summary = self.run_explain('transcript', '1', '--sides', 'code', '--code', 'old', 'new')
        self.assertIn('item 2: met in 3 captures; old 1:', summary)

    def test_a_paced_capture_of_a_third_version_is_on_no_side(self):
        for code, group in (('old', explain.PACED), ('third', None)):
            found = captures.Capture('j', PORT, '/', 'b1', 1, OWN, {'ownPace': {}}, 'e', None, None, self.coded(a_record(), code))
            self.assertEqual(explain.group_of(found, self.SIDES), group, code)

    def coded(self, record, code):
        record['capture']['environment'] = {'workerCode': code}
        return record

    def test_explain_refuses_what_it_cannot_set_apart(self):
        self.versions()
        for args, said in ((['--code', 'old', 'new'], 'go with --sides code'), (['--sides', 'code', '--code', 'old'], 'exactly two codes, not 1'),
                           (['--sides', 'code', '--code', 'old', 'new'], 'compares one reader')):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()) as error:
                with self.assertRaises(SystemExit): self.run_explain(*args)
                self.assertIn(said, error.getvalue())


class Codes(unittest.TestCase):
    def refused(self, code, got):
        record = a_record()
        record['capture']['environment'] = {'workerCode': got}
        capture = captures.Capture('j', PORT, '/', 'b1', 1, OWN, {}, 'e', '2026-12-28T01:00:00Z', '2026-12-28T01:01:00Z', record)
        return [why for why in check.reasons(capture, code, {}, []) if why.startswith('worker code')]

    def test_two_codes_are_accepted_and_a_third_refused(self):
        for code in ('aaaa', 'bbbb'): self.assertEqual(self.refused({'aaaa', 'bbbb'}, code), [])
        self.assertEqual(self.refused({'aaaa', 'bbbb'}, 'cccc'), ['worker code cccc, not aaaa or bbbb'])

    def test_one_code_is_matched_whole(self):
        self.assertEqual(self.refused('aaaa', 'aa'), ['worker code aa, not aaaa'])
        self.assertEqual(self.refused({'aaaa'}, 'aa'), ['worker code aa, not aaaa'])

    def test_every_command_reads_the_codes_as_a_set(self):
        asked = []
        def counted_of(a, current):
            asked.append(a.code)
            raise SystemExit('enough')
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', counted_of):
            for command, out in (('check', []), ('compare', ['--out', 'o', '--detail', 'd']), ('records', ['--out', 'o', '--detail', 'd'])):
                with self.assertRaisesRegex(SystemExit, 'enough'): __main__.main([command, 'jobs', '--code', 'aa', 'bb', '--homes', 'h', *out])
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(pace.cli, 'counted_of', counted_of):
            with self.assertRaisesRegex(SystemExit, 'enough'): pace.main(['kept', 'fresh', '--kept-code', 'cc', 'dd', '--code', 'aa', 'bb', '--homes', 'h', '--out', 'o', '--detail', 'd'])
        self.assertEqual(asked, [{'aa', 'bb'}, {'aa', 'bb'}, {'aa', 'bb'}, {'cc', 'dd'}])

    def test_a_code_given_twice_as_an_option_keeps_both(self):
        asked = []
        def counted_of(a, current):
            asked.append(a.code)
            raise SystemExit('enough')
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', counted_of):
            with self.assertRaisesRegex(SystemExit, 'enough'): __main__.main(['check', 'jobs', '--code', 'aa', '--code', 'bb', '--homes', 'h'])
        self.assertEqual(asked, [{'aa', 'bb'}])

    def test_compare_takes_two_codes_of_one_reader(self):
        def sides(*argv, counted=None):
            report = {'pages': {}, 'verdicts': {}, 'units': {}, 'failed probes': [], 'read again': [], 'how often': {}, 'worker codes': {}}
            with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', return_value=(counted or {}, [], [])), \
                 mock.patch.object(compare, 'compare', return_value=(report, {})) as asked, mock.patch.object(__main__, 'write'), mock.patch.object(__main__, 'explain_apart'), contextlib.redirect_stdout(io.StringIO()):
                __main__.main(['compare', 'jobs', '--homes', 'h', '--out', 'o', '--detail', 'd', *argv])
            return asked.call_args.kwargs['sides']
        ours = {1: {GUIDEPUP: [], OWN: []}}
        self.assertEqual(sides('--code', 'bb', 'aa', '--sides', 'code', '--reader', OWN, counted={}), captures.Sides(('aa', 'bb'), OWN))
        self.assertEqual(sides('--code', 'bb', 'aa', counted={}), captures.Sides())
        for argv, said in ((['--code', 'aa', '--sides', 'code'], 'exactly two codes, not 1'), (['--code', 'aa', 'bb', '--sides', 'code'], 'of none: name one'),
                           (['--code', 'aa', '--reader', OWN], '--reader goes with --sides code')):
            with self.subTest(argv=argv), self.assertRaisesRegex(SystemExit, said): sides(*argv, counted=ours)


if __name__ == '__main__': unittest.main()
