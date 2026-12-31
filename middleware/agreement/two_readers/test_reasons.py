"""A11-1178: every page and unit that is not alike has a reason, on small made-up captures."""
import contextlib, io, json, os, tempfile, unittest
from unittest import mock

from two_readers import __main__, captures, check, compare, design, pace, reasons, records
from two_readers.design import GUIDEPUP, OWN
from two_readers.test_two_readers import CODE, PRESS, SERVED, a_capture, a_record, pressed, three, timed_out, with_failure

PORT = 18100
ADDRESS = 'http://10.1.2.3:18100/'
ALERT = f'page opened a JavaScript alert dialog: Secret words of the page at {ADDRESS}'
LINKS = ('A, link', 'Bee, link')


def marked(capture):
    """The load of the page, and the ends of the link sweep (4.5 s after it) and of the read-through (3 s)."""
    capture.record['capture']['diagnostics'] += [{'event': 'pageSettled', 'atMs': 1000, 'waitedMs': 0}, {'event': 'readThrough', 'atMs': 4000},
                                                 {'event': 'sweep', 'type': 'link', 'atMs': 5500}, {'event': 'routeChange', 'atMs': 7000}]
    return capture


def sides(guidepup=(), own=()):
    """Three marked captures a reader; each argument is three_'s variants."""
    return {GUIDEPUP: [marked(c) for c in three(GUIDEPUP, *guidepup)], OWN: [marked(c) for c in three(OWN, *own)]}


def failed(capture, message=ALERT, record=True):
    """The capture as a job keeps one that failed; without `record`, the manifest's entry is all there is."""
    capture.status, capture.http_status, capture.error = 'failed', 500, message
    capture.record = {'status': 500, 'capture': {'error': message}} if record else None
    return capture


def compared(counted, ports=(PORT,), refused=(), **kw): return compare.compare(counted, list(ports), draws=10, refused=refused, **kw)


def rows(report, channel='links'): return [row for row in report['differences'] if row['channel'] == channel]


class OldRecords(unittest.TestCase):
    """A page whose current records failed is compared where this run's captures of it are clean."""
    def test_it_is_compared(self):
        titled = {'status': 500, 'capture': {'error': ALERT, 'diagnostics': a_record()['capture']['diagnostics']}}
        untitled = {'status': 500, 'capture': {'error': ALERT}}
        for name, old in (('with a title', titled), ('without one', untitled)):
            with self.subTest(name):
                found = [a_capture(reader, f'w{i}', port=18129) for reader in (GUIDEPUP, OWN) for i in range(3)]
                served = [dict(SERVED[0], pages={'18129': {'path': '/', 'served': 'h1'}})]
                counted, refused, _ = check.check(found, CODE, {18129: [old, old]}, [served])
                plan = design.design([{'port': p, 'path': '/', 'live': 'x'} for p in (*design.PILOT, 18129)])
                self.assertIn(18129, plan['compared'])
                self.assertEqual(compared(counted, [18129], refused)[0]['pages'][18129], {'verdict': 'alike', 'units': {compare.ALIKE: 6}})

    def test_a_page_with_no_record_has_no_title_to_hold_it_to(self):
        self.assertEqual(check.reasons(a_capture(), CODE, {}, [SERVED]), [])

    def test_a_title_the_records_do_hold_still_refuses_another(self):
        capture = a_capture()
        capture.record['capture']['diagnostics'].append({'event': 'documentReady', 'title': 'Other'})
        self.assertIn('its title is not the one', ' '.join(check.reasons(capture, CODE, {PORT: [a_record()]}, [SERVED])))


class LeftOut(unittest.TestCase):
    def left_out(self, found):
        counted, refused, _ = check.check(found, CODE, {PORT: [a_record()]}, [SERVED])
        report, words = compared(counted, refused=refused)
        return report['pages'][PORT], report, words

    def test_a_page_whose_captures_failed_says_why_and_which(self):
        ours = [a_capture(OWN, f'w{i}') for i in range(3)]
        page, report, words = self.left_out([*(failed(a_capture(GUIDEPUP, f'w{i}')) for i in range(3)), *ours])
        self.assertEqual(page['verdict'], 'not compared')
        self.assertEqual(page['reason']['why'], 'captures that count: guidepup 0 and own 3; 3 a side are needed')
        self.assertEqual(page['reason']['evidence'][0], {'capture': 'fj-guidepup-w0 18100 guidepup w0 pass 1', 'why': 'it did not succeed: a JavaScript dialog (alert)', 'http status': 500})
        self.assertEqual(len(page['reason']['evidence']), 3)
        self.assertNotIn('Secret', json.dumps(report))
        self.assertNotIn('10.1.2.3', json.dumps(report))
        self.assertEqual(words['fj-guidepup-w0 18100 guidepup w0 pass 1'], f'it did not succeed: {ALERT}')

    def test_the_status_is_the_manifests_and_a_200_is_not_said(self):
        with tempfile.TemporaryDirectory() as folder:
            entry = {'page': f'http://h:{PORT}/', 'pass': 1, 'box': 'b1', 'status': 'failed', 'httpStatus': 500, 'error': 'x', 'file': None}
            with open(os.path.join(folder, 'manifest.json'), 'w', encoding='utf-8') as f: json.dump({'job': 'fj-1', 'captures': [entry]}, f)
            read = captures.load([folder])[0]
        self.assertEqual((read.status, read.http_status, read.error), ('failed', 500, 'x'))
        answered = a_capture()
        answered.http_status = 200
        self.assertNotIn('http status', reasons.refusal({'capture': answered, 'reasons': ['NVDA 1, not 2']}))

    def test_a_failed_capture_with_no_record_has_the_manifests_reason(self):
        page = self.left_out([failed(a_capture(), record=False)])[0]
        self.assertEqual(page['reason']['evidence'][0]['why'], 'it did not succeed: a JavaScript dialog (alert)')

    def test_a_record_that_was_not_fetched_is_said_to_be_missing(self):
        capture = a_capture()
        capture.status, capture.record = 'done', None
        self.assertEqual(self.left_out([capture])[0]['reason']['evidence'][0]['why'], 'it did not succeed: its record is not in the fetched job')

    def test_each_known_failure_is_named_and_no_other_message_is_shown(self):
        for message, said in ((ALERT, 'it did not succeed: a JavaScript dialog (alert)'),
                              ('page opened a JavaScript beforeunload dialog: ', 'it did not succeed: a JavaScript dialog (beforeunload)'),
                              ('capture exceeded the hard timeout of 480000 ms and was abandoned', 'it did not succeed: the hard timeout of 480000 ms'),
                              (f'the server answered HTTP 404 for "{ADDRESS}" so the document captured is an error page', 'it did not succeed: the page server answered HTTP 404'),
                              (f'after the dialog probe on "Secret words {ADDRESS}", NVDA is not known to be in browse mode', reasons.MESSAGE_ELSEWHERE),
                              ('page opened a JavaScript Secret dialog: x', reasons.MESSAGE_ELSEWHERE)):
            with self.subTest(said): self.assertEqual(reasons.public_refusal(f'it did not succeed: {message}'), said)
        for why in ('NVDA 1, not 2', 'it did not succeed: no structure'): self.assertEqual(reasons.public_refusal(why), why)

    def test_captures_replaced_by_a_longer_reading_are_named_and_owe_no_try(self):
        short = [a_capture(GUIDEPUP, f'w{i}') for i in range(3)]
        longer = [a_capture(OWN, f'w{i}', body={'screenReaderBackend': OWN, 'maxMs': check.MAX_MS}) for i in range(3)]
        self.assertEqual(check.check([*short, *longer], CODE, {PORT: [a_record()]}, [SERVED])[2], [])
        page, report, _ = self.left_out([*short, *longer])
        self.assertEqual(page['reason']['evidence'], [{'capture': c.name, 'why': check.REPLACED} for c in short])
        self.assertIn(short[0].name, report['captures'][PORT])

    def test_the_check_command_prints_no_failure_message(self):
        said = io.StringIO()
        counted = ({}, [{'capture': a_capture(), 'reasons': [f'it did not succeed: {ALERT}']}], [])
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', return_value=counted), contextlib.redirect_stdout(said):
            __main__.main(['check', 'jobs', '--code', 'c', '--homes', 'h'])
        self.assertIn('a JavaScript dialog (alert)', said.getvalue())
        self.assertNotIn('Secret', said.getvalue())

    def test_the_pace_command_prints_no_failure_message(self):
        said = io.StringIO()
        counted = ({}, [{'capture': a_capture(OWN), 'reasons': [f'it did not succeed: {ALERT}']}], [])
        report = ({'units': [], 'answers': {}, 'pace not held': {}}, {})
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(pace.cli, 'counted_of', return_value=counted), mock.patch.object(pace, 'report', return_value=report), \
             tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(said), self.assertRaises(SystemExit):
            pace.main(['kept', 'fresh', '--kept-code', 'c', '--code', 'c', '--homes', 'h', '--out', os.path.join(folder, 'o'), '--detail', os.path.join(folder, 'd')])
        self.assertIn('a JavaScript dialog (alert)', said.getvalue())
        self.assertNotIn('Secret', said.getvalue())

    def test_no_capture_and_too_few_each_say_so(self):
        self.assertEqual(self.left_out([])[0]['reason'], {'by': 'tool', 'why': 'no capture of this page in this run', 'evidence': []})
        page = self.left_out([a_capture(reader, f'w{i}') for reader in (GUIDEPUP, OWN) for i in range(2)])[0]
        self.assertEqual(page['reason']['why'], 'captures that count: guidepup 2 and own 2; 3 a side are needed')


class Units(unittest.TestCase):
    def test_the_clock(self):
        by_reader = sides()
        by_reader[OWN][0].record['capture']['observed']['links']['stop']['next'] = 'deadline'
        row = rows(compared({PORT: by_reader})[0])[0]
        self.assertEqual(row['reason'], {'by': 'tool', 'why': 'the clock cut it: own in 1 of 3 captures', 'evidence': [{'capture': by_reader[OWN][0].name, 'step': 'sweep link', 'time': 'page age 4.5 s'}]})

    def test_a_part_the_clock_skipped_names_the_probe_and_no_time(self):
        by_reader = sides()
        by_reader[OWN][0].record['capture']['observed']['routeChange'] = {'asked': False, 'why': 'the capture ran out of time before the route-change probe'}
        row = rows(compared({PORT: by_reader})[0], 'routeChange')[0]
        self.assertEqual(row['reason']['evidence'], [{'capture': by_reader[OWN][0].name, 'step': 'routeChange'}])

    def test_a_read_through_that_was_cut(self):
        by_reader = sides()
        by_reader[OWN][0].record['capture']['diagnostics'].append({'event': 'readThrough', 'atMs': 4000, 'stopReason': 'deadline'})
        row = rows(compared({PORT: by_reader})[0], 'transcript')[0]
        self.assertEqual(row['reason']['evidence'], [{'capture': by_reader[OWN][0].name, 'step': 'readThrough', 'time': 'page age 3.0 s'}])

    def test_the_page(self):
        by_reader = sides(own=({'links': LINKS}, {}))
        row = rows(compared({PORT: by_reader})[0])[1]
        self.assertEqual(row['reason'], {'by': 'tool', 'why': 'the page: own differs from itself (present in 1, absent in 2)', 'evidence': [
            {'capture': by_reader[OWN][0].name, 'step': 'sweep link', 'time': 'page age 4.5 s', 'unit': 'present'},
            {'capture': by_reader[OWN][1].name, 'step': 'sweep link', 'time': 'page age 4.5 s', 'unit': 'absent'}]})

    def test_a_side_whose_first_capture_lacks_the_unit_still_pairs_one_that_has_it(self):
        by_reader = sides(own=({}, {'links': LINKS}))
        self.assertEqual([e['unit'] for e in rows(compared({PORT: by_reader})[0])[1]['reason']['evidence']], ['present', 'absent'])

    def test_no_mark_means_no_step_and_no_time(self):
        by_reader = {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN, {'links': LINKS}, {})}
        self.assertEqual(rows(compared({PORT: by_reader})[0])[1]['reason']['evidence'][0], {'capture': by_reader[OWN][0].name, 'unit': 'present'})

    def test_a_unit_with_no_rule_reads_reason_not_known(self):
        row = rows(compared({PORT: sides(own=({'links': LINKS},))})[0])[1]
        self.assertEqual(row['reason'], {'by': 'tool', 'why': 'reason not known', 'checked': ['the clock cut neither side', 'each side agrees with itself']})


class Pages(unittest.TestCase):
    def test_units_are_counted_by_reason_with_the_first_of_each(self):
        by_reader = sides(guidepup=({'transcript': ('A page', 'x')}, {}), own=({'links': ('A, link', 'Bee, link')},))
        why = compared({PORT: by_reader})[0]['pages'][PORT]['reason']
        self.assertEqual(why['why'], 'reason not known: 2 units; the page: 1 unit')
        self.assertEqual({(e['channel'], e['number']) for e in why['evidence']}, {('transcript', 1)})

    def test_a_probe_that_failed_is_the_pages_reason_though_no_unit_is_made(self):
        by_reader = sides()
        with_failure(by_reader[OWN][0], 'links', step='the link sweep')
        page = compared({PORT: by_reader})[0]['pages'][PORT]
        self.assertEqual(page['verdict'], compare.NOT_ASKED)
        self.assertEqual(page['reason'], {'by': 'tool', 'why': 'a probe of ours failed: links, whose channels give no unit', 'evidence': [{'capture': by_reader[OWN][0].name, 'step': 'the link sweep'}]})


def mixed():
    """A report with every kind of page: alike, apart, moving, cut, a probe failed, not compared."""
    counted = {PORT: sides(), 18101: sides(own=({'links': LINKS},)), 18102: sides(own=({'links': LINKS}, {})), 18103: sides(), 18104: sides()}
    counted[18103][OWN][0].record['capture']['observed']['links']['stop']['next'] = 'deadline'
    timed_out(counted[18104][OWN][0])
    for port, by_reader in counted.items():
        for capture in (c for found in by_reader.values() for c in found): capture.port = port
    return compared(counted, [PORT, 18101, 18102, 18103, 18104, 18105])[0]


class Whole(unittest.TestCase):
    def test_nothing_that_is_not_alike_is_without_a_reason(self):
        report = mixed()
        self.assertEqual({p['verdict'] for p in report['pages'].values()}, {'alike', 'apart', 'varies', 'cut by the clock', compare.NOT_ASKED, 'not compared'})
        for port, page in report['pages'].items():
            with self.subTest(port): self.assertEqual('reason' in page, page['verdict'] != 'alike')
        for found in [p['reason'] for p in report['pages'].values() if 'reason' in p] + [row['reason'] for row in report['differences']]:
            self.assertTrue(found['why'])
        self.assertTrue(report['differences'])


class Persons(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.report = self.path('report.json')
        self.by_reader = sides(own=({'links': LINKS},))
        self.capture = self.by_reader[OWN][0].name
        self.write(self.report, compared({PORT: self.by_reader})[0])
        self.stored = self.path('reasons.json')

    def path(self, name): return os.path.join(self.folder, name)

    def write(self, path, value):
        with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)

    def read(self, path):
        with open(path, encoding='utf-8') as f: return json.load(f)

    def give(self, unit=('links', '2'), page=PORT, evidence=None, why='a made-up reason'):
        __main__.main(['reason', self.stored, '--report', self.report, '--page', str(page), *(['--unit', *unit] if unit else []), '--by', 'owner', '--why', why,
                       '--evidence', *(evidence or [self.capture])])

    def refused(self, **kw):
        with self.assertRaises(SystemExit) as raised: self.give(**kw)
        self.assertFalse(os.path.exists(self.stored))
        return str(raised.exception)

    def test_it_is_stored_as_a_persons_with_its_evidence_and_the_units_words(self):
        self.give()
        self.give(unit=None)
        unit, page = self.read(self.stored)
        self.assertEqual(unit, {'by': 'person', 'role': 'owner', 'why': 'a made-up reason', 'evidence': [{'capture': self.capture}], 'page': PORT, 'channel': 'links', 'number': 2,
                                'words hash': reasons.words_hash('Bee, link', 0)})
        self.assertNotIn('words hash', page)

    def test_what_is_refused(self):
        self.assertIn('no capture of page 18100 named nowhere', self.refused(evidence=['nowhere']))
        self.assertIn('not a unit the report has', self.refused(unit=('links', '0')))
        self.assertIn('no page 1', self.refused(page=1))
        self.assertIn('who gives it and why', self.refused(why=' '))
        with self.assertRaisesRegex(ValueError, 'who gives it and why'): reasons.of_a_person(self.read(self.report), PORT, ('links', 2), ' ', 'x', [self.capture])
        self.assertIn('--unit takes a channel', self.refused(unit=('nothing', '1')))
        self.assertIn('--unit takes a channel', self.refused(unit=('links', 'one')))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            __main__.main(['reason', self.stored, '--report', self.report, '--page', '18100', '--by', 'owner', '--why', 'x'])
        with self.assertRaisesRegex(ValueError, 'needs the evidence'): reasons.of_a_person(self.read(self.report), PORT, None, 'owner', 'x', [])

    def test_a_page_that_is_alike_takes_none(self):
        self.write(self.report, compared({PORT: sides()})[0])
        self.assertIn('page 18100 is alike', self.refused(unit=None))

    def test_it_does_not_move_to_another_time_the_same_words_are_said(self):
        twice = sides(own=({'links': ('A, link', 'Bee, link', 'Bee, link')},))
        first, second = [row for row in compared({PORT: twice})[0]['differences'] if row['words hash'] in (reasons.words_hash('Bee, link', 0), reasons.words_hash('Bee, link', 1))]
        self.assertNotEqual(first['words hash'], second['words hash'])

    def test_a_report_that_lists_no_captures_is_refused_in_words(self):
        report = self.read(self.report)
        del report['captures']
        self.write(self.report, report)
        self.assertIn('lists no captures', self.refused())

    def compare_with_stored(self, by_reader):
        said, errors = io.StringIO(), io.StringIO()
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', return_value=({PORT: by_reader}, [], [])), mock.patch.object(__main__, 'explain_apart'), \
             mock.patch.object(__main__.design, 'design', return_value={'compared': [PORT, 18105]}), mock.patch.object(__main__.design, 'development_pages'), contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors):
            __main__.main(['compare', 'jobs', '--code', 'c', '--homes', 'h', '--out', self.path('out.json'), '--detail', self.path('detail.json'), '--reasons', self.stored])
        return self.read(self.path('out.json')), said.getvalue(), errors.getvalue()

    def test_compare_puts_it_beside_the_tools_reason(self):
        self.give()
        self.give(unit=None)
        report, said, errors = self.compare_with_stored(self.by_reader)
        theirs = [{'by': 'person', 'role': 'owner', 'why': 'a made-up reason', 'evidence': [{'capture': self.capture}]}]
        row = rows(report)[1]
        self.assertEqual((row['reasons by a person'], row['reason']['why']), (theirs, 'reason not known'))
        self.assertEqual(report['pages'][str(PORT)]['reasons by a person'], theirs)
        self.assertNotIn(reasons.NOT_APPLIED, report)
        self.assertIn('page 18105 not compared: no capture of this page in this run', said)
        self.assertEqual(errors, '')

    def test_compare_does_not_count_one_whose_units_words_have_changed(self):
        self.give()
        report, _, errors = self.compare_with_stored(sides(own=({'links': ('A, link', 'Cee, link')},)))
        self.assertNotIn('reasons by a person', rows(report)[1])
        self.assertIn('the words of page 18100 links 2 have changed', report[reasons.NOT_APPLIED][0]['why not'])
        self.assertIn('was not applied', errors)

    def test_the_left_out_pages_are_printed_with_their_captures(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            __main__.print_left_out({'pages': {PORT: {'verdict': 'not compared', 'reason': {'why': 'w', 'evidence': [{'capture': 'c', 'why': 'x'}]}}}})
        self.assertEqual(said.getvalue(), 'page 18100 not compared: w\n  c: x\n')


if __name__ == '__main__': unittest.main()
