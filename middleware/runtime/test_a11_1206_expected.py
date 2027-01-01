"""A11-1206: a browser somebody else launches. `expectBrowser` gives the arguments, `chromium.launch` of Playwright starts a browser with them, and the session hears it: across many contexts of one browser,
across a browser that takes another's place, and it leaves the browser running when it closes.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing."""
import json, os, pathlib, subprocess, tempfile, unittest

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_replay import DOWNLOADS, HAVE

DRIVE = r"""
import { existsSync } from "node:fs";
const { foresay } = await import(process.cwd() + "/src/core.ts");
const { serve } = await import(process.cwd() + "/test-site/serve.mjs");

let chromium;
try { ({ chromium } = await import("@playwright/test")); } catch {}
const executablePath = process.env.AE_CHROME ?? chromium?.executablePath();
if (!chromium || !executablePath || !existsSync(executablePath)) { console.log(JSON.stringify({ skip: "no Playwright Chromium" })); process.exit(0); }

const within = (promise, what, ms = 60000) => { let timer; return Promise.race([promise, new Promise((_, no) => { timer = setTimeout(() => no(new Error("timed out: " + what)), ms); })]).finally(() => clearTimeout(timer)); };
const until = (holds, what) => within((async () => { while (!holds()) await new Promise((done) => setTimeout(done, 50)); })(), what);

const got = {};
const site = await serve();
const session = await foresay.expectBrowser({ bundle: process.env.AE_TRIAL_BUNDLE });
const all = [];
const iterated = (async () => { for await (const event of session.events({ since: 0 })) all.push(event); })();
const launch = () => chromium.launch({ executablePath, args: session.launchArgs });
const spoken = (from) => all.slice(from).filter((event) => event.kind === "speech").map((event) => event.text).join(" / ");
const hears = (from, words) => until(() => spoken(from).includes(words), "speech of " + words + " in " + spoken(from));

/** One test of a worker: a context of its own, a page, the local site, and the context closed. */
async function oneTest(browser, path, words) {
  const context = await browser.newContext(), from = all.length;
  const page = await context.newPage();
  await page.goto(site.url + path);
  await hears(from, words);
  const listed = session.pages().map(({ url, managed }) => [new URL(url).pathname, managed]);
  await context.close();
  await until(() => session.pages().length === 0, "the closed page to leave the list");
  return listed;
}

let browser = await launch();
await within(session.ready.browser, "the browser to be reached");
got.tests = [];
for (const [path, words] of [["", "heading, level 1, Hello"], ["second.html", "Second, document"], ["", "heading, level 1, Hello"]]) got.tests.push(await oneTest(browser, path, words));
await within(session.ready.page, "a page");

await browser.close();
const replacedFrom = all.length;
browser = await launch();
await until(() => all.slice(replacedFrom).some((event) => event.status === "browser-ready"), "the next browser to be reached");
got.replaced = await oneTest(browser, "second.html", "Second, document");

const context = await browser.newContext(), page = await context.newPage(), from = all.length;
await page.goto(site.url);
await hears(from, "heading, level 1, Hello");
got.refused = await session.navigate(site.url).then(() => null, (error) => error.code);
got.drain = await session.drain();
await session.close();
await within(iterated, "the iterator to end");
await page.goto(site.url + "second.html");
got.after = await page.title();      // the browser is the caller's, and goes on
await browser.close();
await site.close();

got.builds = all.filter((event) => event.kind === "session").map((event) => event.browserBuild);
got.statuses = all.filter((event) => event.kind === "status").map((event) => event.status).filter((status) => status !== "browser-reached");
got.errors = all.filter((event) => event.kind === "error" || event.kind === "gap").map((event) => event.source);
got.owns = session.owns;
got.version = (await import("node:child_process")).execFileSync(executablePath, ["--version"], { encoding: "utf8" });
console.log(JSON.stringify({ got }));
"""


@unittest.skipUnless(NODE, 'node is not installed')
@unittest.skipUnless(HAVE and BUNDLED, "needs a bundle's full layout with NVDA's source in EMU_DOWNLOADS (middleware/bundle/build.sh --layout-only)")
class ABrowserSomebodyElseLaunches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made = tempfile.TemporaryDirectory(); cls.addClassCleanup(made.cleanup)
        folder = pathlib.Path(made.name)
        (folder / 'tmp').mkdir(); (folder / 'bundle').mkdir()
        env = {**os.environ, 'AE_TRIAL_BUNDLE': str(bundle_over(DOWNLOADS, folder / 'bundle')), 'TMPDIR': str(folder / 'tmp')}
        ran = subprocess.run([NODE, '--input-type=module', '-e', DRIVE], capture_output=True, text=True, timeout=600, cwd=MIDDLEWARE, env=env)
        if ran.returncode: raise RuntimeError(ran.stderr[-4000:])
        said = json.loads(ran.stdout)
        if 'skip' in said: raise unittest.SkipTest(said['skip'])
        cls.got = said['got']

    def test_each_of_many_tests_in_one_browser_is_heard_and_its_page_is_listed_only_while_it_is_open(self):
        self.assertEqual(self.got['tests'], [[['/', False]], [['/second.html', False]], [['/', False]]])

    def test_a_browser_that_takes_anothers_place_is_heard_and_reported_again(self):
        self.assertEqual(self.got['replaced'], [['/second.html', False]])
        self.assertEqual(self.got['statuses'], ['engine-ready', 'browser-ready', 'page-ready', 'browser-ready', 'page-ready', 'closed'])
        self.assertEqual(len(self.got['builds']), 2)
        self.assertTrue(all(build in self.got['version'] for build in self.got['builds']), self.got['builds'])

    def test_nothing_of_the_browser_is_owned_and_it_goes_on_after_the_session(self):
        self.assertEqual(self.got['owns'], {'browser': False, 'profile': False})
        self.assertEqual((self.got['refused'], self.got['after']), ('not-managed', 'Second'))

    def test_the_drain_is_complete_and_nothing_was_lost(self):
        self.assertEqual((self.got['drain']['complete'], self.got['errors']), (True, []))


if __name__ == '__main__': unittest.main()
