"""A11-1052: failed captures by fault. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_wide_failures.py'   (from the repository root)"""
import contextlib, io, json, os, tempfile, unittest

import wide_failures


def a_job(root, name, captures, release='0.30.7'):
    """A fetched job's folder. `captures` is [(page, pass, fault or None)]."""
    folder = os.path.join(root, 'jobs', name)
    os.makedirs(os.path.join(folder, 'results'))
    listed = []
    for i, (page, k, fault) in enumerate(captures):
        capture = {'fault': fault} if fault else {'environment': {'screenReaderBackend': 'guidepup', 'screenReader': 'NVDA', 'screenReaderVersion': '2026.3.2'}}
        with open(os.path.join(folder, 'results', f'{i}.json'), 'w', encoding='utf-8') as f: json.dump({'capture': capture}, f)
        listed.append({'page': page, 'pass': k, 'status': 'failed' if fault else 'done', 'file': f'results/{i}.json'})
    with open(os.path.join(folder, 'manifest.json'), 'w', encoding='utf-8') as f: json.dump({'pins': {'pins': {'worker': release}}, 'captures': listed}, f)
    return folder


READER = 'guidepup, NVDA 2026.3.2'


class Failures(unittest.TestCase):
    def test_counted_by_fault_with_the_pages_and_those_that_lost_both_passes(self):
        with tempfile.TemporaryDirectory() as root:
            job = a_job(root, 'one', [('p1', 1, 'walk'), ('p1', 2, 'walk'), ('p2', 1, 'walk'), ('p2', 2, None), ('p3', 1, 'blank')])
            self.assertEqual(wide_failures.failures([job]), {('walk', READER, '0.30.7'): (3, 2, 1), ('blank', READER, '0.30.7'): (1, 1, 0)})

    def test_one_failed_pass_in_each_of_two_jobs_is_not_both_passes(self):
        with tempfile.TemporaryDirectory() as root:
            jobs = [a_job(root, 'one', [('p1', 1, 'walk'), ('p9', 1, None)]), a_job(root, 'two', [('p1', 2, 'walk'), ('p9', 1, None)])]
            self.assertEqual(wide_failures.failures(jobs), {('walk', READER, '0.30.7'): (2, 1, 0)})

    def test_releases_are_counted_apart(self):
        with tempfile.TemporaryDirectory() as root:
            jobs = [a_job(root, 'one', [('p1', 1, 'walk'), ('p9', 1, None)]), a_job(root, 'two', [('p2', 1, 'walk'), ('p9', 1, None)], '0.30.8')]
            self.assertEqual(sorted(key[2] for key in wide_failures.failures(jobs)), ['0.30.7', '0.30.8'])

    def test_the_command_prints_a_row_a_fault_and_no_page(self):
        with tempfile.TemporaryDirectory() as root:
            a_job(root, 'one', [('http://192.0.2.1:19200/', 1, 'walk'), ('http://192.0.2.1:19201/', 1, None)])
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(wide_failures.main([f'a={root}']), 0)
            self.assertIn(f'| a | `walk` | 1 | 1 | 0 | {READER} | 0.30.7 |', out.getvalue())
            self.assertNotIn('192.0.2.1', out.getvalue())

    def test_a_mixed_jobs_failure_counts_for_the_batch_that_lists_the_page(self):
        with tempfile.TemporaryDirectory() as root:
            homes = {name: os.path.join(root, name) for name in ('a', 'b')}
            for name, page in (('a', 'p1'), ('b', 'p2')):
                a_job(homes[name], 'own', [(page, 1, None)])
                with open(os.path.join(homes[name], 'frozen-pages-real.json'), 'w', encoding='utf-8') as f: json.dump({'sample': [{'url': page}]}, f)
            mixed = a_job(root, 'mixed', [('p2', 1, 'walk'), ('p1', 1, None)])
            rows = wide_failures.table(homes, [mixed]).splitlines()[2:]
            self.assertEqual(rows, [f'| b | `walk` | 1 | 1 | 0 | {READER} | 0.30.7 |'])

    def test_a_batch_with_no_fetched_job_fails_rather_than_report_no_failure(self):
        with tempfile.TemporaryDirectory() as root:
            said = io.StringIO()
            with contextlib.redirect_stderr(said): self.assertEqual(wide_failures.main([f'a={root}']), 1)


if __name__ == '__main__': unittest.main()
