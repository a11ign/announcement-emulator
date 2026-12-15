"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)"""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shard_pages as sp


def pages(n): return {'rule': 'rule.md', 'short': [], 'sample': [{'url': f'https://p{i}.example/', 'order': i} for i in range(1, n + 1)], 'rejected': [{'url': 'https://r.example/'}]}


class Shards(unittest.TestCase):
    def test_a_page_is_in_exactly_one_shard_and_the_places_are_dealt_in_turn(self):
        parts = sp.shards(pages(7), 3)
        self.assertEqual([[p['order'] for p in part['sample']] for part in parts], [[1, 4, 7], [2, 5], [3, 6]])

    def test_every_other_key_is_kept_as_it_is(self):
        whole = pages(4)
        for part in sp.shards(whole, 2):
            self.assertEqual({k: v for k, v in part.items() if k != 'sample'}, {k: v for k, v in whole.items() if k != 'sample'})

    def test_one_shard_is_the_whole_file(self):
        whole = pages(5)
        self.assertEqual(sp.shards(whole, 1), [whole])

    def test_as_many_shards_as_pages_is_a_page_to_a_shard(self):
        self.assertEqual([len(p['sample']) for p in sp.shards(pages(4), 4)], [1, 1, 1, 1])

    def test_fewer_than_one_shard_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'at least 1'): sp.shards(pages(4), 0)

    def test_more_shards_than_pages_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'would be empty'): sp.shards(pages(4), 5)

    def test_the_input_is_not_changed(self):
        whole = pages(6); before = json.dumps(whole)
        sp.shards(whole, 4)
        self.assertEqual(json.dumps(whole), before)


class Command(unittest.TestCase):
    def test_it_writes_a_file_for_each_shard_and_names_them_by_place(self):
        with tempfile.TemporaryDirectory() as d:
            source = os.path.join(d, 'held-out-pages.json')
            with open(source, 'w') as f: json.dump(pages(5), f)
            done = subprocess.run([sys.executable, os.path.join(HERE, 'shard_pages.py'), source, '2', os.path.join(d, 'out')], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(sorted(os.listdir(os.path.join(d, 'out'))), ['shard-1.json', 'shard-2.json'])
            with open(os.path.join(d, 'out', 'shard-2.json')) as f: self.assertEqual([p['order'] for p in json.load(f)['sample']], [2, 4])

    def test_a_bad_count_exits_non_zero_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            source = os.path.join(d, 'p.json')
            with open(source, 'w') as f: json.dump(pages(3), f)
            done = subprocess.run([sys.executable, os.path.join(HERE, 'shard_pages.py'), source, '9', os.path.join(d, 'out')], capture_output=True, text=True)
            self.assertNotEqual(done.returncode, 0)
            self.assertFalse(os.path.exists(os.path.join(d, 'out')))


if __name__ == '__main__': unittest.main()
