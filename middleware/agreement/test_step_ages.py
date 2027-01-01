"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1230: the table of the page's age at each step, the box against Foresay."""
import base64, hashlib, io, json, os, sys, tarfile, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))
import round2_records as records
import step_ages


def record(lists_at, presses):
    """A record of the box whose page loaded at 1,000 ms of its marks' clock, with a list sweep starting at `lists_at` and Tabs pressed at `presses`."""
    marks = [{'event': 'pageSettled', 'atMs': 1500, 'waitedMs': 500}, {'event': 'sweep', 'atMs': lists_at + 30, 'prevMs': 20, 'nextMs': 10},
             {'event': 'walkPresses', 'atMs': 100_000, 'walkEndedAtMs': 100_000, 'pressTimes': presses}]
    return {'capture': {'diagnostics': marks}}


def walk(ages):
    body = base64.b64encode(json.dumps(ages).encode()).decode()
    return {'suites': [{'title': 'corpus.spec.ts', 'specs': [{'title': 'keyboard walk of http://127.0.0.1:18100/', 'tests': [{'results': [{'attachments': [{'name': 'test-moments.json', 'body': body}]}]}]}]}]}


class Table(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.folder = folder.name
        digests = []
        with tarfile.open(os.path.join(self.folder, records.ARCHIVE), 'w:gz') as archive:
            for name, body in (('capture-host-18100-aa.f1.json', record(5000, [11_000, 11_500, 12_000])), ('capture-host-18100-aa.f2.json', record(5200, [11_100, 11_700, 12_100]))):
                data = json.dumps(body).encode(); info = tarfile.TarInfo(name); info.size = len(data); archive.addfile(info, io.BytesIO(data))
                digests.append(f'{hashlib.sha256(data).hexdigest()}  {name}\n')
        with open(os.path.join(self.folder, records.ARCHIVE), 'rb') as f: digests.append(f'{records.sha256(f.read())}  {records.ARCHIVE}\n')
        with open(os.path.join(self.folder, records.MANIFEST), 'w') as f: f.write(''.join(digests))

    def report(self, name, ages):
        path = os.path.join(self.folder, name, 'report-1.2.json'); os.makedirs(os.path.dirname(path))
        with open(path, 'w') as f: json.dump(walk(ages), f)
        return path

    def test_each_step_has_the_box_both_readings_and_why_the_last_is_over(self):
        before = self.report('before', [{'step': 'lists', 'age': 900}, {'step': 'tab', 'press': 0, 'age': 2000}, {'step': 'tab', 'press': 1, 'age': 2300}, {'step': 'tab', 'press': 2, 'age': 2600}])
        after = self.report('after', [{'step': 'lists', 'age': 4050}, {'step': 'tab', 'press': 0, 'age': 10_300}, {'step': 'tab', 'press': 1, 'age': 10_510}, {'step': 'tab', 'press': 2, 'age': 10_700}])
        out = os.path.join(self.folder, 'table.md')
        self.assertEqual(step_ages.main(['--round', self.folder, '--reading', f'before={before}', '--reading', f'after={after}', '--out', out]), 0)
        with open(out) as f: text = f.read()
        self.assertIn('| 18100 | 1.2 | lists | 4.0 | 4.2 | 0.9 | 4.0 |  |', text)
        self.assertIn('| 18100 | 1.2 | first Tab | 10.0 | 10.1 | 2.0 | 10.3 | the walk came to the step after its age |', text)
        self.assertIn('| 18100 | 1.2 | Tab 3 | 11.0 | 11.1 | 2.6 | 10.7 | the step was made before its age, with no wait for it |', text)
        self.assertIn('Within 100 ms of the first capture, of 3 rows: before 0, after 1.', text)

    def test_each_kind_of_list_has_its_own_age_where_the_lists_were_walked_kind_by_kind(self):
        box = record(5000, [11_000])
        box['capture']['diagnostics'] += [{'event': 'sweep', 'type': 'heading', 'atMs': 5030, 'prevMs': 20, 'nextMs': 10}, {'event': 'sweep', 'type': 'link', 'atMs': 7030, 'prevMs': 20, 'nextMs': 10}]
        self.assertEqual(step_ages.box_moments(box)['link'], 6000)
        result = {'attachments': [{'name': step_ages.REPORTED, 'body': base64.b64encode(json.dumps({'sweeps': [{'trigger': 'load'}, {'trigger': 'asked', 'planned': {'startedAfterMs': {'heading': 30, 'link': 2080}}}]}).encode()).decode()}]}
        self.assertEqual(step_ages.kind_ages(result, [{'step': 'lists', 'age': 4000}]), [{'step': 'heading', 'age': 4030}, {'step': 'link', 'age': 6080}])
        self.assertEqual(step_ages.kind_ages({'attachments': []}, [{'step': 'lists', 'age': 4000}]), [])
        again = {'attachments': [{'name': step_ages.REPORTED, 'body': base64.b64encode(json.dumps({'sweeps': [{'trigger': 'asked', 'planned': {'listedAgain': True, 'startedAfterMs': {'link': 2000}}}]}).encode()).decode()}]}
        ages = step_ages.kind_ages(again, [{'step': 'lists', 'age': 4000}])
        self.assertEqual([row['reason'] for row in step_ages.rows({18100: [{'link': 6000}, None]}, {'after': {(18100, '1.2'): ages}})], [step_ages.AGAIN])
        readings = {'before': {(18100, '1.2'): [{'step': 'lists', 'age': 4000}]}, 'after': {(18100, '1.2'): [{'step': 'lists', 'age': 4000}, {'step': 'link', 'age': 6080}]}}
        found = step_ages.rows({18100: [{'lists': 4000, 'heading': 4000, 'link': 6000}, None]}, readings)
        self.assertEqual([(row['kind'], row['ages'], row['reason']) for row in found], [('lists', {'before': 4000, 'after': 4000}, ''), ('link list', {'before': None, 'after': 6080}, '')])

    def test_a_page_the_rounds_do_not_hold_makes_no_row(self):
        after = self.report('after', [{'step': 'lists', 'age': 4000}])
        self.assertEqual(step_ages.main(['--round', self.folder, '--reading', f'after={after}', '--ports', '18101', '--out', os.path.join(self.folder, 'table.md')]), 1)


if __name__ == '__main__': unittest.main()
