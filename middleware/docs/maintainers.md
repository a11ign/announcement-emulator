# Foresay: for the people who build and release it

The user pages are [`../README.md`](../README.md) (the npm page) and [`usage.md`](usage.md). This page holds what a user does not need: how the middleware works, the lean bundle, the agreement rounds, the developer-only settings, releases and the
licence decisions. Until A11-629 all of it was in the README.

## What it is

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

Playwright middleware. It latches onto the tests you already have and attaches, to each test in Playwright's report, **predicted NVDA speech**: what the announcement emulator
predicts NVDA would say while the test ran. No test is written twice.

**Predicted NVDA speech is advisory. It is not a reading of NVDA, and it is never evidence** (a11ign ADR 0047, Decision 2). It is the emulator's answer from Chromium's accessibility
tree and NVDA's own Python; the write-up (`../../docs/playwright-middleware-spike.md`) has the rate at which it agreed with a real NVDA on the same actions, and what it leaves out.

## Setup

```sh
npm i -D @playwright/test @a11ign/foresay@preview @a11ign/foresay-playwright@preview   # the preview: no release is on npm yet (the package stays private until a person chooses to publish), and every release is published under the `preview` tag, so a bare name has no `latest` to resolve
npx playwright install chromium               # Playwright's own Chromium: the browser your tests, and the middleware, run in. Not `--only-shell`: see below
npx foresay install             # downloads the pinned, checksummed runtime bundle into a cache, as `npx playwright install` does for browsers
```

Until the first release nothing is on npm: see [Try a build before the first release](#try-a-build-before-the-first-release) below (`middleware/release/install-check.sh` installs a packed build the same way).

`install` downloads the bundle from **the GitHub Release of the version you installed** (`<repository>/releases/download/v<version>/`, the `repository` of this package's `package.json`), refuses it unless its sha256 is the one this
package's `pins.json` names (nothing is unpacked, and the download is deleted), and unpacks it into the cache. A team that cannot reach github.com mirrors the Release: see `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST` below.

Then **one line** in `playwright.config.ts`:

```ts
import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "@a11ign/foresay-playwright";

export default defineConfig(withAnnouncements({ /* your config, as it was */ }));
```

or **no line at all**: `npx foresay test [playwright test arguments]` writes a config beside yours that imports it and wraps it, runs `playwright test` with it, and removes it.

Nothing else changes: not a test, not a fixture, not another part of the config.

## The browser is Playwright's

The middleware downloads no browser and bundles none: it runs in **the Chromium your Playwright version installs** (`npx playwright install chromium`, the revision your `@playwright/test`'s
`playwright-core/browsers.json` names). The runtime bundle holds no browser and no browser library; `bundle/check_no_browser.py` fails the build on one. A chromium project is launched with
`--force-renderer-accessibility`, `--remote-debugging-port=0`, `--foresay-browser=<mark>` and `--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty` (A11-1053), and nothing else: no extension is loaded, no `channel` is named and no default argument of Playwright's is switched off. Firefox and WebKit projects are left alone.

**The runtime reads its own worker's browser and no other** (A11-945, `runtime/own_browser.py`). The browser chooses its port and writes it into `DevToolsActivePort` in the profile folder Playwright made
(`<os.tmpdir()>/playwright_*dev_profile-*`, a name that is Playwright's own: if an upgrade changes it, every test is flagged and `runtime/test_a11_945_two_runs.py` turns red). The runtime opens the WebSocket at that
exact address and asks `SystemInfo.getInfo`; only a command line with its worker's mark is read. A port chosen ahead could be taken by another run's browser before it was bound, and was: the second browser took the
same number on `[::1]`.

**The tree is read through the browser's DevTools port** (`Accessibility.getFullAXTree` and `DOMSnapshot`, A11-229), on Linux, macOS and Windows alike, and in whichever browser a launch gives: the headless shell
that Playwright 1.49 and later runs for a headless launch with no `channel`, the full Chromium, a branded Chrome or Edge, a browser at an `executablePath` you chose. The contexts a suite opens itself (`browser.newContext()`)
are read like any other page. A team's own `ANNOUNCEMENT_EMULATOR_TREE` setting from before there was one source is ignored, with one line that says so.

**What your config needs.** Only the one line (or none). Two things about the browser matter:

- **Install a Chromium.** `npx playwright install chromium` installs the full browser and the headless shell (`--only-shell` installs only the shell, which is enough). On Linux CI use `npx playwright install --with-deps chromium`,
  Playwright's own route to the browser's system libraries.
- **A `channel` or an `executablePath` you chose is yours.** The middleware does not change it.
- The team's Playwright is looked for from the working directory, then from where this package is installed.

`npx foresay-playwright doctor` prints your Playwright version, the Chromium build its `browsers.json` names, which of the full browser and the headless shell are installed, whether that build is on
the supported list below, and where the tree comes from.

## Supported Playwright versions

Predicted speech agrees with a real NVDA at a rate that depends on the browser, so the rate is **measured for each Chromium build** and listed in [`supported-versions.json`](../supported-versions.json), which ships in the package:
each entry is a Chromium build, the Playwright versions that ship it, and the measured agreement for the DevTools tree on each operating system (`devtools-linux`, `devtools-macos`).

A version that is not on the list still runs and still gets predicted speech. Its report says **`agreement not measured for Chromium <build>`**, in the text, the JSON attachment and `run.json`; so does a listed build
with no figure for the operating system the run used. A listed build says `agreement measured for Chromium <build> (Playwright <versions>), devtools: <rate>% of <units> units on <n> held-out pages, <date>; two NVDA readings of the same pages agree on <ceiling>% (<figure>)`,
and each predicted utterance in the report names the rate of its shape (`NAME + ROLE: 86.0% of 57`), with `, low confidence` where the list marks the shape weak.

This is a **preview, improved every release, with no fixed gate**: each release prints the rate it measured, and a round is judged by the figures going up. The figure the list holds is the **held-out** one: measured on pages the emulator was not fitted against,
with the number of pages it could compare, and with the **ceiling**, the fleet's NVDA read twice against itself on the same units (the oracle's own noise: a rate above it cannot be told from that noise). A shape is **low confidence** when
the upper end of the 95% (Wilson) interval of its rate is below the reading's overall rate and some of its misses are the middleware's and not the oracle's (`results/agreement-round-1/rule.md`).

**Which NVDA the figures belong to.** The runtime runs NVDA 2026.3.2 (`NVDA_TAG` in `pins.env`). Every agreement figure on this page and in `supported-versions.json` was measured on NVDA 2026.1.1, against a fleet on 2026.1.1. What the move changed in the predicted speech is in [`results/nvda-2026-3-2/README.md`](../results/nvda-2026-3-2/README.md); the first figures against a fleet on 2026.3.2 come with the next round.

The list starts with the current Playwright release and the one before it: Playwright 1.66.0 (Chromium 160.0.8195.19) and 1.65.1 and 1.65.2 (Chromium 159.0.8154.6; 1.65.2 was run, 1.65.1 ships the same Chromium). Round four ([`results/agreement-round-4/README.md`](../results/agreement-round-4/README.md)) measured them on 2026-12-15
on 34 new held-out pages (20 to 21 could be compared on a listed reading), after the fixes of A11-619 to A11-623, by the method of [`results/agreement-round-4/rule.md`](../results/agreement-round-4/rule.md) (round three's, with the units the fleet's own two captures disagree on left out of the figure and counted apart). The figure is read **without** those units; the write-up gives it both ways. It states plainly that the owner's 90% bar is **not met** on any of the four listed readings and that the 2% class bar is **met** on one of them (macOS, Chromium 159) and not on the other three. The list shows round four's figures; round three's ([`results/agreement-round-3/README.md`](../results/agreement-round-3/README.md), 32 pages), round two's
([`results/agreement-round-2/README.md`](../results/agreement-round-2/README.md), 25 held-out pages, 2026-12-14) stay under `earlier` in the file and in the table below, as does round one ([`results/agreement-round-1/README.md`](../results/agreement-round-1/README.md), 2026-10-25, other pages and another runtime), as the record.

| round | Playwright | Chromium | source | agreement | units | pages | the fleet against itself | date |
|---|---|---|---|---|---|---|---|---|
| 4 | 1.66.0 | 160.0.8195.19 | DevTools, Linux | 89.8% | 3468 | 21 | 82.7% | 2026-12-15 |
| 4 | 1.66.0 | 160.0.8195.19 | DevTools, macOS | 86.6% | 3415 | 20 | 85.8% | 2026-12-15 |
| 4 | 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, Linux | 89.9% | 3468 | 21 | 82.7% | 2026-12-15 |
| 4 | 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, macOS | 88.2% | 3535 | 21 | 86.1% | 2026-12-15 |
| 3 (record) | 1.66.0 | 160.0.8195.19 | DevTools, Linux | 57.5% | 3845 | 14 | 89.3% | 2026-12-15 |
| 3 (record) | 1.66.0 | 160.0.8195.19 | DevTools, macOS | 56.1% | 4043 | 16 | 85.8% | 2026-12-15 |
| 3 (record) | 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, Linux | 56.2% | 4243 | 17 | 89.1% | 2026-12-15 |
| 3 (record) | 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, macOS | 64.3% | 4189 | 17 | 89.1% | 2026-12-15 |
| 2 (record) | 1.66.0 | 160.0.8195.19 | DevTools, Linux | 62.4% | 3992 | 19 | 97.2% | 2026-12-14 |
| 2 (record) | 1.66.0 | 160.0.8195.19 | DevTools, macOS | 62.8% | 3525 | 17 | 97.1% | 2026-12-14 |
| 2 (record) | 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, Linux | 55.9% | 3992 | 19 | 97.2% | 2026-12-14 |
| 2 (record) | 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, macOS | 55.3% | 3525 | 17 | 97.1% | 2026-12-14 |
| 1 (record) | 1.64.1 (1.64.0 not run) | 156.0.8078.4 | DevTools, Linux | 49.5% | 1046 | 5 | 99.9% | 2026-10-25 |
| 1 (record) | 1.64.1 (1.64.0 not run) | 156.0.8078.4 | DevTools, macOS | 72.2% | 1046 | 5 | 99.9% | 2026-10-25 |
| 1 (record) | 1.63.0 | 153.0.8010.12 | DevTools, Linux | 48.7% | 1046 | 5 | 99.9% | 2026-10-25 |
| 1 (record) | 1.63.0 | 153.0.8010.12 | DevTools, macOS | 44.6% | 945 | 4 | 99.9% | 2026-10-25 |

**Read these figures as just under the owner's bar, and not as meeting it.** Round four's four listed readings are 86.6% to 89.9%, against a bar of 90%, on 20 or 21 compared pages each. On the two Linux readings it is 89.8% and 89.9% (7 and 4 units short of 90%); with the units the fleet itself disagrees on counted they read 87.3% and 87.4%, and the fleet against itself is 82.7%. The 2% class bar is met on one reading (macOS, Chromium 159: the largest class is 1.9%) and not on the others: `unexplained, stops` is 2.9% to 3.3% of the Linux units (bu.edu alone is 48 of the 116 on Chromium 160), and `macos: name, stops` is 2.2% of macOS 160's (businessinsider.com). The same build on the same pages moved 3.5 points between two macOS runs (Chromium 160). A third of the Linux page-runs end at the corpus test's 180 s limit, so a compared page can be compared only as far as its prediction reached. Round three's figures (56.1% to 64.3%) were measured before A11-619 to A11-623, on other pages, with another measure, and are not comparable one to one. The write-up lists the causes by count, as tickets to file. To add a Playwright release:

1. **Prove the tables for its Chromium**, from the repository root: `python3 emu/gen_tables.py add <chromium build>`. The roles and states the runtime speaks are copied from Chromium's source (`emu/tables.json`, and `emu/standin.py` for the states), so the command downloads that build's source
   and records the build only when its tables and the four functions the runtime follows are those of the builds already there, and each of its role numbers has the same name in `middleware/runtime/roles.json`. If one differs it writes nothing and prints what differs: a changed table or function needs the runtime to choose by build before that build can be listed, and a role that `roles.json` lacks needs it made again from that build's enum (`middleware/runtime/gen_roles.py`), which leaves the earlier builds proven where Chromium only added at the end. After a change of `NVDA_REV` or of the generator, `python3 emu/gen_tables.py remake <build>` writes the tables again, records that build alone, and each other build is added again.
2. **Measure its Chromium** by the round's rule and add it to the list (`agreement/compare_builds.py --list`, which refuses a build with no entry from step 1); a measured figure it replaces is kept under `earlier`.

A build that is listed here or read by default by `dev_loop.sh`, `frozen_pages.sh` or `production_exam.sh`, and has no entry, fails `bundle/test_build_tables.py`. A bundle's `bundle.json` lists the builds (`chromiumTables`).

Round one's readings are of the DevTools tree before A11-229 filled its missing fields and read it incrementally; the companion extension, which was the Linux source then, has been removed, and its readings stay under `results/` as the record.

## What you get

For each test, two attachments (the HTML, JSON and any other report that is built when the run ends shows them):

- `predicted NVDA speech`: the speech in time order (the page load, each focus move, the echo of typed characters, live-region changes, alerts), each sweep, and the flags;
- `predicted-nvda-speech.json`: the same as data.

When some of a test's events (keys, focus moves, live-region changes, dialog or error reports) could not be told, the report says so: the text attachment says how many and why, the JSON attachment lists them by cause and address under `lostEvents`, and `run.json` counts them for each worker and in total (a runtime that stops before the end of a run does not count them: its tests' reports say that events may be missing).

**Nearly silent tests (A11-807).** The browser's side cannot vouch for itself: when a page's listener is deaf its own counts are zero, and `lostEvents` counts only events that arrived and could not be told. So the reporter (`foresay-playwright/src/silence.ts`) sets two independent counts against each other. The press count comes from the test's Playwright steps (`Press "Tab"` or `keyboard.press(Tab)`, nested steps included, a lower bound). The heard count comes from the runtime: `predictor/page_events.py` `hear` counts the `keydown` and `focusin` events of each page as they enter `on_page_event`, with the time of the page's first event or tree, keeps them outside `self.pages` (so `restart` does not drop them) and returns them from `totals()` as `heard: [{page, t, url, keys, focusMoves, byKey}]`. They are in the drain's answer and in no record, so the golden record lists and replays are as they were. A `heard` entry belongs to the test whose window holds its `t`, by the rule and `LAG_MS` of `assign`. The thresholds (3 presses with none heard, 10 with under half, 10 focus moves with under 20% told or lost) are in `silence.ts`; the warning never fails the test, and a test is not judged without `heard`, without contact with the runtime, or when the runtime failed. `agreement/silent_readings.py` lists the same shape in saved reports, for a page reading and not a test. `results/dev-loop/a11-807/survey.md` has what it found. A page that is otherwise heard can still have one frame that is walked and not heard, which neither lists: `agreement/frame_silence.py --page <port> <readings dir>...` counts that over recorded passes (A11-957).

**A named key that was pressed and not heard (A11-1162).** A test can be heard well and still be short of one press, which neither threshold above sees. Each `heard` entry counts the page's `keydown`s by name too (`byKey`, the names of `lost_events.lost_key`), and `silence.ts` `unheardOf` sets them against the named presses of the test's steps: every press that is short is a `lost` record of cause `unheard`, dated at the test's end, made by the reporter and in no records file (`replay_report.mjs` makes them again from the live report). `heardElsewhere` holds the claim back where a key cannot be laid at one test.

**A page can navigate before its listener is in (A11-807).** `Cdp._install` sends its commands to a page held by `waitForDebuggerOnStart` and lets it go at once. In about 1 load in 1,000 of a heavy development page the page navigated before they had taken effect: `addScriptToEvaluateOnNewDocument` was answered after the new document was made, and the navigation ended the `Runtime.evaluate` of the listener with `Inspected target navigated or closed`, which nothing read. The page was then heard from its frames only. `Cdp._run_listener` reads that answer and runs the listener again, at most `LISTEN_TRIES` times, for pages and for frames of another site (`results/dev-loop/a11-807/cause.md`, `runtime/test_silent_page.py`).

**A listener that goes in late is behind the page's own (A11-1162).** Where the runtime reaches the browser after a document was made (a worker's first test), `_run_listener` puts the listener in a document that has run its scripts. A `window` capture listener added by then is heard first, and what it stops is never heard: the corpus walk's own key guard kept `Control+Home` and the first Tab from it, in 10 of 948 recorded walks. So the walk's `openPage` waits, in an agreement run, for the listener in the document it is about to leave, and any named press that is not heard is said (above). A team's own test cannot be held back this way.

When the runtime fails while a test runs (the predictor raises on a page event, a tree, a sweep's results, or in a quiet moment), the test's text attachment says so in a "the runtime failed while …" line, and its JSON lists it under `runtimeErrors`. A failure that goes on in the same way is told once, so only the test it first happened in shows it. A failure when the run ends is dated at the drain: it is shown in the last test if the drain begins within a second of that test's end, and in none otherwise.

**A very large page holds back no other page.** Each page's tree is read and converted in a process of its own (`runtime/page_reader.py`), with its own connection to the browser, so that converting a very large one (a local page of 6,000 rows, 48,000 nodes) holds back no other page's events or trees. A test that closes its page within about a second of such a page keeps its events: on the heavy sample suite (the large page, and after it a short test on a small page, with the browser held 500 ms and 1,000 ms after each test) the last heavy test lost events in 8 of 9 runs before and in none of 8 after (`results/round-2-causes/a11-613-heavy-matrix.md`). It costs memory: one process for each page that is open (8 at most for each worker, the others read in the runtime as before and counted in `treeReads.inProcess` of `run.json`) and one kept ready, about 0.5 to 0.8 GB for the four the heavy suite uses, and about 2 GB more at the worker's peak. A run takes longer to end where there is more to say: the runtime had the trees the pages after the large one lost, and the sweeps and speech of them (about 300 s more at the end of the heavy suite, whose tests take about 10 s less).

At each new state the test reaches (a document, a route change, a dialog) the emulator's structural sweep runs over a snapshot of the page, with no test code: headings, landmarks, form fields,
graphics, links, lists, frames. It sends no key to your browser.

Three flags, with rules that are written in `runtime/flags.py`, and shown as annotations on the test:

| flag | raised when |
|---|---|
| `focus-without-name` | focus lands on a control that has no accessible name, and what is predicted for it has no name in it |
| `silent-dialog` | a dialog opens and nothing is predicted for it (no focus into it, no live-region or alert speech) within a second |
| `unheard-error` | an error message appears for a field and its words are in none of the speech predicted within a second |

## How it works

Three processes. Playwright's main process holds the reporter, which starts one **runtime** for each worker. The runtime is a separate program in the bundle (Python, NVDA's source, the emulator); this package
starts it and reads its JSON lines and **never imports it** (the runtime is GPL-3.0, ADR 0047 Decision 3). The test's browser reports to the runtime through its DevTools port alone: the accessibility tree (read again from what changed after each change, `runtime/cdp.py`, `runtime/incremental.py`,
`runtime/axtree.py` and the files it is made of) and the page's own focus moves, keys, live-region changes, dialogs and error messages.

A run of the development loop or of an exam has `scrollAsNvda` on (A11-1127), and gives the figure for lists twice from one reading: `lists, scrollAsNvda off`, the lists as a team gets them by default, and `lists, scrollAsNvda on` (`agreement/scrolled_lists.py`). Where the fleet's step plan stopped a walk on its budget, a kind the live walk under that plan finished is taken from it: each walk scrolls the page for the ones after it. The tab stops and the typed field come from the one walk of the test, which follows the call, on the page as the scrolling left it (put back where it stood), as the boxes' Tab walk follows their sweeps. The published figures are read without the option.

## The runtime bundle is lean

`npx foresay install` downloads one archive, checks its sha256 against the pin in the package and unpacks it with the host's `tar -xf` (A11-231). What is in it:

- **Python**: python-build-standalone's `install_only_stripped` build (3.13), its standard library as bytecode, and only the modules the runtime was seen to import; the `encodings` package whole (a page's charset picks a codec at run time);
  the packages NVDA's source needs. No tests, `idlelib`, `tkinter`, `ensurepip`, `turtle`, headers, static libraries or `pip`.
- **NVDA's source**, one tree (`nvda-src/source`): the files the runtime was seen to import or read, `locale/en`, and the pinned CLDR names (`cldr.dic`) put over NVDA's own file in place. No other locale, no docs, images or tests, no second copy.
- **This repository's runtime** (the emulator, the sweep, the runtime process, `emu/tables.json`); it carries no browser extension (A11-229). The Chromium source files `emu/tables.json` was generated from are not shipped:
  nothing reads them at run time.
- No browser, no browser library and no extension (`bundle/check_no_browser.py`, with `bundle/check_no_extension.py`).

**Measured** (CI, `middleware-spike.yml`; MB of 10^6 bytes; the spike is A11-208's bundle, which had Chrome and a full Python, and A11-230's had no browser):

| MB, unpacked | spike (linux-x64) | A11-230 linux-x64 | **lean linux-x64** | A11-230 darwin-arm64 | **lean darwin-arm64** |
|---|---|---|---|---|---|
| Chrome, and the libraries it needs | 411.0 | 0 | 0 | 0 | 0 |
| Python | 278.0 | 272.6 | **37.2** | 76.9 | **23.1** |
| &nbsp;&nbsp;interpreter | | 240.3 | 31.6 | 45.9 | 17.6 |
| &nbsp;&nbsp;standard library | | 17.0 | 4.4 | 14.1 | 4.4 |
| &nbsp;&nbsp;packages | | 15.3 | 1.2 | 17.0 | 1.0 |
| NVDA (the spike's and A11-230's hold it twice) | 149.0 | 146.1 | **2.6** | 146.1 | **2.6** |
| Chromium sources | | 1.2 | 0 | 1.2 | 0 |
| This repository's runtime, the rest (A11-230's also holds the companion extension, 14 KB) | | 0.4 | 0.4 | 0.4 | 0.4 |
| **Total unpacked** | **838.0** | **420.4** | **40.3** | **224.7** | **26.1** |
| **Archive** | 298.0 (gz) | 111.7 (gz) | **10.2** (xz) | 63.2 (gz) | **7.5** (xz) |

The same bundle as gzip, xz and zstd (archive MB; median of three unpacks with the host's `tar -xf`): linux-x64 14.9 (0.28 s), **10.2 (0.65 s)**, 11.3 (0.09 s); darwin-arm64 10.3 (0.26 s), **7.5 (0.57 s)**, 8.3 (0.13 s).
The interpreter is 31.6 MB of the 40.3 on linux: python-build-standalone links OpenSSL, SQLite and the rest into it, and the stripped build still holds its symbol table (`strip --strip-unneeded` on it leaves an interpreter that fails to start with a symbol lookup error). Two builds of each platform's bundle are the same bytes (CI checks both).

**It is traced, not guessed.** `bundle/keep/<platform>.txt` lists every file of `python/` and `nvda-src/` that a run read. `bundle/trace.sh <platform>` makes it: it runs every recorded session under `runtime/fixtures/`
(with sweeps, without, and with `--report-focus`) and the sample suite's offline project live, in the unpruned layout, with `runtime/import_trace.py` on (`ANNOUNCEMENT_EMULATOR_IMPORT_TRACE=<file>`
records the files imported or opened, and the imports that failed, which NVDA's own `try: import … except ImportError` would otherwise hide), and adds what NVDA's Chrome system tests read (`keep/nvda-system-tests.txt`,
made on Linux by `trace.sh --system-tests`). `bundle/lean.py` prunes to it, and `build.sh` refuses to build without it.

**To refresh the three lists: push the change, let `gate` fail, run `middleware/bundle/refresh-keep.sh` and commit.** A pull request that changes what decides the lists (`bundle/keep_inputs.py`: `pins.env`, `bundle/keep/`, the trace tool)
builds and traces all three platforms, macOS included, and `gate` of `ci.yml` waits for the traces. No other pull request runs anything of `middleware-spike.yml`. The script takes the three `keep-<platform>` artifacts of one run (the newest of your commit, or the run id you name), and writes all three lists or none.
A change to the runtime alone that reads something new is met by the nightly run, on `main`: its `trace` jobs go red and upload all three lists. `keep/nvda-system-tests.txt` is not one of the three: `trace.sh --system-tests` makes it, on Linux.

The nightly run says when a list is stale: the `demo` job runs the sample suite in the lean bundle and in the full layout with the trace on and fails on a file or import the lean run wanted and could not find (`compare_bundles.py misses`),
and the `trace` job fails when a run reads a file the committed list lacks.

**Unchanged behaviour.** The `transcripts` job (A11-260: it was `bundle-identical`, and takes the `bundle` job's full layout as an artifact instead of building it again) replays every recorded session under the full layout and under the lean bundle, with sweeps, without and with `--report-focus`, on all three platforms, in the nightly run and on a dispatch, and fails unless the outputs
are the same bytes (the clock, `ms`, is left out, because two runs of one layout differ in it). `demo` also reports, test by test, where the live suite's predicted speech or flags differ between the lean bundle and the full layout (`compare_live.py`; a report and not a failure, because a live run's timing moves a quick test's last event).

**The nightly run** is `release.yml`, at 03:17 UTC (GitHub often starts a scheduled run hours late): it calls `middleware-spike.yml` and `release-dry-run.yml`, which have no schedule of their own, on one commit of `main`.

**A night that fails.** Each job of `middleware-spike.yml`, `release-dry-run.yml` and `release.yml` itself (`release-report` speaks for its `release` job) ends, when it fails on its schedule, by printing the job and the pull requests merged since the last green night (`src/nightly-report.ts`). The board files one ticket for a scheduled workflow that is red on `main` and quotes those lines.

**Compression** is measured on every build (`bundle/sizes.py formats`): gzip, xz and zstd, each archive's size and its median unpack time with the host's `tar -xf`. The bundle ships in the smaller of xz and zstd that unpacks
in 5 s or less on both runners; `bundle-format` fails if `build.sh`'s default is any other. **`install` needs a `tar` that reads xz**: macOS's does, and a GNU tar needs the `xz` program (`xz-utils`), which a minimal container
such as `ubuntu:24.04` lacks (it has no zstd either; `bundle-format` reports what that image's tar does). The same inputs make the same archive (`mktar.py`): the release's `release-bundles.yml` builds each linux bundle twice and compares the bytes.

## Speed and memory

[benchmark/README.md](../benchmark/README.md): the command that compares two revisions, what it measures, and the check a pull request is held to.

## Environment

The user's variables are explained in [`usage.md`](usage.md#environment-variables).

| variable | |
|---|---|
| `ANNOUNCEMENT_EMULATOR_PATH` | where the bundle is cached (default `~/.cache/announcement-emulator`, `~/Library/Caches/announcement-emulator` on macOS) |
| `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST` | a mirror of the Releases, for a team that cannot reach github.com, as `PLAYWRIGHT_DOWNLOAD_HOST` is for browsers. It replaces `https://github.com/<owner>/<repository>/releases/download`: `install` fetches `<host>/v<version>/<file>`, so that one mirror holds every version a team pins. Fill it with `gh release download v<version> --dir <mirror>/v<version>`. The sha256 is checked against `pins.json` whatever the source, so a mirror cannot change what is installed |
| `ANNOUNCEMENT_EMULATOR_BUNDLE` | use this unpacked bundle instead of the cache |
| `ANNOUNCEMENT_EMULATOR_IMPORT_TRACE` | a file the runtime appends the files it read from the bundle to, and the imports that failed (`bundle/trace.sh` and the CI miss check use it; unset, nothing is recorded) |
| `ANNOUNCEMENT_EMULATOR_SWEEPS=0` | no sweeps |
| `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS` | set to anything, the runtime is started with `--report-focus`: each focus move's record also carries what the other focus report would have said (`repeatFocus`, `repeatFocusShape` in the JSON attachment). `bundle/trace.sh` and the `transcripts` job replay with and without it |
| `ANNOUNCEMENT_EMULATOR_RUN` | not for a person to set: the reporter writes it in Playwright's main process, and the config reads it in each worker (the bundle, the report directory and each worker's ports) |
| `AE_PAGE_CLOCK=1` | an agreement run on Linux holds each page's clock (`sample-suite/tests/corpus/clock/page-clock.ts`), so that a page reads the same however busy the computer is. Unset, pages go by the real time. A page of the pages file that has `moments` (`agreement/capture_viewport.py`) is then walked at the box's ages of it (`sample-suite/tests/corpus/moments.ts`). Two fields of `moments` are about NVDA+Tab (A11-1234): `asks`, for each press of `tabs` the age at which the box sent it (`null` for none), at which the walk ends that stop's reading; and `starts`, a digest of what each of the box's first presses landed on (`digestOf` of the name its focus log gives), by which the walk finds which of its own presses is the box's first. No command writes either yet |
| `AE_SWEEP_PLANS` | not for a person to set: `dev_loop.sh` names in it the file of the box's step plan of each page (`agreement/sweep_plans.py`). Made under `AE_PAGE_CLOCK=1`, a plan also has `starts`, and `readListsAsNvda` then begins each kind of list at the page's age at which the box did, and at once where that has passed (`runtime/lists_as_scrolled.py`, A11-1230). It also has `reads`, the page's age at each line of the box's read-through, and the walk's read-through comes to each line at it (A11-1267). The corpus walk then loads a page whose strip it moved once more for that reading, at the first of them (`sample-suite/tests/corpus/corpus.spec.ts`) |
| `ANNOUNCEMENT_EMULATOR_TREE` | ignored: the DevTools port is the only tree source, on every operating system (A11-229). A run that finds it set prints one line saying so, and goes on |

## Try a build before the first release

Nothing is on npm yet, so `npm i -D @a11ign/foresay@preview` finds nothing. The nightly run (`release.yml`) packs the package and builds the bundles whose sums its `pins.json` names; a successful run's artifacts stay for 14 days.

```sh
gh run list -R a11ign/foresay -w release.yml --status success -L 1   # note its ID, date and commit
gh run download <ID> -R a11ign/foresay -n release-dry-run -D dry-run
gh run download <ID> -R a11ign/foresay -n release-files -D release-files
mkdir -p mirror && cp -R release-files/assets "mirror/v$(cat dry-run/version)"
python3 -m http.server 8099 --bind 127.0.0.1 --directory mirror    # leave it running; use another terminal for the rest
```

Then, in your project, follow the README's quick start with two changes: install `dry-run/a11ign-foresay-<version>.tgz` and `dry-run/a11ign-foresay-playwright-<version>.tgz` in place of `@a11ign/foresay@preview` and `@a11ign/foresay-playwright@preview`, and set `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST=http://127.0.0.1:8099` before `npx foresay install`.

**Check the run's commit first.** The nightly builds what was on `main` when it ran. For a change merged since, build the bundle yourself (`bundle/build.sh <platform> <out>`), write its pin into a scratch copy of the package's `pins.json`
(`bundle/write-pins.mjs <version> <out>/pin-<platform>.json`), pack that copy, and serve the archive as `<mirror>/v<version>/<file>`.

## Releases

Each version is a GitHub Release `v<version>` of this repository (`middleware/release/`, `.github/workflows/release-bundles.yml`). It carries:

- the runtime bundle of each platform it supports (`linux-x64`, `linux-arm64`, `darwin-arm64`), `announcement-emulator-bundle-<platform>.tar.xz`, built twice and compared (the linux builds must be the same bytes both times; darwin's is reported, because the macOS linker's UUID is not controlled). `linux-arm64` is built on GitHub's arm runners and its keep list is checked there; no agreement has been measured on it, so its speech is as unmeasured as any platform's that `supported-versions.json` has no figure for;
- `SHA256SUMS`, the sum of every bundle, which is also what the `pins.json` of that version's package names: `middleware/release/after-version.sh` writes it into the release commit from the very files attached to the Release, and fails the release if the two differ;
- notes that carry **the measured agreement of that version** (per Chromium build and operating system, with the units, the date and, where the figure has them, the pages and the rate of each announcement shape) and **the Playwright versions it supports**, as `supported-versions.json` lists them.

**Nothing is published yet.** The name, the licence and the NV Access question are decided (`../../docs/release-decisions.md`), and the package stays `"private": true` in `package.json` until a person chooses to publish a first release.
That field is the one switch between a dry run and a release, and it has two guards behind it: `.github/workflows/release.yml` skips its `release` job while the package is private (the checks of the night still run, nothing is
versioned), and the org's release workflow never publishes a private package. Until then `.github/workflows/release-dry-run.yml` rehearses a release on every pull request that changes one, and in `release.yml`'s nightly run: it builds the bundles,
versions this branch's changesets on a scratch copy, packs the package, installs it with its bundle through the mirror variable on each platform and runs the sample suite's `fixtures` project with it (`sample-suite/check-report.mjs` reads the report), and shows every file with its size and sum. The same rehearsal runs on your
machine with `middleware/release/dry-run.sh <release-files> <out>` (and `install-check.sh`) after `release-bundles.yml`'s legs are gathered by `middleware/release/gather.sh`.

**What a release does, once the field is dropped.** `release.yml` runs once a night and never on a merge, so there is at most one release a day (there is no dispatch, on purpose). It runs the full spike
(`middleware-spike.yml`: every platform, every row) and the rehearsal (`release-dry-run.yml`: the bundles, and the packed package installed on each platform). A red night releases nothing. When both pass and that very commit carries a changeset no tag has consumed, it calls hey-proxie/toolchain's `release-per-merge.yml`: the version is whatever the pending changesets compute, `after-version.sh` writes `pins.json` (the sums of the very
files attached) and the measured agreement into the release commit, the package is published to npm with provenance by **trusted publishing** (OIDC, no stored token) under the dist-tag **`preview`**, never `latest`, and the tag
`v<version>` and its GitHub Release are made with the bundles and `SHA256SUMS` attached. The first `latest` needs NV Access to have been asked first (`../../docs/release-decisions.md`, "NV Access"); moving to it is an edit of `dist-tag` in
`release.yml`. **To release by hand**, re-run the failed jobs of that night's run: it keeps its commit, and no other way starts a publish. The `-preview.N` version suffix that decision defines is not built: the org's release workflow takes plain `MAJOR.MINOR.PATCH` only, so the first versions are plain `0.x.y` under the `preview` tag.

**Before the first publish, a person sets up npm's side.** npm takes a trusted publisher only for a [package that already exists](https://docs.npmjs.com/cli/v11/commands/npm-trust), so the person first publishes a placeholder version by hand. Then they set up the `npm-publish` GitHub environment of this repository (limited to `main`), and a trusted-publisher entry for `@a11ign/foresay` naming repository `a11ign/foresay`,
workflow `release.yml` and environment `npm-publish`. The workflow's file name is part of that entry: renaming `release.yml` breaks the publish.

**Three things to publish, and the workflow publishes one.** The repository holds Foresay (`middleware/`), its Playwright add-on (`foresay-playwright/`) and the facade, the earlier version line of Foresay's name (`foresay-playwright/facade/`,
[the decision](../../docs/foresay-standalone/facade.md)). `release-per-merge.yml` publishes one folder (`lone-package-dir`), so **before the first release** it has to publish more than one, and the facade. Until then the `plan` job of `release.yml`
fails, with a message, where Foresay is not private: a release of it without the other two would leave a project that moved to it with nothing to import `withAnnouncements` from. Whoever teaches the workflow names the folders in `plan`'s `PUBLISHED_FOLDERS`.
No version number is chosen. The rule a release keeps: the facade's version is lower than Foresay's and outside the range the add-on accepts, and its dependency on the add-on is stamped with the add-on's version. The facade needs a dist-tag of its own: published under `preview` after Foresay, it would take the tag that `@a11ign/foresay@preview` resolves.
`middleware/release/pack.sh` packs Foresay and the add-on; `middleware/core-check/two-ways-check.sh <bundle directory> <log>` stamps and packs all three and runs old and new ways of use from them, as `ci.yml`'s `two-ways` job does.

## Licence and credit

**The package is Apache-2.0** (`LICENSE`, with a `NOTICE`; `license` in `package.json`). It holds no file of the runtime: the tarball is `dist`, `pins.json`, `supported-versions.json`, the changelog, the README, `LICENSE` and `NOTICE`, and a test (`src/package-files.test.ts`) fails if a file of the runtime gets into it. The package starts the runtime as a separate program and exchanges JSON lines with it over a pipe; it copies nothing out of the runtime and rewrites nothing in it.

**The runtime is GPL-3.0-or-later.** It is a separate download (`npx foresay install`), never part of the npm package, and it is a combined work with NVDA's code (GPL-2.0-or-later). Its bundle carries the GPL text (`LICENSE`), NVDA's licence file (`nvda-src/copying.txt`), and `NOTICES`: the offer of the corresponding source and the notices of the other components (Chromium's mapping tables, the CLDR names, Python and its packages). `bundle.json` says `"license": "GPL-3.0-or-later"`. Its source is this repository (`../../LICENSE`), at the commit `bundle.json` names.

**Credit.** The runtime runs NVDA's own source, at the pinned `release-2026.3.2`: the credit for it belongs to NV Access and to the people named in NVDA's `contributors.txt`. The NV Access logo and the NVDA logo are both ® registered trade marks of NV Access Limited; neither is used. Foresay is independent of NV Access, is not affiliated with or endorsed by it, and its predicted speech is advisory and never evidence (ADR 0047, Decision 2).

The name, the licence and the NV Access requirement were decided by the chairman on 2026-10-27: see [`../../docs/release-decisions.md`](../../docs/release-decisions.md), "Decisions" (Foresay, `@a11ign/foresay`; the package Apache-2.0 and the runtime GPL-3.0-or-later,
separate; preview releases under the `preview` tag before NV Access is asked). Its section 1 is the wording every user page keeps to, and `src/package-files.test.ts` and `src/user-docs.test.ts` hold it.
