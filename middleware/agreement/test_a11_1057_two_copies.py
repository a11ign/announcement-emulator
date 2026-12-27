"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1057_two_copies.py'   (from the repository root)

A11-1057: two copies of the corpus walk side by side, each under a limit of its own (copy_limit.sh), in a real Chromium and with no Foresay. One reads a generated page that keeps allocating and then a still page,
the other reads still pages. The growing page is reported as not read, the page after it is read, and the other copy finishes. The page stops at 1.5 GB, so that the run with no limit is safe: it is then red,
since the page is read like any other.

Needs a user service manager and the middleware's Playwright with its Chromium (pnpm install, playwright install chromium); skipped without, and failed there where PASS_SCOPE_REQUIRED=1 is set."""
import base64, json, os, shutil, socket, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import measure                                   # noqa: E402
from test_pass_scope import WHY_NOT, write       # noqa: E402

MIDDLEWARE = os.path.dirname(HERE)
SUITE = os.path.join(MIDDLEWARE, 'sample-suite')
LIMIT_MIB = 800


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


class TwoCopies(unittest.TestCase):
    def setUp(self):
        if why := why_not():
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(why)
            self.skipTest(why)
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = folder.name

    def start(self, name, pages, beside=''):
        """A copy of the sample suite that reads `pages` with one worker, held to the limit. `beside` is a shell command run in the copy beside it."""
        project = os.path.join(self.home, name)
        shutil.copytree(SUITE, project, ignore=shutil.ignore_patterns('node_modules', 'test-results', 'playwright-report'))
        os.symlink(os.path.join(MIDDLEWARE, 'node_modules'), os.path.join(project, 'node_modules'))
        port = free_port()
        listed = write(os.path.join(project, 'pages.json'), json.dumps([{'address': f'http://127.0.0.1:{port}/a11-1057/{page}'} for page in pages]))
        command = f'{beside} exec "{os.path.join(MIDDLEWARE, "node_modules", ".bin", "playwright")}" test --config playwright.plain.config.ts --project=corpus'
        env = {**{k: v for k, v in os.environ.items() if k not in ('CI', 'PASS_SCOPE_MAIN', 'WORKERS', 'AE_RECORD')}, 'CORPUS_PAGES': listed, 'SAMPLE_SUITE_PORT': str(port),
               'COPY_LIMIT_MIB': str(LIMIT_MIB), 'COPY_LIMIT_LOG': os.path.join(project, 'copies.log')}
        output = open(os.path.join(project, 'output'), 'w', encoding='utf-8'); self.addCleanup(output.close)
        done = subprocess.Popen(['sh', os.path.join(HERE, 'copy_limit.sh'), '1', 'sh', '-c', command], cwd=project, env=env, stdout=output, stderr=output)
        self.addCleanup(done.wait); self.addCleanup(done.kill)
        return project, done

    def finish(self, project, done):
        done.wait(240)
        with open(os.path.join(project, 'output'), encoding='utf-8') as f: output = f.read()
        with open(os.path.join(project, 'test-results', 'report.json'), encoding='utf-8') as f: report = json.load(f)
        with open(os.path.join(project, 'copies.log'), encoding='utf-8') as f: [logged] = [json.loads(line) for line in f]
        return report, logged, output

    def test_the_growing_pages_copy_reads_on_the_copy_beside_it_finishes_and_the_report_names_the_page(self):
        growing = self.start('growing', ['grows.html', 'still.html'])
        beside = self.start('beside', ['still.html', 'slow.html'])
        report, logged, output = self.finish(*growing)
        other_report, other_logged, other_output = self.finish(*beside)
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
        report, logged, output = self.finish(*self.start('runtime', ['slow.html', 'still.html'], beside=f'"{sys.executable}" "{stand_in}" &'))
        [slow, still] = walked(report)
        self.assertEqual((slow[:2], slow[2] and slow[2]['mb']), (('slow.html', 'failed'), LIMIT_MIB), output)
        self.assertEqual(still[1:], ('passed', None), output)
        self.assertIn('was open: read again without it', output)
        self.assertEqual([page.rsplit('/', 1)[1] for page in logged['overLimit']], ['slow.html'])


if __name__ == '__main__': unittest.main()
