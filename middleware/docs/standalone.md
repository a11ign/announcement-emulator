# Foresay without a test runner

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

`foresay open` opens a page in a browser of its own and prints the speech predicted for it while you use it. It needs no test project and no Playwright.

**Everything it prints is a prediction. It is advisory and never evidence** of what NVDA says, and it does not replace testing with NVDA. To attach Foresay to Playwright tests instead, see the [README](../README.md#quick-start-your-playwright-tests).

- [What you need](#what-you-need)
- [Install and open a page](#install-and-open-a-page)
- [What you see](#what-you-see)
- [Which browser](#which-browser)
- [Options](#options)
- [Quitting and exit codes](#quitting-and-exit-codes)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits)

To keep what is predicted in a file, to compare two such files, or to read one as a page, see [Recordings](recordings.md).

## What you need

- **Node.js 20 or later.**
- **Chrome, Chromium or Edge, with Chromium 153 or later**, installed by you. Foresay downloads no browser.
- **A platform with a runtime:** Linux x64 or arm64 (glibc), or macOS on Apple silicon. There is none for Windows or for Intel Macs.
- **On Linux, a `tar` that can read xz** (the `xz-utils` package).

## Install and open a page

*Not on npm yet: the first preview is not published, so the first line below does not work as written. See [Try a build before the first release](maintainers.md#try-a-build-before-the-first-release).*

```sh
npm i -D @a11ign/foresay@preview
npx foresay install                      # the prediction runtime, checked against the checksum the package pins
npx foresay doctor                       # where the runtime is, and which browser will be used
npx foresay open https://example.com
```

The browser and the runtime are two things. `install` fetches the runtime only, once for each package version, into the same cache a Playwright run uses. The browser is the one already on your machine.

Give the address in full, with `https:`, `http:` or `file:`. No scheme is guessed.

## What you see

First, on stderr: that this is a prediction, the browser and its build, the runtime, and how often predictions for that build matched NVDA, or that this was not measured. Then, on stdout, one line for each announcement:

```
+0.00s  page    http://127.0.0.1:39007/
+0.00s  load    Shop, document | main landmark, heading, level 1, Hello
+0.00s  lists: 2 headings, 1 links, 4 formFields
+2.49s  focus   Second page, link
+2.68s  focus   Name, edit, blank
```

- Each line is the time since the page was opened, what caused the speech (`load`, `focus`, `typed`), and the predicted words.
- `page` is a new page or a new address.
- `lists:` counts what a screen-reader user could jump through. `--lists` prints the lists in full.
- `flag` is a possible problem, such as a focused control with no name. Flags are predictions too.
- A line that starts `!` says that something was not told, or failed.
- A page for which nothing is predicted within 10 seconds of its load gets a line that says so. That is not proof that NVDA would say nothing.

Text from the page is printed with its control characters shown as visible text, so that a page cannot move your cursor or write a link into your terminal.

### Events for a program

```sh
npx foresay open https://example.com --jsonl > speech.jsonl
```

Each line of stdout is then one event as JSON, and nothing else is written there: everything for a person goes to stderr. `parseEvent` of `@a11ign/foresay/core` reads a line back.

## Which browser

In this order: `--browser <path>`, then the environment variable `FORESAY_BROWSER`, then the first compatible one of Chrome, Chromium and Edge that is installed (on Linux on the `PATH` and under `/opt`, on macOS in `/Applications` and `~/Applications`). Playwright's browser cache is not searched; name its browser with `--browser` to use it. The choice is printed.

Each session has a profile folder of its own under the temporary folder, and never touches yours. It is removed when the session ends. Where the command was killed, the next start removes it.

## Options

| option | |
|---|---|
| `--browser <path>` | The Chrome, Chromium or Edge to run |
| `--headless` | Open no window |
| `--viewport <width>x<height>` | The size pages are laid out at. With `--headless` the default is 1920x1009, the size the agreement figures are measured at; with a window, pages are laid out at the window's own size, and what is said about `off screen` and a responsive layout follows it |
| `--no-sweeps` | Read no lists |
| `--lists` | Print the lists in full |
| `--jsonl` | Write events as JSON lines |
| `--no-sandbox` | Run the browser without its sandbox. Only for pages you trust |

## Quitting and exit codes

Close the browser, or press Ctrl+C. Foresay then waits up to 5 seconds for the last speech; a second Ctrl+C skips the wait. Where something is missing, a line says what.

| exit code | |
|---|---|
| 0 | the browser was closed, or the reader of stdout went away (`\| head`) |
| 1 | a failure: the message says what failed and what to do |
| 2 | the command line is wrong |
| 129, 130, 143 | ended by SIGHUP, Ctrl+C, SIGTERM |

## Troubleshooting

Start with `npx foresay doctor`.

| You see | Do this |
|---|---|
| `no runtime bundle for <version> on <platform>` | Run `npx foresay install`. |
| `no Chrome, Chromium or Edge is installed where Foresay looks` | Install Google Chrome, or name a browser with `--browser` or `FORESAY_BROWSER`. |
| `is an unsupported build` | Update the browser to Chromium 153 or later, or name another. |
| `is a snap` | A snap hides the profile folder Foresay reads. Install Google Chrome's own package, or name another browser. |
| `does not start` | The browser lacks system libraries. Install them, or name another browser. |
| `the browser cannot make its sandbox on this machine` | Set up the sandbox, or, for pages you trust, add `--no-sandbox`. |
| `Socket path too long` | The temporary folder's path is too long for the browser. Run with a shorter one: `TMPDIR=/tmp npx foresay open ...`. |
| `is not an http:, https: or file: address` | Write the address in full, such as `https://example.com`. |

## Limits

- Only Chromium browsers, and only English.
- A browser that is already open cannot be joined from the command line: `open` starts its own.
- There is no runtime for Windows or for Intel Macs.
- Not every page is read in full, and large pages are slow.
- A browser build with no measured figure still runs, and the output says the agreement is not measured.
