"""A11-945: two runs side by side on one machine, each with a browser launched with the arguments the middleware gives (src/launch.ts): each runtime's connection hears its own browser's page and no other. Given one
port, as before, the second browser took it on [::1] and both runtimes were told by the first (results/dev-loop/a11-945).

In a real browser, through Playwright's own launch; skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing."""
import json, pathlib, shutil, subprocess, tempfile, time, unittest, os

import cdp
import own_browser

NODE = shutil.which('node')
MIDDLEWARE = pathlib.Path(__file__).resolve().parent.parent

# The arguments are the marks of the browsers to launch. A line on stdin opens a page in each, titled by its mark; the end of stdin closes them.
DRIVE = r"""
const {chromium} = require('@playwright/test');
(async () => {
  const {browserArgs} = await import(process.cwd() + '/src/launch.ts');
  const marks = process.argv.slice(1), browsers = [];
  try { for (const mark of marks) browsers.push(await chromium.launch({args: browserArgs(mark)})); }
  catch (error) { console.log(JSON.stringify({skip: 'no Chromium: ' + String(error.message).split('\n')[0]})); process.exit(0); }
  console.log(JSON.stringify({up: true}));
  process.stdin.once('data', async () => {
    for (const [i, browser] of browsers.entries()) await (await browser.newPage()).setContent(`<title>page of ${marks[i]}</title><h1>x</h1>`);
    console.log(JSON.stringify({opened: true}));
  });
  process.stdin.on('end', async () => { for (const browser of browsers) await browser.close(); process.exit(0); });
})();
"""


@unittest.skipUnless(NODE, 'node is not installed')
class TwoRunsSideBySide(unittest.TestCase):
    def setUp(self):
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): self.skipTest('playwright is not installed: pnpm --dir middleware install')
        made = tempfile.TemporaryDirectory(); self.addCleanup(made.cleanup); self.profiles = made.name      # Playwright makes its profiles here: no other browser of the machine's is looked at

    def launched(self, *marks):
        node = subprocess.Popen([NODE, '-e', DRIVE, *marks], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=MIDDLEWARE, env={**os.environ, 'TMPDIR': self.profiles})
        def end():
            node.stdin.close()
            try: node.wait(30)
            except subprocess.TimeoutExpired: node.kill(); node.wait()
            node.stdout.close()
        self.addCleanup(end)
        got = json.loads(node.stdout.readline())
        if 'skip' in got: self.skipTest(got['skip'])
        return node

    def runtime(self, mark):
        """The connection a runtime with `mark` makes, and the titles of the pages it is told."""
        titles = set(); connected = []
        made = cdp.Cdp(own_browser.OwnBrowser(mark, self.profiles), lambda event: None, lambda snap: titles.add(snap['nodes'][0].get('name')), on_connect=lambda: connected.append(True))
        def stop(): made.stop(); made.join()
        self.addCleanup(stop)
        return titles, connected

    def open_pages(self, node):
        node.stdin.write('open\n'); node.stdin.flush()
        self.assertEqual(json.loads(node.stdout.readline()), {'opened': True})

    def wait_for(self, done, limit=20):
        until = time.time() + limit
        while not done() and time.time() < until: time.sleep(0.05)

    def test_each_runtime_hears_its_own_browser_and_no_other(self):
        node = self.launched('run-a', 'run-b')
        (a, a_up), (b, b_up) = self.runtime('run-a'), self.runtime('run-b')
        self.wait_for(lambda: a_up and b_up)
        self.open_pages(node)
        self.wait_for(lambda: a and b)
        time.sleep(0.5)      # a page of the other browser would be told by now
        self.assertEqual((a, b), ({'page of run-a'}, {'page of run-b'}))

    def test_a_runtime_whose_browser_is_not_there_hears_nothing_of_another_runs(self):
        node = self.launched('run-b')
        titles, connected = self.runtime('run-a')
        self.open_pages(node)
        time.sleep(2)
        self.assertEqual((titles, connected), (set(), []))


if __name__ == '__main__': unittest.main()
