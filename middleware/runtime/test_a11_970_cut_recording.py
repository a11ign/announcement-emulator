"""A11-970: a recording of a runtime that was killed replays up to its last whole page (`replay.py`). The predictor is a stand-in: what is told to it is what is checked, and it needs no NVDA."""
import contextlib, gzip, io, json, os, sys, tempfile, types, unittest, zlib
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay


class Predictor:
    """What `main.Feed` calls. A record for each tree and each event, and one at the finish."""
    def __init__(self, send, **options): self.send = send; self.sweeping = {}
    def on_snapshot(self, snap, arrived=None): self.send({'saw': 'snap', 'page': snap['page']})
    def on_page_event(self, event, arrived=None): self.send({'saw': event['e'], 'page': event['page']})
    def restart(self): pass
    def settle_events(self, now): pass
    def settle_states(self, now, reading=False): pass
    def awaiting_tree(self, now): return False
    def run_sweep(self): return False
    def collect_sweeps(self, wait=False): pass
    def finish(self): self.send({'saw': 'finish'}); return {}


def snap(page, seq): return {'k': 'snap', 'arrived': seq, 'body': {'seq': seq, 'page': page, 't': seq * 1000, 'url': f'http://h:{18000 + page}/'}}
def event(page, what, t=0): return {'k': 'page', 'arrived': 1, 'body': {'e': what, 'page': page, 't': t}}
def closed(page, t): return event(page, 'closed', t)


META = {'k': 'meta', 'v': 2, 'sweeps': False}
TWO_PAGES = [snap(1, 1), {'k': 'tick'}, closed(1, 100), snap(2, 2), {'k': 'tick'}, closed(2, 200), snap(3, 3), {'k': 'tick'}, event(3, 'keydown')]


def lines(rows): return ''.join(json.dumps(row, separators=(',', ':')) + '\n' for row in [META, *rows]).encode()


def flushed(data):
    """Packed and flushed, with no end: what a killed writer leaves."""
    packer = zlib.compressobj(1, zlib.DEFLATED, 31)
    return packer.compress(data) + packer.flush(zlib.Z_SYNC_FLUSH)


class Cut(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.path = os.path.join(d.name, 'r.jsonl.gz'); self.out = os.path.join(d.name, 'out.json')
        fake = types.ModuleType('predict'); fake.Predictor = Predictor; fake.time = None; fake.is_time = lambda t: True
        patch = mock.patch.dict(sys.modules, {'predict': fake}); patch.start(); self.addCleanup(patch.stop)

    def replayed(self, packed):
        with open(self.path, 'wb') as f: f.write(packed)
        replay.main([self.path, '--out', self.out])
        with open(self.out) as f: return json.load(f)

    def saw(self, result): return [(r['saw'], r.get('page')) for r in result['records']]

    UP_TO_TWO = [('snap', 1), ('closed', 1), ('snap', 2), ('closed', 2), ('finish', None)]

    def test_wherever_the_file_ends_it_replays_to_the_last_whole_page_and_says_so(self):
        data = lines(TWO_PAGES)
        for name, packed in (('no trailer', flushed(data)),
                             ('inside a line', flushed(data[:-20])),
                             ('inside a deflate block', flushed(lines(TWO_PAGES[:6])) + gzip.compress(lines(TWO_PAGES[6:]) * 50, mtime=0)[10:40]),
                             ('a whole gzip file of a runtime that died', gzip.compress(data))):
            with self.subTest(name):
                result = self.replayed(packed)
                self.assertEqual((self.saw(result), result['cut']), (self.UP_TO_TWO, {'closedAt': 200, 'pages': 2, 'ports': [18001, 18002]}))

    def test_a_file_cut_at_any_byte_past_the_first_page_gives_one_or_both_pages(self):
        packed = gzip.compress(lines(TWO_PAGES), mtime=0)
        pages = set()
        for end in range(1, len(packed)):
            with open(self.path, 'wb') as f: f.write(packed[:end])
            found = replay.whole_pages(replay.read_rows(self.path, True))
            pages.add(found and found[1]['pages'])
        self.assertEqual(pages, {None, 1, 2})

    def test_a_whole_recording_is_replayed_to_its_end_and_its_output_has_no_cut(self):
        result = self.replayed(gzip.compress(lines([*TWO_PAGES, {'k': 'drained', 'id': 1}])))
        self.assertEqual(sorted(result), ['records', 'stats'])
        self.assertEqual(self.saw(result)[-3:], [('snap', 3), ('keydown', 3), ('finish', None)])

    def test_a_recording_with_its_drain_and_no_trailer_is_whole(self):
        self.assertNotIn('cut', self.replayed(flushed(lines([*TWO_PAGES, {'k': 'drained', 'id': 1}]))))

    def test_a_page_still_open_is_not_whole_and_neither_is_the_one_closed_while_it_was(self):
        result = self.replayed(flushed(lines([snap(1, 1), closed(1, 100), snap(2, 2), snap(3, 3), closed(2, 200)])))
        self.assertEqual(result['cut'], {'closedAt': 100, 'pages': 1, 'ports': [18001]})

    def test_a_row_that_comes_late_for_a_closed_page_does_not_open_it(self):
        result = self.replayed(flushed(lines([snap(1, 1), closed(1, 100), event(1, 'focusin'), snap(2, 2), closed(2, 200)])))
        self.assertEqual(result['cut'], {'closedAt': 200, 'pages': 2, 'ports': [18001, 18002]})

    def test_a_browser_reached_again_numbers_its_pages_from_the_start(self):
        ready = {'k': 'ready', 'arrived': 1, 'body': {'t': 1}}
        result = self.replayed(flushed(lines([snap(1, 1), closed(1, 100), ready, snap(1, 2), closed(1, 200), snap(2, 3)])))
        self.assertEqual(result['cut'], {'closedAt': 200, 'pages': 2, 'ports': [18001]})

    def test_with_no_whole_page_it_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'ends before its drain'): self.replayed(flushed(lines(TWO_PAGES[:2])))

    def test_damaged_data_is_no_cut(self):
        packed = bytearray(gzip.compress(lines(TWO_PAGES * 20), mtime=0)); packed[20:30] = b'\xff' * 10
        with self.assertRaises(zlib.error): self.replayed(bytes(packed))


if __name__ == '__main__': unittest.main()
