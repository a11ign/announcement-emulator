# Foresay usage guide

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

**Everything Foresay reports is a prediction. It is advisory and never evidence** of what NVDA says. Start with the [README](../README.md) for requirements and the quick start. To read a page with no tests and no Playwright, see [Foresay without a test runner](standalone.md).

- [API and options](#api-and-options)
- [Command line](#command-line)
- [Which browsers are observed](#which-browsers-are-observed)
- [Environment variables](#environment-variables)
- [The report](#the-report)
- [CI: GitHub Actions](#ci-github-actions)
- [How to read a miss](#how-to-read-a-miss)

## API and options

```ts
import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "@a11ign/foresay-playwright";

export default defineConfig(withAnnouncements({ /* your config, as it was */ }, { sweeps: true }));
```

`withAnnouncements(config, options?)` returns your config with Foresay's reporter added first and, for each Chromium project, four launch arguments (`--force-renderer-accessibility`, `--remote-debugging-port=0`, `--foresay-browser=<a mark of the run's own>` and `--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty`, see below) and, where it has none of its own, the window size (`viewport` below). Your other reporters are kept, and you do not list Foresay's yourself. It throws if the runtime is not installed.

On Chromium 160 and later, Foresay answers for an image whose `alt` is white space only as Edge 156, the measured browser, does: it launches the browser with that rule of 160 switched off, so a person on 160 itself hears the newer rule. A browser Foresay did not start (`connect`, `connectOverCDP`) does not get the switch, and Foresay does not read it.

| option | default | |
|---|---|---|
| `sweeps` | `true` | At each new state (a page, a route change, a dialog), list the page's headings, landmarks, form fields, graphics, links, lists and frames. `false` leaves the lists out. No key is sent to your browser either way |
| `followNvdaFocus` | `false` | Move your test's focus to where NVDA's Tab goes, when it is not where the browser's own Tab would go (see [the note on Tab](#the-report)) |
| `scrollAsNvda` | `false` | Allow Foresay to scroll your page, so that a test can read the lists as NVDA's quick-navigation keys would (see [Lists read as NVDA scrolls the page](#lists-read-as-nvda-scrolls-the-page)) |
| `verify` | `false` | A check for debugging Foresay: compare each incremental read of the page's accessibility tree with one made from scratch |
| `viewport` | `{ width: 1920, height: 1009 }` | The window a Chromium project's pages are laid out in, which changes what NVDA says (what is `off screen`, what a responsive layout shows). The default is the viewport of the maximised 1920x1080 window the agreement is measured at. It is given only to a project that has no `viewport` of its own (a `devices[...]` descriptor's counts): yours is kept. `null` leaves Playwright's default (1280 x 720) alone |

The package also exports the types `Options` and `Viewport`, `FLEET_VIEWPORT` (the default window) and `LABEL`, the sentence every report carries to say it is a prediction. `@a11ign/foresay-playwright/reporter` is the reporter `withAnnouncements` adds; you do not need to import it.

## Lists read as NVDA scrolls the page

NVDA scrolls the page as its quick-navigation keys go through it: it says an element, scrolls it into view, and looks for the next one in the page as that left it. A page that loads, adds, removes or disables things as it is scrolled is heard that way. Foresay's lists are otherwise made from the page where it stands, and it scrolls nothing.

```ts
// playwright.config.ts
export default defineConfig(withAnnouncements(config, { scrollAsNvda: true }));

// in a test, where the page is ready to be read
import { readListsAsNvda } from "@a11ign/foresay-playwright";
await readListsAsNvda(page);
```

What the call does to your page:

* It scrolls the window and the page's own scrolling boxes to each heading, link, field, graphic, landmark, list and frame that is not in view.
* Your page's scroll handlers run, so the page may load, add, remove or disable things.
* The page is put back where it stood when the call ends. Only the scroll is put back: what the page changed by itself stays. NVDA puts nothing back: with `readListsAsNvda(page, { leaveScrolled: true })` a carousel or a frame stays where the reading left it, for a test that goes on by keyboard from there. The window itself is still put back.
* The test does nothing else while the call is awaited. It first scrolls the page to each line of the page, as NVDA's reading of it does, and then each element it moves to costs a scroll and a read of the page, so a long page takes minutes: raise the test's timeout for it (`test.setTimeout`). On saved copies of two heavy pages, one call took about 7 minutes (some 1,270 elements to move to, 260 of them needing a scroll) and about 13 minutes (some 1,420 and 260, on a much larger tree), with three copies reading at once on a 16-core host.

The lists it reads are one more entry of `sweeps[]`, with the trigger `asked`; the other entries are as they are without the option. With the option off the call returns at once and touches nothing. It works on a Chromium page with `sweeps` on. Where the walk cannot be finished (the page navigates or closes, one walk takes over 15 minutes, or the call hears nothing from Foresay for 4 minutes: `the test stopped waiting for the runtime`), an entry of `sweepsNotMade[]` says why and your test goes on. A call that waits while Foresay is busy with another page's lists is not given up. The agreement figure in the report's header is for lists read without the option.

## Command line

| command | |
|---|---|
| `npx foresay install` | Downloads the runtime this package version pins, checks its sha256 and unpacks it into the cache. It does nothing if it is there already |
| `npx foresay test [playwright test arguments]` | Needs `@a11ign/foresay-playwright` and `@playwright/test`, and says what to install where either is not there. `npx foresay-playwright test` is the same command. Runs `playwright test` with Foresay attached and no file of yours changed: it writes `.foresay.config.*` beside your config, runs it, and removes it. `-c <file>` or `--config <file>` chooses your config; a directory means the config in it. `--viewport <width>x<height>` (or `--viewport=<width>x<height>`) sets the window of a Chromium project that has none, as the `viewport` option does; `--viewport none` leaves Playwright's own |
| `npx foresay open <address>` | Opens an `http:`, `https:` or `file:` page in a browser of its own, with no test and no Playwright, and prints the speech predicted for it as you use it, one announcement on each line, until you close the browser or press Ctrl+C (a second Ctrl+C skips the wait for the last speech). `--browser <path>` names the Chrome, Chromium or Edge to use, `--headless` opens no window, `--viewport <width>x<height>` sets the size, `--no-sandbox` is for pages you trust, `--no-sweeps` reads no lists, `--lists` prints them in full, and `--jsonl` writes one event on each line of stdout and nothing else there. It exits 0 when the browser was closed, 130 after Ctrl+C, 1 for a failure and 2 for a wrong command line. What it prints is a prediction, never evidence |
| `npx foresay doctor` | Prints where the runtime is and whether its Python starts, and names the installed Chrome, Chromium or Edge a session without Playwright would use (`FORESAY_BROWSER` names one). It does not start a run. Where `@a11ign/foresay-playwright` and `@playwright/test` are installed, a missing browser fails nothing and the last line names the command below |
| `npx foresay-playwright doctor` | The command of `@a11ign/foresay-playwright`: the same checks, and your Playwright version, its Chromium build, whether that build has a measured figure and whether that Chromium starts |

`--reporter` on the command line replaces every reporter in the config, Foresay's too, so a run with it has no predicted speech.

## Which browsers are observed

- **Chromium projects.** Firefox and WebKit projects run unchanged, with no prediction.
- **One browser in each worker**, whichever it is: Playwright's Chromium, the headless shell, a `channel` such as Chrome or Edge, or your own `executablePath`. Foresay downloads no browser.
- **Contexts you open in it**, with `browser.newContext()`.
- **Not** a second browser launched while the first is running (`chromium.launch`, `launchPersistentContext`): the worker's runtime reads the first one it finds.
- **Not** a `launchPersistentContext` with a folder of your own as its profile: the browser writes its DevTools port into that folder, and Foresay looks in the ones Playwright makes. With `''` as the folder it is observed.
- **Not** a browser you connect to remotely, or a test whose `test.use` replaces `launchOptions`: neither gets the arguments.

When Foresay never reached a worker's browser, each Chromium test there that opened or used it says `WARNING: Foresay did not reach this test's browser, so no speech is predicted here.` in its report (`browserNotReached` in the JSON, an annotation, and `browserNotReachedTests` in `run.json`). The test's result is not changed. A second browser beside one Foresay did reach is not flagged, and a Firefox or WebKit chosen by `test.use` inside a Chromium project is. Each browser chooses its own port and is read only once it has shown its run's mark, so two runs on one machine cannot be told each other's pages.

## Environment variables

The package never sends anything by itself: no figure, no error and nothing of your pages or their speech, and no variable or option makes it. (This repository's own reading tools can report to a monitoring store: [agreement/monitor/README.md](../agreement/monitor/README.md). They are not part of the package.)

| variable | |
|---|---|
| `ANNOUNCEMENT_EMULATOR_PATH` | Where the runtime is cached. Default: `~/.cache/announcement-emulator` on Linux (under `XDG_CACHE_HOME` if set), `~/Library/Caches/announcement-emulator` on macOS |
| `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST` | A mirror to download the runtime from, when a machine cannot reach github.com. See below |
| `ANNOUNCEMENT_EMULATOR_BUNDLE` | Use this unpacked runtime instead of the cache |
| `ANNOUNCEMENT_EMULATOR_SWEEPS=0` | No lists of the page, as `sweeps: false` |

The names keep the project's earlier name, `announcement-emulator`.

**A mirror.** `install` fetches `<host>/v<version>/<file>`, so one mirror can hold every version you use. Fill it from a release, then point `install` at it:

```sh
gh release download v<version> -R a11ign/announcement-emulator --dir <mirror>/v<version>
ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST=https://mirror.example.com/foresay npx foresay install
```

The download is checked against the sha256 in the package wherever it comes from.

## The report

Each test gets two attachments, shown by any report built at the end of the run (HTML, JSON and others).

### `predicted NVDA speech` (text)

In order: a header (the test, the NVDA release, and how well this browser build was measured), the speech in time order, what could not be told, each list of the page, and the flags.

```
+0.18s  focus   Create account, button  [NAME + ROLE: 89.0% of 553]
```

- `+0.18s` is the time since the test began.
- `focus` is what caused it: `load` (a page loaded), `focus` (focus moved), `typed` (the echo of a typed character), `live` (a live region changed), `alert` (a `role="alert"` appeared), `state` (the focused element changed).
- `[NAME + ROLE: 89.0% of 553]` is the measured rate for this kind of announcement: of 553 measured with this shape (a name followed by a role), 89.0% matched real NVDA word for word. `, low confidence` marks a kind that is clearly weaker than the rest, and `shape not measured` one that never came up. There is no bracket when the browser build has no measured figure.
- `|` separates what would be spoken as separate pieces. The bracket then rates the first piece only.

The first Tab may be reported on the control after the skip link. In browse mode NVDA does not send a Tab on to the browser while its cursor is away from the focus: it moves the focus to the next focusable control after the cursor itself, and the cursor starts at the top of the page. The browser's focus goes to the skip link, so the report tells the control after it, in its place, as NVDA would, and does not tell the skip link. A test that then types or presses Enter on the browser's focus has that stop told first. After a Tab that took the focus to a field, or a click, the cursor is where the focus is and a Tab is told where the browser's focus goes.

Where NVDA's Tab lands on another element than the browser's own Tab did, the report says so at that key and names both. It is a note, not a failure or a flag, and Foresay does not move your test's focus unless you ask it to (`followNvdaFocus`, below):

```
+0.20s  note    NVDA's Tab lands on link "Tides", the browser's own Tab went to link "Skip to content". The test's focus was not moved.
```

NVDA keeps `Control+Home` for itself: in browse mode its cursor goes to the top and the focus stays, so the next Tab is taken from the top, whatever had the focus. Press it in your test (`await page.keyboard.press("Control+Home")`) and Foresay takes the next Tab from the top too. Your browser gets the key as well, and may scroll.

A Tab your page cancels, so that the browser's focus does not move, gets the note too, and says the browser's own Tab moved no focus. A Tab after a script took the focus back to the page itself gets none: that does not move NVDA's cursor, so NVDA sends the Tab to the browser (read from NVDA's source, `browseMode.py`, and not observed on NVDA). Where your page's own script moves the focus on a Tab (a focus trap), the element it moved it to is the one named as where the browser's Tab went.

With `followNvdaFocus: true`, Foresay does what NVDA does: such a Tab is held in the page until the focus is on NVDA's element, so your page's focus handlers run, your page does not hear the key, and the focus is there when `press` returns, with nothing for your test to wait for. The report says so at the key:

```
+0.20s  note    followNvdaFocus: the test's focus was moved to link "Tides", where NVDA's Tab goes.
```

NVDA takes such a Tab when its cursor is not in the focused element, so it can take one that would have gone to the same place; your page does not hear that key either. To hold a Tab, Foresay turns on the browser's debugger for your pages and pauses on a `debugger` statement of its own. Any other pause is resumed at once, so a `debugger` statement of your page's and a breakpoint of yours do not hold. A Tab pressed while the page is still loading is not held: NVDA's browse mode is not ready then either. An element in a frame of another origin than the page's (another site, another subdomain or port, or a sandboxed frame) is not moved to: the report has an error that names it, and your browser's own Tab goes on. A move is reported only once the element was seen to take the focus. A run with this on is not the same run as one without, so compare like with like.

The header's agreement line ends by saying how often two NVDA readings of the same pages agreed with each other, counted over everything they read. The first figure in that line leaves out what those two readings disagreed on, which is why it can be the higher of the two.

When a page opens a dialog of its own while the test is running (a signup offer on a timer, a consent notice that comes late), the speech has a line of its own at that moment, in the same time order:

```
+1.71s  dialog opened at step 3: Join our list
```

`step` counts the Tab presses the page had heard when the dialog was seen (`step 3` is after the third Tab and before the fourth), and a dialog that was there before the first Tab says `before the first Tab`. Only a dialog that is marked as one (`role="dialog"` or `role="alertdialog"`) and as modal (`aria-modal="true"`) is told; one inside a frame says `(in a frame)`. The line is a fact about the page, as the fleet's captures record it, and not a prediction of speech. A native `alert`, `confirm` or `prompt` box is not part of the page, and has its own line (`native confirm box opened at step 3`). No speech is predicted for it.

A frame of another site that takes the focus, as a signup offer that covers the page does, is read too: while the focus is in it, each Tab stop inside the frame is predicted as it is in the page, and the first one says the frame's dialog by its role and name (`Sign Up via Text for Offers, frame, Sign up for texts, dialog`). Only the frame that holds the focus is read. This matters where the browser runs the frame in a process of its own (site isolation): a frame in the page's own process was always part of the page's tree.

### `predicted-nvda-speech.json`

| field | |
|---|---|
| `label`, `notes` | that this is a prediction |
| `test` | the test's title path |
| `emulator` | the runtime's manifest: its NVDA release and commit, Python version, and so on |
| `treeSource` | `devtools` |
| `agreement` | `line` (the header's sentence), `measured`, `chromium`, `source`, and where measured `playwright`, `agreement`, `units`, `date`, `figure`, `population`, `ceiling`, `shapes` |
| `predictedSpeech[]` | `atMs`, `cause`, `text`, `utterances`, `shape`, `shapeRate`, `lowConfidence`, `node` (role, name, whether it is in a dialog) and timing fields |
| `dialogs[]` | a dialog that opened or closed while the test ran: `atMs`, `scope` (`page`, `frame` or `native`), `event` (`opened` or `closed`), `step`, `name`, `modal`, and for a page dialog `role`, `focusMovedIn` and `trigger` (the same fields the fleet's capture records) |
| `tabDifferences[]` | present only when there is one: a key at which NVDA's Tab lands on another element than the browser's: `atMs`, `nvda` and `browser` (role, name and `uid`, the runtime's own number for the element, of each); `browser` is `null` where the browser's Tab moved no focus |
| `focusFollowed[]` | present only when there is one, with `followNvdaFocus`: a Tab at which your test's focus was moved: `atMs` and `node` (role, name and `uid`) |
| `sweeps[]` | `atMs`, `trigger`, `url`, `lists` (what each kind would read), `counts`, and `cutShort` where a list may be incomplete |
| `sweepsNotMade[]` | `atMs`, `trigger`, `url`, `reason` |
| `flags[]` | `flag`, `atMs`, `detail`, `node` |
| `lostEvents[]` | keys, focus moves and other events that could not be told: `cause`, `count`, `byKind`, `atMs`, `url`, sometimes `reasons`. The cause `unanswered` is a focus move the browser was too busy to explain: which element took the focus is not known, and none is guessed by its name. The cause `not-echoed` is a key typed into a field where Foresay has NVDA in browse mode (after an `Escape`, say, or a date or time field), so it predicts no echo of it. The cause `unheard` is a key your test pressed that the page never told Foresay of (below): it has `byKey`, the presses by name |
| `nearlySilent` | present only when the test is nearly silent (below): `cause` (`unheard` or `untold`), `keysPressed`, `keysHeard`, `focusMovesHeard`, `focusMovesPredicted` |
| `runtimeFailure` | present only if the runtime stopped before the run ended |

### A test that is nearly silent

A test whose prediction is almost empty, when the page was not, says so, and still passes. The text attachment starts with a line under `test:`, the Playwright report gets an annotation `nearly-silent: ...`, the JSON has `nearlySilent`, `run.json` counts `nearlySilentTests`, and the closing line of the run says `1 test nearly silent`; the terminal names each such test (5 at most, then a count):

> WARNING: this prediction is nearly silent. The test pressed 162 keys and Foresay heard 0 of them, so what NVDA would say is mostly missing here. Do not read this as a page with nothing to announce; run the test again.

It is one of two causes, and the sentence says which. `unheard`: the test pressed at least 3 keys and the runtime heard none, or at least 10 and it heard fewer than half. The presses are counted from Playwright's own steps (`Press "Tab"`, `keyboard.press`, `locator.press`; typing and key down or up are not counted, so the count is a lower bound), because anything the page or the runtime kept can be lost by the same fault. `untold`: the runtime heard at least 10 focus moves of the page and predicted speech for, or reported as lost, fewer than 20% of them. A page that keeps the focus in one place on purpose raises neither.

A test is judged only when a page of the test reached the runtime (or the runtime attached to the browser while it ran), the runtime's bundle counts what it heard (a bundle built before this report has no such count, and nothing is said), and the runtime did not fail. A test that presses no keys, or that the runtime never reached (a Firefox or WebKit project, a browser the test launches itself), reads as it did. The warning is about Foresay and not about your page, so it is not counted in `flags`, and the saved readings show the same page whole when it is read again: run the test again before you read anything into it.

### A key that was never heard

A press can be lost before Foresay hears it, when its listener is not yet in the page as the test presses it. Where your test pressed a key more often than its pages told Foresay of it, the report has a `lostEvents` entry with the cause `unheard`, the text attachment a line for it, `run.json` the total as `unheardKeys` (beside `lostEvents`, which is the runtime's own count) and the closing line says `1 key pressed and not heard`. The test still passes.

Only keys that type nothing are compared (`Tab`, `Enter`, `Escape`, `Home`, `End`, `PageUp`, `PageDown`, the arrows, `F1` to `F12`, with their modifiers), as your test's Playwright steps press them; a press that failed is not counted. Nothing is claimed where Foresay cannot tell which test lost the key: of a key that some test of the same worker heard more often than it pressed it (a page several tests share), no test of that worker is said to have lost one. A key pressed while the focus is in a frame that runs no script (an `iframe` sandboxed without `allow-scripts`) is never heard, and is said so.

### The run's summary

`test-results/announcement-emulator/`, beside your config, holds `run.json` (times, per-worker counts, `tests`, `flags`, `lostEvents`, `unheardKeys`, `nearlySilentTests`), one `runtime-<n>.log` per worker, and one `records-<n>.json` per worker with the raw records. The attachments are the format to read; the records may change.

### Flags

Flags appear in the text, the JSON and as test annotations. They never fail a test.

| flag | raised when |
|---|---|
| `focus-without-name` | focus lands on a control that has no accessible name, and the prediction has no name for it |
| `silent-dialog` | a dialog opens and nothing is predicted for it (no focus into it, no live-region or alert speech) within a second |
| `unheard-error` | an error message appears for a field and its words are not in the speech predicted within a second |

### Printing the speech in a terminal

Add `["json", { outputFile: "report.json" }]` to the config's reporters, run the tests, then:

```sh
node -e 'const walk = (s) => [...(s.specs ?? []).flatMap((p) => p.tests.flatMap((t) => t.results.flatMap((r) => r.attachments))), ...(s.suites ?? []).flatMap(walk)];
for (const a of require("./report.json").suites.flatMap(walk)) if (a.name === "predicted NVDA speech") console.log(Buffer.from(a.body, "base64").toString());'
```

## CI: GitHub Actions

Commit `playwright.config.ts` wrapped in `withAnnouncements`, with `reporter: "html"` (or a list that includes it).

```yaml
name: playwright
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 22
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - uses: actions/cache@v6
        with:
          path: ~/.cache/announcement-emulator
          key: foresay-${{ runner.os }}-${{ runner.arch }}-${{ hashFiles('node_modules/@a11ign/foresay/pins.json') }}
      - run: npx foresay install
      - run: npx playwright test
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: playwright-report
          path: playwright-report/
```

The predicted speech and the flags never fail this job. They are advisory: a prediction that is sometimes wrong should inform a person, not block a merge. Download the `playwright-report` artifact to read them.

## How to read a miss

A **miss** is a place where the prediction differs from what real NVDA said for the same page and action. Misses happen often enough that you should expect them: see the [figures](../README.md#how-far-to-trust-it).

When a line surprises you:

1. Look at its bracket. A low rate or `low confidence` means this kind of announcement is often wrong.
2. Treat the line as a hint about where to listen, not as a finding.
3. Confirm with NVDA on Windows before you change your page or report a defect.

One thing Foresay says that your browser may not: for a video or audio that cannot be played, on Chromium 160 and later it still says `Unable to play media.`, as the Edge it is measured against (156) does. NVDA on a newer browser may not say it. Foresay does not say it for a failed video under `aria-disabled`.

Two real misses from the latest measurement ([all of them](../results/agreement-round-4/held-out/160.0.8195.19/devtools-linux/misses.json), Chromium 160 on Linux):

**Extra characters** (a link on `https://www.doi.gov/`):

```
NVDA said:  Interior Announces Establishment of Coltsville National Historical Park, link, focused, linked
predicted:  Interior Announces Establishment of \ufeff \ufeffColtsville National Historical Park, link, focused, linked
```

`\ufeff` is how the file writes an invisible character that the page's text holds. NVDA's text did not have it and the prediction's did. For you the words are the same: nothing to fix in the page.

**A state that was not spoken** (a button on `https://www.house.gov/`):

```
NVDA said:  Find, button, focused
predicted:  Find, button, focused, off screen
```

The prediction says the button is out of view and NVDA did not. Had you acted on it, you would have looked for a problem that NVDA users do not meet.

Misses also go the other way: NVDA reads something and the prediction has nothing for it, so a quiet report is not proof that nothing is said.
