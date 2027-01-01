"""systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1125_same_failure.py'   (from the repository root)

Run it in a scope of its own, as above: see test_pass_scope.py, whose clean-up and its guard these tests take.

A11-1125: a real `dev_loop.sh` ends a reading whose first pages all fail with one error in the test's own code, and goes on where one page reads or where the pages crash. The corpus test is made up; the Playwright, its
Chromium, the sample suite's configuration and the reporter that says how each page ended are the real ones. The scoring is a stand-in, as in test_dev_loop_ends.py.

Needs a user service manager and the middleware's Playwright with its Chromium; skipped without, and failed there where PASS_SCOPE_REQUIRED=1 is set."""
import json, os, shutil, unittest

import quiet_monitoring  # noqa: F401
from test_a11_1057_two_copies import MIDDLEWARE, SUITE, why_not
from test_dev_loop import path_without_atomaut
from test_dev_loop_ends import A, B, READS, Loop
from test_pass_scope import lines, read, write

PAGES = 8
SHARDS, WORKERS = 3, 3
# as a reading on the agents host is: no lease of the run that tests (its memory would lower the copies), and no CI, under which Playwright says an error's words only as a run ends
NO_LEASE = {'ATOMAUT_BUDGET_MEMORY': '', 'CI': ''}
SHARDED, BATCHED = {**NO_LEASE, 'SHARDS': str(SHARDS)}, {**NO_LEASE, 'SHARDS': '1', 'WORKERS': str(WORKERS)}
ENDED = 'the reading is ended'
# what a made-up page does. The first throws inside the page, from a line of the test, as A11-1123's walk did
THROWS = 'await page.evaluate(() => { (undefined as unknown as { queryAll: () => void }).queryAll(); });'
CRASHES = '''const session = await page.context().newCDPSession(page);
    session.send("Page.crash").catch(() => {});
    await page.waitForEvent("crash");
    await page.evaluate(() => 1);'''
SPEC = '''import {{ appendFileSync, readFileSync }} from "node:fs";
import process from "node:process";
import {{ test }} from "@playwright/test";

const pages = JSON.parse(readFileSync(process.env.CORPUS_PAGES!, "utf8")) as {{ address: string }}[];
for (const [n, {{ address }}] of pages.entries()) {{
  test(`keyboard walk of ${{address}}`, async ({{ page }}) => {{
    appendFileSync({log}, `${{address}}\\n`);
    if (n >= {at_once}) await new Promise((resolve) => setTimeout(resolve, {held_ms}));
    if (new URL(address).port === "{reads}") return;
    {body}
  }});
}}
'''


class BatchPathAsItWas(Loop):
    """What the batch path did while it read in the script's own shell, now that it reads in one of its own: the browsers are stand-ins (test_dev_loop_ends.py)."""
    def test_a_runtime_log_that_cannot_be_copied_does_not_lose_the_batch(self):
        self.npx(self.leave + READS + 'chmod 000 test-results/announcement-emulator/worker-0.log\n')
        done = self.full(**NO_LEASE, SHARDS='1')
        self.assertEqual(done.wait(60), 0, self.output())
        self.assert_nothing_is_left()

    def test_a_recordings_header_that_cannot_be_made_ends_the_reading_with_1(self):
        python = os.path.join(self.bin, 'python3')
        write(python, read(python).replace("meta) echo '{}' ;;", 'meta) exit 1 ;;'), 0o755)
        done = self.full('--record', **NO_LEASE)
        self.assertEqual(done.wait(60), 1, self.output())
        self.assertEqual(self.output().count("the recordings' header could not be made"), 1, 'the second build is not tried')


class CopiesCounted(Loop):
    """How many pages that fail alike it takes: as many as there are copies, and at least 3 (what dev_loop.sh tells the watcher). The browsers are stand-ins."""
    def needed(self, files, **env):
        needs, python = os.path.join(self.home, 'needs'), os.path.join(self.bin, 'python3')
        text = read(python).replace('for n in 0 1; do', f'for n in {" ".join(map(str, range(files)))}; do', 1)
        write(python, text.replace('#!/bin/sh\n', f'#!/bin/sh\ncase "$1 $2" in */same_failure.py\\ watch) echo "$4" >> "{needs}" ;; esac\n', 1), 0o755)
        self.npx(self.leave + READS)
        done = self.full(**NO_LEASE, **env)
        self.assertEqual(done.wait(60), 0, self.output())
        return set(lines(needs))

    def test_two_shards_still_take_three_pages(self): self.assertEqual(self.needed(2, SHARDS='2'), {'3'})

    def test_four_shards_take_four_pages(self): self.assertEqual(self.needed(4, SHARDS='4'), {'4'})

    def test_four_workers_of_the_batch_path_take_four_pages(self): self.assertEqual(self.needed(2, SHARDS='1', WORKERS='4'), {'4'})


class SameFailure(Loop):
    def setUp(self):
        if why := why_not():
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(why)
            self.skipTest(why)
        super().setUp()
        self.begun = os.path.join(self.home, 'begun')
        listed = json.dumps([{'address': f'http://capture-host:{18100 + n}/'} for n in range(PAGES)])
        python = os.path.join(self.bin, 'python3')
        write(python, read(python).replace('*/pass_scope.py\\ *|', '*/same_failure.py\\ *|*/dev_loop.py\\ batches|*/pass_scope.py\\ *|', 1)
              .replace('''pages) printf '%s' '[{"address": "http://capture-host:18100/"}]' ''', f"pages) printf '%s' '{listed}' "), 0o755)
        for build in (A, B):
            project = os.path.join(self.loop, 'projects', build)
            shutil.copytree(SUITE, project, dirs_exist_ok=True, ignore=shutil.ignore_patterns('node_modules', 'test-results', 'playwright-report'))
            os.symlink(os.path.join(MIDDLEWARE, 'node_modules'), os.path.join(project, 'node_modules'))
        # the real Playwright, with this host's home (its Chromium) and its `node`, not the stand-in; then what Foresay's reporter would have left
        self.npx(f'{self.leave}HOME="{os.environ["HOME"]}" PATH="{path_without_atomaut()}" node_modules/.bin/playwright test --config playwright.plain.config.ts --project=corpus &\n'
                 f'echo $! >> "{self.pids}"\nwait $!\n'
                 'mkdir -p test-results/announcement-emulator; echo {} > test-results/announcement-emulator/run.json\n')

    def spec(self, body, at_once=PAGES, held_ms=0, reads=0):
        text = SPEC.format(log=json.dumps(self.begun), at_once=at_once, held_ms=held_ms, reads=reads, body=body)
        for build in (A, B): write(os.path.join(self.loop, 'projects', build, 'tests', 'corpus', 'corpus.spec.ts'), text)
        return text

    def line_of(self, spec, words): return next(n for n, line in enumerate(spec.splitlines(), 1) if words in line)

    def assert_ended(self, env, at_once):
        # the pages after the first of each run are held, so that the look once a second comes before they end
        spec = self.spec(THROWS, at_once=at_once, held_ms=60_000)
        done = self.full(**env)
        self.assertEqual(done.wait(120), 1, self.output())
        said = [line for line in self.output().splitlines() if ENDED in line]
        self.assertEqual(said, ["dev_loop.sh: the reading is ended: its first 3 pages all failed with one error in the test's own code: "
                                f"Error: page.evaluate: TypeError: Cannot read properties of undefined (reading 'queryAll'), at corpus/corpus.spec.ts:{self.line_of(spec, 'queryAll')}"], self.output())
        self.assertLess(len(lines(self.begun)), PAGES, 'pages that never started')
        if env is BATCHED: self.assertNotIn(f'reading in {B}', self.output())      # A11-1194: a queue's reading opens both builds before its first page
        self.assertIn('queryAll', read(os.path.join(self.out + '.unfinished', f'read-{A}.log')))
        self.assertFalse(os.path.exists(self.readings))
        self.assertFalse(os.path.exists(os.path.join(self.out, 'pass.json')))
        self.assert_nothing_is_left()
        self.assert_the_lock_is_free()

    def test_a_reading_in_shards_whose_first_pages_all_throw_ends_and_leaves_nothing_running(self):
        self.assert_ended(SHARDED, at_once=1)

    def test_a_reading_in_batches_whose_first_pages_all_throw_ends_and_leaves_nothing_running(self):
        self.assert_ended(BATCHED, at_once=WORKERS)

    def test_pages_that_all_ended_before_the_watcher_looked_end_the_reading_as_their_runs_end(self):
        python = os.path.join(self.bin, 'python3')
        write(python, read(python).replace('#!/bin/sh\n', '#!/bin/sh\ncase "$1 $2" in */same_failure.py\\ watch) exec sleep 600 ;; esac\n', 1), 0o755)      # a watcher that never looks
        for env in (SHARDED, BATCHED):
            with self.subTest(env):
                self.spec(THROWS)
                before = len(self.output()) if env is BATCHED else 0      # what the run before said stays in the output
                done = self.full(**env)
                self.assertEqual(done.wait(120), 1, self.output())
                said = self.output()[before:]
                # A11-1194: a queue's reading holds the pages of both builds, and with no watcher they have all ended when it is looked at
                self.assertIn(f'its first {PAGES * (2 if env is SHARDED else 1)} pages all failed', said)
                if env is BATCHED: self.assertNotIn(f'reading in {B}', said)

    def assert_read_to_the_end(self, env):
        done = self.full(**env)
        self.assertEqual(done.wait(240), 0, self.output())
        self.assertNotIn(ENDED, self.output())
        logs = ''.join(f'\n--- read-{build}.log\n{read(log)[-4000:]}' for build in (A, B) for log in [os.path.join(self.out, f'read-{build}.log')] if os.path.exists(log))
        self.assertEqual(len(lines(self.begun)), 2 * PAGES, f'every page of both builds; begun: {lines(self.begun)}\n{self.output()}{logs}')      # seen once short by one page in CI: say which
        self.assertFalse(os.path.exists(os.path.join(self.loop, 'finished-pages')), 'the errors are not kept after a reading that ended well')
        self.assert_nothing_is_left()

    def test_where_one_page_reads_the_reading_goes_on_to_its_end(self):
        for env in (SHARDED, BATCHED):
            with self.subTest(env):
                if os.path.exists(self.begun): os.remove(self.begun)
                shutil.rmtree(os.path.join(self.loop, 'readings'), ignore_errors=True)
                # the page that reads is the first to finish: the others are held back
                self.spec(THROWS, at_once=1, held_ms=3000, reads=18100)
                self.assert_read_to_the_end(env)

    def test_a_page_whose_browser_did_not_start_is_read_again(self):
        """The test of such a page never begins, and the run still leaves a report: kept, the reading is one page short (seen once in CI: 15 of 16)."""
        once = os.path.join(self.home, 'no-browser')
        npx = os.path.join(self.bin, 'npx')
        write(npx, read(npx).replace('#!/bin/sh\n', '#!/bin/sh\n'
              f'if grep -q ":18105/" "$CORPUS_PAGES" && mkdir "{once}" 2>/dev/null; then BROKEN_BROWSER=1; export BROKEN_BROWSER; fi\n', 1), 0o755)
        self.spec('')
        for build in (A, B):
            config = os.path.join(self.loop, 'projects', build, 'base.config.ts')
            write(config, read(config) + '\nif (process.env.BROKEN_BROWSER) for (const project of config.projects!) project.use = { ...project.use, launchOptions: { executablePath: "/no/browser" } };\n')
        self.assert_read_to_the_end(SHARDED)
        self.assertTrue(os.path.isdir(once), 'no browser was broken')

    def test_where_every_page_crashes_the_reading_goes_on_to_its_end(self):
        self.spec(CRASHES)
        self.assert_read_to_the_end(SHARDED)


if __name__ == '__main__': unittest.main()
