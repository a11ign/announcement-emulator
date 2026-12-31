"""A11-1050: the design, which captures count, how a unit is sorted and the records part, on small made-up records."""
import copy, dataclasses, json, os, tempfile, unittest
from unittest import mock

from two_readers import __main__, captures, channels, check, compare, design, records
from two_readers.design import GUIDEPUP, OWN

CODE, EDGE = 'abc123', '156.0.0.0'
TITLE = 'A page - Profile 1 - Microsoft\u200b Edge'
SERVED = [{'event': 'start', 'startedAt': '2026-12-28T00:00:00+00:00', 'pid': 1, 'commit': 'c0', 'pages': {'18100': {'path': '/', 'served': 'h1'}}}]


def a_record(reader=GUIDEPUP, links=('A, link', 'B, link'), stops=('A, link', 'B, link'), transcript=('A page',)):
    capture = {'structure': {'headings': [], 'landmarks': [], 'formFields': [], 'graphics': [], 'links': list(links), 'lists': [], 'frames': []},
               'interaction': {'focusOrder': list(stops)}, 'transcript': list(transcript),
               'environment': {'workerCode': CODE, 'screenReaderVersion': '2026.3.2', 'browserVersion': EDGE, 'screenReaderBackend': reader},
               'cleanStart': {'screenReader': 'new', 'browserProfile': 'new'},
               'observed': {'links': {'asked': True, 'stop': {'prev': 'exhausted', 'next': 'exhausted'}}, 'frames': {'asked': True, 'stop': {'prev': 'exhausted', 'next': 'exhausted'}}},
               'diagnostics': [{'event': 'pageLoaded'}, {'event': 'documentReady', 'title': TITLE}]}
    if reader == OWN: capture['diagnostics'].append({'event': 'documentReadThrough', 'documentApis': ['virtualBuffer']})
    return {'status': 200, 'capturedAt': '2026-12-28T01:00:00+00:00', 'capture': capture}


def a_capture(reader=GUIDEPUP, box='w1', port=18100, body=None, seconds=100, **record):
    return captures.Capture(job=f'fj-{reader}-{box}', port=port, path='/', box=box, number=1, reader=reader, body=body or {'screenReaderBackend': reader}, edge=EDGE,
                            started='2026-12-28T01:00:00+00:00', finished=f'2026-12-28T01:{seconds // 60:02d}:{seconds % 60:02d}+00:00', record=a_record(reader, **record))


def three(reader, *variants):
    """Three captures of a reader on three boxes; `variants` are the records' fields for each, the last repeated."""
    variants = variants or ({},)
    return [a_capture(reader, f'w{i}', **variants[min(i, len(variants) - 1)]) for i in range(3)]


def records_of_page(**record): return {18100: [a_record(**record)]}


def why(capture): return check.reasons(capture, CODE, records_of_page(), [SERVED])


def classes(by_reader, channel='links'):
    return {(u['number'], compare.classify(u)) for u in compare.page_units(by_reader) if u['channel'] == channel}


class WhichReader(unittest.TestCase):
    def read(self, body, *records):
        """The readers of a fetched job whose captures left these records; None left none."""
        with tempfile.TemporaryDirectory() as folder:
            entries = []
            for number, record in enumerate(records):
                name = f'{number}.json'
                if record:
                    with open(os.path.join(folder, name), 'w', encoding='utf-8') as f: json.dump(record, f)
                entries.append({'page': f'http://192.0.2.1:{18100 + number}/', 'pass': 1, 'box': 'w1', 'status': 'done' if record else 'failed', 'file': name if record else None})
            with open(os.path.join(folder, 'manifest.json'), 'w', encoding='utf-8') as f: json.dump({'job': 'fj-1', 'body': body, 'captures': entries}, f)
            return [capture.reader for capture in captures.load([folder])]

    def test_a_job_that_names_none_is_of_the_reader_its_captures_name_a_failed_one_among_them(self):
        self.assertEqual(self.read({}, None, a_record(OWN)), [OWN, OWN])
        self.assertEqual(self.read({}, a_record(GUIDEPUP)), [GUIDEPUP])

    def test_the_reader_a_job_names_is_its_reader_whatever_a_record_says(self):
        self.assertEqual(self.read({'screenReaderBackend': GUIDEPUP}, a_record(OWN)), [GUIDEPUP])


class Design(unittest.TestCase):
    def pages(self):
        ports = sorted({*design.PILOT, 18129, 18149, *design.FROZEN_PAGE_PORTS, *range(18200, 18222)})
        return [{'port': p, 'path': '/', 'live': 'x'} for p in ports]

    def test_every_page_once_pilot_first_reader_order_alternating(self):
        plan = design.design(self.pages())
        read = [p for batch in plan['batches'] for p in batch['ports']]
        self.assertEqual(sorted(read), sorted(p['port'] for p in self.pages()))
        self.assertEqual(plan['batches'][0]['ports'], list(design.PILOT))
        self.assertEqual([b['readers'][0] for b in plan['batches'][:4]], [GUIDEPUP, OWN, GUIDEPUP, OWN])
        self.assertTrue(all(len(b['ports']) <= 9 for b in plan['batches']))
        self.assertEqual([b['part'] for b in plan['batches']], [(n // 5) + 1 for n in range(len(plan['batches']))])

    def test_no_page_is_left_out_and_a_page_with_its_own_body_has_its_own_job(self):
        plan = design.design(self.pages())
        self.assertEqual(plan['compared'], [p['port'] for p in self.pages()])
        self.assertNotIn('apart', plan)
        for port in (18129, 18149): self.assertEqual([b['passes'] for b in plan['batches'] if port in b['ports']], [design.PASSES])
        for port in design.FROZEN_PAGE_PORTS: self.assertEqual([b['ports'] for b in plan['batches'] if port in b['ports']], [[port]])

    def test_bodies_start_clean_and_freeze_only_two_pages(self):
        self.assertEqual(design.body(OWN, 18100), {'screenReaderBackend': OWN, 'reuseScreenReader': False, 'reuseBrowser': False})
        self.assertEqual(design.body(OWN, 18149)['frozenPage'], {})
        self.assertEqual(design.body(OWN, 18100, max_ms=480000)['maxMs'], 480000)

    def test_a_pilot_page_that_is_missing_is_refused(self):
        with self.assertRaises(ValueError): design.design([{'port': 18100, 'path': '/', 'live': 'x'}])


class Committed(unittest.TestCase):
    def test_the_committed_design_holds_every_page_the_tool_compares(self):
        """The committed file records A11-1050's run, which set two pages apart; the tool now compares every one."""
        with open(os.path.join(design.check_pages.HERE, '..', 'results', 'two-readers-a11-1050', 'design.json'), encoding='utf-8') as f: committed = json.load(f)
        self.assertEqual((len(committed['compared']), committed['apart']), (127, [18129, 18149]))
        self.assertEqual(sorted(committed['compared'] + committed['apart']), design.design(design.development_pages())['compared'])


class Loaded(unittest.TestCase):
    def test_a_capture_that_never_started_is_not_a_capture(self):
        """A cancelled job lists the captures it never ran; taken for failed ones, each would be owed a try."""
        ran = {'page': 'http://h:18100/', 'pass': 1, 'box': 'b1', 'status': 'done', 'file': 'ran.json', 'startedAt': '2026-12-28T01:00:00Z', 'finishedAt': '2026-12-28T01:01:00Z'}
        waiting = dict(ran, page='http://h:18101/', status='pending', file='waiting.json', startedAt=None, finishedAt=None)
        failed = dict(ran, page='http://h:18102/', status='failed', file=None)
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, 'manifest.json'), 'w', encoding='utf-8') as f: json.dump({'job': 'fj-1', 'captures': [ran, waiting, failed]}, f)
            self.assertEqual([c.port for c in captures.load([folder])], [18100, 18102])


class Counts(unittest.TestCase):
    def test_a_good_capture_of_each_reader_counts(self):
        self.assertEqual(why(a_capture()), [])
        self.assertEqual(why(a_capture(OWN)), [])

    def refused(self, change, reader=GUIDEPUP):
        capture = a_capture(reader)
        change(capture.record['capture'])
        return why(capture)

    def test_each_reason(self):
        cases = {'it did not succeed': lambda c: c.pop('structure'),
                 'worker code old': lambda c: c['environment'].update(workerCode='old'),
                 'NVDA 2026.1.1': lambda c: c['environment'].update(screenReaderVersion='2026.1.1'),
                 'Edge 1': lambda c: c['environment'].update(browserVersion='1'),
                 'reader own': lambda c: c['environment'].update(screenReaderBackend=OWN),
                 'it did not start clean': lambda c: c.pop('cleanStart'),
                 'load did not end': lambda c: c['diagnostics'].append({'event': 'pageLoadTimedOut'}),
                 'or is not said to have': lambda c: c['diagnostics'].pop(0),
                 'title is not the one': lambda c: c['diagnostics'].append({'event': 'documentReady', 'title': 'Other'}),
                 'no frame sweep': lambda c: c['observed'].pop('frames')}
        for reason, change in cases.items():
            with self.subTest(reason): self.assertIn(reason, ' '.join(self.refused(change)))

    def test_a_reused_browser_is_not_a_clean_start(self):
        self.assertIn('it did not start clean', self.refused(lambda c: c['cleanStart'].update(browserProfile='reused')))

    def test_a_page_the_server_log_does_not_name_is_refused(self):
        self.assertIn("what served the page is not in the page server's log", check.reasons(a_capture(), CODE, records_of_page(), [[]]))

    def test_ours_must_be_read_through_the_virtual_buffer(self):
        self.assertIn('virtual buffer', ' '.join(self.refused(lambda c: c['diagnostics'][-1].update(documentApis=['virtualBuffer', 'uia']), OWN)))

    def test_frame_sweep(self):
        def swept(stops, trips=0):
            return check.frames_swept({'observed': {'frames': {'asked': True, 'stop': stops}}, 'diagnostics': [{'event': 'sweep', 'type': 'frame', 'prevTrips': trips, 'nextTrips': 0}]})
        self.assertTrue(swept({'prev': 'exhausted', 'next': 'exhausted'}))
        self.assertFalse(swept({'prev': 'exhausted', 'next': 'deadline'}))
        self.assertFalse(swept({'prev': 'budget', 'next': 'budget'}))
        self.assertTrue(swept({'prev': 'budget', 'next': 'budget'}, trips=1))
        self.assertFalse(swept({}))
        self.assertFalse(check.frames_swept({'observed': {'frames': {'asked': False, 'stop': {'prev': 'exhausted'}}}}))

    def test_one_more_try_on_the_same_box_and_no_more(self):
        bad = a_capture(); bad.record['capture'].pop('cleanStart')
        again_bad = dataclasses.replace(bad, job='fj-retry')
        args = (CODE, records_of_page(), [SERVED])
        slot = {'port': 18100, 'reader': GUIDEPUP, 'box': 'w1'}
        self.assertEqual(check.check([bad], *args)[2], [slot])
        for failures in (1, 2, 3): self.assertEqual(check.check([bad] + [again_bad] * failures, *args, retry_jobs={'fj-retry'})[2], [], failures)
        counted, refused, retries = check.check([bad, dataclasses.replace(a_capture(), job='fj-retry')], *args, retry_jobs={'fj-retry'})
        self.assertEqual((len(counted[18100][GUIDEPUP]), len(refused), retries), (1, 1, []))

    def test_the_edge_notice_is_refused_wherever_the_comparison_reads_it(self):
        notice = 'Send feedback button removed from toolbar'
        places = {'title': lambda c: c['diagnostics'][1].update(title=notice), 'transcript': lambda c: c['transcript'].append(notice),
                  'structure': lambda c: c['structure']['links'].append(notice), 'interaction': lambda c: c['interaction']['focusOrder'].append(notice)}
        for reader in (GUIDEPUP, OWN):
            for where, plant in places.items():
                capture = a_capture(reader); plant(capture.record['capture'])
                self.assertIn(check.EDGE_NOTICE_REASON, why(capture), (reader, where))
            logged = a_capture(reader); logged.record['capture']['diagnostics'].append({'event': 'spoke', 'text': notice})
            self.assertEqual(why(logged), [], reader)

    def test_the_edge_notice_is_counted_by_reader(self):
        refused = [{'capture': a_capture(OWN), 'reasons': [check.EDGE_NOTICE_REASON, 'another']}, {'capture': a_capture(), 'reasons': ['another']}]
        self.assertEqual(check.edge_notice_count(refused), {GUIDEPUP: 0, OWN: 1})

    def test_a_later_pass_on_the_same_box_is_not_the_retry(self):
        bad = a_capture(); bad.record['capture'].pop('cleanStart')
        other_passes = [dataclasses.replace(a_capture(), job=f'fj-pass-{n}') for n in (2, 3)]
        slot = {'port': 18100, 'reader': GUIDEPUP, 'box': 'w1'}
        args = (CODE, records_of_page(), [SERVED])
        self.assertEqual(check.check([bad] + other_passes, *args)[2], [slot])
        self.assertEqual(check.check([bad, bad] + other_passes, *args)[2], [slot, slot])

    def test_a_longer_reread_replaces_the_pages_first_captures(self):
        longer = a_capture(box='w2', body={'screenReaderBackend': GUIDEPUP, 'maxMs': 480000})
        counted = check.check([a_capture(), longer], CODE, records_of_page(), [SERVED])[0]
        self.assertEqual(counted[18100][GUIDEPUP], [longer])

    def test_a_page_served_two_ways_does_not_count(self):
        later = copy.deepcopy(SERVED[0]); later.update(startedAt='2026-12-28T02:00:00+00:00', pid=2); later['pages']['18100']['served'] = 'h2'
        after = a_capture(box='w2'); after.record['capturedAt'] = '2026-12-28T03:00:00+00:00'
        counted, refused, _ = check.check([a_capture(), after], CODE, records_of_page(), [SERVED + [later]])
        self.assertEqual(counted, {})
        self.assertEqual(len(refused), 2)


class Sorted(unittest.TestCase):
    def test_alike(self):
        self.assertEqual(classes({GUIDEPUP: three(GUIDEPUP), OWN: three(OWN)}), {(0, compare.ALIKE), (1, compare.ALIKE)})

    def test_a_difference_of_ours_is_a_candidate_then_caused(self):
        by_reader = {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN, {'links': ('A, link', 'Bee, link')})}
        self.assertEqual(classes(by_reader), {(0, compare.ALIKE), (1, compare.CANDIDATE), (2, compare.CANDIDATE)})
        again = {reader: found + found for reader, found in by_reader.items()}
        self.assertEqual(classes(again), {(0, compare.ALIKE), (1, compare.CAUSED), (2, compare.CAUSED)})

    def test_the_same_difference_in_one_capture_of_three_is_the_pages(self):
        by_reader = {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN, {'links': ('A, link', 'Bee, link')}, {})}
        self.assertEqual(classes(by_reader), {(0, compare.ALIKE), (1, compare.THE_PAGE), (2, compare.THE_PAGE)})

    def test_a_phrase_said_twice_is_two_units(self):
        by_reader = {GUIDEPUP: three(GUIDEPUP, {'links': ('A, link', 'A, link')}), OWN: three(OWN, {'links': ('A, link',)})}
        self.assertEqual(classes(by_reader), {(0, compare.ALIKE), (1, compare.CANDIDATE)})

    def test_a_sweep_cut_by_the_clock_is_never_called_alike(self):
        for both in (False, True):
            by_reader = {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN)}
            for reader in (OWN, GUIDEPUP) if both else (OWN,): by_reader[reader][0].record['capture']['observed']['links']['stop']['next'] = 'deadline'
            self.assertEqual({c for _, c in classes(by_reader)}, {compare.NOT_ASKED})

    def test_a_probe_skipped_and_a_read_through_cut_are_cuts(self):
        self.assertTrue(channels.cut({'observed': {'routeChange': {'asked': False, 'why': 'the capture ran out of time before the probe could ask the page'}}}, 'routeChange'))
        self.assertTrue(channels.cut({'diagnostics': [{'event': 'readThrough', 'stopReason': 'deadline'}]}, 'transcript'))
        self.assertFalse(channels.cut({'diagnostics': [{'event': 'readThrough', 'stopReason': 'repeatBottom'}]}, 'transcript'))

    def test_a_channel_the_clock_cut_with_nothing_said_is_not_alike(self):
        by_reader = {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN)}
        for capture in by_reader[OWN]: capture.record['capture']['observed']['routeChange'] = {'asked': False, 'why': 'the capture ran out of time before the route-change probe'}
        self.assertEqual({c for _, c in classes(by_reader, 'routeChange')}, {compare.NOT_ASKED})

    def test_a_skip_that_is_not_the_clocks_is_no_cut(self):
        self.assertFalse(channels.cut({'observed': {'routeChange': {'asked': False, 'why': 'the probe threw before it could answer: x'}}}, 'routeChange'))

    def test_the_tab_walks_order_counts(self):
        a, b, c = 'A, link', 'B, link', 'C, link'
        by_reader = {GUIDEPUP: three(GUIDEPUP, {'stops': (a, b, c)}), OWN: three(OWN, {'stops': (a, c, b)})}
        self.assertIn(compare.CANDIDATE, {c for _, c in classes(by_reader, 'stops')})

    def test_only_the_first_lap_of_the_tab_walk_is_compared(self):
        lap = ['A, link', 'B, link', 'C, link', 'D, link']
        self.assertEqual(channels.channels(a_record(stops=lap + lap))['stops'], lap)

    def test_probe_answers_are_compared_field_by_field(self):
        self.assertEqual(channels.probe_units({'announced': 'x', 'revealed': ['a', 'b']}), ['announced: "x"', 'revealed: "a"', 'revealed: "b"'])
        record = a_record(); record['capture']['interaction']['dialogEscape'] = {'announced': 'closed'}
        self.assertEqual(channels.channels(record)['escape'], ['announced: "closed"'])


def with_failure(capture, *entries, step='the walk'):
    """A capture as a worker since A11-1122 writes it where an error of ours stopped these probes."""
    capture.record['capture']['observed'].update({name: {'asked': False, 'failed': {'step': step, 'message': 'timed out'}} for name in entries})
    return capture


PRESS = {'control': 'A, link', 'titleBefore': 'A page', 'titleAfter': 'A page', 'headingBefore': 'A', 'headingAfter': 'A', 'nextFocusAfter': 'B, link'}


def pressed(capture, **answer):
    """A capture with the link press's record as the worker writes it: what was read round the press, and the press's own answer."""
    capture.record['capture']['interaction']['routeChange'] = {**PRESS, **answer}
    return capture


def silent(capture): return pressed(capture, announced='', navigated=False)


def timed_out(capture):
    """A press that timed out, as a worker since A11-1105 writes it: not measured, and the probe failed."""
    message = 'route timed out after 5000ms'
    capture.record['capture']['observed']['routeChange'] = {'asked': False, 'why': f'the routeChange probe failed: {message}', 'failed': {'step': 'the routeChange probe', 'message': message}}
    return pressed(capture, announced=None, error=f'not measured: {message}')


class Failed(unittest.TestCase):
    """A11-1122: a probe an error of ours stopped is listed by name, and no unit is made from what it left."""

    def one_fails(self, *entries, **record):
        return {GUIDEPUP: [with_failure(a_capture(GUIDEPUP, 'w0', **record), *entries), *three(GUIDEPUP)[1:]], OWN: three(OWN)}

    def test_a_failed_sweep_gives_no_unit_of_its_channel_and_leaves_the_others(self):
        found = compare.page_units(self.one_fails('links', links=()))
        self.assertEqual({u['channel'] for u in found} & {'links', 'stops'}, {'stops'})

    def test_a_failed_typing_probe_gives_no_unit_of_the_field_or_the_echo(self):
        by_reader = self.one_fails('typedFeedback')
        for capture in by_reader[OWN]: capture.record['capture']['interaction']['typedFeedback'] = {'typed': True, 'focusBefore': 'A, edit', 'echoed': '1 2'}
        self.assertEqual({u['channel'] for u in compare.page_units(by_reader)} & {'field', 'typed'}, set())

    def test_a_silent_cut_channel_that_failed_gets_no_unit_without_a_phrase(self):
        by_reader = self.one_fails('links', links=())
        for captures in by_reader.values():
            for capture in captures:
                capture.record['capture']['structure']['links'] = []
                capture.record['capture']['observed']['links'] = {**capture.record['capture']['observed']['links'], 'stop': {'next': 'deadline'}}
        self.assertEqual(classes(by_reader), set())

    def test_the_report_names_each_failed_probe_a_press_walk_that_fills_no_channel_included(self):
        report, _ = compare.compare({18100: self.one_fails('links', 'stateChanges')}, [18100], draws=10)
        walk = {GUIDEPUP: {'captures': 1, 'steps': ['the walk']}}
        self.assertEqual(report['failed probes'], [{'port': 18100, 'probe': 'links', 'readers': walk}, {'port': 18100, 'probe': 'stateChanges', 'readers': walk}])
        self.assertEqual(report['pages'][18100]['verdict'], compare.NOT_ASKED)

    def test_a_link_press_that_timed_out_in_one_capture_gives_no_unit_of_the_press_and_leaves_the_others(self):
        by_reader = {reader: [silent(c) for c in three(reader)] for reader in (GUIDEPUP, OWN)}
        timed_out(by_reader[GUIDEPUP][0])
        self.assertEqual({u['channel'] for u in compare.page_units(by_reader)}, {'links', 'stops', 'transcript', 'title'})
        report, _ = compare.compare({18100: by_reader}, [18100], draws=10)
        readers = {GUIDEPUP: {'captures': 1, 'steps': ['the routeChange probe']}}
        self.assertEqual(report['failed probes'], [{'port': 18100, 'probe': 'routeChange', 'readers': readers}])

    def test_a_silent_link_press_in_every_capture_still_gives_its_units(self):
        by_reader = {reader: [silent(c) for c in three(reader)] for reader in (GUIDEPUP, OWN)}
        press = [u for u in compare.page_units(by_reader) if u['channel'] == 'routeChange']
        self.assertEqual(sorted(u['phrase'] for u in press), channels.probe_units({**PRESS, 'announced': '', 'navigated': False}))
        self.assertEqual({reader: len(values) for u in press for reader, values in u['values'].items()}, {GUIDEPUP: 3, OWN: 3})
        self.assertEqual(compare.compare({18100: by_reader}, [18100], draws=10)[0]['failed probes'], [])

    def test_a_reader_that_may_be_the_cause_still_reads_apart(self):
        by_reader = self.one_fails('stateChanges')
        by_reader[OWN] = three(OWN, {'links': ('A, link',)})
        self.assertEqual(compare.compare({18100: by_reader}, [18100], draws=10)[0]['pages'][18100]['verdict'], 'apart')

    def test_a_page_with_none_of_the_thing_and_no_failure_is_alike_as_before(self):
        by_reader = {GUIDEPUP: three(GUIDEPUP, {'links': ()}), OWN: three(OWN, {'links': ()})}
        report, _ = compare.compare({18100: by_reader}, [18100], draws=10)
        self.assertEqual((report['failed probes'], report['pages'][18100]['verdict']), ([], 'alike'))

    def test_the_records_part_makes_nothing_from_a_failed_channel(self):
        counted = self.one_fails('links', links=())
        self.assertEqual(records.named_unit(18100, 'links', 0, records_of_page(), counted)['note'], 'a probe of ours failed')
        every_capture = {reader: [with_failure(c, 'links') for c in three(reader, {'links': ()})] for reader in (GUIDEPUP, OWN)}
        self.assertEqual(records.to_replace(18100, records_of_page(), every_capture, {}), [])
        record = records_of_page(links=()); record[18100][0]['capture']['observed']['links'] = {'asked': False, 'failed': {'step': 's', 'message': 'm'}}
        self.assertEqual(records.to_replace(18100, record, {reader: three(reader) for reader in (GUIDEPUP, OWN)}, {}), [])


def pages_of(count, ours_differs):
    """`count` pages whose link moves between captures; with `ours_differs`, ours says it in two captures of three and guidepup in none, else both readers in one."""
    moved = {'links': ('A, link', 'Bee, link')}
    out = []
    for _ in range(count):
        by_reader = {GUIDEPUP: three(GUIDEPUP) if ours_differs else three(GUIDEPUP, moved, {}), OWN: three(OWN, moved, moved, {}) if ours_differs else three(OWN, moved, {})}
        out.append((by_reader, compare.page_units(by_reader)))
    return out


class HowOften(unittest.TestCase):
    def test_a_planted_difference_in_how_often_is_caught_and_a_shared_one_is_not(self):
        self.assertLess(compare.how_often(pages_of(12, True), draws=2000)['links']['chance'], compare.CHANCE)
        self.assertGreater(compare.how_often(pages_of(12, False), draws=2000)['links']['chance'], 0.5)


class Report(unittest.TestCase):
    def test_verdicts_counts_and_time_a_page(self):
        counted = {18100: {GUIDEPUP: three(GUIDEPUP, {'seconds': 100}, {'seconds': 200}, {'seconds': 300}), OWN: three(OWN, {'seconds': 90})}, 18101: {GUIDEPUP: three(GUIDEPUP)[:2], OWN: three(OWN)}}
        report, words = compare.compare(counted, [18100, 18101, 18102], draws=10)
        self.assertEqual({p: v['verdict'] for p, v in report['pages'].items()}, {18100: 'alike', 18101: 'not compared', 18102: 'not compared'})
        self.assertEqual(report['seconds a page'][GUIDEPUP]['pages'][18100], 200)
        self.assertEqual(report['seconds a page'][OWN]['pages'][18100], 90)
        self.assertNotIn('apart', report)
        self.assertEqual(words, {})

    def test_two_captures_a_side_count_only_where_asked_and_keep_a_difference_to_be_read_again(self):
        counted = {18100: {GUIDEPUP: three(GUIDEPUP)[:2], OWN: three(OWN, {'links': ('A, link', 'Bee, link')})[:2]}, 18101: {GUIDEPUP: three(GUIDEPUP)[:1], OWN: three(OWN)[:2]}}
        self.assertEqual(compare.compare(counted, [18100], draws=10)[0]['pages'][18100]['verdict'], 'not compared')
        report, _ = compare.compare(counted, [18100, 18101], draws=10, a_side=2)
        self.assertEqual({p: v['verdict'] for p, v in report['pages'].items()}, {18100: 'apart', 18101: 'not compared'})
        self.assertEqual({row['class'] for row in report['differences']}, {compare.CANDIDATE})
        self.assertEqual(report['read again'], [18100])

    def test_the_command_takes_the_captures_a_side(self):
        asked = []
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', return_value=({}, [], [])), mock.patch.object(compare, 'compare', side_effect=lambda *a, **kw: asked.append(kw['a_side']) or ({'pages': {}, 'verdicts': {}, 'units': {}, 'failed probes': [], 'read again': [], 'how often': {}, 'worker codes': {}}, {})), mock.patch.object(__main__, 'write'), mock.patch('builtins.print'):
            for extra in ([], ['--a-side', '2']): __main__.main(['compare', 'jobs', '--code', 'c', '--homes', 'h', '--out', 'o', '--detail', 'd', *extra])
        self.assertEqual(asked, [3, 2])

    def test_the_report_holds_no_words_and_the_detail_does(self):
        counted = {18100: {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN, {'links': ('A, link', 'Bee, link')})}}
        report, words = compare.compare(counted, [18100], draws=10)
        self.assertEqual(report['read again'], [18100])
        self.assertEqual(report['pages'][18100]['verdict'], 'apart')
        self.assertNotIn('Bee', json.dumps(report))
        self.assertIn('Bee, link', words.values())


class Records(unittest.TestCase):
    def test_every_development_page_has_a_current_record(self):
        current = records.current(committed_only=True)      # the host's records are not where CI runs
        self.assertEqual([p['port'] for p in design.development_pages() if len(current.get(p['port'], [])) != 2], [])

    def test_a_unit_the_record_lacks_is_one_to_replace(self):
        rows = records.to_replace(18100, records_of_page(), self.captured(links=('A, link', 'B, link', 'C, link')), {})
        self.assertEqual([(r['channel'], r['number'], r['words']['captures']) for r in rows], [('links', 'added 0', 'C, link')])
        replaced = records.to_replace(18100, records_of_page(), self.captured(links=('A, link', 'Bee, link')), {})
        self.assertEqual([(r['channel'], r['number']) for r in replaced], [('links', 1)])

    def test_the_report_reads_only_pages_the_comparison_compares(self):
        thin = {18100: {GUIDEPUP: three(GUIDEPUP, {'links': ('other',)})[:1], OWN: three(OWN, {'links': ('other',)})}}
        out = records.report(thin, records_of_page())
        self.assertEqual((out['to replace'], out['ceiling']), ([], {}))

    def test_a_headings_level_is_not_a_level_1_unit(self):
        current = records_of_page(links=('list item, A, heading, level 1', 'list item, level 1, B', 'x, level 1'))
        self.assertEqual(records.level_units(18100, current), [(18100, 'links', 1)])

    def captured(self, **record): return {GUIDEPUP: three(GUIDEPUP, record), OWN: three(OWN, record)}

    def test_units_to_replace_are_those_every_capture_agrees_on_against_the_record(self):
        current = records_of_page(links=('Search, list item, x, level 1', 'B, link'))
        rows = records.to_replace(18100, current, self.captured(links=('level 1, Search, list item, x', 'B, link')), {})
        self.assertEqual([(r['channel'], r['number'], r['left over']) for r in rows], [('links', 0, records.TREE_LEVEL)])
        self.assertEqual(records.to_replace(18100, current, self.captured(links=('other', 'B, link')), {'18100/links/0': 'a reload'})[0]['left over'], 'a reload')
        disagreeing = {GUIDEPUP: three(GUIDEPUP, {'links': ('x', 'B, link')}), OWN: three(OWN)}
        self.assertEqual(records.to_replace(18100, records_of_page(), disagreeing, {}), [])
        both_differ = {GUIDEPUP: three(GUIDEPUP, {'links': ('x', 'B, link')}), OWN: three(OWN, {'links': ('y', 'B, link')})}
        self.assertEqual(records.to_replace(18100, records_of_page(), both_differ, {}), [])

    def test_a_named_unit_counts_what_each_capture_has(self):
        current = records_of_page(links=('A, list item, level 1', 'B, link'))
        out = records.named_unit(18100, 'links', 0, current, self.captured(links=('level 1, A, list item', 'B, link')))
        self.assertEqual(out['captures'], {GUIDEPUP: {'other words': 3}, OWN: {'other words': 3}})
        self.assertEqual(out['level said first'], {GUIDEPUP: 3, OWN: 3})
        self.assertTrue(out['agree among themselves'])
        self.assertEqual(records.level_units(18100, current), [(18100, 'links', 0)])
        self.assertNotIn('level 1,', json.dumps(records.public(out)))

    def test_the_ceiling_counts_one_readers_own_disagreement(self):
        counted = {18100: {GUIDEPUP: three(GUIDEPUP), OWN: three(OWN, {'links': ('A, link',)}, {})}}
        out = records.ceiling(counted)
        self.assertEqual(out[GUIDEPUP]['units that differ in any pair'], 0)
        self.assertEqual(out[OWN], {'units differing between two captures': 0.7, 'units that differ in any pair': 1})


if __name__ == '__main__': unittest.main()
