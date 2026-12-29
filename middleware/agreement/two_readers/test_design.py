"""The shell lines `design --jobs` prints (A11-1119): one a batch, the second reader's job on the same boxes as the first's."""
import json, os, shlex, subprocess, tempfile, unittest

from two_readers import design

# Records each call's arguments, one JSON list a line, and prints a job ID as `fleet capture submit` does; `FAIL` makes it refuse.
FLEET = """#!/usr/bin/env python3
import json, os, sys
with open(os.environ['CALLS'], 'a') as f: f.write(json.dumps(sys.argv[1:]) + '\\n')
if os.environ.get('FAIL'): sys.exit(2)
with open(os.environ['CALLS']) as f: print(f'fj-{len(f.readlines())}')
"""


def pages():
    ports = sorted({*design.PILOT, *design.APART, *design.FROZEN_PAGE_PORTS, *range(18200, 18222)})
    return [{'port': p, 'path': '/', 'live': 'x'} for p in ports]


def value_of(args, option): return args[args.index(option) + 1]


class JobLines(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.out = os.path.join(self.root, 'the jobs')      # a space, which a line must quote
        self.plan = design.design(pages())
        self.lines = design.job_files(self.plan, self.out, 'h', 'b1,b2', 'nvda-worker@1', label='A11-1')

    def run_line(self, line, **env):
        """Runs a printed line in `sh` with a stand-in `fleet` first on PATH; returns its exit code and the arguments of each call."""
        fleet, calls = os.path.join(self.root, 'fleet'), os.path.join(self.root, 'calls')
        with open(fleet, 'w', encoding='utf-8') as f: f.write(FLEET)
        os.chmod(fleet, 0o755)
        open(calls, 'w').close()
        done = subprocess.run(['sh', '-c', line], env={**os.environ, 'PATH': f"{self.root}{os.pathsep}{os.environ['PATH']}", 'CALLS': calls, **env}, capture_output=True)
        with open(calls, encoding='utf-8') as f: return done.returncode, [json.loads(call) for call in f]

    def test_one_line_a_batch_with_both_readers_and_no_all_at_once(self):
        self.assertEqual(len(self.lines), len(self.plan['batches']))
        for batch, line in zip(self.plan['batches'], self.lines):
            for reader in batch['readers']: self.assertIn(f"batch-{batch['batch']:02d}.{reader}.body.json", line)
            self.assertNotIn('--all-at-once', line)
        with open(os.path.join(self.out, 'batch-01.pages.json'), encoding='utf-8') as f: self.assertEqual(json.load(f)[0], 'http://h:18506/')

    def test_the_second_readers_job_is_on_the_same_boxes_as_the_firsts(self):
        for batch, line in zip(self.plan['batches'][:2], self.lines):
            code, (first, second) = self.run_line(line)
            self.assertEqual(code, 0)
            pages_file = os.path.join(self.out, f"batch-{batch['batch']:02d}.pages.json")
            bodies = [os.path.join(self.out, f"batch-{batch['batch']:02d}.{reader}.body.json") for reader in batch['readers']]
            shared = lambda body: ['--steps', '600', '--probe', 'typing,dialog', '--body-json', body, '--trial', 'nvda-worker@1', '--label', 'A11-1']
            self.assertEqual(first, ['capture', 'submit', '--pages', pages_file, '--boxes', 'b1,b2', '--passes', str(batch['passes']), *shared(bodies[0])])
            self.assertEqual(second, ['capture', 'submit', '--pages', pages_file, *shared(bodies[1]), '--same-box-as', 'fj-1'])

    def test_a_refused_first_job_sends_no_second(self):
        code, calls = self.run_line(self.lines[0], FAIL='1')
        self.assertNotEqual(code, 0)
        self.assertEqual(len(calls), 1)


if __name__ == '__main__': unittest.main()
