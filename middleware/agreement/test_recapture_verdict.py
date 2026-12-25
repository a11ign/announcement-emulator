"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

recapture_verdict.py on records made up for the purpose (A11-961)."""
import contextlib, io, json, os, sys, tempfile, unittest, unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recapture_verdict as rv

SERVED = {'commit': 'c', 'served': 'h'}
# `measure.compare` names each unit's shape from NVDA's source, which a plain runner does not have; the rule reads no shape
NO_SHAPES = unittest.mock.patch.object(rv.measure, 'shape_of', lambda text: ())


def setUpModule(): NO_SHAPES.start()


def tearDownModule(): NO_SHAPES.stop()


def record(links=None, box='a11y-worker-10', title='A page', stops=(), lists=None, cut=(), environment=None, status=200):
    links = [f'link, item {i}' for i in range(19)] if links is None else links
    capture = {'structure': {'links': links, **(lists or {})}, 'interaction': {'focusOrder': list(stops)}, 'environment': {**rv.EXPECTED, **(environment or {})},
               'diagnostics': [{'event': 'documentReady', 'title': title}], 'observed': {ch: {'stop': {'prev': 'silent', 'next': 'cap'}} for ch in cut}}
    return {'worker': box, 'status': status, 'capture': capture}


def pair(**values): return [record(box='a11y-worker-10', **values), record(box='a11y-worker-13', **values)]


def judge(stored, new, served=(SERVED, SERVED)): return rv.judge(stored, new, served)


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
        new = [record(links=numbered(3)), record(links=numbered(19), box='a11y-worker-13', cut=('links',))]
        found = judge(pair(links=numbered(19)), new)
        self.assertEqual((found['verdict'], found['leftOut'], found['units']), (rv.STAYS, ['links'], 1))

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

    def test_two_captures_on_one_box_give_no_verdict(self):
        self.assertEqual(self.reason(record()), ['both new captures were made on one box'])


class CommandLine(unittest.TestCase):
    def test_the_folders_are_read_and_the_output_holds_no_words_of_the_page(self):
        address = 'http://capture-host:18170/'
        names = [rv.capture_fleet.file_name(address, k) for k in (1, 2)]
        with tempfile.TemporaryDirectory() as root:
            stored, new, out = (os.path.join(root, n) for n in ('stored', 'new', 'out.json'))
            os.makedirs(stored); os.makedirs(os.path.join(new, '.fleet-jobs'))
            for folder, records in ((stored, pair(links=['link, secretword'], title='Hidden title')), (new, pair(links=['link, otherword'], title='Hidden title'))):
                for name, value in zip(names, records):
                    with open(os.path.join(folder, name), 'w') as f: json.dump(value, f)
            job = {'job': 'fj-1-a', 'submittedAt': '2026-12-25T00:00:00Z', 'names': {address: dict(zip('12', names))}, 'servedBy': {address: {'1': SERVED, '2': SERVED}}}
            with open(os.path.join(new, '.fleet-jobs', 'fj-1-a.json'), 'w') as f: json.dump(job, f)
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed): rv.main(['--stored', stored, '--new', new, '--out', out, '18170'])
            with open(out) as f: written = f.read()
        self.assertEqual(json.loads(written)['pages']['18170']['verdict'], rv.REPLACE)
        for word in ('secretword', 'otherword', 'Hidden'): self.assertNotIn(word, written + printed.getvalue())


if __name__ == '__main__': unittest.main()
