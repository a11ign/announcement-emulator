# Where Foresay depends on what

Read at `eb21c221`, before any code of A11-1206 moved.

## Dependency direction

Today:

```
Playwright run -> config.ts (withAnnouncements) -> reporter.ts -> session/  --JSON lines--> runtime/main.py (engine)
                       |                               |
                 launch flags on the worker's browser  format.ts, silence.ts, supported.ts (the report)
```

The target ([decision.md](decision.md)):

```
@a11ign/foresay-playwright, commands, reports, MCP  ->  @a11ign/foresay (core)  ->  the engine's protocol  ->  engine
```

As built by A11-1206, and since A11-1208 the Playwright path runs on the same session:

```
reporter.ts -> integration.ts: observeWorker -> session/ -> the engine   (Playwright launches and owns the browser)
a program -> core.ts: foresay.launch         -> session/ -> Chromium (pipe) and the engine
          -> core.ts: foresay.expectBrowser  -> session/ -> the engine   (the caller launches and owns the browser)
```

## The two packages (A11-1208)

```
files of @a11ign/foresay-playwright (foresay-playwright/)  -- `@a11ign/foresay` and `@a11ign/foresay/integration` -->  @a11ign/foresay (middleware/)
```

The earlier version line of the name `@a11ign/foresay` is the facade ([facade.md](facade.md)), and it puts the later line beneath the add-on:

```
an old project -> @a11ign/foresay, earlier line (foresay-playwright/facade/)
                    -- `@a11ign/foresay-playwright/facade` -->  @a11ign/foresay-playwright
                                                                 -->  @a11ign/foresay, later line  -->  the engine
```

No package depends on itself, and no version line on an earlier one.

Core imports nothing of the add-on and nothing of Playwright (`session/core.test.ts`), and the add-on names core by those two entries alone (`core-boundary.test.ts`). The commands `foresay test` and `foresay doctor` look for the installed add-on, and `test` starts the add-on's command as a program.

## Ownership today

| What | Made by | Ended by |
|---|---|---|
| Browser, its profile | Playwright | Playwright |
| Engine process, one for each worker slot | `reporter.ts` `onBegin` | `reporter.ts` `onEnd` (the session's `close`) |
| Mark of each worker's browser | `reporter.ts`, published in `ANNOUNCEMENT_EMULATOR_RUN` | ends with the run |
| `test-results/announcement-emulator/` | `reporter.ts` | the team |

## One page, from launch to report

1. `withAnnouncements` (`config.ts`) adds the reporter, and in a worker gives a chromium project the flags of `browserArgs` (`launch.ts`) and the window size (`viewport.ts`).
2. `reporter.ts` `onBegin` makes one mark for each worker and starts one session for each (`worker-runtime.ts`, `observeWorker`), whose engine is `python -I main.py --browser-mark <mark> --profiles <tmp> --tell-pages`.
3. Playwright starts the browser with its own pipe, and with `--remote-debugging-port=0` beside it.
4. The engine lists Playwright's profile folders, reads `DevToolsActivePort`, and keeps the browser that says the mark back (`own_browser.py`, `cdp.py`).
5. The page's script tells the engine of keys, focus moves and changes; the engine reads the accessibility tree and sends `record` lines. Sweeps are made in a process of its own (`sweeper.py`).
6. `reporter.ts` `onTestEnd` notes each test's window. `onEnd` sends `drain` once, waits for `drained`, gives each record to a test by time (`assign`, `format.ts`), attaches the text and the JSON, and writes `run.json` and `records-<worker>.json`.
7. `onEnd` sends `quit`.

## What needs Playwright

| Where | At run time | In exported declarations |
|---|---|---|
| `config.ts`, `config.types.ts` (add-on) | no import of it, but it only means something in a Playwright run | yes: the add-on's root exports `Options` and `withAnnouncements` |
| `reporter.ts`, `reporter.types.ts` (add-on) | loaded by Playwright | yes: the add-on's `./reporter` |
| `lists-as-nvda.ts`, `scroll-as-nvda.ts` (add-on) | drives the test's `Page` | yes: the add-on's root exports `readListsAsNvda(page)` |
| `commands/test.ts` (add-on) | resolves and runs `@playwright/test/cli` | no |
| `playwright-chromium.ts`, `playwright-doctor.ts` (add-on) | reads the team's `browsers.json` | no |
| `runtime/own_browser.py` | looks only in folders with Playwright's profile name | not applicable |

- **Packaging:** `@playwright/test` is a peer of the add-on (`>=1.40`), and of nothing else. `release/pack.sh` packs both packages. `bundle/trace.sh` runs the sample suite to list the files the bundle keeps.
- **Tests:** the sample suite, and the unit tests of the reporter, the config, the wrapper, the commands and the lists.

A project without Playwright type-checks against core, whose declarations name none of its types (`core-package.test.ts`).

## What is held against change

- `middleware/src/public-surface.test.ts`, with its files in `middleware/src/public-surface/`: the subpaths, the exported names, the names of `Options`' fields, bins, dependencies, commands, defaults, attachment names and the fields a report of made-up records has. It holds no signature, no field's type or value, and no wording.
- `middleware/agreement/suite-reports.mjs`: for comparing two trees, what each test of a sample-suite run attached (a test's own attachments by name and type only), was annotated with and counted. It does not compare `run.json`, the terminal's output, times, or how many trees a sweep took.
