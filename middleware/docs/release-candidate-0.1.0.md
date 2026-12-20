# Release candidate 0.1.0 (preview) of `@a11ign/foresay`

**Prepared, not published.** Nothing is on npm, there is no tag and no GitHub Release, nothing was announced, and `middleware/package.json` still says `"private": true`.

## The candidate

- Commit [`6b8273c`](https://github.com/a11ign/announcement-emulator/commit/6b8273cdb584b3db2f52d67ad034162d4d951b85), the head of [#92](https://github.com/a11ign/announcement-emulator/pull/92), which `main` holds as merge `b26565f` with the same files. The notes and the install check came in with [#91](https://github.com/a11ign/announcement-emulator/pull/91).
- This file was added after the dry run. It is not in the package's `files`, so it changes nothing that would be packed.

## The figures, and where each was measured

| reading | Foresay's code | pages | where and how | date | published |
|---|---|---|---|---|---|
| exam 3 | the code of that day | 22 of 22 | Linux on saved copies, macOS on the live pages: Linux 94.3% / 94.0%, macOS 88.2% / 87.4% | 2026-12-17 | yes: the README's table and `supported-versions.json`, which each report prints |
| exam 4 | `4ce42a4` (#148's merge) | 22 fresh pages on Linux, 20 on macOS | Linux on saved (frozen) copies: 92.8% / 92.8% (Chromium 160 / 159), met; macOS on the live pages: 79.8% / 82.6%, not met. See `middleware/results/production-exam-4/README.md` | 2026-12-19 | stated beside the table in the README and the lead changeset; not in the version list yet |
| dev closing reading | `72080c1` (`main`, before #160's scorer change) | 60 compared of 64 seen pages (7671 units) | saved copies, on the agents host: 97.5% / 97.7% (Chromium 160 / 159). See `middleware/results/dev-loop/a11-740/pass-3.md` | 2026-12-20 | **never**: a development figure on pages already seen |

None of these was measured on the candidate commit itself. Promoting exam 4 into the version list is separate work.

## Earlier candidate

The first candidate was `6b8273c` (dry run [49672103948](https://github.com/a11ign/announcement-emulator/actions/runs/49672103948), 2026-12-15). The sections below ("The candidate", "Dry run", "The files", "The packed package", "The notes") are still that run's: they are **pending a new dry run** on a `main` that holds #147 to #161, whose result replaces them.

## Dry run (of `6b8273c`, pending a new run)

[Run 49672103948](https://github.com/a11ign/announcement-emulator/actions/runs/49672103948) of `release-dry-run.yml`, on 2026-12-15.

| job | result |
|---|---|
| bundle, linux-x64 | passed; built twice, byte-identical (required) |
| bundle, linux-arm64 | passed; built twice, byte-identical (required) |
| bundle, darwin-arm64 | passed; built twice, byte-identical (reported, not required) |
| bundles / files | passed: `SHA256SUMS` and the pins agree |
| rehearse | passed: versioned 0.1.0 and packed it |
| install, linux-x64 | passed; sample suite `14 passed`, agreement measured for Chromium 160.0.8195.19 |
| install, linux-arm64 | passed; sample suite `14 passed`, agreement not measured (no figure for this platform) |
| install, darwin-arm64 | passed on attempt 2; sample suite `14 passed`, agreement measured for Chromium 160.0.8195.19 |

Each install job installs the packed package and its bundle through a mirror, runs `foresay install` and `doctor`, then the sample suite's `fixtures` project on Playwright 1.66.0, and `check-report.mjs`. On darwin-arm64 the check counted one flag the suite is not built to raise (`silent-dialog` in `the delete dialog opens and closes`), which it reports and does not fail on.

In attempt 1 of this run no hosted runner picked up the `darwin-arm64` install job. Attempt 2 ran that job alone, on the same commit and the artifacts of attempt 1.

An earlier run, [49668774888](https://github.com/a11ign/announcement-emulator/actions/runs/49668774888), is not counted: no hosted runner picked up its `darwin-arm64` bundle job, and the jobs after it were skipped.

## The files a Release would carry

| file | bytes | bytes unpacked (tar) | sha256 |
|---|---|---|---|
| `announcement-emulator-bundle-darwin-arm64.tar.xz` | 8186648 | 27576320 | `26a14c6b79fae2285bec98ca0580360a86362a121e5dd2533113dcf932d08522` |
| `announcement-emulator-bundle-linux-arm64.tar.xz` | 8895560 | 32389120 | `6db7118855b73f07f0787085c0a28ad8be54bef677f030d8b2e5f072f49bcc2e` |
| `announcement-emulator-bundle-linux-x64.tar.xz` | 10871124 | 41768960 | `31a12f33481336dd0abbe35abd2f93d2cbb6f05bb9b0f48d8cc7ed4bd35f2215` |

`SHA256SUMS`:

```
26a14c6b79fae2285bec98ca0580360a86362a121e5dd2533113dcf932d08522  announcement-emulator-bundle-darwin-arm64.tar.xz
6db7118855b73f07f0787085c0a28ad8be54bef677f030d8b2e5f072f49bcc2e  announcement-emulator-bundle-linux-arm64.tar.xz
31a12f33481336dd0abbe35abd2f93d2cbb6f05bb9b0f48d8cc7ed4bd35f2215  announcement-emulator-bundle-linux-x64.tar.xz
```

These are the sums of this rehearsal. A real release builds its own bundles from its release commit and pins those.

## The packed package

`a11ign-foresay-0.1.0.tgz`, 74798 bytes. Each file with its size in bytes:

```
11336 package/LICENSE
718 package/NOTICE
1498 package/package.json
643 package/pins.json
750351 package/supported-versions.json
110024 package/CHANGELOG.md
13279 package/README.md
14965 package/dist/cli.mjs
2334 package/dist/index.mjs
22748 package/dist/reporter.mjs
1499 package/dist/src_bundle_ts.mjs
1008 package/dist/src_label_ts-src_launch_ts-src_run_ts.mjs
606 package/dist/src_pins_ts.mjs
8033 package/dist/src_supported_ts.mjs
1548 package/dist/bundle.d.ts
31 package/dist/cli.d.ts
1212 package/dist/config.d.ts
1434 package/dist/doctor.d.ts
3601 package/dist/format.d.ts
99 package/dist/index.d.ts
1891 package/dist/install.d.ts
433 package/dist/label.d.ts
1392 package/dist/launch.d.ts
451 package/dist/pins.d.ts
1754 package/dist/playwright-chromium.d.ts
161 package/dist/ports.d.ts
1379 package/dist/reporter.d.ts
569 package/dist/run.d.ts
1818 package/dist/runtime.d.ts
5977 package/dist/supported.d.ts
219 package/dist/wrapper.d.ts
```

## The notes

The `CHANGELOG.md` entry for 0.1.0 as the dry run packed it, which would be the GitHub Release's notes. The commit ids in front of the entries belong to the rehearsal's scratch repository. The agreement figures in the first entry are a **placeholder** until the final exam round reports.

~~~~markdown
## 0.1.0

### Minor Changes

- d9f8471: **Foresay 0.1.0, the first preview.** Foresay (`@a11ign/foresay`) predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.
  
  It attaches to the Playwright tests you already have. Wrap your config once in `withAnnouncements`, change no test, and each test's report gains the speech predicted while it ran: what is read when a page loads, each focus move, the echo of typing, live-region changes, and lists of the page's headings, links, form fields and more. The tests run in your own Playwright Chromium. **The speech is a prediction. It is advisory and never evidence** of what NVDA says, and it does not replace testing with NVDA.
  
  **Install.** `npm i -D @a11ign/foresay@preview`, then `npx foresay install`, which downloads a pinned, checksummed runtime (a download of about 8 to 10 MB, about 27 to 41 MB unpacked). No Docker, and no browser is bundled. The [README](https://github.com/a11ign/announcement-emulator/blob/main/middleware/README.md) has the whole quick start.
  
  **Placeholder until the final exam round reports:** these are the figures of the latest held-out round (round four, measured 2026-12-15), and they are advisory, never evidence. Each is the share of real NVDA announcements that the prediction matched word for word, on pages Foresay had not been tuned on.
  
  | Playwright | Chromium | Linux (x64) | macOS |
  |---|---|---|---|
  | 1.66.0 | 160.0.8195.19 | 89.8% of 3468 units on 21 pages | 86.6% of 3415 units on 20 pages |
  | 1.65.1, 1.65.2 | 159.0.8154.6 | 89.9% of 3468 units on 21 pages | 88.2% of 3535 units on 21 pages |
  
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
  
  The [README's known limits](https://github.com/a11ign/announcement-emulator/blob/main/middleware/README.md#known-limits) say more. The other entries under 0.1.0 record what changed while this preview was built; an agreement figure quoted in one of them is superseded by the figures here and under Measured agreement.
- d9f8471: The accessibility tree is read through the browser's DevTools port on every operating system and in whichever browser a launch gives, and the companion extension is removed. A chromium project is launched with `--force-renderer-accessibility` and `--remote-debugging-port` and nothing else: no `--load-extension`, no `--allowlisted-extension-id`, no `--disable-features` override, Playwright's `--disable-extensions` is left on, and a headless launch is no longer given `channel: "chromium"`, so it runs in Playwright's headless shell. There is no automatic pick of a tree source, no fallback from the extension and no option to choose one; `ANNOUNCEMENT_EMULATOR_TREE` and `ANNOUNCEMENT_EMULATOR_EXTENSION_WAIT` are no longer read, and a run that finds the first set prints one line saying it is ignored. A report says `treeSource: "devtools"`, no longer carries `treeSourceWhy`, a fallback record or the words "lower fidelity", and its agreement line is the DevTools figure for the operating system (`devtools-linux`, `devtools-macos`; the `extension-linux` figures are dropped from `supported-versions.json`). The bundle no longer carries the extension.
- d9f8471: The package is named `@a11ign/foresay` (it was `@a11ign/announcement-emulator`) and its command is `foresay` (`npx foresay install`, `doctor` and `test`); the messages it prints say `foresay`. It is licensed Apache-2.0, with a `LICENSE` and a `NOTICE` in the tarball, and a test fails if the tarball holds a file of the runtime. The runtime bundle declares `GPL-3.0-or-later` in its `bundle.json` and ships the GPL text and a `NOTICES` file (the source offer and the notices of NVDA, Chromium's tables, the CLDR names, Python and its packages). The README says what the tool is in one sentence: "Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access." The package stays private, so nothing is published; the environment variables, the cache directory and the bundle's file names keep the repository's name until it is renamed.
- d9f8471: `install` downloads the runtime bundle from the GitHub Release of the package's version (`<repository>/releases/download/v<version>/`), checks it against the sha256 `pins.json` names, and takes a mirror from `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST` (`<host>/v<version>/<file>`). The package is releasable by the org's per-merge release workflow, and a release's notes carry its measured agreement and its supported Playwright versions. The package stays private, so nothing is published.

### Patch Changes

- d9f8471: A focused link that holds only pictures, such as a logo, is no longer predicted as the first link on the page that has no name. Where the browser has not said which element took the focus and the element has no other name, the runtime now guesses it by its pictures' `alt` words. Dialog and error reports are unchanged.
- d9f8471: The sweep of a page that is a modal dialog alone now lists the dialog. A consent notice that is open before the page's first read leaves no tree with the page in it (Chromium leaves everything outside an open modal dialog out of its accessibility tree), and the fleet's NVDA reads only the dialog: its browse-mode buffer is the dialog's own, rooted at it. The runtime rooted the sweep's buffer at the document, where a dialog is an embedded application with no children, so its sweep listed nothing though its census counted the notice's heading and links (ryanair.com on macOS: 0 items in 5 of 5 runs).
  
  - A sweep of a tree that is a modal dialog alone is made from the dialog, so its headings, links, form fields and the rest are listed. A page with a dialog beside other content is swept from the document as before.
  - A `load` sweep of such a page is no longer reported as a failure (`nearlyEmpty` no longer has `dialogOnly`). Its test's report says `the page was behind a modal dialog from its first read: like NVDA, only the dialog is listed`, and the JSON row keeps `tree.dialogOnly`.
- d9f8471: A page that patches its own clock no longer silences the pages after it, and the runtime no longer exits 1. The listener tells each event's time with the page's own `Date.now` and `JSON.stringify`; a page whose `Date.now` returns a Date (cornell.edu's does) told it as a string, and one such event made every later tree of every page of that Playwright worker fail, ended the runtime with `TypeError`, and lost the sweeps still waiting (no `sweep-skipped` record either).
  
  - An event's time is now a number whatever the page does: a number is kept, a numeric string or an ISO date with its zone is read, and anything else is the time the runtime received it, with `clock: 'runtime'` on the event.
  - The predictor refuses an event whose time is not a number (an `error` record of `page-event`), and a failure in an idle moment, a restart or the final drain is a record and no longer ends the runtime. A drain that fails still answers, and tells each state it did not sweep as `sweep-skipped`.
- d9f8471: A very large page no longer holds back the reading of the pages beside it. Each page's accessibility tree was read and converted in the runtime's own process, so that a test that closed its page within about a second of a very large one could lose its events. Each page is now read and converted in a reader process of its own.
  
  - The middleware starts one more process for each page that is open (8 at most for each Playwright worker), and keeps one ready. They take more memory.
  - Where a reader process cannot be had, the page is read in the runtime's process as before. `run.json` counts those reads in `treeReads.inProcess`.
- d9f8471: A replay of a recording is the same on every run. The `error` record the predictor tells for an event whose time is not a number (a recording made on a page that patches its clock) was dated by the wall clock at replay time, so two replays of the same recording differed in its `t`, and the `transcripts` check was red on every middleware pull request. It is now dated by the latest time the pages had given the predictor (a tree's or an accepted event's), as the run itself dated it, which a replay gives back as it was; the wall clock is only the time when nothing has been given yet.
- d9f8471: A Tab stop is now predicted as the browser had the element once it took the focus, in two ways the tree read before the move cannot show. A focusable list item or section that the tree read with no name (Blink names it from its content only while it has the focus) is told with the name that the page's `focusin` carries, as NVDA says it: `level 1, Favourite this event Harbour College Lisbon, list item, focused, read only, 1 of 3`, where it said `level 1, list item, focused, read only, 1 of 3`. A link or button that was off the screen in the tree before the move and still is in the first tree after it, with nothing scrolled between the two (left of the page, in a box fixed beyond the window, or on a page a consent notice has locked), is told `off screen`, as NVDA does; an element the browser scrolled to is still told on the screen.
- d9f8471: The list of measured agreement now carries round three's figures for Playwright 1.66.0 (Chromium 160.0.8195.19) and 1.65.1 and 1.65.2 (Chromium 159.0.8154.6), measured on 32 new held-out pages after the fixes of A11-606 to A11-611: DevTools on Linux 57.5% and 56.2%, on macOS 56.1% and 64.3%, where the fleet agrees with itself on 86% to 89%. 14 to 17 of the 32 pages could be compared, so neither the 90% bar nor the 2% class bar nor the 20-page bar is met (`results/agreement-round-3/README.md`). A run on one of these builds prints round three's figure. Round two's figures are kept in the list under `earlier`, which `supported-versions.json` now allows, and `round.py` moves a replaced figure there instead of dropping it. The figures for Chromium 156 and 153 are unchanged.
- d9f8471: The list of measured agreement now covers Playwright 1.66.0 (Chromium 160.0.8195.19) and 1.65.1 and 1.65.2 (Chromium 159.0.8154.6), from round two: 25 held-out pages, 17 to 19 of them comparable, DevTools on Linux 62.4% and 55.9%, on macOS 62.8% and 55.3%, where the fleet agrees with itself on 97%. A report from a run on one of these builds now prints its figure and the rate of each announcement shape, where it said `agreement not measured`. The same build read on the same pages can differ by several points between two runs, because each worker sweeps at most 12 page states and a page's load sweep can come back empty (`results/agreement-round-2/README.md`). The figures for Chromium 156 and 153 are unchanged.
- d9f8471: `foresay doctor` says when no figure was measured on the machine it runs on, as a report there does. `foresay test --config=<file>` runs with the middleware attached: the flag written that way replaced the wrapper config, and the run had no predicted speech.
- d9f8471: A test whose events could not all be predicted now says so. Before, the middleware could drop the keys, focus moves and live-region changes of a page that was closed before its accessibility tree was read, or a focus move whose element the tree did not hold, and the report was short or empty with no sign of it.
  
  - The text attachment says how many events were not told and why, the JSON attachment has `lostEvents`, `run.json` has `lostEvents` for each worker and in total, and the closing line names the count. A runtime that stops before the end of a run is named in its tests' reports, and the run no longer waits for it for ever.
  - Fewer events are lost: no sweep starts while a page waits for its first tree, the end of the run waits (10 s at most) for what the browser has still to hand over, what was pressed or typed before a page moved to a new address is predicted (the Enter on a link, a search box that writes each key into the address), and one page's events are no longer told to the next page at the same address, which gave one test another's speech.
  
  The new report needs a runtime bundle built from this change.
- d9f8471: Every page a test opens now gets its `load` sweep. Before, a runtime (one for each Playwright worker) swept at most 12 page states in all, so in a longer suite the later pages were predicted from the Tab walk alone, which pages depended on the order the tests ran in, and nothing in their report said so.
  
  - The bound is now for each page: its `load` is always swept, and at most 6 of its later states (routes, dialogs) are.
  - A sweep that is not made is told in its test's report, with why: because of that bound, because the sweep failed, or because the sweeper process ended. The test's JSON has `sweepsNotMade`, and the text has a `not made:` line.
  - A sweep that ran out of its time budget, or lost a key, says which of its lists may be incomplete (`cutShort`).
  - A test of a runtime that did not reach the end of the run says its sweeps may be missing too.
  - The closing line of a run counts the sweeps the bound refused with those that failed, as "sweeps not made".
- d9f8471: Fewer focus moves are lost, and a lost one says more.
  
  - A focus move on an element that is removed or hidden as it takes the focus (a cookie button, a menu item, a dialog's button) is now predicted, from the last accessibility tree that held it, where a tree had been read by the time the focus moved. Its entry in `predictedSpeech` has `treeAtMs`, and `run.json` counts these as `earlierTreeFocus`. Before, it was lost, or was silently matched to another element of the same tag.
  - A focus move on an element the browser leaves out of its accessibility tree, and no tree read held, is reported as lost with the browser's reasons (`reasons`), and is not guessed at by name.
  - `focusEvents` in `run.json` counts each focus move once. It counted a move again at each tree it waited for.
  - A config with no `use`, and a project with no `use` in such a config, is now given the browser flags. Before, its tests ran with no prediction and nothing said so.
  
  The new behaviour needs a runtime bundle built from this change.
- d9f8471: A test on a very large page costs the tests after it less. Before, one thread read every page's accessibility tree, the structure sweeps ran in the same process, and a large reply from the browser took quadratic time to receive, so a short test could close its page before its first tree was read, and all its events were lost. A test that closes its page within about a second of a very large page can still lose them, and its report says so (`lostEvents`).
  
  - Each page is now read by a thread of its own, so a slow read of one page is not queued behind by another.
  - A reply from the browser is received in time that grows with its size: 80 MB took 33 s, during which nothing else of the runtime ran, and takes 0.24 s.
  - The wait for a page's first tree (6 s at most) is counted for each page from the start of its own read, not from the oldest one, so a very large page does not end the wait for the page after it.
  - Sweeps are made in a second process of the runtime's own, with its own copy of NVDA, so they take more memory for each Playwright worker. A run with sweeps off starts no such process.
  - `run.json` has a new count for each worker, `failedSweeps`: sweeps that were not made because the sweep process ended or a sweep raised. An `error` record with `where: "sweeper"` says why, and the closing line names the count.
- d9f8471: A page that draws something more than 1.5 s after it last changed is swept again, once, and says so. Before, its `load` was swept when it went quiet and never looked at again, so a feedback form or a consent panel that arrived after that was in no list, though the fleet's NVDA, which reads the page some time after it loads, has it. The report's sweep row and text carry `late`. The first sweep's record stays as it was told.
- d9f8471: A release also carries a `linux-arm64` runtime bundle, built on GitHub's arm runners from python-build-standalone's aarch64 build (pinned in `pins.env`), checked for a browser, built twice and compared like the x64 one, pinned in `pins.json`, and installed through the mirror variable in the dry run. `npx foresay install` on an arm64 Linux machine now finds a bundle to download.
- d9f8471: A report on Linux arm64 says `agreement not measured for Chromium <build>`. It showed the Linux figure, which was measured on x64.
- d9f8471: The agreement measure sets aside the structure lists (form fields, graphics, links, lists, frames) that the fleet's probe read with a control pressed open, for a capture protocol 24 record, which records no `leftOpen` (A11-620). The page stays compared, `stops`, `field` and `typed` stay in the figure, the units set aside are counted for each reading, and the figure is given with and without them in `agreement.txt`, `rates.json` and `bars`. It applies from round four; rounds one to three keep their figures. The write-up of which side was wrong for the 474 form-field, 394 link and 372 graphics misses of round three is `results/round-3-causes/a11-620-form-fields-links-graphics.md`.
- d9f8471: The `load` sweep of a page no longer comes back empty when a consent notice opens after the page has loaded. Chromium leaves everything outside an open modal dialog out of its accessibility tree, so the runtime, which swept a page from the last tree it had read, swept the notice alone: one heading and one link in the census, nothing in the lists, and every list unit of the page a miss (round two: 634 units on three pages, on macOS).
  
  - A page's `load` is now swept from its last tree that is not a modal dialog alone, where an earlier tree of it is.
  - A `load` sweep that still finds next to nothing (at most one item in all its lists) on a page whose tree had more than 50 nodes is swept again once, over the fullest tree the page had. If it still finds next to nothing, its test's report says so under the sweep (`almost nothing found on a page whose tree had <n> nodes`), and the JSON row has `nearlyEmpty`.
  - Each sweep's row in the JSON report says which tree it was made from, the fullest and the last of its state, how many trees the state had and what ended it (`tree`, `fullest`, `last`, `trees`, `endedBy`, `retried`).
- d9f8471: A page with a dialog open as it loads, such as a cookie banner, now has its `load` sweep in the report. It was dropped when the dialog's sweep had already walked the same tree, so the report listed the page's headings, links, landmarks, form fields, graphics and lists under `dialog` only. Both sweeps are now listed. The tree is walked once for the two when nothing about it changed in between, and a second time when it did.
- d9f8471: The package description, which npm shows in search results, is written for a user.
- d9f8471: The runtime reads a page's accessibility tree again from what changed and not whole after each key (the nodes that can have changed are read again and the list of nodes is brought up to date), and the reporter's `verify` option, which checked the companion extension's cache, also makes the runtime read the page from scratch after each incremental read and record where the two differ. The emulator no longer looks for each node's reverse relations in every other node, so the buffer of a page of 3,700 nodes is built in 0.09 s, not 4.6 s.
- d9f8471: The README and the usage guide are rewritten for a developer who is new to the tool: a quick start, supported platforms and Playwright versions, the measured agreement, known limits and troubleshooting. What concerns building and releasing the package moved to `docs/maintainers.md`.
- d9f8471: A push to `main` releases the package through the org's per-merge release workflow (`.github/workflows/release.yml`): the bundles are built twice and compared, the full spike runs, the sums are pinned in the release commit, and the package is published to npm by trusted publishing under the dist-tag `preview`, with the bundles and `SHA256SUMS` attached to the GitHub Release. While the package is `"private": true` the workflow stops at its first job with a dry-run message and nothing is built or published. The README says what a release does and what the npm side needs. Dependabot also watches the root workspace's `@changesets/cli`.
- d9f8471: The report no longer cites internal records or names the team's test machines: the label and the JSON note are plain, and the agreement line says "two NVDA readings of the same pages agree on" where it named "the fleet".
- d9f8471: The measured agreement the package ships is now round four's, on 34 held-out pages nobody had seen. The report line `agreement measured for Chromium <build> ...` names the new rates, with the units the fleet's own two captures disagree on left out: on the Linux DevTools reading 89.8% (Chromium 160.0.8195.19) and 89.9% (159.0.8154.6) of 3468 units on 21 compared pages; on macOS 86.6% (3415 units, 20 pages) and 88.2% (3535 units, 21 pages). The 90% bar is not met on any of the four, and the 2% class bar on three (`middleware/results/agreement-round-4/bars.txt`). Round three's figures stay under `earlier` in `supported-versions.json`.
- d9f8471: Three differences from NVDA on a Tab stop are fixed:
  
  - A link to the page it is on is said `same page` on every page of a run. After a worker's first page, NVDA+Tab's words could lose it, because an earlier page was still asked for the link's address.
  - A combo box (`<select>`) is no longer said with a position (`1 of 4`). The options of its list keep theirs.
  - A field named by its placeholder says the placeholder once, not twice.
  
  These changes need a runtime bundle built from this change.
- d9f8471: A focus move the runtime was told of and did not tell as a stop is now a `lost` record, with the cause `silent` (NVDA said nothing when the focus moved to it) or `same-node` (the element already had the focus), so that a predicted Tab walk that is shorter than the test's can be read from the report. The report's text says them in its own words. Nothing about which moves are told as speech changes.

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
| 160.0.8195.19 | 1.66.0 | devtools-linux | 89.8% | 3468 | 2026-12-15 | 21, held out | 82.7% | 156.0.4314.42 |
| 160.0.8195.19 | 1.66.0 | devtools-macos | 86.6% | 3415 | 2026-12-15 | 20, held out | 85.8% | 156.0.4314.42 |
| 159.0.8154.6 | 1.65.1, 1.65.2 | devtools-linux | 89.9% | 3468 | 2026-12-15 | 21, held out | 82.7% | 156.0.4314.42 |
| 159.0.8154.6 | 1.65.1, 1.65.2 | devtools-macos | 88.2% | 3535 | 2026-12-15 | 21, held out | 86.1% | 156.0.4314.42 |
| 156.0.8078.4 | 1.64.0, 1.64.1 | devtools-linux | 49.5% | 1046 | 2026-10-25 | 5, held out | 99.9% | 156.0.4314.42 |
| 156.0.8078.4 | 1.64.0, 1.64.1 | devtools-macos | 72.2% | 1046 | 2026-10-25 | 5, held out | 99.9% | 156.0.4314.42 |
| 153.0.8010.12 | 1.63.0 | devtools-linux | 48.7% | 1046 | 2026-10-25 | 5, held out | 99.9% | 156.0.4314.42 |
| 153.0.8010.12 | 1.63.0 | devtools-macos | 44.6% | 945 | 2026-10-25 | 4, held out | 99.9% | 156.0.4314.42 |

##### Chromium 160.0.8195.19, devtools-linux, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 93.0% | 745 |  |
| NAME + ROLE | 89.0% | 553 |  |
| NAME + ROLE + STATE + STATE + STATE | 56.9% | 167 | low confidence |
| NAME + ROLE + LEVEL | 96.4% | 137 |  |
| NAME + ROLE + ROLE + LEVEL | 100.0% | 130 |  |
| NAME + ROLE + LEVEL + ROLE | 94.4% | 107 |  |
| NAME + ROLE + STATE + STATE + NAME | 91.9% | 99 |  |
| NAME + ROLE + STATE | 87.6% | 97 |  |
| ROLE + COUNT + NAME + ROLE | 94.5% | 73 |  |
| NAME | 97.0% | 67 |  |
| STATE + ROLE + NAME + NAME + NAME + ROLE | 95.5% | 66 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 90.9% | 55 |  |
| NAME + ROLE + NAME | 93.2% | 44 |  |
| NAME + ROLE + ROLE | 100.0% | 44 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 42 |  |
| NAME + ROLE + ROLE + NAME | 100.0% | 42 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 41 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + NAME | 100.0% | 30 |  |
| NAME + STATE + ROLE | 89.7% | 29 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 28 | low confidence |
| NAME + ROLE + STATE + ROLE | 100.0% | 27 |  |
| ROLE + NAME + ROLE | 81.5% | 27 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 81.5% | 27 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 26 |  |
| NAME + NAME + ROLE | 100.0% | 25 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 24 |  |
| ROLE + NAME | 70.8% | 24 | low confidence |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 22 |  |
| NAME + ROLE + NAME + ROLE | 90.5% | 21 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 20 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 94.7% | 19 |  |
| NAME + ROLE + LEVEL + ROLE + NAME | 100.0% | 17 |  |
| NAME + ROLE + STATE + NAME | 82.4% | 17 |  |
| ROLE + NAME + ROLE + LEVEL | 75.0% | 16 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME | 100.0% | 15 |  |
| NAME + NAME + ROLE + ROLE + NAME | 100.0% | 13 |  |
| NAME + NAME + ROLE + STATE + STATE | 76.9% | 13 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 84.6% | 13 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 12 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 0.0% | 10 | low confidence |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 10 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 90.0% | 10 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 10 |  |
| NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 88.9% | 9 |  |
| NAME + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 8 |  |
| ROLE + STATE + STATE | 0.0% | 8 | low confidence |
| STATE + NAME + ROLE | 87.5% | 8 |  |
| STATE + NAME + ROLE + LEVEL | 100.0% | 8 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 42.9% | 7 | low confidence |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 7 |  |
| ROLE + NAME + ROLE + NAME | 85.7% | 7 |  |
| NAME + NAME + NAME + ROLE | 100.0% | 6 |  |
| NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 6 |  |
| NAME + NAME + ROLE + NAME | 100.0% | 6 |  |
| NAME + ROLE + STATE + STATE + POSITION + LEVEL | 0.0% | 6 | low confidence |
| NAME + STATE + ROLE + ROLE + LEVEL | 83.3% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 6 |  |
| ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 6 |  |
| ROLE + ROLE + NAME | 66.7% | 6 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 6 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 5 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 5 |  |
| NAME + NAME + ROLE + STATE + STATE + STATE | 80.0% | 5 |  |
| ROLE + NAME + ROLE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME + ROLE | 80.0% | 5 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 50.0% | 4 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 100.0% | 4 |  |
| ROLE | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| ROLE + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + STATE | 100.0% | 4 |  |
| ROLE + ROLE + STATE + ROLE + NAME + ROLE | 100.0% | 4 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 4 | low confidence |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + NAME + ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 3 |  |
| ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + STATE + ROLE + NAME | 66.7% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 100.0% | 2 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + ROLE | 50.0% | 2 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 0.0% | 2 | low confidence |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 2 | low confidence |
| ROLE + ROLE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + NAME + ROLE | 50.0% | 2 |  |
| ROLE + STATE + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + STATE + STATE + NAME | 0.0% | 2 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + STATE + ROLE + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + STATE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + POSITION | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + POSITION | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE + NAME | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + COUNT + STATE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + STATE + NAME | 100.0% | 1 |  |
| ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + STATE + STATE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |

##### Chromium 160.0.8195.19, devtools-macos, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 93.0% | 739 |  |
| NAME + ROLE | 87.8% | 524 |  |
| NAME + ROLE + STATE + STATE + STATE | 20.0% | 165 | low confidence |
| NAME + ROLE + LEVEL | 96.3% | 162 |  |
| NAME + ROLE + ROLE + LEVEL | 100.0% | 126 |  |
| NAME + ROLE + STATE + STATE + NAME | 93.9% | 98 |  |
| NAME + ROLE + STATE | 91.8% | 97 |  |
| NAME + ROLE + LEVEL + ROLE | 87.8% | 90 |  |
| ROLE + COUNT + NAME + ROLE | 97.2% | 71 |  |
| STATE + ROLE + NAME + NAME + NAME + ROLE | 95.5% | 66 |  |
| NAME | 96.8% | 62 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 90.9% | 55 |  |
| NAME + ROLE + ROLE | 100.0% | 45 |  |
| NAME + ROLE + NAME | 95.5% | 44 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 42 |  |
| NAME + ROLE + ROLE + NAME | 90.5% | 42 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 78.4% | 37 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + NAME | 86.7% | 30 |  |
| NAME + STATE + ROLE | 78.6% | 28 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 28 | low confidence |
| NAME + NAME + ROLE | 88.9% | 27 |  |
| NAME + ROLE + STATE + ROLE | 100.0% | 27 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 81.5% | 27 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 26 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 24 |  |
| ROLE + NAME + ROLE | 75.0% | 24 |  |
| NAME + ROLE + NAME + ROLE | 87.0% | 23 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 22 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 20 |  |
| ROLE + NAME | 94.7% | 19 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 94.7% | 19 |  |
| NAME + ROLE + LEVEL + ROLE + NAME | 100.0% | 17 |  |
| ROLE + NAME + ROLE + LEVEL | 70.6% | 17 |  |
| NAME + ROLE + STATE + NAME | 80.0% | 15 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 33.3% | 15 | low confidence |
| NAME + NAME + ROLE + ROLE + NAME | 92.3% | 13 |  |
| NAME + NAME + ROLE + STATE + STATE | 100.0% | 13 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 12 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 91.7% | 12 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 11 |  |
| ROLE + COUNT + NAME + ROLE + NAME | 90.0% | 10 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 90.0% | 10 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 10 |  |
| NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 77.8% | 9 |  |
| STATE + NAME + ROLE + LEVEL | 100.0% | 9 |  |
| NAME + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + ROLE + NAME | 75.0% | 8 |  |
| NAME + NAME + NAME + ROLE | 85.7% | 7 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 0.0% | 7 | low confidence |
| ROLE + NAME + ROLE + NAME | 71.4% | 7 |  |
| STATE + NAME + ROLE | 100.0% | 7 |  |
| NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 6 |  |
| NAME + NAME + ROLE + NAME | 100.0% | 6 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 0.0% | 6 | low confidence |
| NAME + ROLE + STATE + STATE + POSITION + LEVEL | 0.0% | 6 | low confidence |
| ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 6 |  |
| ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 6 |  |
| ROLE + ROLE + NAME + ROLE | 66.7% | 6 |  |
| ROLE + STATE + STATE | 50.0% | 6 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 6 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 5 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 5 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 5 |  |
| NAME + NAME + ROLE + STATE + STATE + STATE | 0.0% | 5 | low confidence |
| ROLE + NAME + ROLE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME | 80.0% | 5 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + NAME + ROLE + STATE | 75.0% | 4 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 50.0% | 4 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 100.0% | 4 |  |
| NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + ROLE + NAME | 75.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + STATE | 100.0% | 4 |  |
| ROLE + STATE + STATE + NAME | 0.0% | 4 | low confidence |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 4 | low confidence |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + NAME + ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 3 |  |
| ROLE | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 3 |  |
| ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 3 |  |
| ROLE + NAME + STATE + ROLE + NAME | 66.7% | 3 |  |
| ROLE + ROLE + COUNT + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 0.0% | 2 | low confidence |
| NAME + NAME + ROLE + LEVEL + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 100.0% | 2 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 50.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + ROLE | 50.0% | 2 |  |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 50.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 2 | low confidence |
| ROLE + ROLE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + STATE + ROLE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + STATE | 50.0% | 2 |  |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 50.0% | 2 |  |
| STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE | 0.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + STATE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + POSITION | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + POSITION | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE + NAME | 0.0% | 1 | low confidence |
| NAME + STATE + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + STATE + STATE + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + COUNT + STATE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + STATE + NAME | 0.0% | 1 |  |
| ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + STATE + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + STATE + STATE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |

##### Chromium 159.0.8154.6, devtools-linux, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 92.6% | 745 |  |
| NAME + ROLE | 89.0% | 553 |  |
| NAME + ROLE + STATE + STATE + STATE | 58.1% | 167 | low confidence |
| NAME + ROLE + LEVEL | 96.4% | 137 |  |
| NAME + ROLE + ROLE + LEVEL | 100.0% | 130 |  |
| NAME + ROLE + LEVEL + ROLE | 94.4% | 107 |  |
| NAME + ROLE + STATE + STATE + NAME | 91.9% | 99 |  |
| NAME + ROLE + STATE | 88.7% | 97 |  |
| ROLE + COUNT + NAME + ROLE | 94.5% | 73 |  |
| NAME | 97.0% | 67 |  |
| STATE + ROLE + NAME + NAME + NAME + ROLE | 95.5% | 66 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 90.9% | 55 |  |
| NAME + ROLE + NAME | 93.2% | 44 |  |
| NAME + ROLE + ROLE | 100.0% | 44 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 42 |  |
| NAME + ROLE + ROLE + NAME | 100.0% | 42 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 41 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + NAME | 100.0% | 30 |  |
| NAME + STATE + ROLE | 89.7% | 29 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 28 | low confidence |
| NAME + ROLE + STATE + ROLE | 100.0% | 27 |  |
| ROLE + NAME + ROLE | 81.5% | 27 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 81.5% | 27 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 26 |  |
| NAME + NAME + ROLE | 100.0% | 25 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 24 |  |
| ROLE + NAME | 70.8% | 24 | low confidence |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 22 |  |
| NAME + ROLE + NAME + ROLE | 95.2% | 21 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 20 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 94.7% | 19 |  |
| NAME + ROLE + LEVEL + ROLE + NAME | 100.0% | 17 |  |
| NAME + ROLE + STATE + NAME | 88.2% | 17 |  |
| ROLE + NAME + ROLE + LEVEL | 75.0% | 16 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME | 100.0% | 15 |  |
| NAME + NAME + ROLE + ROLE + NAME | 100.0% | 13 |  |
| NAME + NAME + ROLE + STATE + STATE | 84.6% | 13 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 84.6% | 13 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 12 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 0.0% | 10 | low confidence |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 10 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 90.0% | 10 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 10 |  |
| NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 77.8% | 9 |  |
| NAME + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 8 |  |
| ROLE + STATE + STATE | 0.0% | 8 | low confidence |
| STATE + NAME + ROLE | 87.5% | 8 |  |
| STATE + NAME + ROLE + LEVEL | 100.0% | 8 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE | 42.9% | 7 | low confidence |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 7 |  |
| ROLE + NAME + ROLE + NAME | 71.4% | 7 |  |
| NAME + NAME + NAME + ROLE | 100.0% | 6 |  |
| NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 6 |  |
| NAME + NAME + ROLE + NAME | 100.0% | 6 |  |
| NAME + ROLE + STATE + STATE + POSITION + LEVEL | 0.0% | 6 | low confidence |
| NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 6 |  |
| ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 6 |  |
| ROLE + ROLE + NAME | 66.7% | 6 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 6 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 5 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 5 |  |
| NAME + NAME + ROLE + STATE + STATE + STATE | 80.0% | 5 |  |
| ROLE + NAME + ROLE + ROLE | 100.0% | 5 |  |
| ROLE + ROLE + NAME + ROLE | 80.0% | 5 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 50.0% | 4 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 100.0% | 4 |  |
| ROLE | 100.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| ROLE + ROLE | 75.0% | 4 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + STATE | 100.0% | 4 |  |
| ROLE + ROLE + STATE + ROLE + NAME + ROLE | 100.0% | 4 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 4 | low confidence |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + NAME + ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 3 |  |
| ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + STATE + ROLE + NAME | 66.7% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 100.0% | 2 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + ROLE | 50.0% | 2 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 0.0% | 2 | low confidence |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 2 | low confidence |
| ROLE + ROLE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE + NAME + ROLE | 50.0% | 2 |  |
| ROLE + STATE + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + STATE + STATE + NAME | 0.0% | 2 | low confidence |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + STATE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + POSITION | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + POSITION | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE + NAME | 100.0% | 1 |  |
| NAME + STATE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + COUNT + STATE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 0.0% | 1 | low confidence |
| ROLE + ROLE + STATE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + STATE + NAME | 100.0% | 1 |  |
| ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + STATE + STATE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |

##### Chromium 159.0.8154.6, devtools-macos, by announcement shape

| Shape | Agreement | Units |  |
| --- | --- | --- | --- |
| NAME + ROLE + STATE + STATE | 92.8% | 750 |  |
| NAME + ROLE | 94.2% | 566 |  |
| NAME + ROLE + STATE + STATE + STATE | 18.7% | 166 | low confidence |
| NAME + ROLE + LEVEL | 97.0% | 165 |  |
| NAME + ROLE + ROLE + LEVEL | 100.0% | 130 |  |
| NAME + ROLE + LEVEL + ROLE | 95.3% | 107 |  |
| NAME + ROLE + STATE | 91.0% | 100 |  |
| NAME + ROLE + STATE + STATE + NAME | 91.9% | 99 |  |
| ROLE + COUNT + NAME + ROLE | 94.5% | 73 |  |
| STATE + ROLE + NAME + NAME + NAME + ROLE | 95.5% | 66 |  |
| NAME | 96.8% | 62 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 90.9% | 55 |  |
| NAME + ROLE + ROLE | 100.0% | 45 |  |
| NAME + ROLE + NAME | 93.2% | 44 |  |
| NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 42 |  |
| NAME + ROLE + ROLE + NAME | 100.0% | 42 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 41 |  |
| NAME + STATE + ROLE | 86.7% | 30 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + NAME | 100.0% | 30 |  |
| NAME + NAME + ROLE | 89.3% | 28 |  |
| STATE + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 28 | low confidence |
| NAME + ROLE + STATE + ROLE | 100.0% | 27 |  |
| ROLE + NAME + ROLE | 88.9% | 27 |  |
| STATE + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 81.5% | 27 |  |
| NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 26 |  |
| NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 24 |  |
| ROLE + NAME | 62.5% | 24 | low confidence |
| NAME + ROLE + NAME + ROLE | 91.3% | 23 |  |
| ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 22 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 20 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 94.7% | 19 |  |
| ROLE + NAME + ROLE + LEVEL | 77.8% | 18 |  |
| NAME + ROLE + LEVEL + ROLE + NAME | 100.0% | 17 |  |
| NAME + ROLE + STATE + NAME | 81.2% | 16 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME | 33.3% | 15 | low confidence |
| NAME + NAME + ROLE + ROLE + NAME | 100.0% | 13 |  |
| NAME + NAME + ROLE + STATE + STATE | 84.6% | 13 |  |
| ROLE + ROLE + COUNT + NAME + ROLE | 84.6% | 13 |  |
| NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 12 |  |
| ROLE + COUNT + NAME + ROLE + LEVEL | 100.0% | 11 |  |
| NAME + ROLE + LEVEL + NAME + ROLE | 0.0% | 10 | low confidence |
| ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 10 |  |
| STATE + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 90.0% | 10 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 10 |  |
| NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 9 |  |
| NAME + ROLE + STATE + NAME + NAME | 55.6% | 9 | low confidence |
| ROLE + STATE + STATE | 66.7% | 9 | low confidence |
| STATE + NAME + ROLE + LEVEL | 100.0% | 9 |  |
| NAME + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 8 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 8 |  |
| STATE + NAME + ROLE | 87.5% | 8 |  |
| NAME + NAME + NAME + ROLE | 85.7% | 7 |  |
| ROLE + NAME + ROLE + NAME | 71.4% | 7 |  |
| NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 6 |  |
| NAME + NAME + ROLE + NAME | 100.0% | 6 |  |
| NAME + ROLE + STATE + STATE + POSITION + LEVEL | 0.0% | 6 | low confidence |
| NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 6 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 6 |  |
| ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 6 |  |
| ROLE + ROLE + NAME | 66.7% | 6 |  |
| ROLE + ROLE + NAME + ROLE | 83.3% | 6 |  |
| STATE + NAME + ROLE + NAME + ROLE + ROLE | 100.0% | 6 |  |
| NAME + NAME + NAME + ROLE + LEVEL | 100.0% | 5 |  |
| NAME + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 5 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 5 |  |
| NAME + NAME + ROLE + STATE + STATE + STATE | 0.0% | 5 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + STATE | 0.0% | 5 | low confidence |
| ROLE + NAME + ROLE + ROLE | 100.0% | 5 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| NAME + ROLE + NAME + ROLE + STATE | 75.0% | 4 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME | 25.0% | 4 | low confidence |
| NAME + ROLE + STATE + STATE + STATE + NAME + NAME | 100.0% | 4 |  |
| ROLE | 75.0% | 4 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + ROLE + NAME | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + NAME + ROLE + ROLE + LEVEL | 100.0% | 4 |  |
| ROLE + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 4 |  |
| ROLE + ROLE + STATE | 100.0% | 4 |  |
| ROLE + ROLE + STATE + ROLE + NAME + ROLE | 100.0% | 4 |  |
| ROLE + STATE + STATE + NAME | 0.0% | 4 | low confidence |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 50.0% | 4 | low confidence |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 75.0% | 4 |  |
| NAME + NAME + NAME + ROLE + NAME | 100.0% | 3 |  |
| NAME + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + ROLE + ROLE | 100.0% | 3 |  |
| NAME + ROLE + NAME + ROLE + STATE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 3 |  |
| ROLE + COUNT + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 3 |  |
| ROLE + NAME + NAME + ROLE + ROLE + LEVEL | 66.7% | 3 |  |
| ROLE + NAME + STATE + ROLE + NAME | 66.7% | 3 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 3 |  |
| ROLE + ROLE + COUNT + ROLE + NAME | 100.0% | 3 |  |
| ROLE + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 3 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + NAME | 100.0% | 2 |  |
| NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 50.0% | 2 |  |
| NAME + NAME + ROLE + LEVEL + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 2 |  |
| NAME + NAME + ROLE + STATE + STATE + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + NAME + NAME + ROLE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + NAME + NAME | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| NAME + ROLE + STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + ROLE + STATE + STATE + NAME + NAME + NAME | 50.0% | 2 |  |
| NAME + ROLE + STATE + STATE + POSITION | 100.0% | 2 |  |
| NAME + STATE + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + NAME + STATE + ROLE | 50.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + LEVEL + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + COUNT + ROLE + NAME + NAME + ROLE | 100.0% | 2 |  |
| ROLE + COUNT + STATE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + NAME + NAME + ROLE | 50.0% | 2 |  |
| ROLE + NAME + ROLE + LEVEL + ROLE | 0.0% | 2 | low confidence |
| ROLE + NAME + ROLE + NAME + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + NAME + NAME | 100.0% | 2 |  |
| ROLE + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + NAME + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE | 100.0% | 2 |  |
| ROLE + ROLE + NAME + ROLE + STATE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 2 | low confidence |
| ROLE + ROLE + ROLE + ROLE + LEVEL | 100.0% | 2 |  |
| ROLE + STATE | 50.0% | 2 |  |
| ROLE + STATE + NAME + ROLE | 50.0% | 2 |  |
| ROLE + STATE + ROLE + NAME + STATE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + NAME + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + ROLE | 100.0% | 2 |  |
| STATE + NAME + ROLE + STATE | 100.0% | 2 |  |
| NAME + NAME + NAME | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + NAME + NAME + NAME + NAME + ROLE + STATE + STATE + STATE | 0.0% | 1 |  |
| NAME + NAME + NAME + NAME + ROLE + LEVEL + NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + NAME + NAME + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + NAME + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + NAME + ROLE + STATE | 100.0% | 1 |  |
| NAME + NAME + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + LEVEL + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + NAME + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + NAME + ROLE + LEVEL | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + LEVEL + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + NAME + STATE + STATE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + ROLE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + NAME + STATE + ROLE + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE | 0.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + ROLE + COUNT + NAME + NAME + ROLE | 100.0% | 1 |  |
| NAME + ROLE + ROLE + NAME + ROLE + STATE + NAME + NAME | 100.0% | 1 |  |
| NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + NAME + POSITION | 0.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + POSITION | 100.0% | 1 |  |
| NAME + ROLE + STATE + STATE + STATE + STATE + NAME | 0.0% | 1 | low confidence |
| NAME + STATE + ROLE + NAME + NAME | 100.0% | 1 |  |
| NAME + STATE + STATE + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + NAME + NAME + ROLE + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + NAME + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 |  |
| ROLE + COUNT + STATE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + COUNT + STATE + ROLE + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| ROLE + NAME + NAME + NAME + NAME + ROLE + LEVEL | 0.0% | 1 |  |
| ROLE + NAME + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + NAME + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE | 0.0% | 1 | low confidence |
| ROLE + NAME + ROLE + STATE + ROLE + NAME | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + ROLE + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + NAME + ROLE + STATE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + ROLE + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + NAME + STATE + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + NAME + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + COUNT + ROLE + NAME + ROLE + NAME | 0.0% | 1 | low confidence |
| ROLE + ROLE + NAME + ROLE + LEVEL | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + LEVEL + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + NAME + ROLE + NAME + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME + ROLE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + COUNT + NAME + ROLE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + ROLE + ROLE + COUNT + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + NAME + ROLE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + NAME | 100.0% | 1 |  |
| ROLE + ROLE + STATE + STATE + STATE + NAME | 0.0% | 1 |  |
| ROLE + STATE + ROLE + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE + LEVEL + ROLE | 0.0% | 1 | low confidence |
| STATE + NAME + NAME + ROLE | 100.0% | 1 |  |
| STATE + NAME + ROLE + NAME | 100.0% | 1 |  |
| STATE + NAME + ROLE + STATE + STATE | 100.0% | 1 |  |
| STATE + ROLE + NAME + NAME + NAME + NAME + NAME + NAME + NAME + ROLE | 0.0% | 1 | low confidence |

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
