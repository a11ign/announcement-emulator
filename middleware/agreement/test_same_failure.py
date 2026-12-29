"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_same_failure.py'   (from the repository root)

A11-1125: when the pages of a reading that have finished end it (same_failure.py)."""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import same_failure      # noqa: E402

OWN = {'kind': 'own-code', 'error': 'Error: broke', 'at': 'corpus/field.ts:97'}


class Verdict(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.n = 0

    def page(self, end=OWN, name=None):
        self.n += 1
        with open(os.path.join(self.folder, f'{name or self.n}.json'), 'w', encoding='utf-8') as f: json.dump(end, f)

    def said(self, need=3): return same_failure.verdict(self.folder, need)

    def test_as_many_pages_as_needed_that_failed_alike_end_it_and_fewer_do_not(self):
        self.page(); self.page()
        self.assertIsNone(self.said())
        self.page()
        self.assertEqual(self.said(), "dev_loop.sh: the reading is ended: its first 3 pages all failed with one error in the test's own code: Error: broke, at corpus/field.ts:97")
        self.assertIsNone(self.said(need=4))
        self.page()
        self.assertIn('its first 4 pages', self.said(need=4))

    def test_one_page_that_is_not_alike_means_it_goes_on(self):
        for name, other in {'one that was read': {'kind': 'read'}, 'one that failed of itself': {'kind': 'page'}, 'another error': {**OWN, 'error': 'Error: other'},
                            'the same error at another line': {**OWN, 'at': 'corpus/field.ts:98'}}.items():
            with self.subTest(name):
                for _ in range(3): self.page()
                self.page(other, name='other')
                self.assertIsNone(self.said())

    def test_pages_that_all_failed_of_themselves_do_not_end_it(self):
        for _ in range(3): self.page({'kind': 'page'})
        self.assertIsNone(self.said())

    def test_a_page_written_again_is_counted_once_and_the_same_page_of_two_builds_twice(self):
        self.page(name='160-a'); self.page(name='160-a'); self.page(name='160-b')
        self.assertIsNone(self.said())
        self.page(name='159-a')
        self.assertIsNotNone(self.said())

    def test_half_a_file_is_not_read(self):
        for _ in range(3): self.page()
        with open(os.path.join(self.folder, 'x.json.part'), 'w', encoding='utf-8') as f: f.write('{')
        self.assertIsNotNone(self.said())

    def test_the_watcher_keeps_what_it_said_and_ends_the_runs(self):
        for _ in range(3): self.page()
        run = subprocess.Popen(['sleep', '60']); self.addCleanup(run.wait); self.addCleanup(run.kill)
        gone = subprocess.Popen(['true']); gone.wait()
        same_failure.watch(self.folder, 3, [gone.pid, run.pid], every=0.01)
        self.assertEqual(run.wait(10), -15)
        self.page({'kind': 'read'})      # a page that ends as read after the signal does not take the line back
        self.assertIn('its first 3 pages', self.said())

    def test_the_watcher_looks_again_until_there_is_a_verdict(self):
        self.page(); self.page()
        looked = []
        def later(_):
            looked.append(1); self.page()
        real, same_failure.time.sleep = same_failure.time.sleep, later
        self.addCleanup(setattr, same_failure.time, 'sleep', real)
        same_failure.watch(self.folder, 3, [])
        self.assertEqual(len(looked), 1)

    def test_check_says_the_line_or_nothing_and_succeeds_either_way(self):
        for pages, words in ((2, ''), (1, 'the reading is ended')):
            for _ in range(pages): self.page()
            with contextlib.redirect_stdout(io.StringIO()) as out: self.assertEqual(same_failure.main(['check', self.folder, '3']), 0)
            self.assertIn(words, out.getvalue())
            self.assertEqual(bool(words), bool(out.getvalue()))


class TheEndOfAPass(unittest.TestCase):
    def test_a_folder_of_batches_that_cannot_be_removed_leaves_no_address_in_the_logs(self):
        """A browser of an ended reading may still be writing under batches/; here a folder that may not be written stands for it."""
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); root = d.name
        held = os.path.join(root, 'batches', 'held')
        os.makedirs(held); open(os.path.join(held, 'file'), 'w').close(); os.chmod(held, 0o500)
        self.addCleanup(os.chmod, held, 0o700)
        log = os.path.join(root, 'read-x.log')
        with open(log, 'w', encoding='utf-8') as f: f.write('read http://10.1.2.3:18100/\n')
        with open(os.path.join(HERE, 'dev_loop.sh'), encoding='utf-8') as f: script = f.read()
        stop = script[script.index('stop_frozen() {'):]
        stop = stop[:stop.index('\n}\n') + 3]
        code = f'set -eu\nSTARTED_SERVER=0; SERVED_PAGES="{root}/served.json"; HOME_DIR="{root}"; OUT="{root}"; BIND=10.1.2.3\n{stop}trap stop_frozen EXIT\nexit 1\n'
        self.assertEqual(subprocess.run(['sh', '-c', code], capture_output=True, check=False).returncode, 1)
        with open(log, encoding='utf-8') as f: self.assertEqual(f.read(), 'read http://capture-host:18100/\n')


if __name__ == '__main__': unittest.main()
