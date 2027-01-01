"""A11-1231: what is kept of a base, and that nothing is read out of date."""
import os, pathlib, stat, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import compare, kept_base, short, sides      # noqa: E402


class TheStore(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = os.path.join(folder.name, 'kept')

    def test_what_is_written_is_read_with_its_date_in_a_folder_no_other_user_reads(self):
        store = kept_base.Store(self.folder)
        self.assertIsNone(store.read('one'))
        store.write('one', {'bytes': 1})
        self.assertEqual(store.read('one')['value'], {'bytes': 1})
        self.assertRegex(store.read('one')['when'], r'^\d{4}-\d\d-\d\d ')
        self.assertEqual(stat.S_IMODE(os.stat(self.folder).st_mode), 0o700)
        self.assertEqual(os.listdir(self.folder), ['one.json'])

    def test_fresh_reads_nothing_and_writes_anew(self):
        kept_base.Store(self.folder).write('one', 1)
        fresh = kept_base.Store(self.folder, fresh=True)
        self.assertIsNone(fresh.read('one'))
        fresh.write('one', 2)
        self.assertEqual(kept_base.Store(self.folder).read('one')['value'], 2)

    def test_the_least_recently_used_go(self):
        store = kept_base.Store(self.folder)
        for n in range(kept_base.STORE_LIMIT):
            store.write(str(n), n); os.utime(os.path.join(self.folder, f'{n}.json'), (1000 + n, 1000 + n))
        store.read('0')      # used now
        store.write('more', 1)
        self.assertEqual(len(os.listdir(self.folder)), kept_base.STORE_LIMIT)
        self.assertEqual((store.read('1'), store.read('0')['value'], store.read('more')['value']), (None, 0, 1))

    def test_a_store_that_cannot_be_written_costs_nothing(self):
        pathlib.Path(self.folder).write_text('a file, not a folder')
        kept_base.Store(self.folder).write('one', 1)


class TheKey(unittest.TestCase):
    """A changed tree, bundle, input, benchmark file, processor or memory method is not answered from the store."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)
        for name in ('inputs', 'layout', 'tool'): (self.folder / name).mkdir()
        self.put('inputs/form-100.raw.json.xz', 'a'); self.put('inputs/mixed-1000.raw.json.xz', 'a'); self.put('layout/bundle.json', 'a'); self.put('tool/judge.py', 'a'); self.put('tool/test_judge.py', 'a')

    def put(self, name, text): (self.folder / name).write_text(text)

    def key(self, tree='a', processor='p', anonymous=True, kind=kept_base.COUNTS, case='form-100'):
        side = sides.Side('base', '/base', {'middleware/runtime/replay.py': tree}, None, str(self.folder / 'layout'))
        args = compare.parser().parse_args(['base'])
        comparison = short.Comparison(args, {'base': side}, None, print, print, [], processor)
        comparison.anonymous = anonymous
        here = sides.HERE
        sides.HERE = str(self.folder / 'tool')
        try: return comparison.key(kind, case, str(self.folder / 'inputs'))
        finally: sides.HERE = here

    def test_it_holds_everything_that_could_change_what_is_kept(self):
        was = self.key()
        self.assertEqual(was, self.key())
        for changed in ({'tree': 'b'}, {'processor': 'q'}, {'anonymous': False}, {'kind': kept_base.RUN}, {'case': 'mixed-1000'}): self.assertNotEqual(was, self.key(**changed), changed)
        for name in ('inputs/form-100.raw.json.xz', 'layout/bundle.json', 'tool/judge.py'):
            self.put(name, 'b')
            self.assertNotEqual(was, self.key(), name)
            self.put(name, 'a')

    def test_a_test_of_the_benchmark_and_another_cases_input_are_no_part_of_it(self):
        was = self.key()
        self.put('tool/test_judge.py', 'b'); self.put('inputs/mixed-1000.raw.json.xz', 'b')
        self.assertEqual(was, self.key())


if __name__ == '__main__': unittest.main()
