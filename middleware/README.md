# Foresay

`@a11ign/foresay` (preview)

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

Use it two ways. **Open a page** with `npx foresay open <address>` and read the speech in your terminal as you use the page: no test project and no Playwright. Or **attach it to the Playwright tests you already have**, where it adds to each test's report the speech it predicts while the test ran: what is read when a page loads, each focus move, the echo of typing, live-region changes, alerts, and lists of the page's headings, links, form fields and more. No test changes. It runs on Linux and macOS, with no Windows machine and no NVDA.

**The speech is a prediction. It is advisory and never evidence** of what NVDA says, and it does not replace testing with NVDA.

**Foresay never sends anything by itself:** no figure, no error and nothing of your pages or their speech, and it has no setting that would make it. The one request of its own is `install`'s download of the runtime.

## Requirements

- **Node.js 20 or later.** Ubuntu 24.04's own `nodejs` package is older (18): install a current one from [nodejs.org](https://nodejs.org/en/download) (on a minimal image it also needs `libatomic1`).
- **To open a page:** Chrome, Chromium or Edge, with Chromium 153 or later, installed by you.
- **For your tests:** `@playwright/test` 1.40 or later, with tests in a **Chromium** project and Playwright's Chromium installed. It is optional: installing Foresay does not install it.
- **A platform with a runtime:** Linux x64 or arm64 (glibc), or macOS on Apple silicon. There is none for Windows or for Intel Macs.
- **On Linux, glibc 2.34 or later for formulas** (Ubuntu 22.04, Debian 12). On an older one Foresay runs, warns once, and says nothing of a formula.
- **On Linux, a `tar` that can read xz.** Install `xz-utils` on a minimal image or container.

## Quick start: open a page

*Not on npm yet: the first preview is not published, so the first line below does not work as written. First see [Try a build before the first release](https://github.com/a11ign/foresay/blob/main/middleware/docs/maintainers.md#try-a-build-before-the-first-release).*

```sh
npm i -D @a11ign/foresay@preview
npx foresay install                      # the prediction runtime; Foresay downloads no browser
npx foresay doctor                       # says which installed browser it will use
npx foresay open https://example.com     # then use the page; Ctrl+C ends
```

The terminal then shows one line for each announcement. `--jsonl` writes events for a program instead. Options, what the lines mean and troubleshooting are in [Foresay without a test runner](https://github.com/a11ign/foresay/blob/main/middleware/docs/standalone.md).

## Quick start: your Playwright tests

**1. Make a project and install.** In an existing project, run only the last line.

*Not on npm yet: the first preview is not published, so the last line below does not work as written. First see [Try a build before the first release](https://github.com/a11ign/foresay/blob/main/middleware/docs/maintainers.md#try-a-build-before-the-first-release).*

```sh
mkdir foresay-demo && cd foresay-demo
npm init -y
npm pkg set type=module
npm i -D @playwright/test @a11ign/foresay@preview @a11ign/foresay-playwright@preview
```

**2. Install Chromium.**

```sh
npx playwright install --with-deps chromium   # Linux: also installs system libraries, so it needs root or sudo
npx playwright install chromium               # macOS
```

**3. Download the Foresay runtime.**

```sh
npx foresay install
```

It fetches the runtime for your platform (about 10 MB to download, about 40 MB unpacked) from this project's GitHub Releases, checks it against the checksum the package pins, and unpacks it into a cache. The runtime, the cache folder and the `ANNOUNCEMENT_EMULATOR_*` settings are named after `announcement-emulator`, the project Foresay comes from.

**4. Wrap your config** in `withAnnouncements`. For the demo, create `playwright.config.ts`:

```ts
import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "@a11ign/foresay-playwright";

export default defineConfig(withAnnouncements({
  testDir: "./tests",
  reporter: [["list"], ["html", { open: "never" }], ["json", { outputFile: "report.json" }]],
}));
```

`withAnnouncements` adds Foresay's reporter and leaves your tests and the rest of your config as they were. To change no file at all, run `npx foresay test` in place of `npx playwright test`.

**5. Add a test** in `tests/example.spec.ts`:

```ts
import { test, expect } from "@playwright/test";

const form = `<main><h1>Sign up</h1><label>Email <input type="email"></label><button>Create account</button></main>`;

test("sign up form", async ({ page }) => {
  await page.goto(`data:text/html,${encodeURIComponent(form)}`);
  await page.keyboard.press("Tab");
  await page.keyboard.type("me@example.com");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Create account" })).toBeFocused();
});
```

**6. Run it** and open the report:

```sh
npx playwright test
npx playwright show-report
```

The run ends with a line starting `foresay: predicted NVDA speech attached to 1 tests`, naming a summary file in `test-results/announcement-emulator/`. In the report, open the test: the attachment `predicted NVDA speech` is the text, and `predicted-nvda-speech.json` is the same as data.

With no browser to open the report in (a server, a container), print the text from the JSON report the config above writes:

```sh
node -e 'const walk = (s) => [...(s.specs ?? []).flatMap((p) => p.tests.flatMap((t) => t.results.flatMap((r) => r.attachments))), ...(s.suites ?? []).flatMap(walk)];
for (const a of require("./report.json").suites.flatMap(walk)) if (a.name === "predicted NVDA speech") console.log(Buffer.from(a.body, "base64").toString());'
```

### What the output looks like

From a run of the test above on Linux, with a header line, most of the typed characters and the end of the agreement line left out:

```
PREDICTED NVDA SPEECH: ADVISORY, NOT A READING OF NVDA, NEVER EVIDENCE
test: example.spec.ts > sign up form
agreement measured for Chromium 160.0.8195.19 (Playwright 1.66.0), devtools: 89.8% of 3468 units on 21 held-out pages, 2026-12-15; [...]

+0.22s  load    document | main landmark, heading, level 1, Sign up  [ROLE: 100.0% of 4]
+0.22s  focus   main landmark | Email, edit, invalid entry, m  [ROLE: 100.0% of 4]
+0.25s  typed   English, m  [shape not measured]
+0.26s  typed   e  [NAME: 97.0% of 67]
+0.26s  typed   at  [NAME: 97.0% of 67]
[...]
+0.29s  focus   Create account, button  [NAME + ROLE: 89.0% of 553]

+0.22s  sweep (load) data:text/html,[...]: 1 headings, 2 formFields
    headings: Sign up, heading, level 1
    formFields: Email, edit, me at example dot com | Create account, button

Flags: none
```

How to read it:

- Each line is the time in the test, what caused the speech (`load`, `focus`, `typed`), and the predicted words. A `typed` line is the echo of one character; here the first also predicts the name of the language.
- The brackets say how often predictions with the same make-up (a name, a role, a name and a role) matched real NVDA when measured, and out of how many. A unit is one thing NVDA said, and held-out pages are pages Foresay had not been tuned on.
- `sweep (load)` lists what a screen-reader user could jump through on the page: its headings, form fields and so on.
- `invalid entry, m` and the address already in the field are there because the test typed faster than a person, before the page was read. NVDA reading at a person's pace would hear an empty field.
- The header of the attachment also names "Chromium 155 mapping tables". That is where Foresay's rules for Chromium's accessibility information came from, not the browser your test ran in.

If something is missing or wrong, run `npx foresay-playwright doctor`, then see [Troubleshooting](#troubleshooting).

## Window size

What NVDA says depends on the window the page is laid out in: what it calls `off screen`, and what a responsive layout shows or hides. So Foresay takes the window size, the viewport, as an input.

The default is **1920 x 1009**, the viewport of the maximised 1920x1080 window the agreement figures below are measured against. A Chromium project that sets no `viewport` of its own is given it, in place of Playwright's 1280 x 720.

```ts
export default defineConfig(withAnnouncements(config, { viewport: { width: 1280, height: 720 } }));
```

```sh
npx foresay test --viewport 1280x720
```

- `viewport: null`, or `--viewport none`, leaves Playwright's own default alone.
- A viewport you wrote down is never changed: a project's own `use.viewport`, the one in your top-level `use`, and the one of a `devices[...]` descriptor all win over the default and over the option. To read such a project at another size, change that project.
- Firefox and WebKit projects, and projects Foresay is not attached to, are left as they were.
- A test that reads a page at another size gets a prediction that is less like what NVDA said, because NVDA read the pages in the default window.
- The agreement figures below were measured with NVDA reading in a maximised 1920 x 1080 window, and each page was predicted at the viewport recorded with its NVDA reading.

## How far to trust it

The figures below say how often the prediction matched, word for word, what real NVDA said on the same web pages. The pages were ones Foresay had not been tuned on. **This is below what you could rely on as a check: treat every line as advisory**, and confirm with NVDA before you act on it.

| Playwright | Chromium | Linux | macOS | Pages compared (Linux, macOS) | Measured |
|---|---|---|---|---|---|
| 1.66.0 | 160.0.8195.19 | 94.3% | 88.2% | 22, 22 | 2026-12-17 |
| 1.65.1, 1.65.2 | 159.0.8154.6 | 94.0% | 87.4% | 22, 22 | 2026-12-17 |
| 1.64.0, 1.64.1 | 156.0.8078.4 | 49.5% | 72.2% | 5, 5 | 2026-10-25 |
| 1.63.0 | 153.0.8010.12 | 48.7% | 44.6% | 5, 4 | 2026-10-25 |

- The figures for 1.63 and 1.64 are older: a much earlier Foresay, on only a few pages. Use a current Playwright.
- The comparison leaves some things out: chiefly the words on which two NVDA readings of the same page disagreed with each other, pages that could not be compared (for one, a consent banner open on only one side), and, where a long page ran out of time, everything after the point reached. With the disagreed words counted, the 1.65 and 1.66 figures are 85% to 92%.
- For 1.65 and 1.66, Linux was measured on saved copies of the pages, the same bytes NVDA read; macOS on the live pages.
- The Linux figures were measured on x64. None has been measured on Linux arm64, and a report there says `agreement not measured`.
- A Playwright version that is not listed still runs, and its report says `agreement not measured for Chromium <build>`.

The table is the production exam of 2026-12-17 (the list in [`supported-versions.json`](https://github.com/a11ign/foresay/blob/main/middleware/supported-versions.json), which every report's agreement line reads). Later exams, each on pages of its own, read as follows:

- **2026-12-27, the last held-out reading, exam 8:** on Linux, read on saved copies of 44 fresh pages (all 44 compared), **98.8% for Chromium 160 and 98.6% for Chromium 159** (95% intervals 97.7% to 99.6% and 97.4% to 99.4%). 8,587 of the 8,643 things NVDA said were compared (99.4%); with everything left out counted as missed, the figures are 98.2% and 98.0%. macOS was not read. These figures are not in the version list, so a report still prints the table's figures. [The exam](https://github.com/a11ign/foresay/blob/main/middleware/results/production-exam-8/README.md) has the details. **Its pages count as seen from then on:** a later figure on them is a development figure.
- **2026-12-23, an earlier reading, exam 7, an earlier build of Foresay than this one:** on Linux, read on saved copies of 40 fresh pages (all 40 compared), **96.6% for Chromium 160 and 96.7% for Chromium 159** (95% intervals 95.4% to 97.6% and 95.5% to 97.6%). 7,973 of the 7,980 things NVDA said were compared (99.9%); with everything left out counted as missed, the figures are 96.5% and 96.6%. On macOS, read on the live pages, 90.2% for Chromium 160 on 36 pages and 90.2% for Chromium 159 on 29 pages, with 91.3% and 74.6% of what NVDA said compared. The build of Foresay that was read is `3542d93`. These figures are not in the version list, so a report still prints the table's figures. [The exam](https://github.com/a11ign/foresay/blob/main/middleware/results/production-exam-7/README.md) has the details.
- **2026-12-21, an earlier reading, exam 5:** on Linux, read on saved copies of 38 fresh pages (35 compared), **93.9% for Chromium 160 and 94.2% for Chromium 159** (95% intervals 92.5% to 95.3% and 92.9% to 95.6%), with the page timers stopped, which exam 4's first capture did not do, so the two figures are not the same measure. The 90% bar is met; the 2% class bar is not (`unexplained, links` 2.5%). The macOS readings of the live pages were not measured: three runs lost shards to no macOS runner. These figures are not in the version list yet, so a report still prints the table's figures. [The exam](https://github.com/a11ign/foresay/blob/main/middleware/results/production-exam-5/README.md) has the details and every miss in a pattern. **Exam 5's pages were retired into the development set on 2026-12-22**, after that reading: the figures above stay the exam's, and a later figure on these pages is a development figure on seen pages.
- **2026-12-19, an earlier reading, exam 4, an earlier build of Foresay than this one:** on Linux, 92.8% on 22 fresh pages for both Chromium 160 and Chromium 159, read on saved copies of the pages. On macOS, read on the live pages, 79.8% (Chromium 160) and 82.6% (Chromium 159) on 20 pages. **Exam 4's pages were retired into the development set on 2026-12-20:** Foresay is read on them in the development loop from then on, so a figure on them is a development figure on seen pages. [The exam](https://github.com/a11ign/foresay/blob/main/middleware/results/production-exam-4/README.md) and [the earlier one](https://github.com/a11ign/foresay/blob/main/middleware/results/production-exam-3/README.md) give the details. A later production exam is a new folder under `results/` and `EXAM=<its name>` (`agreement/production_exam.sh`), with its name added to `agreement/round.py`, to the macOS workflow and to the check of the version list's earlier rounds.

## What you get

Two attachments on each test (the text and the JSON above), and three kinds of flag, shown as annotations:

| flag | raised when |
|---|---|
| `focus-without-name` | focus lands on a control that has no accessible name, and the prediction has no name for it |
| `silent-dialog` | a dialog opens and nothing is predicted for it within a second |
| `unheard-error` | an error message appears for a field and its words are not in the speech predicted within a second |

**Flags never fail a test.** They are predictions too. When Foresay knows it could not tell some of a test's events, the report says how many and why. Options, environment variables, the report format and a GitHub Actions example are in the [usage guide](https://github.com/a11ign/foresay/blob/main/middleware/docs/usage.md).

## Known limits

- **Only Chromium.** Firefox and WebKit projects run as before, with no prediction.
- **One browser for each worker.** A second browser launched while the first is running (`chromium.launch`, `launchPersistentContext`) is not observed. Neither is a browser you connect to remotely, or a test that replaces `launchOptions` with `test.use`.
- **No Windows or Intel macOS.** There, a config wrapped in `withAnnouncements` stops with `no runtime bundle`. For a suite that also runs on such a machine, wrap only where there is a runtime: `process.platform === "linux" || (process.platform === "darwin" && process.arch === "arm64") ? withAnnouncements(config) : config`.
- **English only.**
- **A test is faster than a person.** The words for a focus move, and the lists of the page, can describe it a moment later, such as a field that already holds what was typed next.
- **Not every page is read in full.** Some speech is missing on some runs: a lost event, or a page whose load is not read or comes out empty. Very large pages are the slow case: a run over them can take minutes longer to end.
- **Memory.** One reader process for each open page, up to 8 for each Playwright worker. Count on several extra GB for a suite with many large pages.

## Troubleshooting

| You see | Do this |
|---|---|
| `no runtime bundle for <version> on <platform> ... Run: npx foresay install` | Run `npx foresay install`, on every machine and CI job that runs the tests. |
| `has no runtime bundle for <platform>` | There is no runtime for this platform. See [Requirements](#requirements). |
| `tar exited 2`, after `xz: Cannot exec` | Install `xz-utils`. |
| `has sha256 ..., and this package pins ... Nothing was unpacked` | The download was damaged or is not the right file. It is deleted: retry, and if you use a mirror, check its copy. |
| `getaddrinfo ENOTFOUND github.com`, a timeout, or `answered 404` | The machine cannot reach the release. Use a mirror: [`ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST`](https://github.com/a11ign/foresay/blob/main/middleware/docs/usage.md#environment-variables). |
| `Cannot use import statement outside a module`, or `require() of ES Module ... not supported` | On Node.js before 20.19 or 22.12, a CommonJS project cannot load Foresay. Set `"type": "module"` in `package.json`, name the config `playwright.config.mts`, or update Node.js. |
| `chromium does not start` or `Executable doesn't exist` | Run `npx playwright install chromium` (on Linux with `--with-deps`). |
| `agreement not measured for Chromium <build>` | There is no measured figure for this browser on this platform, and the speech is predicted all the same. If the line goes on to say `supported-versions.json` could not be read or is invalid, reinstall the package. |
| Tests pass, but there is no `foresay:` line and no attachment | A `--reporter` flag on the command line replaces the reporters in your config, Foresay's too. Remove it and list reporters in the config. |
| `(no speech was predicted while this test ran)` | Check the known limits above: a second browser, `test.use` with `launchOptions`, or a non-Chromium project. |
| `foresay: runtime 0 did not run (...)` | Read the log the message names, and run `npx foresay doctor`. |

## Licence and credit

This package is **Apache-2.0**. The runtime that `npx foresay install` downloads is a separate program under **GPL-3.0-or-later**, because it runs NVDA's own source code (GPL-2.0-or-later) at `release-2026.3.2`. The package starts it and talks to it over a pipe.

Credit for that code belongs to NV Access and NVDA's contributors. The NV Access logo and the NVDA logo are registered trade marks of NV Access Limited, and neither is used here. Foresay is independent of NV Access: not affiliated with it and not endorsed by it.

## More

- [Foresay without a test runner](https://github.com/a11ign/foresay/blob/main/middleware/docs/standalone.md): `foresay open`, its options, troubleshooting and limits.
- [Usage guide](https://github.com/a11ign/foresay/blob/main/middleware/docs/usage.md): options, environment variables, the report format, CI, and how to read a miss.
- [For maintainers](https://github.com/a11ign/foresay/blob/main/middleware/docs/maintainers.md): how it works, how it is measured and released.
