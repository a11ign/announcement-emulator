"""A11-1052: which pages count as read. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_wide_accepted.py'   (from the repository root)"""
import contextlib, io, json, os, tempfile, unittest

import wide_accepted


def a_record(title='T', status=200, code='w1'):
    return {'status': status, 'capture': {'url': 'http://capture-host:19200/', 'environment': {'workerCode': code}, 'diagnostics': [{'event': 'documentReady', 'title': title}]}}


def a_home(root, pages):
    """A batch home. `pages` is {port: [a record a pass]}."""
    os.makedirs(os.path.join(root, 'records'))
    with open(os.path.join(root, 'frozen-pages-real.json'), 'w', encoding='utf-8') as f:
        json.dump({'rule': 'r', 'sample': [{'url': f'http://192.0.2.1:{port}/', 'live': f'https://{port}.example/'} for port in pages]}, f)
    for port, records in pages.items():
        for k, record in enumerate(records, 1):
            with open(os.path.join(root, 'records', f'capture-host-{port}-ab.f{k}.json'), 'w', encoding='utf-8') as f: json.dump(record, f)
    return root


class Read(unittest.TestCase):
    def test_a_page_needs_both_captures_done_alike(self):
        self.assertIsNone(wide_accepted.refusal([a_record(), a_record()]))
        self.assertEqual(wide_accepted.refusal([a_record()]), 'not both captures done')
        self.assertEqual(wide_accepted.refusal([a_record(), a_record(status=500)]), 'not both captures done')
        for other in (a_record(title='U'), a_record(code='w2')):
            self.assertEqual(wide_accepted.refusal([a_record(), other]), 'the captures differ in worker code, address or title')

    def test_the_command_keeps_only_the_pages_read_and_prints_no_address(self):
        with tempfile.TemporaryDirectory() as root:
            home = a_home(os.path.join(root, 'a'), {19200: [a_record(), a_record()], 19201: [a_record(), a_record(status=500)]})
            hashes, said = os.path.join(root, 'records.sha256'), io.StringIO()
            with contextlib.redirect_stdout(said):
                self.assertEqual(wide_accepted.main([hashes, home]), 0)
                self.assertEqual(wide_accepted.main([hashes, home]), 0)       # it can be run again over its own links
            self.assertIn('a: 1 read, 1 not read', said.getvalue())
            self.assertNotIn('192.0.2.1', said.getvalue())
            self.assertEqual([p['url'] for p in wide_accepted.load(os.path.join(home, 'accepted.json'))['sample']], ['http://192.0.2.1:19200/'])
            self.assertEqual(len(os.listdir(os.path.join(home, 'share-records'))), 2)
            with open(hashes, encoding='utf-8') as f: written = f.read()
            self.assertRegex(written, r'\A[0-9a-f]{64}  record-0001\n[0-9a-f]{64}  record-0002\n\Z')       # no record name: it would give a learning page's port and path

    def test_a_page_refused_on_a_later_run_leaves_no_link_behind(self):
        with tempfile.TemporaryDirectory() as root:
            home = a_home(os.path.join(root, 'a'), {19200: [a_record(), a_record()]})
            wide_accepted.accept(home)
            with open(os.path.join(home, 'records', 'capture-host-19200-ab.f2.json'), 'w', encoding='utf-8') as f: json.dump(a_record(status=500), f)
            wide_accepted.accept(home)
            self.assertEqual(os.listdir(os.path.join(home, 'share-records')), [])

    def test_the_pages_to_score_are_the_gates_entries_of_the_pages_read_and_no_sealed_one(self):
        with tempfile.TemporaryDirectory() as root:
            home = a_home(os.path.join(root, 'a'), {19200: [a_record(), a_record()], 19201: [a_record()]})
            # the gate lists a sealed page (19209) beside the learning ones
            with open(os.path.join(home, 'frozen-gate.json'), 'w', encoding='utf-8') as f:
                json.dump({'rule': 'gate', 'sample': [{'url': f'http://capture-host:{port}/', 'live': f'https://{port}.example/'} for port in (19200, 19201, 19209)]}, f)
            wide_accepted.accept(home)
            scored = wide_accepted.load(os.path.join(home, 'frozen-pages.json'))
            self.assertEqual((scored['rule'], [p['url'] for p in scored['sample']]), ('gate', ['http://capture-host:19200/']))

    def test_a_home_with_no_gate_gets_no_pages_to_score(self):
        with tempfile.TemporaryDirectory() as root:
            home = a_home(os.path.join(root, 'a'), {19200: [a_record(), a_record()]})
            wide_accepted.accept(home)
            self.assertFalse(os.path.exists(os.path.join(home, 'frozen-pages.json')))


if __name__ == '__main__': unittest.main()
