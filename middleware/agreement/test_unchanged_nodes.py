"""A11-1196: unchanged_nodes.py, held on a small made recording whose counts are known."""
import contextlib, gzip, io, json, os, tempfile, unittest

import unchanged_nodes


def node(uid, name='a', role='link', left=0, **state): return {'uid': uid, 'ix': uid, 'role': role, 'name': name, 'location': {'left': left}, 'state': state}


def rows(*trees):
    yield {'k': 'page', 'body': {'page': 1, 'url': 'http://127.0.0.1:18001/'}}
    yield {'k': 'page', 'body': {'page': 2, 'url': 'http://127.0.0.1:18002/'}}
    for page, nodes in trees: yield {'k': 'snap', 'body': {'page': page, 'url': f'http://127.0.0.1:1800{page}/', 'title': 't', 'nodes': nodes}}


class Counting(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        first = [node(0), node(1), node(2), node(3, role='staticText')]
        second = [node(0), node(1, left=5), node(2, offscreen=True), node(3, role='staticText')]      # two identical, all four but for the box and off screen
        third = [node(0, name='b'), node(1, left=5), node(2, offscreen=True), node(3, name='c', role='staticText')]      # a name and a text
        fourth = third[:3]      # another shape
        batch = os.path.join(self.folder.name, '160.0.1', 'batches', 'pages-000'); os.makedirs(batch)
        with open(os.path.join(batch, 'report.json'), 'w') as f: f.write('{"url": "http://127.0.0.1:18001/"}')
        with gzip.open(os.path.join(batch, 'recording-1.jsonl.gz'), 'wt') as f:
            for row in rows((1, first), (2, first), (1, second), (1, third), (1, fourth)): f.write(json.dumps(row, separators=(',', ':')) + '\n')

    def test_the_counts_of_one_page_are_those_of_its_trees_each_against_the_one_before(self):
        counted = unchanged_nodes.count(self.folder.name, {18001})
        self.assertEqual(list(counted), [(18001, '160.0.1')])
        c = counted[(18001, '160.0.1')]
        self.assertEqual((c.trees, c.pairs, c.nodes, c.identical, c.but_box, c.same_shape), (4, 3, 11, 2 + 2 + 3, 4 + 2 + 3, 2))
        self.assertEqual(dict(c.reads_with), {'name': 1, 'text': 1})

    def test_the_table_is_printed_and_a_page_that_is_not_in_the_recordings_fails_the_run(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said): status = unchanged_nodes.main([self.folder.name, '--ports', '18001'])
        self.assertEqual(status, 0); self.assertIn('| 18001 | 160 | 4 | 63.6% | 81.8% | 2 of 3 |', said.getvalue())
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(unchanged_nodes.main([self.folder.name, '--ports', '18001,18009']), 1)


if __name__ == '__main__': unittest.main()
