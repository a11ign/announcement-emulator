"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1057_two_copies.py'   (from the repository root)

A11-1057: two copies of the corpus walk side by side, each under a limit of its own (copy_limit.sh), in a real Chromium and with no Foresay. One reads a generated page that keeps allocating and then a still page,
the other reads still pages. The growing page is reported as not read, the page after it is read, and the other copy finishes. The page stops at 1.5 GB, so that the run with no limit is safe: it is then red,
since the page is read like any other.

Needs a user service manager and the middleware's Playwright with its Chromium (pnpm install, playwright install chromium); skipped without, and failed there where PASS_SCOPE_REQUIRED=1 is set."""
import base64, io, json, os, shutil, signal, socket, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import measure                                   # noqa: E402
from test_pass_scope import WHY_NOT, write       # noqa: E402

MIDDLEWARE = os.path.dirname(HERE)
SUITE = os.path.join(MIDDLEWARE, 'sample-suite')
LIMIT_MIB = 800
REPORT = 'import os; os.makedirs("test-results", exist_ok=True); open("test-results/report.json", "w").write(\'{"suites": []}\'); '


def why_not():
    if WHY_NOT: return f'no scope can be made here: {WHY_NOT}'
    if not os.path.isdir(os.path.join(MIDDLEWARE, 'node_modules', '@playwright', 'test')): return 'the middleware has no Playwright installed'
    found = subprocess.run(['node', '-e', 'require("fs").accessSync(require("@playwright/test").chromium.executablePath())'], cwd=MIDDLEWARE, capture_output=True, check=False)
    return 'Playwright has no Chromium here' if found.returncode else None


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def walked(report):
    """[(page's file name, the test's status, its `overLimit` mark)] in the order the tests are listed."""
    found = []
    def walk(suite):
        for child in suite.get('suites', []): walk(child)
        for spec in suite.get('specs', []):
            result = spec['tests'][0]['results'][-1]
            attached = {a['name']: a for a in result['attachments']}
            memory = json.loads(base64.b64decode(attached['test-memory.json']['body']))
            found.append((spec['title'].rsplit('/', 1)[1], result['status'], memory.get('overLimit')))
    walk(report)
    return found


def read_copy(project, done, seconds=240):
    """(report, the log's one line, output) of a copy started in `project`. Where it cannot give them, the failure says how the copy ended: its exit code, its whole output and its log (A11-1179)."""
    try:
        done.wait(seconds)
    except subprocess.TimeoutExpired:
        raise AssertionError(how_it_ended(project, f'the copy had not ended after {seconds} s')) from None
    try:
        with open(os.path.join(project, 'test-results', 'report.json'), encoding='utf-8') as f: report = json.load(f)
        with open(os.path.join(project, 'copies.log'), encoding='utf-8') as f: [logged] = [json.loads(line) for line in f]
    except (OSError, ValueError) as error:
        raise AssertionError(how_it_ended(project, f'the copy ended with exit code {done.returncode}', error)) from error
    return report, logged, text_of(project, 'output')


READ_AGAIN = 'read again without it'
KILLED = 128 + signal.SIGKILL      # as copy_limit.sh hands it on
TRIES = 3
def read_where_one_was_ended(start, more_were_ended):
    """`read_copy` of the copy `start(<name's ending>)` gives. The kernel may end a second process before the first one's memory is back, and which one no test can choose: only such a copy is started again, TRIES times
    at most in all. It is one that ended with KILLED and no report, where the second was copy_limit.py itself, or one of which `more_were_ended(logged, output)` says so. A copy that hangs, or that is told wrongly, is so every time."""
    for attempt in range(1, TRIES + 1):
        copy = start(f'-{attempt}')
        try:
            report, logged, output = read_copy(*copy)
            if attempt == TRIES or not more_were_ended(logged, output): return report, logged, output
        except AssertionError:
            if attempt == TRIES or copy[1].returncode != KILLED: raise
            logged = f'the copy itself, status {KILLED}'
        print(f'more than one process was ended, read once more: {logged}', file=sys.stderr)


def how_it_ended(project, ending, error=''):
    return f'{ending}. {error}\n--- output ---\n{text_of(project, "output")}\n--- copies.log ---\n{text_of(project, "copies.log")}'


def text_of(project, name):
    try:
        with open(os.path.join(project, name), encoding='utf-8', errors='replace') as f: return f.read()
    except FileNotFoundError:
        return f'(no {name})'


class ReadOnceMore(unittest.TestCase):
    """Which copies are started again, over copies that ended as given: no scope and no browser, so it is never skipped."""
    def read(self, *copies):
        """(the count of kills of the copy that was read, or how it failed; how many were started). A copy is given as its count of kills, or as the status it ended with and no report."""
        started = []
        def start(ending): started.append(ending); return left.pop(0)
        def ended(kills=0, status=0): return {'kills': kills}, mock.Mock(returncode=status)
        left = [ended(**each) for each in copies]
        def read_copy_that_ended(logged, done):
            if done.returncode: raise AssertionError(f'exit code {done.returncode}')
            return 'a report', logged, ''
        with mock.patch(f'{__name__}.read_copy', read_copy_that_ended), mock.patch('sys.stderr', new_callable=io.StringIO):
            try: result = read_where_one_was_ended(start, lambda logged, _: logged['kills'] > 1)[1]['kills']
            except AssertionError as failed: result = str(failed)
        self.assertEqual(len(set(started)), len(started), 'each has a folder of its own')
        return result, len(started)

    def test_one_that_was_ended_as_expected_is_read_once(self):
        self.assertEqual(self.read({'kills': 1}), (1, 1))

    def test_one_of_which_more_were_ended_is_started_again(self):
        self.assertEqual(self.read({'kills': 2}, {'kills': 1}), (1, 2))

    def test_one_the_kernel_ended_whole_is_started_again(self):
        self.assertEqual(self.read({'status': KILLED}, {'kills': 1}), (1, 2))

    def test_none_is_started_again_for_ever(self):
        self.assertEqual(self.read(*[{'kills': 2}] * TRIES), (2, TRIES))
        self.assertEqual(self.read(*[{'status': KILLED}] * TRIES), ('exit code 137', TRIES))

    def test_one_that_ended_otherwise_with_no_report_fails_at_once(self):
        self.assertEqual(self.read({'status': 1}), ('exit code 1', 1))


class HowACopyEnded(unittest.TestCase):
    """`read_copy` on copies that end at once: no scope and no browser, so it is never skipped."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.project = folder.name

    def copy(self, script):
        with open(os.path.join(self.project, 'output'), 'w', encoding='utf-8') as output:
            done = subprocess.Popen([sys.executable, '-c', script], cwd=self.project, stdout=output, stderr=output)
        self.addCleanup(done.wait); self.addCleanup(done.kill)
        return done

    def failure(self, script, seconds=60):
        with self.assertRaises(AssertionError) as failed:
            read_copy(self.project, self.copy(script), seconds)
        return str(failed.exception)

    def test_no_report_and_no_log(self):
        said = self.failure('print("what it said"); raise SystemExit(3)')
        for part in ('exit code 3', 'what it said', '(no copies.log)', 'report.json'): self.assertIn(part, said)

    def test_no_report_and_a_log(self):
        said = self.failure('open("copies.log", "w").write(\'{"kills": 0}\\n\'); print("what it said"); raise SystemExit(1)')
        for part in ('exit code 1', 'what it said', '{"kills": 0}', 'report.json'): self.assertIn(part, said)

    def test_a_report_and_no_log(self):
        said = self.failure(REPORT + 'print("what it said")')
        for part in ('exit code 0', 'what it said', '(no copies.log)'): self.assertIn(part, said)

    def test_a_log_with_no_line_or_two(self):
        for lines in ([], ['{"kills": 1}', '{"kills": 2}']):
            text = ''.join(f'{line}\n' for line in lines)
            said = self.failure(REPORT + f'open("copies.log", "w").write({text!r}); print("what it said")')
            for part in ('exit code 0', 'what it said', f'--- copies.log ---\n{text}'): self.assertIn(part, said)

    def test_a_copy_that_has_not_ended(self):
        said = self.failure('import time; print("what it said", flush=True); time.sleep(60)', seconds=5)
        for part in ('had not ended after 5 s', 'what it said', '(no copies.log)'): self.assertIn(part, said)

    def test_a_whole_copy_gives_its_report_its_line_and_its_output(self):
        done = self.copy(REPORT + 'open("copies.log", "w").write(\'{"kills": 0}\\n\'); print("what it said")')
        self.assertEqual(read_copy(self.project, done), ({'suites': []}, {'kills': 0}, 'what it said\n'))


def start_copy(case, home, name, pages, beside='', folder='a11-1057', listing=None):
    """A copy of the sample suite under `home` that reads `pages` (of pages/`folder`) with one worker, held to the limit; `case` cleans up after it. `beside` is a shell command run in the copy beside it. `listing` is what the pages file says of a page besides its address, by page."""
    project = os.path.join(home, name)
    shutil.copytree(SUITE, project, ignore=shutil.ignore_patterns('node_modules', 'test-results', 'playwright-report'))
    os.symlink(os.path.join(MIDDLEWARE, 'node_modules'), os.path.join(project, 'node_modules'))
    port = free_port()
    listed = write(os.path.join(project, 'pages.json'), json.dumps([{'address': f'http://127.0.0.1:{port}/{folder}/{page}', **(listing or {}).get(page, {})} for page in pages]))
    command = f'{beside} exec "{os.path.join(MIDDLEWARE, "node_modules", ".bin", "playwright")}" test --config playwright.plain.config.ts --project=corpus'
    env = {**{k: v for k, v in os.environ.items() if k not in ('CI', 'PASS_SCOPE_MAIN', 'WORKERS', 'AE_RECORD')}, 'CORPUS_PAGES': listed, 'SAMPLE_SUITE_PORT': str(port),
           'COPY_LIMIT_MIB': str(LIMIT_MIB), 'COPY_LIMIT_LOG': os.path.join(project, 'copies.log')}
    output = open(os.path.join(project, 'output'), 'w', encoding='utf-8'); case.addCleanup(output.close)
    done = subprocess.Popen(['sh', os.path.join(HERE, 'copy_limit.sh'), '1', 'sh', '-c', command], cwd=project, env=env, stdout=output, stderr=output)
    case.addCleanup(done.wait); case.addCleanup(done.kill)
    return project, done


class TwoCopies(unittest.TestCase):
    def setUp(self):
        if why := why_not():
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(why)
            self.skipTest(why)
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = folder.name

    def start(self, name, pages, beside=''):
        return start_copy(self, self.home, name, pages, beside)

    def test_the_growing_pages_copy_reads_on_the_copy_beside_it_finishes_and_the_report_names_the_page(self):
        growing = self.start('growing', ['grows.html', 'still.html'])
        beside = self.start('beside', ['still.html', 'slow.html'])
        report, logged, output = read_copy(*growing)
        other_report, other_logged, other_output = read_copy(*beside)
        [grows, still] = walked(report)
        self.assertEqual((grows[:2], grows[2] and grows[2]['mb']), (('grows.html', 'failed'), LIMIT_MIB), output)
        self.assertEqual(still, ('still.html', 'passed', None), output)
        self.assertIn(f'grows.html: not read, over its memory limit of {LIMIT_MIB} MB', output)
        self.assertGreater(logged['kills'], 0)
        self.assertEqual([page.rsplit('/', 1)[1] for page in logged['overLimit']], ['grows.html'])
        self.assertEqual([page.rsplit('/', 1)[1] for page in measure.over_limit_pages(report)], ['grows.html'])
        self.assertEqual([found[1:] for found in walked(other_report)], [('passed', None)] * 2, other_output)
        self.assertEqual((other_logged['kills'], other_logged['overLimit']), (0, []))

    def test_where_a_stand_in_for_the_runtime_grows_while_a_page_is_open_the_copy_is_read_again_without_it(self):
        # it grows only while slow.html is open, which the second run does not open
        stand_in = write(os.path.join(self.home, 'stand_in.py'), '''import glob, os, time
while not any('slow.html' in open(p).read() for p in glob.glob(os.path.join(os.environ['COPY_LIMIT_NOTES'], '*.json'))): time.sleep(0.2)
held = []
while len(held) < 150: held.append(bytearray(b'x') * (10 * 1024 * 1024)); time.sleep(0.02)
''')
        def start(ending): return self.start(f'runtime{ending}', ['slow.html', 'still.html'], beside=f'"{sys.executable}" "{stand_in}" &')
        # with the tab as the second, both are laid to its page, and there is nothing to read again
        report, logged, output = read_where_one_was_ended(start, lambda logged, output: READ_AGAIN not in output and logged['kills'] > 1)
        [slow, still] = walked(report)
        self.assertEqual((slow[:2], slow[2] and slow[2]['mb']), (('slow.html', 'failed'), LIMIT_MIB), output)
        self.assertEqual(still[1:], ('passed', None), output)
        self.assertIn(f'was open: {READ_AGAIN}', output, logged)
        self.assertEqual([page.rsplit('/', 1)[1] for page in logged['overLimit']], ['slow.html'])


if __name__ == '__main__': unittest.main()
