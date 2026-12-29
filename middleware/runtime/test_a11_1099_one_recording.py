"""A11-1099: a recording belongs to one runtime (`main.claim`). The reporter starts a runtime for each configured worker, and both are given the same AE_RECORD: two writers of one file mixed their pieces.

All but the last test need nothing but Python. The last starts two real runtimes, which needs the emulator's virtualenv and NVDA's source ($EMU_DOWNLOADS), and is skipped without them."""
import contextlib, gzip, io, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main
from test_replay import HAVE, PYTHON, replay_file


def lines(path):
    with (gzip.open if path.endswith('.gz') else open)(path, 'rt') as f: return [json.loads(line) for line in f]


def bytes_of(path):
    with open(path, 'rb') as f: return f.read()


class OneRecordingForOneRuntime(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.dir = d.name
        self.said = io.StringIO(); quiet = contextlib.redirect_stderr(self.said); quiet.__enter__(); self.addCleanup(quiet.__exit__, None, None, None)

    def at(self, name): return os.path.join(self.dir, name)

    def assert_each_holds_its_own_rows(self, name, second):
        """Two recordings of one name, written in turn as two runtimes are, are two files with their own rows."""
        makers = ('first', 'second')
        records = [main.Recording(self.at(name), maker=maker) for maker in makers]
        for n in range(2000):
            for maker, record in zip(makers, records): record.step('tick', arrived=n, maker=maker)
            if n % 500 == 0:
                for record in records: record.step('drained', id=n)
        for record in records: record.close(); record.join(30)
        self.assertEqual(sorted(os.listdir(self.dir)), sorted([name, second]))
        for file, maker in zip((name, second), makers):
            first, *rows = lines(self.at(file))
            self.assertEqual((first['k'], first['maker']), ('meta', maker))
            self.assertEqual([r['k'] for r in rows].count('meta'), 0)
            self.assertEqual([r['arrived'] for r in rows if r['k'] == 'tick'], list(range(2000)))
            self.assertEqual({r['maker'] for r in rows if r['k'] == 'tick'}, {maker})

    def test_two_packed_recordings_of_one_name_are_two_files(self):
        self.assert_each_holds_its_own_rows('walk.jsonl.gz', 'walk-2.jsonl.gz')

    def test_two_plain_recordings_of_one_name_are_two_files(self):
        self.assert_each_holds_its_own_rows('walk.jsonl', 'walk-2.jsonl')

    def test_a_cut_recording_of_an_earlier_run_is_left_byte_for_byte(self):
        cut = gzip.compress(b'{"k":"meta"}\n' * 100)[:-12]
        with open(self.at('walk.jsonl.gz'), 'wb') as f: f.write(cut)
        record = main.Recording(self.at('walk.jsonl.gz')); record.close(); record.join(30)
        self.assertEqual(bytes_of(self.at('walk.jsonl.gz')), cut)
        self.assertEqual([r['k'] for r in lines(record.path)], ['meta'])

    def test_the_number_is_the_first_that_is_free_and_goes_before_the_whole_extension(self):
        for asked, taken in (('a.jsonl.gz', 'a-3.jsonl.gz'), ('my.walk.jsonl', 'my.walk-3.jsonl'), ('b.gz', 'b-3.gz'), ('c.rec', 'c-3.rec'), ('d', 'd-3')):
            with self.subTest(asked):
                second = taken.replace('-3', '-2')
                for name in (asked, second): open(self.at(name), 'x').close()
                self.assertEqual(main.claim(self.at(asked)), self.at(taken))

    def test_the_name_taken_is_said_once_and_only_when_it_is_not_the_one_asked_for(self):
        self.assertEqual(main.claim(self.at('walk.jsonl')), self.at('walk.jsonl'))
        self.assertEqual(self.said.getvalue(), '')
        main.claim(self.at('walk.jsonl'))
        said = self.said.getvalue().splitlines()
        self.assertEqual(len(said), 1)
        self.assertIn(self.at('walk-2.jsonl'), said[0]); self.assertIn('%p', said[0])

    def test_the_process_number_is_still_put_in_the_name(self):
        args = type('Args', (), {'no_sweeps': False, 'report_focus': False})()
        with mock.patch.dict(os.environ, {'AE_RECORD': self.at('r-%p.jsonl')}):
            record = main.open_recording(args); record.close()
        self.assertEqual(record.path, self.at(f'r-{os.getpid()}.jsonl'))
        self.assertEqual(os.listdir(self.dir), [f'r-{os.getpid()}.jsonl'])

    def test_a_device_or_a_pipe_is_written_as_it_is(self):
        record = main.Recording(os.devnull); record.close()
        self.assertEqual(record.path, os.devnull)
        os.mkfifo(self.at('pipe'))
        self.assertEqual(main.claim(self.at('pipe')), self.at('pipe'))
        with mock.patch.object(os.path, 'isfile', lambda path: True), mock.patch.object(os.path, 'exists', lambda path: True):      # `/dev/stderr` redirected to a file
            self.assertEqual(main.claim('/dev/stderr'), '/dev/stderr')
        self.assertEqual(self.said.getvalue(), '')


@unittest.skipUnless(HAVE, 'needs the emulator virtualenv and NVDA source ($EMU_DOWNLOADS)')
class TwoRuntimesOneName(unittest.TestCase):
    def test_two_runtimes_given_one_name_leave_two_recordings_that_replay(self):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, 'AE_RECORD': os.path.join(d, 'walk.jsonl.gz')}
            command = [PYTHON, '-I', os.path.join(HERE, 'main.py'), '--cdp', '1', '--no-sweeps']      # no browser is on port 1: the two only have to start, record and end
            children = [subprocess.Popen(command, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
            try:
                for child in children:
                    line = child.stdout.readline()
                    if not line: child.kill(); self.fail(f'a runtime ended before it was ready: {child.stderr.read()}')
                    self.assertEqual(json.loads(line)['type'], 'ready')
                # As the middleware stops one (`src/runtime.ts`): `quit` only once `drained` is back. The end of stdin gives a runtime 2 s to end (`main.END_WAIT`): sent with the drain, the drain was in them, and a
                # slow one was ended with its recording cut and exit code 0.
                for child in children: child.stdin.write('{"cmd":"drain","id":1}\n'); child.stdin.flush()
                for child in children:
                    while (line := child.stdout.readline()) and json.loads(line)['type'] != 'drained': pass
                said = [child.communicate('{"cmd":"quit"}\n', timeout=60)[1] for child in children]
            finally:
                for child in children: child.kill(); child.wait()
            self.assertEqual([child.returncode for child in children], [0, 0], said)
            self.assertEqual(sorted(os.listdir(d)), ['walk-2.jsonl.gz', 'walk.jsonl.gz'])
            for name in os.listdir(d):
                kinds = [r['k'] for r in lines(os.path.join(d, name))]
                self.assertEqual((kinds.count('meta'), kinds.count('drained')), (1, 1))
                replay_file(os.path.join(d, name))


if __name__ == '__main__': unittest.main()
