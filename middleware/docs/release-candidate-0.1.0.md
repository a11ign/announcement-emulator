# Release candidate 0.1.0 (preview) of `@a11ign/foresay`

**Prepared, not published.** Nothing is on npm, there is no tag and no GitHub Release, nothing was announced, and `middleware/package.json` still says `"private": true`.

## The candidate

- Commit [`5fcc684`](https://github.com/a11ign/announcement-emulator/commit/5fcc684f124c30d9e11bc9b6bf2242ed6d71e301), `main` at the merge of [#163](https://github.com/a11ign/announcement-emulator/pull/163). It holds #147 to #166, so everything the first candidate was waiting for is in it. Both dry runs below are of this commit: the local one on the agents host and the CI one, [run 50574229956](https://github.com/a11ign/announcement-emulator/actions/runs/50574229956).
- This file is not in the package's `files`, so it changes nothing that would be packed.

## The figures, and where each was measured

| reading | Foresay's code | pages | where and how | date | published |
|---|---|---|---|---|---|
| exam 3 | the code of that day | 22 of 22 | Linux on saved copies, macOS on the live pages: Linux 94.3% / 94.0%, macOS 88.2% / 87.4% | 2026-12-17 | yes: the README's table and `supported-versions.json`, which each report prints |
| exam 4 | `4ce42a4` (#148's merge) | 22 fresh pages on Linux, 20 on macOS | Linux on saved (frozen) copies: 92.8% / 92.8% (Chromium 160 / 159), met; macOS on the live pages: 79.8% / 82.6%, not met. See `middleware/results/production-exam-4/README.md` | 2026-12-19 | stated beside the table in the README and the lead changeset; not in the version list yet |
| dev closing reading | `72080c1` (`main`, before #160's scorer change) | 60 compared of 64 seen pages (7671 units) | saved copies, on the agents host: 97.5% / 97.7% (Chromium 160 / 159). See `middleware/results/dev-loop/a11-740/pass-3.md` | 2026-12-20 | **never**: a development figure on pages already seen |

None of these was measured on the candidate commit itself. Promoting exam 4 into the version list is separate work.

## Earlier candidate

The first candidate was `6b8273c` (dry run [49672103948](https://github.com/a11ign/announcement-emulator/actions/runs/49672103948), 2026-12-15), the head of #92, which `main` held as merge `b26565f`. This file now describes the candidate above, and nothing below is carried over from that run.

## Dry run (of `5fcc684`)

### On the agents host

On 2026-12-20, in a clean copy of the commit (a detached worktree with its history, because two suites read earlier commits; the pack in a second copy made into its own git repository, as the release would version it). The commands are those of `ci.yml`'s `middleware` and `python` jobs, with each exit status and summary line. Nothing was published.

| command | exit | result |
|---|---|---|
| `pnpm install --frozen-lockfile` (no `node_modules`) | 0 | lockfile respected |
| `pnpm exec dependabot-config --check --root ..` | 0 | the generated config matches |
| `pnpm run build` | 0 | rslib: 7 files, 60.4 kB |
| `pnpm run lint` | 0 | no findings |
| `pnpm run typecheck` | 0 | no findings |
| `pnpm test` | 0 | rstest: 317 passed, 0 failed, in 25 files |
| `python3 -m unittest discover -s emu/gatefixes -t emu/gatefixes -p 'test_*.py'` | 0 | Ran 27 tests, OK |
| `python3 -m unittest discover -s emu/langnames -t emu/langnames -p 'test_*.py'` | 0 | Ran 49 tests, OK |
| `python3 -m unittest discover -s q3 -t q3 -p 'test_fleet_capture.py'` | 0 | Ran 38 tests, OK |
| `python3 -m unittest discover -s q3/gate -t q3/gate -p 'test_*.py'` | 0 | Ran 39 tests, OK |
| `python3 -m unittest discover -s q3/remeasure -t q3/remeasure -p 'test_*.py'` | 0 | Ran 98 tests, OK |
| `python3 -m unittest discover -s q3/replay -t q3/replay -p 'test_*.py'` | 0 | Ran 91 tests, OK |
| `python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'` | 0 | Ran 908 tests, OK |
| `python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'` | 1 | Ran 923 tests, FAILED (failures=1, errors=4) |
| `python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_*.py'` | 0 | Ran 86 tests, OK |
| `pnpm exec changeset version` (scratch git copy) | 0 | versioned 0.1.0 |
| `pnpm run build && npm pack --dry-run --json --ignore-scripts` | 0 | `a11ign-foresay-0.1.0.tgz` |

**`middleware/runtime` fails here (exit 1: 923 tests, 1 failure and 4 errors).** `test_main.RecordedDevtoolsSequences` has no entry in `fixtures/devtools-main-records.json.gz` for four recordings under `fixtures/misses/` (`devtools-focus-invisible-159`, `devtools-focus-invisible-160`, `devtools-focus-state`, `devtools-focus-within-menu`): `test_the_records_are_those_written_before_the_extension_was_removed` raises `KeyError` for each, and `test_every_recording_has_its_records_and_no_record_is_for_a_recording_that_is_gone` finds four recordings more than records. `ci.yml` does not see it, because that class is `skipUnless` the emulator's virtualenv and NVDA's source are present, and the plain runner has neither. This dry run does not fix it; a follow-up ticket has been requested. The same suite failed the same way on the previous head, `a0badc0`.

### release-dry-run.yml

[Run 50574229956](https://github.com/a11ign/announcement-emulator/actions/runs/50574229956) of `release-dry-run.yml` (a manual dispatch on `main`), started 2026-12-20 03:11 UTC. Its `headSha` is `5fcc684f124c30d9e11bc9b6bf2242ed6d71e301`. It concluded `success`, with no job rerun.

| job | result |
|---|---|
| bundle, linux-x64 | passed; built twice, byte-identical (required) |
| bundle, linux-arm64 | passed; built twice, byte-identical (required) |
| bundle, darwin-arm64 | passed; built twice, byte-identical (reported, not required) |
| bundles / files | passed: `SHA256SUMS` and the pins agree |
| rehearse | passed: versioned 0.1.0 and packed it |
| install, linux-x64 | passed; sample suite `14 passed`, agreement measured for Chromium 160.0.8195.19 |
| install, linux-arm64 | passed; sample suite `14 passed`, agreement not measured (no figure for this platform) |
| install, darwin-arm64 | passed; sample suite `14 passed`, agreement measured; the check counted one flag the suite is not built to raise (the delete dialog opens), which it reports and does not fail on |

Each install job installs the packed package and its bundle through a mirror, runs `foresay install` and `doctor`, then the sample suite's `fixtures` project on Playwright 1.66.0, and `check-report.mjs`.

## The files a Release would carry

| file | bytes | bytes unpacked (tar) | sha256 |
|---|---|---|---|
| `announcement-emulator-bundle-darwin-arm64.tar.xz` | 9603504 | 30781440 | `7900a116127cbf97e2e18fe65805d0a93a2f4247b792d244ee71c7b5517723c4` |
| `announcement-emulator-bundle-linux-arm64.tar.xz` | 10321124 | 35584000 | `9b3c7f6c0f598b0b812a180f15004b6db33245ac6692068837c4fd8d8421d58d` |
| `announcement-emulator-bundle-linux-x64.tar.xz` | 12293428 | 44974080 | `0e0bef3a5b6e5a2e0988f21e452fda5a4076b3de1c83e64158ff7ff663851881` |

`SHA256SUMS`:

```
7900a116127cbf97e2e18fe65805d0a93a2f4247b792d244ee71c7b5517723c4  announcement-emulator-bundle-darwin-arm64.tar.xz
9b3c7f6c0f598b0b812a180f15004b6db33245ac6692068837c4fd8d8421d58d  announcement-emulator-bundle-linux-arm64.tar.xz
0e0bef3a5b6e5a2e0988f21e452fda5a4076b3de1c83e64158ff7ff663851881  announcement-emulator-bundle-linux-x64.tar.xz
```

These are the sums of this rehearsal. A real release builds its own bundles from its release commit and pins those.

## The packed package

**CI rehearsal:** `a11ign-foresay-0.1.0.tgz`, 101720 bytes. Each file with its size in bytes:

```
11336 package/LICENSE
718 package/NOTICE
1580 package/package.json
644 package/pins.json
1295381 package/supported-versions.json
125519 package/CHANGELOG.md
15316 package/README.md
15852 package/dist/cli.mjs
3261 package/dist/index.mjs
29202 package/dist/reporter.mjs
1499 package/dist/src_bundle_ts.mjs
1008 package/dist/src_label_ts-src_launch_ts-src_run_ts.mjs
1538 package/dist/src_pins_ts-src_viewport_ts.mjs
8032 package/dist/src_supported_ts.mjs
1548 package/dist/bundle.d.ts
31 package/dist/cli.d.ts
1944 package/dist/config.d.ts
1434 package/dist/doctor.d.ts
5081 package/dist/format.d.ts
162 package/dist/index.d.ts
1891 package/dist/install.d.ts
433 package/dist/label.d.ts
1392 package/dist/launch.d.ts
451 package/dist/pins.d.ts
1754 package/dist/playwright-chromium.d.ts
161 package/dist/ports.d.ts
1379 package/dist/reporter.d.ts
569 package/dist/run.d.ts
1827 package/dist/runtime.d.ts
6126 package/dist/supported.d.ts
853 package/dist/viewport.d.ts
460 package/dist/wrapper.d.ts
```

**Local `npm pack --dry-run`** (on the agents host, after `changeset version` and a build): `a11ign-foresay-0.1.0.tgz`, 91866 bytes, 1443085 bytes unpacked, 32 entries. Each file with its size in bytes:

<!-- npm-pack-dry-run -->
```
30757 CHANGELOG.md
11336 LICENSE
718 NOTICE
15316 README.md
1548 dist/bundle.d.ts
31 dist/cli.d.ts
15852 dist/cli.mjs
1944 dist/config.d.ts
1434 dist/doctor.d.ts
5081 dist/format.d.ts
162 dist/index.d.ts
3261 dist/index.mjs
1891 dist/install.d.ts
433 dist/label.d.ts
1392 dist/launch.d.ts
451 dist/pins.d.ts
1754 dist/playwright-chromium.d.ts
161 dist/ports.d.ts
1379 dist/reporter.d.ts
29202 dist/reporter.mjs
569 dist/run.d.ts
1827 dist/runtime.d.ts
1499 dist/src_bundle_ts.mjs
1008 dist/src_label_ts-src_launch_ts-src_run_ts.mjs
1538 dist/src_pins_ts-src_viewport_ts.mjs
8032 dist/src_supported_ts.mjs
6126 dist/supported.d.ts
853 dist/viewport.d.ts
460 dist/wrapper.d.ts
1647 package.json
42 pins.json
1295381 supported-versions.json
```

The two lists hold the same files. They differ in the sizes of `package.json` (1647 bytes here, 1580 in the CI rehearsal), `pins.json` (42 bytes here, 644 in the CI rehearsal) and `CHANGELOG.md` (30757 and 125519), because only the CI rehearsal runs `after-version.sh` with the built bundles, which writes the bundle pins and the measured agreement into them.

## The notes


The `CHANGELOG.md` entry for 0.1.0 as the dry run packed it, which would be the GitHub Release's notes. The commit ids in front of the entries belong to the rehearsal's scratch repository. The agreement figures in the first entry are a **placeholder** until the final exam round reports.

~~~~markdown
## 0.1.0

### Minor Changes

- 6b66e4e: **Foresay 0.1.0, the first preview.** Foresay (`@a11ign/foresay`) predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.
  
  It attaches to the Playwright tests you already have. Wrap your config once in `withAnnouncements`, change no test, and each test's report gains the speech predicted while it ran: what is read when a page loads, each focus move, the echo of typing, live-region changes, and lists of the page's headings, links, form fields and more. The tests run in your own Playwright Chromium. **The speech is a prediction. It is advisory and never evidence** of what NVDA says, and it does not replace testing with NVDA.
  
  **Install.** `npm i -D @a11ign/foresay@preview`, then `npx foresay install`, which downloads a pinned, checksummed runtime (a download of about 8 to 10 MB, about 27 to 41 MB unpacked). No Docker, and no browser is bundled. The [README](https://github.com/a11ign/announcement-emulator/blob/main/middleware/README.md) has the whole quick start.
  
  **Placeholder until the final exam round reports:** these are the figures of the production exam of 2026-12-17, the ones in the version list, and they are advisory, never evidence. Each is the share of real NVDA announcements that the prediction matched word for word, on pages Foresay had not been tuned on.
  
  | Playwright | Chromium | Linux (x64) | macOS |
  |---|---|---|---|
  | 1.66.0 | 160.0.8195.19 | 94.3% on 22 pages | 88.2% on 22 pages |
  | 1.65.1, 1.65.2 | 159.0.8154.6 | 94.0% on 22 pages | 87.4% on 22 pages |
  
  A later exam, on 2026-12-19 with an earlier build of Foresay than this one, measured less: on Linux 92.8% on 22 fresh pages (Chromium 160 and 159, saved copies of the pages), on macOS 79.8% and 82.6% on 20 pages (the live pages). It is not in the version list yet.
  
  The figures leave some things out, chiefly: the words on which two NVDA readings of the same page disagreed with each other (with those counted, they are 82% to 87%); the lists of a page that NVDA was read with while a control was pressed open (with those counted, 84% to 88%); pages, and parts of a page, that the two sides saw in a different state, such as a consent banner open on one side only; and, where a long page ran out of time, everything after the point reached.
  
  **Supported Playwright versions.** Measured with 1.63.0 (Chromium 153.0.8010.12), 1.64.0 and 1.64.1 (Chromium 156.0.8078.4), 1.65.1 and 1.65.2 (Chromium 159.0.8154.6) and 1.66.0 (Chromium 160.0.8195.19). The figures for 1.63 and 1.64 are older (2026-10-25, 4 to 5 pages, an earlier Foresay) and much lower: use a current Playwright. Another version from 1.40 still runs, and its report says `agreement not measured`.
  
  **Platforms.** Linux x64 and macOS on Apple silicon are measured. Linux arm64 has a runtime and no measured agreement. There is no runtime for Windows or for Intel Macs.
  
  **Known limits.**
  
  - Chromium only. Firefox and WebKit projects run as before, with no prediction.
  - English only.
  - `page.setContent` loses the focus moves and typing that follow it: load the page with `page.goto`.
  - A second browser, a browser you connect to remotely, and `test.use` with `launchOptions` are not observed.
  - A test is faster than a person, so the words can describe the page a moment later.
  - Not every page is read in full, and very large pages can add minutes to a run.
  - Count on several extra GB of memory for a suite with many large pages.
  
  The [README's known limits](https://github.com/a11ign/announcement-emulator/blob/main/middleware/README.md#known-limits) say more. The other entries under 0.1.0 record what changed while this preview was built.
- 6b66e4e: The accessibility tree is read through the browser's DevTools port on every operating system and in whichever browser a launch gives, and the companion extension is removed. A chromium project is launched with `--force-renderer-accessibility` and `--remote-debugging-port` and nothing else: no `--load-extension`, no `--allowlisted-extension-id`, no `--disable-features` override, Playwright's `--disable-extensions` is left on, and a headless launch is no longer given `channel: "chromium"`, so it runs in Playwright's headless shell. There is no automatic pick of a tree source, no fallback from the extension and no option to choose one; `ANNOUNCEMENT_EMULATOR_TREE` and `ANNOUNCEMENT_EMULATOR_EXTENSION_WAIT` are no longer read, and a run that finds the first set prints one line saying it is ignored. A report says `treeSource: "devtools"`, no longer carries `treeSourceWhy`, a fallback record or the words "lower fidelity", and its agreement line is the DevTools figure for the operating system (`devtools-linux`, `devtools-macos`; the `extension-linux` figures are dropped from `supported-versions.json`). The bundle no longer carries the extension.
- 6b66e4e: Foresay takes the window size as an input: the `viewport` option of `withAnnouncements` and `foresay test --viewport <width>x<height>` (`none` leaves Playwright's own). A Chromium project that sets no `viewport` now runs at 1920 x 1009, the window the agreement is measured at instead of Playwright's 1280 x 720, because what NVDA says depends on the window; a viewport you wrote down, a device's included, is never changed, and `viewport: null` keeps Playwright's default.
- 6b66e4e: The package is named `@a11ign/foresay` (it was `@a11ign/announcement-emulator`) and its command is `foresay` (`npx foresay install`, `doctor` and `test`); the messages it prints say `foresay`. It is licensed Apache-2.0, with a `LICENSE` and a `NOTICE` in the tarball, and the tarball holds no file of the runtime. The runtime bundle declares `GPL-3.0-or-later` in its `bundle.json` and ships the GPL text and a `NOTICES` file (the source offer and the notices of NVDA, Chromium's tables, the CLDR names, Python and its packages). The README says what the tool is in one sentence: "Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access." The environment variables, the cache directory and the bundle's file names keep the project's earlier name, `announcement-emulator`.
- 6b66e4e: `install` downloads the runtime bundle from the GitHub Release of the package's version (`<repository>/releases/download/v<version>/`), checks it against the sha256 `pins.json` names, and takes a mirror from `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST` (`<host>/v<version>/<file>`). A release's notes carry its measured agreement and its supported Playwright versions.

### Patch Changes

- 6b66e4e: A tree read after a menu has closed no longer stops the runtime when the stop that has the focus was one of the menu's links: the state change of the focus chain skips a node the new read no longer holds.
- 6b66e4e: A control that a shut drawer or sub-menu clips away is now said to be `off screen` when the Tab key reaches it, as NVDA says it. The runtime had judged this by the viewport alone.
- 6b66e4e: A drain no longer waits for ever for a sweep that never comes. A sweep sent to the sweeper process that gives no result within 300 s (`SWEEP_WAIT`) ends the sweeper, and the sweeps still out are told as `sweep-skipped`, so the run's report is made. A tree that could not be sent to the sweeper at all (its JSON could not be made, say) is told as not made at once, and no longer stays out silently.
- 6b66e4e: Focus inside a shadow tree is now told as the element that has it, not as the tree's host, and a move between two elements of one tree is no longer missed.
- 6b66e4e: A focused link that holds only pictures, such as a logo, is no longer predicted as the first link on the page that has no name. Where the browser has not said which element took the focus and the element has no other name, the runtime now guesses it by its pictures' `alt` words. Dialog and error reports are unchanged.
- 6b66e4e: A focus move that was not told now says how the runtime's question to the browser ended (`node`, `ignored`, `timeout`, `no-element`, `failed`, `closed`) and which element it was. Before, `no-node` covered a move the browser named a DOM node for that no tree held, and a move the browser never answered, and a report could not tell them apart or name the element. The `lost` records, the test's JSON (`byResolution`, `elements`) and its text carry them, and the `no-node` reason no longer claims the element was missing from the tree only.
- 6b66e4e: The sweep of a page that is a modal dialog alone now lists the dialog. A consent notice that is open before the page's first read leaves no tree with the page in it (Chromium leaves everything outside an open modal dialog out of its accessibility tree), and NVDA reads only the dialog: its browse-mode buffer is the dialog's own, rooted at it. The runtime rooted the sweep's buffer at the document, where a dialog is an embedded application with no children, so its sweep listed nothing though its census counted the notice's heading and links.
  
  - A sweep of a tree that is a modal dialog alone is made from the dialog, so its headings, links, form fields and the rest are listed. A page with a dialog beside other content is swept from the document as before.
  - A `load` sweep of such a page is no longer reported as a failure (`nearlyEmpty` no longer has `dialogOnly`). Its test's report says `the page was behind a modal dialog from its first read: like NVDA, only the dialog is listed`, and the JSON row keeps `tree.dialogOnly`.
- 6b66e4e: A test that moves the page's clock (`page.clock`) now gets its lost events, and its speech, in its own report. The listener tells each event with the page's own `Date.now`, and every tree, page fact and test window is on the runtime's clock, so a `lost` record of such a page matched no test: its report had no loss line and `lostEvents: []`, and a clock set into the past could pull the page's speech out of the test too.
  
  - An event whose time is more than ten seconds (`PAGE_CLOCK_TOLERANCE_MS`, one second until A11-761) from when the runtime received it, in either direction, is dated by the receipt and carries `clock: 'runtime'`. Within ten seconds the page's own time is kept as before.
- 6b66e4e: A focus move whose DOM node the browser named, and that no tree of the page holds, is no longer told as the element of the same name that the tree does hold (another element's words). It is lost as `no-node`, which the report now says. A tree with no DOM nodes (the extension's recordings) is still matched by the browser's name.
- 6b66e4e: A `load` sweep of a page whose consent notice (a modal dialog) opens within 10 s of the page's load is of the notice alone, as NVDA reads it; a notice that opens later still leaves the page as the `load`. The sweep's record says `noticeAfterMs` when a notice replaced the page, and the report says how long after the page it opened.
- 6b66e4e: A page that is drawn in more than two bursts after its first quiet, with a widget in the last of them (an assistant button after carousels that turn over), is now swept again for each burst that lists something new, up to three times in all, so that its last widget is in the sweep the prediction lists from.
- 6b66e4e: A page that patches its own clock no longer silences the pages after it, and the runtime no longer exits 1. The listener tells each event's time with the page's own `Date.now` and `JSON.stringify`; a page whose `Date.now` returns a Date (cornell.edu's does) told it as a string, and one such event made every later tree of every page of that Playwright worker fail, ended the runtime with `TypeError`, and lost the sweeps still waiting (no `sweep-skipped` record either).
  
  - An event's time is now a number whatever the page does: a number is kept, a numeric string or an ISO date with its zone is read, and anything else is the time the runtime received it, with `clock: 'runtime'` on the event.
  - The predictor refuses an event whose time is not a number (an `error` record of `page-event`), and a failure in an idle moment, a restart or the final drain is a record and no longer ends the runtime. A drain that fails still answers, and tells each state it did not sweep as `sweep-skipped`.
- 6b66e4e: A very large page no longer holds back the reading of the pages beside it. Each page's accessibility tree was read and converted in the runtime's own process, so that a test that closed its page within about a second of a very large one could lose its events. Each page is now read and converted in a reader process of its own.
  
  - The middleware starts one more process for each page that is open (8 at most for each Playwright worker), and keeps one ready. They take more memory.
  - Where a reader process cannot be had, the page is read in the runtime's process as before. `run.json` counts those reads in `treeReads.inProcess`.
- 6b66e4e: A page that keeps drawing while the test tabs through it (a carousel, a clock, an ad) is now listed from the page as it loaded, before the test's first key, and not from whatever it drew after the test's last one. Two runs of the same test on the same page now list the same headings and form fields.
- 6b66e4e: A button or link whose box has neither width nor height is now said `off screen` as the browser does, and the summaries of `<details name="...">` menus are read as buttons with their position in the group (`1 of 4`), not as unnamed panes.
- 6b66e4e: A focus move of a document that a reload replaced is no longer told on the new document: the page script and the tree each say which document they are of, and a move is told from its own document's trees or lost. The report names the new cause `replaced`.
- 6b66e4e: A route to a new address whose page reads the same as the one before now gets its own sweep, instead of none and no record of why.
- 6b66e4e: A failure of the runtime while a test ran is now in that test's report. The predictor's exception was told to the middleware with no page and no time, so no test's text or JSON attachment said that speech might be missing. It is now dated, and given the page where the failing page event or tree has one, and the report has a "the runtime failed while …" line and a `runtimeErrors` list for the test it happened in.
- 6b66e4e: A Tab stop is now predicted as the browser had the element once it took the focus, in two ways the tree read before the move cannot show. A focusable list item or section that the tree read with no name (Blink names it from its content only while it has the focus) is told with the name that the page's `focusin` carries, as NVDA says it: `level 1, Favourite this event Harbour College Lisbon, list item, focused, read only, 1 of 3`, where it said `level 1, list item, focused, read only, 1 of 3`. A link or button that was off the screen in the tree before the move and still is in the first tree after it, with nothing scrolled between the two (left of the page, in a box fixed beyond the window, or on a page a consent notice has locked), is told `off screen`, as NVDA does; an element the browser scrolled to is still told on the screen.
- 6b66e4e: A description a tooltip attaches as its control takes the focus is now said, as NVDA says it.
- 6b66e4e: The link sweep of a page whose "back to top" link appears only once the page is scrolled (noaa.gov, epa.gov) now lists the links in the order NVDA does: the link is in the tree the sweep reads, as it is for NVDA, whose reading scrolls the page to its end. A page read to its bottom that has such a link is read twice; a page with none is read as before.
- 6b66e4e: A link in a menu that the page shows only while it has the focus (a `:focus-within` dropdown) is now predicted when the test tabs through it. The runtime asks the browser, as the focus arrives, for the part of its tree that holds the element, and tells the move from it where no tree the runtime read holds the link.
- 6b66e4e: The agreement measure sets aside each list that the NVDA reading gave up on at its own limit (a step cap or a time limit, in either direction), as that reading's partial walk of the page. The units are kept under the kind `unfinished-sweep`, in no figure and no miss; the page stays compared, its status says `unfinishedSweeps`, the units are counted for each reading, and the figure is given with and without them. Other stops set nothing aside. It applies to measurements from now on; earlier ones keep their figures.
- 6b66e4e: The runtime no longer warns of an invalid escape `\s` when it loads, and will still load once Python refuses one.
- 6b66e4e: `foresay doctor` says when no figure was measured on the machine it runs on, as a report there does. `foresay test --config=<file>` runs with the middleware attached: the flag written that way replaced the wrapper config, and the run had no predicted speech.
- 6b66e4e: A test whose events could not all be predicted now says so. Before, the middleware could drop the keys, focus moves and live-region changes of a page that was closed before its accessibility tree was read, or a focus move whose element the tree did not hold, and the report was short or empty with no sign of it.
  
  - The text attachment says how many events were not told and why, the JSON attachment has `lostEvents`, `run.json` has `lostEvents` for each worker and in total, and the closing line names the count. A runtime that stops before the end of a run is named in its tests' reports, and the run no longer waits for it for ever.
  - Fewer events are lost: no sweep starts while a page waits for its first tree, the end of the run waits (10 s at most) for what the browser has still to hand over, what was pressed or typed before a page moved to a new address is predicted (the Enter on a link, a search box that writes each key into the address), and one page's events are no longer told to the next page at the same address, which gave one test another's speech.
  
  The new report needs a runtime bundle built from this change.
- 6b66e4e: Every page a test opens now gets its `load` sweep. Before, a runtime (one for each Playwright worker) swept at most 12 page states in all, so in a longer suite the later pages were predicted from the Tab walk alone, which pages depended on the order the tests ran in, and nothing in their report said so.
  
  - The bound is now for each page: its `load` is always swept, and at most 6 of its later states (routes, dialogs) are.
  - A sweep that is not made is told in its test's report, with why: because of that bound, because the sweep failed, or because the sweeper process ended. The test's JSON has `sweepsNotMade`, and the text has a `not made:` line.
  - A sweep that ran out of its time budget, or lost a key, says which of its lists may be incomplete (`cutShort`).
  - A test of a runtime that did not reach the end of the run says its sweeps may be missing too.
  - The closing line of a run counts the sweeps the bound refused with those that failed, as "sweeps not made".
- 6b66e4e: Fewer focus moves are lost, and a lost one says more.
  
  - A focus move on an element that is removed or hidden as it takes the focus (a cookie button, a menu item, a dialog's button) is now predicted, from the last accessibility tree that held it, where a tree had been read by the time the focus moved. Its entry in `predictedSpeech` has `treeAtMs`, and `run.json` counts these as `earlierTreeFocus`. Before, it was lost, or was silently matched to another element of the same tag.
  - A focus move on an element the browser leaves out of its accessibility tree, and no tree read held, is reported as lost with the browser's reasons (`reasons`), and is not guessed at by name.
  - `focusEvents` in `run.json` counts each focus move once. It counted a move again at each tree it waited for.
  - A config with no `use`, and a project with no `use` in such a config, is now given the browser flags. Before, its tests ran with no prediction and nothing said so.
  
  The new behaviour needs a runtime bundle built from this change.
- 6b66e4e: A frame of another site that takes the focus (a signup offer that covers the page, a consent notice, a chat box) is now read: each Tab stop inside it is predicted, and the first is told with the frame's dialog as NVDA's focus ancestry gives it (`Sign Up via Text for Offers, frame, Sign up for texts, dialog`). Before, the page's tree held the `iframe` and nothing under it, so the stops inside the frame had no speech at all. Only the frame that holds the focus is read, once for each tree read of its page; a frame that cannot be read leaves the page's tree as it was.
- 6b66e4e: The report now says when a page opens a dialog of its own while the test runs: `dialog opened at step 3: Join our list`, with the Tab step it was seen at, whether it is modal, and a native `alert`, `confirm` or `prompt` box as a line of its own. The dialog is recorded in the same shape as the NVDA readings it is compared with.
- 6b66e4e: Foresay's own diagnostics changed, for its maintainers: a recorded run replays as it ran, the same on every replay, and the focus diagnostics record more of each focus move and page. Nothing a test's report says changes.
- 6b66e4e: A test on a very large page costs the tests after it less. Before, one thread read every page's accessibility tree, the structure sweeps ran in the same process, and a large reply from the browser took quadratic time to receive, so a short test could close its page before its first tree was read, and all its events were lost. A test that closes its page within about a second of a very large page can still lose them, and its report says so (`lostEvents`).
  
  - Each page is now read by a thread of its own, so a slow read of one page is not queued behind by another.
  - A reply from the browser is received in time that grows with its size: 80 MB took 33 s, during which nothing else of the runtime ran, and takes 0.24 s.
  - The wait for a page's first tree (6 s at most) is counted for each page from the start of its own read, not from the oldest one, so a very large page does not end the wait for the page after it.
  - Sweeps are made in a second process of the runtime's own, with its own copy of NVDA, so they take more memory for each Playwright worker. A run with sweeps off starts no such process.
  - `run.json` has a new count for each worker, `failedSweeps`: sweeps that were not made because the sweep process ended or a sweep raised. An `error` record with `where: "sweeper"` says why, and the closing line names the count.
- 6b66e4e: A page that draws something more than 1.5 s after it last changed is swept again, once, and says so. Before, its `load` was swept when it went quiet and never looked at again, so a feedback form or a consent panel that arrived after that was in no list, though NVDA, which reads the page some time after it loads, has it. The report's sweep row and text carry `late`. The first sweep's record stays as it was told.
- 6b66e4e: A release also carries a `linux-arm64` runtime bundle, built twice and compared and pinned by checksum like the x64 one, so `npx foresay install` on an arm64 Linux machine finds a bundle to download.
- 6b66e4e: A report on Linux arm64 says `agreement not measured for Chromium <build>`. It showed the Linux figure, which was measured on x64.
- 6b66e4e: The lists of a page (headings, links, form fields and the rest), and their counts, no longer hold what the page marks `aria-hidden="true"`. Chromium puts such a part back into its accessibility tree once the focus has been among it, and keeps it there, so a list read after a test had Tabbed through held content that NVDA, listing the page it has just loaded, does not have: a table cell could be named by a header that held two hidden menus. What the focus is on is told as before.
- 6b66e4e: The `load` sweep of a page no longer comes back empty when a consent notice opens after the page has loaded. Chromium leaves everything outside an open modal dialog out of its accessibility tree, so the runtime, which swept a page from the last tree it had read, swept the notice alone: one heading and one link in the census, nothing in the lists, and every list unit of the page a miss.
  
  - A page's `load` is now swept from its last tree that is not a modal dialog alone, where an earlier tree of it is.
  - A `load` sweep that still finds next to nothing (at most one item in all its lists) on a page whose tree had more than 50 nodes is swept again once, over the fullest tree the page had. If it still finds next to nothing, its test's report says so under the sweep (`almost nothing found on a page whose tree had <n> nodes`), and the JSON row has `nearlyEmpty`.
  - Each sweep's row in the JSON report says which tree it was made from, the fullest and the last of its state, how many trees the state had and what ended it (`tree`, `fullest`, `last`, `trees`, `endedBy`, `retried`).
- 6b66e4e: A page with a dialog open as it loads, such as a cookie banner, now has its `load` sweep in the report. It was dropped when the dialog's sweep had already walked the same tree, so the report listed the page's headings, links, landmarks, form fields, graphics and lists under `dialog` only. Both sweeps are now listed. The tree is walked once for the two when nothing about it changed in between, and a second time when it did.
- 6b66e4e: A run on Playwright 1.65.1, 1.65.2 or 1.66.0 (Chromium 159.0.8154.6 and 160.0.8195.19) now prints its build's measured agreement, and the rate of each announcement shape, where its report said `agreement not measured`. Each figure is measured on pages Foresay had not been tuned on, and leaves out the words on which two NVDA readings of the same page disagreed and the lists of a page read while a control was pressed open. This release's figures are under Measured agreement below. The figures for Chromium 156 and 153 are unchanged.
- 6b66e4e: The package description, which npm shows in search results, is written for a user.
- 6b66e4e: The runtime reads a page's accessibility tree again from what changed and not whole after each key (the nodes that can have changed are read again and the list of nodes is brought up to date), and the reporter's `verify` option, which checked the companion extension's cache, also makes the runtime read the page from scratch after each incremental read and record where the two differ. The emulator no longer looks for each node's reverse relations in every other node, so the buffer of a page of 3,700 nodes is built in 0.09 s, not 4.6 s.
- 6b66e4e: The README and the usage guide are rewritten for a developer who is new to the tool: a quick start, supported platforms and Playwright versions, the measured agreement, known limits and troubleshooting. What concerns building and releasing the package moved to `docs/maintainers.md`.
- 6b66e4e: Each release is published to npm by trusted publishing under the dist-tag `preview`, and its runtime bundles and `SHA256SUMS` are attached to the GitHub Release. The bundles are built twice and compared before a release.
- 6b66e4e: The report is written for a user: its label and the JSON note are plain, and the agreement line says what it compares, "two NVDA readings of the same pages agree on".
- 6b66e4e: Two differences from what NVDA's log holds are gone. The zero-width mark U+FEFF counts as white space in predicted speech, as it does in NVDA's speech, so text such as "of Coltsville" no longer keeps the mark. And a `required` searchbox, select or radio button is now said to be required: the browser's DevTools tree leaves that off for them.
- 6b66e4e: The lists of a page (headings, links, form fields and the rest) are now collected after the page is read from the top, from the place where that reading ends, as the NVDA captures Foresay is measured against collect them. On most pages that is the bottom. On a page where NVDA hears the same lines again part of the way down, the reading ends there, and the lists come in another order than the one Foresay gave. Making the lists takes longer, since the page is read first: 1 to 6 seconds more on the real pages timed. It happens beside your test run, in a process of its own.
- 6b66e4e: Three differences from NVDA on a Tab stop are fixed:
  
  - A link to the page it is on is said `same page` on every page of a run. After a worker's first page, NVDA+Tab's words could lose it, because an earlier page was still asked for the link's address.
  - A combo box (`<select>`) is no longer said with a position (`1 of 4`). The options of its list keep theirs.
  - A field named by its placeholder says the placeholder once, not twice.
  
  These changes need a runtime bundle built from this change.
- 6b66e4e: A focus move the runtime was told of and did not tell as a stop is now a `lost` record, with the cause `silent` (NVDA said nothing when the focus moved to it) or `same-node` (the element already had the focus), so that a predicted Tab walk that is shorter than the test's can be read from the report. The report's text says them in its own words. Nothing about which moves are told as speech changes.
- 6b66e4e: The DevTools tree source now predicts what NVDA with Edge says of the first image a page does not name: "To get missing image descriptions, open the context menu., Unlabelled graphic". The browser gives an `<img>` with no `alt`, `aria-label` or `title` that name only when a screen reader is running, so the tree alone did not have it. It is in the list of graphics, and its place there also decides the order of the lists that are collected after it.
- 6b66e4e: The lists of headings, form fields, graphics and links are now collected as the NVDA captures Foresay is measured against collect them: the caret goes to the end of the page, the list is walked backwards to the top, and the element the caret was on is picked up with one step more, where the list used to be walked back from wherever the page's reading ended and then forward over the whole page. The lists come in the order of the captures (back to front), and a link in a footer is said as NVDA says it walking back from the end, without the footer's own words. Against the captures of the 60 development pages the lists of links agree page by page (the class of links with no counterpart fell from 554 units to 1 of 7671).
- 6b66e4e: Typing and focus moves after `page.setContent` are predicted: the page listener puts its listeners back when `document.open` erases them, and the rewritten document gets a new `doc`.
- 6b66e4e: Where a control's `:focus` style changes a character CSS draws in it, such as an icon font's arrow, the one shown while it has the focus is now said, as NVDA says it.

### Measured agreement

The speech this package reports is a prediction. It is advisory and never evidence of what a screen reader says.

Agreement is the share of the fleet's real NVDA announcements that the predicted speech matches, measured for each Chromium build that a supported Playwright version ships. NVDA release: release-2026.1.1, the source the prediction is built on. A unit is one announcement compared. What is not listed here is not measured.

#### Supported Playwright versions

- Playwright 1.66.0: Chromium 160.0.8195.19
- Playwright 1.65.1, 1.65.2: Chromium 159.0.8154.6
- Playwright 1.64.0, 1.64.1: Chromium 156.0.8078.4
- Playwright 1.63.0: Chromium 153.0.8010.12

#### Agreement by build and tree source

| Chromium | Playwright | Tree source | Agreement | Units | Measured | Pages | Fleet against itself | Fleet's Edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 160.0.8195.19 | 1.66.0 | devtools-linux | 94.3% | 3214 | 2026-12-17 | 22, held out | 96.7% | not recorded |
| 160.0.8195.19 | 1.66.0 | devtools-macos | 88.2% | 3214 | 2026-12-17 | 22, held out | 96.7% | not recorded |
| 159.0.8154.6 | 1.65.1, 1.65.2 | devtools-linux | 94.0% | 3214 | 2026-12-17 | 22, held out | 96.7% | not recorded |
| 159.0.8154.6 | 1.65.1, 1.65.2 | devtools-macos | 87.4% | 3214 | 2026-12-17 | 22, held out | 96.7% | not recorded |
| 156.0.8078.4 | 1.64.0, 1.64.1 | devtools-linux | 49.5% | 1046 | 2026-10-25 | 5, held out | 99.9% | 156.0.4314.42 |
| 156.0.8078.4 | 1.64.0, 1.64.1 | devtools-macos | 72.2% | 1046 | 2026-10-25 | 5, held out | 99.9% | 156.0.4314.42 |
| 153.0.8010.12 | 1.63.0 | devtools-linux | 48.7% | 1046 | 2026-10-25 | 5, held out | 99.9% | 156.0.4314.42 |
| 153.0.8010.12 | 1.63.0 | devtools-macos | 44.6% | 945 | 2026-10-25 | 4, held out | 99.9% | 156.0.4314.42 |

##### Chromium 160.0.8195.19, devtools-linux, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 92.8% | 762 |  |
| NAME + ROLE | 97.4% | 650 |  |
| NAME + ROLE + LEVEL | 94.1% | 135 |  |
| ROLE + COUNT + NAME + ROLE | 95.2% | 124 |  |
| NAME + ROLE + ROLE + LEVEL | 97.8% | 93 |  |
| NAME + ROLE + ROLE | 98.8% | 85 |  |
| NAME + ROLE + LEVEL + ROLE | 98.7% | 76 |  |
| NAME | 97.3% | 74 |  |
| NAME + ROLE + STATE | 78.8% | 52 | low confidence |
| NAME + NAME + ROLE | 98.0% | 50 |  |
| NAME + ROLE + STATE + STATE + STATE | 83.7% | 43 | low confidence |
| STATE + NAME + ROLE + LEVEL + ROLE | 100.0% | 43 |  |
| NAME + STATE + ROLE | 97.4% | 39 |  |
| NAME + NAME + ROLE + STATE + STATE | 93.5% | 31 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 96.6% | 29 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 92.6% | 27 |  |
| NAME + ROLE + STATE + STATE + NAME | 100.0% | 25 |  |
| NAME + ROLE + NAME + ROLE | 100.0% | 24 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 24 |  |
| STATE + NAME + NAME + ROLE | 100.0% | 23 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 22 |  |
| NAME + ROLE + NAME | 90.9% | 22 |  |
| ROLE + NAME + ROLE | 100.0% | 19 |  |
| ROLE + STATE + STATE | 94.7% | 19 |  |
| NAME + NAME + NAME + ROLE | 100.0% | 18 |  |
| ROLE + NAME + ROLE + LEVEL | 88.9% | 18 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE | 83.3% | 18 | low confidence |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 92.9% | 14 |  |
| ROLE + NAME | 85.7% | 14 |  |
| STATE + NAME + ROLE | 92.9% | 14 |  |
| NAME + STATE + NAME + ROLE | 100.0% | 13 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 13 |  |
| NAME + ROLE + STATE + STATE + NAME + POSITION | 0.0% | 12 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 11 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 45.5% | 11 | low confidence |
| NAME + ROLE + STATE + ROLE | 100.0% | 10 |  |
| ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 10 |  |
| ROLE + STATE + STATE + STATE | 100.0% | 10 |  |
| NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 9 |  |
| NAME + ROLE + STATE + LEVEL | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME | 55.6% | 9 | low confidence |
| NAME + ROLE + STATE + NAME + NAME | 100.0% | 9 |  |
| NAME + STATE + STATE + ROLE | 55.6% | 9 | low confidence |
| STATE + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 9 |  |
| STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 9 |  |
| NAME + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 8 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 87.5% | 8 |  |
| NAME + ROLE + STATE + POSITION | 71.4% | 7 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 7 |  |
| STATE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 7 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 6 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 6 |  |
| ROLE + NAME + ROLE + ROLE | 100.0% | 6 |  |
| STATE + NAME + NAME + NAME + ROLE | 100.0% | 6 |  |
| NAME + ROLE + NAME + ROLE + STATE | 100.0% | 5 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + STATE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + STATE + ROLE | 60.0% | 5 | low confidence |
| ROLE + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME | 100.0% | 5 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 80.0% | 5 |  |
| ROLE + STATE + NAME + ROLE | 100.0% | 5 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 5 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 4 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE | 75.0% | 4 |  |
| NAME + ROLE + STATE + STATE + POSITION | 50.0% | 4 | low confidence |
| ROLE | 100.0% | 4 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + STATE + NAME | 75.0% | 4 |  |
| STATE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 3 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 3 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 3 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + STATE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + STATE | 66.7% | 3 |  |
| ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| STATE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| STATE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 66.7% | 3 | low confidence |
| STATE + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + STATE + ROLE | 0.0% | 2 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 50.0% | 2 | low confidence |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 0.0% | 2 | low confidence |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + NAME | 50.0% | 2 | low confidence |
| ROLE + NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + STATE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + STATE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + STATE + STATE + STATE | 0.0% | 2 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + LEVEL + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + ROLE | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + STATE | 100.0% | 1 |  |
| STATE + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |

##### Chromium 160.0.8195.19, devtools-macos, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 85.3% | 762 | low confidence |
| NAME + ROLE | 95.8% | 650 |  |
| NAME + ROLE + LEVEL | 87.4% | 135 |  |
| ROLE + COUNT + NAME + ROLE | 93.5% | 124 |  |
| NAME + ROLE + ROLE + LEVEL | 82.8% | 93 |  |
| NAME + ROLE + ROLE | 88.2% | 85 |  |
| NAME + ROLE + LEVEL + ROLE | 98.7% | 76 |  |
| NAME | 95.9% | 74 |  |
| NAME + ROLE + STATE | 75.0% | 52 | low confidence |
| NAME + NAME + ROLE | 88.0% | 50 |  |
| NAME + ROLE + STATE + STATE + STATE | 83.7% | 43 |  |
| STATE + NAME + ROLE + LEVEL + ROLE | 58.1% | 43 | low confidence |
| NAME + STATE + ROLE | 94.9% | 39 |  |
| NAME + NAME + ROLE + STATE + STATE | 90.3% | 31 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 93.1% | 29 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 77.8% | 27 |  |
| NAME + ROLE + STATE + STATE + NAME | 96.0% | 25 |  |
| NAME + ROLE + NAME + ROLE | 87.5% | 24 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 87.5% | 24 |  |
| STATE + NAME + NAME + ROLE | 100.0% | 23 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 86.4% | 22 |  |
| NAME + ROLE + NAME | 90.9% | 22 |  |
| ROLE + NAME + ROLE | 84.2% | 19 |  |
| ROLE + STATE + STATE | 94.7% | 19 |  |
| NAME + NAME + NAME + ROLE | 94.4% | 18 |  |
| ROLE + NAME + ROLE + LEVEL | 88.9% | 18 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE | 83.3% | 18 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 92.9% | 14 |  |
| ROLE + NAME | 85.7% | 14 |  |
| STATE + NAME + ROLE | 64.3% | 14 | low confidence |
| NAME + STATE + NAME + ROLE | 100.0% | 13 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 13 |  |
| NAME + ROLE + STATE + STATE + NAME + POSITION | 0.0% | 12 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 11 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 45.5% | 11 | low confidence |
| NAME + ROLE + STATE + ROLE | 90.0% | 10 |  |
| ROLE + COUNT + NAME + ROLE + ROLE | 90.0% | 10 |  |
| ROLE + STATE + STATE + STATE | 70.0% | 10 |  |
| NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 9 |  |
| NAME + ROLE + STATE + LEVEL | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME | 55.6% | 9 | low confidence |
| NAME + ROLE + STATE + NAME + NAME | 88.9% | 9 |  |
| NAME + STATE + STATE + ROLE | 55.6% | 9 | low confidence |
| STATE + NAME + NAME + ROLE + LEVEL + ROLE | 55.6% | 9 | low confidence |
| STATE + ROLE + COUNT + NAME + ROLE | 66.7% | 9 | low confidence |
| NAME + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 8 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 75.0% | 8 |  |
| NAME + ROLE + STATE + POSITION | 71.4% | 7 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 7 |  |
| STATE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 7 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 6 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 6 |  |
| ROLE + NAME + ROLE + ROLE | 33.3% | 6 | low confidence |
| STATE + NAME + NAME + NAME + ROLE | 100.0% | 6 |  |
| NAME + ROLE + NAME + ROLE + STATE | 80.0% | 5 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + STATE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + STATE + ROLE | 60.0% | 5 |  |
| ROLE + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME | 100.0% | 5 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 80.0% | 5 |  |
| ROLE + STATE + NAME + ROLE | 100.0% | 5 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 40.0% | 5 | low confidence |
| NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 75.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 4 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE | 75.0% | 4 |  |
| NAME + ROLE + STATE + STATE + POSITION | 50.0% | 4 | low confidence |
| ROLE | 100.0% | 4 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 25.0% | 4 | low confidence |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + STATE + NAME | 100.0% | 4 |  |
| STATE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 3 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 3 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 3 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + STATE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + STATE | 66.7% | 3 |  |
| ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| STATE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| STATE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 66.7% | 3 |  |
| STATE + ROLE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + STATE + ROLE | 0.0% | 2 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 50.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 50.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 50.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 0.0% | 2 | low confidence |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + NAME | 50.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + STATE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 50.0% | 2 |  |
| ROLE + ROLE + NAME + STATE + ROLE | 50.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + STATE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + STATE + STATE + STATE | 50.0% | 2 |  |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 50.0% | 2 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE | 0.0% | 2 | low confidence |
| NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + LEVEL + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 0.0% | 1 |  |
| NAME + ROLE + NAME + STATE + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + ROLE + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + ROLE | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 0.0% | 1 |  |
| ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 0.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + ROLE + STATE | 100.0% | 1 |  |
| STATE + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |

##### Chromium 159.0.8154.6, devtools-linux, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 93.4% | 762 |  |
| NAME + ROLE | 97.4% | 650 |  |
| NAME + ROLE + LEVEL | 91.9% | 135 |  |
| ROLE + COUNT + NAME + ROLE | 95.2% | 124 |  |
| NAME + ROLE + ROLE + LEVEL | 97.8% | 93 |  |
| NAME + ROLE + ROLE | 98.8% | 85 |  |
| NAME + ROLE + LEVEL + ROLE | 98.7% | 76 |  |
| NAME | 97.3% | 74 |  |
| NAME + ROLE + STATE | 78.8% | 52 | low confidence |
| NAME + NAME + ROLE | 98.0% | 50 |  |
| NAME + ROLE + STATE + STATE + STATE | 86.0% | 43 | low confidence |
| STATE + NAME + ROLE + LEVEL + ROLE | 100.0% | 43 |  |
| NAME + STATE + ROLE | 97.4% | 39 |  |
| NAME + NAME + ROLE + STATE + STATE | 93.5% | 31 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 96.6% | 29 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 92.6% | 27 |  |
| NAME + ROLE + STATE + STATE + NAME | 96.0% | 25 |  |
| NAME + ROLE + NAME + ROLE | 91.7% | 24 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 87.5% | 24 |  |
| STATE + NAME + NAME + ROLE | 100.0% | 23 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 90.9% | 22 |  |
| NAME + ROLE + NAME | 90.9% | 22 |  |
| ROLE + NAME + ROLE | 100.0% | 19 |  |
| ROLE + STATE + STATE | 94.7% | 19 |  |
| NAME + NAME + NAME + ROLE | 100.0% | 18 |  |
| ROLE + NAME + ROLE + LEVEL | 88.9% | 18 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE | 83.3% | 18 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 92.9% | 14 |  |
| ROLE + NAME | 85.7% | 14 |  |
| STATE + NAME + ROLE | 85.7% | 14 |  |
| NAME + STATE + NAME + ROLE | 100.0% | 13 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 13 |  |
| NAME + ROLE + STATE + STATE + NAME + POSITION | 0.0% | 12 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 11 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 45.5% | 11 | low confidence |
| NAME + ROLE + STATE + ROLE | 100.0% | 10 |  |
| ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 10 |  |
| ROLE + STATE + STATE + STATE | 100.0% | 10 |  |
| NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 9 |  |
| NAME + ROLE + STATE + LEVEL | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME | 66.7% | 9 | low confidence |
| NAME + ROLE + STATE + NAME + NAME | 88.9% | 9 |  |
| NAME + STATE + STATE + ROLE | 55.6% | 9 | low confidence |
| STATE + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 9 |  |
| STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 9 |  |
| NAME + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 8 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 87.5% | 8 |  |
| NAME + ROLE + STATE + POSITION | 71.4% | 7 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 7 |  |
| STATE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 7 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 6 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 6 |  |
| ROLE + NAME + ROLE + ROLE | 100.0% | 6 |  |
| STATE + NAME + NAME + NAME + ROLE | 100.0% | 6 |  |
| NAME + ROLE + NAME + ROLE + STATE | 100.0% | 5 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + STATE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + STATE + ROLE | 60.0% | 5 | low confidence |
| ROLE + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME | 100.0% | 5 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 80.0% | 5 |  |
| ROLE + STATE + NAME + ROLE | 100.0% | 5 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 40.0% | 5 | low confidence |
| NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 4 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE | 75.0% | 4 |  |
| NAME + ROLE + STATE + STATE + POSITION | 50.0% | 4 | low confidence |
| ROLE | 100.0% | 4 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + STATE + NAME | 100.0% | 4 |  |
| STATE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 3 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 3 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 3 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + STATE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + STATE | 66.7% | 3 |  |
| ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| STATE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| STATE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 66.7% | 3 | low confidence |
| STATE + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + STATE + ROLE | 0.0% | 2 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 50.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 50.0% | 2 | low confidence |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 0.0% | 2 | low confidence |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + NAME | 50.0% | 2 | low confidence |
| ROLE + NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + STATE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + STATE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + STATE + STATE + STATE | 0.0% | 2 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + LEVEL + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + ROLE | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + STATE | 100.0% | 1 |  |
| STATE + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |

##### Chromium 159.0.8154.6, devtools-macos, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 83.5% | 762 | low confidence |
| NAME + ROLE | 94.9% | 650 |  |
| NAME + ROLE + LEVEL | 87.4% | 135 |  |
| ROLE + COUNT + NAME + ROLE | 93.5% | 124 |  |
| NAME + ROLE + ROLE + LEVEL | 79.6% | 93 | low confidence |
| NAME + ROLE + ROLE | 89.4% | 85 |  |
| NAME + ROLE + LEVEL + ROLE | 100.0% | 76 |  |
| NAME | 95.9% | 74 |  |
| NAME + ROLE + STATE | 75.0% | 52 | low confidence |
| NAME + NAME + ROLE | 88.0% | 50 |  |
| NAME + ROLE + STATE + STATE + STATE | 83.7% | 43 |  |
| STATE + NAME + ROLE + LEVEL + ROLE | 58.1% | 43 | low confidence |
| NAME + STATE + ROLE | 94.9% | 39 |  |
| NAME + NAME + ROLE + STATE + STATE | 87.1% | 31 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 93.1% | 29 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 74.1% | 27 | low confidence |
| NAME + ROLE + STATE + STATE + NAME | 96.0% | 25 |  |
| NAME + ROLE + NAME + ROLE | 83.3% | 24 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 87.5% | 24 |  |
| STATE + NAME + NAME + ROLE | 100.0% | 23 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 86.4% | 22 |  |
| NAME + ROLE + NAME | 90.9% | 22 |  |
| ROLE + NAME + ROLE | 84.2% | 19 |  |
| ROLE + STATE + STATE | 89.5% | 19 |  |
| NAME + NAME + NAME + ROLE | 100.0% | 18 |  |
| ROLE + NAME + ROLE + LEVEL | 88.9% | 18 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE | 83.3% | 18 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 92.9% | 14 |  |
| ROLE + NAME | 85.7% | 14 |  |
| STATE + NAME + ROLE | 64.3% | 14 | low confidence |
| NAME + STATE + NAME + ROLE | 100.0% | 13 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 13 |  |
| NAME + ROLE + STATE + STATE + NAME + POSITION | 0.0% | 12 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 11 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 45.5% | 11 | low confidence |
| NAME + ROLE + STATE + ROLE | 90.0% | 10 |  |
| ROLE + COUNT + NAME + ROLE + ROLE | 90.0% | 10 |  |
| ROLE + STATE + STATE + STATE | 70.0% | 10 |  |
| NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 9 |  |
| NAME + ROLE + STATE + LEVEL | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME | 55.6% | 9 | low confidence |
| NAME + ROLE + STATE + NAME + NAME | 77.8% | 9 |  |
| NAME + STATE + STATE + ROLE | 55.6% | 9 | low confidence |
| STATE + NAME + NAME + ROLE + LEVEL + ROLE | 55.6% | 9 | low confidence |
| STATE + ROLE + COUNT + NAME + ROLE | 66.7% | 9 |  |
| NAME + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 87.5% | 8 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 87.5% | 8 |  |
| NAME + ROLE + STATE + POSITION | 71.4% | 7 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 7 |  |
| STATE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 7 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 6 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 6 |  |
| ROLE + NAME + ROLE + ROLE | 33.3% | 6 | low confidence |
| STATE + NAME + NAME + NAME + ROLE | 100.0% | 6 |  |
| NAME + ROLE + NAME + ROLE + STATE | 80.0% | 5 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + STATE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + COUNT + NAME + STATE + STATE + ROLE | 60.0% | 5 |  |
| ROLE + NAME + STATE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME | 100.0% | 5 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 80.0% | 5 |  |
| ROLE + STATE + NAME + ROLE | 100.0% | 5 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 40.0% | 5 | low confidence |
| NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 75.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 4 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE | 75.0% | 4 |  |
| NAME + ROLE + STATE + STATE + POSITION | 50.0% | 4 | low confidence |
| ROLE | 100.0% | 4 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 25.0% | 4 | low confidence |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE | 50.0% | 4 | low confidence |
| ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + STATE + NAME | 100.0% | 4 |  |
| STATE + NAME + STATE + ROLE | 100.0% | 4 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 3 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 3 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 3 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + NAME | 66.7% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + STATE + COUNT + NAME + STATE + NAME + ROLE | 100.0% | 3 |  |
| ROLE + STATE | 66.7% | 3 |  |
| ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 3 |  |
| STATE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| STATE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| STATE + ROLE + NAME + ROLE + LEVEL | 66.7% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + STATE + ROLE | 0.0% | 2 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 50.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + LEVEL + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 50.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 0.0% | 2 | low confidence |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE + NAME + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + NAME | 50.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + STATE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 50.0% | 2 |  |
| ROLE + ROLE + NAME + STATE + ROLE | 50.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + ROLE + STATE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + STATE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + STATE + STATE + STATE | 50.0% | 2 |  |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 50.0% | 2 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE | 0.0% | 2 | low confidence |
| NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 0.0% | 1 |  |
| NAME + ROLE + LEVEL + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 0.0% | 1 |  |
| NAME + ROLE + NAME + STATE + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + NAME + NAME + ROLE + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + ROLE + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + COUNT + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + ROLE | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + STATE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + ROLE + ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 0.0% | 1 |  |
| ROLE + STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + STATE + NAME + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + STATE + ROLE + COUNT + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + NAME + ROLE + STATE + STATE + STATE + STATE + NAME + NAME + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + ROLE + STATE | 100.0% | 1 |  |
| STATE + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + COUNT + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + ROLE + COUNT + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |

##### Chromium 156.0.8078.4, devtools-linux, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 61.1% | 270 |  |
| NAME + ROLE | 35.2% | 264 | low confidence |
| NAME + ROLE + STATE | 20.0% | 80 | low confidence |
| NAME + ROLE + LEVEL | 33.3% | 33 |  |
| NAME | 100.0% | 31 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 83.3% | 30 |  |
| NAME + ROLE + STATE + NAME | 69.0% | 29 |  |
| NAME + STATE + ROLE | 23.1% | 26 | low confidence |
| ROLE + COUNT + NAME + ROLE | 72.7% | 22 |  |
| NAME + ROLE + STATE + STATE + STATE | 50.0% | 20 |  |
| ROLE + NAME + ROLE + ROLE | 27.8% | 18 |  |
| NAME + NAME + ROLE | 68.8% | 16 |  |
| NAME + ROLE + NAME | 40.0% | 15 |  |
| NAME + ROLE + ROLE | 46.7% | 15 |  |
| NAME + ROLE + NAME + ROLE | 63.6% | 11 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 44.4% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 87.5% | 8 |  |
| NAME + ROLE + STATE + STATE + NAME | 25.0% | 8 |  |
| ROLE + NAME + ROLE + LEVEL | 80.0% | 5 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 40.0% | 5 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 5 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 0.0% | 4 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 0.0% | 4 | low confidence |
| ROLE + NAME + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 75.0% | 4 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 4 | low confidence |
| NAME + ROLE + NAME + ROLE + ROLE | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE | 33.3% | 3 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 0.0% | 3 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 66.7% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 3 |  |
| ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + NAME + STATE + STATE | 0.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 0.0% | 2 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 0.0% | 2 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 2 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + NAME | 0.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE | 50.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE | 0.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 0.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |

##### Chromium 156.0.8078.4, devtools-macos, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 61.9% | 270 | low confidence |
| NAME + ROLE | 90.5% | 264 |  |
| NAME + ROLE + STATE | 26.3% | 80 | low confidence |
| NAME + ROLE + LEVEL | 97.0% | 33 |  |
| NAME | 100.0% | 31 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 93.3% | 30 |  |
| NAME + ROLE + STATE + NAME | 69.0% | 29 |  |
| NAME + STATE + ROLE | 100.0% | 26 |  |
| ROLE + COUNT + NAME + ROLE | 72.7% | 22 |  |
| NAME + ROLE + STATE + STATE + STATE | 20.0% | 20 | low confidence |
| ROLE + NAME + ROLE + ROLE | 88.9% | 18 |  |
| NAME + NAME + ROLE | 100.0% | 16 |  |
| NAME + ROLE + NAME | 46.7% | 15 | low confidence |
| NAME + ROLE + ROLE | 93.3% | 15 |  |
| NAME + ROLE + NAME + ROLE | 54.5% | 11 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 77.8% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 87.5% | 8 |  |
| NAME + ROLE + STATE + STATE + NAME | 62.5% | 8 |  |
| ROLE + NAME + ROLE + LEVEL | 100.0% | 5 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 80.0% | 5 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 4 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 0.0% | 4 | low confidence |
| ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 75.0% | 4 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 4 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 66.7% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE | 33.3% | 3 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 3 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 0.0% | 3 | low confidence |
| ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 3 | low confidence |
| ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + STATE + STATE | 0.0% | 2 | low confidence |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 0.0% | 2 | low confidence |
| ROLE + COUNT + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 0.0% | 2 | low confidence |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 2 | low confidence |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 0.0% | 2 | low confidence |
| ROLE + ROLE + NAME | 0.0% | 2 | low confidence |
| ROLE + ROLE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE | 0.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 0.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 0.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + STATE | 0.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 0.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME | 0.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + ROLE | 0.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 0.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME | 0.0% | 1 |  |

##### Chromium 153.0.8010.12, devtools-linux, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 61.9% | 270 |  |
| NAME + ROLE | 35.2% | 264 | low confidence |
| NAME + ROLE + STATE | 17.5% | 80 | low confidence |
| NAME + ROLE + LEVEL | 33.3% | 33 |  |
| NAME | 100.0% | 31 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 83.3% | 30 |  |
| NAME + ROLE + STATE + NAME | 69.0% | 29 |  |
| NAME + STATE + ROLE | 23.1% | 26 | low confidence |
| ROLE + COUNT + NAME + ROLE | 72.7% | 22 |  |
| NAME + ROLE + STATE + STATE + STATE | 15.0% | 20 | low confidence |
| ROLE + NAME + ROLE + ROLE | 27.8% | 18 |  |
| NAME + NAME + ROLE | 68.8% | 16 |  |
| NAME + ROLE + NAME | 33.3% | 15 |  |
| NAME + ROLE + ROLE | 46.7% | 15 |  |
| NAME + ROLE + NAME + ROLE | 63.6% | 11 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 44.4% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 87.5% | 8 |  |
| NAME + ROLE + STATE + STATE + NAME | 37.5% | 8 |  |
| ROLE + NAME + ROLE + LEVEL | 80.0% | 5 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 40.0% | 5 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 5 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 0.0% | 4 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 0.0% | 4 |  |
| ROLE + NAME + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 75.0% | 4 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 4 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE | 33.3% | 3 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 0.0% | 3 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 0.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 3 |  |
| ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + NAME + STATE + STATE | 0.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 0.0% | 2 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 0.0% | 2 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 2 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + NAME | 0.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE | 50.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE | 0.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 0.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |

##### Chromium 153.0.8010.12, devtools-macos, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 58.9% | 246 |  |
| NAME + ROLE | 30.2% | 245 | low confidence |
| NAME + ROLE + STATE | 14.7% | 75 | low confidence |
| NAME + ROLE + LEVEL | 31.2% | 32 |  |
| NAME + ROLE + STATE + NAME | 69.0% | 29 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 80.0% | 25 |  |
| NAME + STATE + ROLE | 20.0% | 25 | low confidence |
| NAME | 100.0% | 23 |  |
| ROLE + COUNT + NAME + ROLE | 71.4% | 21 |  |
| NAME + ROLE + STATE + STATE + STATE | 15.8% | 19 | low confidence |
| NAME + NAME + ROLE | 68.8% | 16 |  |
| ROLE + NAME + ROLE + ROLE | 18.8% | 16 | low confidence |
| NAME + ROLE + NAME | 33.3% | 15 |  |
| NAME + ROLE + ROLE | 42.9% | 14 |  |
| NAME + ROLE + NAME + ROLE | 60.0% | 10 |  |
| NAME + ROLE + STATE + NAME + NAME | 75.0% | 8 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 28.6% | 7 |  |
| NAME + ROLE + STATE + STATE + NAME | 57.1% | 7 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 0.0% | 4 |  |
| ROLE + NAME + ROLE + LEVEL | 75.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 25.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 4 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 75.0% | 4 |  |
| STATE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 4 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 0.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE | 33.3% | 3 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 0.0% | 3 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 3 |  |
| ROLE + NAME | 100.0% | 3 |  |
| ROLE + NAME + ROLE | 66.7% | 3 |  |
| NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + NAME + STATE + STATE | 0.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 0.0% | 2 |  |
| ROLE + COUNT + NAME + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE | 0.0% | 2 |  |
| ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 2 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME | 50.0% | 2 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE | 0.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + COUNT + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 0.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 0.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + POSITION | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 0.0% | 1 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + ROLE + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 0.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + ROLE + NAME + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE | 0.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + STATE + NAME | 0.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |

Windows: not measured. No reading of the DevTools tree on Windows has been taken.
~~~~

## Before a publish: the chairman's steps

All of these are the chairman's alone. Do them in this order.

- [ ] **Chairman:** replace the placeholder agreement in `.changeset/0-1-0-release-candidate.md` with the final exam round's figures. The older changesets were rewritten for an outside reader in A11-716; the notes above are the rehearsal from before that.
- [ ] **Chairman:** create `@a11ign/foresay` on npm by publishing a placeholder version by hand, from a scratch directory (`@a11ign/toolchain` began as `0.0.0-reserved.0`). npm takes a trusted publisher only for a [package that already exists](https://docs.npmjs.com/cli/v11/commands/npm-trust). Then run `npm view @a11ign/foresay dist-tags`: npm's documentation does not say whether a first publish with `--tag` also sets `latest`, and the NV Access step below turns on `latest`.
- [ ] **Chairman:** create the `npm-publish` GitHub environment of this repository, limited to `main`, and the npm trusted-publisher entry for `@a11ign/foresay`: repository `a11ign/announcement-emulator`, workflow `release.yml`, environment `npm-publish`. npm says a new entry must publish [within 2 days](https://docs.npmjs.com/trusted-publishers).
- [ ] **Chairman, last:** drop `"private": true` from `middleware/package.json`. This is the one switch: the push of that change to `main` publishes, under the dist-tag `preview`.

Not needed for this preview, needed later:

- [ ] **Chairman:** ask NV Access before the first release published as `latest`. Preview releases (dist-tag `preview`) need no message.
- [ ] **Chairman:** have counsel read section 3 of [`docs/release-decisions.md`](https://github.com/a11ign/announcement-emulator/blob/main/docs/release-decisions.md) before the first non-preview release.
