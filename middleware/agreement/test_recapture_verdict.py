"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

recapture_verdict.py on records made up for the purpose (A11-961)."""
import base64, contextlib, io, json, os, sys, tempfile, unittest, unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recapture_verdict as rv

SERVED = {'commit': 'c', 'served': 'h'}
# `measure.compare` names each unit's shape from NVDA's source, which a plain runner does not have; the rule reads no shape
NO_SHAPES = unittest.mock.patch.object(rv.measure, 'shape_of', lambda text: ())


def setUpModule(): NO_SHAPES.start()


def tearDownModule(): NO_SHAPES.stop()


REBUILT = ({'event': 'browseBufferRefreshed', 'refreshed': True, 'documentReplaced': False}, {'event': 'sweep'})
LOADED = ({'event': 'pageLoaded'}, *REBUILT)
NO_EVENT = 'CDP: no Page.loadEventFired within 30000ms'
TIMED_OUT = ({'event': 'pageLoadTimedOut', 'error': NO_EVENT}, *REBUILT)


def record(links=None, box='a11y-worker-10', title='A page', stops=(), lists=None, cut=(), environment=None, status=200, marks=LOADED):
    links = [f'link, item {i}' for i in range(19)] if links is None else links
    capture = {'structure': {'links': links, **(lists or {})}, 'interaction': {'focusOrder': list(stops)}, 'environment': {**rv.EXPECTED, **(environment or {})},
               'diagnostics': [*marks, {'event': 'documentReady', 'title': title}], 'observed': {ch: {'stop': {'prev': 'silent', 'next': 'cap'}} for ch in cut}}
    return {'worker': box, 'status': status, 'capture': capture}


def pair(**values): return [record(box='a11y-worker-10', **values), record(box='a11y-worker-13', **values)]


def judge(stored, new, served=(SERVED, SERVED), foresay=None): return rv.judge(stored, new, served, rv.channels_of(stored[0]) if foresay is None else foresay)


def numbered(n, changed=()): return [f'link, {"other" if i in changed else "item"} {i}' for i in range(n)]


class Verdicts(unittest.TestCase):
    def test_new_pair_the_same_as_the_stored_one_stays(self):
        self.assertEqual(judge(pair(), pair())['verdict'], rv.STAYS)

    def test_new_pair_that_agrees_and_differs_replaces(self):
        found = judge(pair(links=numbered(19)), pair(links=numbered(19, {3})))
        self.assertEqual((found['verdict'], found['strict'], found['unsettled'], found['difference']), (rv.REPLACE, rv.REPLACE, 0, 1))

    def test_exactly_five_percent_unsettled_is_agreement_and_just_over_is_not(self):
        # 19 links and the title are 20 units, one unsettled unit 5% of them
        at = judge(pair(links=numbered(19)), [record(links=numbered(19)), record(links=numbered(19, {3}), box='a11y-worker-13')])
        self.assertEqual((at['units'], at['unsettled'], at['verdict'], at['strict']), (20, 1, rv.STAYS, rv.VARIES))
        over = judge(pair(links=numbered(18)), [record(links=numbered(18)), record(links=numbered(18, {3}), box='a11y-worker-13')])
        self.assertEqual((over['units'], over['unsettled'], over['verdict']), (19, 1, rv.VARIES))

    def test_a_unit_that_one_stored_capture_already_said_is_no_difference(self):
        stored = [record(links=numbered(19)), record(links=numbered(19, {3}), box='a11y-worker-13')]
        self.assertEqual(judge(stored, pair(links=numbered(19, {3})))['verdict'], rv.STAYS)
        self.assertEqual(judge(stored, pair(links=numbered(19)))['verdict'], rv.STAYS)

    def test_a_unit_gone_from_both_new_captures_is_a_difference(self):
        found = judge(pair(links=numbered(19)), pair(links=numbered(18)))
        self.assertEqual((found['verdict'], found['difference']), (rv.REPLACE, 1))

    def test_only_the_first_lap_of_the_tab_walk_is_compared(self):
        lap = ['link, one', 'link, two', 'link, three', 'link, four']
        self.assertEqual(judge(pair(stops=lap), pair(stops=lap + lap))['verdict'], rv.STAYS)

    def test_a_list_cut_short_in_a_new_capture_is_left_out_and_named(self):
        new = [record(links=numbered(10)), record(links=numbered(19), box='a11y-worker-13', cut=('links',))]
        found = judge(pair(links=numbered(19)), new)
        self.assertEqual((found['verdict'], found['leftOut'], found['units']), (rv.STAYS, ['links'], 1))

    def test_a_channel_a_probe_of_ours_failed_on_is_left_out_and_named(self):
        new = pair(links=numbered(20, changed=range(5)))
        new[1]['capture']['observed'] = {'links': {'asked': True, 'failed': {'step': 'the sweep', 'message': 'timed out'}}}
        entry = judge(pair(links=numbered(20)), new)
        self.assertEqual(entry['leftOut'], ['links'])
        self.assertNotIn('links', entry['lists'])

    def test_a_list_a_probe_of_ours_failed_on_does_not_void_the_capture_as_under_half(self):
        new = pair(links=[])
        for each in new: each['capture']['observed'] = {'links': {'asked': False, 'failed': {'step': 'the sweep', 'message': 'timed out'}}}
        entry = judge(pair(links=numbered(20)), new)
        self.assertEqual(entry.get('leftOut'), ['links'], entry)

    def test_a_list_cut_short_in_a_stored_capture_only_is_a_difference(self):
        found = judge(pair(cut=('links',)), pair())
        self.assertEqual((found['verdict'], found['difference'], found['cutInStoredOnly']), (rv.REPLACE, 1, ['links']))


class Void(unittest.TestCase):
    def reason(self, second, served=(SERVED, SERVED), third=None):
        found = judge(pair(), [record() if third is None else third, second], served)
        self.assertEqual(found['verdict'], rv.NO_VERDICT)
        return found['reasons']

    def test_each_way_a_capture_does_not_count(self):
        box = {'box': 'a11y-worker-13'}
        self.assertEqual(self.reason(record(status=500, **box)), ['pass 2: the capture is not done'])
        self.assertEqual(self.reason(record(title='Restore pages', **box)), ["pass 2: the title is not the page's"])
        self.assertEqual(self.reason(record(environment={'workerCode': 'x'}, **box)), ['pass 2: workerCode is x, not e0750baae1d7c498'])
        self.assertEqual(self.reason(None), ['pass 2: there is no record'])
        unsure = [SERVED, {'commit': 'c', 'served': rv.served_by.UNKNOWN}]
        self.assertIn("pass 2: the server's log", self.reason(record(**box), unsure)[0])
        self.assertIn("pass 2: the server's log", self.reason(record(**box), [SERVED, None])[0])

    def test_a_capture_whose_load_timed_out_is_void_and_two_that_agree_replace_nothing(self):
        # A11-961's case: both new captures log the timeout, agree with each other and differ from the stored pair
        new = [record(links=numbered(19, {3}), marks=TIMED_OUT, box=box) for box in ('a11y-worker-10', 'a11y-worker-13')]
        found = judge(pair(links=numbered(19)), new)
        self.assertEqual(found, {'verdict': rv.NO_VERDICT, 'reasons': [f"pass {k}: the page's load did not end" for k in (1, 2)]})

    def test_a_reload_that_timed_out_is_a_load_that_did_not_end(self):
        marks = (*LOADED, {'event': 'pressStartReload', 'error': NO_EVENT})
        self.assertEqual(self.reason(record(marks=marks, box='a11y-worker-13')), ["pass 2: the page's load did not end"])

    def test_a_new_capture_that_says_nothing_of_its_load_is_void(self):
        self.assertEqual(self.reason(record(marks=REBUILT, box='a11y-worker-13')), ["pass 2: the record does not say that the page's load ended"])

    def test_a_capture_whose_buffer_was_not_rebuilt_is_void(self):
        marks = ({'event': 'pageLoaded'}, {'event': 'browseBufferFresh'}, {'event': 'sweep'})
        self.assertEqual(self.reason(record(marks=marks, box='a11y-worker-13')), ["pass 2: the record does not say that NVDA's buffer was rebuilt before the first sweep"])

    def test_two_captures_on_one_box_give_no_verdict(self):
        self.assertEqual(self.reason(record()), ['both new captures were made on one box'])


class UnderHalfDrawn(unittest.TestCase):
    """A capture of a page that did not draw, told by the headings and links the stored captures and Foresay agree on."""
    def judged(self, held, **how):
        new = [record(links=numbered(19)), record(links=numbered(held), box='a11y-worker-13')]
        return judge(pair(links=numbered(19)), new, **how)

    def test_under_half_is_void_and_says_how_much_it_holds(self):
        self.assertEqual(self.judged(9), {'verdict': rv.NO_VERDICT, 'reasons': ['pass 2: it holds 9 of the 19 headings and links that the stored captures and Foresay agree on']})
        self.assertNotEqual(self.judged(10)['verdict'], rv.NO_VERDICT)

    def test_exactly_half_counts(self):
        new = [record(links=numbered(18)), record(links=numbered(9), box='a11y-worker-13')]
        self.assertNotEqual(judge(pair(links=numbered(18)), new)['verdict'], rv.NO_VERDICT)

    def test_headings_and_links_are_one_count(self):
        headings = [f'part {i}, heading, level 2' for i in range(20)]
        both = dict(links=numbered(19), lists={'headings': headings})
        new = [record(**both), record(links=[], lists={'headings': headings}, box='a11y-worker-13')]
        self.assertNotEqual(judge(pair(**both), new)['verdict'], rv.NO_VERDICT)

    def test_only_what_foresay_has_too_is_counted(self):
        foresay = rv.channels_of(record(links=numbered(8)))
        self.assertNotEqual(self.judged(9, foresay=foresay)['verdict'], rv.NO_VERDICT)

    def test_a_page_foresay_did_not_read_has_no_verdict(self):
        self.assertEqual(rv.judge(pair(), pair(), (SERVED, SERVED), None)['reasons'], ['there is no Foresay reading of the page'])


def report_of(address, links):
    """A Playwright report whose one walk read `links` on the page at `address`."""
    prediction = {'predictedSpeech': [], 'sweeps': [{'trigger': 'load', 'lists': {'links': links}}]}
    attached = [{'name': 'predicted-nvda-speech.json', 'body': base64.b64encode(json.dumps(prediction).encode()).decode()}]
    return {'suites': [{'specs': [{'title': f'keyboard walk of {address}', 'tests': [{'results': [{'attachments': attached}]}]}]}]}


class CommandLine(unittest.TestCase):
    def test_the_folders_are_read_and_the_output_holds_no_words_of_the_page(self):
        self.assert_replaced('http://capture-host:18170/')

    def test_a_page_served_at_a_path_is_judged(self):
        self.assert_replaced('http://capture-host:18140/gb/en')

    def test_the_caller_gives_the_versions(self):
        self.assert_replaced('http://capture-host:18170/', environment={'workerCode': 'other'}, more=['--expect', 'workerCode=other'])

    def test_a_port_the_pages_files_do_not_settle_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            pages = os.path.join(root, 'pages.json')
            with open(pages, 'w') as f: json.dump({'sample': [{'url': 'http://capture-host:18300/'}, {'url': 'http://capture-host:18300/index.html'}]}, f)
            for port in ('18300', '18301'):
                self.assert_refused(['--pages', pages, port], f'exactly one page on port {port}')
            self.assert_refused(['--pages', pages, '--expect', 'workerCode', '18300'], 'workerCode is not <key>=<value>')

    def assert_refused(self, more, message):
        said = io.StringIO()
        with contextlib.redirect_stderr(said), self.assertRaises(SystemExit): rv.main(['--stored', 's', '--new', 'n', '--foresay', 'f', *more])
        self.assertIn(message, said.getvalue())

    def assert_replaced(self, address, environment=None, more=()):
        port = address.split(':')[2].split('/')[0]
        names = [rv.capture_fleet.file_name(address, k) for k in (1, 2)]
        with tempfile.TemporaryDirectory() as root:
            stored, new, out, foresay = (os.path.join(root, n) for n in ('stored', 'new', 'out.json', 'report.json'))
            os.makedirs(stored); os.makedirs(os.path.join(new, '.fleet-jobs'))
            pages = os.path.join(root, 'pages.json')
            with open(pages, 'w') as f: json.dump({'sample': [{'url': address}]}, f)
            for folder, records in ((stored, pair(links=['link, kept', 'link, secretword'], title='Hidden title')), (new, pair(links=['link, kept', 'link, otherword'], title='Hidden title', environment=environment))):
                for name, value in zip(names, records):
                    with open(os.path.join(folder, name), 'w') as f: json.dump(value, f)
            job = {'job': 'fj-1-a', 'submittedAt': '2026-12-25T00:00:00Z', 'names': {address: dict(zip('12', names))}, 'servedBy': {address: {'1': SERVED, '2': SERVED}}}
            with open(os.path.join(new, '.fleet-jobs', 'fj-1-a.json'), 'w') as f: json.dump(job, f)
            with open(foresay, 'w') as f: json.dump(report_of(address, ['link, kept', 'link, secretword']), f)
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed): rv.main(['--stored', stored, '--new', new, '--foresay', foresay, '--pages', pages, *more, '--out', out, port])
            with open(out) as f: written = f.read()
        self.assertEqual(json.loads(written)['pages'][port]['verdict'], rv.REPLACE)
        for word in ('secretword', 'otherword', 'Hidden'): self.assertNotIn(word, written + printed.getvalue())


if __name__ == '__main__': unittest.main()
